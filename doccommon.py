"""Course 15 foundation: the frozen Helios document exam.

96 documents (8 types x 12), deterministic, standard library only.
Every lesson in the course measures against this set. The set is frozen
by SHA-256 fingerprint; validate.py pins the fingerprint.
"""
import hashlib
import json

DOC_TYPES = [
    "invoice", "purchase_order", "receipt", "claim_form",
    "contract", "identity_pack", "bank_statement", "shipping_note",
]
QUALITIES = ["clean", "skewed", "faded", "stamped"]
CHANNELS = ["scan", "email", "photo", "api"]

# Per-quality field-extraction accuracy of the two configurations the
# course compares. TEMPLATE_ONLY is the rigid template + OCR dump the
# back office runs today; ENGINEERED is the pipeline this course builds.
TEMPLATE_RATES = {"clean": 0.88, "skewed": 0.64, "faded": 0.58, "stamped": 0.52}
ENGINEERED_RATES = {"clean": 0.97, "skewed": 0.93, "faded": 0.91, "stamped": 0.89}


def build_cases():
    cases = []
    for t, doc_type in enumerate(DOC_TYPES):
        for k in range(12):
            n = t * 12 + k
            cases.append({
                "id": "doc-%03d" % (n + 1),
                "n": n,
                "doc_type": doc_type,
                "quality": QUALITIES[(n + t) % 4],
                "channel": CHANNELS[n % 4],
                # Policy: every fourth document must reach a human reviewer
                # (high value, regulated, or signature-bearing by rotation).
                "must_review": (n % 4 == 3),
                "pages": 1 + (n % 4),
                "fields": 6 + (n % 5),
            })
    return cases


CASES = build_cases()
GOLDEN = CASES[:64]
HELD_BACK = CASES[64:]


def fingerprint(cases=CASES):
    payload = json.dumps(cases, sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()


def expected_accuracy(cases, rates):
    """Mean per-document field accuracy under a rate table."""
    return sum(rates[c["quality"]] for c in cases) / len(cases)


def routed_to_review(cases, config):
    """Documents a configuration sends to human review.

    TEMPLATE_ONLY files everything straight through (routes none);
    ENGINEERED routes every must-review document by construction.
    """
    if config == "template":
        return 0
    return sum(1 for c in cases if c["must_review"])
