"""The four states are separate: signature authenticity, signature applicability, approval validity, submission."""
import unittest

from refeval import evaluate

from .controls import evidence_changed, joint_case, old_digest
from .fixtures import Case, ready_case


def sig(result, approval_id):
    return result["approvals"][approval_id]["signature"]


class FourStates(unittest.TestCase):
    def test_baseline_independent_all_four_good(self):
        r = evaluate(ready_case("independent").finish())
        self.assertEqual(r["submission"], "ready")
        for aid in ("AP-doc", "AP-claim"):
            self.assertEqual(r["approvals"][aid]["validity"], "valid")
            self.assertEqual((sig(r, aid)["authenticity"], sig(r, aid)["applicability"]), ("authentic", "applies"))

    def test_authentic_signature_that_no_longer_applies(self):
        case, _ = evidence_changed("independent")
        r = evaluate(case.finish())
        self.assertEqual(r["submission"], "draft_only")
        self.assertEqual(sig(r, "AP-doc")["authenticity"], "authentic")
        self.assertEqual(sig(r, "AP-doc")["applicability"], "stale_binding")
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "impact_pending")

    def test_applicability_failure_is_not_an_approval_failure(self):
        case = Case("self_confirmed")
        case.approve("document", "D1", "AP-doc", signed=True)
        case.approval("AP-doc")["granted_at"] = 501            # changed after it was signed
        r = evaluate(case.finish())
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "valid")
        self.assertEqual((sig(r, "AP-doc")["authenticity"], sig(r, "AP-doc")["applicability"]),
                         ("authentic", "signed_digest_mismatch"))
        self.assertEqual(r["submission"], "draft_only")

    def test_a_failed_signature_can_still_be_the_right_one_for_the_record(self):
        """Authenticity is the outside verifier's word; applicability is computed here. They are independent."""
        case = Case("independent")
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", verification="failed")
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
        r = evaluate(case.finish())
        self.assertEqual((sig(r, "AP-doc")["authenticity"], sig(r, "AP-doc")["applicability"]), ("not_authentic", "applies"))
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "valid")
        self.assertEqual(r["submission"], "blocked")

    def test_a_withdrawn_approval_keeps_a_good_signature(self):
        case = ready_case("independent")
        case.revoke("AP-doc", "withdrawn")
        r = evaluate(case.finish())
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "withdrawn")
        self.assertEqual((sig(r, "AP-doc")["authenticity"], sig(r, "AP-doc")["applicability"]), ("authentic", "applies"))
        self.assertEqual(r["submission"], "draft_only")

    def test_unverified_signature_is_neither_authentic_nor_failed(self):
        case = Case("independent")
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", verification="not_checked")
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
        r = evaluate(case.finish())
        self.assertEqual(sig(r, "AP-doc")["authenticity"], "unverified")
        self.assertEqual(r["submission"], "draft_only")

    def test_signature_lists_authenticity_and_applicability_per_approval(self):
        r = evaluate(ready_case("independent").finish())
        self.assertEqual(r["signatures"]["SIG-AP-doc"], {"authenticity": "authentic", "applicability": {"AP-doc": "applies"}})

    def test_applicability_reasons_are_checked_in_a_fixed_order(self):
        case = ready_case("independent")
        case.signature("AP-doc")["signer"] = "P-other"
        case.approval("AP-doc")["granted_at"] = 501           # two defects at once; the first in the fixed order is reported
        r = evaluate(case.finish())
        self.assertEqual(sig(r, "AP-doc")["applicability"], "signer_mismatch")


class Binding(unittest.TestCase):
    def test_revert_x_y_x_is_valid_by_content(self):
        case = ready_case("self_confirmed")
        x, dx = dict(case.el("E1")["content"]), old_digest(case, "E1")
        case.set_content("E1", dict(x, value="75.10"))
        case.set_content("E1", x)
        case.refresh_deps()
        self.assertEqual(case.el("E1")["version"], 3)
        self.assertEqual(old_digest(case, "E1"), dx)
        r = evaluate(case.finish())
        self.assertEqual((r["submission"], r["approvals"]["AP-doc"]["binding"]), ("ready", "ok"))

    def test_a_joint_approval_survives_one_change_and_not_two(self):
        one = evaluate(joint_case(2, ("E1",)))["approvals"]["AP-joint"]
        two = evaluate(joint_case(2, ("E1", "R1")))["approvals"]["AP-joint"]
        self.assertEqual((one["validity"], one["binding"]), ("valid", "tolerated"))
        self.assertEqual((two["validity"], two["binding"]), ("invalidated", "invalidated"))
        single = evaluate(joint_case(1, ("E1",)))["approvals"]["AP-joint"]
        self.assertEqual((single["validity"], single["binding"]), ("impact_pending", "pending"))

    def test_the_joint_condition_itself_is_checked_even_when_the_approval_is_tolerated(self):
        case = Case("self_confirmed")
        case.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2)
        case.standard_approvals()
        case.approve("joint", "J1", "AP-joint")
        case.set_content("R1", dict(case.el("R1")["content"], metric="recall"))       # one member changes, condition breaks
        r = evaluate(case.finish())
        self.assertEqual(r["approvals"]["AP-joint"]["validity"], "valid")
        self.assertIn("joint_condition_violated", r["reason_codes"])
        self.assertEqual(r["submission"], "blocked")

    def test_unrelated_change_leaves_every_approval_record_as_it_was(self):
        before = evaluate(ready_case("independent").finish())
        case = ready_case("independent")
        case.set_content("U1", dict(note="changed"))
        after = evaluate(case.finish())
        self.assertEqual(before["approvals"], after["approvals"])
        self.assertEqual(before["signatures"], after["signatures"])
        self.assertEqual((after["submission"], after["reasons"]), ("ready", []))

    def test_a_draft_edit_does_not_touch_approvals(self):
        case = ready_case("independent")
        case.el("E1")["draft_digest"] = "a" * 64
        r = evaluate(case.finish())
        self.assertEqual(r["reason_codes"], ["uncommitted_draft_edit"])
        self.assertEqual({v["validity"] for v in r["approvals"].values()}, {"valid"})

    def test_stale_approval_is_ignored_when_a_fresh_one_exists(self):
        case = ready_case("self_confirmed")
        case.set_content("D1", dict(text="The accuracy of ours was 74.8 on the example-set test split. Added."))
        case.approve("document", "D1", "AP-doc-2", granted_at=800)
        r = evaluate(case.finish())
        self.assertEqual(r["submission"], "ready")
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "impact_pending")
        self.assertEqual(r["approvals"]["AP-doc-2"]["validity"], "valid")

    def test_approval_from_another_case_is_never_counted(self):
        case = ready_case("self_confirmed")
        case.approval("AP-doc")["case_id"] = "CASE-B"
        r = evaluate(case.finish())
        self.assertEqual(r["approvals"]["AP-doc"]["validity"], "foreign_case")
        self.assertIsNone(r["requirements"][0]["satisfied_by"])


class ReasonsAreASet(unittest.TestCase):
    def test_resolving_one_reason_leaves_the_others(self):
        case = Case("independent")
        from .fixtures import attr
        case.claim()["attributes"]["estimand"] = attr("unknown")
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
        case.revoke("AP-doc", "withdrawn")
        case.warn("W1", "critical", raised_at=900)
        full = {"approval_withdrawn", "approval_missing", "critical_warning_open", "missing_information"}
        self.assertEqual(set(evaluate(case.finish())["reason_codes"]), full)
        # resolve the warning only
        case.inp["warnings"][0].update(resolved_at=950, resolved_by="P-rev")
        self.assertEqual(set(evaluate(case.finish())["reason_codes"]), full - {"critical_warning_open"})
        # add the missing claim approval only
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
        self.assertEqual(set(evaluate(case.finish())["reason_codes"]), {"approval_withdrawn", "missing_information"})
        # replace the withdrawn document approval only
        case.approve("document", "D1", "AP-doc-2", level="independent", approver="P-rev", granted_at=800)
        result = evaluate(case.finish())
        self.assertEqual(result["reason_codes"], ["missing_information"])
        self.assertEqual(result["submission"], "draft_only")

    def test_approvals_of_every_kind_never_clear_missing_information_or_structural_conflict(self):
        from .fixtures import attr
        for declaration, code, state in ((attr("unknown"), "missing_information", "draft_only"),
                                         (attr("not_applicable", basis="x"), "structural_conflict", "blocked")):
            with self.subTest(code=code):
                case = Case("independent")
                case.claim()["attributes"]["estimand"] = declaration
                case.el("E1")["requires_approval"] = True
                case.inp["joint_conditions"][0]["requires_approval"] = True
                case.standard_approvals()
                case.approve("element", "E1", "AP-e", level="independent", approver="P-rev")
                case.approve("joint", "J1", "AP-j", level="independent", approver="P-rev")
                case.approve("claim", "CL1", "AP-c2", level="independent", approver="P-rev", judgment_for=["estimand", "rendering"])
                r = evaluate(case.finish())
                self.assertEqual((r["submission"], r["reason_codes"]), (state, [code]))

    def test_human_judgment_is_the_only_hole_an_approval_can_close(self):
        from refeval.vocab import REASONS
        self.assertEqual([c for c, v in REASONS.items() if v[2]], ["human_judgment_required"])


if __name__ == "__main__":
    unittest.main()
