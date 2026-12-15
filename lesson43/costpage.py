"""Lesson 43 - costpage: the document cost ledger.

Lesson 41 named the stack: a document collects costs in layers,
in the order the money leaves - pages, processing, decisions,
loss, storage - and the office governs per decision. This module
builds that ledger in code. Every delivered document of the
golden set is costed twice: under the template-only desk the back
office runs today (one dump pass per page, cheap processing,
no decisions taken, everything filed) and under the engineered
pipeline this course built (repair passes paid per page, dearer
processing, decisions taken at Lesson 35's fitted borders). The
loss layer is priced from the same frozen truth the router was
graded on: a flawed document filed is a wrong filing at the
course's price. Storage is the fixed layer, charged by Lesson
38's retention schedule, and it falls on both desks alike.

The constants are a plain stand-in model; the discipline is the
lesson - and the ledger prints its own weak spots. On the piles
where the documents are mostly sound, the engineered desk's care
costs more than the template's neglect, and the per-type lines
below say exactly where, in numbers, not adjectives.
"""
from __future__ import annotations

import doccommon as dc
from lesson35 import reviewfit

# The decision prices are the course's book, kept in Lesson 35's
# module: a review 6, a presentation 10, a wrong filing 40.
REVIEW_COST = reviewfit.REVIEW_COST
PRESENT_COST = reviewfit.PRESENT_COST
WRONG_COST = reviewfit.WRONG_COST

# Per page, by the copy's condition (Lesson 15's bench): the
# engineered reader pays a base read plus the repair passes the
# damage demands - deskew, enhancement, stamp masking, a second
# attempt. The template desk pays one flat dump pass per page,
# which is precisely why it reads at 0.655.
PAGE_RATES = {"clean": 2, "skewed": 3, "faded": 4, "stamped": 4}
TEMPLATE_PAGE_COST = 1

# Per document, the middle layers: classification, extraction,
# the rule checks, the filing. The engineered desk is dearer per
# document. Lesson 41 said so in words; the ledger says it here.
PROCESS_COSTS = {"template": 3, "engineered": 5}

# Storage with duties attached (Lesson 38's schedule): years kept
# per type, identity shortest, contracts longest, priced per page
# per year. A fixed layer - it arrives whether the pile grows or
# shrinks, and neither desk escapes it.
RETENTION_YEARS = {"invoice": 7, "purchase_order": 7, "receipt": 3,
                   "claim_form": 5, "contract": 10,
                   "identity_pack": 2, "bank_statement": 7,
                   "shipping_note": 5}
STORAGE_RATE = 1


def page_cost(case, desk):
    """The page layer for one document under one desk: the
    template's single dump pass, or the engineered reader's base
    read plus the repair passes its condition demands."""
    if desk == "template":
        return case["pages"] * TEMPLATE_PAGE_COST
    return case["pages"] * PAGE_RATES[case["quality"]]


def storage_cost(case):
    """The fixed layer for one document: its pages held under its
    type's retention term, sealed and sampled. The same under
    both desks - retention is a legal coat on a cost decision,
    and the coat is worn by whoever runs the desk."""
    return case["pages"] * RETENTION_YEARS[case["doc_type"]] * STORAGE_RATE


def decide(row, bar, floor):
    """The engineered desk's decision for one scored document,
    at the fitted borders (Lesson 35's routing, priced there and
    re-applied here): must-review is owed a human at any score."""
    if row["must_review"]:
        return "review"
    if row["score"] >= bar:
        return "file"
    if row["score"] >= floor:
        return "review"
    return "present"


def build_ledger(rows):
    """Cost every scored document under both desks, layer by
    layer. Returns one ledger row per document: its type, its
    pages, each desk's five layer costs, and the engineered
    desk's decision. Graded throughout on the frozen truth -
    a document is sound exactly as Lesson 35 graded it."""
    fit = reviewfit.fit_thresholds(rows)
    bar, floor = fit["bar"], fit["floor"]
    ledger = []
    for row in rows:
        case = row["case"]
        decision = decide(row, bar, floor)
        t_loss = 0 if row["sound"] else WRONG_COST
        e_loss = (WRONG_COST if decision == "file"
                  and not row["sound"] else 0)
        e_decision = (REVIEW_COST if decision == "review"
                      else PRESENT_COST if decision == "present" else 0)
        store = storage_cost(case)
        ledger.append({
            "case": case, "decision": decision, "sound": row["sound"],
            "template": {"pages": page_cost(case, "template"),
                         "processing": PROCESS_COSTS["template"],
                         "decisions": 0, "loss": t_loss,
                         "storage": store},
            "engineered": {"pages": page_cost(case, "engineered"),
                           "processing": PROCESS_COSTS["engineered"],
                           "decisions": e_decision, "loss": e_loss,
                           "storage": store},
        })
    return ledger


def summarise(ledger):
    """Roll the ledger up: layer totals per desk, grand totals,
    the per-decision unit the office governs by, and the
    per-type table - including every type where the engineered
    desk is the dearer one. Nothing is averaged away."""
    layers = ("pages", "processing", "decisions", "loss", "storage")
    out = {}
    for desk in ("template", "engineered"):
        sums = {k: sum(r[desk][k] for r in ledger) for k in layers}
        sums["total"] = sum(sums.values())
        out[desk] = sums
    out["documents"] = len(ledger)
    out["pages"] = sum(r["case"]["pages"] for r in ledger)
    out["wrong_template"] = sum(1 for r in ledger
                                if r["template"]["loss"] > 0)
    out["wrong_engineered"] = sum(1 for r in ledger
                                  if r["engineered"]["loss"] > 0)
    out["decisions"] = {d: sum(1 for r in ledger if r["decision"] == d)
                        for d in ("file", "review", "present")}
    by_type = {}
    for r in ledger:
        t = r["case"]["doc_type"]
        slot = by_type.setdefault(t, {"docs": 0, "template": 0,
                                      "engineered": 0})
        slot["docs"] += 1
        slot["template"] += sum(r["template"].values())
        slot["engineered"] += sum(r["engineered"].values())
    out["by_type"] = by_type
    out["dearer"] = {t: v["engineered"] - v["template"]
                     for t, v in by_type.items()
                     if v["engineered"] > v["template"]}
    return out


def main(argv: list[str]) -> int:
    rows = reviewfit.score_all(dc.GOLDEN)
    if "--show" in argv:
        print("=== THE COST LEDGER, AS BUILT ===")
        print("Layers: pages, processing, decisions, loss, storage "
              "- in the order the money leaves")
        print(f"Prices: a review {REVIEW_COST}, a presentation "
              f"{PRESENT_COST}, a wrong filing {WRONG_COST} "
              f"(the course's book)")
        print("Every delivered document is costed under both "
              "desks, on the same frozen truth.")
        return 0
    s = summarise(build_ledger(rows))
    t, e = s["template"], s["engineered"]
    d = s["decisions"]
    print(f"Ledger: {s['documents']} delivered documents of the "
          f"golden 64, {s['pages']} pages, costed layer by layer "
          f"under both desks")
    print(f"Pages: the template dump read them for {t['pages']}; "
          f"the engineered reader paid {e['pages']} - repairs are "
          f"passes, and passes are priced")
    print(f"Processing: template {t['processing']}, engineered "
          f"{e['processing']} - the engineered desk is dearer per "
          f"document, and says so")
    print(f"Decisions: the template desk took none and filed "
          f"everything; the engineered desk paid {e['decisions']} "
          f"at the fitted borders - {d['review']} reviews, "
          f"{d['present']} presentation, {d['file']} filing")
    print(f"Loss: the template desk filed {s['wrong_template']} "
          f"flawed documents wrongly for {t['loss']}; the "
          f"engineered desk filed {s['wrong_engineered']} wrongly")
    print(f"Storage: {t['storage']} under both desks - the fixed "
          f"layer neither desk escapes")
    print(f"Totals: template {t['total']}, engineered {e['total']} "
          f"- per decision {t['total'] / s['documents']:.2f} "
          f"against {e['total'] / s['documents']:.2f}")
    dearer = ", ".join(f"{k} +{v}" for k, v in
                       sorted(s["dearer"].items(),
                              key=lambda kv: -kv[1]))
    print(f"Dearer under the engineered desk: {dearer} - on sound "
          f"piles the care is a premium, printed not hidden")
    print("The ledger prints its weak spots with its totals - "
          "that is what makes it a ledger.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
