"""Lesson 11 - The Pipeline, Built: five stages over the golden set.

Lesson 9 named the stages, Lesson 10 argued for streaming, and
Lesson 12 will write their contracts. This lesson builds the pipeline
as code and runs the frozen golden 64 through it. Each stage gates
the flow: capture refuses the too-damaged, classification routes the
unsure, extraction reads what remains, validation files the regulated
types only at a higher bar, and filing reports what a human saw.
The constants are a plain stand-in model; the discipline is the
lesson - no stage is silent, and no document reaches the file without
either passing every gate or being seen by a person.
"""
import sys

import doccommon as dc

# Capture damage survival: the share of pages of a condition that
# arrive processable. Below the floor, capture refuses the document
# and routes it to a human instead of passing a corpse downstream.
SURVIVAL_RATES = {"clean": 1.00, "skewed": 0.97, "faded": 0.95,
                  "stamped": 0.93}
SURVIVAL_FLOOR = 0.95

# Classification confidence by condition. Below the bar the document
# is not guessed at; it is routed, with its runner-up, to a human.
CLASSIFY_RATES = {"clean": 0.99, "skewed": 0.94, "faded": 0.92,
                  "stamped": 0.90}
CLASSIFY_BAR = 0.93

# Validation filing bars: regulated types (contract, identity_pack)
# file only at the higher bar; the rest at the standard bar.
REGULATED = ("contract", "identity_pack")
BAR_REGULATED = 0.95
BAR_STANDARD = 0.92
CHECKS = ("totals", "pages", "dates", "identity")


def run_pipeline(cases):
    rows = []
    for c in cases:
        row = {"case": c, "stage": "filed", "reason": ""}
        if SURVIVAL_RATES[c["quality"]] < SURVIVAL_FLOOR:
            row.update(stage="capture", reason="too damaged to process")
        elif CLASSIFY_RATES[c["quality"]] < CLASSIFY_BAR:
            row.update(stage="classify",
                       reason="type confidence below the bar")
        else:
            acc = dc.ENGINEERED_RATES[c["quality"]]
            bar = BAR_REGULATED if c["doc_type"] in REGULATED \
                else BAR_STANDARD
            row["accuracy"] = acc
            if acc < bar:
                row.update(stage="validate",
                           reason="extraction below the filing bar "
                                  "for a regulated type")
        row["review"] = row["stage"] != "filed" or c["must_review"]
        rows.append(row)
    return rows


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== THE FIVE STAGES, AS BUILT ===")
        print("  capture    refuse the too-damaged, route them to a human")
        print("  classify   name the type with confidence, or route it")
        print("  extract    read fields to contract, graded per condition")
        print("  validate   regulated types file only at the higher bar")
        print("  file       file what passed; a human sees the rest")
        return 0
    rows = run_pipeline(dc.GOLDEN)
    n = len(rows)
    fields = sum(r["case"]["fields"] for r in rows)
    refused = [r for r in rows if r["stage"] == "capture"]
    routed = [r for r in rows if r["stage"] == "classify"]
    queued = [r for r in rows if r["stage"] == "validate"]
    filed = [r for r in rows if r["stage"] == "filed"]
    read = [r for r in rows if "accuracy" in r]
    acc = sum(r["accuracy"] for r in read) / len(read)
    review = [r for r in rows if r["review"]]
    must = [r for r in rows if r["case"]["must_review"]]
    must_seen = [r for r in must if r["review"]]
    print(f"Golden set through the pipeline: {n} documents, "
          f"{fields} fields in all")
    print(f"capture:   refused as too damaged {len(refused)}/{n} "
          f"- routed to a human, never passed on")
    print(f"classify:  routed on low confidence {len(routed)}/{n} "
          f"- no guessing at types")
    print(f"extract:   read {len(read)} documents, "
          f"field accuracy {acc:.3f}")
    print(f"validate:  queued {len(queued)}/{n} - regulated types "
          f"held to the higher bar")
    print(f"file:      filed {len(filed)}/{n}; a human sees "
          f"{len(review)}/{n} in all")
    print(f"review:    must-review documents seen "
          f"{len(must_seen)}/{len(must)}")
    print("Every refusal, route and queue carries its reason, and "
          "the machine finishes")
    print(f"alone only the {len(filed) - sum(1 for r in filed if r['review'])} "
          "documents that passed every gate with no policy hold.")
    print("That is the difference between a pipeline and a pile with "
          "software: each")
    print("stage reports, each gate is priced, and nothing files "
          "itself in silence.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
