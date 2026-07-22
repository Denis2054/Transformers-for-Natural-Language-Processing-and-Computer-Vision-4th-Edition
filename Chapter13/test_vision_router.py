import json
import unittest
from pathlib import Path

import vision_router as vr


ROOT = Path(__file__).parent


class RouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / "config.json").read_text())
        cls.registry = json.loads((ROOT / "registry.json").read_text())
        cls.items, _ = vr.load_corpus(ROOT / "corpus_v1.jsonl")

    def make_harness(self):
        harness = vr.Harness(self.config, self.registry, self.items)
        cal, run = harness.split()
        harness.calibrate(cal)
        return harness, run

    def test_route_does_not_read_evaluation_class(self):
        harness, run = self.make_harness()
        item = self.items[run[0]]
        twin = vr.Item(item.item_id, "deliberately_wrong_label", item.task,
                       item.gold, item.checker, item.truth, item.features)
        self.assertEqual(harness.route(item)[0], harness.route(twin)[0])

    def test_router_executes_one_selected_reader_and_meters_estimator(self):
        harness, run = self.make_harness()
        calls = []
        original = harness.read
        harness.read = lambda path, item: (calls.append(path), original(path, item))[1]
        chosen, _, estimate = harness.route(self.items[run[0]])
        self.assertEqual(calls, [])
        reading = harness.read(chosen, self.items[run[0]])
        self.assertEqual(len(calls), 1)
        self.assertGreater(estimate.cost, 0)
        self.assertGreater(estimate.cost + reading.cost, reading.cost)

    def test_default_run_passes_enforced_acceptance(self):
        record = vr.run(ROOT / "config.json")
        self.assertTrue(all(record["acceptance"].values()), record["acceptance"])
        self.assertEqual(record["backend"], "simulator")
        self.assertIn("no images or models executed", record["evidence_scope"])

    def test_real_backend_is_refused_without_adapters(self):
        config = dict(self.config, backend="real")
        with self.assertRaises(RuntimeError):
            vr.Harness(config, self.registry, self.items)


if __name__ == "__main__":
    unittest.main()
