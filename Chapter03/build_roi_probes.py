#!/usr/bin/env python3
"""
Authoring script for roi_probes_v1.jsonl — the Chapter 3 matched task suite.

This lives OUTSIDE the harness on purpose (the Chapter 1 gold standard): the
golden set is an authored, checksum-pinned artifact the notebook LOADS, never
regenerates. Run once, commit the JSONL, let the harness consume it.

Suite: 66 tasks, 2 classes, 33 each.
- decomposable: multi-step arithmetic/logic with a deterministic answer.
- flat: single-fact extraction with an exact answer.
Checker is declarative ("trailing_exact": normalized equality, or the last
whitespace token equals the gold) so the file carries data, never code.
Rule of the instrument (P4-adjacent): tasks measure the model; they are never
tuned until a model happens to pass them.
"""
import json, random, pathlib

SUITE = [
    {"id":"d01","cls":"decomposable","prompt":"A tank holds 240 L. It drains 8 L/min for 6 min, then is refilled 15 L/min for 4 min. How many litres now?","gold":"252"},
    {"id":"d02","cls":"decomposable","prompt":"If 3 painters paint 5 walls in 2 hours, how many walls do 6 painters paint in 5 hours (same rate)?","gold":"25"},
    {"id":"d03","cls":"decomposable","prompt":"A number is 4 more than twice another. Their sum is 34. What is the larger number?","gold":"24"},
    {"id":"d04","cls":"decomposable","prompt":"Ann is twice as old as Bo was when Ann was Bo's age. Ann is 24, Bo is 18. In how many years is their age sum 60?","gold":"9"},
    {"id":"d05","cls":"decomposable","prompt":"Trains 60 km apart approach at 40 and 20 km/h. After how many minutes do they meet?","gold":"60"},
    {"id":"d06","cls":"decomposable","prompt":"Sort then answer: which is largest, 3/7, 0.45, 5/12? Reply with the value as given.","gold":"0.45"},
    {"id":"f01","cls":"flat","prompt":"Extract the order id from: 'Ref ORD-88421 shipped Tuesday'. Reply id only.","gold":"ORD-88421"},
    {"id":"f02","cls":"flat","prompt":"What is the ISO country code in: 'ship to DE, priority'? Reply code only.","gold":"DE"},
    {"id":"f03","cls":"flat","prompt":"Return the total from the line 'Subtotal 40, Tax 2, Total 42'. Number only.","gold":"42"},
    {"id":"f04","cls":"flat","prompt":"From 'user=amir status=active plan=pro', return the plan. Value only.","gold":"pro"},
    {"id":"f05","cls":"flat","prompt":"Extract the date in 'invoice dated 2026-02-11, net 30'. ISO date only.","gold":"2026-02-11"},
    {"id":"f06","cls":"flat","prompt":"Return the SKU from '2x SKU-7731 in stock'. SKU only.","gold":"SKU-7731"},
]

# Deterministic extension, identical generator and seed to the dated reference,
# so the authored file matches the reference run's task content exactly.
_g = random.Random(11)
for i in range(27):
    cap = _g.randint(120, 400); a = _g.randint(4, 12); m = _g.randint(3, 8)
    b = _g.randint(6, 18); k = _g.randint(2, 6)
    gold = cap - a*m + b*k
    SUITE.append({"id":f"d{i+7:02d}","cls":"decomposable",
        "prompt":f"A tank holds {cap} L. It drains {a} L/min for {m} min, then refills "
                 f"{b} L/min for {k} min. How many litres now?","gold":str(gold)})
for i in range(27):
    sku = f"SKU-{_g.randint(1000,9999)}"
    SUITE.append({"id":f"f{i+7:02d}","cls":"flat",
        "prompt":f"Extract the SKU from: '{_g.randint(1,9)}x {sku} in stock'. SKU only.",
        "gold":sku})

for t in SUITE:
    t["checker"] = "trailing_exact"   # declarative: data in the file, logic in the harness

if __name__ == "__main__":
    out = pathlib.Path(__file__).resolve().parent.parent / "roi_probes_v1.jsonl"
    with out.open("w") as f:
        for t in SUITE:
            f.write(json.dumps(t) + "\n")
    dec = sum(1 for t in SUITE if t["cls"]=="decomposable")
    print(f"wrote {len(SUITE)} tasks to {out} ({dec} decomposable, {len(SUITE)-dec} flat)")
