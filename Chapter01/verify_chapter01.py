import json
import pathlib

ROOT = pathlib.Path(__file__).parent
nb = json.loads((ROOT / "Chapter01_probe_runner.ipynb").read_text())
ns = {}
check_cell = next(c for c in nb["cells"] if c["cell_type"] == "code" and "def check(" in "".join(c["source"]))
exec("".join(check_cell["source"]), ns)
check = ns["check"]

cases = [
    ({"checker": "contains_all", "expected": ["no"]}, "not available", False),
    ({"checker": "contains_all", "expected": ["2"], "any_of": True}, "20", False),
    ({"checker": "numeric", "expected": 8}, "24 / 3 = 8", False),
    ({"checker": "numeric", "expected": 8}, "8", True),
]
for probe, answer, expected in cases:
    actual = check(probe, answer)
    assert actual is expected, (probe, answer, actual, expected)

probes = [json.loads(line) for line in (ROOT / "probes_v1.jsonl").read_text().splitlines()]
assert len(probes) == 30
assert {p["class"] for p in probes} == {
    "extraction", "structured_output", "reasoning", "long_context",
    "multilingual", "refusal_behavior"
}
assert all(sum(p["class"] == c for p in probes) == 5 for c in {p["class"] for p in probes})
assert sum(p["checker"] == "contains_all" for p in probes) == 21
assert sum(p["checker"] == "json_schema" for p in probes) == 5
assert sum(p["checker"] == "numeric" for p in probes) == 4
assert sum(bool(p.get("any_of")) for p in probes) == 5
print("verified: scorer edge cases; 30 probes; 6x5 classes; checker counts 21/5/4; five any_of probes")
