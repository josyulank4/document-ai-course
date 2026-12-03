"""Lesson 19 demo tool: routelab - segmentation and classification.

Documents do not arrive one at a time; they arrive in packs, and the
frozen corpus arrives the way real mail does - in sender batches,
one type at a time. Before any type may be named, the seams between
documents must be found; after the types are named, the stage must
publish its confusions. routelab does both on the golden 64:

  segment   the documents travel in packs; every true boundary
            carries a seam strength set by the following page's
            condition, and the detector keeps the seams at or above
            its threshold. Missed seams fuse two documents into a
            chimera; phantom seams split one document, and the
            headerless fragment must still be decided.
  classify  each segment head against the eight-type protocol. A
            reading under the confidence bar is a blurred document:
            a split decision, both candidates on the record. A
            reading far under the bar falls to the confusable
            partner type - the pairs are named in the protocol.
  report    the confusion matrix, rows true, columns decided, with
            the heavy off-diagonal cells named as work orders. Two
            types (bank_statement, shipping_note) live only in the
            held-back third of the corpus, so their rows stay empty
            here; their columns still collect confusions.

Deterministic, standard library only. The classifier is a stand-in;
the segmentation, the split decisions and the matrix are the lesson.
"""

import sys

sys.path.insert(0, __file__.rsplit("/", 2)[0])
import doccommon as dc

PACK_SIZES = (2, 1, 3, 2)
SEAM_STRENGTH = {"clean": 0.97, "skewed": 0.94, "faded": 0.88,
                 "stamped": 0.85}
SEAM_THRESHOLD = 0.90

# Classification confidence by condition, before per-document jitter.
CONF_BASE = {"clean": 0.99, "skewed": 0.95, "faded": 0.93,
             "stamped": 0.91}
BLUR_BAR = 0.93    # below: split decision, both candidates recorded
FALL_BAR = 0.86    # at or below: decided as the confusable partner

# The protocol's confusable pairs, named in both directions.
PARTNER = {
    "invoice": "claim_form", "claim_form": "invoice",
    "receipt": "bank_statement", "bank_statement": "receipt",
    "contract": "identity_pack", "identity_pack": "contract",
    "purchase_order": "shipping_note", "shipping_note": "purchase_order",
}
SHORT = {"invoice": "invo", "purchase_order": "purc",
         "receipt": "rcpt", "claim_form": "clai",
         "contract": "cont", "identity_pack": "iden",
         "bank_statement": "bank", "shipping_note": "ship"}


def _packs(cases):
    out, i = [], 0
    while i < len(cases):
        n = PACK_SIZES[len(out) % len(PACK_SIZES)]
        out.append(list(cases[i:i + n]))
        i += n
    return out


def _confidences(cases):
    seen, confs = {}, {}
    for c in cases:
        q = c["quality"]
        k = seen.get(q, 0)
        seen[q] = k + 1
        confs[c["id"]] = CONF_BASE[q] - (k % 3) * 0.03
    return confs


def segment(cases):
    """Seam detection. Returns (segments, stats); a segment is
    {'docs': [...], 'fragment': bool}."""
    segments, true_b, found, phantom = [], 0, 0, 0
    for pack in _packs(cases):
        current = [pack[0]]
        for nxt in pack[1:]:
            true_b += 1
            if SEAM_STRENGTH[nxt["quality"]] >= SEAM_THRESHOLD:
                found += 1
                segments.append({"docs": current, "fragment": False})
                current = [nxt]
            else:
                current.append(nxt)
        segments.append({"docs": current, "fragment": False})
        for c in pack:
            if c["pages"] == 4 and c["quality"] == "stamped":
                phantom += 1
                segments.append({"docs": [c], "fragment": True})
    stats = {"packs": len(_packs(cases)), "true": true_b,
             "found": found, "missed": true_b - found,
             "phantom": phantom,
             "precision": found / (found + phantom),
             "recall": found / true_b}
    return segments, stats


def classify(case, conf):
    """One document against the protocol: (decided, blurred)."""
    if conf <= FALL_BAR:
        return PARTNER[case["doc_type"]], True
    if conf < BLUR_BAR:
        return case["doc_type"], True
    return case["doc_type"], False


def run(cases):
    confs = _confidences(cases)
    segments, stats = segment(cases)
    rows, blurred = [], 0
    for seg in segments:
        head = seg["docs"][0]
        if seg["fragment"]:
            rows.append((head["doc_type"], PARTNER[head["doc_type"]]))
            blurred += 1
            continue
        decided, was_blurred = classify(head, confs[head["id"]])
        blurred += 1 if was_blurred else 0
        for c in seg["docs"]:
            rows.append((c["doc_type"], decided))
    matrix = {t: {u: 0 for u in dc.DOC_TYPES} for t in dc.DOC_TYPES}
    for t, d in rows:
        matrix[t][d] += 1
    correct = sum(matrix[t][t] for t in dc.DOC_TYPES)
    heavy = sorted(((matrix[t][d], t, d) for t in dc.DOC_TYPES
                    for d in dc.DOC_TYPES if t != d and matrix[t][d]),
                   reverse=True)
    return {"stats": stats, "segments": len(segments),
            "rows": len(rows), "blurred": blurred, "matrix": matrix,
            "correct": correct, "accuracy": correct / len(rows),
            "heavy": heavy}


def main(argv):
    if "--show" in argv:
        print("=== THE ROUTING STAGE, AS BUILT ===")
        print("  segment   packs opened, seams found, missed and phantom")
        print("  classify  eight-type protocol, split decisions recorded")
        print("  report    the confusion matrix, heavy cells named")
        return 0
    r = run(dc.GOLDEN)
    s = r["stats"]
    print(f"Golden set in packs: {len(dc.GOLDEN)} documents, "
          f"{s['packs']} packs")
    print(f"seams: {s['true']} true boundaries, {s['found']} found, "
          f"{s['missed']} missed, {s['phantom']} phantom")
    print(f"seam precision {s['precision']:.3f}, seam recall "
          f"{s['recall']:.3f} - missed seams fuse, phantom seams split")
    print(f"segments classified: {r['segments']}; split decisions "
          f"recorded: {r['blurred']}")
    print(f"decisions right: {r['correct']} of {r['rows']} "
          f"(accuracy {r['accuracy']:.3f})")
    print("Confusion matrix (rows true, columns decided):")
    print("       " + " ".join(f"{SHORT[t]:>4}" for t in dc.DOC_TYPES))
    for t in dc.DOC_TYPES:
        print(f"  {SHORT[t]:>4} " + " ".join(
            f"{r['matrix'][t][d]:>4}" for d in dc.DOC_TYPES))
    print("The heavy cells, named as work orders:")
    for n, t, d in r["heavy"][:3]:
        print(f"  {t} read as {d}: {n}")
    print("Bank statements and shipping notes live in the held-back")
    print("third, so their rows wait for the capstone; their columns")
    print("already collect this stage's confusions. A stage that")
    print("publishes its matrix can be improved on evidence; one that")
    print("reports only accuracy can only age.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
