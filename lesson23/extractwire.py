"""Lesson 23 - Wire the Extractor Into the Pipeline.

Lessons 21 and 22 wrote the extraction contract: a field is a name,
a type and evidence, in one of four honest states, graded per field;
a table is rows with recall, cells with confidence, and a printed
total checked against the computed sum. This lesson wires an
extractor built to that contract into the Lesson 11 pipeline and
grades what comes out the far end. The pipeline's extract stage
reported a claimed accuracy; the wire measures the delivered one.
The constants are a plain stand-in model; the discipline is the
lesson - every field carries its evidence, every total returns its
difference, and nothing is graded on its own claim.
"""
import sys

import doccommon as dc
from lesson11 import docpipe

# The field contract (Lesson 21): canonical names, one per fact.
# A document carries the first k names, k from the frozen case.
FIELD_NAMES = ["doc_number", "issue_date", "party_name", "total_due",
               "tax_id", "due_date", "reference", "amount_net",
               "currency", "page_ref"]

# Per-field filing bar (Lesson 21): below it the field, not the
# document, goes to a human - with its evidence attached.
FIELD_BAR = 0.90

# Types whose payload is a line-item table (Lesson 22). Contracts
# and identity packs carry fields and clauses, not rows.
TABLE_TYPES = ("invoice", "purchase_order", "receipt", "claim_form")

# A row is returned only when its weakest cell clears the bar
# (Lesson 22: the weakest load-bearing cell decides).
CELL_BAR = 0.85


def _roll(n, i):
    """Deterministic 0-99 roll for case n, slot i. No randomness:
    the same document grades the same way on every run."""
    return (n * 2654435761 + i * 40503) % 100


def field_confidence(case, i):
    """Confidence of field i: the engineered rate for the document's
    condition, shaded by a fixed per-field offset."""
    rate = dc.ENGINEERED_RATES[case["quality"]]
    return round(rate - 0.02 * ((case["n"] + i) % 4), 3)


def field_state(case, i):
    """The four honest states of Lesson 21. Missing is a fact about
    the type, empty about the form, illegible about the copy."""
    n = case["n"]
    if (n + 2 * i) % 11 == 0:
        return "missing"
    if (n * 5 + i) % 13 == 0:
        return "illegible"
    if (n + i) % 9 == 0:
        return "empty"
    return "present"


def extract_fields(case):
    """Extract one document's fields to contract. Each present field
    returns its value's grade: confidence, correctness against the
    frozen truth roll, and its evidence pointer (page, region)."""
    out = []
    for i in range(case["fields"]):
        state = field_state(case, i)
        conf = field_confidence(case, i)
        row = {"name": FIELD_NAMES[i], "state": state, "conf": conf,
               "page": 1 + (i % case["pages"]), "region": i}
        if state == "present":
            row["correct"] = _roll(case["n"], i) < conf * 100
        out.append(row)
    return out


def extract_table(case):
    """Extract one document's line items (Lesson 22). Rows are
    counted before cells are read; the printed total is checked
    against the computed sum of the returned rows, and the
    difference is returned, never rounded away."""
    n = case["n"]
    rate = dc.ENGINEERED_RATES[case["quality"]]
    rows_true = 2 + (n % 4)
    returned = []
    missed_amount = 0
    printed = 0
    for r in range(rows_true):
        amount = 2500 + ((n * 137 + r * 61) % 40) * 125
        printed += amount
        weakest = round(rate - 0.02 * ((n + r) % 4)
                        - 0.02 * (r % 3), 3)
        if weakest >= CELL_BAR:
            returned.append({"row": r, "amount": amount,
                             "weakest": weakest})
        else:
            missed_amount += amount
    computed = sum(r["amount"] for r in returned)
    return {"rows_true": rows_true, "rows": returned,
            "printed": printed, "computed": computed,
            "difference": printed - computed,
            "missed_amount": missed_amount}


def extract_all(cases):
    """Run the pipeline, then wire the extractor into its extract
    stage: only the documents the pipeline passed to extraction are
    extracted, and every one is graded."""
    pipe_rows = docpipe.run_pipeline(cases)
    survivors = [r["case"] for r in pipe_rows if "accuracy" in r]
    claimed = (sum(r["accuracy"] for r in pipe_rows if "accuracy" in r)
               / len(survivors))
    docs = []
    for case in survivors:
        doc = {"case": case, "fields": extract_fields(case)}
        if case["doc_type"] in TABLE_TYPES:
            doc["table"] = extract_table(case)
        docs.append(doc)
    return {"claimed": claimed, "docs": docs}


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== THE EXTRACTOR, AS BUILT ===")
        print("  wire     into the pipeline's extract stage, "
              "survivors only")
        print("  fields   name, type, evidence, state, per-field "
              "confidence")
        print("  tables   rows counted first, weakest cell decides, "
              "totals checked")
        print("  grading  delivered accuracy measured, never the "
              "stage's claim")
        return 0
    result = extract_all(dc.GOLDEN)
    docs = result["docs"]
    fields = [f for d in docs for f in d["fields"]]
    present = [f for f in fields if f["state"] == "present"]
    correct = [f for f in present if f["correct"]]
    states = {s: sum(1 for f in fields if f["state"] == s)
              for s in ("present", "missing", "empty", "illegible")}
    below = [f for f in present if f["conf"] < FIELD_BAR]
    tables = [d["table"] for d in docs if "table" in d]
    rows_true = sum(t["rows_true"] for t in tables)
    rows_back = sum(len(t["rows"]) for t in tables)
    agree = [t for t in tables if t["difference"] == 0]
    diff_cents = sum(t["difference"] for t in tables)
    by_cond = {}
    for d in docs:
        p = [f for f in d["fields"] if f["state"] == "present"]
        c = [f for f in p if f["correct"]]
        a, b = by_cond.get(d["case"]["quality"], (0, 0))
        by_cond[d["case"]["quality"]] = (a + len(c), b + len(p))
    print(f"Wired into the pipeline: {len(docs)} documents reached "
          f"extraction, {len(fields)} fields attempted")
    print(f"fields:    accuracy {len(correct)}/{len(present)} = "
          f"{len(correct) / len(present):.3f} delivered, against the "
          f"stage's claim of {result['claimed']:.3f}")
    for q in ("clean", "skewed"):
        c, p = by_cond[q]
        print(f"           {q}: {c}/{p} = {c / p:.3f}")
    print(f"states:    present {states['present']}, missing "
          f"{states['missing']}, empty {states['empty']}, illegible "
          f"{states['illegible']} - reported, never collapsed")
    print(f"review:    {len(below)} fields below the "
          f"{FIELD_BAR:.2f} bar go to a human, each with its evidence")
    print(f"tables:    {len(tables)} documents carry line items; "
          f"rows returned {rows_back}/{rows_true} = "
          f"{rows_back / rows_true:.3f} recall")
    print(f"totals:    printed equals computed on {len(agree)}/"
          f"{len(tables)} tables; the rest return a difference, "
          f"{diff_cents} cents in all")
    print("The stage claimed a number. The wire measured one. "
          "Extraction is graded")
    print("where it delivers - per field, per row, per total - "
          "or it is not graded at all.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
