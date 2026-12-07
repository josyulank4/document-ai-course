"""Lesson 35 - reviewfit: fit the review thresholds to the evidence.

Lesson 33 declared the doctrine: a routing confidence (the mean of a
document's present-field confidences, shaded by the layout reader's
placed fraction), two borders (a file bar and a review floor), and
prices (a wrong filing costs 40, a review 6, a presentation 10).
This module fits the borders on the golden set's outcomes: the
ground truth of a delivered document is whether every present field
was actually correct and its table, if any, balanced. The fitted
pair minimises total priced cost across the sweep. Documents marked
must-review are owed a human by policy and are never filed by score.
"""
from __future__ import annotations

import doccommon as dc
from lesson23 import extractwire
from lesson31 import layoutlab

WRONG_COST = 40
REVIEW_COST = 6
PRESENT_COST = 10
FORMULA = "routing-v1: mean present-field confidence x layout placed fraction"


def score_document(doc):
    """The routing confidence of one delivered document (Lesson 33's
    declared formula): mean confidence of its present fields, shaded
    by the layout reader's placed fraction for the same document."""
    present = [f for f in doc["fields"] if f["state"] == "present"]
    if not present:
        return 0.0
    mean_conf = sum(f["conf"] for f in present) / len(present)
    placed = layoutlab.read_document(doc["case"])["confidence"]
    return round(mean_conf * placed, 4)


def is_sound(doc):
    """Ground truth from the frozen evidence: every present field
    correct, and the table, where the document carries one, balanced
    to the cent."""
    present = [f for f in doc["fields"] if f["state"] == "present"]
    fields_ok = all(f["correct"] for f in present)
    table_ok = ("table" not in doc) or doc["table"]["difference"] == 0
    return fields_ok and table_ok


def score_all(cases):
    """Score every delivered document and grade it against truth."""
    rows = []
    for doc in extractwire.extract_all(cases)["docs"]:
        rows.append({"case": doc["case"], "score": score_document(doc),
                     "sound": is_sound(doc),
                     "must_review": doc["case"]["must_review"]})
    return rows


def route(rows, bar, floor):
    """Apply a pair of borders. Returns counts and the priced cost."""
    filed = reviewed = presented = wrong = 0
    for r in rows:
        if r["must_review"]:
            reviewed += 1
        elif r["score"] >= bar:
            filed += 1
            if not r["sound"]:
                wrong += 1
        elif r["score"] >= floor:
            reviewed += 1
        else:
            presented += 1
    cost = (wrong * WRONG_COST + reviewed * REVIEW_COST
            + presented * PRESENT_COST)
    return {"filed": filed, "reviewed": reviewed,
            "presented": presented, "wrong": wrong, "cost": cost}


def fit_thresholds(rows):
    """Sweep the borders and keep the cheapest pair. Ties settle to
    the higher bar: at equal price, file less."""
    best = None
    for b in range(80, 99):
        for fl in range(50, 80):
            bar, floor = b / 100, fl / 100
            out = route(rows, bar, floor)
            key = (out["cost"], -bar)
            if best is None or key < best[0]:
                best = (key, bar, floor, out)
    _, bar, floor, out = best
    return {"bar": bar, "floor": floor, **out}


def calibration(rows):
    """Sound rate per score bucket: is the score honest?"""
    buckets = [(0.0, 0.85), (0.85, 0.90), (0.90, 0.95), (0.95, 1.01)]
    out = []
    for lo, hi in buckets:
        part = [r for r in rows if lo <= r["score"] < hi]
        if part:
            rate = sum(1 for r in part if r["sound"]) / len(part)
            out.append({"lo": lo, "hi": hi, "docs": len(part),
                        "sound_rate": round(rate, 3)})
    return out


def main(argv: list[str]) -> int:
    rows = score_all(dc.GOLDEN)
    if "--show" in argv:
        print("=== THE THRESHOLD FITTER, AS BUILT ===")
        print(f"Formula: {FORMULA}")
        print(f"Prices: a wrong filing {WRONG_COST}, a review "
              f"{REVIEW_COST}, a presentation {PRESENT_COST}")
        print("Borders are fitted on outcomes, never rounded.")
        print("Must-review documents are reviewed at any score.")
        return 0
    sound = sum(1 for r in rows if r["sound"])
    print(f"Scored: {len(rows)} delivered documents of the golden 64; "
          f"sound {sound}, flawed {len(rows) - sound}")
    for b in calibration(rows):
        print(f"Calibration {b['lo']:.2f}-{b['hi']:.2f}: {b['docs']} "
              f"documents, sound rate {b['sound_rate']:.3f}")
    fit = fit_thresholds(rows)
    print(f"Fitted: bar {fit['bar']:.2f}, floor {fit['floor']:.2f} - "
          f"filed {fit['filed']}, reviewed {fit['reviewed']}, "
          f"presented {fit['presented']}, wrong filings {fit['wrong']}, "
          f"cost {fit['cost']}")
    naive = route(rows, 0.85, 0.60)
    print(f"Naive 0.85/0.60: filed {naive['filed']}, wrong filings "
          f"{naive['wrong']}, cost {naive['cost']}")
    print(f"Review everything: cost {len(rows) * REVIEW_COST}")
    print("The evidence files almost nothing alone - and says so.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
