"""Regression tests for the independent audit findings A-24 .. A-35 (hand-written expectations)."""
import os
import unittest
from unittest import mock

from refeval import digest, evaluate
from refeval.canon import graph_digest, inventory_digest, joint_digest, same_json
from refeval import schema

from . import audit_cases
from .childenv import INHERITED, child_env, run_python
from .controls import evidence_changed, graph_of, old_digest
from .fixtures import Case, ready_case

PENDING_STALE = ("approval_impact_pending", "signature_not_applicable")
EXPECTED = {
    "A-24": [("draft_only", PENDING_STALE), ("draft_only", PENDING_STALE)],
    "A-25": [("draft_only", PENDING_STALE), ("draft_only", PENDING_STALE)],
    "A-26": [("draft_only", ("approval_invalidated", "signature_not_applicable")), ("draft_only", ("approval_invalidated",))],
    "A-27": [("ready", ()), ("draft_only", ("approval_impact_pending",)), ("blocked", ("structural_conflict",))],
    "A-28": [("blocked", ("dependency_version_unknown",))],
    "A-29": [("draft_only", ("approval_impact_pending",)), ("draft_only", ("approval_impact_pending",)), ("blocked", ("input_invalid",))],
    "A-30": [("blocked", ("input_invalid",)), ("draft_only", ("approval_not_independent",)), ("blocked", ("input_invalid",))],
    "A-31": [("blocked", ("input_invalid",)), ("blocked", ("input_invalid",))],
    "A-32": [("ready", ()), ("ready", ())],
    "A-33": [("blocked", ("joint_condition_violated",))],
    "A-34": [("blocked", ("input_invalid",))],
}


class ReportedCounterexamples(unittest.TestCase):
    def test_every_reported_counterexample_now_has_the_hand_written_result(self):
        got = audit_cases.run_all()
        for finding, steps in EXPECTED.items():
            self.assertEqual(len(got[finding]), len(steps), finding)
            for step, (state, codes) in zip(got[finding], steps):
                with self.subTest(finding=finding, step=step["step"]):
                    self.assertEqual((step["submission"], tuple(step["codes"])), (state, tuple(sorted(codes))))

    def test_the_p1b_counterexample_is_recorded_as_it_is_today(self):
        """Not a pass condition for the evaluator: it documents what P1a does (see test_known_limitations)."""
        self.assertEqual(audit_cases.run_all()["P1b-1"][0]["submission"], "ready")


class SignatureAndApprovalStayApart(unittest.TestCase):                   # A-24
    def test_a_no_impact_judgement_never_restores_the_signature_of_a_changed_document(self):
        case = ready_case("independent")
        before = old_digest(case, "D1")
        case.set_content("D1", dict(text="A different document."))
        case.judge("AP-doc", "D1", before, old_digest(case, "D1"))
        r = evaluate(case.finish())
        record = r["approvals"]["AP-doc"]
        self.assertEqual((record["validity"], record["binding"]), ("impact_pending", "pending"))
        self.assertEqual((record["signature"]["authenticity"], record["signature"]["applicability"]), ("authentic", "stale_binding"))

    def test_a_proper_judgement_about_evidence_is_still_honoured(self):
        case, before = evidence_changed("independent")
        for approval in ("AP-doc", "AP-claim"):
            case.judge(approval, "E1", before, old_digest(case, "E1"))
        r = evaluate(case.finish())
        self.assertEqual(r["submission"], "ready")
        self.assertEqual(r["approvals"]["AP-doc"]["signature"]["applicability"], "applies")

    def test_claim_element_and_claim_record_are_the_claim_approvals_own(self):
        for what in ("element", "record"):
            with self.subTest(change=what):
                case = ready_case("independent")
                if what == "element":
                    before, key = old_digest(case, "C1"), "C1"
                    case.set_content("C1", dict(case.el("C1")["content"], note="edited"))
                    case.refresh_deps()
                    after = old_digest(case, "C1")
                else:
                    before, key = case.bound_for("claim", "CL1")[0]["digest"], "claim:CL1"
                    case.claim()["attributes"]["population"]["value"] = "population"
                    after = next(b for b in case.bound_for("claim", "CL1") if b["id"] == key)["digest"]
                before = next(b for b in ready_case("independent").bound_for("claim", "CL1") if b["id"] == key)["digest"]
                case.judge("AP-claim", key, before, after)
                self.assertEqual(evaluate(case.finish())["approvals"]["AP-claim"]["validity"], "impact_pending")


class InventoryIsBound(unittest.TestCase):                                  # A-25
    ENTRIES = [dict(name="a.md", element_id="D1", digest="1" * 64), dict(name="b.txt", element_id="S1", digest="2" * 64)]

    def test_normalisation_ignores_order_only(self):
        self.assertEqual(inventory_digest(self.ENTRIES), inventory_digest(list(reversed(self.ENTRIES))))
        for field, value in (("name", "c.md"), ("element_id", "E1"), ("digest", "3" * 64)):
            changed = [dict(self.ENTRIES[0], **{field: value}), self.ENTRIES[1]]
            with self.subTest(field=field):
                self.assertNotEqual(inventory_digest(changed), inventory_digest(self.ENTRIES))
        self.assertNotEqual(inventory_digest(self.ENTRIES), inventory_digest(self.ENTRIES[:1]))

    def test_the_document_approval_is_bound_to_the_inventory(self):
        case = ready_case("independent")
        self.assertIn("inventory:D1", [b["id"] for b in case.approval("AP-doc")["bound"]])
        self.assertNotIn("inventory:D1", [b["id"] for b in case.approval("AP-claim")["bound"]])


class InvalidationIsFinal(unittest.TestCase):                                # A-26
    def test_the_record_stays_after_the_content_returns(self):
        from .controls import invalidated_then_reverted
        r = evaluate(invalidated_then_reverted().finish())
        for aid in ("AP-doc", "AP-claim"):
            self.assertEqual((r["approvals"][aid]["validity"], r["approvals"][aid]["terminated"]), ("invalidated", True))
            self.assertEqual(r["approvals"][aid]["binding"], "ok")             # the content is the approved one again
            self.assertEqual(r["approvals"][aid]["signature"]["applicability"], "applies")

    def test_withdrawal_revocation_and_invalidation_are_all_terminal(self):
        for kind in ("withdrawn", "explicit_revocation", "invalidates"):
            with self.subTest(kind=kind):
                case = ready_case("self_confirmed")
                if kind == "invalidates":
                    case.judge("AP-doc", "U1", "a" * 64, "b" * 64, outcome="invalidates", by="P-author", level="self")
                else:
                    case.revoke("AP-doc", kind)
                r = evaluate(case.finish())
                self.assertTrue(r["approvals"]["AP-doc"]["terminated"])
                self.assertEqual(r["submission"], "draft_only")

    def test_undecided_draft_irrelevant_and_judged_irrelevant_changes_stay_distinct(self):
        undecided = evaluate(evidence_changed("self_confirmed")[0].finish())
        self.assertEqual((undecided["approvals"]["AP-doc"]["binding"], undecided["approvals"]["AP-doc"]["terminated"]), ("pending", False))
        case, before = evidence_changed("self_confirmed")
        case.judge("AP-doc", "E1", before, old_digest(case, "E1"), by="P-author", level="self")
        judged = evaluate(case.finish())
        self.assertEqual((judged["submission"], judged["approvals"]["AP-doc"]["binding"]), ("ready", "ok"))
        draft = ready_case("self_confirmed")
        draft.el("E1")["draft_digest"] = "a" * 64
        self.assertEqual(evaluate(draft.finish())["reason_codes"], ["uncommitted_draft_edit"])
        unrelated = ready_case("self_confirmed")
        unrelated.set_content("U1", dict(note="changed"))
        self.assertEqual(evaluate(unrelated.finish())["reasons"], [])


class DocumentStandsOnEverythingItCites(unittest.TestCase):                   # A-27
    def test_the_document_approval_binds_citations_claims_inventory_and_graph(self):
        from .controls import cited_e2
        case = cited_e2().standard_approvals()
        ids = {b["id"] for b in case.approval("AP-doc")["bound"]}
        self.assertTrue({"E2", "claim:CL1", "inventory:D1", "graph:D1", "E1", "S1", "C1", "D1"} <= ids)

    def test_relations_between_the_same_ids_are_a_change(self):
        case = ready_case("self_confirmed")
        before = graph_of(case, "document", "D1")
        case.depend("D1", "E1")
        self.assertNotEqual(before, graph_of(case, "document", "D1"))
        self.assertEqual(evaluate(case.finish())["reason_codes"], ["approval_impact_pending"])

    def test_edges_ignore_recorded_versions_so_a_refresh_is_not_a_relation_change(self):
        a = graph_digest([("C1", "E1"), ("C1", "S1")])
        self.assertEqual(a, graph_digest([("C1", "S1"), ("C1", "E1"), ("C1", "E1")]))
        self.assertNotEqual(a, graph_digest([("C1", "E1")]))


class VersionsOfDependencies(unittest.TestCase):                              # A-28
    def test_rules(self):
        self.assertEqual(evaluate(_dep_version(999))["reason_codes"], ["dependency_version_unknown"])
        self.assertEqual(evaluate(_dep_version(1))["reason_codes"], [])                     # the current version
        self.assertEqual(evaluate(_dep_version(2))["reason_codes"], ["dependency_version_unknown"])

    def test_a_past_version_is_only_accepted_when_its_content_is_the_current_one(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        self.assertEqual(evaluate(names["dependency recorded against a past version whose content is current again"][1]())["submission"], "ready")
        self.assertEqual(evaluate(names["dependency recorded against a past version"][1]())["reason_codes"],
                         ["approval_impact_pending", "dependency_stale"])


def _dep_version(version):
    case = ready_case("self_confirmed")
    case.el("C1")["depends_on"][0]["version"] = version
    return case.finish()


class JointDefinition(unittest.TestCase):                                     # A-29
    def test_the_definition_digest_covers_every_part(self):
        j = dict(id="J1", members=["E1", "R1"], rule="equal_field", params={"field": "metric"}, requires_approval=True, min_changed_members=1)
        base = joint_digest(j, "ref-rules-1")
        for change in (dict(id="J2"), dict(members=["R1", "E1"]), dict(rule="declared_in"), dict(params={"field": "split"}),
                       dict(requires_approval=False), dict(min_changed_members=2)):
            with self.subTest(change=change):
                self.assertNotEqual(base, joint_digest(dict(j, **change), "ref-rules-1"))
        self.assertNotEqual(base, joint_digest(j, "ref-rules-2"))

    def test_the_legitimate_tolerance_survives(self):
        from .controls import CONTROLS
        names = {c[0]: c for c in CONTROLS}
        self.assertEqual(evaluate(names["tolerated single-member change, document approved afterwards"][1]())["submission"], "ready")


class IdentifiersAreExact(unittest.TestCase):                                 # A-30, A-31
    def test_trailing_newline_is_not_part_of_an_identifier_or_digest(self):
        self.assertIsNone(schema.ID.fullmatch("P-author\n"))
        self.assertIsNotNone(schema.ID.fullmatch("P-author"))
        self.assertIsNone(schema.HEX.fullmatch("0" * 63 + "a\n"))
        self.assertIsNone(schema.BOUND_ID.fullmatch("claim:CL1\n"))
        self.assertIsNotNone(schema.BOUND_ID.fullmatch("graph:D1"))
        self.assertIsNone(schema.BOUND_ID.fullmatch("other:D1"))
        self.assertIsNone(schema.ID.fullmatch("é"))
        self.assertIsNone(schema.ID.fullmatch("٣"))               # a non-ASCII digit

    def test_independence_needs_an_author_list(self):
        case = Case("independent")
        case.inp["authors"] = []
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-author")
        r = evaluate(case.finish())
        self.assertEqual(r["reason_codes"], ["input_invalid"])
        self.assertTrue(any("authors" in x["detail"] for x in r["reasons"]))

    def test_repeats_are_reported_not_merged(self):
        case = Case()
        case.approve("document", "D1", "AP-doc")
        case.approval("AP-doc")["bound"].insert(0, dict(id="E1", version=1, digest="0" * 64))
        details = [x["detail"] for x in evaluate(case.finish())["reasons"]]
        self.assertTrue(any("duplicate value E1" in d for d in details), details)


class SameJson(unittest.TestCase):                                            # A-33
    def test_types_are_kept_apart(self):
        for a, b in ((True, 1), (False, 0), (1, 1.0), (None, 0), ([True], [1]), ({"a": True}, {"a": 1}), ("1", 1)):
            with self.subTest(a=a, b=b):
                self.assertFalse(same_json(a, b))
        for a in (True, 1, None, "x", [1, [True]], {"a": [None], "b": {"c": 1}}):
            self.assertTrue(same_json(a, a))
        self.assertTrue(same_json({"a": 1, "b": 2}, {"b": 2, "a": 1}))
        self.assertFalse(same_json({"a": 1}, {"a": 1, "b": 2}))
        self.assertFalse(same_json([1, 2], [1]))


class JudgementKeys(unittest.TestCase):                                       # A-34
    def test_the_spec_rule_and_the_implementation_agree(self):
        from refeval.vocab import FORBIDDEN_FLAGS
        for key in sorted(FORBIDDEN_FLAGS):
            with self.subTest(key=key):
                case = Case()
                case.set_content("U1", {key: True})
                result = evaluate(case.standard_approvals().finish())
                self.assertEqual(result["reason_codes"], ["input_invalid"])
                self.assertTrue(any("precomputed_flag_not_trusted" in x["detail"] for x in result["reasons"]))

    def test_free_text_values_are_not_keys(self):
        case = Case()
        case.set_content("U1", dict(note="ready", comment="verified approved valid"))
        self.assertEqual(evaluate(case.standard_approvals().finish())["submission"], "ready")


class ChildProcessEnvironment(unittest.TestCase):                             # A-35
    def test_system_root_and_the_search_path_are_inherited_when_present(self):
        with mock.patch.dict(os.environ, {"SystemRoot": r"C:\Windows", "PATH": "p", "TEMP": "t", "SECRET_TOKEN": "x"}, clear=True):
            env = child_env(REFEVAL_STANDALONE_CHILD="1")
        self.assertEqual(env, {"SystemRoot": r"C:\Windows", "PATH": "p", "TEMP": "t", "REFEVAL_STANDALONE_CHILD": "1"})

    def test_nothing_else_is_inherited(self):
        with mock.patch.dict(os.environ, {name: "v" for name in INHERITED} | {"HOME": "h", "PYTHONPATH": "x", "AWS_SECRET": "s"}, clear=True):
            env = child_env()
        self.assertEqual(set(env), set(INHERITED))

    def test_child_output_is_utf8_whatever_the_locale(self):
        done, timed_out = run_python(["-c", "print('é日本語')"], cwd=os.getcwd(), env=child_env(LANG="C", LC_ALL="C"), timeout=60)
        self.assertFalse(timed_out)
        self.assertEqual(done.stdout.strip(), "é日本語")

    def test_a_child_can_import_unittest_mock_with_only_the_inherited_environment(self):
        done, timed_out = run_python(["-c", "from unittest import mock; print('ok')"], cwd=os.getcwd(), env=child_env(), timeout=60)
        self.assertFalse(timed_out)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "ok"), done.stderr)


if __name__ == "__main__":
    unittest.main()
