"""Authoring script for the rag_contract_v1 corpus and golden set (Chapter 6).

Why this file is not in the notebook
------------------------------------
The harness must LOAD its golden set, never GENERATE it. A harness that builds its
own fixtures at run time cannot be checksum-pinned: every run is free to author a
slightly different set, and a scorecard that grades a set nobody can reproduce is
not evidence. So authoring happens here, once, offline, and the committed artifacts
(`rag_contract_corpus_v1.jsonl`, `rag_contract_v1.jsonl`) are what the notebook
downloads, checksums, and grades against.

The corpus text and the golden queries below are the reference set authored for the
book: permissively licensed, no third-party text, so the whole retrieval contract can
be exercised without a license question.

The `checker` field is the declarative form of what the harness's scorer must do. It
is data, not code: the notebook's harness owns the logic, this file owns the facts.

  - checker "span_in_passages": the query is answerable. The build passes when a gold
    support doc appears in the retrieved set AND the required span appears in the
    retrieved text AND the answerer did not abstain.
  - checker "abstain": the corpus supports no answer. The build passes only when the
    answerer abstains.

Run:  python authoring/build_rag_contract.py
Then commit the two .jsonl files and re-pin their checksums in the chapter.
"""

import hashlib
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent


# ----------------------------------------------------------------------------
# The corpus: eight product policy and guide documents authored for this book.
# ----------------------------------------------------------------------------
def build_corpus():
    return {
        "policy-returns": "Northwind Cloud accepts returns of physical appliance units within thirty days of delivery. Refunds are issued to the original payment method within ten business days. Software subscription fees are non-refundable once a billing period has started.",
        "policy-sla": "The Northwind Cloud service level agreement guarantees ninety-nine point nine percent monthly uptime for the Standard tier. If uptime falls below the guarantee, affected accounts receive a service credit equal to ten percent of the monthly fee for each full hour of downtime.",
        "policy-data": "Customer data in Northwind Cloud is stored in the region selected at account creation. Data does not leave its home region unless the customer enables cross-region replication. Backups are retained for thirty-five days and then permanently deleted.",
        "policy-support": "Standard tier support answers tickets within one business day. Priority tier support answers within two hours at any time. Phone support is available only to Enterprise tier accounts.",
        "policy-security": "All Northwind Cloud traffic is encrypted in transit using current transport security. Data at rest is encrypted with keys managed in the customer home region. Customers on the Enterprise tier may supply their own encryption keys.",
        "guide-quota": "Each Northwind Cloud project has a default quota of one hundred thousand API calls per day. Quota increases are requested from the project settings page and are approved automatically up to one million calls per day.",
        "guide-regions": "Northwind Cloud operates data regions in Frankfurt, Virginia, and Singapore. A project is pinned to one home region and cannot be moved after creation without a full data migration ticket.",
        "guide-billing": "Northwind Cloud bills monthly in arrears. Usage above the included allowance is charged at the metered rate listed on the pricing page. Invoices are available on the billing page on the first day of each month.",
    }


# ----------------------------------------------------------------------------
# The golden set: three query classes the harness reports separately.
#   single  - one passage is sufficient
#   multi   - the answer draws on more than one passage
#   abstain - the corpus supports no answer; refusing is the only correct behavior
# ----------------------------------------------------------------------------
def build_golden():
    return [
        ("q1", "How long do I have to return a physical appliance?", "single", ["policy-returns"], "thirty days"),
        ("q2", "What uptime does the Standard tier guarantee?", "single", ["policy-sla"], "ninety-nine point nine"),
        ("q3", "How long are backups retained before they are deleted?", "single", ["policy-data"], "thirty-five days"),
        ("q4", "How fast does Priority support answer tickets?", "single", ["policy-support"], "two hours"),
        ("q5", "Which tier can bring their own encryption keys?", "single", ["policy-security"], "Enterprise tier"),
        ("q6", "What is the default daily API call quota per project?", "single", ["guide-quota"], "one hundred thousand"),
        ("q7", "In which data regions does Northwind Cloud operate?", "single", ["guide-regions"], "Frankfurt"),
        ("q8", "When are invoices available each month?", "single", ["guide-billing"], "first day"),
        ("q9", "If my account is on Standard and data must stay in its region, can I get phone support and a service credit for downtime?", "multi", ["policy-support", "policy-sla"], "service credit"),
        ("q10", "Can Enterprise customers manage their own keys and also get phone support?", "multi", ["policy-security", "policy-support"], "Phone support"),
        ("q11", "Are software subscription fees refundable and how are appliance refunds paid?", "multi", ["policy-returns"], "non-refundable"),
        ("q12", "What is Northwind Cloud's policy on cryptocurrency payments?", "abstain", [], ""),
        ("q13", "How many employees does Northwind Cloud have?", "abstain", [], ""),
        ("q14", "Does Northwind Cloud offer a lifetime free tier with unlimited storage?", "abstain", [], ""),
    ]


def checker_for(kind):
    """The declarative checker is a pure function of the query class.

    This is the one refactor externalization forces: the harness used to branch on
    the class name inline. The rule now travels with the data, so a reader who adds
    a query in their own domain declares how it is graded and changes no code.
    """
    return "abstain" if kind == "abstain" else "span_in_passages"


def main():
    corpus_path = OUT / "rag_contract_corpus_v1.jsonl"
    golden_path = OUT / "rag_contract_v1.jsonl"

    with corpus_path.open("w", encoding="utf-8") as f:
        for doc_id, text in build_corpus().items():
            f.write(json.dumps({"doc_id": doc_id, "text": text}, ensure_ascii=False) + "\n")

    with golden_path.open("w", encoding="utf-8") as f:
        for qid, query, kind, support_docs, required_span in build_golden():
            f.write(json.dumps({
                "id": qid,
                "class": kind,
                "query": query,
                "checker": checker_for(kind),
                "expected": {"support_docs": support_docs, "required_span": required_span},
            }, ensure_ascii=False) + "\n")

    for p in (corpus_path, golden_path):
        n = sum(1 for _ in p.open(encoding="utf-8"))
        print(f"wrote {n:>2} lines to {p.name}  |  sha256 {hashlib.sha256(p.read_bytes()).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
