"""Known limitations of P1a that must become failures of the evaluator in P1b.

Each test states the behaviour that is WANTED and is marked as an expected failure: today the evaluator does not give it.
When P1b fixes the limitation the test turns into an 'unexpected success', which is the signal to remove the marker.
"""
import unittest

from refeval import evaluate

from .fixtures import Case


class ClaimedNumberVersusEvidence(unittest.TestCase):
    @unittest.expectedFailure
    def test_a_generated_sentence_must_follow_the_evidence_it_cites(self):
        """P1b mandatory counterexample: E1.value is changed to 61.00 BEFORE the approval while the generated sentence keeps
        saying 74.8; dependencies are refreshed and the document is approved by an independent person. The evaluator
        currently answers `ready` because nothing ties the rendering slots to the evidence content."""
        case = Case("independent")
        case.set_content("E1", dict(case.el("E1")["content"], value="61.00"))
        case.refresh_deps()
        case.standard_approvals()
        self.assertNotEqual(evaluate(case.finish())["submission"], "ready")


if __name__ == "__main__":
    unittest.main()
