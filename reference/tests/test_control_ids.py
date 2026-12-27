"""Every P1b-1 control has a stable identifier, and the registry says what changed since the two audited commits (A-92)."""
import json
import unittest

from . import gen_control_ids as g
from .controls import CONTROLS
from .controls_p1b1 import NEW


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
        self.assertEqual(changed, ["a retired fact id is used again in a later version (A-64)",
                                   "the same two values with an unspecified tie rule: they may be one value (A-80)"])
        by = {e["first_in"] for e in registry["controls"]}
        self.assertEqual(by, {"110b371", "5a23fb0", "second audit", "third audit", "fourth audit", "fifth audit", "sixth audit", "seventh audit", "eighth audit"})
        kept = sum(1 for e in registry["controls"] if e["first_in"] == "110b371")
        self.assertEqual(kept + len(registry["in_110b371_but_not_current"]), 153, "every control of the first round is kept or accounted for")

    def test_the_expectation_changes_of_the_third_audit_are_exactly_the_documented_ones(self):
        """Only these controls changed since c8bd0da (A-93, A-97, A-98); the 320 controls of c8bd0da are the baseline otherwise.
        Each is documented in P1B1-NUMERIC.md section 10 with the old input, the old and the new expectation and the reason."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = sorted(e["id"] for e in registry["controls"] if "changed_since_c8bd0da" in e)
        # P1B1-247 changed in the fourth audit (A-114); the six others in the third
        self.assertEqual(changed, ["P1B1-075", "P1B1-247", "P1B1-250", "P1B1-254", "P1B1-264", "P1B1-289", "P1B1-290"])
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
        self.assertEqual(changed, ["P1B1-247", "P1B1-432", "P1B1-433", "P1B1-434", "P1B1-435"])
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
        self.assertEqual(changed, ["P1B1-432", "P1B1-433", "P1B1-435"])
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
        self.assertEqual(len(registry["controls"]), 1668, "1138 of the audited commit and the 530 of the eighth audit")
        self.assertEqual(sum(1 for e in new if e["kind"] == "normal"), sum(1 for c in NEW[666:934] if c[1] == "normal"))
        self.assertFalse(any("changed_since_94bc1aa" in e for e in new))

    def test_the_expectation_changes_of_the_sixth_audit_are_exactly_the_documented_ones(self):
        """Since 94bc1aa (666 controls): P1B1-432 and P1B1-433 only (A-137: a literature aggregate's selection check keeps its own
        required_check_unknown beside the independent literature reasons), in P1B1-NUMERIC.md section 13."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = {e["id"]: e["changed_since_94bc1aa"] for e in registry["controls"] if "changed_since_94bc1aa" in e}
        self.assertEqual(changed, {"P1B1-432": dict(kind="anomaly", state="blocked", codes=["numeric_source_record_mismatch"]),
                                   "P1B1-433": dict(kind="anomaly", state="draft_only", codes=["numeric_source_unverified"])})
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
        self.assertEqual(changed, {})
        base = g.load("p1b1_controls_e2859f0.json")
        self.assertEqual(len(base), 934)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        by_name = {n: (k, s, sorted(c)) for n, k, b, s, c, t in NEW}
        self.assertEqual([r["name"] for r in base if by_name[r["name"]] != (r["kind"], r["state"], r["codes"])], [])

    def test_the_new_controls_of_the_eighth_audit(self):
        """530 new controls (P1B1-1139 .. P1B1-1668) from the cases of tests/repro_audit9.py in both modes (A-142 50, A-143 64, A-144 16, A-145 52,
        A-146 120 and 10 for the literature branch, A-147 86, A-148 102, A-149 30); their expectations are written by hand in controls_p1b1.py from the
        requirement of each finding, none is taken from a run. Left out: the cases that bind the impossible aggregate (A-143, A-144) and the
        A-147 combinations that the finding does not require; they stay in repro_audit9.py and tests/test_audit8.py."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        new = [e for e in registry["controls"] if e["first_in"] == "eighth audit"]
        self.assertEqual(len(new), 530)
        self.assertEqual([e["id"] for e in new], [f"P1B1-{n}" for n in range(1139, 1669)])
        self.assertEqual([e["name"] for e in new], [n for n, *_ in NEW[1138:]])
        by = {}
        for e in new:
            ident = e["name"].rsplit("(", 1)[1].rstrip(")")
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-142": 50, "A-143": 64, "A-144": 16, "A-145": 52, "A-146": 120, "A-146S": 10, "A-147": 86, "A-148": 102, "A-149": 30})
        self.assertGreater(sum(1 for e in new if e["kind"] == "normal"), 40, "normal controls stay ready: nothing is held to pass")
        self.assertFalse(any("changed_since_032f9f0" in e for e in new))

    def test_the_expectation_changes_of_the_eighth_audit_are_exactly_the_documented_ones(self):
        """Since 032f9f0 (1138 controls): none. No control of the audited commit changes its name, kind, state or codes, and no construction
        changed (the 11 controls P1B1-065, 067, 068 and 338 .. 345 that rely on a same-observation duplicate with another value stay as they were).
        A change would need its id, old and new expectation and reason here."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = {e["id"]: e["changed_since_032f9f0"] for e in registry["controls"] if "changed_since_032f9f0" in e}
        self.assertEqual(changed, {})
        base = g.load("p1b1_controls_032f9f0.json")
        self.assertEqual(len(base), 1138)
        current = {e["name"] for e in registry["controls"]}
        self.assertEqual([r["name"] for r in base if r["name"] not in current], [])
        by_name = {n: (k, s, sorted(c)) for n, k, b, s, c, t in NEW}
        self.assertEqual([r["name"] for r in base if by_name[r["name"]] != (r["kind"], r["state"], r["codes"])], [])
        self.assertEqual([r["name"] for r in base], [n for n, *_ in NEW[:1138]], "the order of the first 1138 is kept")


if __name__ == "__main__":
    unittest.main()
