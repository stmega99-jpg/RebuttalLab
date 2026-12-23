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
MODULES = ["tests.test_controls", "tests.test_states", "tests.test_render", "tests.test_invariants", "tests.test_audit_regressions",
           "tests.test_audit_round2", "tests.test_audit_round3"]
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
    ("combined change never invalidates", "approval.py",
     'return ("invalidated", changes, "combined_change") if k >= 2 else ("pending", changes, None)', 'return "pending", changes, None'),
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
    ("A-25: the inventory is not bound", "approval.py", 'for prefix in ("inventory:", "policy:"):', 'for prefix in ("policy:",):'),
    ("A-26: an invalidation can be undone", "approval.py",
     'if any(j["approval_id"] == aid and j["outcome"] == "invalidates" for j in ctx.judgements):', "if False:"),
    ("A-27: citations drop out of the document", "approval.py", "        ids |= claim_nodes(claim, ctx)\n    return ids", "        pass\n    return ids"),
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
     'covered = set().union(*(approvals[a].get("judgment_for", []) for a in sound))',
     'covered = set(approvals[sound[0]].get("judgment_for", [])) if sound else set()'),
    ("A-33: true equals 1 in joint conditions", "evaluate.py", "not all(same_json(v, values[0]) for v in values[1:])",
     "any(v != values[0] for v in values[1:])"),
    ("A-33: declared_in uses plain membership", "evaluate.py", "not any(same_json(value, a) for a in allowed)", "value not in allowed"),
    ("A-34: judgement keys inside content are accepted", "schema.py", "if k in vocab.FORBIDDEN_FLAGS:        # a machine key", "if False:        # a machine key"),
    # --- the second audit round A-36 .. A-43
    ("A-36: pseudo ids are not checked against the approval", "evaluate.py", 'if not ap.pseudo_allowed(a, b["id"]):', "if False:"),
    ("A-36: a pseudo id may carry any version", "evaluate.py", 'elif ap.is_pseudo(b["id"]) and b["version"] != ap.PSEUDO_VERSION:', "elif False:"),
    ("A-36: judgements may name any pseudo item", "evaluate.py", 'elif not ap.pseudo_allowed(parent, j["element_id"]):', "elif False:"),
    ("A-36: the inventory or policy of another document is accepted", "approval.py", 'return kind == "document" and rest == subject\n    if prefix == "joint":',
     'return kind == "document"\n    if prefix == "joint":'),
    ("A-37: edges are not bound", "approval.py", 'for eid in sorted(i for i in ids if i.startswith("edge:")):', "for eid in []:"),
    ("A-37: one moved element excuses every edge", "approval.py", 'if ends and all(state_of.get(x) == "covered" for x in ends):', "if moved:"),
    ("A-38: the policy is not part of the document approval", "approval.py", 'for prefix in ("inventory:", "policy:"):', 'for prefix in ("inventory:",):'),
    ("A-38: the policy can be judged away", "approval.py", 'own = {doc, "inventory:" + doc, "policy:" + doc}', 'own = {doc, "inventory:" + doc}'),
    ("A-38: required elements are not in the policy", "canon.py", '"elements_requiring_approval": sorted(e["id"] for e in elements if e.get("requires_approval") is True),',
     '"elements_requiring_approval": [],'),
    ("A-38: the operating mode is not in the policy", "canon.py", 'return digest({"mode": mode,', 'return digest({"mode": "fixed",'),
    ("A-39: a bound row at the current version is never contradictory", "approval.py", 'if item["version"] == element["version"]:', "if False:"),
    ("A-40: a joint approval may lack member rows", "approval.py",
     'if [m for m in ctx.joints[approval["subject"]]["members"] if m in ctx.elements and m not in bound]:', "if False:"),
    ("A-41: a recorded combined-change invalidation is ignored", "approval.py", 'if "invalidated_by_combined_change" in kinds:', "if False:"),
    ("A-41: the record to make an invalidation permanent is not offered", "evaluate.py", 'if rec["invalidation_basis"] == "current_state"]', "if False]"),
    ("A-42: the providers of a judgement are not recorded", "evaluate.py",
     'judgment_providers={n: sorted(a for a in sound if n in approvals[a].get("judgment_for", [])) for n in sorted(needed)},',
     'judgment_providers={n: [] for n in sorted(needed)},'),
    ("A-43: environment names are passed twice on Windows", "../tests/childenv.py", "if key(name) in wanted and key(name) not in seen:", "if key(name) in wanted:"),
    ("A-43: unneeded variables are inherited", "../tests/childenv.py", "if key(name) in wanted and key(name) not in seen:", "if True:"),
    # --- the third audit round A-44 .. A-48
    ("A-44: the claims' needs are not part of the policy", "canon.py", '"claims": sorted(', '"claims": [] and sorted('),
    ("A-44: the claim need is read as always false", "evaluate.py", 'claim_needs = [(cid, frozen["mode"] == "independent" or bool(judgments_needed[cid]), judgments_needed[cid]) for cid in claims]',
     'claim_needs = [(cid, False, set()) for cid in claims]'),
    ("A-45: the minimum format is not part of the policy", "canon.py", 'return digest({"mode": mode, "min_spec_version": min_spec_version,', 'return digest({"mode": mode, "min_spec_version": 0,'),
    ("A-45: the trusted minimum format is not enforced", "evaluate.py", 'if frozen["rules"]["min_spec_version"] < frozen["rules"]["trusted_min_spec_version"]:', "if False:"),
    ("A-46: independent approvals are not bound to the author set", "approval.py",
     'items["authors:" + approval["case_id"]] = ctx.digest["authors:" + approval["case_id"]]', "pass"),
    ("A-46: the author set can be judged away", "approval.py", 'own = own | {"authors:" + approval["case_id"]}', "own = own"),
    ("A-46: author sets are compared case-sensitively", "canon.py", "sorted({a.casefold() for a in authors})", "sorted(set(authors))"),
    ("A-46: authors repeated under another letter case are accepted", "evaluate.py",
     'unique("authors (case folded)", [a.casefold() for a in frozen["authors"]])', "pass"),
    ("A-47: the version registry reports nothing", "evaluate.py", "if len(contents) > 1:", "if False:"),
    ("A-47: approvals are not in the registry", "evaluate.py", 'note(b["id"], b["version"], b["digest"], f"approval {aid}")', "pass"),
    ("A-47: dependency records are not in the registry", "evaluate.py", 'note(d["id"], d["version"], d["digest"], f"dependency of {eid}")', "pass"),
    ("A-47: approvals of other cases are in the registry", "evaluate.py", 'if a["case_id"] == frozen["case_id"]:\n            for b in a["bound"]:', 'if True:\n            for b in a["bound"]:'),
    ("A-47: pseudo ids are in the registry", "evaluate.py", 'if not ap.is_pseudo(b["id"]):', "if True:"),
    ("A-48: the record converter copies the whole entry", "history.py",
     'return {"record_id": record_id, "approval_id": entry["approval_id"], "kind": entry["kind"], "by": by, "at": at}',
     'return {**entry, "record_id": record_id, "by": by, "at": at}'),
    ("A-48: the entry carries a note again", "evaluate.py", 'history = [dict(approval_id=aid, kind="invalidated_by_combined_change")',
     'history = [dict(approval_id=aid, kind="invalidated_by_combined_change", note="x")'),
]


def run(target):
    """(done, timed_out) of the test modules run in the scratch copy."""
    return run_python(["-c", CODE], cwd=target, env=child_env(REFEVAL_STANDALONE_CHILD="1"), timeout=300)


def failing_tests(text):
    """The set of tests (and subtests) that the child run reported as failed or erroneous."""
    return set(re.findall(r"^(?:FAIL|ERROR): (.*)$", text or "", re.M))


def tests_run(text):
    ran = re.search(r"^Ran (\d+) tests? in", text or "", re.M)
    return int(ran.group(1)) if ran else None


def outcome(done, timed_out, baseline_count, baseline_failures=frozenset()):
    """Classify a child run: 'passed', 'detected' (new assertion failures only) or why it cannot count as a detection."""
    if timed_out:
        return "timeout"
    text = done.stderr
    ran = tests_run(text)
    if ran is None or ran < baseline_count:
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
    if not failing_tests(text) - set(baseline_failures):
        return "no_new_failure"                     # everything that failed also fails without the mutation
    return "detected"


def scratch(tmp):
    target = Path(tmp) / "reference"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return target


class Mutants(unittest.TestCase):
    baseline_count = None

    @classmethod
    def setUpClass(cls):
        import os
        cls.inside = bool(os.environ.get("REFEVAL_STANDALONE_CHILD"))
        if cls.inside:
            return
        with tempfile.TemporaryDirectory() as tmp:
            cls.first = run(scratch(tmp))
        done, timed_out = cls.first
        cls.baseline_count = tests_run(done.stderr) if done else None
        cls.baseline_failures = failing_tests(done.stderr) if done else set()
        cls.baseline_state = outcome(done, timed_out, 1)

    def test_the_unmutated_copy_passes_completely_and_ran_every_test(self):
        if self.inside:
            self.skipTest("inside a child run")
        done, timed_out = self.first
        self.assertFalse(timed_out)
        self.assertEqual(self.baseline_state, "passed", "failing without any mutation: %s" % sorted(self.baseline_failures))
        self.assertEqual(self.baseline_failures, set())
        expected = unittest.defaultTestLoader.loadTestsFromNames(MODULES).countTestCases()
        self.assertEqual(self.baseline_count, expected, "the child run executed every test of the listed modules")
        self.assertGreater(expected, 100)

    def test_the_outcome_classifier_does_not_count_broken_runs_as_detections(self):
        class Done:
            def __init__(self, returncode, stderr):
                self.returncode, self.stderr = returncode, stderr
        ok = "FAIL: test_a (m.C.test_a)\nAssertionError: boom\nRan 120 tests in 1s\n\nFAILED (failures=3)\n"
        self.assertEqual(outcome(Done(1, ok), False, 100), "detected")
        self.assertEqual(outcome(None, True, 100), "timeout")
        self.assertEqual(outcome(Done(1, "ImportError: x\nRan 4 tests in 0s\nFAILED (errors=4)\n"), False, 100), "did_not_run_the_tests")
        self.assertEqual(outcome(Done(1, ok.replace("Ran 120", "Ran 130") + "SyntaxError: x\n"), False, 100), "import_or_syntax_error")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (errors=2)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (failures=2, errors=1)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "ERROR: t (m.C.t)\nRan 120 tests in 1s\nFAILED (failures=2)\nAssertionError\n"), False, 100), "not_an_assertion_failure")
        self.assertEqual(outcome(Done(0, "Ran 120 tests in 1s\nOK\n"), False, 100), "passed")
        self.assertEqual(outcome(Done(1, "Ran 3 tests in 0s\nFAILED (failures=3)\nAssertionError\n"), False, 100), "did_not_run_the_tests")

    def test_a_failure_that_also_exists_without_the_mutation_is_not_a_detection(self):
        class Done:
            returncode = 1
            stderr = "FAIL: test_a (m.C.test_a)\nAssertionError: x\nRan 120 tests in 1s\n\nFAILED (failures=1)\n"
        self.assertEqual(outcome(Done, False, 100, baseline_failures={"test_a (m.C.test_a)"}), "no_new_failure")
        self.assertEqual(outcome(Done, False, 100, baseline_failures=set()), "detected")
        self.assertEqual(outcome(Done, False, 100, baseline_failures={"other (m.C.other)"}), "detected")

    def test_a_dirty_baseline_is_reported_by_the_classifier_as_a_baseline_failure_not_a_detection(self):
        """The unmutated copy classified with the same function must say 'passed'; a failing one never says 'detected' for
        a mutant that fails nothing more (see no_new_failure above) and test_every_mutant refuses to run on a dirty baseline."""
        class Dirty:
            returncode = 1
            stderr = "FAIL: t (m.C.t)\nAssertionError\nRan 120 tests in 1s\nFAILED (failures=1)\n"
        self.assertNotEqual(outcome(Dirty, False, 100, baseline_failures={"t (m.C.t)"}), "detected")
        self.assertNotEqual(outcome(Dirty, False, 100), "passed")

    def test_every_mutant_is_caught_by_a_new_assertion_failure(self):
        if self.inside:
            self.skipTest("inside a child run")
        # the mutation results only count when the unmutated copy is completely clean
        self.assertEqual(self.baseline_state, "passed", "the unmutated copy is not clean; no mutation result is official: %s"
                         % sorted(self.baseline_failures))
        self.assertEqual(self.baseline_failures, set())
        results = {}
        for name, filename, old, new in MUTANTS:
            with self.subTest(mutant=name):
                with tempfile.TemporaryDirectory() as tmp:
                    target = scratch(tmp)
                    path = (target / "refeval" / filename).resolve()
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual(text.count(old), 1, "the mutation point must be unique")
                    path.write_text(text.replace(old, new), encoding="utf-8")
                    done, timed_out = run(target)
                    state = outcome(done, timed_out, self.baseline_count, self.baseline_failures)
                    results[name] = state
                    self.assertEqual(state, "detected", (done.stderr[-1500:] if done else "timeout"))
        self.assertEqual(sum(1 for v in results.values() if v == "detected"), len(MUTANTS))


if __name__ == "__main__":
    unittest.main()
