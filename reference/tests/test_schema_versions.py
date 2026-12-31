"""Version management of the development schema (A-99): the input schema, the result schema, the evaluator and the numeric rules each
have their own version, the approval format keeps its own; earlier /2 inputs are identified and never evaluated or promoted."""
import copy
import hashlib
import json
import pathlib
import unittest

from refeval import evaluate, legacy, vocab
from refeval.canon import rules_digest

from .fixtures import Case

HERE = pathlib.Path(__file__).resolve().parent / "legacy2"
FILES = {"c8bd0da": HERE / "frozen_c8bd0da.json", "5a23fb0": HERE / "frozen_5a23fb0.json"}


def inputs(origin):
    return json.loads(FILES[origin].read_text(encoding="utf-8"))["inputs"]


class Roles(unittest.TestCase):
    def test_four_versions_four_roles(self):
        self.assertEqual((vocab.SCHEMA_INPUT, vocab.SCHEMA_RESULT), ("refeval-input/3", "refeval-result/3"))
        self.assertEqual(vocab.SCHEMA_INPUT_SUPERSEDED, ("refeval-input/2",))
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-11", "p1b-1.12"))
        self.assertEqual(vocab.MAX_SPEC_VERSION, 2, "the approval and signature format did not change")
        data = Case().standard_approvals().finish()
        self.assertEqual({a["spec_version"] for a in data["approvals"]}, {2})
        self.assertEqual(data["schema"], "refeval-input/3")
        self.assertEqual(evaluate(data)["result_schema"], "refeval-result/3")

    def test_an_approval_of_the_earlier_numeric_rules_is_not_an_approval_of_these(self):
        self.assertNotEqual(rules_digest("ref-rules-2", "ref-numeric-1", "p1b-1"), rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION))


class EarlierInputs(unittest.TestCase):
    def test_the_frozen_files_are_kept_as_they_were_made(self):
        for origin, path in FILES.items():
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["origin_commit"], origin)
            self.assertTrue(all(row["input"]["schema"] == "refeval-input/2" for row in doc["inputs"]))
            self.assertTrue(any(row["evaluated_at_origin"]["state"] == "ready" for row in doc["inputs"]), origin)

    def test_an_earlier_input_is_identified_never_evaluated_and_never_ready(self):
        for origin in FILES:
            for row in inputs(origin):
                r = evaluate(copy.deepcopy(row["input"]))
                self.assertEqual((r["submission"], r["reason_codes"]), ("blocked", ["input_schema_superseded"]), (origin, row["name"]))
                self.assertEqual(r["result_schema"], "refeval-result/3")
                self.assertEqual(r["checks"]["format"], "superseded:refeval-input/2")

    def test_migration_needs_the_origin_and_never_guesses_it(self):
        row = inputs("c8bd0da")[0]["input"]
        self.assertIsNone(legacy.migrate_v2_to_v3(row)["migrated"])
        self.assertEqual(legacy.migrate_v2_to_v3(row)["migration_gaps"][0]["item"], "origin_commit")
        self.assertIn("not guessed", legacy.migrate_v2_to_v3(row)["migration_gaps"][0]["need"], "a missing origin is named as missing")
        self.assertIsNone(legacy.migrate_v2_to_v3(row, dict(origin_commit="deadbeef"))["migrated"])
        self.assertIn("is not an origin", " ".join(g["need"] for g in legacy.migrate_v2_to_v3(row, dict(origin_commit="deadbeef"))["migration_gaps"]))
        self.assertIsNone(legacy.migrate_v2_to_v3(Case().finish(), dict(origin_commit="c8bd0da"))["migrated"], "only /2 inputs are migrated")

    def test_migration_of_the_current_shape_drops_every_approval(self):
        for row in inputs("c8bd0da"):
            before = json.dumps(row["input"], sort_keys=True)
            result = legacy.migrate_v2_to_v3(row["input"], dict(origin_commit="c8bd0da"))
            self.assertEqual(json.dumps(row["input"], sort_keys=True), before, "the input is not modified")
            migrated = result["migrated"]
            self.assertEqual(migrated["schema"], "refeval-input/3")
            self.assertEqual((migrated["approvals"], migrated["signatures"], migrated["impact_judgements"], migrated["revocation_history"]), ([], [], [], []))
            self.assertEqual(result["dropped"]["approvals"], len(row["input"]["approvals"]))
            self.assertNotEqual(evaluate(migrated)["submission"], "ready", row["name"])
            self.assertNotIn("input_schema_superseded", evaluate(migrated)["reason_codes"])

    def test_an_older_shape_cannot_be_completed_by_guessing(self):
        for row in inputs("5a23fb0"):
            result = legacy.migrate_v2_to_v3(row["input"], dict(origin_commit="5a23fb0"))
            items = {g["item"] for g in result["migration_gaps"]}
            self.assertTrue({"trusted_evidence_register", "source.cited_primary", "check records"} <= items, items)
            self.assertEqual(result["migrated"]["trusted_evidence_register"], [])
            self.assertNotEqual(evaluate(result["migrated"])["submission"], "ready")

    def test_the_recorded_shape_of_an_older_register_row_is_not_the_current_one(self):
        """The shape difference that makes migration necessary: a row of 5a23fb0 has no value of the current identity digest."""
        older = {k for row in inputs("5a23fb0") for r in row["input"]["trusted_evidence_register"] for k in r}
        current = {k for row in inputs("c8bd0da") for r in row["input"]["trusted_evidence_register"] for k in r}
        self.assertEqual(older, current)                      # same keys; the digests inside are defined differently (identity_digest)
        digests = {}
        for origin in FILES:
            for row in inputs(origin):
                if row["name"] == "normal self-confirmation":
                    digests[origin] = row["input"]["trusted_evidence_register"][0]["identity_digest"]
        self.assertNotEqual(digests["5a23fb0"], digests["c8bd0da"])


if __name__ == "__main__":
    unittest.main()
