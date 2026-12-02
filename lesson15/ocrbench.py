"""Lesson 15 demo tool: ocrbench - the reading stage, on the bench.

Runs the frozen golden set through the reading stage and grades the
reader the way Lesson 13 demands: per condition, never on average.
Three measurements, one bench:

  score     character accuracy and word accuracy per condition,
            against the frozen truth, beside the reader's own
            stated confidence for that condition.
  calibrate the readings bucketed by stated confidence, each bucket's
            label set against the accuracy it actually delivered -
            where the reader is honest and where it flatters itself.
  repair    the character error rate per condition before repair,
            after repair, and the delta: deskew on skewed pages,
            enhancement on faded pages, stamp-masking on stamped
            pages, nothing on clean pages.

Deterministic, standard library only. The reader is a stand-in whose
per-condition behaviour is set in the tables below; the bench - the
scoring, the buckets, the deltas - is the lesson.
"""

import sys

sys.path.insert(0, __file__.rsplit("/", 2)[0])
import doccommon as dc

CHARS_PER_FIELD = 12
WORDS_PER_FIELD = 2

# The reader's character accuracy per condition: near-perfect on clean
# pages, a graceful decline on skewed, real damage on faded, and the
# worst of it on stamped, where the stamp's own text is transcribed
# into fields it was never part of.
CHAR_ACC = {"clean": 0.995, "skewed": 0.93, "faded": 0.84,
            "stamped": 0.79}

# Word accuracy runs below character accuracy everywhere: one wrong
# character is a wrong word, and a wrong word is a wrong field value.
WORD_ACC = {"clean": 0.98, "skewed": 0.86, "faded": 0.71,
            "stamped": 0.63}

# The confidence the reader states per condition. On clean pages it is
# honest. On damaged pages it flatters itself - stated above actual -
# which is exactly what the calibration buckets expose.
CONF_BASE = {"clean": 0.96, "skewed": 0.92, "faded": 0.87,
             "stamped": 0.84}

# Character accuracy after the honest repair for each condition:
# deskew earns its keep where geometry was the damage; enhancement
# cannot invent strokes that are simply absent, and slightly harms;
# masking the stamp region recovers the fields beneath it.
REPAIRED_CHAR_ACC = {"clean": 0.995, "skewed": 0.975, "faded": 0.835,
                     "stamped": 0.86}
REPAIR_NAME = {"clean": "none needed", "skewed": "deskew",
               "faded": "enhance", "stamped": "stamp-mask"}

CONDITIONS = ("clean", "skewed", "faded", "stamped")
BUCKETS = ((0.90, 1.01, "0.90-1.00"), (0.80, 0.90, "0.80-0.90"),
           (0.70, 0.80, "0.70-0.80"))


def _condition_rows(cases):
    rows = {}
    seen = {}
    for c in cases:
        q = c["quality"]
        k = seen.get(q, 0)
        seen[q] = k + 1
        conf = CONF_BASE[q] - (k % 3) * 0.04
        rows.setdefault(q, []).append((c, conf))
    return rows


def score(cases):
    """Per condition: documents, characters, words, both accuracies,
    and the mean stated confidence."""
    out = {}
    for q, items in _condition_rows(cases).items():
        chars = sum(c["fields"] for c, _ in items) * CHARS_PER_FIELD
        words = sum(c["fields"] for c, _ in items) * WORDS_PER_FIELD
        out[q] = {
            "docs": len(items),
            "chars": chars, "words": words,
            "char_acc": CHAR_ACC[q], "word_acc": WORD_ACC[q],
            "char_wrong": round(chars * (1 - CHAR_ACC[q])),
            "word_wrong": round(words * (1 - WORD_ACC[q])),
            "conf": sum(cf for _, cf in items) / len(items),
        }
    return out


def calibrate(cases):
    """Bucket every reading by its stated confidence; report each
    bucket's size and the word accuracy it actually delivered."""
    flat = []
    for q, items in _condition_rows(cases).items():
        for c, conf in items:
            flat.append((conf, WORD_ACC[q], c["fields"]))
    out = []
    for lo, hi, label in BUCKETS:
        sel = [(acc, f) for conf, acc, f in flat if lo <= conf < hi]
        words = sum(f for _, f in sel) * WORDS_PER_FIELD
        right = sum(acc * f for acc, f in sel) * WORDS_PER_FIELD
        out.append({"label": label, "docs": len(sel),
                    "acc": right / words if words else 0.0})
    return out


def repair(cases):
    """Character error per condition before repair, after, delta."""
    sc = score(cases)
    out = {}
    for q in CONDITIONS:
        before = 1 - CHAR_ACC[q]
        after = 1 - REPAIRED_CHAR_ACC[q]
        out[q] = {"name": REPAIR_NAME[q], "before": before,
                  "after": after, "delta": before - after}
    return out


def main(argv):
    if "--show" in argv:
        print("=== THE BENCH, AS BUILT ===")
        print("  score     chars and words per condition, vs stated conf")
        print("  calibrate readings bucketed by the confidence they claim")
        print("  repair    error before, error after, and the delta")
        return 0
    cases = dc.GOLDEN
    sc = score(cases)
    chars = sum(v["chars"] for v in sc.values())
    words = sum(v["words"] for v in sc.values())
    print(f"Golden set through the bench: {len(cases)} documents, "
          f"{sum(c['fields'] for c in cases)} fields, "
          f"{chars} characters, {words} words")
    for q in CONDITIONS:
        v = sc[q]
        print(f"  {q:<8} chars {v['char_acc']:.3f} "
              f"({v['char_wrong']} wrong)  words {v['word_acc']:.3f} "
              f"({v['word_wrong']} wrong)  stated conf {v['conf']:.3f}")
    print("Calibration - what a stated confidence is actually worth:")
    for b in calibrate(cases):
        print(f"  stated {b['label']}: {b['docs']} documents, "
              f"actual word accuracy {b['acc']:.3f}")
    print("Repair - character error before, after, and the delta:")
    for q in CONDITIONS:
        r = repair(cases)
        print(f"  {q:<8} {r[q]['name']:<11} error {r[q]['before']:.3f} "
              f"-> {r[q]['after']:.3f} (delta {r[q]['delta']:+.3f})")
    print("Read the damaged rows first: the reader is honest on clean")
    print("paper and flatters itself exactly where the damage is, its")
    print("stamp readings transcribe the stamp into the fields, and the")
    print("only repair that pays is the one matched to the damage.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
