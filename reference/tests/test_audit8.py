"""Tests of the eighth independent audit (A-142 .. A-149) that are not single controls: every counterexample of tests.repro_audit9 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict (both modes, the recorder
of a retirement, the order of the records). Each stage of the round adds its section."""
import copy
import unittest

from refeval import evaluate

from . import repro_audit9 as r9
from .controls_p1b1 import entry_of, resolve
from .fixtures import Case, base_fact


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A146Counterexamples(unittest.TestCase):
    def test_every_counterexample_and_control_of_a146_is_as_expected(self):
        rows = r9.run_all()
        a146 = [r for r in rows if r["id"] == "A-146"]
        self.assertEqual(len(a146), 120)
        self.assertEqual([r["label"] for r in a146 if r["established"]], [])
        self.assertEqual([r["label"] for r in a146 if r["rejected"] or r["submission"] == "builder_error"], [])


class A146Retirement(unittest.TestCase):
    def test_the_recorder_and_the_mode_do_not_change_what_a_retirement_can_remove(self):
        for sel in ("only_result", "none", "best_of_runs"):
            for reason in r9.REASONS:
                seen = {result(r9.retire_case(m, sel, reason, by)) for m in r9.MODES for by in ("P-author", "P-rev")}
                self.assertEqual(len({s[0] for s in seen}), 1, (sel, reason, seen))
                self.assertNotEqual(next(iter(seen))[0], "ready", (sel, reason))

    def test_a_retirement_of_a_distinct_run_leaves_the_conflict_and_a_true_duplicate_does_not(self):
        distinct = result(r9.retire_case("self_confirmed", "only_result", "data_entry_error", "P-rev"))
        self.assertEqual(distinct[0], "blocked")
        self.assertIn("numeric_selection_conflict", distinct[1])
        self.assertEqual(result(r9.retire_case("self_confirmed", "only_result", "data_entry_error", "P-rev", f2="same")), ("ready", ()))

    def test_a_retirement_of_a_record_of_unknown_identity_confirms_no_duplicate(self):
        for mode in r9.MODES:
            c = Case(mode)
            c.reset_fact(run=r9.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=r9.EXACT("74.84"))
            r9.second(c, "E2", "F2", run_id="RUN-2", seed=None, run=r9.run("G", None, "RUN-2"), value="74.84", value_object=r9.EXACT("74.84"))
            r9.say(c, "74.84", 2, selection="only_result")
            resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, "draft_only")
            self.assertIn("numeric_selection_undisclosed", codes)

    def test_two_records_retired_as_duplicates_of_each_other_confirm_nothing(self):
        for mode in r9.MODES:
            c = Case(mode)
            c.reset_fact(run=r9.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=r9.EXACT("74.84"))
            r9.second(c, "E2", "F2", run_id="RUN-2", seed=2, run=r9.run("G", 2, "RUN-2"), value="90.00", value_object=r9.EXACT("90.00"))
            r9.second(c, "E3", "F3", cite=False, run_id="RUN-2", seed=2, run=r9.run("G", 2, "RUN-2"), value="90.00", value_object=r9.EXACT("90.00"))
            r9.say(c, "74.84", 2, selection="only_result")
            resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
            resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"), reason="duplicate_registration")
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, "blocked")
            self.assertIn("numeric_selection_conflict", codes)

    def test_the_order_of_the_elements_does_not_change_the_verdict(self):
        for reason in ("duplicate_registration", "data_entry_error"):
            for f2 in ("distinct", "same"):
                data = r9.retire_case("self_confirmed", "only_result", reason, "P-rev", f2=f2)
                flipped = copy.deepcopy(data)
                flipped["elements"] = flipped["elements"][::-1]
                self.assertEqual(result(data), result(flipped))


if __name__ == "__main__":
    unittest.main()
