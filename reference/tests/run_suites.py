"""Runs the legacy (refeval-input/1) suite and the v2 suite apart and prints their counts separately.

usage (from reference/): python -B -m tests.run_suites [--only legacy|v2] [--exclude MODULE_SUBSTRING ...]
Counts: tests run, passed, failures, errors, skipped, expected failures, unexpected successes.
"""
import json
import sys
import unittest


def run(suite):
    result = unittest.TextTestRunner(stream=open("/dev/null", "w") if sys.platform != "win32" else sys.stderr, verbosity=0).run(suite)
    failed = len(result.failures) + len(result.errors) + len(result.unexpectedSuccesses)
    out = dict(run=result.testsRun, passed=result.testsRun - failed - len(result.skipped) - len(result.expectedFailures),
               failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
               expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
    for kind, items in (("FAIL", result.failures), ("ERROR", result.errors)):
        for test, text in items:
            print(kind, test, text.splitlines()[-1] if text else "", file=sys.stderr)
    return out


def flatten(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flatten(t)
        else:
            yield t


def main(argv):
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    exclude = [argv[i + 1] for i, a in enumerate(argv) if a == "--exclude"]
    tests = list(flatten(unittest.defaultTestLoader.discover("tests", top_level_dir=".")))
    groups = {"legacy": [], "v2": []}
    for t in tests:
        module = type(t).__module__
        if any(x in module for x in exclude):
            continue
        groups["legacy" if ".legacy." in module else "v2"].append(t)
    report = {}
    for name, items in groups.items():
        if only in (None, name):
            report[name] = run(unittest.TestSuite(items))
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if all(r["failures"] + r["errors"] + r["unexpected_successes"] == 0 for r in report.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
