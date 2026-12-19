"""r1: Windows compatibility found by the re-audit. These tests run on any system and simulate the
Windows behaviour; they are not a substitute for a run on Windows, which has not been done.

1. The NUL device reports isatty() on Windows, so the signing command waited for the keyboard.
2. A SQLite connection left open after an error keeps the file locked on Windows, so deleting
   the case folder failed. Every connection opened during the budget checks must be closed.
3. File lists compared with "folder/file" strings must not depend on the path separator.
"""
import gc
import shutil
import sqlite3
import sys
import types
import unittest
import warnings
from pathlib import Path, PureWindowsPath
from unittest import mock

import attestation as att
import scholar
import test_v22_p1b as p1b


class FakeStdin:
    def __init__(self, tty):
        self.tty = tty

    def isatty(self):
        return self.tty

    def fileno(self):
        return 0


def fake_windows(console):
    """msvcrt and ctypes.windll as Windows would answer for a console (True) or NUL (False)."""
    msvcrt = types.SimpleNamespace(get_osfhandle=lambda fd: 1234)
    kernel32 = types.SimpleNamespace(GetConsoleMode=lambda handle, mode: 1 if console else 0)
    import ctypes
    return mock.patch.dict(sys.modules, {"msvcrt": msvcrt}), \
        mock.patch.object(ctypes, "windll", types.SimpleNamespace(kernel32=kernel32), create=True)


class Terminal(unittest.TestCase):
    def test_nul_on_windows_is_not_a_terminal(self):
        modules, windll = fake_windows(console=False)
        with modules, windll:
            self.assertFalse(att._interactive(FakeStdin(True), "nt"))

    def test_console_on_windows_is_a_terminal(self):
        modules, windll = fake_windows(console=True)
        with modules, windll:
            self.assertTrue(att._interactive(FakeStdin(True), "nt"))

    def test_no_terminal_is_refused_before_any_prompt(self):
        with mock.patch.object(att, "_interactive", return_value=False), \
                mock.patch("getpass.getpass", side_effect=AssertionError("prompted")):
            with self.assertRaisesRegex(Exception, "interactive_terminal_required"):
                att._password()

    def test_posix_terminal_unchanged(self):
        self.assertTrue(att._interactive(FakeStdin(True), "posix"))
        self.assertFalse(att._interactive(FakeStdin(False), "posix"))


class OpenConnections(unittest.TestCase):
    """Track every SQLite connection the budget code opens and require it closed afterwards.
    The fixture is the I-19 budget fixture (network stubbed and the transport closed)."""

    post = p1b.Budget.post
    fetch = p1b.Budget.fetch

    def setUp(self):
        p1b.Budget.setUp(self)
        self.opened = []
        real = sqlite3.connect

        def tracked(*args, **kw):
            db = real(*args, **kw)
            self.opened.append(db)
            return db
        self.enterContext(mock.patch.object(sqlite3, "connect", tracked))

    def assert_all_closed(self):
        still_open = []
        for db in self.opened:
            try:
                db.execute("SELECT 1")
                still_open.append(db)
            except sqlite3.ProgrammingError:
                pass  # closed
        self.assertEqual(still_open, [])

    def test_refused_requests_close_their_connections(self):
        self.fetch(1, 1, credits=1)
        with self.assertRaisesRegex(scholar.Problem, "budget_change_needs_approval"):
            self.fetch(2, 2, credits=1)
        with self.assertRaisesRegex(scholar.Problem, "budget_change_needs_approval"):
            scholar.approve_budget(self.case, 2, "0" * 16, self.registry)
        self.assertTrue(self.opened)
        self.assert_all_closed()

    def test_inconsistent_history_closes_its_connections(self):
        # Mirrors the I-19 test that restores an old ledger and then deletes it; on Windows the
        # deletion fails while a connection to the file is still open.
        self.fetch(1, 3, credits=1)
        folder = self.case/"scholar"
        shutil.copy(folder/scholar.BUDGET_FILE, self.root/"old.sqlite3")
        self.fetch(2, 3, credits=1)
        shutil.copy(self.root/"old.sqlite3", folder/scholar.BUDGET_FILE)
        with self.assertRaisesRegex(scholar.Problem, "budget_history_inconsistent"):
            self.fetch(3, 3, credits=1)
        self.assert_all_closed()
        (folder/scholar.BUDGET_FILE).unlink()

    def test_failed_post_closes_its_connections(self):
        with self.assertRaises(OSError):
            self.fetch(1, 1, fail=True)
        self.assert_all_closed()



class NoUnclosedWarning(unittest.TestCase):
    """Without references held by a tracker, a leaked connection shows as a ResourceWarning."""

    post = p1b.Budget.post
    fetch = p1b.Budget.fetch

    def setUp(self):
        p1b.Budget.setUp(self)

    def test_no_unclosed_database_warning(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            self.fetch(1, 1, credits=1)
            with self.assertRaises(scholar.Problem):
                self.fetch(2, 2, credits=1)
            gc.collect()
        self.assertFalse([w for w in caught if "unclosed database" in str(w.message)])


class Separators(unittest.TestCase):
    def test_posix_names_for_windows_paths(self):
        # The test helpers compare file lists as "folder/file"; as_posix gives that on Windows.
        self.assertEqual(PureWindowsPath("internal", "x", "evidence.md").as_posix(), "internal/x/evidence.md")


if __name__ == "__main__":
    unittest.main()
