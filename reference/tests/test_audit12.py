"""Tests of the twelfth independent audit (A-165 ..) that are not single controls: every counterexample of tests.repro_audit13 and the normal
controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round adds its
section."""
import json
import pathlib
import unittest

from refeval import evaluate

from . import repro_audit13 as r13


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


HELD = ("draft_only", ("numeric_rounding_boundary",))


class A165ManyRetirementsKeepTheBoundary(unittest.TestCase):
    def test_every_counterexample_and_control_of_a165_is_as_expected(self):
        rows = [r for r in r13.run_all() if r["id"] == "A-165"]
        self.assertEqual(len(rows), 288)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_duplicate_and_the_retired_runs_are_held_whatever_the_order_the_recorder_the_reason_and_the_aggregation(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for v in ("50.5", "49.5"):
                    verdicts = set()
                    for by in ("P-author", "P-rev"):
                        for order in ("12", "21"):
                            for reason in ("protocol_change", "data_entry_error", "relevance_changed"):
                                for retire in (("E2", "E3"), ("E2", "E3", "E4")):
                                    verdicts.add(result(r13.build165(m, agg, v, "A", retire, reason, by, order)))
                            verdicts.add(result(r13.build165(m, agg, v, "B", ("E2", "E3"), "duplicate_registration", by, order)))
                    self.assertEqual(verdicts, {HELD}, (m, agg, v))

    def test_one_retirement_alone_is_held_as_before(self):
        for m in r13.MODES:
            for retire in (("E2",), ("E3",), ("E3", "E4")):
                self.assertEqual(result(r13.build165(m, "mean", "50.5", "A", retire)), HELD, (m, retire))

    def test_the_normal_controls_are_ready_in_every_order(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for order in ("12", "21"):
                    self.assertEqual(result(r13.build165(m, agg, "50.1", "A", ("E2", "E3"), order=order)), ("ready", ()), (m, agg, order))
                    for v in ("50.5", "49.5"):
                        self.assertEqual(result(r13.build165(m, agg, v, "A", ("E2", "E3"), e2_rule="nearest_even", order=order)), ("ready", ()), (m, agg, v))
                        self.assertEqual(result(r13.build165(m, agg, v, "A", ("E2", "E3"), order=order, corrected=True)), ("ready", ()), (m, agg, v))


class A166RetiredSameObservationRecordStillConstrains(unittest.TestCase):
    def test_every_counterexample_and_control_of_a166_is_as_expected(self):
        rows = [r for r in r13.run_all() if r["id"] == "A-166"]
        self.assertEqual(len(rows), 292)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_retired_same_observation_record_gives_the_verdict_of_the_unretired_one_on_either_side_in_every_order_and_by_every_recorder(self):
        for m in r13.MODES:
            for cfg, side in (("A", "S1"), ("A", "S2e"), ("B", "S1"), ("B", "S2e")):
                for pv in (("74.845", "74.835") if cfg == "B" else ("74.84",)):
                    base = result(r13.build166(m, cfg, side, (), p_value=pv))
                    self.assertNotEqual(base[0], "ready")
                    for by in ("P-author", "P-rev"):
                        for order in ("12", "21"):
                            for reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed"):
                                self.assertEqual(result(r13.build166(m, cfg, side, ("S3",), reason, by, order, p_value=pv)), base, (m, cfg, side, pv, by, order, reason))

    def test_two_retired_records_hold_as_one(self):
        for m in r13.MODES:
            for side in ("S1", "S2e"):
                self.assertEqual(result(r13.build166(m, "A", side, ("S3", "S4"), s4=True)), result(r13.build166(m, "A", side, ())), (m, side))

    def test_the_normal_controls_stay_ready(self):
        ready = ("ready", ())
        for m in r13.MODES:
            for cfg, side in (("A", "S1"), ("A", "S2"), ("A", "S2e"), ("B", "S1"), ("B", "S2e")):
                self.assertEqual(result(r13.build166(m, cfg, side, ("S3",), "withdrawn_by_source")), ready, (m, cfg, side))
            for side in ("S1", "S2", "S2e"):
                for reason in ("duplicate_registration", "data_entry_error"):
                    self.assertEqual(result(r13.build166(m, "A", side, ("S3",), reason, n3=2500)), ready, (m, side, reason))
            self.assertEqual(result(r13.build166(m, "B", "S1", ("S3",), s3_rule="nearest_even")), ready)
            self.assertEqual(result(r13.build166(m, "B", "S1", ("S3",), p_value="74.840")), ready)
            for cfg in ("A", "B"):
                for by in ("P-author", "P-rev"):
                    self.assertEqual(result(r13.build166(m, cfg, "S1", ("S3",), by=by, corrected=True)), ready, (m, cfg, by))


class A167UnknownIdentityDoesNotHideAConflictWithAnotherCondition(unittest.TestCase):
    def test_every_counterexample_and_control_of_a167_is_as_expected(self):
        rows = [r for r in r13.run_all() if r["id"] == "A-167"]
        self.assertEqual(len(rows), 608)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_conflict_of_a_record_of_unknown_identity_with_a_record_of_another_condition_is_held_whatever_the_condition_the_state_and_the_order(self):
        for m in r13.MODES:
            for d in r13.ITEMS167:
                for state in ("unknown", "not_applicable"):
                    for stated in ("same", "none", "other"):
                        for v3 in ("50.1", "49.9"):
                            verdicts = {result(r13.build167(m, d, stated, state, v3=v3, order=o, selection=s))
                                        for o in ("23", "32") for s in ("none", "preselected_run")}
                            self.assertEqual(verdicts, {("draft_only", ("numeric_condition_unreviewed",))}, (m, d, state, stated, v3))

    def test_the_runs_of_a_disclosed_group_are_no_unreviewed_condition(self):
        for m in r13.MODES:
            for d in r13.ITEMS167:
                for k in (2, 3):
                    self.assertEqual(result(r13.build167_group(m, d, k)), ("draft_only", ("numeric_selection_undisclosed",)), (m, d, k))

    def test_a_known_identity_gives_the_same_verdict_as_the_unknown_one(self):
        for m in r13.MODES:
            for d in r13.ITEMS167:
                self.assertEqual(result(r13.build167(m, d, "same", "unknown", e2_seed=2)), result(r13.build167(m, d, "same", "unknown")), (m, d))

    def test_the_normal_controls_stay_ready(self):
        ready = ("ready", ())
        for m in r13.MODES:
            for d in r13.ITEMS167:
                for state in ("unknown", "not_applicable"):
                    for stated in ("same", "none", "other"):
                        self.assertEqual(result(r13.build167(m, d, stated, state, v3="50.0")), ready, (m, d, state, stated))
                        self.assertEqual(result(r13.build167(m, d, stated, state, v2="50", e2_rule="nearest_even")), ready, (m, d, state, stated))
                self.assertEqual(result(r13.build167(m, d, "same", "known")), ready, (m, d))
                self.assertEqual(result(r13.build167(m, d, "same", "unknown", v2="49.0", e2_seed=2, group=True)), ready, (m, d))


class A168TheDiagnosticTextsSayWhatIsTrue(unittest.TestCase):
    """The wording tests are in tests/test_wording168.py (a module of the mutant run); the whole set of cases is checked here."""

    def test_every_counterexample_and_control_of_a168_is_as_expected(self):
        rows = [r for r in r13.run_all() if r["id"] == "A-168"]
        self.assertEqual(len(rows), 88)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy11: the inputs of tests.repro_audit13 that the audited commit 6962e0e (p1b-1.11, ref-numeric-10) judged ready, built and approved there and
    passed unchanged to the corrected evaluator: 896 counterexamples (false ready: A-165 224, A-166 208, A-167 464; A-168 and A-169 have none, A-169 is
    mutant-only) and 220 normal controls (A-165 40, A-166 34, A-167 112, A-168 16, A-169 18). The over-holds, the missing-reason cases and the cases
    already held on 6962e0e are not in the file."""

    def rows(self):
        return json.loads((HERE / "legacy11" / "frozen_6962e0e_audit13.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (1116, 896))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        by = {}
        for r in rows:
            by[(r["id"], r["counterexample"])] = by.get((r["id"], r["counterexample"]), 0) + 1
        self.assertEqual(by, {("A-165", True): 224, ("A-166", True): 208, ("A-167", True): 464,
                              ("A-165", False): 40, ("A-166", False): 34, ("A-167", False): 112, ("A-168", False): 16, ("A-169", False): 18})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-10", "p1b-1.11")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-12", "p1b-1.13"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Scientific input and register: identical between the trees (the same builders). Registry of the construction: the same labels and indexes.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        rows = self.rows()
        cases = r13.CASES
        self.assertEqual(sum(cases[r["index"]][2]() == cases[r["index"]][2]() for r in rows), 1116)
        self.assertEqual(sum(science(cases[r["index"]][2]()) == science(r["input"]) for r in rows), 1116)
        self.assertEqual(sum(cases[r["index"]][2]() == r["input"] for r in rows), 0)
        self.assertEqual({cases[r["index"]][1] for r in rows}, {r["name"] for r in rows})

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        now = r13.run_all()
        for row in self.rows():
            self.assertFalse(now[row["index"]]["established"], row["name"])
            if not row["counterexample"]:
                self.assertEqual(now[row["index"]]["submission"], "ready", row["name"])


if __name__ == "__main__":
    unittest.main()
