"""SPEC.md, CONTROLS.md and the closed vocabulary must say the same thing."""
import re
import unittest
from pathlib import Path

from refeval import vocab

from . import gen_controls_md

ROOT = Path(__file__).resolve().parent.parent
SPEC = (ROOT / "SPEC.md").read_text(encoding="utf-8")


class SpecMatchesCode(unittest.TestCase):
    def rows(self):
        block = SPEC.split("<!-- reasons:start -->")[1].split("<!-- reasons:end -->")[0]
        return {m.group(1): (m.group(2), m.group(3), m.group(4)) for m in re.finditer(
            r"^\| `([a-z0-9_]+)` \| (block|hold) \| ([a-z]+) \| (はい|いいえ) \|", block, re.M)}

    def test_every_reason_is_documented_with_its_severity_family_and_resolvability(self):
        documented = self.rows()
        self.assertEqual(set(documented), set(vocab.REASONS))
        for code, (severity, family, resolvable) in vocab.REASONS.items():
            self.assertEqual(documented[code], (severity, family, "はい" if resolvable else "いいえ"), code)

    def test_closed_vocabularies_are_documented(self):
        names = (list(vocab.ATTRIBUTES) + list(vocab.CLAIM_TYPES) + list(vocab.TEMPLATES) + list(vocab.JOINT_RULES)
                 + list(vocab.KINDS) + list(vocab.MODES) + list(vocab.APPROVAL_KINDS) + list(vocab.VERIFICATIONS)
                 + list(vocab.REVOCATION_KINDS) + ["edge:", "policy:", "inventory:", "joint:", "claim:"]
                 + [vocab.SCHEMA_INPUT, vocab.SCHEMA_RESULT])
        for name in names:
            with self.subTest(name=name):
                self.assertIn(name, SPEC)
        for values in vocab.ATTRIBUTE_VALUES.values():
            for value in values:
                with self.subTest(value=value):
                    self.assertIn(value, SPEC)

    def test_forbidden_flag_names_named_in_the_spec_are_really_forbidden(self):
        for name in ("ready", "valid", "verified", "approved", "verdict", "status", "state", "ok"):
            self.assertIn(name, vocab.FORBIDDEN_FLAGS)

    def test_no_rule_is_implemented_and_the_spec_says_so(self):
        self.assertEqual(vocab.IMPLEMENTED_RULES, frozenset())
        self.assertIn("実装しない", SPEC)

    def test_the_provisional_attribute_names_are_flagged_as_provisional(self):
        self.assertIn("属性の名称は暫定", SPEC)

    def test_the_p1b1_document_names_its_versions_and_every_evidence_code_is_in_the_spec(self):
        doc = (ROOT / "P1B1-NUMERIC.md").read_text(encoding="utf-8")
        for name in (vocab.SCHEMA_INPUT, vocab.SCHEMA_RESULT, vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION, "ref-rules-2"):
            self.assertIn(name, doc)
        for code, (_s, family, _r) in vocab.REASONS.items():
            if family in ("numeric", "evidence", "document"):
                self.assertIn(f"`{code}`", SPEC)
        for n in range(49, 71):
            self.assertIn(f"A-{n}", doc)
        for n in range(1, 17):
            self.assertIn(f"| D-{n} |", doc)

    def test_controls_table_is_current(self):
        self.assertEqual((ROOT / "CONTROLS.md").read_text(encoding="utf-8"), gen_controls_md.render())
        self.assertNotIn("**いいえ**", gen_controls_md.render())


if __name__ == "__main__":
    unittest.main()
