"""Environment and invocation of child Python processes used by the tests (stand-alone run, mutants).

Only what a child needs is inherited: on Windows `SystemRoot` is needed to start the socket layer (without it even
`import unittest.mock` fails with WinError 10106), `PATH` and the temporary directories are needed by the tools the
tests start. Output is read as UTF-8 and the child runs in UTF-8 mode (`-X utf8`; `PYTHONUTF8` would be ignored by -I).
"""
import os
import subprocess
import sys

INHERITED = ("PATH", "PATHEXT", "SystemRoot", "SYSTEMROOT", "SystemDrive", "windir", "WINDIR", "ComSpec", "TEMP", "TMP", "TMPDIR",
             "LD_LIBRARY_PATH")


def child_env(**extra):
    env = {name: os.environ[name] for name in INHERITED if name in os.environ}
    env.update(extra)
    return env


def run_python(args, cwd, env, timeout, isolated=True):
    """Run `python [-I] -B -X utf8 ARGS` and return (CompletedProcess or None, timed_out). Output is decoded as UTF-8."""
    command = [sys.executable] + (["-I"] if isolated else []) + ["-B", "-X", "utf8"] + list(args)
    try:
        done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, True
    return done, False
