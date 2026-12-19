"""Count literal matches in local WildChat Parquet or JSONL conversation rows."""
import argparse
import hashlib
import json
import math
import os
import platform
import random
import sys
import unicodedata
from pathlib import Path


class InputError(ValueError):
    """A diagnostic safe to display without echoing input text or paths."""


class MatchTimeout(TimeoutError):
    """No classification can be made for the row containing this turn."""


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field")
    return fields


def _records(stream, suffix, file_no, need_language, extra=(), project=False):
    """Yield physical JSONL line numbers or Parquet row numbers, starting at 1."""
    if suffix == ".jsonl":
        for number, raw in enumerate(stream, 1):
            try:
                line = raw.decode("utf-8-sig" if number == 1 else "utf-8")
                if line.strip():
                    yield number, json.loads(line, object_pairs_hook=_unique_fields)
            except ValueError:
                raise InputError(f"Invalid JSONL in input {file_no}, line {number}") from None
        return

    try:
        import pyarrow.parquet as pq
    except ImportError:
        raise InputError("Parquet input requires PyArrow") from None
    with pq.ParquetFile(stream) as source:
        columns = ["conversation", *extra]
        if need_language or "language" in source.schema_arrow.names:
            columns.append("language")
        if project:
            # Event identity fields can be absent on shards with no included rows.
            for name in ("conversation_hash","hashed_ip","timestamp","model"):
                if name in source.schema_arrow.names and name not in columns:
                    columns.append(name)
        for name in columns:
            if name not in source.schema_arrow.names:
                raise InputError(f"Missing {name} column in input {file_no}")
        if project:
            leaves = [source.schema.column(i).path for i in range(len(source.schema))]
            fields = [p for p in leaves if p.startswith("conversation.") and
                      p.rsplit(".",1)[-1] in ("role","content","language")]
            if fields:
                columns = columns[1:] + fields
        number = 0
        for batch in source.iter_batches(batch_size=256, columns=columns):
            for row in batch.to_pylist():
                number += 1
                yield number, row


def _scan_inputs(paths, files, need_language, extra=(), project=False):
    """Yield numbered rows and append metadata only after each successful scan."""
    seen = set()
    contents = set()
    for file_no, path in enumerate(map(Path, paths), 1):
        suffix = path.suffix.lower()
        if suffix not in (".parquet", ".jsonl"):
            raise InputError(f"Expected .parquet or .jsonl for input {file_no}")
        rows = 0
        try:
            with path.open("rb") as stream:
                before = os.fstat(stream.fileno())
                identity = (before.st_dev, before.st_ino) if before.st_ino else path.resolve()
                if identity in seen:
                    raise InputError("Duplicate input path")
                seen.add(identity)
                # Hash exact bytes in bounded memory, then scan the same handle.
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
                # v2.2 (I-04): the same bytes under another name or path are the same input.
                if digest in contents:
                    raise InputError(f"Duplicate input content: input {file_no} repeats an earlier input")
                contents.add(digest)
                stream.seek(0)
                for number, row in _records(stream, suffix, file_no, need_language, extra, project):
                    rows += 1
                    yield file_no, number, row
                after = os.fstat(stream.fileno())
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise InputError(f"Input {file_no} changed while reading")
        except InputError:
            raise
        except (OSError, ValueError, TypeError, OverflowError, RecursionError):
            raise InputError(f"Cannot read input {file_no}") from None
        files.append({"input": file_no, "rows": rows, "bytes": before.st_size, "sha256": digest})
    if not files:
        raise InputError("Provide at least one input file")


def records(path):
    """Read the raw rows of a single input without emitting them from the CLI."""
    for _, _, row in _scan_inputs([path], [], need_language=False):
        yield row


def norm(value):
    return unicodedata.normalize("NFKC", value).casefold()


def wilson(k, n):
    # Approximation under independent Bernoulli sampling only.
    if type(k) is not int or type(n) is not int or n <= 0 or not 0 <= k <= n:
        raise ValueError("Require integer counts 0 <= k <= n and n > 0")
    z = 1.95996398454
    p = k / n
    center = k + z*z/2
    radius = z * math.sqrt(n*p*(1-p) + z*z/4)
    return [0.0 if k == 0 else (center-radius)/(n+z*z),
            1.0 if k == n else (center+radius)/(n+z*z)]


# Scripts written without spaces between words. A word boundary there is not a word boundary.
UNSPACED = (r"[\p{Han}\p{Hiragana}\p{Katakana}\p{Hangul}\p{Thai}\p{Lao}\p{Khmer}"
            r"\p{Myanmar}\p{Tibetan}\p{Yi}\p{Javanese}\p{Balinese}]")


def unspaced_terms(keys):
    """Positions of terms that word matching would silently miss (v2.2, I-05)."""
    import regex
    return [i for i, key in enumerate(keys) if regex.search(UNSPACED, key)]


def matcher(keys, mode):
    if mode == "word" and unspaced_terms(keys):
        # Never switch to substring matching on the user's behalf: the choice changes the result.
        raise InputError("Word matching cannot find terms in scripts written without spaces, "
                         "such as Japanese. Choose substring or regex matching explicitly")
    if mode == "substring":
        return lambda value: any(k in norm(value) for k in keys)
    if mode not in ("word","regex"):
        raise InputError("Unknown match mode")
    import regex
    try:
        patterns = [regex.compile(r"(?<!\w)"+regex.escape(key)+r"(?!\w)" if mode=="word" else key,
                                  regex.VERSION1 | regex.IGNORECASE) for key in keys]
    except regex.error:
        raise InputError("Invalid pattern") from None
    def matches(value):
        try:
            value = unicodedata.normalize("NFKC",value)
            return any(p.search(value,timeout=.1) is not None for p in patterns)
        except TimeoutError:
            raise MatchTimeout from None
    return matches


def event_time(stamp):
    """Return (comparable text, state) for one event time (v2.2, I-04).

    The same instant written as Z or +00:00, or as a timezone-aware value, compares equal.
    A time without a zone is compared only with the same written time and reported as
    ambiguous; text that is not an ISO time is compared as written and reported too."""
    from datetime import datetime, timezone
    if stamp is None or (isinstance(stamp,str) and not stamp.strip()):
        return "", "missing"
    value=stamp
    if isinstance(stamp,str):
        try:
            value=datetime.fromisoformat(stamp.strip())
        except ValueError:
            return "text:"+stamp, "ambiguous"
    if isinstance(value,datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            return "naive:"+value.isoformat(), "ambiguous"
        return value.astimezone(timezone.utc).replace(tzinfo=None).isoformat()+"Z", "known"
    if hasattr(value,"isoformat"):
        return "text:"+value.isoformat(), "ambiguous"
    return f"{type(value).__name__}:{value!r}", "ambiguous"


def event_identity(row,location):
    """Return (digest or None, time state). Never export this digest.

    Identity is the observed event: conversation, IP, normalized time, model, language and
    the turns. It is not the research question, so the same text from another IP or model is
    a different row. A row without conversation_hash or hashed_ip cannot be identified; it is
    kept and counted instead of being merged or rejected."""
    turns=row.get("conversation")
    if not isinstance(turns,list) or not all(isinstance(t,dict) and "content" in t for t in turns):
        raise InputError(f"Invalid conversation at {location}")
    stamp,state=event_time(row.get("timestamp"))
    cid,ip=row.get("conversation_hash"),row.get("hashed_ip")
    if not all(isinstance(v,str) and v.strip() and v==v.strip() for v in (cid,ip)):
        return None, state
    fields=[cid,ip,stamp,row.get("model"),row.get("language"),
            [[t.get("role"),t["content"],t.get("language")] for t in turns]]
    try:
        encoded=json.dumps(fields,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    except (TypeError,ValueError):
        raise InputError(f"Invalid event fields at {location}") from None
    return hashlib.sha256(encoded.encode()).digest(), state


DEDUP_COUNTS=("dedup_missing_timestamp_rows","dedup_ambiguous_timestamp_rows","dedup_identity_unknown_rows")


def deduplicate_row(row,location,seen,report):
    """Count one row's identity state; return True when it repeats an earlier event."""
    event,state=event_identity(row,location)
    if state=="missing":
        report["dedup_missing_timestamp_rows"]+=1
    elif state=="ambiguous":
        report["dedup_ambiguous_timestamp_rows"]+=1
    if event is None:
        report["dedup_identity_unknown_rows"]+=1
        return False
    if event in seen:
        return True
    seen.add(event)
    return False


def _record_length(lengths,n,k):
    row=lengths.setdefault(n,dict(turns_per_row=n,eligible=0,matched=0,matched_turns=0))
    row["eligible"]+=1
    row["matched"]+=int(k>0)
    row["matched_turns"]+=k


def _checked_lengths(rows,eligible,matched,turns,hits):
    """Validate exact-length counts, including any-hit versus turn-hit bounds."""
    if not isinstance(rows,list):
        raise InputError("Invalid length strata")
    lengths={}
    last=0
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"turns_per_row","eligible","matched","matched_turns"}
                or any(type(v) is not int for v in row.values())):
            raise InputError("Invalid length stratum")
        n,all_rows,k,t=(row[key] for key in ("turns_per_row","eligible","matched","matched_turns"))
        if not (n>last and all_rows>0 and 0<=k<=all_rows and k<=t<=k*n):
            raise InputError("Invalid length counts")
        lengths[n]=row
        last=n
    if (sum(r["eligible"] for r in rows)!=eligible or sum(r["matched"] for r in rows)!=matched
            or sum(r["turns_per_row"]*r["eligible"] for r in rows)!=turns
            or sum(r["matched_turns"] for r in rows)!=hits):
        raise InputError("Inconsistent length strata")
    return lengths


def _warnings(data):
    mode=data["match_mode"]
    if (mode not in ("any_nfkc_casefold_word","any_nfkc_casefold_substring","any_nfkc_casefold_regex")
            or type(data["deduplicate"]) is not bool
            or data["dedup_key"]!=("event" if data["deduplicate"] else "none")
            or any(type(data[k]) is not int or data[k]<0 for k in (
                "duplicate_rows","timeout_rows",*DEDUP_COUNTS))
            or not data["deduplicate"] and any(data[k] for k in ("duplicate_rows",*DEDUP_COUNTS))):
        raise InputError("Invalid analysis options")
    flags=["conversation_length_sensitive"]
    if mode.endswith("_substring"):
        flags.append("substring_matching")
    if data["dedup_missing_timestamp_rows"]:
        flags.append("missing_event_timestamp")
    if data["dedup_ambiguous_timestamp_rows"]:
        flags.append("ambiguous_event_timestamp")
    if data["dedup_identity_unknown_rows"]:
        flags.append("identity_unknown")
    if data["timeout_rows"]:
        flags.append("timeout_rows_excluded")
    return flags


def checked_corpus(data):
    lengths=_checked_lengths(data["by_length"],data["eligible_rows"],data["matched_rows"],
                             data["eligible_turns"],data["matched_turns"])
    expected={str(n):r["eligible"] for n,r in lengths.items()}
    if data["no_eligible_text"]:
        expected["0"]=data["no_eligible_text"]
    if (data["eligible_turn_histogram"]!=expected or data["warnings"]!=_warnings(data)
            or any(data[k]>data["scanned"]-data["excluded_language"] for k in DEDUP_COUNTS)
            or data["dedup_missing_timestamp_rows"]+data["dedup_ambiguous_timestamp_rows"]
               >data["scanned"]-data["excluded_language"]):
        raise InputError("Inconsistent corpus diagnostics")


def _classify(turns, role, followup, matches, location, exact_turn, after_reply, turn_language=None):
    if not isinstance(turns, list):
        raise InputError(f"Invalid conversation at {location}")
    usable = 0
    matched = eligible = 0
    previous = None
    for index, turn in enumerate(turns, 1):
        if not isinstance(turn, dict) or turn.get("role") not in ("user", "assistant", "system"):
            raise InputError(f"Invalid role at {location}, turn {index}")
        text = turn.get("content")
        if "content" not in turn or (text is not None and not isinstance(text, str)):
            raise InputError(f"Invalid content at {location}, turn {index}")
        replied = previous == "assistant"
        previous = turn["role"] if text and text.strip() else None
        if previous != role:
            continue
        usable += 1
        if ((followup and usable == 1) or (exact_turn and usable != exact_turn)
                or (after_reply and not replied)):
            continue
        if turn_language is not None:
            lang = turn.get("language")
            if not isinstance(lang,str) or norm(lang) != norm(turn_language):
                continue
        eligible += 1
        matched += int(matches(text))
    return eligible, matched


def analyze(paths, terms, language=None, role="user", followup=False, sample=5, seed=42,
            dataset_version=None, include_terms=False, exact_turn=None, after_reply=False,
            match="word", turn_language=None, deduplicate=True):
    if type(deduplicate) is not bool or type(after_reply) is not bool:
        raise InputError("Invalid analysis option")
    if exact_turn is not None and (type(exact_turn) is not int or exact_turn < 1 or followup):
        raise InputError("Use a positive exact turn or followup, not both")
    if after_reply and role != "user":
        raise InputError("After-reply requires user role")
    if not isinstance(terms, (list, tuple)) or not terms or not all(
            isinstance(t, str) and t.strip() for t in terms):
        raise InputError("Provide a list of non-blank search terms")
    if language is not None and (not isinstance(language, str) or not language or
                                 language != language.strip()):
        raise InputError("Provide a nonempty language label without surrounding spaces")
    if dataset_version is not None and (not isinstance(dataset_version, str) or not dataset_version.strip()):
        raise InputError("Provide a nonempty dataset version")
    if role not in ("user", "assistant") or not isinstance(followup, bool):
        raise InputError("Invalid role or followup option")
    if type(sample) is not int or sample < 0 or type(seed) is not int:
        raise InputError("Provide a nonnegative sample size and an integer seed")

    if turn_language is not None and (not isinstance(turn_language,str) or not turn_language.strip()):
        raise InputError("Invalid turn language")
    keys = [t if match=="regex" else norm(t) for t in terms]
    matches = matcher(keys,match)
    encoded = json.dumps(keys, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    label = norm(language) if language is not None else None
    rng = random.Random(seed)
    counts = [0, 0]
    samples = [[], []]
    excluded = unknown = eligible_turns = matched_turns = 0
    exposure = {}
    files = []
    seen = set()
    duplicates = timeouts = 0
    identity = dict.fromkeys(DEDUP_COUNTS, 0)
    lengths={}
    for file_no, number, row in _scan_inputs(paths, files, label is not None,project=True):
        location = f"input {file_no}, row {number}"
        if not isinstance(row, dict):
            raise InputError(f"Invalid record at {location}")
        if label is not None:
            value = row.get("language")
            # v2.2 (I-06): a missing, blank or non-text label is an unknown language, as in study.
            if not isinstance(value,str) or not value.strip():
                unknown += 1
                excluded += 1
                continue
            if norm(value) != label:
                excluded += 1
                continue
        if deduplicate and deduplicate_row(row,location,seen,identity):
            duplicates+=1
            continue
        try:
            eligible, matched = _classify(row.get("conversation"), role, followup, matches, location,
                                          exact_turn, after_reply,turn_language)
        except MatchTimeout:
            timeouts+=1
            continue
        exposure[str(eligible)] = exposure.get(str(eligible),0) + 1
        if not eligible:
            continue
        _record_length(lengths,eligible,matched)
        eligible_turns += eligible
        matched_turns += matched
        hit = int(matched > 0)
        counts[hit] += 1
        # Reservoir sample per group, retaining only file and row positions.
        pool = samples[hit]
        if len(pool) < sample:
            pool.append([file_no, number])
        elif sample and (pos := rng.randrange(counts[hit])) < sample:
            pool[pos] = [file_no, number]

    total = sum(entry["rows"] for entry in files)
    n, k = sum(counts), counts[1]
    all_rows = total - excluded - duplicates - timeouts
    eligible_fraction = k / n if n else None
    result = dict(
        files=files, dataset_version=dataset_version, scanned=total, excluded_language=excluded,
        unknown_language=unknown if label is not None else None,
        eligible_turns=eligible_turns, matched_turns=matched_turns,
        fraction_turns=matched_turns/eligible_turns if eligible_turns else None,
        eligible_turn_histogram=exposure, exact_turn=exact_turn, after_reply=after_reply,
        language_rows=all_rows, no_eligible_text=all_rows - n, eligible_rows=n, matched_rows=k,
        fraction_all=k / all_rows if all_rows else None, fraction_eligible=eligible_fraction,
        fraction=eligible_fraction,  # Backwards-compatible alias.
        wilson95_all_if_iid=wilson(k, all_rows) if all_rows else None,
        wilson95_if_iid=wilson(k, n) if n else None,
        terms_sha256=hashlib.sha256(encoded).hexdigest(), term_count=len(keys),
        match_mode="any_nfkc_casefold_"+match, language=language, role=role,
        duplicate_rows=duplicates, deduplicate=deduplicate, turn_language=turn_language,
        dedup_key="event" if deduplicate else "none", **identity,
        timeout_rows=timeouts, by_length=[lengths[n] for n in sorted(lengths)],
        skip_first_role_turn=followup, sample=sample, seed=seed,
        sample_file_row_1based=dict(match=samples[1], other=samples[0]),
        environment=dict(python=platform.python_version(), unicode=unicodedata.unidata_version,
                         pyarrow=getattr(sys.modules.get("pyarrow"), "__version__", None),
                         script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
    )
    result["warnings"]=_warnings(result)
    if include_terms:
        result["patterns" if match=="regex" else "terms_any_nfkc_casefold"] = keys
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, exit_on_error=False)
    parser.add_argument("paths", nargs="+", type=Path, help="Files or directories of Parquet shards")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--term", dest="terms", action="append", help="Word by default, repeat for OR")
    group.add_argument("--terms-file", type=Path, help="Local UTF-8 JSON array of terms instead of command-line text")
    parser.add_argument("--include-terms", action="store_true", help="Include normalized search terms in output")
    parser.add_argument("--dataset-version", help="Public dataset revision label for the run record")
    parser.add_argument("--language", help="Conversation language label, not individual utterance language")
    parser.add_argument("--turn-language", help="Require this utterance language after turn selection")
    parser.add_argument("--match", choices=["substring","word","regex"], default="word")
    parser.add_argument("--deduplicate", action=argparse.BooleanOptionalAction, default=True,
                        help="Keep the first copy of each event (hash, IP, time in UTC, model and turns). On by default")
    parser.add_argument("--role", choices=["user", "assistant"], default="user")
    parser.add_argument("--followup", action="store_true", help="Skip first non-blank turn by selected role")
    parser.add_argument("--exact-turn", type=int, help="Only the Nth nonblank turn of the selected role")
    parser.add_argument("--after-reply", action="store_true", help="Only user turns immediately after a nonblank assistant reply")
    parser.add_argument("--sample", type=int, default=5, help="Row references per eligible group")
    parser.add_argument("--seed", type=int, default=42)
    try:
        args = vars(parser.parse_args())
        terms_file = args.pop("terms_file")
        if terms_file:
            try:
                args["terms"] = json.loads(terms_file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError, RecursionError):
                raise InputError("Cannot read search terms as a UTF-8 JSON array") from None
        files = []
        for path in args.pop("paths"):
            if path.is_dir():
                shards = sorted(p for p in path.iterdir() if p.suffix.lower() == ".parquet" and p.is_file())
                if not shards and (path/"data").is_dir() and not (path/"data").is_symlink():
                    shards = sorted((path/"data").glob("*.parquet"))
                if not shards:
                    raise InputError("Directory contains no Parquet files")
                files.extend(shards)
            else:
                files.append(path)
        result = analyze(files, **args)
    except argparse.ArgumentError:
        parser.error("Invalid arguments. See --help")
    except InputError as exc:
        parser.error(str(exc))
    except (OSError, ValueError):
        parser.error("Cannot read local input or invalid encoding")
    # ASCII escapes produce UTF-8-compatible JSON even on redirected CP932 consoles.
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
