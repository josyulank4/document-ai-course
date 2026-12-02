"""Lesson 7 - The Document Gap, Measured: template desk vs engineered pipeline.

The back office's current operation (rigid templates over an OCR dump)
against the engineered pipeline this course builds, on the same 64 golden
documents, graded by the same rate tables frozen in doccommon. Then the
gap taken apart by document condition, so where the gap lives is a
number, not an impression.

Run:  python3 -m lesson7.docgap          (the measurement)
      python3 -m lesson7.docgap --show   (both configurations)
"""
from __future__ import annotations

import sys

import doccommon as dc


def _row(label: str, rates: dict, config: str) -> dict:
    acc = dc.expected_accuracy(dc.GOLDEN, rates)
    routed = dc.routed_to_review(dc.GOLDEN, config)
    total = sum(1 for c in dc.GOLDEN if c["must_review"])
    print(f"{label:<28} field accuracy {acc:.3f}  "
          f"routed to review {routed}/{total}")
    return {"accuracy": acc, "routed": routed, "total": total}


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== TEMPLATE_ONLY (the desk as found) ===")
        for q in dc.QUALITIES:
            print(f"  {q:<10} field accuracy {dc.TEMPLATE_RATES[q]:.2f}")
        print("  routing    files everything straight through")
        print("=== ENGINEERED (the pipeline this course builds) ===")
        for q in dc.QUALITIES:
            print(f"  {q:<10} field accuracy {dc.ENGINEERED_RATES[q]:.2f}")
        print("  routing    every must-review document reaches a human")
        return 0

    fields = sum(c["fields"] for c in dc.GOLDEN)
    print(f"Golden set: {len(dc.GOLDEN)} frozen documents, "
          f"{sum(c['must_review'] for c in dc.GOLDEN)} must-review, "
          f"{fields} fields in all")
    base = _row("template desk (as found)", dc.TEMPLATE_RATES, "template")
    full = _row("engineered (this course)", dc.ENGINEERED_RATES, "engineered")

    print("\nThe gap by document condition:")
    for q in dc.QUALITIES:
        t, e = dc.TEMPLATE_RATES[q], dc.ENGINEERED_RATES[q]
        print(f"  {q:<10} template {t:.2f}  engineered {e:.2f}  gap {e - t:+.2f}")

    lost_t = fields * (1 - base["accuracy"])
    lost_e = fields * (1 - full["accuracy"])
    print(f"\nFields wrong or missing, of {fields}: "
          f"template {lost_t:.0f}, engineered {lost_e:.0f}")
    print(f"The gap: field accuracy {base['accuracy']:.3f} -> "
          f"{full['accuracy']:.3f}, routed to review "
          f"{base['routed']}/{base['total']} -> "
          f"{full['routed']}/{full['total']}")
    print("The accuracy gap lives in the damaged half: clean pages differ "
          "by 0.09, stamped pages by 0.37 - the template desk reads good "
          "paper almost as well as the pipeline, and bad paper hardly "
          "at all.")
    print("The routing gap has no gradient: the template desk sends "
          "nothing to a human, so every must-review document it mishandles "
          "is mishandled silently, at full speed, forever.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
