"""Lesson 51 - The Production Readiness Review: the exam.

Lesson 49 wrote the method and this module obeys it in order.
First the control: the assembled stack re-runs the golden 64 and
must reproduce the baseline (Lesson 50's control checks). Only
then does the sealed half open - the held-back 32, untouched by
every lesson until this run - in a single pass, at the fitted
borders exactly as listed, with no hand on the scales. Nothing
in this module fits, tunes or selects: the borders are Lesson
50's frozen constants, the comparators are Lesson 35's published
pair, and the failures are printed with their document ids.

The readiness rules are declared here, before the exam opens,
so the verdict cannot be negotiated after the evidence arrives:

  Rule 1 - CONTROL. Every baseline line reproduces exactly.
           A control miss means the assembly changed something;
           the verdict is NOT READY whatever the exam says.
  Rule 2 - WRONG FILINGS. The stack must file zero flawed
           documents on the exam. Each one is printed by id;
           one is enough to hold the ship.
  Rule 3 - READING FLOOR. Every exam type's delivered field
           accuracy must stand at or above 0.655, the template
           desk's golden rate. A type below it is ground the
           stack reads worse than the old desk's average -
           named, and the verdict holds.

The verdict is READY only when all three rules pass. Anything
else is NOT READY, with the failing rules named. Cost is printed
in full - per decision, per type, the dearer lines included -
but cost alone neither ships nor holds: Lesson 43 taught the
office that a dearer desk can be the honest one. Readiness is a
verdict on evidence, never on effort.
"""
from __future__ import annotations

import doccommon as dc
from lesson11 import docpipe
from lesson35 import reviewfit
from lesson43 import costpage
from lesson50 import docstack

READING_FLOOR = 0.655  # the template desk's golden rate (Lesson 7)

RULES = [
    "Rule 1 - control: every baseline line reproduces exactly",
    "Rule 2 - wrong filings: zero flawed documents filed on "
    "the exam",
    "Rule 3 - reading floor: every exam type at or above "
    "0.655 delivered accuracy",
]


def wrong_filings(run):
    """The exam documents the stack filed that the frozen truth
    grades flawed, named by id - printed, never absorbed."""
    out = []
    for row in run["rows"]:
        if costpage.decide(row, docstack.FITTED_BAR,
                           docstack.FITTED_FLOOR) == "file" \
                and not row["sound"]:
            out.append(row["case"]["id"])
    return out


def readiness(control_ok, run):
    """Apply the three declared rules to the evidence. Returns
    (verdict, results) where results names each rule, whether
    it passed, and the evidence line it was read from."""
    wrong = wrong_filings(run)
    below = {t: v["accuracy"] for t, v
             in run["accuracy"]["by_type"].items()
             if v["accuracy"] is not None
             and v["accuracy"] < READING_FLOOR}
    results = [
        ("Rule 1 - control exact", control_ok,
         "the golden control reproduced every baseline line"
         if control_ok else
         "the golden control DIFFERS from the baseline"),
        ("Rule 2 - zero wrong filings", not wrong,
         f"wrong filings on the exam: {len(wrong)}"
         + (f" - {', '.join(wrong)}" if wrong else "")),
        ("Rule 3 - every type above the reading floor", not below,
         "types below 0.655: "
         + (", ".join(f"{t} {a:.3f}" for t, a in below.items())
            if below else "none")),
    ]
    verdict = "READY" if all(r[1] for r in results) else "NOT READY"
    return verdict, results


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== THE READINESS REVIEW, AS DECLARED ===")
        for r in RULES:
            print(f"  {r}")
        print("The exam opens once, at the frozen borders, "
              "after the control.")
        print("Failures are printed with their document ids.")
        return 0
    _grun, checks = docstack.control_checks()
    control_ok = all(c[3] for c in checks)
    print(f"Control first: {sum(1 for c in checks if c[3])} of "
          f"{len(checks)} baseline lines reproduced on the "
          f"assembled stack")
    run = docstack.run_stack(dc.HELD_BACK)
    s, r, g = run["stages"], run["route"], run["guard"]
    acc = run["accuracy"]
    print(f"Exam: the held-back {run['cases']} through the "
          f"finished stack - opened once, single pass, borders "
          f"frozen")
    print(f"Stages: capture refused {s['capture']}, classify "
          f"routed {s['classify']}, validate queued "
          f"{s['validate']}, filed {s['filed']} - half the exam "
          f"never reaches extraction, and the gates say why")
    print(f"Delivered: {run['delivered']} documents reached "
          f"extraction and grading")
    o = acc["overall"]
    print(f"Field accuracy, delivered: {o['correct']}/"
          f"{o['present']} = {o['accuracy']:.3f} over the "
          f"{o['docs']} delivered documents")
    for t in dc.DOC_TYPES:
        if t in acc["by_type"]:
            v = acc["by_type"][t]
            print(f"By type: {t} - {v['docs']} delivered, "
                  f"{v['correct']}/{v['present']} fields correct, "
                  f"accuracy {v['accuracy']:.3f}")
    for q in dc.QUALITIES:
        if q in acc["by_condition"]:
            v = acc["by_condition"][q]
            print(f"By condition: {q} - {v['docs']} delivered, "
                  f"accuracy {v['accuracy']:.3f}")
    print(f"Floor: the weakest delivered document read at "
          f"{acc['floor']:.3f}, beside the mean "
          f"{o['accuracy']:.3f} - Lesson 46's law, count beside "
          f"every rate")
    print(f"Rate tables over all 32, for reference: template "
          f"{dc.expected_accuracy(dc.HELD_BACK, dc.TEMPLATE_RATES):.3f}, "
          f"engineered "
          f"{dc.expected_accuracy(dc.HELD_BACK, dc.ENGINEERED_RATES):.3f} "
          f"- expectation, not measurement")
    print(f"Routing at the frozen borders: filed {r['filed']}, "
          f"reviewed {r['reviewed']}, presented {r['presented']}, "
          f"wrong filings {r['wrong']}, cost {r['cost']}")
    naive = reviewfit.route(run["rows"], 0.85, 0.60)
    print(f"Comparators on the same exam rows: naive 0.85/0.60 "
          f"cost {naive['cost']} with {naive['wrong']} wrong "
          f"filings; review everything cost "
          f"{len(run['rows']) * reviewfit.REVIEW_COST}")
    seen = sum(1 for row in docpipe.run_pipeline(dc.HELD_BACK)
               if row["review"])
    print(f"Must-review: {run['must_review']} of the exam owed a "
          f"human; a human sees {seen} of the 32 in all - gates, "
          f"queues and the fitted borders together")
    v = run["verdicts"]
    print(f"Rules: file {v['file']}, route {v['route']}, hold "
          f"{v['hold']}, reject {v['reject']} over the delivered "
          f"{run['delivered']}")
    print(f"Guard on the line: screened {g['screened']}, stops "
          f"{g['stops']}, views released {g['views_released']}, "
          f"refused {g['views_refused']}, leaks {g['leaks']}, "
          f"quarantines {g['quarantines']}")
    led = run["ledger"]
    n = led["documents"]
    print(f"Ledger: template {led['template']['total']}, "
          f"engineered {led['engineered']['total']} over the "
          f"delivered {n} - per decision "
          f"{led['template']['total'] / n:.2f} against "
          f"{led['engineered']['total'] / n:.2f}")
    for t in dc.DOC_TYPES:
        if t in led["by_type"]:
            v = led["by_type"][t]
            print(f"Ledger by type: {t} - {v['docs']} documents, "
                  f"template {v['template']}, engineered "
                  f"{v['engineered']}")
    if led["dearer"]:
        dearer = ", ".join(f"{k} +{val}" for k, val in
                           sorted(led["dearer"].items(),
                                  key=lambda kv: -kv[1]))
        print(f"Dearer under the engineered desk: {dearer} - "
              f"printed, not hidden")
    verdict, results = readiness(control_ok, run)
    for name, passed, evidence in results:
        print(f"{name}: {'PASS' if passed else 'FAIL'} - "
              f"{evidence}")
    if verdict == "READY":
        print("Verdict: READY - the stack ships on this "
              "evidence, with its failures printed in the record.")
    else:
        print("Verdict: NOT READY - the ship holds on the "
              "evidence above, and the record says exactly where.")
    print("The exam is spent and the evidence stands - "
          "readiness was read from it, not from the rehearsal.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
