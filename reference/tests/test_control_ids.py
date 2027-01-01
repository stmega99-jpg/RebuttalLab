"""Every P1b-1 control has a stable identifier, and the registry says what changed since the two audited commits (A-92)."""
import json
import unittest

from . import gen_control_ids as g
from .controls import CONTROLS
from .controls_p1b1 import NEW


# The 11 controls whose expectation changed in the eighth audit (second ruling on A-146, see test_the_expectation_changes_of_the_eighth_audit...):
# they appear in every "changed since" list of the earlier audits too, because the earlier baselines hold their old expectation.
EIGHTH = ["P1B1-065", "P1B1-067", "P1B1-068", "P1B1-338", "P1B1-339", "P1B1-340", "P1B1-341", "P1B1-342", "P1B1-343", "P1B1-344", "P1B1-345"]


class ControlIds(unittest.TestCase):
    def current(self):
        return [(n, k, s, sorted(c)) for n, k, b, s, c, t in NEW]

    def test_the_registry_is_current_and_ids_are_unique(self):
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(registry, json.loads(json.dumps(g.build(self.current()), sort_keys=True, ensure_ascii=False)))
        ids = [e["id"] for e in registry["controls"]]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(len(ids), len(NEW))
        self.assertFalse(set(e["name"] for e in registry["controls"]) & {c[0] for c in CONTROLS}, "no overlap with the 287 P1a controls")

    def test_the_audited_controls_keep_their_expectations(self):
        """Nothing that an audited commit already had has a changed expectation (a change needs a reported reason: see P1B1-NUMERIC.md)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = [e["name"] for e in registry["controls"] if "expectation_changed_since_5a23fb0" in e]
        # one change in the third audit (A-97), recorded in P1B1-NUMERIC.md section 10: a note-only edit of a retired fact is the same
        # fact and stays retired (numeric_source_retired); the old semantics (the id reused for another content) has its own control
        # and one in the fourth audit (A-114, P1B1-247): the common value of the two unspecified values is an end of both intervals
        # and the three of the eighth audit (P1B1-065, 067, 068: a same-observation duplicate with another value is no duplicate, A-146)
        self.assertEqual(changed, ["a duplicate registration retired with a record (A-64)",
                                   "a resolution after the approval leaves the approval pending (A-64)",
                                   "a resolution after an independent approval cannot be judged away (A-64)",
                                   "a retired fact id is used again in a later version (A-64)",
                                   "the same two values with an unspecified tie rule: they may be one value (A-80)"])
        by = {e["first_in"] for e in registry["controls"]}
        self.assertEqual(by, {"110b371", "5a23fb0", "second audit", "third audit", "fourth audit", "fifth audit", "sixth audit", "seventh audit", "eighth audit", "ninth audit", "tenth audit", "eleventh audit", "twelfth audit", "thirteenth audit"})
        kept = sum(1 for e in registry["controls"] if e["first_in"] == "110b371")
        self.assertEqual(kept + len(registry["in_110b371_but_not_current"]), 153, "every control of the first round is kept or accounted for")

    def test_the_expectation_changes_of_the_third_audit_are_exactly_the_documented_ones(self):
        """Only these controls changed since c8bd0da (A-93, A-97, A-98); the 320 controls of c8bd0da are the baseline otherwise.
        Each is documented in P1B1-NUMERIC.md section 10 with the old input, the old and the new expectation and the reason."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = sorted(e["id"] for e in registry["controls"] if "changed_since_c8bd0da" in e)
        # P1B1-247 changed in the fourth audit (A-114); the six others in the third
        self.assertEqual(changed, sorted(["P1B1-075", "P1B1-247", "P1B1-250", "P1B1-254", "P1B1-264", "P1B1-289", "P1B1-290"] + EIGHTH[:3]))  # 338 .. 345 are new in the third audit
        base = g.load("p1b1_controls_c8bd0da.json")
        self.assertEqual(len(base), 320)
        current = {e["name"]: e for e in registry["controls"]}
        kept = [r for r in base if r["name"] in current]
        self.assertEqual(len(kept), 319, "one control of c8bd0da is renamed (P1B1-264), every other one keeps its name")
        self.assertEqual([e["id"] for e in registry["controls"] if e["first_in"] == "third audit"].__len__(), 115)
        # the counts of the second-round controls at c8bd0da, from the baseline file itself (A-100.1): normal 22, anomaly 50 (44 blocked + 6 draft_only)
        second = [r for r in base if r["name"] not in {x["name"] for x in g.load("p1b1_controls_5a23fb0.json")}]
        self.assertEqual(len(second), 72)
        counts = {}
        for r in second:
            key = ("normal" if r["kind"] == "normal" else "anomaly", r["state"])
            counts[key] = counts.get(key, 0) + 1
        self.assertEqual(counts, {("normal", "ready"): 22, ("anomaly", "blocked"): 44, ("anomaly", "draft_only"): 6})

    def test_the_expectation_changes_of_the_fourth_audit_are_exactly_the_documented_ones(self):
        """Since 5729adf (435 controls): P1B1-247 (A-114) and P1B1-434 (A-116) only, each in P1B1-NUMERIC.md section 11."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = sorted(e["id"] for e in registry["controls"] if "changed_since_5729adf" in e)
        # P1B1-435 changed later, in the fifth audit (A-121); P1B1-432 and P1B1-433 in the sixth (A-137)
        self.assertEqual(changed, sorted(["P1B1-247", "P1B1-432", "P1B1-433", "P1B1-434", "P1B1-435"] + EIGHTH))
        base = g.load("p1b1_controls_5729adf.json")
        self.assertEqual(len(base), 435)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        self.assertEqual(sum(1 for e in registry["controls"] if e["first_in"] == "fourth audit"), 83)

    def test_the_sentence_changes_of_the_fourth_audit_are_recorded(self):
        """A-119: the 96 P1b-1 controls whose sentence changed (the earlier phrase, the registered-runs phrase), by identifier; P1a: none."""
        rows = g.load("p1b1_text_changes_5729adf.json")
        self.assertEqual(len(rows), 96)
        self.assertEqual(len({r["id"] for r in rows}), 96)
        by_name = {n: b for n, k, b, s, c, t in NEW}
        for r in rows:
            data = by_name[r["name"]]()
            self.assertEqual([c["rendering"]["text"] for c in data["claims"]], r["new"], r["id"])
            for old, new in zip(r["old"], r["new"]):
                if old != new:
                    self.assertNotIn("registered", old)
                    self.assertTrue("registered run" in new or "reported by the source" in new, r["id"])

    def test_the_expectation_changes_of_the_fifth_audit_are_exactly_the_documented_ones(self):
        """Since ca70869 (518 controls): P1B1-435 only (A-121), in P1B1-NUMERIC.md section 12; 148 new controls; no sentence change."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = sorted(e["id"] for e in registry["controls"] if "changed_since_ca70869" in e)
        # P1B1-432 and P1B1-433 changed later, in the sixth audit (A-137)
        self.assertEqual(changed, sorted(["P1B1-432", "P1B1-433", "P1B1-435"] + EIGHTH))
        base = g.load("p1b1_controls_ca70869.json")
        self.assertEqual(len(base), 518)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        self.assertEqual(sum(1 for e in registry["controls"] if e["first_in"] == "fifth audit"), 148)

    def test_the_new_controls_of_the_sixth_audit(self):
        """268 new controls (P1B1-667 ..): 252 of tests/repro_audit7.py (A-131 80, A-132 64, A-133 20, A-134 16, A-135 24, A-136 32, A-137 16)
        and 16 added after the mutation run; their expectations are written by hand in controls_p1b1.py, none is taken from a run."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "sixth audit"]
        self.assertEqual(len(new), 268)
        self.assertEqual(new[0]["id"], "P1B1-667")
        self.assertEqual(new[-1]["id"], "P1B1-934")
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(667, 935)])
        self.assertEqual(len(registry["controls"]), 2481, "1138 of the audited commit, the 530 of the eighth audit, the 298 of the ninth audit, the 76 of the tenth audit, the 107 of the eleventh audit, the 170 of the twelfth audit and the 162 of the thirteenth audit")
        self.assertEqual(sum(1 for e in new if e["kind"] == "normal"), sum(1 for c in NEW[666:934] if c[1] == "normal"))
        self.assertFalse(any("changed_since_94bc1aa" in e for e in new))

    def test_the_expectation_changes_of_the_sixth_audit_are_exactly_the_documented_ones(self):
        """Since 94bc1aa (666 controls): P1B1-432 and P1B1-433 only (A-137: a literature aggregate's selection check keeps its own
        required_check_unknown beside the independent literature reasons), in P1B1-NUMERIC.md section 13."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = {e["id"]: e["changed_since_94bc1aa"] for e in registry["controls"] if "changed_since_94bc1aa" in e}
        self.assertEqual({i: c for i, c in changed.items() if i not in EIGHTH},
                         {"P1B1-432": dict(kind="anomaly", state="blocked", codes=["numeric_source_record_mismatch"]),
                          "P1B1-433": dict(kind="anomaly", state="draft_only", codes=["numeric_source_unverified"])})
        self.assertEqual(sorted(i for i in changed if i in EIGHTH), EIGHTH)
        base = g.load("p1b1_controls_94bc1aa.json")
        self.assertEqual(len(base), 666)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])

    def test_the_new_controls_of_the_seventh_audit(self):
        """204 new controls (P1B1-935 .. P1B1-1138): the 184 cases of tests/repro_audit8.py (A-138 24, A-139 64, A-140 58, A-141 38) and the 20 of
        the mutation round (A-140: literature, best_of_runs without a group, a group statistic; A-138: a mean of three runs); their expectations are written by hand in
        controls_p1b1.py, none is taken from a run."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "seventh audit"]
        self.assertEqual(len(new), 204)
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(935, 1139)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[934:1138]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-138": 28, "A-139": 64, "A-140": 74, "A-141": 38})
        self.assertGreater(sum(1 for e in new if e["kind"] == "normal"), 40, "normal controls stay ready: nothing is held to pass")
        self.assertFalse(any("changed_since_e2859f0" in e for e in new))

    def test_the_expectation_changes_of_the_seventh_audit_are_exactly_the_documented_ones(self):
        """Since e2859f0 (934 controls): none. No control of the audited commit changes its kind, state or codes; the 287 P1a controls are
        unchanged too (tests/test_controls.py, tests/baselines). A change would need its id, old and new expectation and reason here."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = {e["id"]: e["changed_since_e2859f0"] for e in registry["controls"] if "changed_since_e2859f0" in e}
        self.assertEqual(sorted(changed), EIGHTH, "only the 11 of the eighth audit (second ruling on A-146), documented in the test below")
        base = g.load("p1b1_controls_e2859f0.json")
        self.assertEqual(len(base), 934)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        by_name = {n: (k, s, sorted(c)) for n, k, b, s, c, t in NEW}
        eighth = {e["name"] for e in registry["controls"] if e["id"] in EIGHTH}
        self.assertEqual({r["name"] for r in base if by_name[r["name"]] != (r["kind"], r["state"], r["codes"])}, eighth)

    def test_the_new_controls_of_the_eighth_audit(self):
        """530 new controls (P1B1-1139 .. P1B1-1668) from the cases of tests/repro_audit9.py in both modes (A-142 50, A-143 64, A-144 16, A-145 52,
        A-146 120 and 10 for the literature branch, A-147 86, A-148 102, A-149 30); their expectations are written by hand in controls_p1b1.py from the
        requirement of each finding, none is taken from a run. Left out: the cases that bind the impossible aggregate (A-143, A-144) and the
        A-147 combinations that the finding does not require; they stay in repro_audit9.py and tests/test_audit8.py."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "eighth audit"]
        self.assertEqual(len(new), 530)
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(1139, 1669)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[1138:1668]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-142": 50, "A-143": 64, "A-144": 16, "A-145": 52, "A-146": 120, "A-146S": 10, "A-147": 86, "A-148": 102, "A-149": 30})
        self.assertGreater(sum(1 for e in new if e["kind"] == "normal"), 40, "normal controls stay ready: nothing is held to pass")
        self.assertFalse(any("changed_since_032f9f0" in e for e in new))
        self.assertEqual([e["id"] for e in new if "earlier_name" in e], ["P1B1-1196", "P1B1-1256"], "renamed in the second ruling: ready -> blocked (A-146)")

    def test_the_new_controls_of_the_ninth_audit(self):
        """298 new controls (P1B1-1669 ..) from the cases of tests/repro_audit10.py in both modes (A-151 100, A-152 58, A-153 42, A-154 98); expectations
        written by hand in controls_p1b1.py. Stages 2, 3 and 4 of the ninth audit; the stage of A-150 adds none. No control of the 1668 before
        changes its expectation (baseline p1b1_controls_0050a6f.json)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "ninth audit"]
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(1669, 1967)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[1668:1966]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-151": 100, "A-152": 58, "A-153": 42, "A-154": 98})
        self.assertFalse(any("changed_since_0050a6f" in e for e in registry["controls"]), "no existing control changed in the ninth audit")
        base = g.load("p1b1_controls_0050a6f.json")
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:1668]])

    def test_the_new_controls_of_the_tenth_audit(self):
        """76 new controls (P1B1-1967 .. 2042), a selection of the cases of tests/repro_audit11.py in both modes with hand-written expectations
        (A-155 10, A-156 10, A-157 12, A-158 12, A-159 12, ruling 1 8, ruling 2 4, ruling 5 8). No control of the 1966 before changes its expectation,
        its construction or its name (baseline p1b1_controls_b401a1f.json): the A-156 change of the tenth audit is a case of tests/repro_audit10.py
        and tests/test_audit9.py, which are not controls."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "tenth audit"]
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(1967, 2043)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[1966:2042]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-155": 10, "A-156": 10, "A-157": 12, "A-158": 12, "A-159": 12, "R-1": 8, "R-2": 4, "R-5": 8})
        self.assertFalse(any("changed_since_b401a1f" in e for e in registry["controls"]), "no existing control changed in the tenth audit")
        base = g.load("p1b1_controls_b401a1f.json")
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:1966]])
        self.assertEqual([(r["kind"], r["state"], r["codes"]) for r in base], [(k, s, sorted(c)) for _n, k, _b, s, c, _t in NEW[:1966]])

    def test_the_new_controls_of_the_eleventh_audit(self):
        """107 new controls (P1B1-2043 .. 2149), a selection of the cases of tests/repro_audit12.py in both modes with hand-written expectations
        (A-161 28, A-162 22, A-160 29, A-163 28). No control of the 2042 before changes its expectation, its construction or its name (baseline p1b1_controls_35a56f7.json)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "eleventh audit"]
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(2043, 2150)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[2042:2149]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-161": 28, "A-162": 22, "A-160": 29, "A-163": 28})
        self.assertFalse(any("changed_since_35a56f7" in e for e in registry["controls"]), "no existing control of the 2042 changed in the eleventh audit (the A-156 change of the tenth audit is a reproduction case, not a control: CONTROLS.md, change history)")
        base = g.load("p1b1_controls_35a56f7.json")
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:2042]])
        self.assertEqual([(r["kind"], r["state"], r["codes"]) for r in base], [(k, s, sorted(c)) for _n, k, _b, s, c, _t in NEW[:2042]])

    def test_the_new_controls_of_the_twelfth_audit(self):
        """170 new controls (P1B1-2150 ..), a selection of the cases of tests/repro_audit13.py in both modes with hand-written expectations (A-165 30,
        A-166 42, A-167 46, A-168 40, A-169 12). No control of the 2149 before changes its expectation, its construction or its name (baseline p1b1_controls_6962e0e.json)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "twelfth audit"]
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(2150, 2320)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[2149:2319]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-165": 30, "A-166": 42, "A-167": 46, "A-168": 40, "A-169": 12})
        self.assertFalse(any("changed_since_6962e0e" in e for e in registry["controls"]), "no existing control of the 2149 changed in the twelfth audit")
        base = g.load("p1b1_controls_6962e0e.json")
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:2149]])
        self.assertEqual([(r["kind"], r["state"], r["codes"]) for r in base], [(k, s, sorted(c)) for _n, k, _b, s, c, _t in NEW[:2149]])

    def test_the_new_controls_of_the_thirteenth_audit(self):
        """162 new controls (P1B1-2320 .. 2481), a selection of the cases of tests/repro_audit14.py in both modes with hand-written expectations (A-170 26,
        A-171 42, A-172 30, A-173 30, A-174 34; A-175 is a test of the mutant log, no control). No control of the 2319 before changes its expectation, its
        construction or its name (baseline p1b1_controls_8391b8b.json)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "thirteenth audit"]
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(2320, 2482)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[2319:]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-170": 26, "A-171": 42, "A-172": 30, "A-173": 30, "A-174": 34})
        self.assertFalse(any("changed_since_8391b8b" in e for e in registry["controls"]), "no existing control of the 2319 changed in the thirteenth audit")
        base = g.load("p1b1_controls_8391b8b.json")
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:2319]])
        self.assertEqual([(r["kind"], r["state"], r["codes"]) for r in base], [(k, s, sorted(c)) for _n, k, _b, s, c, _t in NEW[:2319]])

    def test_the_expectation_changes_of_the_eighth_audit_are_exactly_the_documented_ones(self):
        """Since 032f9f0 (1138 controls): exactly the 11 controls below, all because of the second ruling on A-146 (a retired record leaves the
        evidence only when it is the same observation AND compatible with a live record; the construction of every one of them registers the
        same run twice with 74.84 and 61.00, so the retirement as duplicate_registration used to hide a contradiction and now the contradiction
        is reported: numeric_fact_contradiction, a block). Names and constructions are unchanged; kind follows the state."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = {e["id"]: e["changed_since_032f9f0"] for e in registry["controls"] if "changed_since_032f9f0" in e}
        ready, pending = dict(kind="normal", state="ready", codes=[]), dict(kind="anomaly", state="draft_only")
        self.assertEqual(changed, {
            "P1B1-065": ready,
            "P1B1-067": dict(pending, codes=["approval_impact_pending"]),
            "P1B1-068": dict(pending, codes=["approval_impact_pending", "signature_not_applicable"]),
            "P1B1-338": dict(pending, codes=["approval_predates_record"]),
            "P1B1-339": ready, "P1B1-340": ready, "P1B1-341": ready,
            "P1B1-342": dict(pending, codes=["approval_predates_record"]),
            "P1B1-343": ready, "P1B1-344": ready, "P1B1-345": ready})
        now = {e["id"]: (e["kind"], e["name"]) for e in registry["controls"]}
        by_name = {n: (k, s, sorted(c)) for n, k, b, s, c, t in NEW}
        new_expectation = {"P1B1-065": ("anomaly", "blocked", ["numeric_fact_contradiction"]),
                           "P1B1-067": ("anomaly", "blocked", ["approval_impact_pending", "numeric_fact_contradiction"]),
                           "P1B1-068": ("anomaly", "blocked", ["approval_impact_pending", "numeric_fact_contradiction", "signature_not_applicable"]),
                           "P1B1-338": ("anomaly", "blocked", ["approval_predates_record", "numeric_fact_contradiction"]),
                           "P1B1-342": ("anomaly", "blocked", ["approval_predates_record", "numeric_fact_contradiction"])}
        for i in ("P1B1-339", "P1B1-340", "P1B1-341", "P1B1-343", "P1B1-344", "P1B1-345"):
            new_expectation[i] = ("anomaly", "blocked", ["numeric_fact_contradiction"])
        for i, expected in new_expectation.items():
            self.assertEqual(by_name[now[i][1]], expected, i)
        base = g.load("p1b1_controls_032f9f0.json")
        self.assertEqual(len(base), 1138)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        by_name = {n: (k, s, sorted(c)) for n, k, b, s, c, t in NEW}
        self.assertEqual(sorted(now[i][1] for i in changed), sorted(r["name"] for r in base if by_name[r["name"]] != (r["kind"], r["state"], r["codes"])))
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:1138]], "the order of the first 1138 is kept")


if __name__ == "__main__":
    unittest.main()
