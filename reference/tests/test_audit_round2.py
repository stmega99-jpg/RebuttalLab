"""Regression tests for the second audit round: A-36 .. A-43 (hand-written expectations)."""
import os
import unittest

from refeval import evaluate

from . import audit_cases
from .childenv import INHERITED, child_env, run_python
from .controls import combined_change, old_digest
from .fixtures import Case, attr, ready_case

PEND = ("approval_impact_pending", "signature_not_applicable")
EXPECTED = {
    "A-36": [("blocked", ("input_invalid",))],
    "A-37": [("draft_only", PEND), ("ready", ()), ("draft_only", PEND), ("draft_only", PEND)],
    "A-38": [("ready", ()), ("draft_only", ("approval_withdrawn",)), ("draft_only", PEND), ("draft_only", PEND),
             ("draft_only", ("approval_withdrawn",)), ("draft_only", PEND)],
    "A-39": [("blocked", ("version_content_conflict", "approval_invalidated", "signature_not_applicable")), ("blocked", ("input_invalid",))],
    "A-40": [("draft_only", ("approval_invalidated", "signature_not_applicable"))],
    # the second step is the documented unguaranteed range: nothing in the input records the earlier invalidation
    "A-41": [("draft_only", ("approval_invalidated",)), ("ready", ())],
    "A-42": [("ready", ())],
}


class ReportedCounterexamples(unittest.TestCase):
    def test_every_reported_counterexample_has_the_hand_written_result(self):
        got = audit_cases.run_all()
        for finding, steps in EXPECTED.items():
            self.assertEqual(len(got[finding]), len(steps), finding)
            for step, (state, codes) in zip(got[finding], steps):
                with self.subTest(finding=finding, step=step["step"]):
                    self.assertEqual((step["submission"], tuple(step["codes"])), (state, tuple(sorted(codes))))


class PseudoIds(unittest.TestCase):                                            # A-36, A-39
    def test_the_graph_pseudo_id_no_longer_exists(self):
        from refeval import schema
        self.assertIsNone(schema.BOUND_ID.fullmatch("graph:X9"))

    def test_every_kind_of_approval_binds_exactly_what_it_may(self):
        case = Case("independent")
        case.inp["joint_conditions"][0]["requires_approval"] = True
        case.standard_approvals()
        case.approve("joint", "J1", "AP-joint", level="independent", approver="P-rev")
        case.approve("element", "E1", "AP-e1", level="independent", approver="P-rev")
        from refeval import approval as ap
        for aid, allowed, forbidden in (
                ("AP-doc", ["claim:CL1", "inventory:D1", "policy:D1", "edge:D1>C1"], ["joint:J1", "inventory:X", "policy:C1"]),
                ("AP-claim", ["claim:CL1", "edge:C1>E1"], ["claim:CL2", "inventory:D1", "policy:D1", "joint:J1"]),
                ("AP-joint", ["joint:J1"], ["edge:E1>S1", "claim:CL1", "joint:J2", "inventory:D1"]),
                ("AP-e1", ["edge:E1>S1"], ["claim:CL1", "joint:J1", "inventory:D1", "policy:D1"])):
            approval = case.approval(aid)
            for item in allowed:
                self.assertTrue(ap.pseudo_allowed(approval, item), (aid, item))
            for item in forbidden:
                self.assertFalse(ap.pseudo_allowed(approval, item), (aid, item))
            for item in (b["id"] for b in approval["bound"]):
                self.assertTrue(ap.pseudo_allowed(approval, item), (aid, item))      # what a real approval carries is allowed
        self.assertEqual(evaluate(case.finish())["submission"], "ready")

    def test_a_pseudo_id_has_no_version_history(self):
        from refeval import approval as ap
        self.assertEqual(ap.PSEUDO_VERSION, 1)


class EdgesAreBoundOneByOne(unittest.TestCase):                                # A-37
    def test_an_edge_to_a_new_element_is_explained_by_that_elements_judgement_only(self):
        case = ready_case("independent")
        case.depend("D1", "U1")
        case.judge("AP-doc", "U1", None, old_digest(case, "U1"))
        record = evaluate(case.finish())["approvals"]["AP-doc"]
        self.assertEqual((record["validity"], record["binding"]), ("valid", "ok"))
        case.depend("D1", "R1")
        record = evaluate(case.finish())["approvals"]["AP-doc"]
        self.assertEqual((record["validity"], record["binding"]), ("impact_pending", "pending"))

    def test_the_binding_lists_every_edge_of_the_closure(self):
        ids = {b["id"] for b in ready_case("independent").approval("AP-doc")["bound"]}
        self.assertTrue({"edge:D1>C1", "edge:C1>E1", "edge:C1>S1"} <= ids)
        self.assertNotIn("edge:E1>S1", ids)

    def test_a_judgement_about_the_wrong_edge_does_not_cover(self):
        case = ready_case("independent")
        case.depend("D1", "R1")
        edge, digest_ = case.edge("D1", "X1")
        case.judge("AP-doc", edge, None, digest_)
        self.assertEqual(evaluate(case.finish())["approvals"]["AP-doc"]["validity"], "impact_pending")


class PolicyIsPartOfTheDocumentApproval(unittest.TestCase):                    # A-38
    def test_the_policy_digest_covers_mode_format_required_elements_joint_definitions_and_claim_needs(self):
        from refeval.canon import policy_digest
        joints = [dict(id="J1", members=["E1", "R1"], rule="equal_field", params={"field": "metric"}, requires_approval=True, min_changed_members=1)]
        elements = [dict(id="E1", requires_approval=True), dict(id="R1")]
        needs = [("CL1", True, ["population"]), ("CL2", False, [])]

        def digest_of(mode="independent", spec=2, els=elements, jts=joints, rules="ref-rules-1", claims=needs):
            return policy_digest(mode, spec, els, jts, rules, claims)
        base = digest_of()
        for name, variant in (
                ("mode", digest_of(mode="self_confirmed")), ("minimum format", digest_of(spec=1)),
                ("required element", digest_of(els=[dict(id="E1"), dict(id="R1")])), ("joint removed", digest_of(jts=[])),
                ("joint requirement", digest_of(jts=[dict(joints[0], requires_approval=False)])),
                ("joint parameters", digest_of(jts=[dict(joints[0], params={"field": "split"})])), ("rules version", digest_of(rules="ref-rules-2")),
                ("claim needs approval", digest_of(claims=[("CL1", False, ["population"]), ("CL2", False, [])])),
                ("claim judgement", digest_of(claims=[("CL1", True, ["estimand"]), ("CL2", False, [])])),
                ("claim judgement dropped", digest_of(claims=[("CL1", True, []), ("CL2", False, [])])),
                ("claim removed", digest_of(claims=[("CL1", True, ["population"])]))):
            with self.subTest(change=name):
                self.assertNotEqual(base, variant)
        self.assertEqual(base, digest_of(els=list(reversed(elements)), claims=list(reversed(needs))))
        self.assertEqual(base, digest_of(claims=[("CL1", True, ["population", "population"][:1]), ("CL2", False, [])]))

    def test_the_policy_is_the_documents_own_and_cannot_be_judged_away(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        result = evaluate(names["a policy change judged no_impact is not enough"][1]())
        self.assertEqual(result["approvals"]["AP-doc"]["validity"], "impact_pending")


class OneVersionOneContent(unittest.TestCase):                                 # A-39
    def test_the_conflict_cannot_be_judged_away_but_normal_changes_can(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        conflict = evaluate(names["a content changed without a new version, judged no_impact"][1]())
        self.assertEqual(conflict["submission"], "blocked")
        self.assertIn("version_content_conflict", conflict["reason_codes"])
        proper = evaluate(names["evidence change judged no_impact by an independent person"][1]())
        self.assertEqual(proper["submission"], "ready")

    def test_a_revert_keeps_working(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        self.assertEqual(evaluate(names["revert X -> Y -> X keeps the approval"][1]())["submission"], "ready")


class CompleteJointBinding(unittest.TestCase):                                 # A-40
    def test_a_missing_member_row_is_a_defect_not_a_tolerated_change(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        record = evaluate(names["joint approval without the E1 row, signed consistently"][1]())["approvals"]["AP-joint"]
        self.assertEqual((record["validity"], record["binding_defect"], record["terminated"]), ("invalidated", "incomplete_joint_binding", False))
        self.assertEqual(record["invalidation_basis"], "record_defect")

    def test_a_proper_single_member_change_is_still_tolerated(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        result = evaluate(names["tolerated single-member change, document approved afterwards"][1]())
        self.assertEqual((result["submission"], result["approvals"]["AP-joint"]["binding"]), ("ready", "tolerated"))


class HistoryOfInvalidation(unittest.TestCase):                                # A-41
    """What a pure, stateless evaluator can and cannot promise about an invalidation (SPEC.md section 6.2)."""

    def test_a_state_that_is_only_current_is_reported_as_such_and_the_record_to_make_it_permanent_is_returned(self):
        result = evaluate(combined_change().finish())
        record = result["approvals"]["AP-joint"]
        self.assertEqual((record["validity"], record["terminated"], record["invalidation_basis"]), ("invalidated", False, "current_state"))
        self.assertEqual([h["approval_id"] for h in result["history_to_record"]], ["AP-joint"])
        self.assertEqual(result["history_to_record"][0]["kind"], "invalidated_by_combined_change")

    def test_with_the_record_the_invalidation_is_final(self):
        result = evaluate(combined_change(record=True, restore=True).finish())
        record = result["approvals"]["AP-joint"]
        self.assertEqual((record["validity"], record["terminated"], record["invalidation_basis"]), ("invalidated", True, "recorded"))
        self.assertEqual(result["history_to_record"], [])
        self.assertEqual(result["submission"], "draft_only")

    def test_documented_range_without_a_record_the_return_of_the_content_revives_the_approval(self):
        """NOT a guarantee: the evaluator keeps no memory. If the combined change was never recorded in the input history,
        nothing in the present state shows it, and the approval is valid again once the content is back."""
        result = evaluate(combined_change(record=False, restore=True).finish())
        self.assertEqual((result["submission"], result["approvals"]["AP-joint"]["validity"]), ("ready", "valid"))

    def test_the_present_state_alone_is_never_used_to_guess_a_past_invalidation(self):
        case = combined_change(restore=True)
        self.assertFalse(evaluate(case.finish())["approvals"]["AP-joint"]["terminated"])

    def test_the_other_terminal_records_are_all_final(self):
        for kind in ("withdrawn", "explicit_revocation", "invalidated_by_combined_change"):
            with self.subTest(kind=kind):
                case = Case("self_confirmed")
                case.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2)
                case.standard_approvals()
                case.approve("joint", "J1", "AP-joint")
                case.revoke("AP-joint", kind)
                self.assertTrue(evaluate(case.finish())["approvals"]["AP-joint"]["terminated"])

    def test_undecided_changes_stay_reversible_by_design(self):
        case = ready_case("independent")
        x = dict(case.el("E1")["content"])
        case.set_content("E1", dict(x, value="61.0"))
        pending = evaluate(case.finish())["approvals"]["AP-doc"]
        self.assertEqual((pending["validity"], pending["terminated"], pending["invalidation_basis"]), ("impact_pending", False, None))
        case.set_content("E1", x)
        case.refresh_deps()
        self.assertEqual(evaluate(case.finish())["submission"], "ready")


class JudgementProviders(unittest.TestCase):                                   # A-42
    @staticmethod
    def population_case(mode="self_confirmed"):
        case = Case(mode)
        case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
        if mode == "independent":
            case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
        else:
            case.approve("document", "D1", "AP-doc")
        return case

    def test_the_provider_is_recorded_not_just_the_first_sound_approval(self):
        case = self.population_case()
        case.approve("claim", "CL1", "Z", judgment_for=["population"])
        case.approve("claim", "CL1", "A")
        result = evaluate(case.finish())
        claim = result["claims"]["CL1"]
        self.assertEqual(result["submission"], "ready")
        self.assertEqual(claim["judgment_providers"], {"population": ["Z"]})
        self.assertEqual(claim["sound_approvals"], ["A", "Z"])
        self.assertEqual(next(r for r in result["requirements"] if r["kind"] == "claim")["sound_approvals"], ["A", "Z"])

    def test_judgements_of_several_approvals_add_up_and_each_names_its_provider(self):
        case = self.population_case()
        case.claim()["attributes"]["estimand"] = attr("declared", "proportion", needs_judgment=True)
        case.approve("document", "D1", "AP-doc-2", granted_at=800)
        case.approve("claim", "CL1", "X", judgment_for=["population"])
        case.approve("claim", "CL1", "Y", judgment_for=["estimand", "population"])
        claim = evaluate(case.finish())["claims"]["CL1"]
        self.assertEqual(claim["judgment_providers"], {"estimand": ["Y"], "population": ["X", "Y"]})

    def test_withdrawn_revoked_and_invalidated_approvals_are_excluded_with_their_reason(self):
        for how, code in (("withdrawn", "approval_withdrawn"), ("explicit_revocation", "approval_revoked"), ("invalidates", "approval_invalidated")):
            with self.subTest(how=how):
                case = self.population_case()
                case.approve("claim", "CL1", "Z", judgment_for=["population"])
                case.approve("claim", "CL1", "A")
                if how == "invalidates":
                    case.judge("Z", "U1", "a" * 64, "b" * 64, outcome="invalidates", by="P-author", level="self")
                else:
                    case.revoke("Z", how)
                result = evaluate(case.finish())
                claim = result["claims"]["CL1"]
                self.assertEqual(claim["judgment_providers"], {"population": []})
                self.assertEqual(claim["judgment_excluded"], {"population": {"Z": [code]}})
                self.assertEqual(result["reason_codes"], ["human_judgment_required"])

    def test_an_approval_below_the_required_level_provides_nothing(self):
        case = self.population_case("independent")
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
        case.approve("claim", "CL1", "Z", level="self", signed=False, judgment_for=["population"])
        result = evaluate(case.finish())
        claim = result["claims"]["CL1"]
        self.assertEqual(claim["judgment_providers"], {"population": []})
        self.assertEqual(claim["judgment_excluded"], {"population": {"Z": ["approval_level_insufficient"]}})
        self.assertEqual(result["reason_codes"], ["human_judgment_required"])

    def test_an_independent_provider_in_the_independent_mode(self):
        case = self.population_case("independent")
        case.approve("claim", "CL1", "Z", level="independent", approver="P-rev", judgment_for=["population"])
        result = evaluate(case.finish())
        self.assertEqual((result["submission"], result["claims"]["CL1"]["judgment_providers"]), ("ready", {"population": ["Z"]}))

    def test_a_claim_without_judgements_has_empty_provider_maps(self):
        claim = evaluate(ready_case().finish())["claims"]["CL1"]
        self.assertEqual((claim["judgment_providers"], claim["judgment_excluded"]), ({}, {}))


class ChildEnvironment(unittest.TestCase):                                     # A-43
    def test_posix_names_are_exact_and_only_the_needed_ones_pass(self):
        environ = {"PATH": "p", "SystemRoot": "a", "SYSTEMROOT": "b", "HOME": "h", "TEMP": "t", "AWS_SECRET": "s", "PYTHONPATH": "x"}
        env = child_env(environ, windows=False, REFEVAL_STANDALONE_CHILD="1")
        self.assertEqual(env, {"PATH": "p", "SystemRoot": "a", "TEMP": "t", "REFEVAL_STANDALONE_CHILD": "1"})

    def test_windows_names_are_case_insensitive_and_never_duplicated(self):
        environ = {"PATH": "p", "SYSTEMROOT": r"C:\\Windows", "WINDIR": "w", "TEMP": "t", "HOME": "h", "USERPROFILE": "u", "APPDATA": "a"}
        env = child_env(environ, windows=True)
        self.assertEqual(env, {"PATH": "p", "SYSTEMROOT": r"C:\\Windows", "WINDIR": "w", "TEMP": "t"})

    def test_even_a_mapping_with_both_spellings_gives_one_entry(self):
        environ = {"SystemRoot": "a", "SYSTEMROOT": "b", "Path": "p", "PATH": "q", "WinDir": "w"}
        env = child_env(environ, windows=True)
        self.assertEqual(len({k.casefold() for k in env}), len(env))
        self.assertEqual({k.casefold() for k in env}, {"systemroot", "path", "windir"})
        self.assertEqual(env, child_env(dict(reversed(list(environ.items()))), windows=True), "independent of the order of the mapping")

    def test_nothing_unneeded_passes_on_either_platform(self):
        environ = {name: "v" for name in INHERITED} | {"HOME": "h", "PYTHONPATH": "x", "AWS_SECRET": "s", "USERPROFILE": "u"}
        for windows in (False, True):
            with self.subTest(windows=windows):
                env = child_env(environ, windows=windows)
                self.assertEqual({k.casefold() for k in env}, {n.casefold() for n in INHERITED})

    def test_the_real_environment_gives_a_working_child(self):
        done, timed_out = run_python(["-c", "from unittest import mock; print('é日本語')"], cwd=os.getcwd(), env=child_env(LANG="C", LC_ALL="C"), timeout=60)
        self.assertFalse(timed_out)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "é日本語"), done.stderr)


if __name__ == "__main__":
    unittest.main()
