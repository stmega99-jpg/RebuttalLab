import unittest

from refeval import evaluate

from .controls import CONTROLS
from .gate import normalized


class SyntheticControls(unittest.TestCase):
    def test_every_control_has_its_hand_written_result(self):
        for name, build, state, codes in CONTROLS:
            with self.subTest(control=name):
                result = evaluate(build())
                self.assertEqual(normalized(result), (state, set(codes)),
                                 [(r["code"], r["subject"], r["detail"]) for r in result["reasons"]])

    def test_the_controls_cover_every_state_in_number(self):
        counts = {s: sum(1 for c in CONTROLS if c[2] == s) for s in ("ready", "draft_only", "blocked")}
        self.assertGreaterEqual(counts["ready"], 15)
        self.assertGreaterEqual(counts["draft_only"], 30)
        self.assertGreaterEqual(counts["blocked"], 40)
        self.assertEqual(len({c[0] for c in CONTROLS}), len(CONTROLS), "control names are unique")

    def test_a_trivial_evaluator_cannot_pass(self):
        """All-ready, all-hold and all-blocked stand-ins each fail many controls."""
        for fixed in ("ready", "draft_only", "blocked"):
            wrong = sum(1 for _, build, state, _c in CONTROLS if state != fixed)
            self.assertGreater(wrong, 10, fixed)

    def test_every_reason_code_is_reached_by_some_control_or_a_dedicated_test(self):
        from refeval.vocab import REASONS
        from .controls_p1b1 import NEW
        reached = set().union(*(c[3] for c in CONTROLS)) | set().union(*(c[4] for c in NEW))
        # evaluator_error is reachable only by an internal fault; it has its own test
        # evaluator_error: an internal fault; the build gate has its own test (test_gate)
        # run_identity_contradiction and approval_record_order_unknown cannot be built with the current input form (SPEC.md 13.14):
        # they have their own tests on the functions (tests.test_identity_oracle, tests.test_audit3.OtherGuards)
        dedicated = {"evaluator_error", "p1b1_checks_incomplete", "run_identity_contradiction", "approval_record_order_unknown",
                     "required_check_unknown"}   # the safety net of A-108: tests.test_scope
        self.assertEqual(set(REASONS) - reached - dedicated, set())
