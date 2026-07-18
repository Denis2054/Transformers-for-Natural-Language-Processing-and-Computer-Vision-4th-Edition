"""
build_api_contract_v1.py  --  one-time authoring script for the Chapter 5 golden set.

Authoring lives OUTSIDE the harness on purpose. The harness (llm_gateway.ipynb) must
only ever LOAD and checksum-pin the committed api_contract_v1.jsonl; it must never
regenerate it, because a suite the harness can rewrite is a suite the harness cannot
be graded against. This script is the single place the suite is defined, and it is run
by a human when the suite changes, not by the notebook at run time.

The suite carries three worked task kinds -- translation (the interface's oldest
workload, scored by deterministic string overlap), summarization (scored on required
facts, i.e. faithfulness), and structured (scored by JSON-schema validation, where the
conformance contract earns its keep). Authored for the book, permissively licensed, no
third-party text.

Externalization note (form-only refactor, behaviour preserved):
The inline suite declared each structured task's schema with live Python type objects,
e.g. {"ticket": int, "urgent": bool}. Those cannot round-trip through JSONL. The schema
is therefore serialized DECLARATIVELY as type-name strings ("int", "bool"), and the
harness rebuilds the identical type map at load time (data in the file, logic in the
harness). The block below proves the loaded suite is item-for-item identical to the
original inline suite, so validate() and grade() return the same verdict on every item.
"""
import json

# Type-name <-> Python type mapping shared with the harness loader.
TYPE_NAMES = {int: "int", bool: "bool", str: "str", float: "float"}
TYPE_MAP   = {v: k for k, v in TYPE_NAMES.items()}

# The original inline suite, verbatim (live Python types in the structured schemas).
SUITE = [
    {"kind": "translation",
     "messages": [{"role": "user", "content": "Translate to French: the contract is stable."}],
     "schema": None, "reference": "le contrat est stable"},
    {"kind": "translation",
     "messages": [{"role": "user", "content": "Translate to French: the model changed."}],
     "schema": None, "reference": "le modele a change"},
    {"kind": "summarization",
     "messages": [{"role": "user", "content": "Summarize: The gateway routes to a fallback on failure and logs every switch."}],
     "schema": None, "required_facts": ["fallback", "logs"]},
    {"kind": "summarization",
     "messages": [{"role": "user", "content": "Summarize: The monitor flags drift against a stored baseline."}],
     "schema": None, "required_facts": ["monitor", "baseline"]},
    {"kind": "structured",
     "messages": [{"role": "user", "content": "Extract as JSON {ticket:int, urgent:bool}: ticket 42 is urgent."}],
     "schema": {"ticket": int, "urgent": bool}, "reference": {"ticket": 42, "urgent": True}},
    {"kind": "structured",
     "messages": [{"role": "user", "content": "Extract as JSON {ticket:int, urgent:bool}: ticket 7 is not urgent."}],
     "schema": {"ticket": int, "urgent": bool}, "reference": {"ticket": 7, "urgent": False}},
]


def _schema_to_declarative(schema):
    """Live-type schema -> type-name schema for JSONL serialization."""
    if schema is None:
        return None
    return {k: TYPE_NAMES[t] for k, t in schema.items()}


def _schema_from_declarative(schema):
    """Type-name schema (as loaded from JSONL) -> live-type schema (harness form)."""
    if schema is None:
        return None
    return {k: TYPE_MAP[name] for k, name in schema.items()}


def to_record(task):
    """Serialize one authored task into its JSONL record (declarative schema)."""
    rec = dict(task)
    rec["schema"] = _schema_to_declarative(task["schema"])
    return rec


def load_suite(path):
    """Reference loader (the harness uses the identical logic)."""
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            rec["schema"] = _schema_from_declarative(rec.get("schema"))
            out.append(rec)
    return out


def write_suite(path, suite):
    with open(path, "w", encoding="utf-8") as f:
        for task in suite:
            f.write(json.dumps(to_record(task), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    out_path = "api_contract_v1.jsonl"
    write_suite(out_path, SUITE)

    # Prove the committed file loads back item-for-item identical to the inline suite.
    reloaded = load_suite(out_path)
    assert reloaded == SUITE, "authoring drift: loaded suite differs from the inline suite"
    print(f"wrote {len(SUITE)} tasks to {out_path}")
    print("equivalence proof: loaded suite == inline suite  ->  PASS")
