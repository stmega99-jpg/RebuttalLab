"""Tests of the twelfth independent audit (A-165 ..) that are not single controls: every counterexample of tests.repro_audit13 and the normal
controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round adds its
section."""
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


if __name__ == "__main__":
    unittest.main()
