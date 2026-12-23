"""Sensitivity of the tests: each deliberate defect in a scratch copy of the evaluator must be caught.

A mutant counts as caught only when the child run really executed the tests and ended with assertion failures:
at least as many tests as the unmutated run, `FAILED (failures=N)` with N >= 1, an `AssertionError` in the output, and
no import error, syntax error, other error, or time-out. Anything else is reported as a different outcome and fails
the test, so a broken scratch copy can never be mistaken for a detection.

The mutations are listed by hand; they are not exhaustive and do not replace review.
"""
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from .childenv import child_env, run_python

ROOT = Path(__file__).resolve().parent.parent
MODULES = ["tests.test_controls", "tests.test_states", "tests.test_render", "tests.test_invariants", "tests.test_audit_regressions"]
CODE = "import sys, unittest; sys.path.insert(0, '.'); unittest.main(module=None, argv=['x'] + %r)" % (MODULES,)

MUTANTS = [
    ("holds do not stop", "evaluate.py", '"draft_only" if vocab.HOLD in severities', '"draft_only" if False'),
    ("blocks do not block", "evaluate.py", '"blocked" if vocab.BLOCK in severities', '"blocked" if False'),
    ("rules are treated as implemented", "vocab.py", "IMPLEMENTED_RULES = frozenset()", "IMPLEMENTED_RULES = frozenset(RULE_IDS)"),
    ("foreign-case approvals pass silently", "evaluate.py", 'if rec["validity"] == "foreign_case":', "if False:"),
    ("withdrawal is ignored", "approval.py", 'if "withdrawn" in kinds:', "if False:"),
    ("explicit revocation is ignored", "approval.py", 'if "explicit_revocation" in kinds:', "if False:"),
    ("an author can give an independent approval", "approval.py",
     'if approval["level"] == "independent" and ctx.is_author(approval["approver"]):', "if False:"),
    ("declared digests are trusted", "evaluate.py", 'if real[eid] != e["content_digest"]:', "if False:"),
    ("unknown attribute is not missing information", "science.py", 'elif state == "unknown":', "elif False:"),
    ("an author may judge impact", "approval.py", ' and not (approval["level"] == "independent" and ctx.is_author(j["judged_by"]))', ""),
    ("an open critical warning is ignored", "evaluate.py", 'if w["severity"] == "critical" and w["resolved_at"] is None:', "if False:"),
    ("joint tolerance is removed", "approval.py", "if len(open_changes) < k:", "if False:"),
    ("combined change never invalidates", "approval.py", 'return ("invalidated" if k >= 2 else "pending"), changes', 'return "pending", changes'),
    ("rounding goes to the odd neighbour", "render.py", "quotient % 2 == 1", "quotient % 2 == 0"),
    ("incomplete templates render", "render.py", 'if not template["complete"]:', "if False:"),
    ("pre-judged flags are not named at the top", "schema.py", "elif key in vocab.FORBIDDEN_FLAGS:", "elif False:"),
    ("signature applicability ignores the signed digest", "approval.py",
     'if sig["signed_digest"] != approval_core_digest(approval):', "if False:"),
    ("stale bindings do not stale the signature", "approval.py", 'if bind_status in ("pending", "invalidated"):', "if False:"),
    ("expiry is ignored", "approval.py", 'approval["expires_at"] <= ctx.now', "False"),
    ("every binding counts as changed", "approval.py", "        if frm != to:\n", "        if frm != to or True:\n"),
    ("an unused approval problem hides the others", "evaluate.py", "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes]",
     "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes[:0]]"),
    # --- the audit findings A-24 .. A-34
    ("A-24: an own change can be judged away", "approval.py", "    if eid in own:\n        return \"pending\"\n", "    if False:\n        return \"pending\"\n"),
    ("A-25: the inventory is not bound", "approval.py", 'items["inventory:" + doc] = ctx.digest["inventory:" + doc]', "pass"),
    ("A-26: an invalidation can be undone", "approval.py",
     'if any(j["approval_id"] == aid and j["outcome"] == "invalidates" for j in ctx.judgements):', "if False:"),
    ("A-27: citations drop out of the document", "approval.py", "        ids |= claim_nodes(claim, ctx)\n    return ids", "        pass\n    return ids"),
    ("A-27: a changed relation between the same ids is not seen", "approval.py", "if frm != to and not reach_changed:", "if False:"),
    ("A-27: a C element may lack its claim record", "evaluate.py", 'if elements[eid]["kind"] == "C" and eid not in described:', "if False:"),
    ("A-27: two claim records may describe one C element", "evaluate.py", "for eid in sorted({x for x in described if described.count(x) > 1}):",
     "for eid in []:"),
    ("A-28: a dependency version beyond the current one is accepted", "evaluate.py", 'elif d["version"] > target["version"]:', "elif False:"),
    ("A-28: a bound version beyond the current one is accepted", "approval.py", 'if item["version"] > element["version"]:', "if False:"),
    ("A-29: the joint definition is not bound", "approval.py", 'items["joint:" + subject] = ctx.digest["joint:" + subject]', "pass"),
    ("A-29: a threshold above the member count is accepted", "evaluate.py", 'if j["min_changed_members"] > len(j["members"]):', "if False:"),
    ("A-29: a changed definition is tolerated", "approval.py", "        if any(eid in own for eid, _ in open_changes):\n", "        if False:\n"),
    ("A-30: an empty author list is accepted", "schema.py", "authors=LIST(ID_N, 1)", "authors=LIST(ID_N)"),
    ("A-30: identifiers are matched by prefix", "schema.py", "and ID.fullmatch(v)", "and ID.match(v)"),
    ("A-30: author ids are compared case-sensitively", "approval.py", "return person.casefold() in self.authors_cf", "return person in self.authors"),
    ("A-31: repeated bound ids are accepted", "evaluate.py",
     "        unique(f\"approval {a['approval_id']}.bound\", [b[\"id\"] for b in a[\"bound\"]])", "        pass"),
    ("A-31: repeated includes are accepted", "evaluate.py", 'unique("document.includes", frozen["document"]["includes"])', "pass"),
    ("A-32: only the first sound approval counts for judgements", "evaluate.py",
     'covered = set().union(*(approvals[a].get("judgment_for", []) for a in satisfied_claims.get(cid, [])))',
     'covered = set(approvals[satisfied_claims[cid][0]].get("judgment_for", [])) if satisfied_claims.get(cid) else set()'),
    ("A-33: true equals 1 in joint conditions", "evaluate.py", "not all(same_json(v, values[0]) for v in values[1:])",
     "any(v != values[0] for v in values[1:])"),
    ("A-33: declared_in uses plain membership", "evaluate.py", "not any(same_json(value, a) for a in allowed)", "value not in allowed"),
    ("A-34: judgement keys inside content are accepted", "schema.py", "if k in vocab.FORBIDDEN_FLAGS:        # a machine key", "if False:        # a machine key"),
]


def run(target):
    """(done, timed_out) of the test modules run in the scratch copy."""
    return run_python(["-c", CODE], cwd=target, env=child_env(REFEVAL_STANDALONE_CHILD="1"), timeout=300)


def outcome(done, timed_out, baseline):
    """Classify a child run: 'passed', 'detected' (assertion failures only) or why it cannot count as a detection."""
    if timed_out:
        return "timeout"
    text = done.stderr
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    if not ran or int(ran.group(1)) < baseline:
        return "did_not_run_the_tests"
    if re.search(r"SyntaxError|ImportError|ModuleNotFoundError|_FailedTest", text):
        return "import_or_syntax_error"
    if done.returncode == 0:
        return "passed"
    summary = re.search(r"^FAILED \((.*)\)\s*$", text, re.M)
    if not summary or not re.fullmatch(r"failures=[1-9][0-9]*", summary.group(1)):
        return "errors_or_unrecognised_summary"
    if "AssertionError" not in text or re.search(r"^ERROR: ", text, re.M):
        return "not_an_assertion_failure"
    return "detected"


def scratch(tmp):
    target = Path(tmp) / "reference"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return target


class Mutants(unittest.TestCase):
    baseline = None

    @classmethod
    def setUpClass(cls):
        import os
        cls.inside = bool(os.environ.get("REFEVAL_STANDALONE_CHILD"))
        if cls.inside:
            return
        with tempfile.TemporaryDirectory() as tmp:
            done, timed_out = run(scratch(tmp))
        cls.first = (done, timed_out)
        ran = re.search(r"^Ran (\d+) tests? in", done.stderr, re.M) if done else None
        cls.baseline = int(ran.group(1)) if ran else None

    def test_the_unmutated_copy_passes_and_ran_many_tests(self):
        if self.inside:
            self.skipTest("inside a child run")
        done, timed_out = self.first
        self.assertFalse(timed_out)
        self.assertEqual(outcome(done, timed_out, 1), "passed", done.stderr[-2000:])
        expected = unittest.defaultTestLoader.loadTestsFromNames(MODULES).countTestCases()
        self.assertEqual(self.baseline, expected, "the child run executed every test of the listed modules")
        self.assertGreater(expected, 60)

    def test_the_outcome_classifier_does_not_count_broken_runs_as_detections(self):
        class Done:
            def __init__(self, returncode, stderr):
                self.returncode, self.stderr = returncode, stderr
        ok = "FAIL: x\nAssertionError: boom\nRan 120 tests in 1s\n\nFAILED (failures=3)\n"
        self.assertEqual(outcome(Done(1, ok), False, 100), "detected")
        self.assertEqual(outcome(None, True, 100), "timeout")
        self.assertEqual(outcome(Done(1, "ImportError: x\nRan 4 tests in 0s\nFAILED (errors=4)\n"), False, 100), "did_not_run_the_tests")
        self.assertEqual(outcome(Done(1, ok.replace("Ran 120", "Ran 130") + "SyntaxError: x\n"), False, 100), "import_or_syntax_error")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (errors=2)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (failures=2, errors=1)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "ERROR: t\nRan 120 tests in 1s\nFAILED (failures=2)\nAssertionError\n"), False, 100), "not_an_assertion_failure")
        self.assertEqual(outcome(Done(0, "Ran 120 tests in 1s\nOK\n"), False, 100), "passed")
        self.assertEqual(outcome(Done(1, "Ran 3 tests in 0s\nFAILED (failures=3)\nAssertionError\n"), False, 100), "did_not_run_the_tests")

    def test_every_mutant_is_caught_by_an_assertion_failure(self):
        if self.inside:
            self.skipTest("inside a child run")
        for name, filename, old, new in MUTANTS:
            with self.subTest(mutant=name):
                with tempfile.TemporaryDirectory() as tmp:
                    target = scratch(tmp)
                    path = target / "refeval" / filename
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual(text.count(old), 1, "the mutation point must be unique")
                    path.write_text(text.replace(old, new), encoding="utf-8")
                    done, timed_out = run(target)
                    self.assertEqual(outcome(done, timed_out, self.baseline), "detected", (done.stderr[-1500:] if done else "timeout"))


if __name__ == "__main__":
    unittest.main()
