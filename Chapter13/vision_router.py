"""vision_router.py -- the modality-router harness as a single-file module.

This is the library form of the Chapter 13 reference notebook (vision_router.ipynb):
the same types, simulator, calibrator, gate, grounding probe, and acceptance
criteria, wired into a runnable main(). The notebook is the Colab wrapper; this
module is what the blueprint's ROLE AND GOAL refers to.

Two backends, kept apart:
- simulator (config use_real_models=false, the default): deterministic, GPU-free, no
  downloads. It produced every number printed in Chapter 13 and reproduces the
  reference scorecard from seed + corpus checksum alone.
- real (use_real_models=true): an extension point this reference leaves for you to
  bind. _real_read refuses any revision that is not a pinned commit SHA (CONSTRAINTS),
  then stops with a message naming what to implement; nothing is downloaded until you
  replace it.

Perishables live in config.json / registry.json; the golden corpus is loaded from
corpus_v1.jsonl (checksum-pinned), never regenerated here.
"""
import os, json, time, hashlib, pathlib, re
from math import log
from dataclasses import dataclass
from typing import Any, Callable
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


# ---------------------------------------------------------------- config / registry
def load_config(path="config.json"):
    with open(HERE / path, encoding="utf-8") as f:
        return json.load(f)


def load_registry(cfg):
    with open(HERE / cfg["registry_path"], encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- corpus
@dataclass
class Item:
    klass: str
    task: str
    gold: str
    truth: dict
    image: Any = None
    verifier: Callable = None


def exact(ans, gold):
    return str(ans).strip().lower() == str(gold).strip().lower()


# Declarative checker -> function. The corpus JSONL stores the string; the harness owns the logic.
CHECKERS = {"exact": exact}


def load_corpus(cfg):
    corpus_path = HERE / cfg["corpus_path"]
    corpus = []
    with corpus_path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                corpus.append(Item(klass=r["class"], task=r["task"], gold=r["gold"],
                                   truth=r["truth"], image=None, verifier=CHECKERS[r["checker"]]))
    checksum = hashlib.sha256(corpus_path.read_bytes()).hexdigest()[:16]
    return corpus, checksum


# ---------------------------------------------------------------- reading paths
PATHS = ["ocr", "detector", "vlm"]
ORACLE_PATH = {"printed_text": "ocr", "bounded_object": "detector",
               "open_visual": "vlm", "degraded": "vlm"}   # for routing-accuracy scoring only


@dataclass
class Reading:
    answer: str
    region: str
    raw_confidence: float
    cost: float
    latency: float


def _sim_answer(path_name, item):
    """The simulator's stand-in for the pixels: (answer, region, raw_conf, latency, supported).
    `supported` records whether the answer depends on the cited region (authored per item
    in the corpus). It never leaves the simulator: the harness learns it only by masking
    the region and reading again (see grounded())."""
    t = item.truth
    if path_name == "ocr":
        if item.klass == "printed_text":
            return t["text"], "field", 0.93, 0.02, True
        if item.klass == "degraded":
            return "AMT-??", "field", 0.42, 0.03, False
        return "<noise>", "none", 0.20, 0.02, False
    if path_name == "detector":
        if item.klass == "bounded_object":
            return t["label"], "box", 0.90, 0.05, True
        return "<no-object>", "none", 0.25, 0.05, False
    if path_name == "vlm":
        if item.klass == "open_visual":
            return t["answer"], "plot", 0.86, 0.40, bool(t.get("grounded", True))
        if item.klass == "printed_text":
            return t["text"], "field", 0.80, 0.40, True
        if item.klass == "degraded":
            return t["text"], "field", 0.78, 0.42, True
        if item.klass == "bounded_object":
            return t["label"], "field", 0.72, 0.40, True
    return "<none>", "none", 0.1, 0.4, False


def _sim_read(path_name, item, registry, masked=False):
    answer, region, conf, latency, supported = _sim_answer(path_name, item)
    if masked and supported:
        answer = "<region masked>"      # the evidence is gone, so a grounded reading changes
    return Reading(answer, region, conf, registry[path_name]["price_per_image"], latency)


# Loader families for the registry's pinned models (transformers 5.x), for when you bind them.
REAL_LOADERS = {"vlm": "AutoModelForImageTextToText + AutoProcessor (4-bit via BitsAndBytesConfig)",
                "ocr": "VisionEncoderDecoderModel + TrOCRProcessor",
                "detector": "AutoModelForZeroShotObjectDetection + AutoProcessor"}


def _real_read(path_name, item, registry, masked=False):
    # The real backend is an extension point, not part of the reference run. It refuses an
    # unpinned revision (CONSTRAINTS: version-pinned), then stops before any download.
    binding = registry[path_name]
    assert re.fullmatch(r"[0-9a-f]{7,40}", str(binding.get("revision", ""))), (
        f"CONSTRAINTS: pin '{path_name}' revision to a commit SHA, "
        f"not a mutable ref like 'main' (got {binding.get('revision')!r})")
    raise NotImplementedError(
        f"use_real_models=true selects the real backend, which this reference leaves for you "
        f"to bind. Implement _real_read for '{path_name}' -> {binding['id']}@{binding['revision']} "
        f"(quant={binding.get('quantization')}; loaders: {REAL_LOADERS[path_name]}): return "
        f"answer, region, raw confidence and measured cost/latency, and when masked=True black "
        f"out the cited region before reading (the grounding probe's second inference). "
        f"Then bind the routing gate in estimate_confidences(). The chapter's numbers come from "
        f"the simulator backend.")


def read(path_name, item, cfg, registry, masked=False):
    if cfg["use_real_models"]:
        return _real_read(path_name, item, registry, masked)
    return _sim_read(path_name, item, registry, masked)


# ---------------------------------------------------------------- calibration
class Temperature:
    def __init__(self):
        self.T = 1.0
        self.fitted_on = frozenset()     # corpus indices it was fitted on; empty = raw scores

    def fit(self, confs, correct, fitted_on=()):
        confs = np.clip(np.array(confs), 1e-4, 1 - 1e-4)
        correct = np.array(correct, float)
        logits = np.log(confs / (1 - confs))
        best_T, best_nll = 1.0, 1e9
        for T in np.linspace(0.3, 5.0, 95):
            p = 1 / (1 + np.exp(-logits / T))
            nll = -np.mean(correct * np.log(p + 1e-9) + (1 - correct) * np.log(1 - p + 1e-9))
            if nll < best_nll:
                best_nll, best_T = nll, T
        self.T = best_T
        self.fitted_on = frozenset(int(j) for j in fitted_on)
        return self

    def apply(self, conf):
        conf = min(max(conf, 1e-4), 1 - 1e-4)
        logit = log(conf / (1 - conf))
        return 1 / (1 + np.exp(-logit / self.T))


def fit_calibrators(corpus, cal_idx, cfg, registry):
    calibrators = {}
    for pth in PATHS:
        confs, correct = [], []
        for j in cal_idx:
            it = corpus[j]
            r = read(pth, it, cfg, registry)
            confs.append(r.raw_confidence)
            correct.append(it.verifier(r.answer, it.gold))
        calibrators[pth] = Temperature().fit(confs, correct, fitted_on=cal_idx)
    return calibrators


def calibration_provenance(calibrators, run_idx):
    """AC3 evidence, not a flag: every path's calibrator was fitted, on a non-empty split
    that shares no item with the run it routes (held out)."""
    run = {int(j) for j in run_idx}
    return all(len(c.fitted_on) > 0 and not (c.fitted_on & run) for c in calibrators.values())


# ---------------------------------------------------------------- the router gate
def estimate_confidences(item, calibrators, cfg, registry):
    # The gate: cheap per-path calibrated confidence, metered at cfg['route_cost']
    # (not the price of three reads). In the simulator it reads each path's
    # deterministic confidence signal; a real gate is a lightweight probe.
    if cfg["use_real_models"]:
        raise NotImplementedError("Bind a cheap routing gate for the real backend (see _real_read).")
    return {pth: calibrators[pth].apply(_sim_read(pth, item, registry).raw_confidence) for pth in PATHS}


def route(item, calibrators, cfg, registry):
    assert all(c.fitted_on for c in calibrators.values()), "AC3: refuse to route on uncalibrated confidence"
    conf = estimate_confidences(item, calibrators, cfg, registry)   # cheap gate; cost = route_cost
    bar = min(registry["class_bar"].values())                       # class-independent; never the gold label
    best_path = max(conf, key=conf.get)
    if conf[best_path] < cfg["conf_floor"]:                         # P5: escalate rather than guess
        return "escalate", None, conf[best_path], cfg["route_cost"]
    eligible = [p for p in PATHS if conf[p] >= bar] or [best_path]
    choice = min(eligible, key=lambda p: registry[p]["price_per_image"])
    reading = read(choice, item, cfg, registry)                     # the ONE selected reader
    return choice, reading, conf[choice], cfg["route_cost"] + reading.cost


# ---------------------------------------------------------------- grounding + run
def grounded(path_name, item, reading, cfg, registry):
    # The masking probe (P2, AC4): a SECOND inference with the cited region blacked out.
    # Grounded only if the answer changes. On rung 1 the simulator answers the masked read;
    # a bound real backend answers it from the masked image. The probe is the harness's
    # measurement, applied identically to the router and every baseline, so its re-read is
    # not charged to any path's cost per correct.
    if reading.region == "none":
        return False                     # cited no region: nothing to mask, nothing grounded
    return read(path_name, item, cfg, registry, masked=True).answer != reading.answer


def evaluate(path_name, item, reading, cfg, registry):
    label_correct = item.verifier(reading.answer, item.gold)
    is_grounded = grounded(path_name, item, reading, cfg, registry)
    return {"label_correct": bool(label_correct),
            "correct": bool(label_correct and is_grounded),
            "grounded": is_grounded, "cost": reading.cost, "latency": reading.latency}


def run_all(corpus, run_idx, calibrators, cfg, registry):
    trials = []
    for j in run_idx:
        it = corpus[j]
        try:
            pth, reading, conf, router_cost = route(it, calibrators, cfg, registry)
            if pth == "escalate":
                ev = {"label_correct": False, "correct": False, "grounded": True,
                      "latency": 0.0, "escalated": True}
            else:
                ev = evaluate(pth, it, reading, cfg, registry); ev.pop("cost")
            row = {"class": it.klass, "router_path": pth, "router_conf": float(conf),
                   "router_oracle": ORACLE_PATH[it.klass], "router_cost": float(router_cost),
                   **{f"router_{k}": v for k, v in ev.items()}}
            for pth_b in PATHS:
                rb = read(pth_b, it, cfg, registry); evb = evaluate(pth_b, it, rb, cfg, registry)
                for k, v in evb.items():
                    row[f"{pth_b}_{k}"] = v
        except Exception as e:
            row = {"class": it.klass, "router_path": "error", "router_conf": 0.0, "error": repr(e),
                   "router_oracle": ORACLE_PATH[it.klass], "router_label_correct": False,
                   "router_correct": False, "router_grounded": True, "router_cost": 0.0,
                   "router_latency": 0.0}
            for pth_b in PATHS:
                row.update({f"{pth_b}_label_correct": False, f"{pth_b}_correct": False,
                            f"{pth_b}_grounded": True, f"{pth_b}_cost": 0.0, f"{pth_b}_latency": 0.0})
        trials.append(row)
    return trials


# ---------------------------------------------------------------- scorecard + acceptance
KLASSES = ["printed_text", "bounded_object", "open_visual", "degraded"]


def per_class_cost_per_correct(trials, prefix):
    out = {}
    for klass in KLASSES:
        rows = [t for t in trials if t["class"] == klass]
        cost = sum(t[f"{prefix}_cost"] for t in rows)
        correct = sum(t[f"{prefix}_correct"] for t in rows)
        out[klass] = (cost / correct) if correct else float("inf")
    return out


def quality(trials, prefix):
    return float(np.mean([t[f"{prefix}_correct"] for t in trials]))


def per_class_quality(trials, prefix):
    out = {}
    for klass in KLASSES:
        rows = [t for t in trials if t["class"] == klass]
        out[klass] = float(np.mean([t[f"{prefix}_correct"] for t in rows])) if rows else float("nan")
    return out


def mean_latency(trials, prefix):
    return float(np.mean([t[f"{prefix}_latency"] for t in trials]))


def overall_cost_per_correct(trials, prefix):
    cost = sum(t[f"{prefix}_cost"] for t in trials)
    correct = sum(t[f"{prefix}_correct"] for t in trials)
    return (cost / correct) if correct else float("inf")


def build_scorecard(trials):
    scorecard = {}
    for who in ["router"] + PATHS:
        scorecard[who] = {"quality": quality(trials, who),
                          "quality_by_class": per_class_quality(trials, who),
                          "cpc": per_class_cost_per_correct(trials, who),
                          "overall_cpc": overall_cost_per_correct(trials, who),
                          "latency": mean_latency(trials, who),
                          "ungrounded": float(np.mean([not t[f"{who}_grounded"] for t in trials]))}
    return scorecard


def acceptance(trials, scorecard, calibrators, run_idx):
    AC = {}
    error_rows = [t for t in trials if t.get("router_path") == "error"]
    AC["AC1_completeness"] = (len(error_rows) == 0 and
        all(("router_correct" in t) and all(f"{p}_correct" in t for p in PATHS) for t in trials))
    req = ["router_path", "router_conf", "router_cost", "router_latency", "router_correct", "router_grounded"]
    AC["AC2_metering"] = all(
        all(k in t for k in req) and
        all(all(f"{p}_{f}" in t for f in ("cost", "correct", "latency", "grounded")) for p in PATHS)
        for t in trials)
    AC["AC3_calibration"] = calibration_provenance(calibrators, run_idx)
    no_ungrounded_correct = all((not t["router_correct"]) or t["router_grounded"] for t in trials)
    grounding_has_teeth = any(t.get("vlm_label_correct") and (not t["vlm_grounded"]) and (not t["vlm_correct"])
                              for t in trials)
    AC["AC4_grounding"] = bool(no_ungrounded_correct and grounding_has_teeth)
    best_base_quality = max(scorecard[p]["quality"] for p in PATHS)
    router_q = scorecard["router"]["quality"]
    qualifying = [p for p in PATHS if scorecard[p]["quality"] >= router_q - 1e-9]
    AC["AC5_beats_baseline"] = bool(router_q >= best_base_quality - 1e-9 and
        all(scorecard["router"]["overall_cpc"] <= scorecard[p]["overall_cpc"] + 1e-9 for p in qualifying))
    return AC


def negative_tests(calibrators, run_idx, item, cfg, registry):
    """AC3 must fail when it should. (1) Routing on raw scores is refused: unfitted
    temperatures (T=1, the identity) never reach a reader. (2) A calibrator whose recorded
    origin overlaps the routed split fails AC3. Neither test spends a read."""
    raw = {p: Temperature() for p in PATHS}
    try:
        route(item, raw, cfg, registry)
        raw_refused = False
    except AssertionError:
        raw_refused = True
    leaked = {}
    for p, c in calibrators.items():
        leaked[p] = Temperature()
        leaked[p].T, leaked[p].fitted_on = c.T, frozenset(int(j) for j in run_idx)
    return {"raw_score_routing_refused": raw_refused,
            "leaked_split_fails_AC3": not calibration_provenance(leaked, run_idx)}


# ---------------------------------------------------------------- drift + main
def router_drift(records):
    """Compare the two most recent dated scorecards (the analog of Chapter 1's
    fingerprint_drift): backend, corpus checksum, model ids, router quality, and
    per-class router cost per correct. Returns 'stable', the diffs, or the one-run note."""
    if len(records) < 2:
        return "baseline (only one run so far)"
    a, b = records[-2], records[-1]
    diffs = {}
    for k in ("backend", "corpus_checksum", "model_ids"):
        if a.get(k) != b.get(k):
            diffs[k] = (a.get(k), b.get(k))
    qa, qb = a["scorecard"]["router"]["quality"], b["scorecard"]["router"]["quality"]
    if abs(qa - qb) > 1e-9:
        diffs["router_quality"] = (qa, qb)
    for k, bv in b.get("router_cpc", {}).items():
        av = a.get("router_cpc", {}).get(k)
        if av is None or abs(av - bv) > 1e-9:
            diffs[f"cpc_{k}"] = (av, bv)
    return "stable" if not diffs else f"DRIFT DETECTED {diffs}"


def resolve_runs_dir(cfg):
    # config.json points runs_dir at the Colab Drive folder. Outside Colab (no /content/drive)
    # the module keeps its runs next to itself, as it does every other path it reads.
    runs_dir = pathlib.Path(cfg["runs_dir"])
    if runs_dir.parts[:3] == ("/", "content", "drive") and not pathlib.Path("/content/drive").exists():
        return HERE / "runs"
    return runs_dir


def main():
    cfg = load_config()
    registry = load_registry(cfg)
    rng = np.random.default_rng(cfg["seed"])
    corpus, checksum = load_corpus(cfg)
    print("backend:", "real (bind _real_read first)" if cfg["use_real_models"]
          else "simulator (deterministic; produced the chapter's numbers)")

    idx = np.arange(len(corpus)); rng.shuffle(idx)
    cut = int(len(idx) * cfg["cal_split"])
    cal_idx, run_idx = idx[:cut], idx[cut:]
    calibrators = fit_calibrators(corpus, cal_idx, cfg, registry)

    trials = run_all(corpus, run_idx, calibrators, cfg, registry)
    scorecard = build_scorecard(trials)
    routing_accuracy = float(np.mean([t["router_path"] == t["router_oracle"] for t in trials]))
    AC = acceptance(trials, scorecard, calibrators, run_idx)
    negatives = negative_tests(calibrators, run_idx, corpus[int(run_idx[0])], cfg, registry)

    record = {
        "date": time.strftime("%Y-%m-%d"),
        "backend": "real" if cfg["use_real_models"] else "simulator",
        "model_ids": {p: registry[p]["id"] for p in PATHS},
        "model_revisions": {p: registry[p]["revision"] for p in PATHS},
        "quantization": {p: registry[p]["quantization"] for p in PATHS},
        "corpus_checksum": checksum,
        "seed": cfg["seed"],
        "registry_last_verified": registry["last_verified"],
        "temperatures": {k: v.T for k, v in calibrators.items()},
        "acceptance": AC,
        "routing_accuracy": routing_accuracy,
        "scorecard": {k: {"quality": v["quality"], "quality_by_class": v["quality_by_class"],
                          "overall_cpc": v["overall_cpc"], "latency": v["latency"],
                          "ungrounded": v["ungrounded"]} for k, v in scorecard.items()},
        "router_cpc": scorecard["router"]["cpc"],
        "negative_tests": negatives,
    }
    runs_dir = resolve_runs_dir(cfg)
    os.makedirs(runs_dir, exist_ok=True)
    path = os.path.join(runs_dir, f"{record['date']}_modality_router.json")
    json.dump(record, open(path, "w"), indent=2, default=float)
    history = sorted((json.loads(q.read_text()) for q in pathlib.Path(runs_dir).glob("*_modality_router.json")),
                     key=lambda c: c["date"])

    print(f"corpus {len(corpus)} items | checksum {checksum}")
    print("ACCEPTANCE"); [print(f"  {k}: {'pass' if v else 'FAIL'}") for k, v in AC.items()]
    print("NEGATIVE TESTS"); [print(f"  {k}: {'pass' if v else 'FAIL'}") for k, v in negatives.items()]
    print(f"routing accuracy={routing_accuracy:.2f}  router quality={scorecard['router']['quality']:.2f}  "
          f"router overall cost/correct={scorecard['router']['overall_cpc']:.2f}")
    print("wrote", path)
    print("router_drift:", router_drift(history))
    return record


if __name__ == "__main__":
    main()
