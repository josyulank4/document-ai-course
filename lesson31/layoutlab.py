"""Lesson 31 - The Layout Lab: Reading the Page as Geometry.

Lesson 29 set the discipline: a value without an address is a
claim, reading order is a recorded choice, anchors pair labels
with values, and placement is scored beside characters and words.
This lesson builds that reader. It lays each golden document out
in zones and blocks, reads it two ways - the naive stream order
that treats the page as one zone and one column, and the
engineered order that zones first, anchors each field, and routes
its own layout doubt - and measures both. The constants are a
plain stand-in model; the discipline is the lesson: place by
evidence, score the placement, and never let a field the reader
could not place pass as a field it read.
"""
import doccommon as dc

# Two-column forms among the golden types: their fields sit in
# left and right columns, so stream order interleaves them.
COLUMN_TYPES = ("invoice", "claim_form", "contract")

# The chance an anchor label is found beside its value, per
# document condition. Skew bends the geometry, fading thins the
# print, and a stamp can sit on the label itself.
ANCHOR_RATES = {"clean": 0.98, "skewed": 0.93, "faded": 0.88, "stamped": 0.84}

# A document whose placed fraction falls below this bar is
# routed to a human with the page and the alternatives shown.
LAYOUT_BAR = 0.80


def _roll(n, i, salt=0):
    return (n * 2654435761 + i * 40503 + salt * 974711) % 1000


def zone_of(case, i):
    """The zone field i lives in: header, body, or footer."""
    if i < 2:
        return "header"
    if i == case["fields"] - 1:
        return "footer"
    return "body"


def column_of(case, i):
    """The column field i sits in on a two-column form."""
    if case["doc_type"] in COLUMN_TYPES:
        return i % 2
    return 0


def anchor_found(case, i):
    """Whether the field's anchor label is found beside it."""
    return _roll(case["n"], i) < ANCHOR_RATES[case["quality"]] * 1000


def read_document(case):
    """Lay one document out and read it both ways."""
    fields = []
    for i in range(case["fields"]):
        zone = zone_of(case, i)
        col = column_of(case, i)
        # The naive reader treats the page as one zone and reads
        # row by row across the columns: a field is placed only
        # when it is a body field in the left (or only) column.
        naive_placed = (zone == "body" and col == 0)
        # The engineered reader zones first, then anchors: placed
        # when the anchor is found, unplaced - and routed, never
        # silently wrong - when it is not.
        found = anchor_found(case, i)
        fields.append({
            "index": i, "zone": zone, "column": col,
            "anchor": found,
            "naive_placed": naive_placed,
            "eng_placed": found,
        })
    placed = sum(1 for f in fields if f["eng_placed"])
    confidence = placed / len(fields)
    # Reading-order inversions under the naive order: on a
    # two-column form the stream reads across each row, so every
    # right-column field is read before the left-column field
    # below it - one inversion per right-column field that has a
    # left-column successor.
    inversions = 0
    if case["doc_type"] in COLUMN_TYPES:
        for f in fields:
            if f["column"] == 1 and f["index"] + 1 < case["fields"]:
                inversions += 1
    return {
        "case": case, "fields": fields,
        "naive_placed": sum(1 for f in fields if f["naive_placed"]),
        "eng_placed": placed,
        "unplaced": len(fields) - placed,
        "inversions": inversions,
        "confidence": confidence,
        "routed": confidence < LAYOUT_BAR,
    }


def read_all(cases):
    """Read a set of documents and publish the layout measures."""
    docs = [read_document(c) for c in cases]
    total = sum(len(d["fields"]) for d in docs)
    anchors = {}
    for q in dc.QUALITIES:
        qd = [d for d in docs if d["case"]["quality"] == q]
        qf = [f for d in qd for f in d["fields"]]
        if qf:
            anchors[q] = sum(1 for f in qf if f["anchor"]) / len(qf)
    return {
        "documents": len(docs),
        "fields": total,
        "docs": docs,
        "naive_placed": sum(d["naive_placed"] for d in docs),
        "eng_placed": sum(d["eng_placed"] for d in docs),
        "unplaced": sum(d["unplaced"] for d in docs),
        "inversions": sum(d["inversions"] for d in docs),
        "anchors_by_quality": anchors,
        "routed": sum(1 for d in docs if d["routed"]),
        "two_column_docs": sum(
            1 for d in docs if d["case"]["doc_type"] in COLUMN_TYPES),
    }


def main(argv):
    if "--show" in argv:
        print("=== THE LAYOUT READER, AS BUILT ===")
        print("  zones    header names, body carries, footer totals")
        print("  anchors  a label found beside its value, or the "
              "field is unplaced")
        print("  order    zones first, columns down, the choice recorded")
        print("  doubt    a document under the bar goes to a human, "
              "page in hand")
        return 0
    r = read_all(dc.GOLDEN)
    print("Layout lab: the golden %d laid out in zones and blocks"
          % r["documents"])
    print("Fields: %d across %d documents (%d two-column forms)"
          % (r["fields"], r["documents"], r["two_column_docs"]))
    print("Anchors found by condition: " + ", ".join(
        "%s %.3f" % (q, r["anchors_by_quality"][q]) for q in dc.QUALITIES))
    print("Naive reader: placed %d of %d (%.3f), the rest silently misplaced"
          % (r["naive_placed"], r["fields"], r["naive_placed"] / r["fields"]))
    print("Reading-order inversions under the naive order: %d" % r["inversions"])
    print("Engineered reader: placed %d of %d (%.3f)"
          % (r["eng_placed"], r["fields"], r["eng_placed"] / r["fields"]))
    print("Unplaced and routed with alternatives: %d fields" % r["unplaced"])
    print("Documents routed by layout doubt (placed fraction < %.2f): %d"
          % (LAYOUT_BAR, r["routed"]))
    print("Placement is scored, not assumed - and doubt is routed, not hidden.")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
