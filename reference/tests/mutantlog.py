"""Infrastructure of the long mutant run: child time-out, target identity, and the optional JSON-lines progress/resume log.

Environment variables (both read when the mutant test runs; nothing here starts a mutant):
  REFEVAL_MUTANT_TIMEOUT  seconds allowed to one child run of a mutant (run, run_python and run_frozen paths). Default 900.
                          A value that is not a positive finite number is an error (ValueError), never a silent fallback.
  REFEVAL_MUTANT_LOG      path of a JSON-lines file. Unset (default): no log and no resume, behaviour unchanged.
                          Set: one record is appended per finished mutant, and mutants that a record of the SAME identity
                          already shows as 'detected' are not run again.

A record is reused only when its target (git SHA, digest of every file under refeval/, digest of every file under tests/ except
__pycache__ and *.pyc, so test data such as *.json baselines counts), mutant-table digest and
baseline test count all equal the current run and are all known (a git SHA that cannot be obtained never matches; a record with a
missing field (elapsed and timestamp included), a wrong type (a bool is not a number; elapsed must be finite and not negative; timestamp a non-empty string) or an unknown outcome is invalid and skipped without stopping the resume). Anything else is ignored and never overwritten: new records are appended with
their own identity; an existing log is never rewritten or truncated, and a missing final newline (a cut-off last line) is completed before the next record so the two are never merged. Only the outcome 'detected' is ever reused; timeout, passed and every error outcome are run again.
A 'timeout' is never a detection, and a newer timeout or failure of a mutant outranks an older detection.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

DEFAULT_TIMEOUT = 900.0
TIMEOUT_ENV = "REFEVAL_MUTANT_TIMEOUT"
LOG_ENV = "REFEVAL_MUTANT_LOG"
SCHEMA = "refeval-mutant-log/1"
_LOCK = threading.Lock()


def mutant_timeout(environ=None):
    """Child time-out in seconds: REFEVAL_MUTANT_TIMEOUT if set (non-empty), else DEFAULT_TIMEOUT. Invalid or non-positive: ValueError."""
    environ = os.environ if environ is None else environ
    raw = environ.get(TIMEOUT_ENV)
    if raw is None or raw.strip() == "":
        return DEFAULT_TIMEOUT
    try:
        value = float(raw)
    except ValueError:
        raise ValueError("%s must be a positive number of seconds, got %r" % (TIMEOUT_ENV, raw)) from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError("%s must be a positive number of seconds, got %r" % (TIMEOUT_ENV, raw))
    return value


def table_digest(mutants):
    """Digest of the mutant table: names and definitions (file, old, new), in order."""
    h = hashlib.sha256()
    h.update(json.dumps([list(m) for m in mutants], ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return h.hexdigest()


def tree_digest(root, subdir):
    """Digest of the relative names and contents of every file below root/subdir, data files included.

    Only caches (__pycache__ directories, *.pyc) are skipped. Paths are sorted and hashed with the bytes; .py files are
    CRLF-insensitive, any other file (json baselines, frozen inputs, ...) is hashed byte for byte."""
    base = Path(root) / subdir
    h = hashlib.sha256()
    for path in sorted((p for p in base.rglob("*") if p.is_file()), key=lambda p: p.relative_to(base).as_posix()):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        data = path.read_bytes()
        if path.suffix == ".py":
            data = data.replace(b"\r\n", b"\n")
        h.update(path.relative_to(base).as_posix().encode("utf-8") + b"\0")
        h.update(data + b"\0")
    return h.hexdigest()


def git_sha(root):
    """HEAD of the repository containing root, or None when git or a repository is not available."""
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True, encoding="utf-8", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


def identity(root, mutants, baseline_count):
    """What a record must equal to be reusable. The SHA alone is not enough (uncommitted edits): the digests are compared too."""
    return {"git_sha": git_sha(root), "tree_digest": tree_digest(root, "refeval"), "tests_digest": tree_digest(root, "tests"),
            "table_digest": table_digest(mutants), "baseline_count": baseline_count}


def make_record(ident, name, outcome, elapsed, now=None):
    return dict(ident, schema=SCHEMA, mutant=name, outcome=outcome, elapsed=round(float(elapsed), 3),
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(now)))


def read_records(path):
    """All well-formed records of the log; a missing file, blank or damaged lines give nothing for those lines."""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").split("\n")
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            rec = json.loads(line)
        except (ValueError, RecursionError):   # a deeply nested broken line is skipped, never fatal
            continue
        if isinstance(rec, dict) and rec.get("schema") == SCHEMA and isinstance(rec.get("mutant"), str):
            out.append(rec)
    return out


def append_record(path, record):
    with _LOCK:
        with open(path, "a+b") as f:
            f.seek(0, os.SEEK_END)
            if f.tell() > 0:
                f.seek(-1, os.SEEK_END)
                last = f.read(1)
                f.seek(0, os.SEEK_END)
                if last != b"\n":                   # cut-off last line: end it so the new record stays on its own line
                    f.write(b"\n")
            f.write((json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())


OUTCOMES = frozenset(("detected", "timeout", "passed", "did_not_run_the_tests", "import_or_syntax_error",
                      "errors_or_unrecognised_summary", "not_an_assertion_failure", "no_new_failure"))
_IDENTITY_KEYS = ("git_sha", "tree_digest", "tests_digest", "table_digest", "baseline_count")


def _usable_identity(ident):
    """An identity can authorise reuse only when every part is known: a SHA that could not be obtained (None) matches nothing."""
    try:
        return (all(isinstance(ident.get(k), str) and ident[k] for k in _IDENTITY_KEYS[:4])
                and isinstance(ident.get("baseline_count"), int) and not isinstance(ident["baseline_count"], bool))
    except (AttributeError, KeyError, TypeError):
        return False


def _usable_extras(rec):
    """elapsed: finite real number >= 0 (bool excluded); timestamp: non-empty string. Both are written by make_record."""
    elapsed, stamp = rec.get("elapsed"), rec.get("timestamp")
    if not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool):
        return False
    try:
        finite = math.isfinite(elapsed)       # OverflowError for an int too large for a float (10**400): unusable, not fatal
    except (OverflowError, ValueError, TypeError):
        return False
    return finite and elapsed >= 0 and isinstance(stamp, str) and stamp.strip() != ""


def valid_record(rec):
    """True when the record has a known outcome, a mutant name and a complete, well-typed identity. Others are skipped, never raised on."""
    return (isinstance(rec, dict) and isinstance(rec.get("mutant"), str) and isinstance(rec.get("outcome"), str)
            and rec["outcome"] in OUTCOMES and _usable_identity(rec) and _usable_extras(rec))


def completed(records, ident):
    """Names whose LATEST valid record with exactly this identity is 'detected'. Invalid records and records of any other identity
    are ignored (an incomplete record never stops the resume). Nothing is reused when the current identity is not fully known,
    for example when the git SHA could not be obtained. A later timeout, failure or any other non-detected record outranks an earlier detection."""
    if not _usable_identity(ident):
        return set()
    latest = {}
    for rec in records:
        if valid_record(rec) and all(rec[k] == ident[k] for k in _IDENTITY_KEYS):
            latest[rec["mutant"]] = rec["outcome"]
    return {name for name, state in latest.items() if state == "detected"}


def run_all(mutants, attempt, ident, log_path=None, workers=1, out=None):
    """Run attempt(mutant) -> (name, outcome, detail) for every mutant not already completed under `ident` in the log.

    Returns a list of (name, outcome, detail) in table order; a reused mutant has detail 'reused from log'. Prints one flushed
    progress line per mutant: index/total, name, outcome, elapsed seconds."""
    import concurrent.futures
    out = sys.stderr if out is None else out
    done_names = completed(read_records(log_path), ident) if log_path else set()
    total = len(mutants)
    counter = {"n": 0}

    def one(index_mutant):
        index, mutant = index_mutant
        name = mutant[0]
        if name in done_names:
            result, elapsed = (name, "detected", "reused from log"), 0.0
        else:
            start = time.monotonic()
            result = attempt(mutant)
            elapsed = time.monotonic() - start
            if log_path:
                append_record(log_path, make_record(ident, name, result[1], elapsed))
        with _LOCK:
            counter["n"] += 1
            print("[%d/%d] %s: %s (%.1fs)%s" % (counter["n"], total, name, result[1], elapsed, " [reused]" if name in done_names else ""),
                  file=out, flush=True)
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(one, enumerate(mutants)))
