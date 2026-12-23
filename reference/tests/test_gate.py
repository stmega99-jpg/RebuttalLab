"""An unfinished evaluator never makes a v2 input ready (P1b-1 commit discipline), and a finished one has no gate."""
import unittest

from refeval import evaluate, vocab

from . import REAL_IMPLEMENTED_V2_CHECKS
from .fixtures import ready_case


class Gate(unittest.TestCase):
    def evaluate_with(self, implemented, data):
        saved = vocab.IMPLEMENTED_V2_CHECKS
        vocab.IMPLEMENTED_V2_CHECKS = implemented
        try:
            return evaluate(data)
        finally:
            vocab.IMPLEMENTED_V2_CHECKS = saved

    def test_with_the_real_checks_of_this_commit_a_good_input_is_ready_only_when_every_check_exists(self):
        complete = set(REAL_IMPLEMENTED_V2_CHECKS) == set(vocab.V2_REQUIRED_CHECKS)
        for mode in ("self_confirmed", "independent"):
            result = self.evaluate_with(REAL_IMPLEMENTED_V2_CHECKS, ready_case(mode).finish())
            self.assertEqual(result["submission"], "ready" if complete else "blocked", mode)
            self.assertEqual("p1b1_checks_incomplete" in result["reason_codes"], not complete)

    def test_the_gate_mechanism_blocks_a_missing_check_whatever_it_is(self):
        for missing in vocab.V2_REQUIRED_CHECKS:
            implemented = tuple(c for c in vocab.V2_REQUIRED_CHECKS if c != missing)
            result = self.evaluate_with(implemented, ready_case().finish())
            self.assertEqual(result["submission"], "blocked", missing)
            self.assertIn(missing, [r for r in result["reasons"] if r["code"] == "p1b1_checks_incomplete"][0]["detail"])

    def test_the_required_checks_are_named_once(self):
        self.assertEqual(len(set(vocab.V2_REQUIRED_CHECKS)), len(vocab.V2_REQUIRED_CHECKS))
        self.assertTrue(set(REAL_IMPLEMENTED_V2_CHECKS) <= set(vocab.V2_REQUIRED_CHECKS))


class Finished(unittest.TestCase):
    def test_from_commit_7_on_every_required_check_is_implemented_and_the_gate_never_fires(self):
        self.assertEqual(set(REAL_IMPLEMENTED_V2_CHECKS), set(vocab.V2_REQUIRED_CHECKS))
        for mode in ("self_confirmed", "independent"):
            self.assertEqual(evaluate(ready_case(mode).finish())["submission"], "ready")
