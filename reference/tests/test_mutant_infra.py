"""Unit tests of the mutant-run infrastructure: classifier, time-out setting, progress/resume log. No real mutant is started."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from . import mutantlog
from .test_mutants import MUTANTS, outcome


class Done:
    def __init__(self, returncode, stderr):
        self.returncode, self.stderr = returncode, stderr


GOOD = "FAIL: test_a (m.C.test_a)\nAssertionError: boom\nRan 120 tests in 1s\n\nFAILED (failures=3)\n"


class Classifier(unittest.TestCase):
    def test_a_timeout_is_never_a_detection(self):
        self.assertEqual(outcome(None, True, 100), "timeout")
        self.assertEqual(outcome(Done(1, GOOD), True, 100), "timeout")

    def test_detection_needs_baseline_count_a_new_assertion_failure_and_a_clean_summary(self):
        self.assertEqual(outcome(Done(1, GOOD), False, 100), "detected")
        self.assertEqual(outcome(Done(1, GOOD), False, 121), "did_not_run_the_tests")      # fewer tests than the baseline
        self.assertEqual(outcome(Done(1, GOOD), False, 100, {"test_a (m.C.test_a)"}), "no_new_failure")
        self.assertEqual(outcome(Done(1, GOOD.replace("AssertionError", "Boom")), False, 100), "not_an_assertion_failure")
        self.assertEqual(outcome(Done(0, "Ran 120 tests in 1s\nOK\n"), False, 100), "passed")


class TimeoutSetting(unittest.TestCase):
    def test_default_is_at_least_900_seconds(self):
        self.assertGreaterEqual(mutantlog.DEFAULT_TIMEOUT, 900)
        self.assertEqual(mutantlog.mutant_timeout({}), mutantlog.DEFAULT_TIMEOUT)
        self.assertEqual(mutantlog.mutant_timeout({mutantlog.TIMEOUT_ENV: ""}), mutantlog.DEFAULT_TIMEOUT)

    def test_a_valid_value_is_used(self):
        self.assertEqual(mutantlog.mutant_timeout({mutantlog.TIMEOUT_ENV: "1800"}), 1800.0)
        self.assertEqual(mutantlog.mutant_timeout({mutantlog.TIMEOUT_ENV: " 2.5 "}), 2.5)

    def test_invalid_or_non_positive_values_are_an_error(self):
        for bad in ("abc", "0", "-5", "nan", "inf", "-inf", "1e999"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                mutantlog.mutant_timeout({mutantlog.TIMEOUT_ENV: bad})

    def test_the_child_runners_use_the_setting(self):
        from . import test_mutants as tm
        seen = []
        original = tm.run_python
        tm.run_python = lambda args, cwd, env, timeout, isolated=True: seen.append(timeout) or (None, True)
        old = os.environ.get(mutantlog.TIMEOUT_ENV)
        os.environ[mutantlog.TIMEOUT_ENV] = "1234"
        try:
            tm.run("x")
            tm.run_frozen("x", "y")
        finally:
            tm.run_python = original
            if old is None:
                del os.environ[mutantlog.TIMEOUT_ENV]
            else:
                os.environ[mutantlog.TIMEOUT_ENV] = old
        self.assertEqual(seen, [1234.0, 1234.0])


IDENT = {"git_sha": "a" * 40, "tree_digest": "t1", "tests_digest": "s1", "table_digest": "m1", "baseline_count": 100}


class Log(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "log.jsonl")

    def write(self, ident, name, outcome_):
        mutantlog.append_record(self.path, mutantlog.make_record(ident, name, outcome_, 1.5))

    def test_a_record_round_trips_with_its_fields(self):
        self.write(IDENT, "m", "detected")
        (rec,) = mutantlog.read_records(self.path)
        for key in ("git_sha", "tree_digest", "tests_digest", "table_digest", "baseline_count", "mutant", "outcome", "elapsed", "timestamp"):
            self.assertIn(key, rec)
        self.assertEqual((rec["mutant"], rec["outcome"], rec["elapsed"]), ("m", "detected", 1.5))

    def test_only_detected_records_of_the_same_identity_are_reused(self):
        for name, state in (("a", "detected"), ("b", "timeout"), ("c", "passed"), ("d", "no_new_failure")):
            self.write(IDENT, name, state)
        self.assertEqual(mutantlog.completed(mutantlog.read_records(self.path), IDENT), {"a"})

    def test_a_later_non_detected_record_withdraws_an_earlier_detection(self):
        self.write(IDENT, "a", "detected")
        self.write(IDENT, "a", "timeout")
        self.assertEqual(mutantlog.completed(mutantlog.read_records(self.path), IDENT), set())

    def test_any_difference_of_identity_means_no_reuse(self):
        self.write(IDENT, "a", "detected")
        records = mutantlog.read_records(self.path)
        for key, other in (("git_sha", "b" * 40), ("git_sha", None), ("tree_digest", "t2"), ("tests_digest", "s2"),
                           ("table_digest", "m2"), ("baseline_count", 101), ("baseline_count", None)):
            with self.subTest(key=key, other=other):
                self.assertEqual(mutantlog.completed(records, dict(IDENT, **{key: other})), set())

    def test_a_missing_baseline_count_never_matches(self):
        ident = dict(IDENT, baseline_count=None)
        self.write(ident, "a", "detected")
        self.assertEqual(mutantlog.completed(mutantlog.read_records(self.path), ident), set())

    def test_damaged_lines_and_other_schemas_are_ignored(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("not json\n\n[1]\n" + json.dumps({"schema": "other", "mutant": "x"}) + "\n")
        self.assertEqual(mutantlog.read_records(self.path), [])
        self.assertEqual(mutantlog.read_records(self.path + ".missing"), [])

    def test_a_file_of_another_version_is_kept_and_new_records_are_appended(self):
        self.write(dict(IDENT, tree_digest="old"), "a", "detected")
        before = Path(self.path).read_text(encoding="utf-8")
        mutants = [("a", "f.py", "x", "y")]
        out = io.StringIO()
        ran = []
        results = mutantlog.run_all(mutants, lambda m: ran.append(m[0]) or (m[0], "detected", ""), IDENT, self.path, out=out)
        self.assertEqual(ran, ["a"])                     # the old-version record did not count
        self.assertEqual(results, [("a", "detected", "")])
        after = Path(self.path).read_text(encoding="utf-8")
        self.assertTrue(after.startswith(before))
        recs = mutantlog.read_records(self.path)
        self.assertEqual([r["tree_digest"] for r in recs], ["old", "t1"])

    def test_resume_skips_detected_and_reruns_everything_else(self):
        mutants = [(n, "f.py", "x", "y") for n in "abc"]
        self.write(IDENT, "a", "detected")
        self.write(IDENT, "b", "timeout")
        ran = []
        out = io.StringIO()
        results = mutantlog.run_all(mutants, lambda m: ran.append(m[0]) or (m[0], "detected", ""), IDENT, self.path, out=out)
        self.assertEqual(ran, ["b", "c"])
        self.assertEqual([r[:2] for r in results], [("a", "detected"), ("b", "detected"), ("c", "detected")])
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(all("/3]" in line for line in lines))
        self.assertTrue(any("[reused]" in line for line in lines))

    def test_without_a_log_path_nothing_is_written_or_reused(self):
        ran = []
        mutantlog.run_all([("a", "f", "x", "y")], lambda m: ran.append(1) or (m[0], "timeout", ""), IDENT, None, out=io.StringIO())
        self.assertEqual(ran, [1])
        self.assertFalse(os.path.exists(self.path))

    def test_a_timeout_result_is_logged_as_timeout_and_returned_unchanged(self):
        results = mutantlog.run_all([("a", "f", "x", "y")], lambda m: (m[0], "timeout", "timeout"), IDENT, self.path, out=io.StringIO())
        self.assertEqual(results[0][1], "timeout")
        self.assertEqual(mutantlog.read_records(self.path)[0]["outcome"], "timeout")

    # ---- A-164: unobtainable SHA, incomplete records, newer failures
    def raw(self, *records):
        with open(self.path, "a", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec) + "\n")

    def rec(self, ident=IDENT, name="a", state="detected", **change):
        rec = mutantlog.make_record(ident, name, state, 1.0)
        for key, value in change.items():
            if value is KeyError:
                del rec[key]
            else:
                rec[key] = value
        return rec

    def done(self, ident=IDENT):
        return mutantlog.completed(mutantlog.read_records(self.path), ident)

    def test_a_sha_that_cannot_be_obtained_never_allows_reuse(self):
        none_ident = dict(IDENT, git_sha=None)
        self.raw(self.rec(none_ident), self.rec(IDENT, git_sha=KeyError), self.rec(IDENT, "b", git_sha=""))
        self.assertEqual(self.done(none_ident), set())          # current None, log None
        self.assertEqual(self.done(dict(IDENT, git_sha="")), set())
        self.assertEqual(self.done(IDENT), set())               # the records without a usable SHA do not match a real one either

    def test_a_current_sha_none_with_a_log_record_lacking_the_sha_is_not_reused(self):
        self.raw(self.rec(IDENT, git_sha=KeyError))
        self.assertEqual(self.done(dict(IDENT, git_sha=None)), set())

    def test_every_missing_field_or_wrong_type_or_unknown_outcome_is_invalid_and_does_not_stop_the_resume(self):
        bad = [dict(outcome=KeyError), dict(outcome=None), dict(outcome=5), dict(outcome="bogus"), dict(outcome=["detected"]),
               dict(tree_digest=KeyError), dict(tests_digest=None), dict(table_digest=3), dict(baseline_count=KeyError),
               dict(baseline_count="100"), dict(baseline_count=True), dict(baseline_count=100.0 + 0.5), dict(git_sha=7), dict(mutant=3)]
        for change in bad:
            with self.subTest(change=change):
                self.raw(self.rec(name="x", **change), self.rec(name="ok"))
                self.assertEqual(self.done(), {"ok"})
                Path(self.path).write_text("", encoding="utf-8")

    def test_an_incomplete_record_in_a_resume_run_does_not_raise_and_the_mutant_is_run(self):
        self.raw(self.rec(name="a", outcome=KeyError), self.rec(name="b"))
        ran = []
        mutants = [(n, "f.py", "x", "y") for n in "ab"]
        results = mutantlog.run_all(mutants, lambda m: ran.append(m[0]) or (m[0], "detected", ""), IDENT, self.path, out=io.StringIO())
        self.assertEqual(ran, ["a"])
        self.assertEqual([r[:2] for r in results], [("a", "detected"), ("b", "detected")])

    def test_a_newer_failure_or_timeout_outranks_an_earlier_detection_and_a_newer_detection_outranks_a_failure(self):
        for state in ("timeout", "passed", "no_new_failure", "did_not_run_the_tests", "import_or_syntax_error"):
            with self.subTest(state=state):
                Path(self.path).write_text("", encoding="utf-8")
                self.raw(self.rec(state="detected"), self.rec(state=state))
                self.assertEqual(self.done(), set())
        Path(self.path).write_text("", encoding="utf-8")
        self.raw(self.rec(state="timeout"), self.rec(state="detected"))
        self.assertEqual(self.done(), {"a"})

    def test_a_complete_matching_detected_record_is_still_reused(self):
        self.raw(self.rec())
        self.assertEqual(self.done(), {"a"})

    # ---- A-169c: appending after damage, deep nesting, elapsed/timestamp
    def test_appending_after_a_log_without_a_final_newline_does_not_merge_records(self):
        first = json.dumps(self.rec(name="old"))
        Path(self.path).write_text(first, encoding="utf-8")                  # complete record, no trailing newline
        self.write(IDENT, "new", "detected")
        self.assertEqual(self.done(), {"old", "new"})
        self.assertTrue(Path(self.path).read_text(encoding="utf-8").startswith(first + "\n"))

    def test_appending_after_a_truncated_last_line_keeps_the_new_record_and_the_old_bytes(self):
        before = json.dumps(self.rec(name="old")) + "\n" + json.dumps(self.rec(name="cut"))[:40]
        Path(self.path).write_bytes(before.encode("utf-8"))
        self.write(IDENT, "new", "detected")
        raw = Path(self.path).read_bytes()
        self.assertTrue(raw.startswith(before.encode("utf-8")))              # nothing rewritten or truncated
        self.assertEqual(self.done(), {"old", "new"})

    def test_appending_to_a_log_with_a_final_newline_or_to_a_new_file_adds_no_blank_line(self):
        self.write(IDENT, "a", "detected")
        self.write(IDENT, "b", "detected")
        text = Path(self.path).read_text(encoding="utf-8")
        self.assertEqual(len(text.splitlines()), 2)
        self.assertNotIn("\n\n", text)

    def test_a_deeply_nested_broken_line_does_not_stop_the_resume(self):
        deep = "[" * 200000
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(deep + "\n" + '{"a":' * 100000 + "\n" + json.dumps(self.rec(name="ok")) + "\n")
        self.assertEqual(self.done(), {"ok"})

    def test_a_record_without_or_with_a_wrong_elapsed_or_timestamp_is_not_reused(self):
        bad = [dict(elapsed=KeyError), dict(elapsed=None), dict(elapsed="1.0"), dict(elapsed=True), dict(elapsed=-1.0),
               dict(elapsed=float("nan")), dict(elapsed=float("inf")), dict(elapsed=[1]),
               dict(timestamp=KeyError), dict(timestamp=None), dict(timestamp=5), dict(timestamp=""), dict(timestamp="  ")]
        for change in bad:
            with self.subTest(change=change):
                Path(self.path).write_text("", encoding="utf-8")
                self.raw(self.rec(**change))
                self.assertFalse(mutantlog.valid_record(mutantlog.read_records(self.path)[0]))
                self.assertEqual(self.done(), set())
        Path(self.path).write_text("", encoding="utf-8")
        self.raw(self.rec(elapsed=0), self.rec(name="b", elapsed=2))          # zero and integers are fine
        self.assertEqual(self.done(), {"a", "b"})

    def test_a_huge_or_non_finite_number_in_a_record_is_unusable_and_does_not_stop_the_resume(self):
        for change in (dict(elapsed=10**400), dict(elapsed=-10**400), dict(elapsed=10**309), dict(elapsed=True),
                       dict(elapsed=float("-inf")), dict(timestamp=10**400)):
            with self.subTest(change=change):
                Path(self.path).write_text("", encoding="utf-8")
                self.raw(self.rec(**change), self.rec(name="next"))
                self.assertEqual(self.done(), {"next"})
        huge = json.dumps(self.rec()).replace('"elapsed": 1.0', '"elapsed": 1' + "0" * 400)      # a literal written by another tool
        self.assertIn("0" * 400, huge)
        Path(self.path).write_text(huge + "\n" + '{"elapsed": 1e999, "mutant": "x"}\n' + json.dumps(self.rec(name="next")) + "\n",
                                   encoding="utf-8")
        self.assertEqual(self.done(), {"next"})
        self.assertFalse(mutantlog.valid_record(dict(self.rec(), elapsed=10**400)))      # direct call never raises

    def test_a_timeout_or_failure_is_never_counted_as_detected_even_when_incomplete_records_surround_it(self):
        self.raw(self.rec(state="detected"), self.rec(state="timeout"), self.rec(state="detected", elapsed=KeyError))
        self.assertEqual(self.done(), set())     # the incomplete newer detection does not restore the old one


class Digests(unittest.TestCase):
    def test_table_digest_follows_names_and_definitions(self):
        base = [("n", "f.py", "a", "b")]
        self.assertEqual(mutantlog.table_digest(base), mutantlog.table_digest(list(base)))
        for changed in ([("n2", "f.py", "a", "b")], [("n", "f.py", "a", "c")], [("n", "g.py", "a", "b")], base + base):
            self.assertNotEqual(mutantlog.table_digest(base), mutantlog.table_digest(changed))

    def test_tree_digest_follows_file_contents_and_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "refeval"
            sub.mkdir()
            (sub / "a.py").write_text("x = 1\n", encoding="utf-8")
            d1 = mutantlog.tree_digest(tmp, "refeval")
            (sub / "a.py").write_text("x = 2\n", encoding="utf-8")
            d2 = mutantlog.tree_digest(tmp, "refeval")
            (sub / "b.py").write_text("", encoding="utf-8")
            d3 = mutantlog.tree_digest(tmp, "refeval")
            self.assertEqual(len({d1, d2, d3}), 3)
            self.assertEqual(mutantlog.tree_digest(tmp, "refeval"), d3)

    def test_a_changed_data_file_changes_the_digest_and_prevents_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "tests" / "legacy"
            sub.mkdir(parents=True)
            (Path(tmp) / "tests" / "a.py").write_text("x = 1\n", encoding="utf-8")
            data = sub / "base.json"
            data.write_text('{"n": 1}', encoding="utf-8")
            d1 = mutantlog.tree_digest(tmp, "tests")
            data.write_text('{"n": 2}', encoding="utf-8")
            d2 = mutantlog.tree_digest(tmp, "tests")
            self.assertNotEqual(d1, d2)
            (Path(tmp) / "tests" / "other.txt").write_text("new", encoding="utf-8")
            self.assertNotEqual(mutantlog.tree_digest(tmp, "tests"), d2)
            old, new = dict(IDENT, tests_digest=d1), dict(IDENT, tests_digest=d2)
            rec = mutantlog.make_record(old, "m", "detected", 1.0)
            self.assertEqual(mutantlog.completed([rec], old), {"m"})
            self.assertEqual(mutantlog.completed([rec], new), set())

    def test_caches_do_not_change_the_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "tests"
            sub.mkdir()
            (sub / "a.py").write_text("x = 1\n", encoding="utf-8")
            d1 = mutantlog.tree_digest(tmp, "tests")
            (sub / "__pycache__").mkdir()
            (sub / "__pycache__" / "a.cpython-311.pyc").write_bytes(b"\0\1")
            (sub / "__pycache__" / "data.json").write_text("{}", encoding="utf-8")
            (sub / "stray.pyc").write_bytes(b"\2")
            self.assertEqual(mutantlog.tree_digest(tmp, "tests"), d1)

    def test_identity_of_the_real_tree_has_every_field_without_running_mutants(self):
        ident = mutantlog.identity(Path(__file__).resolve().parent.parent, MUTANTS, 7)
        self.assertEqual(set(ident), set(IDENT))
        self.assertEqual(ident["baseline_count"], 7)


if __name__ == "__main__":
    unittest.main()
