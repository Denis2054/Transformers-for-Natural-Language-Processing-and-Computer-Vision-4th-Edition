"""
build_context_probes.py  -  one-time authoring script for context_probes_v1.jsonl

Why this lives outside the harness
----------------------------------
The gold-standard discipline of this book keeps *authoring* (the code that
mints the golden set) separate from the *harness* (the code that loads and
scores it). The harness must never regenerate the suite it grades: if the
generator ran inside the notebook, a silent edit to the generator would
silently move the yardstick, and every historical scorecard would compare
against a different ruler without anyone noticing. So the suite is authored
here, once, written to a checksum-pinned JSONL file, committed to the repo,
and thereafter only *loaded* by context_assembler.ipynb.

This script emits exactly the three tasks that were previously inlined as the
`RAW_SUITE` literal in the notebook, verbatim and in the same order. It writes
only source data (query, cls, gold, required, sources[id/stream/text]); the
per-source `tokens` count is derived at load time by count_tokens and is NOT
stored here, so the pinned checksum is a fact about the task data and not about
whichever tokenizer happened to load.

Run:  python authoring/build_context_probes.py
Out:  context_probes_v1.jsonl  (+ prints the SHA-256 checksum used to pin it)
"""

import hashlib
import json
import pathlib

# --- The golden set, verbatim from the notebook's former RAW_SUITE literal. ---
RAW_SUITE = [
    {
        "query": "What is the warranty period for the X200 pump?",
        "cls": "single_fact",
        "gold": "24 months",
        "required": ["s_warranty"],
        "sources": [
            {"id": "s_warranty", "stream": "retrieved", "text": "The X200 pump carries a warranty period of 24 months from date of purchase."},
            {"id": "d_specs", "stream": "retrieved", "text": "The X200 pump delivers 40 litres per minute at 3 bar and weighs 5 kilograms."},
            {"id": "d_shipping", "stream": "retrieved", "text": "Orders of the X200 pump ship within three business days from the regional depot."},
        ],
    },
    {
        "query": "Is customer Acme eligible for the loyalty discount this quarter?",
        "cls": "multi_fact",
        "gold": "yes",
        "required": ["s_acme_tier", "s_policy"],
        "sources": [
            {"id": "s_acme_tier", "stream": "memory", "text": "Customer Acme is on the gold tier with spend of 82000 this quarter."},
            {"id": "s_policy", "stream": "instructions", "text": "Policy: gold tier customers with quarterly spend above 50000 are eligible for the loyalty discount."},
            {"id": "d_contact", "stream": "memory", "text": "Acme primary contact is in the procurement department."},
            {"id": "d_history", "stream": "retrieved", "text": "Acme first purchased from us four years ago and renews annually."},
        ],
    },
    {
        "query": "Given the order total, does it clear free shipping, and if so what is the dispatch SLA?",
        "cls": "chained",
        "gold": "free shipping, 2 day dispatch",
        "required": ["s_total", "s_threshold", "s_sla"],
        "sources": [
            {"id": "s_total", "stream": "tools", "text": "Tool result: order subtotal is 340 dollars across 6 line items."},
            {"id": "s_threshold", "stream": "instructions", "text": "Policy: orders at or above 250 dollars qualify for free shipping."},
            {"id": "s_sla", "stream": "retrieved", "text": "Free shipping orders are dispatched within a 2 day SLA."},
            {"id": "d_promo", "stream": "retrieved", "text": "A seasonal promotion offered gift wrapping last winter."},
        ],
    },
]

# Fixed, explicit key order so the emitted bytes (and thus the checksum) are
# stable and reviewable regardless of dict insertion order elsewhere.
_TASK_KEYS = ["query", "cls", "gold", "required", "sources"]
_SRC_KEYS = ["id", "stream", "text"]


def _canonical_task(t):
    return {
        **{k: t[k] for k in _TASK_KEYS if k != "sources"},
        "sources": [{k: s[k] for k in _SRC_KEYS} for s in t["sources"]],
    }


def build(out_path="context_probes_v1.jsonl"):
    out = pathlib.Path(out_path)
    with out.open("w", encoding="utf-8") as f:
        for t in RAW_SUITE:
            f.write(json.dumps(_canonical_task(t), ensure_ascii=False) + "\n")
    checksum = hashlib.sha256(out.read_bytes()).hexdigest()[:12]
    return out, checksum


if __name__ == "__main__":
    out, checksum = build()
    n = sum(1 for _ in out.open())
    print(f"wrote {n} tasks to {out}  |  checksum {checksum}")
    for t in RAW_SUITE:
        print("  ", t["cls"].ljust(11), "| sources:", len(t["sources"]), "| required:", t["required"])
