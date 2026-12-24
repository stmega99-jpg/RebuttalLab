"""The mandatory counterexample of the P1a audit (formerly tests/test_known_limitations.py, an expected failure).

E1's value is changed to 61.00 while the generated sentence keeps saying 74.8, the dependencies are refreshed and an independent
person approves. P1a answered `ready`. The four stages below are what P1b-1 must say while the author repairs the input step by
step; only the last one, with everything brought in step and approved again, is ready.
"""
import unittest

from refeval import evaluate

from . import REAL_IMPLEMENTED_V2_CHECKS
from .controls_p1b1 import entry_of, pct, resolve, restate
from .fixtures import Case, base_fact, original_edits


def codes(case):
    r = evaluate(case.finish())
    return r["submission"], set(r["reason_codes"])


def changed_case():
    """E1.value is 61.00 (independent mode); nothing else is touched yet. Changing the value of a registered fact is a change the
    trusted register does not accept without a recorded correction (A-72), so stages 1 to 3 also carry evidence_change_unrecorded."""
    with original_edits():
        case = Case("independent")
        case.old_row = entry_of(case, "E1", "F1")
        case.set_content("E1", dict(case.el("E1")["content"], value="61.00"))
    case.refresh_deps()
    return case


class FourStages(unittest.TestCase):
    def test_stage_1_the_binding_still_names_the_old_fact(self):
        case = changed_case().standard_approvals()
        self.assertEqual(codes(case), ("blocked", {"numeric_source_changed", "evidence_change_unrecorded"}))

    def test_stage_2_the_binding_is_updated_the_sentence_is_stale(self):
        case = changed_case()
        case.rebind()
        case.standard_approvals()
        self.assertEqual(codes(case), ("blocked", {"numeric_value_mismatch", "evidence_change_unrecorded"}))

    @unittest.skipUnless("document" in REAL_IMPLEMENTED_V2_CHECKS, "the document check comes with commit 5")
    def test_stage_3_the_slot_is_updated_the_final_text_is_stale(self):
        case = changed_case()
        case.rebind()
        claim = case.claim()
        claim["rendering"]["slots"]["value"] = pct(1, decimal="61.00")
        claim["rendering"]["text"] = "The accuracy of ours was 61.0% on the example-set test split."
        case.set_content("C1", dict(text=claim["rendering"]["text"]))        # the document still says 74.8%
        case.refresh_deps()
        case.standard_approvals()
        self.assertEqual(codes(case), ("blocked", {"document_claim_text_missing", "evidence_change_unrecorded"}))

    def test_stage_4_everything_is_updated_and_approved_again(self):
        case = changed_case()
        case.rebind()
        restate(case, pct(1, decimal="61.00"), "The accuracy of ours was 61.0% on the example-set test split.")
        resolve(case, "RES-1", "corrected", case.old_row, entry_of(case, "E1", "F1"), reason="data_entry_error")
        case.standard_approvals()
        self.assertEqual(codes(case), ("ready", set()))

    def test_stage_4_without_the_record_is_not_ready(self):
        case = changed_case()
        case.rebind()
        restate(case, pct(1, decimal="61.00"), "The accuracy of ours was 61.0% on the example-set test split.")
        case.standard_approvals()
        self.assertEqual(codes(case), ("blocked", {"evidence_change_unrecorded"}))

    def test_the_old_approval_does_not_survive_the_repair(self):
        case = Case("independent").standard_approvals()
        self.assertEqual(codes(case), ("ready", set()))
        case.set_content("E1", dict(facts=[base_fact(value="61.00")]))
        case.refresh_deps()
        state, found = codes(case)
        self.assertNotEqual(state, "ready")


if __name__ == "__main__":
    unittest.main()
