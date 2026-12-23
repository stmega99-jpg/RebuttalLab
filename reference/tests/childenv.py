"""Environment and invocation of child Python processes used by the tests (stand-alone run, mutants, hash seeds).

Only what a child needs is inherited, and every variable at most once: on Windows `SystemRoot` is needed to start the socket
layer (without it even `import unittest.mock` fails with WinError 10106), `PATH` and the temporary directories are needed by
the tools the tests start. Windows environment names are not case-sensitive (`os.environ` stores them in upper case), so
there they are matched case-insensitively and a name is passed once; on other systems names are exact.
Output is read as UTF-8 and the child runs in UTF-8 mode (`-X utf8`; `PYTHONUTF8` would be ignored by -I).
"""
import os
import subprocess
import sys

INHERITED = ("PATH", "PATHEXT", "SystemRoot", "SystemDrive", "windir", "ComSpec", "TEMP", "TMP", "TMPDIR", "LD_LIBRARY_PATH")


def child_env(environ=None, windows=None, **extra):
    """The environment of a child: the inherited names that are present in `environ` (default os.environ), plus `extra`."""
    environ = os.environ if environ is None else environ
    windows = (os.name == "nt") if windows is None else windows
    key = (lambda name: name.casefold()) if windows else (lambda name: name)
    wanted = {key(name) for name in INHERITED}
    env, seen = {}, set()
    for name in sorted(environ):
        if key(name) in wanted and key(name) not in seen:
            env[name] = environ[name]
            seen.add(key(name))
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
