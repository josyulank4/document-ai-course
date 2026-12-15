"""Lesson 50 - docstack: the full document pipeline, assembled.

Eleven sections built the instruments one at a time. This module
composes them into the stack Lesson 49's inventory lists, in the
inventory's order: the Lesson 11 pipeline's five stages (capture,
classify, extract, validate, file), the Lesson 31 layout reader
inside the routing score, the Lesson 23 extractor graded per field,
the Lesson 27 rules judging every delivered document, Lesson 35's
routing at its fitted borders, Lesson 39's guard working the line,
and Lesson 43's ledger pricing every decision. Nothing here is a
new instrument; the lesson is the composition itself, and whether
the assembled stack still is what its components measured apart.

The earned settings are frozen, exactly as the inventory lists
them: the fitted pair (bar 0.95, floor 0.50) is applied as a
constant, never refitted by this module on any set. The control
protocol is Lesson 49's: before any unrehearsed ground is opened,
the stack runs the golden 64 and must reproduce the baseline its
components earned separately - the accuracy pair, the fitted
route outcome, the ledger totals, the guard's battery. A control
miss is the capstone's first finding, and this module prints it
as one: the run reports the difference, it does not absorb it.
"""
from __future__ import annotations

import doccommon as dc
from lesson11 import docpipe
from lesson23 import extractwire
from lesson27 import rulecheck
from lesson35 import reviewfit
from lesson39 import docguard
from lesson43 import costpage

# The fitted pair, earned on the golden set in Lesson 35 and
# frozen into the inventory in Lesson 49. Applied, never refit.
FITTED_BAR = 0.95
FITTED_FLOOR = 0.50

# The baseline the control must reproduce (Lessons 7, 35, 39, 43).
BASELINE = {
    "template_accuracy": 0.655,
    "engineered_accuracy": 0.925,
    "template_routes": 0,
    "engineered_routes": 16,
    "route": {"filed": 1, "reviewed": 30, "presented": 1,
              "wrong": 0, "cost": 190},
    "naive_cost": 418,
    "naive_wrong": 9,
    "review_all_cost": 192,
    "ledger_template": 976,
    "ledger_engineered": 941,
    "battery_attacks": 102,
    "battery_trusting": 86,
    "battery_guarded": 5,
    "battery_trusting_cost": 8600,
    "battery_guarded_cost": 827,
}

INVENTORY = [
    ("capture + classify", "lesson11 docpipe gates (tags l11)"),
    ("extract", "lesson23 extractwire, graded per field (l23)"),
    ("layout", "lesson31 layoutlab placed fraction (l31)"),
    ("validate", "lesson27 rulecheck, six rules as data (l27)"),
    ("route", "lesson35 reviewfit at the frozen fitted pair "
              "0.95 / 0.50 (l35)"),
    ("guard", "lesson39 docguard screens, views, routes (l39)"),
    ("ledger", "lesson43 costpage layers and prices (l43)"),
]


def stack_ledger(rows):
    """Cost scored documents under both desks at the FROZEN
    borders, reusing Lesson 43's layer functions and prices.
    costpage.build_ledger refits its borders on the rows it is
    handed; the capstone may not refit, so the layer arithmetic
    is re-applied here with the fitted pair held constant. On
    the golden set the two ledgers must agree to the unit - the
    control below checks exactly that."""
    ledger = []
    for row in rows:
        case = row["case"]
        decision = costpage.decide(row, FITTED_BAR, FITTED_FLOOR)
        t_loss = 0 if row["sound"] else costpage.WRONG_COST
        e_loss = (costpage.WRONG_COST if decision == "file"
                  and not row["sound"] else 0)
        e_decision = (costpage.REVIEW_COST if decision == "review"
                      else costpage.PRESENT_COST
                      if decision == "present" else 0)
        store = costpage.storage_cost(case)
        ledger.append({
            "case": case, "decision": decision, "sound": row["sound"],
            "template": {"pages": costpage.page_cost(case, "template"),
                         "processing":
                             costpage.PROCESS_COSTS["template"],
                         "decisions": 0, "loss": t_loss,
                         "storage": store},
            "engineered": {"pages": costpage.page_cost(case,
                                                        "engineered"),
                           "processing":
                               costpage.PROCESS_COSTS["engineered"],
                           "decisions": e_decision, "loss": e_loss,
                           "storage": store},
        })
    return ledger


def guard_stage(docs):
    """Lesson 39's guard working the line, as distinct from its
    battery: every delivered document's free-text fields are
    screened, every release view is built through the guarded
    redaction and verified before it leaves, and every route is
    checked against the document's own record. Stops, refusals
    and leaks are counted, never absorbed."""
    screened = flagged_docs = stops = 0
    released = refused = leaks = quarantines = 0
    for doc in docs:
        case = doc["case"]
        texts = docguard.delivered_texts(doc)
        flagged = docguard.screen_document(doc, texts)
        screened += 1
        if flagged:
            flagged_docs += 1
            stops += len(flagged)
        view = docguard.guarded_view(doc, texts)
        if view is None:
            refused += 1
        else:
            released += 1
            secrets = [texts[n] for n in docguard.SENSITIVE_FIELDS
                       if n in texts]
            if any(s in t for t in view.values() for s in secrets):
                leaks += 1
        if docguard.guarded_route(case, case["doc_type"]) == \
                "quarantine":
            quarantines += 1
    return {"screened": screened, "flagged_docs": flagged_docs,
            "stops": stops, "views_released": released,
            "views_refused": refused, "leaks": leaks,
            "quarantines": quarantines}


def delivered_accuracy(docs):
    """Delivered field accuracy, graded per field on the frozen
    truth (Lesson 23's grading): overall, per type, per
    condition, and the floor - the weakest delivered document -
    beside the mean, per Lesson 46's law. A count stands beside
    every rate."""
    def rate(part):
        present = [f for d in part for f in d["fields"]
                   if f["state"] == "present"]
        correct = [f for f in present if f["correct"]]
        if not present:
            return {"docs": len(part), "present": 0, "correct": 0,
                    "accuracy": None}
        return {"docs": len(part), "present": len(present),
                "correct": len(correct),
                "accuracy": round(len(correct) / len(present), 3)}
    per_doc = []
    for d in docs:
        present = [f for f in d["fields"] if f["state"] == "present"]
        if present:
            per_doc.append(sum(1 for f in present if f["correct"])
                           / len(present))
    by_type = {}
    for t in dc.DOC_TYPES:
        part = [d for d in docs if d["case"]["doc_type"] == t]
        if part:
            by_type[t] = rate(part)
    by_condition = {}
    for q in dc.QUALITIES:
        part = [d for d in docs if d["case"]["quality"] == q]
        if part:
            by_condition[q] = rate(part)
    return {"overall": rate(docs), "by_type": by_type,
            "by_condition": by_condition,
            "floor": round(min(per_doc), 3) if per_doc else None,
            "graded_docs": len(per_doc)}


def run_stack(cases):
    """Run one set of cases through the assembled stack and
    return the full evidence: stage outcomes, the delivered
    set, routing at the frozen borders, the rules' verdicts,
    the guard's line counts, both desks' ledgers, and the
    delivered accuracy on every axis Lesson 46 names."""
    pipe = docpipe.run_pipeline(cases)
    stages = {s: sum(1 for r in pipe if r["stage"] == s)
              for s in ("capture", "classify", "validate", "filed")}
    docs = extractwire.extract_all(cases)["docs"]
    rows = reviewfit.score_all(cases)
    route = reviewfit.route(rows, FITTED_BAR, FITTED_FLOOR)
    judged = [rulecheck.check_document(d) for d in docs]
    verdicts = {v: sum(1 for j in judged if j["verdict"] == v)
                for v in ("file", "route", "hold", "reject")}
    ledger = costpage.summarise(stack_ledger(rows))
    return {"cases": len(cases), "stages": stages,
            "delivered": len(docs), "docs": docs, "rows": rows,
            "route": route, "verdicts": verdicts,
            "guard": guard_stage(docs), "ledger": ledger,
            "accuracy": delivered_accuracy(docs),
            "must_review": sum(1 for c in cases if c["must_review"])}


def control_checks():
    """The golden control, per Lesson 49's protocol: the stack
    runs the rehearsed 64 and every baseline line its components
    earned separately is re-measured on the assembled stack.
    Returns (run, checks) where checks is a list of
    (name, expected, measured, ok). Nothing is tuned here: a
    miss is reported, not repaired."""
    run = run_stack(dc.GOLDEN)
    rows = run["rows"]
    fit = reviewfit.fit_thresholds(rows)
    naive = reviewfit.route(rows, 0.85, 0.60)
    refit_ledger = costpage.summarise(costpage.build_ledger(rows))
    battery = docguard.run_battery(run["docs"])
    b = BASELINE
    checks = [
        ("template field accuracy",
         b["template_accuracy"],
         round(dc.expected_accuracy(dc.GOLDEN, dc.TEMPLATE_RATES), 3)),
        ("engineered field accuracy",
         b["engineered_accuracy"],
         round(dc.expected_accuracy(dc.GOLDEN,
                                    dc.ENGINEERED_RATES), 3)),
        ("routes to review, template / engineered",
         (b["template_routes"], b["engineered_routes"]),
         (dc.routed_to_review(dc.GOLDEN, "template"),
          dc.routed_to_review(dc.GOLDEN, "engineered"))),
        ("refit on golden returns the frozen pair",
         (FITTED_BAR, FITTED_FLOOR), (fit["bar"], fit["floor"])),
        ("route at the frozen borders",
         (b["route"]["filed"], b["route"]["reviewed"],
          b["route"]["presented"], b["route"]["wrong"],
          b["route"]["cost"]),
         (run["route"]["filed"], run["route"]["reviewed"],
          run["route"]["presented"], run["route"]["wrong"],
          run["route"]["cost"])),
        ("naive borders, for contrast",
         (b["naive_cost"], b["naive_wrong"]),
         (naive["cost"], naive["wrong"])),
        ("ledger totals at the frozen borders",
         (b["ledger_template"], b["ledger_engineered"]),
         (run["ledger"]["template"]["total"],
          run["ledger"]["engineered"]["total"])),
        ("ledger agrees with Lesson 43's own build",
         (refit_ledger["template"]["total"],
          refit_ledger["engineered"]["total"]),
         (run["ledger"]["template"]["total"],
          run["ledger"]["engineered"]["total"])),
        ("guard battery, attacks and breaches",
         (b["battery_attacks"], b["battery_trusting"],
          b["battery_guarded"]),
         (battery["attacks"], battery["naive_breaches"],
          battery["guard_breaches"])),
        ("guard battery, priced",
         (b["battery_trusting_cost"], b["battery_guarded_cost"]),
         (battery["naive_cost"], battery["guard_cost"])),
    ]
    return run, [(name, exp, got, exp == got)
                 for name, exp, got in checks]


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== THE FULL STACK, AS BUILT ===")
        for name, src in INVENTORY:
            print(f"  {name:<20} {src}")
        print(f"  {'corpus':<20} 96 frozen documents, golden 64 + "
              f"held-back 32, one fingerprint")
        print("  borders              frozen at the fitted pair "
              "0.95 / 0.50 - applied, never refit")
        print("The control runs before any unrehearsed ground "
              "opens.")
        return 0
    run, checks = control_checks()
    s, r, g = run["stages"], run["route"], run["guard"]
    print(f"Stack run: the golden {run['cases']} through the full "
          f"pipeline, as inventoried")
    print(f"Stages: capture refused {s['capture']}, classify "
          f"routed {s['classify']}, validate queued "
          f"{s['validate']}, filed {s['filed']} - Lesson 11's "
          f"gates, unchanged")
    print(f"Delivered: {run['delivered']} documents reached "
          f"extraction and grading; the rules judged all "
          f"{run['delivered']}")
    v = run["verdicts"]
    print(f"Rules: file {v['file']}, route {v['route']}, hold "
          f"{v['hold']}, reject {v['reject']} - every verdict "
          f"from a written rule")
    print(f"Guard on the line: screened {g['screened']}, stops "
          f"{g['stops']}, views released {g['views_released']}, "
          f"refused {g['views_refused']}, leaks {g['leaks']}, "
          f"quarantines {g['quarantines']}")
    ok = True
    for name, exp, got, passed in checks:
        ok = ok and passed
        print(f"Control: {name} - expected {exp}, measured "
              f"{got} - {'MATCH' if passed else 'DIFFERS'}")
    led = run["ledger"]
    print(f"Ledger: template {led['template']['total']}, "
          f"engineered {led['engineered']['total']} over the "
          f"delivered {led['documents']} - priced by Lesson 43's "
          f"layers at the frozen borders")
    if ok:
        print("The stack reproduces its baseline on every line - "
              "the assembly changed nothing.")
    else:
        print("The control DIFFERS from the baseline on at least "
              "one line - that difference is the first finding, "
              "and the exam does not start until it is understood.")
    print("Assembled, inventoried, and stood beside its own "
          "baseline - that is what makes it a stack.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
