"""Lesson 27 - The Rule Checker: Validation as Written Rules.

Lessons 25 and 26 wrote the discipline: a rule is a promise with
four parts - condition, threshold, action, owner - and when rules
disagree, a precedence declared in advance settles it: law first,
then the integrity of the record, then money, then service, with
the stricter verdict winning what rank cannot settle. This lesson
builds the checker that runs those rules over the extractor's
output and logs every firing, every collision and every gap.
The constants are a plain stand-in model; the discipline is the
lesson - no verdict without a rule, no collision without a log,
no silence where a rule should have spoken.
"""
import sys

import doccommon as dc
from lesson23 import extractwire

# The filing bar for regulated types (Lessons 11 and 25): contracts
# and identity packs file only when every present field clears it.
REGULATED_TYPES = ("contract", "identity_pack")
REGULATED_BAR = 0.95

# Precedence ranks (Lesson 26): law, record integrity, money,
# service. Lower rank settles first.
RANK_LAW, RANK_RECORD, RANK_MONEY, RANK_SERVICE = 0, 1, 2, 3

# Strictness within a rank (Lesson 26): the verdict whose error is
# hardest to undo wins - reject, then hold, then route, then file.
STRICTNESS = {"reject": 0, "hold": 1, "route": 2, "file": 3}


def _any_field(doc, pred):
    return any(pred(f) for f in doc["fields"])


# The rule set. Each rule: name, family, rank, action, and the
# condition it fires on - the four parts of Lesson 25, as data.
RULES = [
    {"name": "regulated-bar", "family": "judgement",
     "rank": RANK_LAW, "action": "hold",
     "fires": lambda d: d["case"]["doc_type"] in REGULATED_TYPES
     and _any_field(d, lambda f: f["state"] == "present"
                    and f["conf"] < REGULATED_BAR)},
    {"name": "required-fields", "family": "deterministic",
     "rank": RANK_RECORD, "action": "reject",
     "fires": lambda d: _any_field(
         d, lambda f: f["state"] in ("missing", "empty"))},
    {"name": "illegible-evidence", "family": "deterministic",
     "rank": RANK_RECORD, "action": "route",
     "fires": lambda d: _any_field(
         d, lambda f: f["state"] == "illegible")},
    {"name": "totals-agree", "family": "deterministic",
     "rank": RANK_MONEY, "action": "hold",
     "fires": lambda d: "table" in d
     and d["table"]["difference"] != 0},
    {"name": "field-bar", "family": "judgement",
     "rank": RANK_SERVICE, "action": "route",
     "fires": lambda d: _any_field(
         d, lambda f: f["state"] == "present"
         and f["conf"] < extractwire.FIELD_BAR)},
    {"name": "must-review", "family": "judgement",
     "rank": RANK_SERVICE, "action": "route",
     "fires": lambda d: bool(d["case"]["must_review"])},
]


def check_document(doc):
    """Judge one extracted document. Every rule that fires is
    recorded; the verdict is the winning rule's action under the
    declared precedence, or file when no rule speaks."""
    fired = [r for r in RULES if r["fires"](doc)]
    if not fired:
        return {"case": doc["case"], "fired": [], "winner": None,
                "verdict": "file", "collision": False,
                "settled_by": None}
    winner = min(fired, key=lambda r: (r["rank"],
                                       STRICTNESS[r["action"]]))
    actions = {r["action"] for r in fired}
    collision = len(actions) > 1
    settled_by = None
    if collision:
        top = [r for r in fired if r["rank"] == winner["rank"]]
        settled_by = ("strictness" if len({r["action"] for r in top}) > 1
                      else "rank")
    return {"case": doc["case"], "fired": fired, "winner": winner,
            "verdict": winner["action"], "collision": collision,
            "settled_by": settled_by}


def check_all(cases):
    """Run the extractor, then judge every document it delivered.
    The checker's jurisdiction is the delivered set; the rest of
    the pile is reported as the gap, never silently dropped."""
    result = extractwire.extract_all(cases)
    judged = [check_document(d) for d in result["docs"]]
    return {"judged": judged, "total": len(cases),
            "delivered": len(result["docs"])}


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== THE RULE CHECKER, AS BUILT ===")
        print("  rules      six promises, each with condition, "
              "threshold, action, owner")
        print("  precedence law, record, money, service - declared "
              "before the pile arrives")
        print("  collisions logged with both rules and the "
              "settlement, never absorbed")
        print("  gaps       the undelivered are outside its "
              "jurisdiction, and it says so")
        return 0
    out = check_all(dc.GOLDEN)
    judged = out["judged"]
    firings = {r["name"]: sum(1 for j in judged
                              if r in j["fired"]) for r in RULES}
    verdicts = {v: sum(1 for j in judged if j["verdict"] == v)
                for v in ("file", "route", "hold", "reject")}
    decided = {r["name"]: sum(1 for j in judged
                              if j["winner"] is r) for r in RULES}
    collisions = [j for j in judged if j["collision"]]
    by_rank = sum(1 for j in collisions if j["settled_by"] == "rank")
    by_strict = sum(1 for j in collisions
                    if j["settled_by"] == "strictness")
    from collections import Counter
    pairs = Counter()
    for j in collisions:
        names = [r["name"] for r in j["fired"]]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                ra = next(r for r in RULES if r["name"] == a)
                rb = next(r for r in RULES if r["name"] == b)
                if ra["action"] != rb["action"]:
                    pairs[tuple(sorted((a, b)))] += 1
    top = pairs.most_common(2)
    print(f"Judged: {out['delivered']} documents reached the "
          f"checker of the golden {out['total']}; "
          f"{out['total'] - out['delivered']} never arrived")
    print("firings:   " + ", ".join(f"{n} {firings[n]}"
                                    for n in firings))
    print(f"verdicts:  file {verdicts['file']}, route "
          f"{verdicts['route']}, hold {verdicts['hold']}, reject "
          f"{verdicts['reject']}")
    print("decided:   " + ", ".join(f"{n} {decided[n]}"
                                    for n in decided if decided[n]))
    print(f"collisions: {len(collisions)} documents heard rules "
          f"disagree; {by_rank} settled by rank, {by_strict} by "
          f"strictness within a rank")
    print("pairs:     " + "; ".join(f"{a} against {b}, {c}"
                                    for (a, b), c in top))
    print(f"silent:    field-bar fired {firings['field-bar']} "
          f"times and decided none - outranked on every document "
          f"it touched")
    print(f"gap:       the {out['total'] - out['delivered']} "
          f"documents the pipeline stopped earlier are outside "
          f"the checker's jurisdiction")
    print("No verdict without a rule, no collision without a log.")
    print("The checker grades the pile - and publishes its own "
          "limits with the grades.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
