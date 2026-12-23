"""Migration of refeval-input/1 and the prevention of downgrades (SPEC 13.1, 13.12). The P1a controls themselves stay in tests/legacy."""
import copy
import json
import unittest

from refeval import evaluate, legacy
from refeval.canon import digest

from .controls_p1b1 import finished
from .fixtures import Case
from .legacy.controls_v1 import CONTROLS as V1_CONTROLS
from .legacy.fixtures_v1 import Case as V1Case, ready_case as v1_ready


class Migration(unittest.TestCase):
    def test_nothing_is_inferred_and_nothing_is_ready(self):
        for name, build, state, codes in V1_CONTROLS:
            data = build()
            if data.get("schema") != "refeval-input/1":
                continue
            before = json.dumps(data, sort_keys=True)
            first = legacy.migrate_v1_to_v2(data)
            self.assertEqual(json.dumps(data, sort_keys=True), before, "the v1 input is not modified")
            self.assertEqual(first, legacy.migrate_v1_to_v2(copy.deepcopy(data)), "deterministic")
            if first["migrated"] is None:
                continue
            self.assertEqual((first["migrated"]["approvals"], first["migrated"]["signatures"]), ([], []), name)
            self.assertNotEqual(evaluate(first["migrated"])["submission"], "ready", name)

    def test_a_ready_p1a_input_migrates_to_a_list_of_gaps(self):
        result = legacy.migrate_v1_to_v2(v1_ready("independent").finish())
        items = [g["item"] for g in result["migration_gaps"]]
        self.assertIn("trusted_evidence_register", items)
        self.assertIn("rules.trusted_min_rules_version", items)
        self.assertIn("elements.E1.content", items)
        self.assertIn("claims.CL1.rendering.slots.value", items)
        self.assertIn("claims.CL1.numeric_bindings", items)
        self.assertIn("elements.D1.content.claim_spans", items)
        self.assertEqual(result["dropped"]["approvals"], 2)
        self.assertEqual(result["dropped"]["signatures"], 2)
        self.assertNotIn("value", result["migrated"]["elements"][0]["content"], "the flat value is dropped, not turned into a fact")

    def test_the_percent_flag_is_not_read(self):
        data = v1_ready().finish()
        data["claims"][0]["rendering"]["slots"]["value"]["percent"] = True
        result = legacy.migrate_v1_to_v2(data)
        self.assertNotIn("display_unit", result["migrated"]["claims"][0]["rendering"]["slots"]["value"])
        self.assertNotIn("percent", result["migrated"]["claims"][0]["rendering"]["slots"]["value"])

    def test_what_is_supplied_is_used_as_given_and_the_rest_stays_a_gap(self):
        case = Case("independent")
        v2 = case.standard_approvals().finish()
        v1 = v1_ready("independent").finish()
        supplied = dict(trusted_min_rules_version="ref-rules-2", facts={"E1": v2["elements"][0]["content"]["facts"]},
                        display_units={"CL1": "percent"}, bindings={"CL1": v2["claims"][0]["numeric_bindings"]},
                        claim_spans={"D1": v2["elements"][-1]["content"]["claim_spans"]},
                        trusted_evidence_register=v2["trusted_evidence_register"])
        result = legacy.migrate_v1_to_v2(v1, supplied)
        self.assertEqual([g["item"] for g in result["migration_gaps"]], [])
        self.assertEqual(result["migrated"]["trusted_evidence_register"], v2["trusted_evidence_register"])

    def test_only_a_v1_input_can_be_migrated(self):
        self.assertIsNone(legacy.migrate_v1_to_v2(Case().finish())["migrated"])
        self.assertIsNone(legacy.migrate_v1_to_v2("x")["migrated"])


class Downgrade(unittest.TestCase):
    """The seven conditions under which spec_version stays 2 (SPEC 13.12): no way back to a weaker approval."""

    def test_1_a_v1_input_is_never_ready_whatever_it_holds(self):
        for mode in ("self_confirmed", "independent"):
            r = evaluate(v1_ready(mode).finish())
            self.assertEqual((r["submission"], r["legacy_view"]["submission"]), ("blocked", "ready"))
            self.assertIn("legacy_input_not_submittable", r["reason_codes"])

    def test_2_an_approval_without_the_rules_binding_does_not_count(self):
        data = Case().standard_approvals().finish()
        for a in data["approvals"]:
            a["bound"] = [b for b in a["bound"] if not b["id"].startswith("rules:")]
        r = evaluate(data)
        self.assertNotEqual(r["submission"], "ready")
        self.assertIn("approval_impact_pending", r["reason_codes"])

    def test_3_an_approval_of_the_old_rules_version_does_not_count(self):
        data = Case().standard_approvals().finish()
        data["approvals"][0]["rules_version"] = "ref-rules-1"
        r = evaluate(data)
        self.assertNotEqual(r["submission"], "ready")
        self.assertIn("approval_rules_version_changed", r["reason_codes"])

    def test_4_the_old_rules_version_is_not_supported_for_a_v2_input(self):
        data = Case().standard_approvals().finish()
        data["rules"]["rules_version"] = "ref-rules-1"
        self.assertEqual(evaluate(data)["reason_codes"], ["rules_version_unsupported"])

    def test_5_the_trusted_minimum_rules_version_is_enforced(self):
        data = Case().standard_approvals().finish()
        data["rules"]["trusted_min_rules_version"] = "ref-rules-3"
        r = evaluate(data)
        self.assertEqual((r["submission"], "rules_version_below_trusted" in r["reason_codes"]), ("blocked", True))
        data["rules"]["trusted_min_rules_version"] = "rules-2"
        self.assertEqual(evaluate(data)["reason_codes"], ["input_invalid"])

    def test_6_the_spec_version_floor_still_holds(self):
        data = Case().standard_approvals().finish()
        data["rules"]["trusted_min_spec_version"] = 3
        self.assertIn("min_spec_below_trusted", evaluate(data)["reason_codes"])

    def test_7_the_signature_covers_the_new_bindings_and_the_digests_are_domain_separated(self):
        data = Case("independent").standard_approvals().finish()
        a = data["approvals"][0]
        self.assertTrue({"rules:CASE-A"} <= {b["id"] for b in a["bound"]})
        a["bound"] = [b for b in a["bound"] if b["id"] != "rules:CASE-A"] + [dict(id="rules:CASE-A", version=1, digest="f" * 64)]
        r = evaluate(data)
        self.assertNotEqual(r["submission"], "ready")
        self.assertIn("signature_not_applicable", r["reason_codes"])
        from refeval.canon import claim_digest, evidence_set_digest, numeric_digest, rules_digest
        case = Case()
        claim = case.claim()
        values = {claim_digest(claim), numeric_digest(claim, []), rules_digest("a", "b", "c"), evidence_set_digest(None, [], [], []),
                  digest({"claim": 1})}
        self.assertEqual(len(values), 5)

    def test_no_fallback_a_v1_approval_inside_a_v2_input_never_satisfies_it(self):
        v1 = v1_ready().finish()
        data = Case().finish()
        data["approvals"] = copy.deepcopy(v1["approvals"])
        data["signatures"] = copy.deepcopy(v1["signatures"])
        r = evaluate(data)
        self.assertNotEqual(r["submission"], "ready")


if __name__ == "__main__":
    unittest.main()
