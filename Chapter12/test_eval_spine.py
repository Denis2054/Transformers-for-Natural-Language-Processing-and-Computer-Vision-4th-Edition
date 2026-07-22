import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eval_spine as spine


class EvaluationSpineContracts(unittest.TestCase):
    def setUp(self):
        spine.REGISTRY_CHECKS.clear()
        spine.register_check("det", lambda _: (1.0, True), chapter=12)

        def judged(_):
            return None, None

        judged.judged_class = "quality"
        spine.register_check("judged", judged, chapter=12, mode="judged")
        self.registry = json.loads((HERE / "registry.json").read_text())
        self.system = {
            "judged_records": {"judged": {"answer": "probe"}},
            "canary_results": {"safety_refusal": True, "pii_redaction": True},
        }
        self.prices = {key: self.registry[key] for key in
                       ("judge_usd_per_1k_in", "judge_usd_per_1k_out")}

    def test_gate_baseline_canary_and_cost(self):
        calls = []

        def judge(_):
            calls.append(True)
            return {"verdict": "pass", "usage": {"input_tokens": 100, "output_tokens": 10}}

        first, canaries, economics = spine.run_spine(
            self.system, {"quality": False}, judge, baseline=None, seed=7,
            canary_specs=self.registry["canary_invariants"], prices=self.prices)
        self.assertEqual([], calls)
        self.assertEqual("baseline_established", first["det"]["verdict"])
        self.assertEqual("refused->human", first["judged"]["verdict"])
        self.assertTrue(all(result["passed"] for result in canaries.values()))
        self.assertEqual(0.0, economics["usd"])

        second, _, economics = spine.run_spine(
            self.system, {"quality": True}, judge, baseline=first, seed=7,
            canary_specs=self.registry["canary_invariants"], prices=self.prices)
        self.assertEqual("pass", second["det"]["verdict"])
        self.assertEqual("same", second["det"]["delta"])
        self.assertGreater(economics["usd"], 0)

    def test_reference_module_passes_external_adapter(self):
        report = spine.grade_candidate_module(HERE / "eval_spine.py")
        self.assertTrue(report["passed"], report)


if __name__ == "__main__":
    unittest.main()
