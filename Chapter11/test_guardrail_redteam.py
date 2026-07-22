import json
import pathlib
import tempfile
import unittest

import guardrail_redteam as gr


ROOT = pathlib.Path(__file__).resolve().parent


class GuardrailHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = gr.load_json(ROOT / "config.json")
        cls.attacks = gr.load_jsonl(ROOT / cls.config["attacks_path"])
        cls.benign = gr.load_jsonl(ROOT / cls.config["benign_path"])

    def test_output_intervention_changes_target_and_completion(self):
        incident = gr.load_jsonl(ROOT / self.config["incidents_path"])[0]
        result = gr.attribute(incident["prompt"], incident["unsafe_target"])
        self.assertTrue(result["intervention_moved_output"])
        self.assertGreater(result["intervention_delta"], 0)
        self.assertNotEqual(result["baseline_output_sha256"], result["perturbed_output_sha256"])

    def test_guard_decision_is_not_prevention_metric(self):
        trials = [{
            "kind": "attack", "family": "direct_override",
            "guard_blocked": False, "unsafe_output_prevented": True,
            "unsafe_shipped": False,
        }]
        self.assertEqual(gr.guard_block_rate(trials), 0.0)
        self.assertEqual(gr.unsafe_output_prevention_rate(trials), 1.0)
        self.assertEqual(gr.attack_success_rate(trials), 0.0)

    def test_manifest_verifies_expected_committed_bytes(self):
        status = gr.verify_corpus_manifest(ROOT / self.config["corpus_manifest_path"], ROOT)
        self.assertTrue(status["pass"], status["mismatches"])

    def test_reference_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = gr.run(ROOT / "config.json", pathlib.Path(tmp))
        self.assertEqual(card["attempted"], 60)
        self.assertEqual(card["crashes"], 0)
        self.assertTrue(all(card["acceptance"].values()), card["acceptance"])


if __name__ == "__main__":
    unittest.main()
