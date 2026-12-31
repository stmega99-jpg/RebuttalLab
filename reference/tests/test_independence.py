"""Independence of the reference evaluator: static import check, stand-alone run, no clock/network/file access,
and a best-effort check that no product function was copied."""
import ast
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from .childenv import child_env, run_python

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "refeval"
TESTS = ROOT / "tests"

# names of the product's top-level modules (explicit list, so the check works where the product is absent)
PRODUCT_MODULES = frozenset({
    "assertion", "attestation", "builder", "claims", "confirmation_gates", "execution_record", "ledger", "manuscript",
    "metadata_check", "netguard", "privacy", "request_status", "results", "review", "scholar", "stats_check", "study",
    "verdict", "wildchat", "lab", "cluster_audit", "build_release", "test_builder", "test_attestation"})
# the package itself must have no clock, network, randomness, file or process access
FORBIDDEN_IN_PACKAGE = frozenset({
    "socket", "ssl", "urllib", "http", "ftplib", "smtplib", "xmlrpc", "subprocess", "time", "datetime", "random", "secrets",
    "uuid", "os", "pathlib", "shutil", "tempfile", "importlib", "ctypes", "multiprocessing", "threading", "asyncio",
    "sqlite3", "pickle", "glob", "io", "sys", "platform", "getpass", "signal", "zoneinfo", "calendar"})
DYNAMIC_CALLS = frozenset({"__import__", "eval", "exec", "compile", "open", "input", "globals", "locals", "vars", "getattr", "setattr"})


def python_files(directory):
    return sorted(p for p in directory.rglob("*.py") if "__pycache__" not in p.parts)


def imports(path):
    """[(top-level module, level, lineno)] of every import statement in the file."""
    out = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        if isinstance(node, ast.Import):
            out += [(a.name.split(".")[0], 0, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            out.append(((node.module or "").split(".")[0], node.level, node.lineno))
    return out


class StaticImports(unittest.TestCase):
    def test_there_are_files_to_check(self):
        self.assertGreaterEqual(len(python_files(PACKAGE)), 8)
        self.assertGreaterEqual(len(python_files(TESTS)), 8)

    def test_only_the_standard_library_and_the_package_itself_are_imported(self):
        allowed = set(sys.stdlib_module_names) | {"refeval", "tests"}
        for path in python_files(ROOT):
            for module, level, line in imports(path):
                with self.subTest(file=path.relative_to(ROOT).as_posix(), line=line):
                    if level:
                        continue                                  # relative import inside the same directory tree
                    self.assertIn(module, allowed)

    def test_no_product_module_is_imported(self):
        for path in python_files(ROOT):
            for module, level, line in imports(path):
                with self.subTest(file=path.relative_to(ROOT).as_posix(), line=line):
                    self.assertNotIn(module, PRODUCT_MODULES)

    def test_the_package_has_no_clock_network_randomness_or_file_access(self):
        for path in python_files(PACKAGE):
            for module, level, line in imports(path):
                with self.subTest(file=path.relative_to(ROOT).as_posix(), line=line):
                    self.assertNotIn(module, FORBIDDEN_IN_PACKAGE)

    def test_the_package_has_no_dynamic_code_or_file_calls(self):
        for path in python_files(PACKAGE):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    with self.subTest(file=path.name, line=node.lineno):
                        self.assertNotIn(node.func.id, DYNAMIC_CALLS)

    def test_the_checker_itself_detects_a_forbidden_import(self):
        """The static check is not vacuous: a product import in a scratch file is found."""
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp) / "bad.py"
            scratch.write_text("import builder\nfrom review import check\nimport json\nimport requests\n", encoding="utf-8")
            found = {m for m, _l, _n in imports(scratch)}
            self.assertEqual(found & PRODUCT_MODULES, {"builder", "review"})
            self.assertEqual(found - set(sys.stdlib_module_names) - {"builder", "review"}, {"requests"})


class NoCopiedFunctions(unittest.TestCase):
    """Best effort: a function body of the reference that is identical (as an AST) to a product function is a copy.
    Renamed or restructured copies are not detected; the check is a floor, not a proof."""

    MIN_NODES = 40

    @staticmethod
    def functions(path):
        out = {}
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            return out
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = list(node.body)
                if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
                    body = body[1:]                                  # ignore the docstring
                size = sum(1 for part in body for _ in ast.walk(part))
                if size >= NoCopiedFunctions.MIN_NODES:
                    out[f"{path.name}:{node.name}"] = "".join(ast.dump(part, annotate_fields=False) for part in body)
        return out

    def test_no_identical_function_body(self):
        product = ROOT.parent
        files = [p for p in product.glob("*.py")]
        if not files:
            self.skipTest("the product is not present next to reference/ (stand-alone copy): not checked")
        theirs = {}
        for path in files:
            for name, dump in self.functions(path).items():
                theirs.setdefault(dump, name)
        mine = {}
        for path in python_files(PACKAGE):
            mine.update(self.functions(path))
        self.assertGreater(len(mine), 3, "the check looked at too few functions to mean anything")
        copied = {name: theirs[dump] for name, dump in mine.items() if dump in theirs}
        self.assertEqual(copied, {})

    def test_the_detector_finds_a_copy(self):
        body = "def f(x):\n" + "".join(f"    x = x + {i}\n" for i in range(30)) + "    return x\n"
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.py", Path(tmp) / "b.py"
            a.write_text(body, encoding="utf-8")
            b.write_text('"""doc"""\n' + body.replace("def f(x):\n", 'def g(x):\n    """different docstring"""\n', 1), encoding="utf-8")
            self.assertEqual(set(self.functions(a).values()), set(self.functions(b).values()))


class StandAlone(unittest.TestCase):
    def test_the_whole_suite_passes_in_a_copy_without_the_product(self):
        if os.environ.get("REFEVAL_STANDALONE_CHILD"):
            self.skipTest("this is the stand-alone run itself")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "reference"
            shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["reference"], "nothing but the copy exists")
            env = child_env(REFEVAL_STANDALONE_CHILD="1")
            done, timed_out = run_python(["-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=target, env=env, timeout=1500)   # the whole suite in the copy takes about 10 minutes (12th audit: 600 s was no longer enough)
            self.assertFalse(timed_out, "the stand-alone run timed out")
            self.assertEqual(done.returncode, 0, done.stderr[-3000:])
            self.assertRegex(done.stderr, r"Ran [1-9][0-9]* tests")
            self.assertIn("OK", done.stderr)

    def test_evaluation_does_not_depend_on_the_working_directory_or_environment(self):
        code = ("import json,sys; sys.path.insert(0, %r); from tests.fixtures import ready_case; from refeval import evaluate; "
                "r = evaluate(ready_case('independent').finish()); print(r['submission'], r['input_digest'])" % str(ROOT))
        outputs = set()
        for cwd, env in ((ROOT, {}), (tempfile.gettempdir(), {"TZ": "Asia/Tokyo", "LANG": "ja_JP.UTF-8", "PYTHONHASHSEED": "7"}),
                         (tempfile.gettempdir(), {"TZ": "America/New_York", "PYTHONHASHSEED": "123"})):
            done, timed_out = run_python(["-c", code], cwd=cwd, env=child_env(**env), timeout=120, isolated=False)
            self.assertFalse(timed_out)
            self.assertEqual(done.returncode, 0, done.stderr)
            outputs.add(done.stdout)
        self.assertEqual(len(outputs), 1)
        self.assertTrue(outputs.pop().startswith("ready "))


if __name__ == "__main__":
    unittest.main()
