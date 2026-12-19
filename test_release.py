"""r3 (P0): the release is built from the file list, and the tests run with the network guard.

Synthetic folders only; no network."""
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import build_release as br
import run_tests

HERE = Path(__file__).resolve().parent


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp/"tree"
        (self.root/"example").mkdir(parents=True)
        (self.root/"a.py").write_text("print('a')\n")
        (self.root/"example"/"b.json").write_text("{}\n")
        (self.root/br.LIST).write_text("# release files\na.py\nexample/b.json\n" + br.LIST + "\n")

    def build(self, name="out.zip"):
        return br.build(self.tmp/name, root=self.root)

    def test_clean_folder_builds_and_checks(self):
        result = self.build()
        self.assertEqual(result["files"], 3)
        self.assertEqual(br.check(self.tmp/"out.zip", root=self.root)["problems"], [])
        with zipfile.ZipFile(self.tmp/"out.zip") as z:
            self.assertEqual(z.namelist(), [br.TOP + "/a.py", br.TOP + "/example/b.json", br.TOP + "/" + br.LIST])

    def test_same_files_give_the_same_bytes(self):
        first = self.build("one.zip")
        os.utime(self.root/"a.py", (1, 1))
        second = self.build("two.zip")
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual((self.tmp/"one.zip").read_bytes(), (self.tmp/"two.zip").read_bytes())

    def test_bytecode_unlisted_and_missing_files_refuse_and_write_nothing(self):
        cases = [("bytecode_folder:__pycache__", lambda: (self.root/"__pycache__").mkdir()),
                 ("bytecode_file:example/c.pyc", lambda: (self.root/"example"/"c.pyc").write_bytes(b"x")),
                 ("unlisted:notes.txt", lambda: (self.root/"notes.txt").write_text("x")),
                 ("missing:a.py", lambda: (self.root/"a.py").unlink())]
        for code, damage in cases:
            with self.subTest(code=code):
                self.setUp()
                damage()
                with self.assertRaisesRegex(br.Refused, code):
                    self.build()
                self.assertEqual(list(self.tmp.glob("*.zip*")), [])

    def test_bad_list_entries_refuse(self):
        for entry in ("../x", "/etc/x", "a\\b", "a.py\na.py"):
            with self.subTest(entry=entry):
                (self.root/br.LIST).write_text(entry + "\n")
                with self.assertRaises(br.Refused):
                    br.listed(self.root)

    def test_existing_output_is_not_replaced(self):
        (self.tmp/"out.zip").write_bytes(b"old")
        with self.assertRaisesRegex(br.Refused, "output_exists"):
            self.build()
        self.assertEqual((self.tmp/"out.zip").read_bytes(), b"old")

    def test_check_finds_extra_and_bytecode_entries(self):
        self.build()
        shutil.copy(self.tmp/"out.zip", self.tmp/"bad.zip")
        with zipfile.ZipFile(self.tmp/"bad.zip", "a") as z:
            z.writestr(br.TOP + "/__pycache__/a.cpython-313.pyc", b"x")
            z.writestr(br.TOP + "/extra.txt", b"x")
        self.assertEqual(br.check(self.tmp/"bad.zip", root=self.root)["problems"],
                         ["bytecode:__pycache__/a.cpython-313.pyc", "unlisted:extra.txt"])

    def test_this_repository_list_names_every_release_file(self):
        """The list itself names the guard, the runner and the build script, and no bytecode."""
        names = br.listed(HERE)
        for name in ("build_release.py", "run_tests.py", "netguard/sitecustomize.py", br.LIST, "test_r3.py"):
            self.assertIn(name, names)
        self.assertFalse([n for n in names if n.endswith(br.NEVER_SUFFIX) or "__pycache__" in n])
        missing = [n for n in names if not (HERE/n).is_file()]
        self.assertEqual(missing, [])


class Guard(unittest.TestCase):
    def test_guard_blocks_connections_and_lookups(self):
        code = ("import socket\n"
                "for call in (lambda: socket.create_connection(('127.0.0.1', 9), 1),\n"
                "             lambda: socket.getaddrinfo('example.invalid', 443),\n"
                "             lambda: socket.socket().connect(('127.0.0.1', 9))):\n"
                "    try:\n"
                "        call()\n"
                "    except OSError as e:\n"
                "        assert str(e) == 'network disabled', e\n"
                "    else:\n"
                "        raise SystemExit('reached the network')\n"
                "print('guarded')\n")
        out = subprocess.run([sys.executable, "-B", "-c", code], cwd=HERE, env=run_tests.environment(),
                             capture_output=True, text=True, timeout=60)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "guarded"), out.stderr)

    def test_runner_environment(self):
        env = run_tests.environment({})
        self.assertEqual(Path(env["PYTHONPATH"]), HERE/"netguard")
        self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")
        self.assertEqual(env["HTTPS_PROXY"], run_tests.CLOSED)
        self.assertEqual(env["NO_PROXY"], "")


if __name__ == "__main__":
    unittest.main()
