"""vision_router.py -- the modality-router harness as a single-file module.

This is the library form of the Chapter 13 reference notebook (vision_router.ipynb):
the same types, simulator, calibrator, gate, grounding probe, and acceptance
criteria, wired into a runnable main(). The notebook is the Colab wrapper; this
module is what the blueprint's ROLE AND GOAL refers to.

Default backend is the deterministic simulator (config use_real_models=false), so
this runs GPU-free and reproduces the reference scorecard from seed + corpus
checksum alone. Flip use_real_models to bind the registry's real models; _real_read
then refuses any revision that is not a pinned commit SHA (AC4/reproducibility).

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
    grounded_truth: bool


def _sim_read(path_name, item, registry):
    t = item.truth
    price = registry[path_name]["price_per_image"]
    if path_name == "ocr":
        if item.klass == "printed_text":
            return Reading(t["text"], "field", 0.93, price, 0.02, True)
        if item.klass == "degraded":
            return Reading("AMT-??", "field", 0.42, price, 0.03, False)
        return Reading("<noise>", "none", 0.20, price, 0.02, False)
    if path_name == "detector":
        if item.klass == "bounded_object":
            return Reading(t["label"], "box", 0.90, price, 0.05, True)
        return Reading("<no-object>", "none", 0.25, price, 0.05, False)
    if path_name == "vlm":
        if item.klass == "open_visual":
            return Reading(t["answer"], "plot", 0.86, price, 0.40, bool(t.get("grounded", True)))
        if item.klass == "printed_text":
            return Reading(t["text"], "field", 0.80, price, 0.40, True)
        if item.klass == "degraded":
            return Reading(t["text"], "field", 0.78, price, 0.42, True)
        if item.klass == "bounded_object":
            return Reading(t["label"], "field", 0.72, price, 0.40, True)
    return Reading("<none>", "none", 0.1, price, 0.4, False)


def _real_read(path_name, item, registry):
    # Real path: id + revision + quantization are threaded into the load call (P1/AC4).
    binding = registry[path_name]
    assert re.fullmatch(r"[0-9a-f]{7,40}", str(binding.get("revision", ""))), (
        f"AC4/reproducibility: pin '{path_name}' revision to a commit SHA, "
        f"not a mutable ref like 'main' (got {binding.get('revision')!r})")
    from transformers import AutoModelForVision2Seq, AutoProcessor, BitsAndBytesConfig
    quant = BitsAndBytesConfig(load_in_4bit=True) if binding.get("quantization") == "4bit" else None
    AutoModelForVision2Seq.from_pretrained(
        binding["id"], revision=binding["revision"], quantization_config=quant, device_map="auto")
    AutoProcessor.from_pretrained(binding["id"], revision=binding["revision"])
    raise NotImplementedError(
        f"Bind read() for '{path_name}' -> {binding['id']}@{binding['revision']} "
        f"(quant={binding.get('quantization')}): return answer, region, raw confidence, "
        f"measured cost/latency, and implement grounded() as a real masking probe.")


def read(path_name, item, cfg, registry):
    if cfg["use_real_models"]:
        return _real_read(path_name, item, registry)
    return _sim_read(path_name, item, registry)


# ---------------------------------------------------------------- calibration
class Temperature:
    def __init__(self):
        self.T = 1.0

    def fit(self, confs, correct):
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
        calibrators[pth] = Temperature().fit(confs, correct)
    return calibrators


# ---------------------------------------------------------------- the router gate
def estimate_confidences(item, calibrators, cfg, registry):
    # The gate: cheap per-path calibrated confidence, metered at cfg['route_cost']
    # (not the price of three reads). In the simulator it reads each path's
    # deterministic confidence signal; a real gate is a lightweight probe.
    if cfg["use_real_models"]:
        raise NotImplementedError("Bind a cheap routing gate for the real backend (see _real_read).")
    return {pth: calibrators[pth].apply(_sim_read(pth, item, registry).raw_confidence) for pth in PATHS}


def route(item, calibrators, cfg, registry):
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
def grounded(reading):
    # Simulated grounding probe: in a real run, mask reading.region, re-ask, and return
    # whether the answer changed. On rung 1 the corpus fixes this deterministically.
    return reading.grounded_truth


def evaluate(item, reading):
    label_correct = item.verifier(reading.answer, item.gold)
    is_grounded = grounded(reading)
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
                ev = evaluate(it, reading); ev.pop("cost")
            row = {"class": it.klass, "router_path": pth, "router_conf": float(conf),
                   "router_oracle": ORACLE_PATH[it.klass], "router_cost": float(router_cost),
                   **{f"router_{k}": v for k, v in ev.items()}}
            for pth_b in PATHS:
                rb = read(pth_b, it, cfg, registry); evb = evaluate(it, rb)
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


def acceptance(trials, scorecard, calibrated, cut):
    AC = {}
    error_rows = [t for t in trials if t.get("router_path") == "error"]
    AC["AC1_completeness"] = (len(error_rows) == 0 and
        all(("router_correct" in t) and all(f"{p}_correct" in t for p in PATHS) for t in trials))
    req = ["router_path", "router_conf", "router_cost", "router_latency", "router_correct", "router_grounded"]
    AC["AC2_metering"] = all(
        all(k in t for k in req) and
        all(all(f"{p}_{f}" in t for f in ("cost", "correct", "latency", "grounded")) for p in PATHS)
        for t in trials)
    AC["AC3_calibration"] = bool(calibrated and cut > 0)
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


# ---------------------------------------------------------------- drift + main
def router_drift(records):
    """Compare the two most recent dated scorecards (the analog of Chapter 1's
    fingerprint_drift). Returns 'stable', a diff dict, or the one-run baseline note."""
    if len(records) < 2:
        return "baseline (only one run so far)"
    a, b = records[-2], records[-1]
    diffs = {}
    for p in PATHS:
        if a["model_revisions"][p] != b["model_revisions"][p]:
            diffs[p] = (a["model_revisions"][p], b["model_revisions"][p])
    if a["corpus_checksum"] != b["corpus_checksum"]:
        diffs["corpus_checksum"] = (a["corpus_checksum"], b["corpus_checksum"])
    return "stable" if not diffs else f"DRIFT DETECTED {diffs}"


def main():
    cfg = load_config()
    registry = load_registry(cfg)
    rng = np.random.default_rng(cfg["seed"])
    corpus, checksum = load_corpus(cfg)

    idx = np.arange(len(corpus)); rng.shuffle(idx)
    cut = int(len(idx) * cfg["cal_split"])
    cal_idx, run_idx = idx[:cut], idx[cut:]
    calibrators = fit_calibrators(corpus, cal_idx, cfg, registry)

    trials = run_all(corpus, run_idx, calibrators, cfg, registry)
    scorecard = build_scorecard(trials)
    routing_accuracy = float(np.mean([t["router_path"] == t["router_oracle"] for t in trials]))
    AC = acceptance(trials, scorecard, True, cut)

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
    }
    runs_dir = cfg["runs_dir"]
    os.makedirs(runs_dir, exist_ok=True)
    path = os.path.join(runs_dir, f"{record['date']}_modality_router.json")
    json.dump(record, open(path, "w"), indent=2, default=float)

    print(f"corpus {len(corpus)} items | checksum {checksum}")
    print("ACCEPTANCE"); [print(f"  {k}: {'pass' if v else 'FAIL'}") for k, v in AC.items()]
    print(f"routing accuracy={routing_accuracy:.2f}  router quality={scorecard['router']['quality']:.2f}  "
          f"router overall cost/correct={scorecard['router']['overall_cpc']:.2f}")
    print("wrote", path)
    return record


if __name__ == "__main__":
    main()