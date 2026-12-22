"""Sensitivity of the tests: each deliberate defect in a scratch copy of the evaluator must be caught.

A mutant that survives means the tests cannot see that kind of mistake. The mutations are listed by hand; they are not
exhaustive and do not replace review.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULES = ["tests.test_controls", "tests.test_states", "tests.test_render", "tests.test_invariants"]

MUTANTS = [
    ("holds do not stop", "evaluate.py", '"draft_only" if vocab.HOLD in severities', '"draft_only" if False'),
    ("blocks do not block", "evaluate.py", '"blocked" if vocab.BLOCK in severities', '"blocked" if False'),
    ("rules are treated as implemented", "vocab.py", "IMPLEMENTED_RULES = frozenset()", "IMPLEMENTED_RULES = frozenset(RULE_IDS)"),
    ("foreign-case approvals pass silently", "evaluate.py", 'if rec["validity"] == "foreign_case":', "if False:"),
    ("withdrawal is ignored", "approval.py", 'if "withdrawn" in kinds:', "if False:"),
    ("explicit revocation is ignored", "approval.py", 'if "explicit_revocation" in kinds:', "if False:"),
    ("an author can give an independent approval", "approval.py",
     'if approval["level"] == "independent" and approval["approver"] in ctx.authors:', "if False:"),
    ("declared digests are trusted", "evaluate.py", 'if real[eid] != e["content_digest"]:', "if False:"),
    ("unknown attribute is not missing information", "science.py", 'elif state == "unknown":', "elif False:"),
    ("an author may judge impact", "approval.py", 'and not (approval["level"] == "independent" and j["judged_by"] in ctx.authors)', ""),
    ("an open critical warning is ignored", "evaluate.py", 'if w["severity"] == "critical" and w["resolved_at"] is None:', "if False:"),
    ("joint tolerance is removed", "approval.py", "if len(open_changes) < k:", "if False:"),
    ("combined change never invalidates", "approval.py", 'return ("invalidated" if k >= 2 else "pending"), changes', 'return "pending", changes'),
    ("rounding goes to the odd neighbour", "render.py", "quotient % 2 == 1", "quotient % 2 == 0"),
    ("incomplete templates render", "render.py", 'if not template["complete"]:', "if False:"),
    ("pre-judged flags are not named", "schema.py", "elif key in vocab.FORBIDDEN_FLAGS:", "elif False:"),
    ("signature applicability ignores the signed digest", "approval.py",
     'if sig["signed_digest"] != approval_core_digest(approval):', "if False:"),
    ("stale bindings do not stale the signature", "approval.py", 'if bind_status in ("pending", "invalidated"):', "if False:"),
    ("expiry is ignored", "approval.py", 'approval["expires_at"] <= ctx.now', "False"),
    ("every binding counts as changed", "approval.py", "if frm != to:", "if frm != to or True:"),
    ("an unused approval problem hides the others", "evaluate.py", "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes]",
     "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes[:0]]"),
]


def run(target):
    env = {"PATH": os.environ.get("PATH", ""), "REFEVAL_STANDALONE_CHILD": "1"}
    code = "import sys, unittest; sys.path.insert(0, '.'); unittest.main(module=None, argv=['x'] + %r)" % (MODULES,)
    return subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=target, env=env, capture_output=True, text=True, timeout=300)


class Mutants(unittest.TestCase):
    def scratch(self, tmp):
        target = Path(tmp) / "reference"
        shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return target

    def test_the_unmutated_copy_passes(self):
        if os.environ.get("REFEVAL_STANDALONE_CHILD"):
            self.skipTest("inside a child run")
        with tempfile.TemporaryDirectory() as tmp:
            done = run(self.scratch(tmp))
            self.assertEqual(done.returncode, 0, done.stderr[-2000:])

    def test_every_mutant_is_caught(self):
        if os.environ.get("REFEVAL_STANDALONE_CHILD"):
            self.skipTest("inside a child run")
        for name, filename, old, new in MUTANTS:
            with self.subTest(mutant=name):
                with tempfile.TemporaryDirectory() as tmp:
                    target = self.scratch(tmp)
                    path = target / "refeval" / filename
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual(text.count(old), 1, "the mutation point must be unique")
                    path.write_text(text.replace(old, new), encoding="utf-8")
                    self.assertNotEqual(run(target).returncode, 0, "the mutant survived")


if __name__ == "__main__":
    unittest.main()
