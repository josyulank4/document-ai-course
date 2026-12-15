"""Course 15 validator — foundation + Lessons 7, 11, 15, 19, 23, 27, 31, 35, 39, 43, 50 and 51.

Run from the repo root:  python3 validate.py
Exit code 0 and 'OVERALL: PASS' mean every check passed.
Later lessons extend this file; the check count grows per lesson.
"""
import sys

import doccommon as d

FINGERPRINT = "ee17b0abd7b39eeb1f8de0ff2713e95ed528cf935f70e4283fea85bd15c8529e"

checks = 0
failures = 0


def check(name, ok):
    global checks, failures
    checks += 1
    if not ok:
        failures += 1
    print(("PASS" if ok else "FAIL"), "-", name)


check("corpus holds 96 documents", len(d.CASES) == 96)
check("golden 64 / held-back 32, disjoint",
      len(d.GOLDEN) == 64 and len(d.HELD_BACK) == 32
      and not ({c["id"] for c in d.GOLDEN} & {c["id"] for c in d.HELD_BACK}))
check("8 document types x 12 each",
      all(sum(1 for c in d.CASES if c["doc_type"] == t) == 12 for t in d.DOC_TYPES))
check("quality rotation even (24 each)",
      all(sum(1 for c in d.CASES if c["quality"] == q) == 24 for q in d.QUALITIES))
check("channel rotation even (24 each)",
      all(sum(1 for c in d.CASES if c["channel"] == ch) == 24 for ch in d.CHANNELS))
check("must-review 24 total, 16 golden",
      sum(1 for c in d.CASES if c["must_review"]) == 24
      and sum(1 for c in d.GOLDEN if c["must_review"]) == 16)
check("frozen fingerprint matches", d.fingerprint() == FINGERPRINT)
ta = d.expected_accuracy(d.GOLDEN, d.TEMPLATE_RATES)
check("template-only golden field accuracy ~0.655", abs(ta - 0.655) < 0.01)
ea = d.expected_accuracy(d.GOLDEN, d.ENGINEERED_RATES)
check("engineered golden field accuracy ~0.925", abs(ea - 0.925) < 0.01)
check("engineered beats template on the golden set", ea > ta)
check("template routes 0 to review; engineered routes all 16 golden must-review",
      d.routed_to_review(d.GOLDEN, "template") == 0
      and d.routed_to_review(d.GOLDEN, "engineered") == 16)


import lesson7.docgap as g

check("lesson7 module measures the frozen golden set",
      len(d.GOLDEN) == 64 and sum(c["fields"] for c in d.GOLDEN) == 510)
check("per-condition gap positive for every quality, widest on stamped",
      all(d.ENGINEERED_RATES[q] > d.TEMPLATE_RATES[q] for q in d.QUALITIES)
      and (d.ENGINEERED_RATES["stamped"] - d.TEMPLATE_RATES["stamped"])
      > (d.ENGINEERED_RATES["clean"] - d.TEMPLATE_RATES["clean"]))
check("fields-wrong arithmetic: template ~176, engineered ~38 of 510",
      abs(510 * (1 - ta) - 176) < 1 and abs(510 * (1 - ea) - 38) < 1)
check("docgap main runs clean", g.main([]) == 0)

import lesson11.docpipe as p

_rows = p.run_pipeline(d.GOLDEN)
check("lesson11 pipeline gates the golden set: 16 refused, 16 routed, 4 queued, 28 filed",
      sum(1 for r in _rows if r["stage"] == "capture") == 16
      and sum(1 for r in _rows if r["stage"] == "classify") == 16
      and sum(1 for r in _rows if r["stage"] == "validate") == 4
      and sum(1 for r in _rows if r["stage"] == "filed") == 28)
_read = [r for r in _rows if "accuracy" in r]
check("lesson11 extraction accuracy over read documents is 0.950",
      len(_read) == 32
      and abs(sum(r["accuracy"] for r in _read) / len(_read) - 0.950) < 0.001)
check("lesson11 every must-review document reaches a human",
      all(r["review"] for r in _rows if r["case"]["must_review"]))
check("docpipe main runs clean", p.main([]) == 0 and p.main(["--show"]) == 0)


import lesson15.ocrbench as ob

_sc = ob.score(d.GOLDEN)
check("lesson15 bench grades all four conditions, 16 documents each",
      all(_sc[q]["docs"] == 16 for q in ob.CONDITIONS))
check("lesson15 character accuracy falls with damage, clean to stamped",
      _sc["clean"]["char_acc"] > _sc["skewed"]["char_acc"]
      > _sc["faded"]["char_acc"] > _sc["stamped"]["char_acc"])
_cal = {b["label"]: b for b in ob.calibrate(d.GOLDEN)}
check("lesson15 top confidence bucket is honest (accuracy inside its label)",
      _cal["0.90-1.00"]["acc"] >= 0.90)
check("lesson15 bottom bucket flatters itself (accuracy below its floor)",
      _cal["0.70-0.80"]["acc"] < 0.70)
_rp = ob.repair(d.GOLDEN)
check("lesson15 deskew pays on skewed; enhancement does not pay on faded",
      _rp["skewed"]["after"] < _rp["skewed"]["before"] * 0.5
      and _rp["faded"]["after"] >= _rp["faded"]["before"])
check("ocrbench main runs clean", ob.main([]) == 0 and ob.main(["--show"]) == 0)

import lesson19.routelab as rl

_rr = rl.run(d.GOLDEN)
check("lesson19 seam recall lands in the honest band (0.4-0.7)",
      0.4 < _rr["stats"]["recall"] < 0.7)
check("lesson19 seam precision at least 0.70",
      _rr["stats"]["precision"] >= 0.70)
check("lesson19 matrix accounts for every golden document plus fragments",
      _rr["rows"] == 64 + _rr["stats"]["phantom"]
      and sum(sum(row.values()) for row in _rr["matrix"].values()) == _rr["rows"])
_partner_wrong = sum(_rr["matrix"][t][rl.PARTNER[t]] for t in d.DOC_TYPES)
_other_wrong = sum(n for n, t, dd in _rr["heavy"] if rl.PARTNER[t] != dd)
check("lesson19 confusions concentrate in the named partner pairs",
      _partner_wrong > _other_wrong
      and all(rl.PARTNER[t] == dd for _, t, dd in _rr["heavy"][:2]))
check("routelab main runs clean", rl.main([]) == 0 and rl.main(["--show"]) == 0)


import lesson23.extractwire as ew

_ex = ew.extract_all(d.GOLDEN)
check("lesson23 extractor sees exactly the pipeline's 32 survivors",
      len(_ex["docs"]) == 32)
_fields = [f for _doc in _ex["docs"] for f in _doc["fields"]]
_present = [f for f in _fields if f["state"] == "present"]
_correct = [f for f in _present if f["correct"]]
check("lesson23 delivered field accuracy trails the stage's claim",
      0.90 < len(_correct) / len(_present) < _ex["claimed"])
check("lesson23 field states sum to the fields attempted",
      len(_fields) == sum(1 for _doc in _ex["docs"]
                          for _ in _doc["fields"])
      and {f["state"] for f in _fields}
      == {"present", "missing", "empty", "illegible"})
_tabs = [_doc["table"] for _doc in _ex["docs"] if "table" in _doc]
check("lesson23 row recall is high but not perfect",
      0.90 < sum(len(t["rows"]) for t in _tabs)
      / sum(t["rows_true"] for t in _tabs) < 1.0)
check("lesson23 every total difference is exactly the missed rows",
      all(t["difference"] == t["missed_amount"] for t in _tabs)
      and any(t["difference"] > 0 for t in _tabs))
check("extractwire main runs clean", ew.main([]) == 0 and ew.main(["--show"]) == 0)

import lesson27.rulecheck as rc

_rc = rc.check_all(d.GOLDEN)
_judged = _rc["judged"]
check("lesson27 checker judges exactly the delivered 32",
      len(_judged) == 32 and _rc["delivered"] == 32
      and _rc["total"] - _rc["delivered"] == 32)
_verdicts = {v: sum(1 for j in _judged if j["verdict"] == v)
             for v in ("file", "route", "hold", "reject")}
check("lesson27 verdicts cover the judged set, rejection heaviest",
      sum(_verdicts.values()) == 32
      and _verdicts["reject"] > _verdicts["hold"]
      > _verdicts["route"] == _verdicts["file"] == 2)
_firings = {r["name"]: sum(1 for j in _judged if r in j["fired"])
            for r in rc.RULES}
check("lesson27 required-fields fires most, totals-agree least",
      _firings["required-fields"] == max(_firings.values())
      and _firings["totals-agree"] == min(_firings.values()))
_coll = [j for j in _judged if j["collision"]]
check("lesson27 collisions logged and settled both ways",
      len(_coll) == 24
      and any(j["settled_by"] == "rank" for j in _coll)
      and any(j["settled_by"] == "strictness" for j in _coll))
check("lesson27 field-bar fires often and decides nothing",
      _firings["field-bar"] > 10
      and not any(j["winner"] is not None
                  and j["winner"]["name"] == "field-bar"
                  for j in _judged))
check("rulecheck main runs clean", rc.main([]) == 0 and rc.main(["--show"]) == 0)


import lesson31.layoutlab as ll

_ll = ll.read_all(d.GOLDEN)
check("lesson31 layout reader lays out the golden 64 and their 510 fields",
      _ll["documents"] == 64 and _ll["fields"] == 510
      and _ll["two_column_docs"] == 36)
check("lesson31 anchors degrade with condition, stamped worst",
      _ll["anchors_by_quality"]["clean"] > _ll["anchors_by_quality"]["skewed"]
      > _ll["anchors_by_quality"]["faded"]
      > _ll["anchors_by_quality"]["stamped"])
check("lesson31 naive reader places under half and misplaces silently",
      _ll["naive_placed"] / _ll["fields"] < 0.5
      and _ll["naive_placed"] + 271 == _ll["fields"])
check("lesson31 engineered reader places about nine in ten",
      0.85 < _ll["eng_placed"] / _ll["fields"] < 0.95
      and _ll["eng_placed"] + _ll["unplaced"] == _ll["fields"])
check("lesson31 naive order inverts on two-column forms",
      _ll["inversions"] > 100
      and all(x["inversions"] == 0 for x in _ll["docs"]
              if x["case"]["doc_type"] not in ll.COLUMN_TYPES))
check("lesson31 layout doubt routes whole documents to a human",
      _ll["routed"] == 13
      and all(x["routed"] == (x["confidence"] < ll.LAYOUT_BAR)
              for x in _ll["docs"]))
check("layoutlab main runs clean", ll.main([]) == 0 and ll.main(["--show"]) == 0)


import lesson35.reviewfit as rf

_rf = rf.score_all(d.GOLDEN)
_fit = rf.fit_thresholds(_rf)
_naive = rf.route(_rf, 0.85, 0.60)
_cal = rf.calibration(_rf)
check("lesson35 reviewfit scores the 32 delivered documents",
      len(_rf) == 32
      and all(0.0 <= r["score"] <= 1.0 for r in _rf))
check("lesson35 ground truth splits 22 sound / 10 flawed",
      sum(1 for r in _rf if r["sound"]) == 22
      and sum(1 for r in _rf if not r["sound"]) == 10)
check("lesson35 fitted borders are bar 0.95, floor 0.50",
      _fit["bar"] == 0.95 and _fit["floor"] == 0.50)
check("lesson35 fitted policy files 1 with zero wrong filings",
      _fit["filed"] == 1 and _fit["wrong"] == 0
      and _fit["presented"] == 1)
check("lesson35 fitted cost beats the naive round bar and review-all",
      _fit["cost"] == 190 and _naive["cost"] == 418
      and _fit["cost"] < len(_rf) * rf.REVIEW_COST)
check("lesson35 must-review documents are reviewed under the fit",
      _fit["reviewed"] == 30
      and sum(1 for r in _rf if r["must_review"]) == 7)
check("lesson35 calibration mass sits at 0.90-0.95, sound rate 0.739",
      any(b["lo"] == 0.90 and b["docs"] == 23
          and abs(b["sound_rate"] - 0.739) < 0.001 for b in _cal))
check("reviewfit main runs clean", rf.main([]) == 0 and rf.main(["--show"]) == 0)


import lesson39.docguard as dg

_dg_docs = ew.extract_all(d.GOLDEN)["docs"]
_dg = dg.run_battery(_dg_docs)
check("lesson39 battery builds 102 attacks across all four families",
      _dg["attacks"] == 102
      and {a["family"] for a in dg.build_battery(_dg_docs)}
      == {"injection", "leak", "misroute", "access"})
check("lesson39 trusting desk breaches in every family (86 in all)",
      _dg["naive_breaches"] == 86
      and _dg["injection"]["naive_breach"] == 11
      and _dg["leak"]["naive_breach"] == 27
      and _dg["misroute"]["naive_breach"] == 16
      and _dg["access"]["naive_breach"] == 32)
check("lesson39 guarded channel takes no payload; screen catches 8, misses 3 quiet",
      _dg["injection"]["guard_breach"] == 0
      and _dg["injection"]["caught"] == 8
      and _dg["injection"]["missed"] == 3)
check("lesson39 guarded redaction leaks only the smudged copy",
      _dg["leak"]["guard_breach"] == 1
      and _dg["leak"]["views"] == 27 and _dg["leak"]["refused"] == 0)
check("lesson39 guarded intake files 4 of 16 relabelled (shape 8, policy 4)",
      _dg["misroute"]["guard_breach"] == 4
      and _dg["misroute"]["shape"] == 8
      and _dg["misroute"]["policy"] == 4)
check("lesson39 guarded desk releases nothing wrongfully, refuses one genuine asker",
      _dg["access"]["guard_breach"] == 0
      and _dg["access"]["requests"] == 48
      and _dg["access"]["refusals"] == 1)
check("lesson39 priced ledger: guarded 827 against trusting 8600",
      _dg["guard_cost"] == 827 and _dg["naive_cost"] == 8600
      and _dg["guard_breaches"] == 5 and _dg["stops"] == 52)
check("docguard main runs clean", dg.main([]) == 0 and dg.main(["--show"]) == 0)


import lesson43.costpage as cp

_cp_rows = rf.score_all(d.GOLDEN)
_cp = cp.summarise(cp.build_ledger(_cp_rows))
check("lesson43 ledger costs the 32 delivered documents, 74 pages",
      _cp["documents"] == 32 and _cp["pages"] == 74)
check("lesson43 page layer: template dump 74, engineered repairs 185",
      _cp["template"]["pages"] == 74 and _cp["engineered"]["pages"] == 185)
check("lesson43 processing layer: engineered dearer per document (160 vs 96)",
      _cp["template"]["processing"] == 96
      and _cp["engineered"]["processing"] == 160)
check("lesson43 decision layer: engineered pays the fitted 190, template none",
      _cp["engineered"]["decisions"] == 190
      and _cp["template"]["decisions"] == 0
      and _cp["decisions"] == {"file": 1, "review": 30, "present": 1})
check("lesson43 loss layer: template files 10 flawed wrongly for 400, engineered none",
      _cp["template"]["loss"] == 400 and _cp["wrong_template"] == 10
      and _cp["engineered"]["loss"] == 0 and _cp["wrong_engineered"] == 0)
check("lesson43 storage layer: 406 under both desks, the fixed layer",
      _cp["template"]["storage"] == 406
      and _cp["engineered"]["storage"] == 406)
check("lesson43 totals: engineered 941 undercuts template 976 only via the loss layer",
      _cp["template"]["total"] == 976 and _cp["engineered"]["total"] == 941)
check("lesson43 weak spots printed: engineered dearer on claim_form, purchase_order, identity_pack",
      _cp["dearer"] == {"claim_form": 76, "purchase_order": 26,
                        "identity_pack": 22})
check("costpage main runs clean", cp.main([]) == 0 and cp.main(["--show"]) == 0)

import lesson50.docstack as ds

_ds_run, _ds_checks = ds.control_checks()
check("lesson50 stack gates the golden 64 as Lesson 11 built them (16/16/4/28, 32 delivered)",
      _ds_run["stages"] == {"capture": 16, "classify": 16,
                            "validate": 4, "filed": 28}
      and _ds_run["delivered"] == 32)
check("lesson50 control reproduces every baseline line (10 checks, all MATCH)",
      len(_ds_checks) == 10 and all(c[3] for c in _ds_checks))
check("lesson50 route at the frozen borders reproduces the fitted outcome (1/30/1, 0 wrong, cost 190)",
      (_ds_run["route"]["filed"], _ds_run["route"]["reviewed"],
       _ds_run["route"]["presented"], _ds_run["route"]["wrong"],
       _ds_run["route"]["cost"]) == (1, 30, 1, 0, 190)
      and ds.FITTED_BAR == 0.95 and ds.FITTED_FLOOR == 0.50)
check("lesson50 stack ledger at the frozen borders equals Lesson 43's own (976 / 941)",
      _ds_run["ledger"]["template"]["total"] == 976
      and _ds_run["ledger"]["engineered"]["total"] == 941
      and _ds_run["ledger"]["dearer"] == {"claim_form": 76,
                                          "purchase_order": 26,
                                          "identity_pack": 22})
check("lesson50 rules judge the delivered 32 inside the stack (reject 20, hold 8, route 2, file 2)",
      _ds_run["verdicts"] == {"file": 2, "route": 2, "hold": 8,
                              "reject": 20})
check("lesson50 guard works the golden line: 32 screened, no stops, no leaks, no refused views",
      _ds_run["guard"]["screened"] == 32
      and _ds_run["guard"]["stops"] == 0
      and _ds_run["guard"]["leaks"] == 0
      and _ds_run["guard"]["views_refused"] == 0
      and _ds_run["guard"]["views_released"] == 32)
check("lesson50 delivered accuracy on golden: 173/186 = 0.930, floor 0.600 beside the mean",
      _ds_run["accuracy"]["overall"]["correct"] == 173
      and _ds_run["accuracy"]["overall"]["present"] == 186
      and abs(_ds_run["accuracy"]["overall"]["accuracy"] - 0.930) < 0.001
      and abs(_ds_run["accuracy"]["floor"] - 0.600) < 0.001)
check("docstack main runs clean", ds.main([]) == 0 and ds.main(["--show"]) == 0)

import lesson50.exam as ex

_ex = ds.run_stack(d.HELD_BACK)
_ex_naive = rf.route(_ex["rows"], 0.85, 0.60)
_ex_verdict, _ex_rules = ex.readiness(True, _ex)
check("lesson51 exam gates the held-back 32 (8 refused, 8 routed, 2 queued, 14 filed; 16 delivered)",
      _ex["stages"] == {"capture": 8, "classify": 8,
                        "validate": 2, "filed": 14}
      and _ex["delivered"] == 16 and _ex["cases"] == 32)
check("lesson51 exam delivered accuracy 94/101 = 0.931; new types bank_statement 0.974, shipping_note 0.861",
      _ex["accuracy"]["overall"]["correct"] == 94
      and _ex["accuracy"]["overall"]["present"] == 101
      and abs(_ex["accuracy"]["by_type"]["bank_statement"]["accuracy"] - 0.974) < 0.001
      and abs(_ex["accuracy"]["by_type"]["shipping_note"]["accuracy"] - 0.861) < 0.001
      and abs(_ex["accuracy"]["by_type"]["identity_pack"]["accuracy"] - 0.962) < 0.001)
check("lesson51 floor printed beside the mean: weakest delivered document (doc-091) read at 0.250",
      abs(_ex["accuracy"]["floor"] - 0.250) < 0.001
      and ex.wrong_filings(_ex) == [])
check("lesson51 routing at the frozen borders on unrehearsed ground: files 0, reviews 16, cost 96, zero wrong",
      (_ex["route"]["filed"], _ex["route"]["reviewed"],
       _ex["route"]["presented"], _ex["route"]["wrong"],
       _ex["route"]["cost"]) == (0, 16, 0, 0, 96)
      and _ex_naive["cost"] == 126 and _ex_naive["wrong"] == 2)
check("lesson51 exam ledger: engineered 533 undercuts template 536 only via the loss layer (200 vs 0)",
      _ex["ledger"]["template"]["total"] == 536
      and _ex["ledger"]["engineered"]["total"] == 533
      and _ex["ledger"]["template"]["loss"] == 200
      and _ex["ledger"]["engineered"]["loss"] == 0
      and _ex["ledger"]["dearer"] == {"bank_statement": 41,
                                      "identity_pack": 4})
check("lesson51 guard works the exam line: 16 screened, no leaks, no refused views",
      _ex["guard"]["screened"] == 16
      and _ex["guard"]["leaks"] == 0
      and _ex["guard"]["views_refused"] == 0)
check("lesson51 readiness verdict READY, read from the three declared rules, all passing",
      _ex_verdict == "READY" and len(_ex_rules) == 3
      and all(r[1] for r in _ex_rules))
check("lesson51 the exam spends the set but never moves it: fingerprint still pinned after the runs",
      d.fingerprint() == FINGERPRINT)
check("exam main runs clean", ex.main([]) == 0 and ex.main(["--show"]) == 0)

print(f"CHECKS {checks}, FAILURES {failures}")
print("OVERALL:", "PASS" if failures == 0 else "FAIL")
sys.exit(0 if failures == 0 else 1)
