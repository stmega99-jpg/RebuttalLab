"""Tests of the ninth independent audit (A-150 .. A-154) that are not single controls: every counterexample of tests.repro_audit10 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round
adds its section."""
import json
import pathlib
import unittest

from refeval import evaluate

from . import repro_audit10 as r10


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A150RemovedRetirement(unittest.TestCase):
    def test_every_counterexample_and_control_of_a150_is_as_expected(self):
        rows = [r for r in r10.run_all() if r["id"] == "A-150"]
        self.assertEqual(len(rows), 216)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_recorder_the_mode_and_the_way_of_removal_do_not_change_the_verdict(self):
        for sel in ("only_result", "none", "best_of_runs"):
            for reason in r10.REASONS:
                for how in ("element", "later_version"):
                    seen = {result(r10.build150(m, sel, reason, by, how=how)) for m in r10.MODES for by in ("P-author", "P-rev")}
                    self.assertEqual(seen, {("draft_only", ("numeric_selection_undisclosed",))}, (sel, reason, how, seen))

    def test_the_hold_names_the_record_and_the_retirement(self):
        r = evaluate(r10.build150("self_confirmed", "none", "protocol_change", "P-rev"))
        found = [x for x in r["reasons"] if x["code"] == "numeric_selection_undisclosed"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["refs"]["fact"], ["E2", "F2"])
        self.assertEqual(found[0]["refs"]["resolution"], "RES-1")

    def test_a_true_duplicate_by_digest_leaves_in_both_modes_and_for_both_recorders(self):
        for m in r10.MODES:
            for by in ("P-author", "P-rev"):
                for how in ("element", "later_version"):
                    self.assertEqual(result(r10.build150(m, "only_result", "duplicate_registration", by, f2="same", how=how)), ("ready", ()))

    def test_a_retirement_of_another_core_key_or_a_withdrawn_study_is_not_held(self):
        for m in r10.MODES:
            for kind in ("other_core", "other_core_and_dup"):
                self.assertEqual(result(r10.build150x(m, kind)), ("ready", ()), (m, kind))
            # A-156 (tenth audit): a vanished record is not proven to be literature by the current element kind: held, was ready
            self.assertEqual(result(r10.build150x(m, "literature")), ("draft_only", ("numeric_selection_undisclosed",)), m)

    def test_the_retirement_at_600_keeps_approval_predates_record_and_the_unrecorded_removal_is_a_change(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build150(m, "only_result", "duplicate_registration", "P-rev", f2="same", at=600)),
                             ("draft_only", ("approval_predates_record",)))
            self.assertIn("evidence_change_unrecorded", result(r10.build150(m, "only_result", "data_entry_error", "P-rev", retire=False))[1])


class A151A152LostNumericConstraint(unittest.TestCase):
    def test_every_counterexample_and_control_of_a151_and_a152_is_as_expected(self):
        rows = [r for r in r10.run_all() if r["id"] in ("A-151", "A-152")]
        self.assertEqual(len(rows), 158)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_retired_record_of_one_observation_cannot_hide_a_contradiction_whoever_is_retired(self):
        for m in r10.MODES:
            for retired in (("E2",), ("E3",), ("E2", "E3")):
                for variant in ("exact", "counts"):
                    for reason in r10.REASONS:
                        for by in ("P-author", "P-rev"):
                            self.assertEqual(result(r10.build151(m, retired, reason, by, variant=variant)),
                                             ("blocked", ("numeric_fact_contradiction",)), (m, retired, variant, reason, by))

    def test_compatible_values_of_one_observation_stay_ready_in_any_order_and_with_any_ids(self):
        for m in r10.MODES:
            for retired in (("E2",), ("E3",), ("E2", "E3")):
                for variant in ("exact", "counts"):
                    for rids, order, first in ((("RES-1", "RES-2"), ("E2", "E3"), "E2"), (("RES-Z", "RES-A"), ("E3", "E2"), "E3"),
                                               (("RES-2", "RES-1"), ("E3", "E2"), "E2")):
                        self.assertEqual(result(r10.build151(m, retired, e3="49.9", variant=variant, rids=rids, order=order, retire_first=first)),
                                         ("ready", ()), (m, retired, variant, rids, order))

    def test_a_retirement_at_600_of_a_compatible_duplicate_is_only_approval_predates_record(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build151(m, ("E2",), e3="49.9", at=600)), ("draft_only", ("approval_predates_record",)))

    def test_a_duplicate_that_narrows_the_value_keeps_the_competition_with_another_run(self):
        """A-152: E2 (49.9 %) is compatible with E1 (50 % rounded) but narrows it, so E3 (50.1 %) of another run competes with both, as before the retirement."""
        for m in r10.MODES:
            for bound in ("E1", "E3"):
                held = ("draft_only", ("numeric_selection_undisclosed",))
                self.assertEqual(result(r10.build152(m, bound, retire=False)), held)
                for reason in r10.REASONS:
                    self.assertEqual(result(r10.build152(m, bound, reason)), held, (m, bound, reason))
                    self.assertEqual(result(r10.build152(m, bound, reason, "P-author")), held, (m, bound, reason))

    def test_the_normal_controls_of_a152_stay_ready(self):
        for m in r10.MODES:
            for bound in ("E1", "E3"):
                for retire in (True, False):
                    self.assertEqual(result(r10.build152(m, bound, e3="49.9", retire=retire)), ("ready", ()), (m, bound, retire))
            self.assertEqual(result(r10.build152(m, "E3", selection="best_of_runs")), ("ready", ()), "a disclosed best_of_runs needs no common value")

    def test_the_formal_correction_path_is_not_this_one(self):
        """A mistaken value is corrected by a recorded correction to the fact that replaces it (kind corrected), not by a retirement of a duplicate:
        the A-151 construction with E3 corrected to a record of 49.9 % is not a contradiction of the retired record."""
        from .repro_audit9 import _ctl
        resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
        for m in r10.MODES:
            c = r10.Case(m)
            c.reset_fact(run=r10.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, n_eval=1000, value="50", value_object=r10.ROUND("50"))
            for eid, fid, v in (("E3", "F3", "50.1"), ("E4", "F4", "49.9")):
                r10.second(c, eid, fid, run_id="RUN-1", seed=1, run=r10.run("G", 1, "RUN-1"), n_eval=1000, value=v, value_object=r10.EXACT(v))
            r10.say(c, "50", 0)
            resolve(c, "RES-1", "corrected", entry_of(c, "E3", "F3"), entry_of(c, "E4", "F4"), reason="data_entry_error", by="P-rev", at=400)
            self.assertEqual(result(c.standard_approvals().finish())[0], "ready", m)

    # ---- A-153: a retired primary text kept in A for the competition is not a usable primary of a secondary citation
    def test_the_a153_repro_cases_all_say_what_the_requirement_says(self):
        rows = [r for r in r10.run_all() if r["id"] == "A-153"]
        self.assertEqual(len(rows), 42)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_retired_or_corrected_primary_keeps_numeric_source_record_mismatch(self):
        for m in r10.MODES:
            for reason in r10.REASONS:
                for by in ("P-author", "P-rev"):
                    state, codes = result(r10.build153(m, reason, by))
                    self.assertEqual(state, "blocked", (m, reason, by))
                    self.assertIn("numeric_source_record_mismatch", codes, (m, reason, by))
                    state, codes = result(r10.build153(m, reason, by, at=600))
                    self.assertEqual(state, "blocked", (m, reason, by))
                    self.assertEqual({"numeric_source_record_mismatch", "approval_predates_record"} - set(codes), set(), (m, reason, by))

    def test_the_other_independent_reason_of_a_duplicate_retirement_is_kept(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build153(m, "duplicate_registration")), ("blocked", ("evidence_resolution_invalid", "numeric_source_record_mismatch")))
            self.assertEqual(result(r10.build153(m, "withdrawn_by_source")), ("blocked", ("numeric_source_record_mismatch",)))

    def test_the_citation_of_a_live_primary_text_stays_ready(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build153(m, retire=False)), ("ready", ()))

    def test_a_corrected_primary_is_not_a_usable_primary_either(self):
        """kind corrected: the old fact is replaced by a corrected one; naming the old one stays a mismatch."""
        from .repro_audit9 import _ctl
        from .controls_p1b1 import s_fact
        resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
        for m in r10.MODES:
            c = r10.Case(m)
            src = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
                       group_id=None, k=None, cited_primary=None)
            c.add("S2", "S", dict(title="The original", facts=[s_fact("FP1", source_kind="primary_text", source=src),
                                                               s_fact("FP2", source_kind="primary_text", source=src, value="74.85")]))
            c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"))
            c.claim()["cites"].append("S2")
            resolve(c, "RES-1", "corrected", entry_of(c, "S2", "FP1"), entry_of(c, "S2", "FP2"), reason="data_entry_error", by="P-rev", at=400)
            state, codes = result(c.standard_approvals().finish())
            self.assertNotEqual(state, "ready", m)
            self.assertIn("numeric_source_record_mismatch", codes, m)

    def test_a_retired_record_kept_for_the_competition_is_not_a_second_record_of_a_live_primary(self):
        """A-153: another record of the primary's own source retired as protocol_change stays in A (its value contradicts the live primary, so the
        registry blocks with numeric_fact_contradiction) but it is not a usable record of the primary: the citation of the live primary has no
        numeric_source_record_mismatch because of it."""
        from .repro_audit9 import _ctl
        from .controls_p1b1 import s_fact
        resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
        for m in r10.MODES:
            c = r10.Case(m)
            src = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
                       group_id=None, k=None, cited_primary=None)
            c.add("S2", "S", dict(title="The original", facts=[s_fact("FP1", source_kind="primary_text", source=src),
                                                               s_fact("FP9", source_kind="primary_text", source=src, value="74.80")]))
            c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"))
            c.claim()["cites"].append("S2")
            resolve(c, "RES-1", "retired", entry_of(c, "S2", "FP9"), reason="protocol_change", by="P-rev", at=400)
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, "blocked", m)
            self.assertIn("numeric_fact_contradiction", codes, m)
            self.assertNotIn("numeric_source_record_mismatch", codes, m)


class A154HiddenConditions(unittest.TestCase):
    def test_every_counterexample_and_control_of_a154_is_as_expected(self):
        rows = [r for r in r10.run_all() if r["id"] == "A-154"]
        self.assertEqual(len(rows), 98)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_whichever_record_is_bound_the_unshown_condition_is_reported(self):
        for m in r10.MODES:
            for hidden in r10.r9.HIDDEN:
                for bound in (1, 2, 3):
                    for sel in ("none", "preselected_run"):
                        self.assertEqual(result(r10.build154(m, bound, hidden, sel)), ("draft_only", ("numeric_condition_unreviewed",)), (m, hidden, bound, sel))

    def test_the_order_and_the_ids_do_not_change_the_verdict(self):
        for hidden in r10.r9.HIDDEN:
            seen = {result(r10.build154("self_confirmed", 1, hidden, reverse=rev, ids=ids)) for rev in (False, True) for ids in ((1, 2, 3), (3, 1, 2), (2, 3, 1))}
            self.assertEqual(seen, {("draft_only", ("numeric_condition_unreviewed",))}, hidden)

    def test_a_common_value_or_a_named_condition_stays_ready(self):
        for m in r10.MODES:
            for hidden in r10.r9.HIDDEN:
                self.assertEqual(result(r10.build154(m, 1, hidden, e3="49.9")), ("ready", ()))
                for bound in (1, 2, 3):
                    self.assertEqual(result(r10.build154(m, bound, hidden, qualified=True)), ("ready", ()))

    def test_a_conflict_with_a_record_of_the_bound_condition_is_not_a_conflict_between_other_conditions(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build154s(m)), ("draft_only", ("numeric_selection_undisclosed",)), m)

    def test_the_in_group_exclusion_of_best_of_runs_needs_no_conflict_with_the_disclosed_lower_run(self):
        for m in r10.MODES:
            self.assertEqual(result(r10.build154m(m)), ("ready", ()))
            self.assertEqual(result(r10.build154m(m, h_seed=3)), ("ready", ()))


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy8: the inputs of tests.repro_audit10 that the audited commit 0050a6f (p1b-1.8, ref-numeric-7) judged ready, built and approved there and
    passed unchanged to the corrected evaluator: 340 counterexamples (false ready) and 98 normal controls."""

    def rows(self):
        return json.loads((HERE / "legacy8" / "frozen_0050a6f_audit10.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (438, 340))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-7", "p1b-1.8")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-10", "p1b-1.11"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Same generator twice: identical. The scientific input and the register frozen at 0050a6f against the one built now: identical.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        cases = {lab: fn for _i, lab, fn, _e in r10.CASES}
        rows = self.rows()
        self.assertEqual(sum(cases[r["name"]]() == cases[r["name"]]() for r in rows), 438)
        self.assertEqual(sum(science(cases[r["name"]]()) == science(r["input"]) for r in rows), 438)
        self.assertEqual(sum(cases[r["name"]]() == r["input"] for r in rows), 0)

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        now = {r["label"]: r for r in r10.run_all()}
        for row in self.rows():
            self.assertFalse(now[row["name"]]["established"], row["name"])
            if not row["counterexample"]:
                held = row["name"].startswith("control: a literature study withdrawn_by_source whose fact is removed")   # A-156: now held
                self.assertEqual(now[row["name"]]["submission"], "draft_only" if held else "ready", row["name"])


if __name__ == "__main__":
    unittest.main()
