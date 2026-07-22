"""Chapter 13 modality-router harness.

The default backend is a deterministic, explicitly labelled simulation. It
demonstrates the routing contract; it does not claim to run OCR, detection,
VLM inference, or a pixel-masking experiment. Production adapters must supply
real readings and real masking evidence before backend=real is accepted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

PATHS = ("ocr", "detector", "vlm")
CLASSES = ("printed_text", "bounded_object", "open_visual", "degraded")


@dataclass(frozen=True)
class Item:
    item_id: str
    klass: str                 # evaluation slice only; never read by route()
    task: str
    gold: str
    checker: str
    truth: dict[str, Any]      # simulator fixture only
    features: dict[str, float] # observable-input feature fixture
    image: Any = None


@dataclass(frozen=True)
class Reading:
    answer: str
    region: Any
    raw_confidence: float
    cost: float
    latency: float
    grounding_probe_changed: bool


@dataclass(frozen=True)
class RouteEstimate:
    raw_scores: dict[str, float]
    cost: float
    latency: float


class Temperature:
    def __init__(self, value: float = 1.0) -> None:
        self.value = value

    def fit(self, confidences: Iterable[float], labels: Iterable[bool]) -> "Temperature":
        confs = [min(max(float(c), 1e-4), 1 - 1e-4) for c in confidences]
        ys = [1.0 if y else 0.0 for y in labels]
        if not confs or len(confs) != len(ys):
            raise ValueError("calibration requires equally sized, non-empty scores and labels")
        logits = [math.log(c / (1 - c)) for c in confs]
        best = (float("inf"), 1.0)
        for step in range(95):
            temp = 0.3 + step * (4.7 / 94)
            probs = [1 / (1 + math.exp(-z / temp)) for z in logits]
            nll = -sum(y * math.log(p + 1e-12) + (1 - y) * math.log(1 - p + 1e-12)
                       for p, y in zip(probs, ys)) / len(ys)
            if nll < best[0]:
                best = (nll, temp)
        self.value = best[1]
        return self

    def apply(self, confidence: float) -> float:
        c = min(max(float(confidence), 1e-4), 1 - 1e-4)
        return 1 / (1 + math.exp(-math.log(c / (1 - c)) / self.value))


def exact(answer: Any, gold: Any, _region: Any, _truth: dict[str, Any]) -> bool:
    return str(answer).strip().lower() == str(gold).strip().lower()


def box_iou(answer: Any, gold: Any, region: Any, truth: dict[str, Any]) -> bool:
    if str(answer).strip().lower() != str(gold).strip().lower():
        return False
    target = truth.get("gold_box")
    if not isinstance(region, list) or not isinstance(target, list) or len(region) != 4 or len(target) != 4:
        return False
    ax1, ay1, ax2, ay2 = map(float, region)
    bx1, by1, bx2, by2 = map(float, target)
    ix1, iy1, ix2, iy2 = max(ax1, bx1), max(ay1, by1), min(ax2, bx2), min(ay2, by2)
    intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1) + \
            max(0.0, bx2 - bx1) * max(0.0, by2 - by1) - intersection
    return union > 0 and intersection / union >= 0.5


CHECKERS: dict[str, Callable[[Any, Any, Any, dict[str, Any]], bool]] = {
    "exact": exact,
    "box_iou": box_iou,
}


def load_corpus(path: str | Path) -> tuple[list[Item], str]:
    source = Path(path)
    items: list[Item] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        items.append(Item(
            item_id=row["id"], klass=row["class"], task=row["task"], gold=row["gold"],
            checker=row["checker"], truth=row["truth"], features=row["features"], image=None,
        ))
    checksum = hashlib.sha256(source.read_bytes()).hexdigest()
    return items, checksum


def _sim_read(path_name: str, item: Item, registry: dict[str, Any]) -> Reading:
    """Return fixture outcomes; no model or image is executed here."""
    t = item.truth
    price = float(registry[path_name]["price_per_image"])
    if path_name == "ocr":
        if item.klass == "printed_text":
            return Reading(t["text"], "field", 0.93, price, 0.02, True)
        if item.klass == "degraded":
            return Reading("AMT-??", "field", 0.42, price, 0.03, False)
        return Reading("<noise>", None, 0.20, price, 0.02, False)
    if path_name == "detector":
        if item.klass == "bounded_object":
            return Reading(t["label"], list(t["gold_box"]), 0.90, price, 0.05, True)
        return Reading("<no-object>", None, 0.25, price, 0.05, False)
    if path_name == "vlm":
        if item.klass == "open_visual":
            return Reading(t["answer"], "plot", 0.86, price, 0.40, bool(t["grounding_probe_changed"]))
        if item.klass == "printed_text":
            return Reading(t["text"], "field", 0.80, price, 0.40, True)
        if item.klass == "degraded":
            return Reading(t["text"], "field", 0.78, price, 0.42, True)
        if item.klass == "bounded_object":
            return Reading(t["label"], list(t["gold_box"]), 0.72, price, 0.40, True)
    raise ValueError(f"unknown path: {path_name}")


def estimate_route(item: Item, config: dict[str, Any]) -> RouteEstimate:
    """Estimate path suitability without executing readers or using item.klass.

    In the simulator, features are authored stand-ins for observable image
    measurements. A real adapter must compute them from pixels/task metadata.
    """
    f = item.features
    text_density = float(f["text_density"])
    blur = float(f["blur"])
    objectness = float(f["objectness"])
    chartness = float(f["chartness"])
    scores = {
        "ocr": max(0.01, text_density * (1 - blur)),
        "detector": max(0.01, objectness),
        "vlm": max(0.01, chartness, blur * text_density, 0.55 * text_density),
    }
    return RouteEstimate(scores, float(config["router_estimator_cost"]),
                         float(config["router_estimator_latency"]))


def verify(item: Item, reading: Reading) -> bool:
    checker = CHECKERS.get(item.checker)
    if checker is None:
        raise ValueError(f"unknown checker {item.checker!r}")
    return bool(checker(reading.answer, item.gold, reading.region, item.truth))


def evaluate(item: Item, reading: Reading) -> dict[str, Any]:
    label_correct = verify(item, reading)
    grounded = bool(reading.grounding_probe_changed)
    return {
        "label_correct": label_correct,
        "grounded": grounded,
        "correct": bool(label_correct and grounded),
        "cost": float(reading.cost),
        "latency": float(reading.latency),
    }


class Harness:
    def __init__(self, config: dict[str, Any], registry: dict[str, Any], items: list[Item]) -> None:
        if config.get("backend") != "simulator":
            raise RuntimeError("real backend requires OCR/detector/VLM adapters and a real masking probe")
        self.config, self.registry, self.items = config, registry, items
        self.calibrators: dict[str, Temperature] = {}
        self.calibrated = False

    def read(self, path_name: str, item: Item) -> Reading:
        return _sim_read(path_name, item, self.registry)

    def split(self) -> tuple[list[int], list[int]]:
        indexes = list(range(len(self.items)))
        random.Random(int(self.config["seed"])).shuffle(indexes)
        cut = int(len(indexes) * float(self.config["cal_split"]))
        if cut <= 0 or cut >= len(indexes):
            raise ValueError("cal_split must leave non-empty calibration and evaluation sets")
        return indexes[:cut], indexes[cut:]

    def calibrate(self, calibration_indexes: Iterable[int]) -> None:
        indexes = list(calibration_indexes)
        for path_name in PATHS:
            scores, labels = [], []
            for index in indexes:
                item = self.items[index]
                estimate = estimate_route(item, self.config)
                reading = self.read(path_name, item)
                scores.append(estimate.raw_scores[path_name])
                labels.append(evaluate(item, reading)["correct"])
            self.calibrators[path_name] = Temperature().fit(scores, labels)
        self.calibrated = True

    def route(self, item: Item) -> tuple[str, float, RouteEstimate]:
        if not self.calibrated:
            raise RuntimeError("AC3: refuse to route before calibration")
        estimate = estimate_route(item, self.config)
        calibrated_scores = {p: self.calibrators[p].apply(estimate.raw_scores[p]) for p in PATHS}
        best_path = max(PATHS, key=lambda p: calibrated_scores[p])
        best_confidence = calibrated_scores[best_path]
        if best_confidence < float(self.config["conf_floor"]):
            return "escalate", best_confidence, estimate
        bars = self.registry["path_quality_bar"]
        eligible = [p for p in PATHS if calibrated_scores[p] >= float(bars[p])]
        if not eligible:
            return "escalate", best_confidence, estimate
        chosen = min(eligible, key=lambda p: float(self.registry[p]["price_per_image"]))
        return chosen, calibrated_scores[chosen], estimate

    def run(self, evaluation_indexes: Iterable[int]) -> list[dict[str, Any]]:
        trials: list[dict[str, Any]] = []
        for index in evaluation_indexes:
            item = self.items[index]
            row: dict[str, Any] = {"item_id": item.item_id, "class": item.klass}
            try:
                chosen, confidence, estimate = self.route(item)
                row.update({
                    "router_path": chosen,
                    "router_conf": float(confidence),
                    "route_estimator_cost": estimate.cost,
                    "route_estimator_latency": estimate.latency,
                })
                if chosen == "escalate":
                    row.update({
                        "router_label_correct": False, "router_grounded": False,
                        "router_correct": False, "selected_reader_cost": 0.0,
                        "selected_reader_latency": 0.0, "router_cost": estimate.cost,
                        "router_latency": estimate.latency, "escalated": True,
                    })
                else:
                    reading = self.read(chosen, item)  # exactly one reader execution
                    result = evaluate(item, reading)
                    row.update({f"router_{k}": v for k, v in result.items()})
                    row.update({
                        "selected_reader_cost": reading.cost,
                        "selected_reader_latency": reading.latency,
                        "router_cost": estimate.cost + reading.cost,
                        "router_latency": estimate.latency + reading.latency,
                        "escalated": False,
                    })
                for baseline in PATHS:
                    result = evaluate(item, self.read(baseline, item))
                    row.update({f"{baseline}_{k}": v for k, v in result.items()})
            except Exception as exc:
                row["error"] = f"{type(exc).__name__}: {exc}"
            trials.append(row)
        return trials


def cost_per_correct(rows: list[dict[str, Any]], prefix: str) -> float:
    correct = sum(bool(row[f"{prefix}_correct"]) for row in rows)
    return sum(float(row[f"{prefix}_cost"]) for row in rows) / correct if correct else math.inf


def quality(rows: list[dict[str, Any]], prefix: str) -> float:
    return statistics.fmean(bool(row[f"{prefix}_correct"]) for row in rows) if rows else 0.0


def make_scorecard(trials: list[dict[str, Any]], expected_count: int,
                   calibrated: bool) -> tuple[dict[str, Any], dict[str, bool]]:
    prefixes = ("router",) + PATHS
    scorecard: dict[str, Any] = {}
    for prefix in prefixes:
        per_class = {}
        for klass in CLASSES:
            rows = [row for row in trials if row.get("class") == klass and "error" not in row]
            per_class[klass] = {
                "quality": quality(rows, prefix),
                "cost_per_correct": cost_per_correct(rows, prefix),
                "mean_latency": statistics.fmean(float(r[f"{prefix}_latency"]) for r in rows) if rows else math.inf,
            }
        scorecard[prefix] = {
            "quality": quality(trials, prefix),
            "cost_per_correct": cost_per_correct(trials, prefix),
            "per_class": per_class,
        }

    oracle_matches = 0
    eligible_for_accuracy = 0
    for row in trials:
        if "error" in row:
            continue
        correct_paths = [p for p in PATHS if row[f"{p}_correct"]]
        if correct_paths:
            oracle = min(correct_paths, key=lambda p: float(row[f"{p}_cost"]))
            eligible_for_accuracy += 1
            oracle_matches += row["router_path"] == oracle
    scorecard["router"]["routing_accuracy"] = oracle_matches / eligible_for_accuracy if eligible_for_accuracy else 0.0

    required_router = {
        "router_path", "router_conf", "route_estimator_cost", "route_estimator_latency",
        "selected_reader_cost", "selected_reader_latency", "router_cost", "router_latency",
        "router_label_correct", "router_grounded", "router_correct",
    }
    required_baseline = {f"{p}_{field}" for p in PATHS
                         for field in ("cost", "latency", "label_correct", "grounded", "correct")}
    complete = len(trials) == expected_count and all("error" not in row for row in trials)
    metered = complete and all(required_router | required_baseline <= row.keys() for row in trials)
    grounding = complete and all(
        not row[f"{prefix}_correct"] or row[f"{prefix}_grounded"]
        for row in trials for prefix in prefixes
    ) and all(
        not (row[f"{prefix}_label_correct"] and not row[f"{prefix}_grounded"] and row[f"{prefix}_correct"])
        for row in trials for prefix in prefixes
    )
    best_quality = max(scorecard[p]["quality"] for p in PATHS)
    quality_winners = [p for p in PATHS if scorecard[p]["quality"] >= best_quality - 1e-12]
    reference_cpc = min(scorecard[p]["cost_per_correct"] for p in quality_winners)
    baseline_beating = (scorecard["router"]["quality"] >= best_quality - 1e-12 and
                        scorecard["router"]["cost_per_correct"] <= reference_cpc + 1e-12)
    acceptance = {
        "AC1_completeness": complete,
        "AC2_metering": metered,
        "AC3_calibration": bool(calibrated),
        "AC4_grounding": grounding,
        "AC5_quality_cost_frontier": baseline_beating,
    }
    scorecard["reference_baseline"] = {
        "best_quality": best_quality,
        "quality_winners": quality_winners,
        "cost_per_correct": reference_cpc,
    }
    return scorecard, acceptance


def run(config_path: str | Path = "config.json") -> dict[str, Any]:
    config_path = Path(config_path).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    base = config_path.parent
    registry = json.loads((base / config["registry_path"]).read_text(encoding="utf-8"))
    items, checksum = load_corpus(base / config["corpus_path"])
    harness = Harness(config, registry, items)
    calibration_indexes, evaluation_indexes = harness.split()
    harness.calibrate(calibration_indexes)
    trials = harness.run(evaluation_indexes)
    scorecard, acceptance = make_scorecard(trials, len(evaluation_indexes), harness.calibrated)
    record = {
        "date": time.strftime("%Y-%m-%d"),
        "backend": config["backend"],
        "evidence_scope": "deterministic simulation; no images or models executed",
        "corpus_checksum_sha256": checksum,
        "seed": config["seed"],
        "calibration_items": len(calibration_indexes),
        "evaluation_items": len(evaluation_indexes),
        "temperatures": {p: harness.calibrators[p].value for p in PATHS},
        "acceptance": acceptance,
        "scorecard": scorecard,
    }
    output_dir = (base / config["runs_dir"]).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{record['date']}_modality_router_simulation.json"
    def json_safe(value: Any) -> Any:
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if isinstance(value, dict):
            return {key: json_safe(item) for key, item in value.items()}
        if isinstance(value, list):
            return [json_safe(item) for item in value]
        return value

    output.write_text(json.dumps(json_safe(record), indent=2, allow_nan=False), encoding="utf-8")
    record["output_path"] = str(output)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Chapter 13 deterministic modality-router demonstration")
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args()
    record = run(args.config)
    print(json.dumps({
        "evidence_scope": record["evidence_scope"],
        "calibration_items": record["calibration_items"],
        "evaluation_items": record["evaluation_items"],
        "acceptance": record["acceptance"],
        "router": record["scorecard"]["router"],
        "reference_baseline": record["scorecard"]["reference_baseline"],
        "output_path": record["output_path"],
    }, indent=2))


if __name__ == "__main__":
    main()
