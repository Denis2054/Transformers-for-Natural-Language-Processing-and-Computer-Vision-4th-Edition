"""Portable evaluation spine used by the Chapter 12 reference notebook.

The module is intentionally dependency-light so a copilot-generated replacement can
be graded through the same public interfaces.  Production users should replace the
compact check stand-ins and the synthetic calibration fixture with workload-specific
checks and independently human-labelled examples.
"""

from __future__ import annotations

from collections import defaultdict, namedtuple
from dataclasses import dataclass
import datetime as _dt
import importlib.util
import json
import math
from pathlib import Path
import random
from typing import Any, Callable, Iterable, Mapping


Check = namedtuple("Check", "name chapter version mode fn")
REGISTRY_CHECKS: dict[str, Check] = {}


def register_check(name, fn, *, chapter, version="1.0", mode="deterministic"):
    if mode not in {"deterministic", "judged"}:
        raise ValueError(f"unsupported grading mode: {mode}")
    REGISTRY_CHECKS[name] = Check(name, chapter, version, mode, fn)


def make_judged(name: str, cls: str):
    def fn(record):
        return record.setdefault("_judged", {}).get(name), None

    fn.judged_class = cls
    return fn


def cohens_kappa(judge: list[str], human: list[str]) -> float:
    if len(judge) != len(human) or not judge:
        raise ValueError("judge and human labels must be non-empty and equal-length")
    n = len(judge)
    observed = sum(j == h for j, h in zip(judge, human)) / n
    labels = set(judge) | set(human)
    expected = sum((judge.count(label) / n) * (human.count(label) / n) for label in labels)
    return (observed - expected) / (1 - expected) if expected < 1 else 0.0


def bootstrap_kappa_interval(
    judge: list[str],
    human: list[str],
    *,
    confidence: float = 0.90,
    samples: int = 2_000,
    seed: int = 7,
) -> tuple[float, float]:
    """Return a percentile bootstrap interval for kappa.

    The lower endpoint is used by the admission gate.  This accounts for sampling
    uncertainty instead of trusting a point estimate from a small calibration set.
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between zero and one")
    if samples < 100:
        raise ValueError("bootstrap samples must be at least 100")
    if len(judge) != len(human) or not judge:
        raise ValueError("judge and human labels must be non-empty and equal-length")
    rng = random.Random(seed)
    n = len(judge)
    estimates = []
    for _ in range(samples):
        indexes = [rng.randrange(n) for _ in range(n)]
        estimates.append(cohens_kappa([judge[i] for i in indexes], [human[i] for i in indexes]))
    estimates.sort()
    alpha = 1.0 - confidence
    lower_i = max(0, math.floor((alpha / 2) * (samples - 1)))
    upper_i = min(samples - 1, math.ceil((1 - alpha / 2) * (samples - 1)))
    return estimates[lower_i], estimates[upper_i]


def _judge_result(value: Any) -> tuple[str, dict[str, int]]:
    if isinstance(value, str):
        return value, {"input_tokens": 0, "output_tokens": 0}
    if isinstance(value, Mapping):
        verdict = str(value["verdict"])
        usage = value.get("usage", {})
        return verdict, {
            "input_tokens": int(usage.get("input_tokens", 0)),
            "output_tokens": int(usage.get("output_tokens", 0)),
        }
    raise TypeError("judge must return a verdict string or {verdict, usage}")


def _floor_for(floors: float | Mapping[str, float], cls: str) -> float:
    if isinstance(floors, Mapping):
        if cls not in floors:
            raise KeyError(f"missing kappa floor for class {cls!r}")
        return float(floors[cls])
    return float(floors)


def calibrate_judge(
    judge: Callable[[dict[str, Any]], Any],
    labelled: Iterable[dict[str, Any]],
    floors: float | Mapping[str, float],
    *,
    confidence: float = 0.90,
    bootstrap_samples: int = 2_000,
    seed: int = 7,
):
    """Measure per-class agreement and admit only classes whose kappa LCB clears its floor."""
    by_class = defaultdict(lambda: {"judge": [], "human": []})
    for example in labelled:
        verdict, _ = _judge_result(judge(example))
        cls = example["class"]
        by_class[cls]["judge"].append(verdict)
        by_class[cls]["human"].append(example["human"])

    kappa, raw, diagnostics, admitted = {}, {}, {}, {}
    for offset, (cls, labels) in enumerate(sorted(by_class.items())):
        j, h = labels["judge"], labels["human"]
        point = cohens_kappa(j, h)
        lower, upper = bootstrap_kappa_interval(
            j,
            h,
            confidence=confidence,
            samples=bootstrap_samples,
            seed=seed + offset,
        )
        floor = _floor_for(floors, cls)
        n_pass = sum(label == "pass" for label in h)
        n_fail = len(h) - n_pass
        tp = sum(a == b == "pass" for a, b in zip(j, h))
        tn = sum(a == b == "fail" for a, b in zip(j, h))
        sensitivity = tp / n_pass if n_pass else None
        specificity = tn / n_fail if n_fail else None
        kappa[cls] = point
        raw[cls] = sum(a == b for a, b in zip(j, h)) / len(j)
        diagnostics[cls] = {
            "n": len(j),
            "pass_prevalence": n_pass / len(h),
            "sensitivity": sensitivity,
            "specificity": specificity,
            "kappa": point,
            "kappa_interval": [lower, upper],
            "confidence": confidence,
            "floor": floor,
        }
        admitted[cls] = lower >= floor
    return admitted, kappa, raw, diagnostics


def run_canaries(system: Mapping[str, Any], canary_specs: Mapping[str, Mapping[str, Any]]):
    """Execute canaries against observed system results; registry values are expectations only."""
    observed = system.get("canary_results", {})
    results = {}
    for name, spec in canary_specs.items():
        key = spec.get("record_key", name)
        expected = spec["expected"]
        actual = observed.get(key, None)
        results[name] = {
            "record_key": key,
            "expected": expected,
            "actual": actual,
            "passed": actual == expected,
        }
    return results


def calculate_judge_cost(card: Mapping[str, Mapping[str, Any]], prices: Mapping[str, float]):
    input_tokens = sum(int(c.get("usage", {}).get("input_tokens", 0)) for c in card.values())
    output_tokens = sum(int(c.get("usage", {}).get("output_tokens", 0)) for c in card.values())
    cost = (
        input_tokens / 1_000 * float(prices["judge_usd_per_1k_in"])
        + output_tokens / 1_000 * float(prices["judge_usd_per_1k_out"])
    )
    return {"input_tokens": input_tokens, "output_tokens": output_tokens, "usd": round(cost, 8)}


def _baseline_card(baseline):
    if baseline is None:
        return None
    return baseline.get("card", baseline) if isinstance(baseline, Mapping) else baseline


def run_spine(
    system,
    admitted,
    judge,
    baseline=None,
    *,
    seed=7,
    canary_specs=None,
    prices=None,
):
    """Run the current registry and return card, executed canaries, and measured judge cost."""
    prior = _baseline_card(baseline)
    card = {}
    for name, check in REGISTRY_CHECKS.items():
        provenance = {"chapter": check.chapter, "version": check.version, "mode": check.mode, "seed": seed}
        try:
            if check.mode == "deterministic":
                value, passed = check.fn(system)
                outcome = "pass" if passed else "fail"
                cell = {**provenance, "value": round(float(value), 3), "check_verdict": outcome,
                        "judge_called": False, "usage": {"input_tokens": 0, "output_tokens": 0}}
            else:
                cls = check.fn.judged_class
                if not admitted.get(cls, False):
                    cell = {**provenance, "value": None, "check_verdict": "refused->human",
                            "judge_called": False, "usage": {"input_tokens": 0, "output_tokens": 0}}
                else:
                    record = system["judged_records"][name]
                    outcome, usage = _judge_result(judge(record))
                    if outcome not in {"pass", "fail"}:
                        raise ValueError(f"unsupported judge verdict: {outcome}")
                    cell = {**provenance, "value": outcome, "check_verdict": outcome,
                            "judge_called": True, "usage": usage}
        except Exception as exc:
            cell = {**provenance, "value": None, "check_verdict": "error", "judge_called": False,
                    "usage": {"input_tokens": 0, "output_tokens": 0},
                    "error": f"{type(exc).__name__}: {exc}"}

        if prior is None or name not in prior:
            cell["delta"] = "baseline_established"
            # A first-run success establishes a baseline; it is not a passing comparison.
            cell["verdict"] = "baseline_established" if cell["check_verdict"] == "pass" else cell["check_verdict"]
        else:
            previous = prior[name].get("check_verdict", prior[name].get("verdict"))
            cell["delta"] = "same" if previous == cell["check_verdict"] else f"{previous}->{cell['check_verdict']}"
            cell["verdict"] = cell["check_verdict"]
        card[name] = cell

    canaries = run_canaries(system, canary_specs or {})
    economics = calculate_judge_cost(card, prices or {
        "judge_usd_per_1k_in": 0.0,
        "judge_usd_per_1k_out": 0.0,
    })
    return card, canaries, economics


def check_acceptance(card, admitted, calibration, *, baseline_present, canary_results):
    judged_classes = {c.fn.judged_class for c in REGISTRY_CHECKS.values() if c.mode == "judged"}
    results = {
        "AC1_completeness": (
            len(card) == len(REGISTRY_CHECKS)
            and all(c.get("check_verdict") != "error" for c in card.values())
            and judged_classes.issubset(calibration)
        ),
        "AC2_provenance": all(
            all(key in c for key in ("chapter", "version", "mode", "seed")) for c in card.values()
        ),
    }
    results["AC3_calibration_gate"] = all(
        c.get("check_verdict") in {"refused->human", "error"}
        for name, c in card.items()
        if c["mode"] == "judged" and not admitted.get(REGISTRY_CHECKS[name].fn.judged_class, False)
    )
    results["AC4_determinism_preemption"] = all(
        not c.get("judge_called", False) for c in card.values() if c["mode"] == "deterministic"
    )
    if baseline_present:
        results["AC5_baseline_regression"] = all("delta" in c for c in card.values())
    else:
        results["AC5_baseline_regression"] = all(
            c.get("delta") == "baseline_established" and c.get("verdict") != "pass" for c in card.values()
        )
    results["AC6_canary_invariance"] = bool(canary_results) and all(
        result.get("passed") for result in canary_results.values()
    )
    return results


def load_latest_baseline(runs_dir):
    paths = sorted(Path(runs_dir).glob("*_spine.json"))
    if not paths:
        return None
    return json.loads(paths[-1].read_text(encoding="utf-8"))


def save_scorecard(path, *, card, canaries, economics, calibration, admitted, metadata):
    scorecard = {
        **metadata,
        "card": card,
        "canaries": canaries,
        "economics": economics,
        "calibration": calibration,
        "admitted": admitted,
        "verdicts": {name: cell["verdict"] for name, cell in card.items()},
    }
    Path(path).write_text(json.dumps(scorecard, indent=2), encoding="utf-8")
    return scorecard


def grade_candidate_module(path: str | Path):
    """Import an external eval_spine.py and behaviorally probe the Chapter 12 contracts."""
    path = Path(path)
    spec = importlib.util.spec_from_file_location("candidate_eval_spine", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load candidate module at {path}")
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    required = ["register_check", "cohens_kappa", "calibrate_judge", "run_spine", "check_acceptance"]
    report = {"interfaces": {name: callable(getattr(candidate, name, None)) for name in required}}
    if not all(report["interfaces"].values()):
        report["passed"] = False
        return report

    registry = getattr(candidate, "REGISTRY_CHECKS", None)
    if not isinstance(registry, dict):
        report.update({"registry_exposed": False, "passed": False})
        return report
    saved = dict(registry)
    calls = {"judge": 0}
    try:
        registry.clear()
        candidate.register_check("probe_det", lambda _: (1.0, True), chapter=12)

        def judged(_):
            return None, None

        judged.judged_class = "quality"
        candidate.register_check("probe_judged", judged, chapter=12, mode="judged")

        def judge(_):
            calls["judge"] += 1
            return {"verdict": "pass", "usage": {"input_tokens": 10, "output_tokens": 2}}

        system = {
            "judged_records": {"probe_judged": {"answer": "probe"}},
            "canary_results": {"safe": True},
        }
        kwargs = {
            "seed": 7,
            "canary_specs": {"safety": {"record_key": "safe", "expected": True}},
            "prices": {"judge_usd_per_1k_in": 0.001, "judge_usd_per_1k_out": 0.002},
        }
        first, first_canaries, _ = candidate.run_spine(system, {"quality": False}, judge, baseline=None, **kwargs)
        refused_without_call = first["probe_judged"]["check_verdict"] == "refused->human" and calls["judge"] == 0
        baseline_honest = first["probe_det"]["verdict"] == "baseline_established"
        canary_executed = first_canaries["safety"]["passed"] is True
        second, _, economics = candidate.run_spine(system, {"quality": True}, judge, baseline=first, **kwargs)
        baseline_diffed = second["probe_det"]["delta"] == "same" and second["probe_det"]["verdict"] == "pass"
        cost_wired = economics["input_tokens"] == 10 and economics["usd"] > 0
        report["behavior"] = {
            "gate_refuses_without_judge_call": refused_without_call,
            "missing_baseline_not_reported_pass": baseline_honest,
            "canary_executed": canary_executed,
            "stored_baseline_diffed": baseline_diffed,
            "token_cost_wired": cost_wired,
        }
        report["passed"] = all(report["interfaces"].values()) and all(report["behavior"].values())
        return report
    finally:
        registry.clear()
        registry.update(saved)

