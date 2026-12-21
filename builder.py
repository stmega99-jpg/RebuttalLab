"""Structured answer builder (r5 prototype; specification: BUILDER-SPEC.md).

Sentences are generated from verified evidence through closed English templates, next to the
free-text answer and its checks. A generated paragraph is bound to its claim, its template and
the digests of its evidence. When any of these changes, or the paragraph is edited by hand, the
binding fails and the paragraph is checked as free text again.

Files (all inside the case folder, written by a person or by this tool, never by Scholar code):
  builder/evidence.json   the person's evidence specifications (Evidence, section 2.1)
  builder/claims.json     the person's claims (Claim, section 2.2)
  builder/rendered.json   generated sentences and their bindings (Rendered, section 2.3)
  builder/refusals.json   requests the builder did not generate, with reasons (section 7)

What a valid binding shows: the sentence is exactly what the template makes from the evidence as it
is now; its numbers, units, entities and comparison words come from the evidence. What it does not
show: that the experiment took place, that a source is right, or that the work is scientifically
valid (r4 limits apply). Standard library only.

usage: python builder.py render RUN [--insert]     python builder.py check RUN
"""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from fractions import Fraction
from math import comb
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

RULES = "rebuttallab-builder-r5.0-prototype"
FOLDER = "builder"
FILES = ("evidence.json", "claims.json", "rendered.json")
STATES = ("done", "planned", "existing", "literature")
ACTIONS = ("add", "report", "run", "clarify", "revise", "release", "discuss")
LOCATION = re.compile(r"(?:Section|Table|Figure|Appendix)\s+[A-Z]?\d+(?:\.\d+)*|Appendix\s+[A-Z]")
ALPHA = Decimal("0.05")
SEARCH_STATES = ("not_run", "budget_exhausted", "transport_failed", "partial", "succeeded_with_results",
                 "succeeded_empty")


class Refusal(ValueError):
    """Message is a reason code from BUILDER-SPEC.md section 7. `detail` is an optional dictionary of
    closed codes and identifiers (never source text) that says where and why (B-78)."""

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.detail = detail


def _require(condition, code):
    if not condition:
        raise Refusal(code)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(obj if isinstance(obj, bytes) else canonical(obj)).hexdigest()


def _file_sha(run, name):
    import execution_record
    sha, _ = execution_record.hash_file(run, name)
    return sha


def _read_json(path, default):
    if not path.exists():
        return default
    if not path.is_file() or path.is_symlink():
        raise Refusal("invalid_builder_file")
    try:
        return json.loads(path.read_bytes().decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise Refusal("invalid_builder_file") from None


def _write_json(path, obj):
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp-" + os.urandom(4).hex())
    with tmp.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise Refusal("invalid_value") from None
    _require(number.is_finite(), "invalid_value")
    return number


# ---------------------------------------------------------------------------------------------
# Closed slot types (section 2.4, PR #3 fix B-2). Nothing a person writes in builder/*.json is
# placed in a sentence as free text: entities are identifiers, metrics and units are keys of the
# tables below, locations follow a fixed pattern, and every displayed word comes from these tables.

ENTITY = re.compile(r"[a-z][a-z0-9_-]{0,31}")
CONDITION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
CONDITION_KEYS = ("dataset", "split", "setting")
# metric key -> (display words, kind, allowed units)
METRICS = {
    "accuracy": ("accuracy", "proportion", ("%", "fraction")),
    "error_rate": ("error rate", "proportion", ("%", "fraction")),
    "precision": ("precision", "proportion", ("%", "fraction")),
    "recall": ("recall", "proportion", ("%", "fraction")),
    "f1": ("F1 score", "score", ("", "%")),
    "auc": ("AUC", "score", ("",)),
    "bleu": ("BLEU", "score", ("",)),
    "latency_ms": ("latency", "quantity", ("ms",)),
}
UNITS = {"%": "%", "fraction": "", "": "", "ms": " ms"}
RESULTS_FORMAT = "rebuttallab-results-1"


def _entity(value):
    _require(isinstance(value, str) and ENTITY.fullmatch(value), "invalid_slot")
    return value


def _metric(value):
    _require(value in METRICS, "invalid_slot")
    return value


def _conditions(row):
    out = {}
    for key in CONDITION_KEYS:
        if key in row:
            _require(isinstance(row[key], str) and CONDITION.fullmatch(row[key]), "invalid_results_file")
            out[key] = row[key]
    return out


def _count(row):
    """[events, total] for a proportion, or None."""
    count = row.get("count")
    if count is None:
        return None
    _require(isinstance(count, list) and len(count) == 2 and all(type(x) is int for x in count)
             and 0 <= count[0] <= count[1] and count[1] > 0, "invalid_results_file")
    return count


def results_table(data):
    """Rows of a registered results file. The file, not the builder's specification, says which
    entity, metric, unit, conditions and value each row is (PR #3 fix B-1)."""
    _require(isinstance(data, dict) and data.get("format") == RESULTS_FORMAT
             and isinstance(data.get("results"), list), "invalid_results_file")
    rows, seen = [], set()
    for row in data["results"]:
        _require(isinstance(row, dict), "invalid_results_file")
        entity, metric = _entity(row.get("entity")), _metric(row.get("metric"))
        unit = row.get("unit", "")
        _require(unit in METRICS[metric][2], "invalid_results_file")
        raw = row.get("value")
        _require(not isinstance(raw, bool) and isinstance(raw, (int, float, str)), "invalid_results_file")
        conditions = _conditions(row)
        key = (entity, metric, canonical(conditions).decode())
        _require(key not in seen, "invalid_results_file")
        seen.add(key)
        count = _count(row)
        value = _decimal(raw)
        precision = _decimal(row.get("precision", "0.1"))
        _require(precision > 0 and precision in (Decimal(10) ** e for e in range(-6, 1)), "invalid_results_file")
        exact = None
        if count is not None:
            # F4: with counts, the exact ratio is the value. The stated value must be that ratio
            # rounded half-even to the stated precision; order and display come from the ratio.
            _require(METRICS[metric][1] == "proportion", "invalid_results_file")
            exact = Fraction(count[0], count[1]) * (100 if unit == "%" else 1)
            _require(value == round_fraction(exact, precision), "invalid_results_file")
        rows.append(dict(entity=entity, metric=metric, unit=unit, value=str(value), count=count,
                         exact=None if exact is None else [exact.numerator, exact.denominator],
                         conditions=conditions, precision=str(precision)))
    return rows


def round_fraction(value, precision):
    """A Fraction rounded half-even to a power-of-ten precision, as a Decimal. Integer arithmetic
    only, so very large numerators never pass through a string (F13)."""
    value = Fraction(value)
    exponent = _decimal(precision).as_tuple().exponent
    scaled = value * (Fraction(10) ** (-exponent))
    floor = scaled.numerator // scaled.denominator
    rest = scaled - floor
    if rest > Fraction(1, 2) or (rest == Fraction(1, 2) and floor % 2 == 1):
        floor += 1
    return Decimal(floor).scaleb(exponent)


def exact_value(row):
    """The value used for order and display: the count ratio when there is one."""
    return Fraction(*row["exact"]) if row.get("exact") else Fraction(_decimal(row["value"]))


def _select(rows, wanted):
    """The rows a specification asks for, matched by (entity, metric) in the file's own table."""
    out = []
    for item in wanted:
        _require(isinstance(item, dict), "invalid_evidence")
        entity, metric = _entity(item.get("entity")), _metric(item.get("metric"))
        found = [r for r in rows if r["entity"] == entity and r["metric"] == metric]
        _require(len(found) == 1, "value_not_found")
        out.append(found[0])
    return out


# ---------------------------------------------------------------------------------------------
# Recomputing a cited test (PR #3 fix B-5). A registered file proves only that it has not changed
# since registration; whether its p-values are right is checked here by recomputing every
# comparison of the family from its counts with exact integer arithmetic, then Holm over the
# whole family. The file's values are used only if they agree; the sentence shows the recomputed
# value.


INDEPENDENT_BASES = ("independent_samples", "randomized_once")
MAX_TOTAL = 200000          # observations per comparison; larger tables are not recomputed (F13)


def fisher_two_sided(a, b):
    """Exact two-sided Fisher p for [[x, n-x], [y, m-y]], as a Fraction (tables no more probable
    than the observed one)."""
    (x, n), (y, m) = a, b
    _require(n + m <= MAX_TOTAL, "inference_not_recomputable")
    s = x + y
    lo, hi = max(0, s - m), min(n, s)
    # Hypergeometric weights C(n, j) C(m, s - j), each from the previous one with exact integer
    # steps (the next weight is always an integer), instead of two binomials per term (F13).
    weights, w = [], comb(n, lo) * comb(m, s - lo)
    for j in range(lo, hi + 1):
        weights.append(w)
        if j < hi:
            w = w * (n - j) * (s - j) // ((j + 1) * (m - s + j + 1))
    observed = weights[x - lo]
    return Fraction(sum(v for v in weights if v <= observed), comb(n + m, s))


def mcnemar_exact(pairs):
    """Exact two-sided McNemar p from the four paired cells (both, A only, B only, neither)."""
    _, a, b, _ = pairs
    n, k = a + b, min(a, b)
    if n == 0:
        return Fraction(1)
    _require(n <= MAX_TOTAL, "inference_not_recomputable")
    return min(Fraction(1), Fraction(2 * sum(comb(n, i) for i in range(k + 1)), 2 ** n))


def _binom_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), in log space with math.lgamma (floats, n up to MAX_TOTAL)."""
    import math
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    logs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p)
            + (n - i) * math.log1p(-p) for i in range(k + 1)]
    top = max(logs)
    return min(1.0, math.exp(top) * math.fsum(math.exp(v - top) for v in logs))


def _clopper(k, n, tail):
    """One-sided Clopper-Pearson bounds at error `tail` each, by bisection."""
    def lower():
        if k == 0:
            return 0.0
        lo, hi = 0.0, k / n
        for _ in range(80):
            mid = (lo + hi) / 2
            if 1 - _binom_cdf(k - 1, n, mid) < tail:
                lo = mid
            else:
                hi = mid
        return lo

    def upper():
        if k == n:
            return 1.0
        lo, hi = k / n, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if _binom_cdf(k, n, mid) > tail:
                lo = mid
            else:
                hi = mid
        return hi
    return lower(), upper()


def paired_interval(cells):
    """The conservative paired 95% interval of r4 stats_check (Bonferroni over four one-sided
    Clopper-Pearson bounds at 1.25%), recomputed with the standard library."""
    n = sum(cells)
    _require(n <= 5000, "inference_not_recomputable")
    la, ua = _clopper(cells[1], n, 0.0125)
    lb, ub = _clopper(cells[2], n, 0.0125)
    return la - ub, ua - lb


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [Fraction(0)] * len(pvalues), Fraction(0)
    for rank, i in enumerate(order):
        running = max(running, pvalues[i] * (len(pvalues) - rank))
        adjusted[i] = min(Fraction(1), running)
    return adjusted


def _probability(value):
    """A p-value from a file: finite, 0 <= p <= 1."""
    _require(not isinstance(value, bool) and isinstance(value, (int, float)), "inference_mismatch")
    number = Decimal(str(value))
    _require(number.is_finite() and Decimal(0) <= number <= Decimal(1), "inference_mismatch")
    return Fraction(str(number))


def recompute(data):
    """{comparison id: (p, adjusted p)} recomputed from the counts of every planned comparison.
    Refuses when the family is not complete, a design cannot be tested, or a stated value differs."""
    planned, rows = data.get("planned_count"), data.get("comparisons")
    _require(type(planned) is int and planned > 0 and isinstance(rows, list) and len(rows) == planned,
             "inference_not_recomputable")
    scope = (data.get("scope") or {}).get("comparisons")
    ids = [r.get("id") for r in rows if isinstance(r, dict)]
    _require(isinstance(scope, list) and len(ids) == planned and sorted(scope) == sorted(ids)
             and len(set(ids)) == planned, "inference_not_recomputable")
    raw = []
    for r in rows:
        if r.get("basis") == "paired" and isinstance(r.get("pairs"), list):
            _require(len(r["pairs"]) == 4 and all(type(c) is int and c >= 0 for c in r["pairs"]), "inference_mismatch")
            raw.append(mcnemar_exact(r["pairs"]))
        else:
            _require(r.get("basis") in INDEPENDENT_BASES, "inference_not_recomputable")
            a, b = r.get("a"), r.get("b")
            _require(all(isinstance(g, list) and len(g) == 2 and all(type(c) is int for c in g)
                         and 0 <= g[0] <= g[1] and g[1] > 0 for g in (a, b)), "inference_mismatch")
            raw.append(fisher_two_sided(a, b))
    adjusted = holm(raw)
    out = {}
    for r, p, q in zip(rows, raw, adjusted):
        for key, exact in (("p_holm", q), ("p_fisher_two_sided", p), ("p_mcnemar_exact", p)):
            if r.get(key) is not None:
                _require(_agrees(r[key], exact), "inference_mismatch")
        disagree = False
        if r.get("basis") == "paired":
            # F5: recomputed, so a file that drops the flag does not drop the warning.
            low, high = paired_interval(r["pairs"])
            disagree = (q < Fraction(1, 20)) != (low > 0 or high < 0)
        out[r["id"]] = (p, q, disagree)
    return out


def _agrees(stated, exact):
    """A stated p agrees with the exact one when it is the exact value rounded to the digits it
    shows (0.0335 for 0.033491...), or equal to 15 significant digits, and both are on the same
    side of 0.05."""
    value = _probability(stated)
    number = Decimal(str(stated))
    half = Fraction(5, 10 ** (1 - number.as_tuple().exponent)) if number.as_tuple().exponent < 0 else Fraction(1, 2)
    close = abs(value - exact) <= max(half, exact / 10 ** 12)
    return close and ((value < Fraction(1, 20)) == (exact < Fraction(1, 20)))


def significant(p, digits):
    """p rounded half-even to the given number of significant digits, as a Decimal, with integer
    arithmetic only (no string conversion of the exact numerator and denominator, F13)."""
    p = Fraction(p)
    if p == 0:
        return Decimal(0)
    exponent = p.numerator.bit_length() - p.denominator.bit_length()
    magnitude = int(exponent * 0.30103)          # log10(2): an estimate, corrected below
    while Fraction(10) ** magnitude > p:
        magnitude -= 1
    while Fraction(10) ** (magnitude + 1) <= p:
        magnitude += 1
    return round_fraction(p, Decimal(10) ** (magnitude - digits + 1))


def decimal_text(p, digits=15):
    return format(significant(p, digits).normalize(), "f") if p >= Fraction(1, 10 ** 6) else \
        format(significant(p, digits).normalize(), "e")


def show_p(p, alpha=Fraction(1, 20), below=None):
    """p with enough significant digits that the shown value is on the same side of alpha as p.
    `below` is the exact comparison when p is itself a rounded value."""
    p = Fraction(p)
    below = (p < alpha) if below is None else below
    for digits in range(3, 16):
        shown = significant(p, digits)
        value = Fraction(shown)
        if (value < alpha) == below and (value != alpha or p == alpha):
            return format(shown, "f") if shown >= Decimal("0.000001") else f"{shown:.{digits}g}"
    return decimal_text(p)


PLAN_FORMAT = "rebuttallab-comparison-plan-1"


def comparison_plan(data):
    """{id: target} from a registered comparison plan (fix B-6). Each target names the two
    entities in order, the metric, the unit and the conditions."""
    _require(isinstance(data, dict) and data.get("format") == PLAN_FORMAT and isinstance(data.get("comparisons"), list),
             "inference_mismatch")
    out = {}
    for row in data["comparisons"]:
        _require(isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"] not in out, "inference_mismatch")
        target = dict(subject=_entity(row.get("subject")), object=_entity(row.get("object")),
                      metric=_metric(row.get("metric")), unit=row.get("unit"), conditions=_conditions(row))
        _require(target["unit"] in METRICS[target["metric"]][2], "inference_mismatch")
        # F3: the design is recorded, never assumed from equal conditions. "paired": both sides were
        # measured on the same units, listed in an observations file. "independent": the two sides
        # are different samples, named by their own identifiers.
        design = row.get("design")
        unit_name = row.get("observation_unit")
        _require(design in ("paired", "independent") and isinstance(unit_name, str)
                 and CONDITION.fullmatch(unit_name), "inference_design_unknown")
        samples = row.get("samples") or {}
        _require(isinstance(samples, dict) and all(isinstance(samples.get(k), str) and CONDITION.fullmatch(samples[k])
                                                    for k in ("subject", "object")), "inference_design_unknown")
        if design == "paired":
            _require(samples["subject"] == samples["object"] and isinstance(row.get("observations"), str),
                     "inference_design_unknown")
        else:
            _require(samples["subject"] != samples["object"], "inference_design_unknown")
        out[row["id"]] = dict(target, design=design, observation_unit=unit_name, samples=samples,
                              observations=row.get("observations"))
    return out


def _table_header(run, name, limit=1 << 20):
    """(delimiter, column names) of a delimited text file whose first line names a `unit_id` column,
    or None. The content decides, never the file name (B-13): a per-unit file called obs.txt is
    read the same way as obs.csv. Comma, tab and semicolon are tried."""
    import csv
    try:
        with open(Path(run)/name, "rb") as handle:
            head = handle.read(limit).decode("utf-8-sig", errors="replace")
    except OSError:
        return None
    lines = head.splitlines()
    if not lines:
        return None
    for delimiter in (",", "\t", ";"):
        columns = next(csv.reader([lines[0]], delimiter=delimiter), [])
        if "unit_id" in columns and len(columns) >= 2:
            return delimiter, columns
    return None


def holds_both_entities(run, name, subject, object_):
    """True when the file is a per-unit table that carries both compared entities (the same units
    measured twice). The one reader behind paired_cells and the independent-design check."""
    header = _table_header(run, name)
    return header is not None and {subject, object_} <= set(header[1])


def holds_entity(run, name, entity):
    """True when the file is a per-unit table with a column for this entity."""
    header = _table_header(run, name)
    return header is not None and entity in header[1]


def read_entity_units(run, name, entity):
    """{unit_id: outcome} from a per-unit file with one entity column (B-28). The same strictness as
    read_units: `unit_id` and the entity column appear once, every row has the header's width,
    identifiers are unique, outcomes are exactly 0, 1, 0.0 or 1.0."""
    import csv
    import io
    header = _table_header(run, name)
    _require(header is not None, "inference_mismatch")
    delimiter, columns = header
    _require(columns.count("unit_id") == 1 and columns.count(entity) == 1, "inference_mismatch")
    at_id, at_value = columns.index("unit_id"), columns.index(entity)
    rows = csv.reader(io.StringIO((Path(run)/name).read_bytes().decode("utf-8-sig")), delimiter=delimiter)
    next(rows)
    units = {}
    for row in rows:
        if not row:
            continue
        _require(len(row) == len(columns), "inference_mismatch")
        _require(row[at_id] and row[at_id] not in units and row[at_value] in OUTCOMES, "inference_mismatch")
        units[row[at_id]] = OUTCOMES[row[at_value]]
    _require(units, "inference_mismatch")
    return units


OUTCOMES = {"0": False, "1": True, "0.0": False, "1.0": True}


def read_units(run, name, subject, object_):
    """{unit_id: (subject outcome, object outcome)} from a per-unit file. The columns `unit_id`, the
    subject and the object must each appear exactly once in the header (a repeated column name is
    ambiguous and refused, B-17); every row has the header's width; unit identifiers are unique. An
    outcome is exactly one of the strings 0, 1, 0.0, 1.0 (B-23: 0.0 and 1.0 are the same outcomes as
    0 and 1; nothing else, such as "1.00", "true" or an empty cell, is accepted). Anything else makes
    the file unreadable here and the caller decides whether that is a refusal."""
    import csv
    import io
    header = _table_header(run, name)
    _require(header is not None, "inference_mismatch")
    delimiter, columns = header
    _require(all(columns.count(c) == 1 for c in ("unit_id", subject, object_)), "inference_mismatch")
    at = {c: columns.index(c) for c in ("unit_id", subject, object_)}
    rows = csv.reader(io.StringIO((Path(run)/name).read_bytes().decode("utf-8-sig")), delimiter=delimiter)
    next(rows)
    units = {}
    for row in rows:
        if not row:
            continue
        _require(len(row) == len(columns), "inference_mismatch")
        uid, a, b = row[at["unit_id"]], row[at[subject]], row[at[object_]]
        _require(uid and uid not in units and a in OUTCOMES and b in OUTCOMES, "inference_mismatch")
        units[uid] = (OUTCOMES[a], OUTCOMES[b])
    _require(units, "inference_mismatch")
    return units


def paired_cells(run, name, subject, object_):
    """[both, subject only, object only, neither] counted from a per-unit observations file (see
    read_units). Row order does not matter."""
    cells = [0, 0, 0, 0]
    for a, b in read_units(run, name, subject, object_).values():
        cells[0 if a and b else 1 if a else 2 if b else 3] += 1
    return cells


RESULTS_LIMIT = 50 * 1024 * 1024


def _maybe_results(run, name):
    """The rows of a registered file when it is a results table (decided by its content), else None.
    A file that claims the results format but is invalid is refused, not skipped."""
    path = Path(run)/name
    try:
        if path.stat().st_size > RESULTS_LIMIT:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if not raw.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"{"):
        return None
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    if not (isinstance(data, dict) and data.get("format") == RESULTS_FORMAT):
        return None
    return results_table(data)


def file_key(run, name):
    """What a registered file name stands for (B-37, B-42): execution_record.file_identity, the one rule
    shared by registration and by the builder."""
    import execution_record
    return execution_record.file_identity(run, name)


def _keyer(run):
    """A memoising `name -> file_key` for one check."""
    cache = {}

    def key(name):
        if name not in cache:
            cache[name] = file_key(run, name)
        return cache[name]
    return key


def _makers(records, name, sha=None, key=None):
    """The records that output this file (any spelling of it when `key` is given)."""
    same = (lambda other: other == name) if key is None else (lambda other: key(other) == key(name))
    return [r for r in records if any(same(f["name"]) and (sha is None or f["sha256"] == sha) for f in r["outputs"])]


TRACE_LIMIT = 100000       # states visited by one trace; more is refused, not truncated


def _trace_detail(run, records, state, index, roots):
    """(files, untraced inputs, run ids) behind `roots`, found by following registered runs
    backwards. `roots` is [(name, sha256 as the consumer registered it, index of the consumer)]. A
    file is followed to the runs that output the same file (B-37) with the same digest and were
    registered before the consumer. Rules:
      * no such run: the file is an outside input; it is examined itself and goes no further;
      * the same digest is output only by LATER runs: contradictory record order, refused;
      * a followed run that is not `registered` now (changed or missing artifact): refused;
      * an input registered by digest only (not rechecked) cannot be read: listed as untraced, not
        treated as evidence of pairing or of independence;
      * a state is (file, digest, position of the consumer), because what may be followed depends on
        who reads the file (B-38): reaching one file from two readers at different positions checks
        both, whatever the order of the inputs; a state is visited once, so a cycle cannot loop, and
        more than TRACE_LIMIT states are refused.
    Runs unrelated to the roots are never visited. Files are returned once per file under one
    representative name, the plainest of the names it was reached by (a normalised path before one with "./", then alphabetical), so the record does not depend on
    the order of the inputs (B-43); every spelling is kept in `spellings`. Run ids are sorted."""
    key = _keyer(run)
    files, untraced, runs, seen, stack = {}, set(), set(), set(), list(roots)
    while stack:
        name, sha, bound = stack.pop()
        state_key = (key(name), sha, bound)
        if state_key in seen:
            continue
        seen.add(state_key)
        _require(len(seen) <= TRACE_LIMIT, "inference_design_unknown")
        files.setdefault(key(name), set()).add(name)
        makers = _makers(records, name, sha, key)
        earlier = [m for m in makers if index[m["run_id"]] < bound]
        _require(earlier or not makers, "inference_design_unknown")
        for m in earlier:
            _require(state[m["run_id"]]["status"] == "registered", "inference_design_unknown")
            runs.add(m["run_id"])
            for f in m["inputs"]:
                if f["verifiable"]:
                    stack.append((f["name"], f["sha256"], index[m["run_id"]]))
                else:
                    untraced.add(f["name"])
    import posixpath
    spellings = {min(names, key=lambda n: (n != posixpath.normpath(n), n)): sorted(names) for names in files.values()}
    return sorted(spellings), sorted(untraced), sorted(runs), spellings


def _trace_full(run, records, state, index, roots):
    """(files, untraced inputs, run ids) behind `roots`; see _trace_detail."""
    return _trace_detail(run, records, state, index, roots)[:3]


def _trace(run, records, state, index, roots):
    """(files, untraced inputs) behind `roots`; see _trace_full."""
    files, untraced, _ = _trace_full(run, records, state, index, roots)
    return files, untraced


def verify_family(run, data, plan, plan_name, stats_id, results_names):
    """(checks, evidence set) after checking every comparison of the family (fixes B-8, B-9, B-12,
    B-13, B-17, B-18, B-19). `checks` is {comparison id: design_check}; the evidence set is the
    tables, plan and per-unit files this check actually used. Everything that follows (the
    pre-registration decision, the record shown to the reader, the digest) takes the evidence from
    this one set and never from the specification's own list.

    Results tables. A results table is a registered input of the stats run whose content has the
    results format. A comparison's two rows are found among ALL such tables, not only the ones the
    specification names: the plan fixes the entity, metric, unit and conditions, and exactly one
    row in all tables may match each side (zero, two equal rows or two conflicting rows refuse the
    family). Every table that holds a matching row, and every table the specification names, must
    have exactly one registered run that outputs it, registered before the stats run, `registered`
    now (all digests match the files) and with the output digest the stats run registered as its
    input. A changed, unattributed or alternative table therefore cannot be chosen by a selection.

    Counts. The stated counts must equal the matched rows in the plan's order. A paired design needs
    its registered per-unit file: its recomputed cells must equal the stated cells and its marginals
    the table counts.

    Independence. An independent design is refused (`inference_design_conflict`) when any per-unit
    file reachable from the stats run's inputs or from the run records behind the comparison's
    tables holds both entities (same reader as the paired design, decided by content, not by file
    name). Unreachable (digest-only) inputs are listed for the authors; an untraceable chain, a
    contradictory order or a changed run refuses. Whether two samples are really independent stays
    the authors' judgement. A comparison that cannot be checked stops the whole family.

    Plan. The plan is a verifiable input of the stats run whose current digest is the registered one
    (a plan given by digest only is refused, B-19).

    Paired designs (B-17). The per-unit file of the test is read with exact column names. When a run
    behind the comparison's tables read a per-unit file that holds both entities, its values for
    every unit identifier it shares with the test's file must be identical (row order is free; sums
    alone prove nothing). A file that cannot be read as 0/1 outcomes is listed for the authors, not
    refused. Which file a run actually used, and whether unit identifiers mean the same units, stay
    the authors' statement.

    Inputs registered by digest only, of the stats run or of any traced run, are listed in the
    design check for the authors."""
    import execution_record
    try:
        records = execution_record.load(run)
        state = execution_record.assess(run)
        index = {r["run_id"]: i for i, r in enumerate(records)}
        stats = records[index[stats_id]]
        _require(state[stats_id]["status"] == "registered", "inference_mismatch")
        key = _keyer(run)
        inputs = {}
        for f in stats["inputs"]:
            if f["verifiable"] and not any(key(f["name"]) == key(n) for n in inputs):
                inputs[f["name"]] = f              # one entry per file, whatever the spelling (B-37)
        spelled = {key(n): n for n in inputs}      # the registered spelling of each input file
        _require(all(key(n) in spelled for n in results_names), "inference_mismatch")
        _require(key(plan_name) in spelled and inputs[spelled[key(plan_name)]]["sha256"] == _file_sha(run, plan_name),
                 "inference_mismatch")
        declared = {f["name"] for f in stats["inputs"] if not f["verifiable"]}
        tables = {}
        for name in sorted(inputs):
            rows = _maybe_results(run, name)
            if rows is not None:
                tables[name] = rows
        _require(all(spelled[key(n)] in tables for n in results_names), "inference_mismatch")
        results_names = {spelled[key(n)] for n in results_names}

        def find(entity, t):
            return [(name, x) for name, rows in tables.items() for x in rows
                    if x["entity"] == entity and x["metric"] == t["metric"] and x["unit"] == t["unit"]
                    and x["conditions"] == t["conditions"]]
        matched, relevant = {}, set(results_names)
        for r in data["comparisons"]:
            t = plan[r["id"]]
            pair = []
            for entity in (t["subject"], t["object"]):
                found = find(entity, t)
                _require(len(found) == 1 and found[0][1]["count"], "inference_mismatch")
                pair.append(found[0])
                relevant.add(found[0][0])
            matched[r["id"]] = pair
        for name in sorted(relevant):
            makers = _makers(records, name, key=key)
            _require(len(makers) == 1, "inference_mismatch")
            maker = makers[0]
            _require(state[maker["run_id"]]["status"] == "registered" and index[maker["run_id"]] < index[stats_id],
                     "inference_mismatch")
            _require(next(f["sha256"] for f in maker["outputs"] if key(f["name"]) == key(name)) == inputs[name]["sha256"],
                     "inference_mismatch")
        checks, observations, listed_untraced = {}, set(), set(declared)
        outcome_files, sources, entity_sources, traced = {}, [], [], {}
        for r in data["comparisons"]:
            t = plan[r["id"]]
            (name_a, row_a), (name_b, row_b) = matched[r["id"]]
            ca, cb = row_a["count"], row_b["count"]
            obs = t["observations"]
            subject, object_ = t["subject"], t["object"]
            from_tables = [(n, inputs[n]["sha256"], index[stats_id]) for n in sorted({name_a, name_b})]
            counted_outcomes, notes, compared, entity_rows = set(), [], [], []
            # B-34: the files behind a comparison are the same whichever way they were registered: the
            # inputs of the runs that made the results tables and the stats run's own inputs.
            roots = [(n, f["sha256"], index[stats_id]) for n, f in inputs.items()] + from_tables
            files, untraced, traced_runs, spellings = _trace_detail(run, records, state, index, roots)
            own_keys = set()
            if t["design"] == "paired":
                _require(isinstance(obs, str) and key(obs) in spelled, "inference_mismatch")
                units = read_units(run, obs, subject, object_)
                cells = [0, 0, 0, 0]
                for a, b in units.values():
                    cells[0 if a and b else 1 if a else 2 if b else 3] += 1
                total = sum(cells)
                _require(r.get("basis") == "paired" and r.get("pairs") == cells, "inference_mismatch")
                _require(r.get("a") == [cells[0] + cells[1], total] and r.get("b") == [cells[0] + cells[2], total],
                         "inference_mismatch")
                _require(r["a"] == ca and r["b"] == cb, "inference_mismatch")
                counted_outcomes.add(obs)
                observations.add(obs)
                own_keys = {key(obs)}         # the test's own file is read once, not compared with itself
            else:
                _require(r.get("basis") in INDEPENDENT_BASES, "inference_mismatch")
                _require(r.get("a") == ca and r.get("b") == cb, "inference_mismatch")
                _require(obs is None or key(obs) in spelled, "inference_design_unknown")
                files = list(files) + ([obs] if obs and key(obs) not in {key(n) for n in files} else [])
                units = None
                for name in sorted(set(files) | ({obs} if obs else set())):
                    if holds_both_entities(run, name, subject, object_):
                        raise Refusal("inference_design_conflict")
            listed_untraced |= set(untraced)
            # Per-unit files behind the results tables (B-17, B-23, B-28). Each ends in exactly one
            # state per comparison. A file that holds an entity but cannot be read strictly could be
            # where the counts came from and is refused (inference_observation_unverified).
            others = [n for n in sorted(files) if key(n) not in own_keys]
            both = [n for n in others if holds_both_entities(run, n, subject, object_)]
            for name in both:
                try:
                    source = read_units(run, name, subject, object_)
                except Refusal:
                    raise Refusal("inference_observation_unverified") from None
                cells_source = [0, 0, 0, 0]
                for x, y in source.values():
                    cells_source[0 if x and y else 1 if x else 2 if y else 3] += 1
                total_source = sum(cells_source)
                entry = dict(comparison=r["id"], name=name, sha256=_file_sha(run, name), source_units=len(source),
                             test_units=None if units is None else len(units),
                             common_units=None if units is None else len(set(source) & set(units)))
                from_counts = ([cells_source[0] + cells_source[1], total_source] == ca
                               and [cells_source[0] + cells_source[2], total_source] == cb)
                if not from_counts:
                    entry["state"] = "other_sample"
                elif units is None:
                    entry["state"] = "count_source"          # holds both entities: refused above for independence
                else:
                    if cells_source != cells or any(units[u] != v for u, v in source.items() if u in units):
                        raise Refusal("inference_observation_conflict")
                    entry["state"] = ("identical_ids" if set(source) == set(units) else
                                      "disjoint_ids" if entry["common_units"] == 0 else "partial_overlap")
                    counted_outcomes.add(name)
                compared.append(entry)
            singles = {}
            for entity, count in ((subject, ca), (object_, cb)):
                for name in others:
                    if name in both or not holds_entity(run, name, entity):
                        continue
                    try:
                        one = read_entity_units(run, name, entity)
                    except Refusal:
                        raise Refusal("inference_observation_unverified") from None
                    made = [sum(one.values()), len(one)] == count
                    row = dict(comparison=r["id"], name=name, sha256=_file_sha(run, name), entity=entity, units=len(one),
                               successes=sum(one.values()), state="count_source" if made else "other_sample")
                    entity_rows.append(row)
                    if made:
                        singles.setdefault(entity, []).append((name, one))
                        counted_outcomes.add(name)
            # What the entity files say about each other and about the test's observations.
            relations = []
            if units is not None:
                for entity, at in ((subject, 0), (object_, 1)):
                    for name, one in singles.get(entity, []):
                        if any(units[u][at] != v for u, v in one.items() if u in units):
                            raise Refusal("inference_observation_conflict")
            for (na, one_a) in singles.get(subject, []):
                for (nb, one_b) in singles.get(object_, []):
                    same, common = set(one_a) == set(one_b), set(one_a) & set(one_b)
                    relation = "identical_ids" if same else "disjoint_ids" if not common else "partial_overlap"
                    relations.append(dict(subject_file=na, object_file=nb, relation=relation, common_units=len(common)))
                    if units is not None and same:
                        joint = [0, 0, 0, 0]
                        for u in one_a:
                            x, y = one_a[u], one_b[u]
                            joint[0 if x and y else 1 if x else 2 if y else 3] += 1
                        if joint != cells:
                            raise Refusal("inference_observation_conflict")
            # B-28: separate files of the same identifiers do not show that the samples are one population
            # (or two); the machine reports the relation and leaves the claim to the authors.
            if t["design"] == "paired":
                unlinked = [x for x in relations if x["relation"] != "identical_ids"]
                if unlinked:
                    notes.append("pairing_unconfirmed")
            else:
                if any(x["relation"] != "disjoint_ids" for x in relations):
                    notes.append("independence_unconfirmed")
            sources.extend(compared)
            entity_sources.extend(entity_rows)
            outcome_files[r["id"]] = sorted(counted_outcomes)
            traced[r["id"]] = dict(files=sorted(files), runs=traced_runs,
                                   spellings={n: sorted(set(spellings.get(n, [n]))) for n in sorted(files)})
            full = [c["name"] for c in compared if c["state"] == "identical_ids"]
            partial = [c["name"] + " (" + c["state"] + ")" for c in compared
                       if c["state"] in ("partial_overlap", "disjoint_ids")]
            machine = ["counts", "order", "conditions"]
            person = []
            if t["design"] == "paired":
                machine.append("pair counts from the per-unit file")
                if full:
                    machine.append("unit-by-unit agreement with " + ", ".join(full))
                if any(c["state"] in ("identical_ids", "partial_overlap", "disjoint_ids") for c in compared):
                    machine.append("pair counts equal to " + ", ".join(
                        c["name"] for c in compared if c["state"] in ("identical_ids", "partial_overlap", "disjoint_ids")))
                if units is not None and singles:
                    machine.append("outcomes of the separate subject and object files agree with the test's file on "
                                   "every shared unit identifier")
                person.append("that the unit identifiers are the same experimental units")
                if partial:
                    person.append(f"unit identifiers only partly or not shared with: {', '.join(partial)}")
                if "pairing_unconfirmed" in notes:
                    person.append("that the separate subject and object files, which do not share all unit "
                                  "identifiers, observe the same units")
            else:
                machine += ["registered provenance of the results tables",
                            "no per-unit file holding both entities among the traced inputs"]
                person.append("that the two samples are independent")
                if "independence_unconfirmed" in notes:
                    person.append("independence: the separate subject and object files use the same unit identifiers "
                                  "(wholly or partly); identifiers alone neither show a common population nor "
                                  "exclude one")
            checks[r["id"]] = dict(machine=machine, person=person, notes=notes, entity_files=relations)
        # B-32: what one comparison leaves open is open for the whole family (Holm adjusts every p-value by
        # the others), so the notes are kept per comparison and are all carried by any comparison cited.
        family = {cid: dict(notes=list(c["notes"]), person=list(c["person"])) for cid, c in checks.items()}
        for check in checks.values():
            check["family"] = family
        # Inputs that could not be read are one list for the whole check, direct inputs included (B-19).
        for check in checks.values():
            if listed_untraced:
                check["person"] = check["person"] + [
                    f"inputs not traced (registered by digest only): {', '.join(sorted(listed_untraced))}"]
        used = dict(tables=[dict(name=n, sha256=inputs[n]["sha256"],
                                 run_id=_makers(records, n, key=key)[0]["run_id"]) for n in sorted(relevant)],
                    plan=plan_name, observations=sorted(observations), outcome_files=outcome_files,
                    sources=sources, entity_sources=entity_sources, traced=traced)
        return checks, used
    except Refusal:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, execution_record.RecordError):
        raise Refusal("inference_mismatch") from None


# A number written in a text: sign, thousands separators, decimals and a percent sign, whole.
NUMBER_TOKEN = re.compile(r"(?<![\w.,])([-+\u2212]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[-+\u2212]?\d+(?:\.\d+)?)(\s?%)?(?![\w.,]\d|\d)")


def number_tokens(text):
    """[(Decimal value, has percent, start, end)] for every whole number in the text."""
    found = []
    for m in NUMBER_TOKEN.finditer(unicodedata.normalize("NFKC", text)):
        number = m.group(1).replace(",", "").replace("\u2212", "-")
        found.append((Decimal(number), bool(m.group(2)), m.start(), m.end()))
    return found


SPLIT_WORDS = re.compile(r"\b(train|training|dev|development|validation|val|test|held-out)\b(?=\s+(?:split|set|data))")


def split_names(sentence):
    """The evaluation splits a sentence names (normalised so "development" and "dev" agree)."""
    return {split_alias(w) for w in SPLIT_WORDS.findall(unicodedata.normalize("NFKC", sentence).lower())}


def split_alias(word):
    word = word.lower()
    return {"development": "dev", "validation": "val", "training": "train", "held-out": "test"}.get(word, word)


NEGATION = re.compile(r"\b(?:not|no|never|without|neither|nor|cannot|isn't|wasn't|weren't|didn't|doesn't|don't|hasn't|haven't)\b"
                      r"|n't\b")
# Verbs and phrases that deny, exclude or fail to reach a result.
DENIAL = re.compile(r"\b(?:ruled out|rule out|rules out|ruling out|excluded|exclude|rejected|reject|refuted|refute|disproved|"
                    r"failed|fail|fails|failing|unable|unachieved|unattained|impossible|lacked|lack|missed|miss|"
                    r"falls? short|fell short|short of)\b")
# Signs and words that make a number a bound or an approximation, not a measured value.
BOUND = re.compile(r"[<>\u2264\u2265\u2248~]|\b(?:below|above|under|over|less than|greater than|more than|fewer than|"
                   r"lower than|higher than|at least|at most|up to|no more than|no less than|exceeds?|exceeded|"
                   r"surpass(?:es|ed)?|approximately|about|around|roughly|nearly|almost|between)\b")
BOUND_AFTER = re.compile(r"\s*(?:\+|or\s+(?:more|less|higher|lower|greater|fewer|above|below|better|worse)\b)")
# A second number straight after this one: a range ("74.8% to 81.2%", "74.8-81.2", "74.8% and 81.2%").
# A comma or slash and then another number: a list of values ("74.8%, 81.2% and 89.5% ... respectively").
LIST_AFTER = re.compile(r"\s*[,/]\s*(?:and\s+)?[-+\u2212]?\d")
RANGE_AFTER = re.compile(r"\s*(?:to|through|and|or|[-\u2013\u2014])\s*[-+\u2212]?\d")
# A clause ends at a comma, semicolon or colon, at a contrast word, and at an "and" that starts another
# statement about a metric ("... an accuracy of 74.8% and a recall of 70.1% ...").
CLAUSE_END = re.compile(r"[,;:]|\b(?:but|while|whereas|although|though|however|which)\b|"
                        r"\band\b(?=\s+(?:an?\s+|the\s+)?(?:accuracy|error rate|precision|recall|f1 score|auc|bleu|latency)\b)")
# The only words that may stand between the metric word and its number (B-30). Anything else, such as
# "failed to achieve", "target", "ruled out" or "below", is not a plain statement of a measured value
# and goes to a person.
CONNECTORS = frozenset(
    "of was is were are at on in the a an our its this that these those reached reaches reach achieved achieves achieve "
    "obtained obtains attained attains gives gave yields yielded overall final average mean only test dev development "
    "validation val train training held-out split set data".split())
# Words that may stand just before the metric word (after an article or at the start of the clause).
PRE_METRIC = frozenset(
    "a an the our its their this that these those test dev development validation val train training held-out split set "
    "data overall final average mean reported measured observed report reports measure measures obtained obtains "
    "obtain achieved achieves achieve attained reach reached reaches only and or of on in at was is were are we they "
    "example".split())
LEAD_OK = PRE_METRIC | frozenset(
    "for model models method methods system systems approach classifier network baseline baselines proposed ours it results result "
    "performance score scores evaluation evaluated experiment experiments paper study reaches reached obtains obtained "
    "gets got yields gives gave shows showed show reports reported achieving obtaining gaining table figure our their".split())
# Words that make a bare number a quantity of something else (time, size, rate), by exact word.
OTHER_UNIT = re.compile(r"\s*(?:ms|milliseconds?|s|secs?|seconds?|mins?|minutes?|h|hours?|us|\u00b5s|\u03bcs|ns|"
                        r"kb|mb|gb|tb|bytes?|percent|points?|pp|x|fps)\b")
MS_UNIT = re.compile(r"\s*(?:ms|milliseconds?)\b")
SENTENCE_END = re.compile(r"[.!?](?=\s)")


def _word(word):
    """A pattern that finds the word only as a whole word ("accuracy" is not in "inaccuracy")."""
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])", re.I)


def _visible(segment, start, end):
    """(text, groups): the sentence with every parenthesis group that does not hold the number blanked
    out (same length, so offsets stay valid) and the parentheses of the group that does hold it
    blanked too; `groups` lists (open, close, content) of the blanked ones. A negation inside
    "(not significant)" does not reach the value and a main clause is not cut in two by "(the target)"
    or "(accuracy of 74.8%)" (B-30); what a blanked group says is still read by _group_denies (B-35)."""
    chars, stack, pairs, blanked = list(segment), [], [], []
    for i, c in enumerate(segment):
        if c == "(":
            stack.append(i)
        elif c == ")" and stack:
            pairs.append((stack.pop(), i))
    for open_, close in pairs:
        if open_ < start and end <= close:
            chars[open_] = chars[close] = " "
        elif not (start <= open_ and close < end):
            blanked.append((open_, close, segment[open_ + 1:close]))
            for i in range(open_, close + 1):
                chars[i] = " "
    return "".join(chars), blanked


# Qualifiers that make a number a target, a requirement or an extreme, not a measured result.
QUALIFIERS = re.compile(r"\b(?:target|targets|targeted|required|requirement|requirements|desired|goal|goals|expected|"
                        r"projected|hypothesi[sz]ed|hypothetical|threshold|minimum|maximum|theoretical|ideal|intended|"
                        r"planned|promised|aimed|aim|aims)\b")
# What a parenthesis may say about the number it follows, and still leave it a plain measurement: the
# words of a statistical or locating remark ("95% CI 70 to 80", "not significant", "mean over 3 runs",
# "Table 2"). Numbers and signs are free; any other word makes the remark unreadable here (B-39).
GROUP_OK = frozenset(
    "ci sd se sem std iqr p n df r confidence interval intervals to and mean median over across seeds seed runs run trials "
    "trial not significant significantly statistically different ns table tables figure fig section appendix see".split())


PART_LABEL = re.compile(r"\s*(?:(?:\d+(?:\.\d+)?\s*%\s*)?(?:ci|confidence interval|iqr|interquartile range)\b"
                        r"|(?:sd|se|sem|std|p|n|df|r|t|z|f)\s*(?:[<>=:]|\u2264|\u2265)"
                        r"|(?:table|tables|figure|fig|section|appendix)\s+[a-z]?\d"
                        r"|(?:mean |median )?(?:over|across)\s+\d+\s+(?:runs|seeds|trials)\b"
                        r"|not\s+[-+\u2212]?\d)")


# The spans of a note whose numbers have a known role (B-76).
STAT_SPAN = re.compile(
    r"(?:\d+(?:\.\d+)?\s*%\s*)?(?:ci|confidence interval|iqr|interquartile range)\s*[:=]?\s*[-+\u2212]?\d[\d.]*\s*%?"
    r"\s*(?:to|through|-|\u2013|\u2014)\s*[-+\u2212]?\d[\d.]*\s*%?"
    r"|\b(?:sd|se|sem|std|p|n|df|r|t|z|f)\s*(?:<=|>=|[<>=:]|\u2264|\u2265)\s*[-+\u2212]?\d[\d.]*"
    r"|\b(?:table|tables|figure|fig|section|appendix)\s+[a-z]?\d+(?:\.\d+)*\b(?!\s*[:=]?\s*[-+\u2212]?\d)"
    r"|\b(?:mean |median )?(?:over|across)\s+\d+\s+(?:runs|seeds|trials)\b(?!\s*[:=]?\s*[-+\u2212]?\d)"
    r"|\bnot\s+[-+\u2212]?\d[\d.,]*\s*%?")


CI_LEVELS = frozenset((Decimal("80"), Decimal("90"), Decimal("95"), Decimal("99"), Decimal("99.9")))


def stat_spans(text):
    """[(start, end)] of the spans of `text` whose numbers have a known statistical or locating role
    (STAT_SPAN). A percentage in front of "CI" is read as the confidence level only when it is a usual level
    (80, 90, 95, 99, 99.9) and stands where a level stands (at the start, or after "(", "," or ";"); else it
    may be the measured value ("accuracy was 61.0% CI 55 to 67") and only the interval is a statistic
    (B-103)."""
    out = []
    for m in STAT_SPAN.finditer(text):
        start = m.start()
        level = re.match(r"(\d+(?:\.\d+)?)\s*%\s*(?=(?:ci|confidence interval|iqr|interquartile range)\b)", m.group(0), re.I)
        if level:
            before = text[:start].rstrip()
            # an interquartile range has no level: a percentage before it is always a value (B-113); before a CI it
            # is a level only at the start, after "(", or after a comma or semicolon that follows a value or a
            # note, not after a word ("accuracy was, however, 95% CI ...", where 95% may be the value)
            is_ci = re.match(r"\d+(?:\.\d+)?\s*%\s*(?:ci|confidence interval)\b", m.group(0), re.I) is not None
            stands = not before or before[-1] == "(" or (before[-1] in ",;" and _ends_with_value(before[:-1]))
            if not is_ci or Decimal(level.group(1)) not in CI_LEVELS or not stands:
                start += level.end()
        out.append((start, m.end(), m.group(0)[start - m.start():]))
    return out


def _ends_with_value(text):
    """True when the text ends with a number (and its unit or closing note): "Test accuracy was 61.0%" """
    return re.search(r"[-+\u2212]?\d[\d.,]*\s*(?:%|ms|milliseconds?)?\s*\)?\s*$", text.lower()) is not None


def _blank_stats(text, keep_same_contrast=None):
    """`text` with stat_spans blanked (same length). With `keep_same_contrast`, a "not <number>" whose number
    is that value is kept (it denies the value)."""
    chars = list(text)
    for a, b, piece in stat_spans(text):
        if piece.lower().startswith("not") and keep_same_contrast is not None and \
                not _different_number(piece[3:], keep_same_contrast):
            continue
        for i in range(a, b):
            chars[i] = " "
    return "".join(chars)


def _group_ok(content, wanted=None):
    """True when a parenthetical remark is only a statistical or locating note (B-39, B-45, B-49): the
    words are all on GROUP_OK; a "not" is followed by "significant"/"different" (with "statistically")
    or by a number that is not the value being confirmed, compared as numbers ("not 74.80%" is the
    value 74.8 again); letters that are not plain English cannot be read and are not accepted."""
    if any(c.isalpha() and not c.isascii() for c in content):
        return False
    # Comparison signs: "<=" and "\u2264", ">=" and "\u2265" are one sign each (B-61). Only a named statistic
    # may be compared with a number ("p < 0.05", "p \u2264 0.05"); a not-equal or approximate sign, or a
    # comparison of anything else, says something about a value and is left to a person (B-54).
    signs = content.replace("\u2264", "<=").replace("\u2265", ">=")
    if any(c in "\u2260\u2248~" for c in signs) or "!=" in signs:
        return False
    if re.search(r"[<>]", re.sub(r"\b(?:p|n|df|r)\s*[<>]=?\s*[-+]?\d[\d.]*", " ", signs.lower())):
        return False
    text = content.lower()
    if not all(w in GROUP_OK for w in re.findall(r"[a-z][a-z'-]*", text.replace(".", " "))):
        return False
    # A range of values in the remark is a statistic only when it is introduced as one ("95% CI 70 to 80",
    # "IQR 70-80", "SD 1.2"); a bare range ("74.8% to 81.2%", "74.8%-81.2%") may be the value's own range
    # and is left to a person (B-59).
    # B-72: a minus sign between two numbers is a range like a dash ("74.8%\u221281.2%"); a minus after "="
    # or a space before a number stays a negative sign ("r = \u22120.3").
    text = re.sub(r"(?<=[\d%])\s*\u2212\s*(?=\d)", "\u2013", text)
    # Every part of the remark that holds a number must say what the number is: a named statistic (CI,
    # IQR, SD, SE, p, n, df, r, t, z, F), a location (Table 2), a count of runs, or "not <number>". A bare
    # extra value ("(61.0%)", "95% CI 70-80, 61.0%") is not explained and goes to a person.
    for part in re.split(r"[,;]", text):
        if not number_tokens(part):
            continue
        if not PART_LABEL.match(part):
            return False
        # B-76: the label must account for every number of the part: a location number, a sample size,
        # the bounds of an interval, a statistic, a count of runs, a contrasted number. A label followed by
        # another value ("Table 2: 61.0%", "mean over 3 runs: 61.0%", "95% CI 70 to 80 / 61.0%") leaves an
        # unexplained number and goes to a person.
        if number_tokens(_blank_stats(part)):
            return False
    # B-66: each range belongs to the statistic that introduces it in the same part of the remark (parts
    # are separated by commas and semicolons): "95% CI 70 to 80" is a confidence interval, while a range
    # in another part ("74.8% to 81.2%, 95% CI 70 to 80") is not covered by it and goes to a person.
    for part in re.split(r"[,;]", text):
        for m in re.finditer(r"[-+\u2212]?\d[\d.]*\s*%?\s*(?:to|through|-|\u2013|\u2014|\u2212)\s*[-+\u2212]?\d", part):
            if not re.search(r"\b(?:ci|confidence interval|iqr|interquartile range)\s*[:=]?\s*$", part[:m.start()]):
                return False
    for m in re.finditer(r"\bnot\b", text):
        rest = text[m.end():]
        if re.match(r"\s+(?:statistically\s+)?(?:significant|significantly|different)\b", rest):
            continue
        if re.match(r"\s*[-+\u2212]?\d", rest) and wanted is not None and _different_number(rest, wanted):
            continue
        return False
    return True


# A word that takes a value back in the sentence that follows it ("This value was later corrected ...").
# Only forms that say a value was changed, withdrawn or wrong. The adjective "correct" ("correct
# predictions"), "incorrect" or "wrong" as a label of predictions, and "updates" of a model are not
# corrections of a value (B-60); a sentence that refers back to the value is read by _comment_ok.
CORRECTION = re.compile(r"\b(?:corrected|correction|corrections|corrigendum|corrigenda|erratum|errata|revised|revision|"
                        r"revisions|amended|amendment|superseded|replaced|retracted|retraction|erroneous|erroneously|"
                        r"mistake|mistaken|typo|typos|typographical|should read|recomputed|recomputation|re-?evaluated|"
                        r"re-?run|updated (?:value|result|results|figure|figures|number|numbers|accuracy|to)|"
                        r"fix(?:ed|es|ing)? (?:a |the )?(?:bug|leak|error|mistake))\b")
# Words that open a sentence without changing what it is about ("However, ...", "In fact, ..."), with any
# spacing and any of the punctuation that may follow them (B-70).
CONNECTIVE = re.compile(r"(?:(?:however|moreover|furthermore|indeed|actually|in fact|in practice|in particular|note that|"
                        r"notably|unfortunately|nevertheless|nonetheless|still|yet|but|and|also|thus|therefore|hence|"
                        r"importantly|crucially|instead|rather|in addition|additionally|in contrast|by contrast)"
                        r"\s*[,:;\u2014\u2013-]?\s*)+")
VALUE_NOUNS = "value|values|result|results|figure|figures|number|numbers|score|scores|measurement|measurements|estimate|estimates"
VALUE_ADJECTIVES = ("above|reported|measured|observed|obtained|stated|given|same|final|test|dev|validation|training|overall|"
                    "mean|average|actual|correct|true|real|right|proper|corrected|revised|updated|new|original|earlier|"
                    "previous|initial")


def _referring(body, row, anywhere=False):
    """True when a sentence is about the value: a determiner, plain adjectives and a word for a value or
    the row's own metric ("this value", "the reported value", "the correct value", "the test accuracy"),
    or a bare "this was" / "it is". Another metric ("the recall") or another object ("this model") is not
    (B-65, B-71)."""
    own = re.escape(METRICS[row["metric"]][0].lower()) if row else "accuracy"
    pattern = (r"(?:this|that|these|those|it|such|the)\s+(?:(?:" + VALUE_ADJECTIVES + r")\s+)*(?:" + VALUE_NOUNS + "|" + own +
               r")\b|(?:this|that|it)\s+(?:was|is|were|are)\b")
    return (re.search(r"\b(?:" + pattern + ")", body) if anywhere else re.match(pattern, body)) is not None


COMMENT_OK = frozenset("this that these those it such the above value values result results figure figures number numbers "
                       "score scores accuracy measurement measurements was is were are also correct right valid confirmed "
                       "reproducible reproduced consistent stable robust reliable significant statistically measured "
                       "observed obtained reported and again verified a an real true accurate".split())


def _metric_numbers(body, row):
    """(start, value) of the numbers that the row's metric word introduces in a sentence (through plain
    connecting words and split phrases only)."""
    found = []
    for m in _word(METRICS[row["metric"]][0].lower()).finditer(body):
        rest = body[m.end():]
        numbers = number_tokens(rest)
        if numbers:
            value, _, begin, _ = numbers[0]
            between = rest[:begin]
            if (all(w in CONNECTORS for w in re.findall(r"[a-z][a-z'-]*", between))
                    and not re.search(r"[^\s=:,]", re.sub(r"[a-z][a-z'-]*", " ", between))):
                found.append((m.end() + begin, value))
    return found


def _other_split(body, at, row):
    """True when the sentence states the value at `at` for a split that is explicitly not the row's."""
    want = (row.get("conditions") or {}).get("split") if row else None
    if not want:
        return False
    names = direct_split(body, at, row) | stated_splits(body, at, row)[0]
    return bool(names) and split_alias(want) not in names


REFERENCE_MARK = re.compile(r"\[S[1-9]\d*\]")
ID_TOKEN = r"(?:doi|arxiv|pmid|openalex)\s*:\s*[^\s();,]+"
# A note that is nothing but public identifiers ("(doi:10.0000/example)", "(arXiv:2301.12345v2; pmid:123456)").
PUBLIC_ID_NOTE = re.compile(r"\(\s*" + ID_TOKEN + r"(?:\s*[;,]\s*" + ID_TOKEN + r")*\s*\)", re.I)
# A note that holds an identifier and something else: only the identifier goes, the rest is read (B-82).
MIXED_ID_NOTE = re.compile(r"\(([^()]*\b" + ID_TOKEN + r"[^()]*)\)", re.I)
# A reference mark with the few words that introduce it ("[S1]:", "[S1],", "In [S1],", "See [S1]:").
REFERENCE_INTRO = re.compile(r"(?:\b(?:in|see|per|from|according to|as (?:reported|shown|stated|given) in)\s+)?"
                             r"\uE000\s*[,:;.\u2013\u2014-]?\s*", re.I)
ACCEPTED_KINDS = frozenset(("affirms", "confirms", "other_split", "other_metric", "unrelated", "neutral"))
HOLD_ORDER = ("corrected", "withdrawn", "competing", "qualified", "about_value", "unreadable")
CONFLICT_REASONS = {"withdrawn": "the metric is denied", "corrected": "a correction",
                    "qualified": "the value is not stated as a measurement",
                    "competing": "another value of the same metric", "about_value": "a statement about the value",
                    "unreadable": "a related statement that cannot be read"}
METRIC_ALTERNATION = r"(?:accuracy|error rate|precision|recall|f1 score|auc|bleu|latency)"
SPLIT_ALTERNATION = r"(?:train|training|dev|development|validation|val|test|held-out)"
# Clause boundaries for classify_sentence: punctuation (a comma inside a number such as "1,000" is not one),
# contrast words, and an "and" that starts a statement about a metric or a split (B-79).
CLAIM_BOUNDARY = re.compile(r";|:|,(?!\d{3}\b)|\b(?:but|while|whereas|although|though|however|which)\b"
                            r"|\band\b(?=\s+(?:an?\s+|the\s+|both\s+)?(?:" + SPLIT_ALTERNATION + r"\s+)?" +
                            METRIC_ALTERNATION + r"\b)"
                            r"|\band\b(?=\s+(?:on|in|for)\s+(?:the\s+)?" + SPLIT_ALTERNATION + r"\b)")
# Two or more metrics named together, with no value between them ("test accuracy and recall") (B-81).
METRIC_LIST = re.compile(METRIC_ALTERNATION + r"(?:(?:\s*,\s*(?:and\s+|or\s+)?|\s+(?:and|or|&)\s+)(?:the\s+)?"
                         r"(?:" + SPLIT_ALTERNATION + r"\s+)?" + METRIC_ALTERNATION + r")+")
# "error" as a claim of a mistake, not the metric "error rate" (B-84).
ERROR_CLAIM = re.compile(r"\b(?:incorrect|incorrectly|wrong|wrongly|erroneous|invalid|false|errors?(?!\s+rates?\b))\b")


def _judgement_copy(sentence):
    """The copy of a sentence that is read for its meaning, and only that copy (B-70, B-75, B-82, B-83):
    a note that holds nothing but public identifiers is removed; a note that holds an identifier and
    something else loses the identifier and is read as a clause of its own; a known reference mark
    ("[S1]") is removed with the words that introduce it ("In [S1],", "[S1]:"); spacing is collapsed and
    an opening connective set aside. The source text, quotations, digests and identifier checks use the
    text as it is."""
    text = unicodedata.normalize("NFKC", sentence)
    text = PUBLIC_ID_NOTE.sub(" ", text)
    text = MIXED_ID_NOTE.sub(lambda m: "; " + re.sub(r"\s*[;,]?\s*" + ID_TOKEN + r"\s*[;,]?\s*", " ", m.group(1),
                                                    flags=re.I).strip(" ;,") + " ;", text)
    text = REFERENCE_MARK.sub("\uE000", text)
    text = REFERENCE_INTRO.sub(" ", text).replace("\uE000", " ")
    text = " ".join(text.split()).strip(" ;,:")
    low = text.lower()
    body = CONNECTIVE.sub("", low, count=1) if CONNECTIVE.match(low) else low
    return text, body


def _own_numbers(body, row):
    """The values a clause gives the row's metric, statistical notes left out (B-73): parentheses are
    removed, and so are the spans of named statistics ("n = 100", "95% CI 59 to 63", "p < 0.05") and
    contrasts with another number ("not 70.1%"). Each remaining number belongs to the nearest metric word
    before it; a number with no metric word before it belongs to the row's metric when the clause names
    that metric (the order cannot be read)."""
    wanted = Decimal(row["value"])
    clean = re.sub(r"\([^()]*\)", " ", body)
    clean = re.sub(r"\bnot\s+([-+\u2212]?\d[\d.,]*)\s*%?",
                   lambda m: " " if _different_number(m.group(1), wanted) else m.group(0), clean)
    clean = _blank_stats(clean, keep_same_contrast=wanted)
    words = {k: _word(v[0].lower()) for k, v in METRICS.items()}
    own = []
    for value, _, start, _ in number_tokens(clean):
        before = [(m.end(), k) for k, w in words.items() for m in w.finditer(clean[:start])]
        if (max(before)[1] if before else row["metric"]) == row["metric"]:
            own.append(value)
    return own, clean


PREVIOUS_SPLIT = re.compile(SPLIT_ALTERNATION + r"(?:\s+(?:split|set|data)s?)?\s*$")
LIST_ITEM_AT = re.compile(r"(?:,\s*(?:(?:and|or)\s+)?|(?:and|or)\s+)(?:(?:on|in|for|over)\s+)?(?:the\s+)?" + SPLIT_ALTERNATION +
                          r"(?![\w-])(?:\s+(?:split|set|data)s?\b)?")


def _list_boundary(body, m):
    """True when the comma or "and" at `m` continues a list of splits ("on validation, dev, and test", "on
    validation and on test") and does not start another claim (B-111). A split that stands before a metric and has
    a claim before it ("... on validation and test recall was 80.0%") still starts the next claim (B-79)."""
    if m.group(0) != "," and not m.group(0).startswith(("and", "or")):
        return False
    if not PREVIOUS_SPLIT.search(body[:m.start()]):
        return False
    item = LIST_ITEM_AT.match(body, m.start())
    if not item:
        return False
    names_metric = re.match(r"\s*,?\s*(?:an?\s+|the\s+)?" + METRIC_ALTERNATION + r"\b", body[item.end():])
    return not names_metric or not re.search(METRIC_ALTERNATION, body[:m.start()])


def _top_level_clauses(body, keep=()):
    """[(boundary, clause, start)] of a sentence, split at CLAIM_BOUNDARY outside parentheses and outside the
    `keep` spans (a list of metrics named together is one claim). The start is the clause's own position, so
    a clause that repeats an earlier one is not read at the earlier place (B-92)."""
    depth, level = 0, []
    for c in body:
        depth += (c == "(") - (c == ")")
        level.append(max(depth, 0))
    out, last, boundary = [], 0, ""
    for m in CLAIM_BOUNDARY.finditer(body):
        if level[m.start()] > 0 or any(x <= m.start() < y for x, y in keep) or _list_boundary(body, m):
            continue
        out.append((boundary, body[last:m.start()], last))
        boundary, last = m.group(0), m.end()
    out.append((boundary, body[last:], last))
    return [(b, c, at) for b, c, at in out if c.strip(" .!?")]


def _phrase_splits(text):
    return {split_alias(m.group(1)) for m in SPLIT_PHRASE.finditer(text)} | split_names(text)


def _claim_splits(clause, metric_at, metric_end):
    """The splits a clause states for the metric word at [metric_at, metric_end) (B-79, B-80): split words
    among the words that modify the metric, and split phrases after it ("accuracy on the test split").
    In a procedural clause ("After training on the validation set ...") only the words right after the last
    split phrase before the metric count, so the split of the procedure is not the value's condition."""
    before, after = clause[:metric_at], clause[metric_end:]
    names = _phrase_splits(after)
    words = before.split()
    if words and re.sub(r"[^a-z]", "", words[0]) in PROCEDURAL:
        last = None
        for m in SPLIT_PHRASE.finditer(before):
            last = m
        before = before[last.end():] if last else ""
        return names | {split_alias(w) for w in re.findall(r"[a-z][a-z-]*", before) if w in SPLIT_TOKENS}
    return names | _phrase_splits(before) | {split_alias(w) for w in re.findall(r"[a-z][a-z-]*", before)
                                             if w in SPLIT_TOKENS}


def _excused(body, row):
    """The body with the "not" of statistical notes and of contrasts with another number taken out, so that
    only those are excused from the denial check (B-74)."""
    text = STATISTICAL_REMARK.sub(" ", body)
    return re.sub(r"\bnot\s+([-+\u2212]?\d[\d.,]*)", lambda m: " " if _different_number(m.group(1), Decimal(row["value"]))
                  else m.group(0), text)


def _denies(body, row):
    return bool(ERROR_CLAIM.search(body) or DENIAL.search(body) or NEGATION.search(_excused(body, row)))


def _plain_comment(body):
    return not number_tokens(body) and all(w in COMMENT_OK for w in re.findall(r"[a-z][a-z'-]*", body))


COUNT_NOUN = re.compile(r"\s*(?P<modifier>(?!(?:across|over|on|in|for|with|at|from|of|by|per|to|into|among|between|within|under|"
                        r"after|before|during|and|or|but)\b)[a-z-]+\s+)?(?:examples?|samples?|items?|images?|sentences?|documents?|runs?|seeds?|"
                        r"epochs?|layers?|parameters?|predictions?|steps?|updates?|iterations?|models?|tasks?|classes?|"
                        r"users?|participants?|annotators?|questions?|tokens?|words?|hours?|days?|gpus?)\b")
PROCEDURE_BEFORE = re.compile(r"\b(?:after|before|following|during|using|having|"
                              r"tun(?:e|ed|es|ing)|train(?:ed|s|ing)?|fit(?:ted|ting)?|optimi[sz](?:e|ed|ing)|"
                              r"select(?:ed|ing)?|calibrat(?:e|ed|ing)|pretrain(?:ed|ing)?|fine-?tun(?:e|ed|ing))"
                              r"(?:\s+[a-z-]+){0,3}\s*$")
ANCHOR = re.compile(r"[;:,.]|\b(?:and|but|whereas|while|although|though|however|which)\b")
CONTRAST = re.compile(r"\b(?:but|while|whereas|although|though|however)\b")
STRONG_ANCHOR = re.compile(r";|\b(?:and|but|whereas|while|although|though)\b")
MAX_NOTE_DEPTH = 2
# Where a note is cut into parts: ";", a comma that is not in a number, a slash, and the words that join two claims
# (B-99, B-112).
NOTE_PARTS = re.compile(r";|,(?!\d{3}\b)|\s+/\s+|\s+(?:and|with|while|whereas|but|plus|versus|vs\.?|as well as|compared with)\s+")


# The next item of a list of splits ("on validation and test", "on validation, dev, and test splits", "on the validation
# set and the test set"). A split word that is followed by a metric word modifies that metric ("... on validation and
# test recall was 80.0%") and is not an item of the list (B-111).
SPLIT_ITEM = re.compile(r"(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|as well as|&)\s+)(?:(?:on|in|for|over)\s+)?(?:the\s+)?"
                        r"(" + SPLIT_ALTERNATION + r")(?![\w-])(?:\s+(?:split|set|data)s?\b)?")
MODIFIES_METRIC = re.compile(r"\s+(?:an?\s+|the\s+)?" + METRIC_ALTERNATION + r"\b")
LIST_GAP = re.compile(r"\s*(?:,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|as\s+well\s+as|&)\s+)(?:(?:on|in|for|over)\s+)?(?:the\s+)?")


def _split_phrases(text, start=0, end=None):
    """[(start, end, split)] of the split phrases ("on the test split", "for validation") in text[start:end] that
    are conditions, not procedures: a phrase right after a procedural word ("after training on the
    validation set", "tuned on dev") is the split of the procedure and is left out (B-80, B-88). The items that
    continue a phrase as a list ("on validation and test") are phrases too, in every position, so a value, a
    list of metrics and a denial read the same list (B-111)."""
    end = len(text) if end is None else end
    out = []
    for m in SPLIT_PHRASE.finditer(text, start, end):
        if PROCEDURE_BEFORE.search(text[max(0, m.start() - 60):m.start()]):
            continue
        out.append((m.start(), m.end(), split_alias(m.group(1))))
    for m in re.finditer(r"\b(" + SPLIT_ALTERNATION + r")\s+(?:split|set|data)\b", text[start:end]):
        at = start + m.start()
        if any(x <= at < y for x, y, _ in out) or PROCEDURE_BEFORE.search(text[max(0, at - 60):at]):
            continue
        if re.search(r"\b(?:on|in|for|over)\s+(?:the\s+)?$", text[max(0, at - 12):at]):
            continue
        out.append((at, start + m.end(), split_alias(m.group(1))))
    for x, y, _ in list(out):
        while True:
            item = SPLIT_ITEM.match(text, y, end)
            if not item or MODIFIES_METRIC.match(text, item.end()):
                break
            if not any(p <= item.start(1) < q for p, q, _ in out):      # "and on test" is a phrase already
                out.append((item.start(1), item.end(), split_alias(item.group(1))))
            y = item.end()
    return sorted(set(out))


def _split_group(text, phrases, index):
    """The splits of the list that the phrase `phrases[index]` belongs to: the phrases around it joined by the
    words of a list only ("on validation and on test", ", dev, and test") (B-111)."""
    if MODIFIES_METRIC.match(text, phrases[index][1]):
        return index, index                          # "... on test recall": the split belongs to that metric
    low = index
    while low and LIST_GAP.fullmatch(text, phrases[low - 1][1], phrases[low][0]):
        low -= 1
    high = index
    while high + 1 < len(phrases) and LIST_GAP.fullmatch(text, phrases[high][1], phrases[high + 1][0]) \
            and not MODIFIES_METRIC.match(text, phrases[high + 1][1]):
        high += 1
    return low, high


def _modifier_splits(text, metric_at, floor):
    """Split words among the words that modify a metric word: from the last anchor (punctuation, a contrast
    word, "and", a number or another metric) before it, so "average test accuracy" and "the reported test
    accuracy" keep their split (B-89); in a procedure only the words after its split phrase count."""
    window = text[floor:metric_at]
    cut = max([m.end() for m in ANCHOR.finditer(window)] + [0])
    window = window[cut:]
    last = None
    for m in SPLIT_PHRASE.finditer(window):
        last = m
    if last is not None and PROCEDURE_BEFORE.search(window[:last.start()]):
        window = window[last.end():]
    elif last is not None:
        window = window[last.end():]
    return {split_alias(w) for w in re.findall(r"[a-z][a-z-]*", window) if w in SPLIT_TOKENS}


def _scan_copy(body, row):
    """The sentence with the numbers that have a known role other than a value blanked (same length):
    parentheses (read separately), named statistics and intervals, locations ("Table 2"), counts of runs,
    contrasts with another number ("not 70.1%"), "top-1"-like names. Every number left has to be
    accounted for as a value of some metric (B-85)."""
    wanted = Decimal(row["value"])
    out = list(body)

    def blank(a, b):
        for i in range(a, b):
            out[i] = " "
    depth, start = 0, None
    for i, c in enumerate(body):
        if c == "(":
            if depth == 0:
                start = i
            depth += 1
        elif c == ")" and depth:
            depth -= 1
            if depth == 0:
                blank(start, i + 1)
    text = "".join(out)
    for a, b, piece in stat_spans(text):
        if piece.lower().startswith("not"):
            if _different_number(piece[3:], wanted):
                blank(a, b)
        else:
            blank(a, b)
    text = "".join(out)
    for m in re.finditer(r"\b(?:table|tables|figure|fig|section|appendix)\s+[a-z]?\d+(?:\.\d+)*", text):
        blank(*m.span())
    for m in re.finditer(r"(?<=[a-z])-\d+\b", "".join(out)):
        blank(*m.span())
    return "".join(out)


UNIT_AFTER = re.compile(r"\s*(?:%|ms\b|milliseconds?\b|s\b|seconds?\b)")


# Words that make a number a quantity of something only when they stand before a count noun directly: "all runs",
# "these seeds" quantify the noun; they do not count it ("BLEU was 31 all runs" is a value).
NON_COUNT_MODIFIERS = frozenset("all each every both the these those our their its any same other such that this which "
                                "whole entire".split())
# The words that may stand between a metric word and its measured value ("BLEU was 31", "accuracy on the test split
# was 31", "BLEU of 31", "BLEU: 31"): a copula or a verb of reaching, no preposition in front of the number.
VALUE_LINK_LAST = frozenset("was is were are of reached reaches reach achieved achieves achieve obtained obtains attained "
                            "attains gives gave yields yielded overall final average mean".split())


def _value_link(scan, start):
    """True when the number at `start` stands where a measured value of a metric stands (B-108): the nearest
    metric word before it, then only connecting words, ending in a copula or "of" (or nothing but ":" "="),
    no number and no other metric between. "BLEU was 31", "test BLEU: 31", "accuracy on the test split was 31"
    are structures of a value; "accuracy on 1000 examples" and "accuracy over 3 runs" are not."""
    found = [m for v in METRICS.values() for m in _word(v[0].lower()).finditer(scan[:start])]
    if not found:
        return False
    between = scan[max(m.end() for m in found):start]
    words = re.findall(r"[a-z][a-z'-]*", between)
    if re.search(r"[^\s=:,]", re.sub(r"[a-z][a-z'-]*", " ", between)) or number_tokens(between):
        return False
    if any(w not in CONNECTORS and w not in VALUE_LINK_LAST for w in words):
        return False
    return not words or words[-1] in VALUE_LINK_LAST


def _is_count(scan, start, end, percent=False):
    """True when the number at [start, end) is a count ("1000 examples", "1,000 test examples", "3 runs"):
    a whole number, no percent sign (the token keeps it, B-97), no unit after it and a count noun right after
    it, with at most one modifier that is not a preposition (B-90). "61.0% across runs", "61.0% all runs",
    "0.75 all seeds" and "61 ms over runs" are values: a percentage, a decimal or a unit is never a count.
    Being a whole number is not enough to be a count (B-108): a modifier that quantifies the noun ("31 all
    runs") or the place of a measured value ("BLEU was 31") makes it a value, so 31 and 31.0 read alike."""
    token = scan[start:end]
    if percent or "%" in token or "." in token.replace(",", ""):
        return False
    after = scan[end:]
    if UNIT_AFTER.match(after):
        return False
    noun = COUNT_NOUN.match(after)
    if not noun:
        return False
    if (noun.group("modifier") or "").strip() in NON_COUNT_MODIFIERS:
        return False
    return not _value_link(scan, start)


def _value_claims(body, row, skip=()):
    """[(value, splits)] for every number of the sentence that may be a value of the row's metric (B-85, B-88,
    B-89). A number belongs to the nearest metric word before it in the whole sentence (else the nearest
    after it); clause boundaries do not separate them ("Test accuracy: 61.0%", "was, however, 61.0%").
    Its splits are, in order: split phrases between the previous value or the metric and the number
    ("accuracy on the test split was", "...; on test, 60.0%"), a split phrase right after the number
    ("61.0% on validation"), the words that modify the metric, and else the nearest free condition phrase
    before the metric ("On validation, accuracy ..."). Phrases of procedures never count. A number followed
    by a count noun ("1000 examples") is a count, not a value. Numbers bound to a metric inside `skip`
    spans (a list of metrics, read on its own) are left to that reader."""
    scan = _scan_copy(body, row)
    words = [(m.start(), m.end(), k) for k, v in METRICS.items() for m in _word(v[0].lower()).finditer(scan)]
    words.sort()
    numbers = [(value, start, end, percent) for value, percent, start, end in number_tokens(scan)]
    phrases = _split_phrases(scan)
    claims, owned, previous_end = [], set(), {}
    for value, start, end, percent in numbers:
        after = scan[end:]
        if _is_count(scan, start, end, percent):
            continue
        before = [w for w in words if w[1] <= start]
        later = [w for w in words if w[0] >= end]
        metric = before[-1] if before else (later[0] if later else None)
        # B-93: a number that opens a later clause and is followed in that clause by a metric word ("..., while
        # 61.0% was the test accuracy", "compared with 61.0% test accuracy") belongs to that later metric
        if before and later:
            # only when the earlier metric already has a value before this number, and the later metric
            # follows the number at once ("61.0% was the test accuracy", "61.0% test accuracy"); a metric
            # that has no value yet keeps its number ("Test accuracy: 61.0% versus recall: 80.0%") (B-98)
            gap = scan[before[-1][1]:start]
            has_value = any(before[-1][1] <= s2 and e2 <= start for _, s2, e2, _ in numbers)
            link = re.sub(r"^\s*(?:%|ms\b|milliseconds?\b)?", "", scan[end:later[0][0]])
            # B-109: the earlier metric may be named with no value ("Recall was measured, while 61.0% was the test
            # accuracy"); the number then still opens the later claim when a word that starts a claim ("while", "but",
            # ";") stands between them, and not when the earlier metric is only labelled ("Test accuracy: 61.0%")
            opens = has_value and ANCHOR.search(gap) or STRONG_ANCHOR.search(gap)
            if (opens and re.fullmatch(r"\s*(?:(?:was|were|is|are)\s+)?(?:(?:the|our|a|an|average|mean|reported|"
                                       r"final|overall|observed|measured|obtained|actual|" + SPLIT_ALTERNATION +
                                       r"|top-\d+)\s+)*", link)):
                metric = later[0]
        if metric is None:
            if not any(k == row["metric"] for _, _, k in words):
                continue
            metric = next(w for w in words if w[2] == row["metric"])
        if any(x <= metric[0] < y for x, y in skip):
            continue
        if metric[2] != row["metric"]:
            continue
        floor = max([w[1] for w in words if w[1] <= metric[0]] + [e for _, s, e, _ in numbers if e <= metric[0]] + [0])
        lo = previous_end.get(metric, metric[1]) if metric[1] <= start else end
        hi = start if metric[1] <= start else metric[0]
        # B-94: every cue of the claim counts together: split phrases between the metric and the number, a split
        # phrase right after the number and the words that modify the metric. Two different splits in one claim
        # are reported as such (the caller holds it); only without any cue is the condition before it used.
        between = [(a, b, sp) for a, b, sp in phrases if lo <= a and b <= hi and (a, b) not in owned]
        splits = {sp for _, _, sp in between}
        owned |= {(a, b) for a, b, _ in between}
        nxt = re.match(r"\s*(?:%|ms\b|milliseconds?\b)?\s*", after)
        follow = [i for i, (a, b, sp) in enumerate(phrases) if a == end + nxt.end()]
        for i in follow:
            # "on validation and test", "on validation as well as on test", "on the validation set and the test
            # set": every split of the list belongs to the value, in front of it or behind it (B-101, B-111)
            low, high = _split_group(scan, phrases, i)
            splits |= {phrases[j][2] for j in range(low, high + 1)}
            owned |= {phrases[j][:2] for j in range(low, high + 1)}
        splits |= _modifier_splits(scan, metric[0], floor)
        # the condition before the metric ("On test, validation accuracy was 61.0%") is a cue of the same claim
        # when nothing ends the claim between them (a semicolon starts another claim) (B-101)
        # ... and only when no other claim stands between them: another metric, a number or a contrast word
        # ("On test, recall was 80.0%, while validation accuracy was 61.0%" is two claims) (B-111)
        free = [i for i, (a, b, sp) in enumerate(phrases) if b <= metric[0] and (a, b) not in owned
                and ";" not in scan[b:metric[0]]]
        if free and not any(w[0] >= phrases[free[-1]][1] and w[1] <= metric[0] for w in words) \
                and not number_tokens(scan[phrases[free[-1]][1]:metric[0]]) \
                and not CONTRAST.search(scan[phrases[free[-1]][1]:metric[0]]):
            low, high = _split_group(scan, phrases, free[-1])
            group = {phrases[j][2] for j in range(low, high + 1)}
            if not splits or not (group & splits):
                splits |= group
        previous_end[metric] = end
        claims.append((value, splits))
    return claims


def _list_items(listing_text, offset):
    """[(start, metric key)] of the metrics named in a list, with their positions in the sentence."""
    keys = {v[0].lower(): k for k, v in METRICS.items()}
    return [(offset + m.start(), keys[m.group(0)]) for m in re.finditer(METRIC_ALTERNATION, listing_text)]


def _classify_metric_list(body, listing, row, inherited, end=None):
    """The kind of a sentence that names the row's metric in a list with others (B-81, B-86): "test accuracy
    and recall were both 61.0%", "validation recall and test accuracy were 81.0% and 61.0%, respectively",
    "... were not measured". Each item has its own split (the split words right before it, else the split
    before the whole list, else the condition); the row's metric may appear more than once. A shared value,
    or a value placed by "respectively" (with or without a comma), is the value of every item it belongs to;
    anything else that cannot be placed is unreadable. Only when every item of the row's metric is for an
    explicitly different split is the list another split's result."""
    want = split_alias((row.get("conditions") or {}).get("split", "") or "")
    items = _list_items(listing.group(0), listing.start())
    end = len(body) if end is None else end
    # the split of the whole list: words that modify it, and split phrases after it WITHIN its own claim, never
    # those of a later claim (B-100); both together, so two different splits are seen (B-101)
    lead = _modifier_splits(body, listing.start(), 0) | {sp for a, b, sp in _split_phrases(body, listing.end(), end)}
    lead = lead or set(inherited)
    item_splits = []
    for i, (at, key) in enumerate(items):
        floor = items[i - 1][0] + 1 if i else listing.start()
        own = {split_alias(w) for w in re.findall(r"[a-z][a-z-]*", body[floor:at]) if w in SPLIT_TOKENS}
        if i == 0:
            own = own or lead
        item_splits.append(own or lead)
    mine = [i for i, (_, key) in enumerate(items) if key == row["metric"]]
    relevant = [i for i in mine if not (want and item_splits[i] and want not in item_splits[i])]
    if not relevant:
        return "other_split"
    if want and any(len(item_splits[i]) > 1 for i in relevant):
        return "unreadable"                          # one item, two explicit splits
    own_part = body[listing.start():end]             # this list's claim only, not the claims after it (B-92)
    if _denies(own_part, row):
        return "withdrawn"
    clean = _scan_copy(body, row)
    region = clean[listing.end():end]
    values = [v for v, pct, s, e in number_tokens(region) if not _is_count(region, s, e, pct)]
    if not values:
        return "neutral" if not number_tokens(clean[listing.start():end]) else "unreadable"
    wanted = Decimal(row["value"])
    if len(values) == 1:
        placed = [values[0]] * len(relevant)
    elif re.search(r"\brespectively\b", own_part) and len(values) == len(items):
        placed = [values[i] for i in relevant]
    else:
        return "unreadable"
    return "competing" if any(v != wanted for v in placed) else "unreadable"


def _note_kind(content, row, depth, outer_metric=False):
    """The kind of a parenthetical remark (B-87): a statistical or locating note is nothing; anything that
    names the row's metric, refers to the value or denies something is read as a sentence of its own, to a
    limited depth (deeper notes are unreadable)."""
    wanted = Decimal(row["value"])
    if not content.strip() or (_group_ok(content, wanted) and not _word(METRICS[row["metric"]][0].lower()).search(content)):
        return None
    if depth >= MAX_NOTE_DEPTH:
        return "unreadable"
    # B-91/B-99: each part of the note (split at ";" and at commas that are not in a number) is read on its
    # own: a part that leaves out the metric ("test: 60.0%", "60.0% on test", "test: not measured") is about the
    # metric of the sentence around it and is read with that metric, whatever other parts say about other
    # metrics; a part that names a metric is read as it is.
    kinds, parts = [], []
    for part in NOTE_PARTS.split(content):
        if not part.strip():
            continue
        names = any(_word(v[0].lower()).search(part) for v in METRICS.values())
        if parts and not names and not parts[-1][1]:
            parts[-1] = (parts[-1][0] + ", " + part, False)      # consecutive parts without a metric go together
        else:
            parts.append((part, names))
    for part, names_metric in parts:
        if not names_metric and _group_ok(part, wanted):
            continue
        if names_metric:
            # B-112: a part that names a metric after something else that is not a note ("test: 60.0% as well as
            # recall: 80.0%") joins two claims by a word that is not a separator; the first one must not be
            # cleared by the metric of the second
            first = min(m.start() for v in METRICS.values() for m in _word(v[0].lower()).finditer(part))
            lead = part[:first]
            if lead.strip() and not _group_ok(lead, wanted) and (
                    number_tokens(lead) or _denies(lead, row)
                    or (re.search(r"\b" + SPLIT_ALTERNATION + r"\b", lead)
                        and any(w not in PRE_METRIC for w in re.findall(r"[a-z][a-z'-]*", lead)))):
                kinds.append("unreadable")
                continue
        if not names_metric and outer_metric and (number_tokens(part) or _denies(part, row)) and (
                re.search(r"\b" + SPLIT_ALTERNATION + r"\b", part) or _denies(part, row)):
            kind = classify_sentence(METRICS[row["metric"]][0] + " " + part, row, depth + 1)
            kinds.append("unreadable" if kind in ("unrelated", "other_metric", "neutral") else kind)
        else:
            kinds.append(classify_sentence(part, row, depth + 1))
    for kind in HOLD_ORDER:
        if kind in kinds:
            return kind
    whole = classify_sentence(content, row, depth + 1)
    return whole if whole not in ACCEPTED_KINDS else (kinds[0] if kinds else whole)


def classify_sentence(sentence, row, depth=0):
    """One kind for one sentence about the row's value, used by the check of the next sentence and by the
    conflict check over the finding and every passage alike (B-73 to B-89):
      affirms      a plain measurement of this value (confirming_tokens over the whole sentence);
      confirms     a sentence about the value in plain confirming words ("This result is correct.");
      other_split  every claim about the row's metric is for an explicitly different split;
      other_metric / unrelated   another metric, or nothing about the metric or the value;
      neutral      the metric named, with no value, no denial and no hedge;
      corrected, withdrawn, competing, qualified, about_value, unreadable   see CONFLICT_REASONS.
    Three readings are combined, and the sentence holds when any of them holds:
      1. values (_value_claims): every number that may be a value of the row's metric, bound across clause
         boundaries, with the split of its own claim; another value under the same or an unknown split is
         competing, the same value outside a plain measurement is qualified, another split is other_split;
      2. clauses (CLAIM_BOUNDARY, outside parentheses): denials, hedges and statements about the value,
         each with the splits of its own metric words;
      3. notes in parentheses (_note_kind), read as sentences of their own.
    An accepted reading never lifts the hold of another. A sentence that cannot be read is never taken as
    "no conflict"."""
    text, body = _judgement_copy(sentence)
    if not body.strip(" .!?;:,"):
        return "unrelated"
    if CORRECTION.search(body):
        return "corrected"
    if depth == 0 and confirming_tokens(text, row, follow=False):
        return "affirms"
    own_word = _word(METRICS[row["metric"]][0].lower())
    want = split_alias((row.get("conditions") or {}).get("split", "") or "")
    wanted = Decimal(row["value"])
    listings = [m for m in METRIC_LIST.finditer(body) if own_word.search(m.group(0))]
    spans = [m.span() for m in listings]
    kinds, condition, about_metric = [], set(), False
    outside = re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)", " ", body)
    # 3. notes
    for content in re.findall(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", body):
        kind = _note_kind(content, row, depth, bool(own_word.search(outside)))
        if kind is not None:
            if kind not in ("other_metric", "unrelated"):
                about_metric = True
            kinds.append(kind)
    # 1. values
    for value, splits in _value_claims(body, row, spans):
        about_metric = True
        if want and splits and want not in splits:
            kinds.append("other_split")
        elif want and len(splits) > 1:
            kinds.append("unreadable")              # one claim, two explicit splits (B-94)
        elif value != wanted:
            kinds.append("competing")
        else:
            kinds.append("qualified")
    # 2. clauses
    scan = _scan_copy(body, row)
    clause_list = _top_level_clauses(body, spans)
    any_metric = re.compile(r"\b" + METRIC_ALTERNATION + r"\b")

    def claim_end(index):
        """Where the claim of a list ends: at the next clause that names a metric, holds a list or states a
        condition, so the list's values after a colon or ", respectively" stay with it and the next claim, with
        its own condition, does not (B-92, B-100). A clause that only states the value of the list ("Test accuracy
        and recall: 61.0% on test") belongs to the list: it begins with the number, and no number has been given
        yet (B-110)."""
        stated = bool(number_tokens(clause_list[index][1]))
        for _, later, start in clause_list[index + 1:]:
            if any_metric.search(later) or any(start <= m.start() < start + len(later) for m in listings):
                return start
            if _split_phrases(later) or any(w in SPLIT_TOKENS for w in re.findall(r"[a-z][a-z-]*", later)):
                if not stated and re.match(r"\s*(?:(?:both|each|all|respectively)\s+)?[-+\u2212]?\d", later):
                    stated = True        # the value clause of the list, with its own split
                    continue
                return start             # a condition clause starts the next claim ("; on validation, ...") (B-100)
            stated = stated or bool(number_tokens(later))
        return len(body)
    for index, (boundary, clause, at) in enumerate(clause_list):
        words = [re.sub(r"[^a-z0-9'-]", "", w) for w in clause.split()]
        words = [w for w in words if w]
        first = words[0] if words else ""
        found = list(own_word.finditer(clause))
        referring = _referring(clause.strip(), row)
        inside = [m for m in listings if at <= m.start() < at + len(clause)]
        if inside:
            about_metric = True
            for m in inside:
                nxt = [x.start() for x in listings if x.start() > m.start()]
                kinds.append(_classify_metric_list(body, m, row, condition, min([claim_end(index)] + nxt)))
            continue
        if found:
            about_metric = True
            occurrence = []
            for m in found:
                position = at + m.start()
                names = {sp for a, b, sp in _split_phrases(scan, at, at + len(clause))} if len(found) == 1 else set()
                names |= _modifier_splits(scan, position, 0)
                occurrence.append(names or set(condition))
            relevant = [n for n in occurrence if not (want and n and want not in n)]
            if not relevant:
                kinds.append("other_split")
                continue
            if _denies(clause, row):
                kinds.append("withdrawn")
                continue
            # bounds are read where the numbers' roles are known: "over 3 runs" is a count of runs (B-95)
            if BOUND.search(re.sub(r"\([^()]*\)", " ", scan[at:at + len(clause)])):
                kinds.append("competing")
                continue
            groups = re.findall(r"\(([^()]*)\)", clause)
            if any(number_tokens(g) and not _group_ok(g, wanted) for g in groups) or FRAMING.search(clause) \
                    or QUALIFIERS.search(clause):
                kinds.append("unreadable")
                continue
            kinds.append("neutral")
            continue
        if referring or (_referring(clause, row, anywhere=True) and _denies(clause, row)):
            about_metric = True
            kinds.append("withdrawn" if _denies(clause, row) else "confirms" if _plain_comment(clause.strip())
                         else "about_value")
            continue
        if any(_word(v[0].lower()).search(clause) for k, v in METRICS.items() if k != row["metric"]):
            kinds.append("other_metric")
            continue
        procedural = first in PROCEDURAL
        concessive = first in CONCESSIVE or boundary in CONCESSIVE
        if not procedural and not concessive:
            names = {sp for _, _, sp in _split_phrases(clause)} | {split_alias(w) for w in words if w in SPLIT_TOKENS}
            if names:
                condition = names
        if concessive:
            kinds.append("context_ok" if not any(v == wanted for v, _, _, _ in number_tokens(clause)) else "unreadable")
        elif _denies(clause, row) or FRAMING.search(clause) or QUALIFIERS.search(clause):
            kinds.append("context_hold")
        else:
            kinds.append("context_ok")
    if not about_metric:
        return "other_metric" if "other_metric" in kinds else "unrelated"
    kinds = ["unreadable" if k == "context_hold" else k for k in kinds]
    for kind in HOLD_ORDER:
        if kind in kinds:
            return kind
    for kind in ("other_split", "confirms", "neutral", "other_metric"):
        if kind in kinds:
            return kind
    return "unrelated"


def _following_ok(following, row=None):
    """True when the sentence after the value's sentence is of an accepted kind (classify_sentence)."""
    stop = SENTENCE_END.search(following)
    nxt = following[:stop.end()] if stop else following
    return row is None or classify_sentence(nxt, row) in ACCEPTED_KINDS


def _competes(visible, row, wanted):
    """True when the sentence states the same metric with ANOTHER value, before or after this one
    ("accuracy was 61.0% and accuracy was 74.8%", "accuracy was 61.0%, accuracy was 74.8%"). Each place
    where the metric word is followed, through plain connecting words only, by a number is read; the
    conclusion does not depend on which of the values is the one being confirmed (B-54)."""
    for m in _word(METRICS[row["metric"]][0].lower()).finditer(visible):
        rest = visible[m.end():]
        numbers = number_tokens(rest)
        if not numbers:
            continue
        value, _, begin, _ = numbers[0]
        between = rest[:begin]
        if (all(w in CONNECTORS for w in re.findall(r"[a-z][a-z'-]*", between))
                and not re.search(r"[^\s=:,]", re.sub(r"[a-z][a-z'-]*", " ", between)) and value != wanted):
            return True
    return False


# What may follow the number inside its clause for the value to stay a plain measurement.
TAIL_OK = CONNECTORS | frozenset("for with by across all runs seeds observed measured reported recorded".split())
CONCESSIVE = frozenset(("although", "though", "while", "whilst", "whereas"))
STATISTICAL_REMARK = re.compile(r"\bnot\s+(?:statistically\s+)?(?:significant|significantly|different)\b")


def _different_number(rest, wanted):
    """True when the text starts with a number that is not the value being confirmed ("not 70.1%"
    contrasts two values; "not 74.8%" denies this one)."""
    m = re.match(r"\s*([-+\u2212]?\d[\d.,]*)", rest)
    if not m:
        return False
    try:
        return Decimal(m.group(1).replace(",", "").replace("\u2212", "-").rstrip(".")) != wanted
    except InvalidOperation:
        return False


def _flagged(span, wanted=None):
    """True when the span holds a negation, a denial or a qualifier (target, required, ...). A negation
    followed at once by a number that is not `wanted` ("not 70.1%") contrasts two values."""
    if DENIAL.search(span) or QUALIFIERS.search(span):
        return True
    for m in NEGATION.finditer(span):
        if wanted is not None and _different_number(span[m.end():], wanted):
            continue
        return True
    return False


METRIC_START = re.compile(r"\s*(?:an?\s+|the\s+)?(?:accuracy|error rate|precision|recall|f1 score|auc|bleu|latency)\b")


M_PIECE = re.compile(r"\s*(?:an?\s+|the\s+)?(?P<metric>accuracy|error rate|precision|recall|f1 score|auc|bleu|latency)\b"
                     r"(?P<mid>[^0-9+\-\u2212]*?)\s*(?P<number>[-+\u2212]?\d[\d.,]*)\s*(?P<unit>%|ms\b|milliseconds?\b)?"
                     r"(?P<rest>.*)$", re.S)


def _later_ok(later, row):
    """True when everything after the number's clause is one of the few whole structures that cannot
    change what the number means (B-45, B-49). Each later clause is read as a whole; anything else, such
    as a correction, a bound, the same metric again or an unreadable statement, is left to a person.
      ", which was/is not (statistically) significant/different"
      ", not <a number other than the value>"
      "and <a statement of ANOTHER metric>": the metric word, plain connecting words, one number with its
          unit, and a plain trailer (TAIL_OK words only, no further number); no negation, denial,
          qualifier or bound anywhere in it.
    `later` starts at the first boundary. Parentheses were dealt with by the caller, for the whole
    sentence."""
    wanted = Decimal(row["value"])
    own_metric = METRICS[row["metric"]][0].lower()
    pieces = re.split("(" + CLAUSE_END.pattern + ")", later)
    if pieces[0].strip(" .!?"):
        return False
    for i in range(1, len(pieces), 2):
        boundary, piece = pieces[i], (pieces[i + 1] if i + 1 < len(pieces) else "")
        body = piece.strip(" .!?")
        if not body:
            continue
        if boundary == "which" and re.fullmatch(r"(?:was|is|were|are)\s+not\s+(?:statistically\s+)?"
                                               r"(?:significant|different)", body):
            continue
        if boundary == "," and re.fullmatch(r"not\s+[-+\u2212]?\d[\d.,]*\s*%?", body) and _different_number(body[3:], wanted):
            continue
        if boundary == "and":
            m = M_PIECE.match(piece.rstrip(" .!?"))
            if m and m.group("metric") != own_metric:
                mid = re.findall(r"[a-z][a-z'-]*", m.group("mid"))
                trailer = m.group("rest")
                if (all(w in CONNECTORS for w in mid) and not re.search(r"[^\s=:,]", re.sub(r"[a-z][a-z'-]*", " ", m.group("mid")))
                        and not number_tokens(trailer) and all(w in TAIL_OK for w in re.findall(r"[a-z][a-z'-]*", trailer))
                        and not _flagged(piece) and not BOUND.search(m.group("mid"))
                        and not RANGE_AFTER.match(piece[m.end("number"):]) and not LIST_AFTER.match(piece[m.end("number"):])):
                    continue
        return False
    return True


FRAMING = re.compile(r"\b(?:that|whether|if|assum\w*|hypothes\w*|suppos\w*|believ\w*|expect\w*|predict\w*|"
                     r"estimat\w*|guess\w*|claim\w*|speculat\w*|conjectur\w*|imagin\w*|hop(?:e|ed|es|ing)|"
                     r"incorrect\w*|erroneous\w*|wrong\w*|mistak\w*|would|could|might|should|may|unmeasured)\b")


def _earlier_ok(earlier, row, wanted):
    """True when every clause before the value's clause is one that cannot turn the value into
    something other than a reported measurement (see confirming_tokens, step 3)."""
    pieces = re.split("(" + CLAUSE_END.pattern + ")", earlier)
    boundary = ""
    own_metric = METRICS[row["metric"]][0].lower()
    for i, piece in enumerate(pieces):
        if i % 2 == 1:
            boundary = piece
            continue
        piece = re.sub(r"\band\s*$", " ", piece)          # the "and" that joins the value's clause
        words = [re.sub(r"[^a-z0-9'-]", "", w) for w in piece.split()]
        words = [w for w in words if w]
        if not words:
            continue
        if boundary in CONCESSIVE or words[0] in CONCESSIVE:
            # a concession about something else is fine; one about this value or its metric is not (B-69)
            rest = " ".join(words[1:] if words[0] in CONCESSIVE else words)
            if (_referring(rest, row) or _word(own_metric).search(piece)
                    or any(v == wanted for v, _, _, _ in number_tokens(piece))):
                return False
            continue
        if _flagged(piece, wanted) or FRAMING.search(piece):
            # B-69: a procedure does not excuse what follows it in the same clause ("After tuning we
            # assumed that"); an assumption, a claim of error or a hedge stops confirmation
            return False
        if words[0] in PROCEDURAL:
            continue
        if all(w in LEAD_OK or re.search(r"\d", w) for w in words):
            continue
        # a plain statement of ANOTHER metric, possibly after a plain introduction ("Example A report an
        # accuracy of 74.8%" before "a recall of 70.1%")
        metric = re.search(r"\b(?:accuracy|error rate|precision|recall|f1 score|auc|bleu|latency)\b", piece)
        if metric and metric.group(0) != own_metric and not BOUND.search(piece):
            lead = [re.sub(r"[^a-z0-9'-]", "", w) for w in piece[:metric.start()].split()]
            m = M_PIECE.match(piece[metric.start():])
            if (m and all(not w or w in LEAD_OK or re.search(r"\d", w) for w in lead)
                    and all(w in CONNECTORS for w in re.findall(r"[a-z][a-z'-]*", m.group("mid")))
                    and not number_tokens(m.group("rest"))
                    and all(w in TAIL_OK for w in re.findall(r"[a-z][a-z'-]*", m.group("rest")))):
                continue
        return False
    return True


def confirming_tokens(text, row, follow=True):
    """[(start, end)] of the numbers in `text` that state this row's value as a plain measured result
    (fixes B-7, B-20, B-25, B-30, B-35, B-39). The accepted structure, in one sentence:

        [clause start] [article or split word] METRIC [connecting words] NUMBER UNIT
        [plain trailer] [benign parentheses] [statistical remark or "not <number>"]

    - the metric word is a whole word; between it and the number only CONNECTORS and "= : ,";
    - the trailer after the number, up to the clause end (comma, semicolon, colon, "but", "while",
      "which" and the like), holds only TAIL_OK words: no number, no range, no bound, no word that
      is not on the list ("was the target", "was required", "to 81.2%" stop here);
    - a parenthesis next to the number is read, not ignored: it may hold only a statistical or locating
      remark (GROUP_OK); "(a lower bound)", "(target only, not achieved)" stop here;
    - no negation, denial or qualifier in the clause, nor in an earlier clause unless that clause is
      introduced by although/though/while/whereas, nor in a later clause unless it is a statistical
      remark ("which was not significant") or "not <number>";
    - the unit after the number is the row's (a percent sign for "%", "ms" or "milliseconds" for "ms").
    Anything else is not confirmed, which means a person decides. Offsets are in the NFKC-normalised
    text. The structure is read in the source text itself, so a shorter quotation cannot hide it."""
    text = unicodedata.normalize("NFKC", text)
    metric_words = {k: v[0].lower() for k, v in METRICS.items()}
    wanted = Decimal(row["value"])
    ends = [m.end() for m in SENTENCE_END.finditer(text)]
    found = []
    for value, percent, start, end in number_tokens(text):
        if value != wanted or percent != (row["unit"] == "%"):
            continue
        after = text[end:end + 200].lower()
        if row["unit"] == "ms":
            unit = MS_UNIT.match(after)
            if not unit:
                continue
            after = after[unit.end():]              # what follows the unit decides ranges and bounds (B-35)
        elif OTHER_UNIT.match(after):
            continue
        if BOUND_AFTER.match(after) or RANGE_AFTER.match(after) or LIST_AFTER.match(after):
            continue
        sentence_start = max([0] + [e for e in ends if e <= start])
        sentence_end = min([e for e in ends if e > start] + [len(text)])
        if any(c.isalpha() and not c.isascii() for c in text[sentence_start:sentence_end]):
            continue                                # the structure is read in English only; others go to a person
        if "?" in text[sentence_start:sentence_end]:
            continue                                # a question states no result (B-54)
        if follow and not _following_ok(text[sentence_end:], row):
            continue                                # the next sentence takes a value back or qualifies it (B-54, B-59)
        # Where the unit ends (for "ms" the number token stops before the unit).
        number_end = end + (MS_UNIT.match(text[end:end + 200].lower()).end() if row["unit"] == "ms" else 0)
        visible, groups = _visible(text[sentence_start:sentence_end], start - sentence_start, number_end - sentence_start)
        visible = visible.lower()
        if _competes(visible, row, wanted):
            continue
        at, to = start - sentence_start, number_end - sentence_start
        prefix = visible[:at]
        positions = list(_word(metric_words[row["metric"]]).finditer(prefix))      # the nearest one, at any distance
        if not positions:
            continue
        metric_at = positions[-1].start()
        between = prefix[positions[-1].end():]
        words = re.findall(r"[a-z][a-z'-]*", between)
        others = [w for k, w in metric_words.items() if k != row["metric"] and _word(w).search(between)]
        residue = re.sub(r"[a-z][a-z'-]*", " ", between)
        if (others or number_tokens(between) or BOUND.search(between) or any(w not in CONNECTORS for w in words)
                or re.search(r"[^\s=:,]", residue)):
            continue
        # (the metric word is part of the text searched, so an "and" that introduces it is a boundary)
        boundaries = [m.end() for m in CLAUSE_END.finditer(prefix[:positions[-1].end()]) if m.end() <= metric_at]
        clause_start = boundaries[-1] if boundaries else 0
        # Everything before the metric word in its clause must be a plain way of introducing a reported
        # value (articles, split words, "we report", ...); "it is incorrect that", "we assumed that",
        # "the hypothesis was that", "the target" are not (B-59).
        lead = [re.sub(r"[^a-z0-9'-]", "", w) for w in prefix[clause_start:metric_at].split()]
        if any(w and not (w in LEAD_OK or re.search(r"\d", w)) for w in lead):
            continue
        tail = visible[to:]
        cut = CLAUSE_END.search(tail)
        own_tail = tail[:cut.start()] if cut else tail
        clause_end = to + len(own_tail)
        later = tail[len(own_tail):]
        # (1) the clause itself: before the metric word, and the trailer after the number
        if _flagged(prefix[clause_start:metric_at]) or BOUND.search(prefix[clause_start:metric_at]):
            continue
        trailer = re.sub(r"\bnot\s+([-+\u2212]?\d[\d.,]*)\s*%?",
                         lambda m: " " if _different_number(m.group(1), wanted) else m.group(0), own_tail)   # "74.8% not 70.1%"
        trailer = re.sub(r"\b(?:table|figure|fig|section|appendix)\s+[a-z]?\d+(?:\.\d+)*", " ", trailer)  # a location
        if (number_tokens(trailer) or any(w not in TAIL_OK for w in re.findall(r"[a-z][a-z'-]*", trailer))
                or _flagged(trailer, wanted)):
            continue
        # (2) every parenthetical remark of the sentence must be a statistical or locating note: a
        # remark in a later clause can take back a number as well as one next to it
        if any(not _group_ok(content, wanted) for o, c, content in groups):       # every group of the sentence
            continue
        # (3) earlier clauses of the sentence: a negation, denial or qualifier is accepted only in a clause
        # that a concessive word introduces ("Although B did not use pretraining, ...")
        # B-64: every earlier clause of the sentence is read, not only the metric's own: each must be a
        # condition or a plain introduction (LEAD_OK words: "On the test split", "For validation", "In
        # Table 2"), a procedural clause ("After tuning on the dev set"), a concessive clause ("Although
        # B did not use pretraining"), or a plain statement of another metric. A clause such as "We
        # assumed that", "The hypothesis was that", "It is incorrect that" or "The following statement is
        # incorrect:" keeps the value from being confirmed however the clauses are punctuated.
        if not _earlier_ok(prefix[:clause_start], row, wanted):
            continue
        # (4) later clauses: only the structures of _later_ok; a correction, a bound, another value or any
        # unknown statement after the number is left to a person
        if not _later_ok(later, row):
            continue
        found.append((start, end))
    return found


def quote_confirms(quote, row):
    """True when a quotation states this row's value (see confirming_tokens)."""
    return bool(confirming_tokens(quote, row))


PROCEDURAL = frozenset("after before when once since following during by using having tuned trained tuning training".split())
SPLIT_TOKENS = frozenset(("train", "training", "dev", "development", "validation", "val", "test", "held-out"))


SPLIT_PHRASE = re.compile(r"\b(?:on|in|for|over)\s+(?:the\s+)?(train|training|dev|development|validation|val|test|held-out)"
                          r"(?![\w-])(?:\s+(?:split|set|data))?")


def _clause_of(text, start, row):
    """(sentence, clause start, metric position, number position, clause end) for the value at `start`,
    in the sentence with parentheses that do not hold the number blanked, lower case; or None. The metric
    word is the nearest one before the number at any distance (spaces and notes do not move it, B-58)."""
    ends = [m.end() for m in SENTENCE_END.finditer(text)]
    sentence_start = max([0] + [e for e in ends if e <= start])
    sentence_end = min([e for e in ends if e > start] + [len(text)])
    at = start - sentence_start
    visible, _ = _visible(text[sentence_start:sentence_end], at, at + 1)
    visible = visible.lower()
    found = list(_word(METRICS[row["metric"]][0].lower()).finditer(visible[:at]))
    if not found:
        return None
    metric = found[-1]
    bounds = [m.end() for m in CLAUSE_END.finditer(visible[:metric.end()]) if m.end() <= metric.start()]
    clause_start = bounds[-1] if bounds else 0
    cut = CLAUSE_END.search(visible, at)
    return visible, clause_start, metric, at, cut.start() if cut else len(visible)


def _phrase_names(span):
    """The splits of the split phrases in a span, with the items of a list that continues a phrase ("on validation
    and test") (B-111)."""
    names = set()
    for m in SPLIT_PHRASE.finditer(span):
        names.add(split_alias(m.group(1)))
        y = m.end()
        while True:
            item = SPLIT_ITEM.match(span, y)
            if not item or MODIFIES_METRIC.match(span, item.end()):
                break
            names.add(split_alias(item.group(1)))
            y = item.end()
    return names


def direct_split(text, start, row):
    """The evaluation splits a value is attached to (B-53, B-58): split words among the words that modify
    the metric in its clause ("validation top-1 accuracy"), and a split phrase between the metric and
    the number or after the number in the same clause ("accuracy on validation was", "accuracy was 74.8%
    on validation"). Empty when the value has none of its own. Spaces, notes in parentheses and the
    distance between the words do not change it."""
    found = _clause_of(unicodedata.normalize("NFKC", text), start, row)
    if found is None:
        return set()
    visible, clause_start, metric, at, clause_end = found
    lead = [re.sub(r"[^a-z0-9'-]", "", w) for w in visible[clause_start:metric.start()].split()]
    names = {split_alias(w) for w in lead if w in SPLIT_TOKENS}
    for span in (visible[metric.end():at], visible[at:clause_end]):
        names |= _phrase_names(span)
    names |= split_names(visible[clause_start:clause_end])
    return names


def stated_splits(text, start, row):
    """(splits named in the value's sentence outside procedural clauses, whether any split is named only in
    a procedural clause such as "After tuning on the test set,"). A split that only a procedural clause
    names describes how the work was done, not the value's condition (B-58)."""
    found = _clause_of(unicodedata.normalize("NFKC", text), start, row)
    sentence = found[0] if found else ""
    pieces = re.split("(" + CLAUSE_END.pattern + ")", sentence)
    stated, procedural, boundary = set(), set(), ""
    for i, piece in enumerate(pieces):
        if i % 2 == 1:
            boundary = piece
            continue
        names = split_names(piece) | _phrase_names(piece)
        lead = (piece.split() or [""])[0]
        own = _word(METRICS[row["metric"]][0].lower()).search(piece)
        if not own and any(_word(v[0].lower()).search(piece) for k, v in METRICS.items() if k != row["metric"]):
            continue                    # the condition of another metric's claim ("recall on test was 60.0%") (B-102)
        if lead in PROCEDURAL or boundary in ("while", "although", "though", "whereas"):
            procedural |= names
        else:
            stated |= names
    return stated, bool(procedural - stated)


def source_conflict_detail(named_texts, row):
    """The first sentence, in any of the texts, of a kind that holds the value (classify_sentence), as
    {"where": "finding" | "passage N", "kind": <kind>}, or None (B-68, B-73 to B-78). Every sentence of
    every text is read by the same rule, so the order of the texts, the order of the sentences, a sentence
    in between, a reference mark or a statistical note change nothing."""
    for name, raw in named_texts:
        text = unicodedata.normalize("NFKC", raw)
        bounds = [0] + [m.end() for m in SENTENCE_END.finditer(text)] + [len(text)]
        for x, y in zip(bounds, bounds[1:]):
            kind = classify_sentence(text[x:y], row)
            if kind not in ACCEPTED_KINDS:
                return {"where": name, "kind": kind}
    return None


def source_conflict(named_texts, row):
    """The conflict of source_conflict_detail as "<where>: <reason>", or None."""
    found = source_conflict_detail(named_texts, row)
    return None if found is None else f"{found['where']}: {CONFLICT_REASONS[found['kind']]}"


def quote_verdict(quote, texts, row):
    """How the evaluation split of a confirmed value reads in the verified text (fixes B-10, B-14).

    The sentence that holds the confirmed number is located by the number's own position, not by
    where the quotation starts, so a quotation of several sentences is judged by the sentence that
    states the value. Every place where the quotation occurs, and every confirming number in it, is
    judged separately. Results:
      "consistent"    every such sentence names only the row's split;
      "unstated"      no sentence names a split (the person confirms it);
      "contradictory" every such sentence names splits and none is the row's split (refused);
      "ambiguous"     anything else: a sentence naming several splits, other sentences of the
                      quotation naming a split when the value's own sentence names none, conflicting
                      occurrences (no machine confirmation; waits for a person);
      "unlocated"     the quotation or its number cannot be found in the verified text."""
    needle = unicodedata.normalize("NFKC", quote)
    want = split_alias(row["conditions"].get("split", "")) if row["conditions"].get("split") else None
    if want is None:
        return "unstated"           # a value without a split is refused where it is used (source_condition_missing)
    verdicts = []
    for t in texts:
        text = unicodedata.normalize("NFKC", t)
        bounds = [0] + [m.end() for m in re.finditer(r"[.!?](?=\s)", text)] + [len(text)]
        spans = [(x, y) for x, y in zip(bounds, bounds[1:]) if y > x]
        position = text.find(needle)
        # B-20: the numbers are found in the source text itself, so a quotation that starts after a
        # negation or a metric word cannot hide it.
        in_text = confirming_tokens(text, row)
        while position >= 0:
            end = position + len(needle)
            tokens = [(s, e) for s, e in in_text if position <= s and e <= end]
            if not tokens:
                verdicts.append("unlocated")        # an occurrence that does not state the value
            covered = [(x, y) for x, y in spans if x < end and y > position]
            for s, e in tokens:
                own = next(((x, y) for x, y in spans if x <= s < y), None)
                if own is None:
                    verdicts.append("unlocated")
                    continue
                direct = direct_split(text, s, row)
                if direct:                      # the value's own split decides (B-53, B-58)
                    if want not in direct:
                        verdicts.append("contradictory")
                        continue
                    stated, _ = stated_splits(text, s, row)
                    verdicts.append("ambiguous" if (direct | stated) - {want} else "consistent")
                    continue
                # B-63: the conditions of the value are the splits its sentence names OUTSIDE procedural
                # clauses, with or without "split/set/data" ("On validation," "For test,"). A split that a
                # procedural clause names is left out here and is not brought back later.
                stated, procedural_only = stated_splits(text, s, row)
                others = set().union(*[split_names(text[x:y]) | _phrase_names(text[x:y].lower())
                                       for x, y in covered if (x, y) != own])
                if stated:
                    verdicts.append("consistent" if stated == {want} else "ambiguous" if want in stated
                                    else "contradictory")
                elif procedural_only:
                    verdicts.append("ambiguous")    # a split only in a procedural clause is not the value's
                else:
                    verdicts.append("ambiguous" if others else "unstated")
            position = text.find(needle, position + 1)
    if not verdicts:
        return "unlocated"
    kinds = set(verdicts)
    if kinds == {"contradictory"}:
        return "contradictory"
    for kind in ("unlocated", "ambiguous", "contradictory"):
        if kind in kinds:
            return "ambiguous" if kind != "unlocated" else "unlocated"
    return "consistent" if kinds == {"consistent"} else "unstated"


# ---------------------------------------------------------------------------------------------
# Evidence (section 2.1). Values always come from the case's files, never from the person's text.

def canonical_candidate_id(value):
    """The one form of a Scholar identifier used to list, compare and look up candidates (B-15),
    or None when it is not a supported identifier. The scheme is one of doi, arxiv, pmid, openalex
    and the rest must match that scheme's own format; the result is "scheme:rest" in lower case.
    Case carries no meaning in a DOI, an arXiv number or an OpenAlex work id, so "DOI:10.1/X" and
    "doi:10.1/x" are one identifier. A version suffix (arXiv "v2") is kept: another version is
    another identifier. Only characters safe to print are accepted."""
    import metadata_check
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z]+:[A-Za-z0-9._/:-]{1,120}", value):
        return None
    scheme, _, rest = value.casefold().partition(":")
    if scheme not in metadata_check.FORMATS or re.fullmatch(metadata_check.FORMATS[scheme], rest) is None:
        return None
    return f"{scheme}:{rest}"


def link_identifier(url):
    """The canonical public identifier a result link names, by the rules scholar.compare uses: doi.org,
    arXiv, PubMed and OpenAlex links (metadata_check._url_id) and a DOI in a publisher path, with the
    percent-encoding undone ("10.0000%2Ffail1"). None when the link names no identifier or is not a
    valid link."""
    import metadata_check
    import scholar
    from urllib.parse import unquote, urlsplit
    try:
        kind, target = metadata_check._url_id(url)
        if kind is None:
            found = scholar.DOI_IN_PATH.findall(unquote(urlsplit(url).path))
            kind, target = ("doi", found[-1]) if found else (None, None)
    except (ValueError, TypeError, AttributeError):
        return None
    if not kind or kind not in metadata_check.FORMATS:
        return None
    target = target.casefold().rstrip("/")
    return f"{kind}:{target}" if re.fullmatch(metadata_check.FORMATS[kind], target) else None


def record_schemes(record):
    """The identifier schemes the cited source's record states, read as metadata_check reads them."""
    found = record_identifiers(record)
    return set(found or {})


def version_relation(kind, a, b):
    """match, version_mismatch or mismatch for two identifier values of one scheme. Only arXiv has
    versions. A version that is missing on either side claims nothing and is compatible with any
    version (B-41); two different explicit versions of one arXiv number are "version_mismatch", which
    is not the same as two different papers."""
    import scholar
    if kind != "arxiv":
        return scholar._same_id(kind, a, b)
    (base_a, ver_a), (base_b, ver_b) = (re.fullmatch(r"(.+?)(v\d+)?", x.casefold().rstrip("/")).groups() for x in (a, b))
    if base_a != base_b:
        return "mismatch"
    return "version_mismatch" if ver_a and ver_b and ver_a != ver_b else "match"


def record_identifiers(record):
    """The cited source record's identifiers, normalised by metadata_check.identifiers, the rule the
    bibliographic check uses (B-57): "2301.12345v2", "arxiv:2301.12345v2", an arXiv abs or pdf link and
    the same text with spaces around it are one identifier. None when the record cannot be read that way
    (then no identifier of the record is used to excuse a difference)."""
    import metadata_check
    try:
        return metadata_check.identifiers(record)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def record_identifier(record, kind):
    """The cited source record's identifier of one scheme, normalised (see record_identifiers)."""
    found = record_identifiers(record)
    return None if found is None else found.get(kind)


def classify_candidate(row, record):
    """(class, canonical id) of a challenge-search result against the cited source (B-27, B-31, B-36).
    Identifiers are compared by scholar.compare, which also knows every identifier the source record
    carries (a DOI and a PubMed id of one paper are both "the cited source").
      "unlisted"  the identifier is not a supported one: counted, held;
      "own"       the identifier is one of the cited source's and its link does not name another paper;
      "clash"     the identifier and the link name different papers, which is concluded only from two
                  different values of the SAME identifier scheme: counted, held, never a duplicate;
      "version"   the same paper at two explicit versions (an arXiv "v1" and "v2" in the identifier and
                  the link, or in the identifier and the cited source): listed so that it can be judged,
                  but the version difference is reported and held whatever the judgement. A missing
                  version claims nothing and is compatible with any version;
      "other"     any other candidate. Different schemes alone prove nothing: a PubMed id on a link that
                  names the cited DOI may or may not be the cited paper, so it stays a listed candidate
                  that a person judges (the judgement is kept under its own identifier).
    A link that names no identifier (a publisher page) is not a contradiction."""
    import scholar
    cid = canonical_candidate_id(row.get("id"))
    if cid is None:
        return "unlisted", None
    scheme, value = cid.split(":", 1)
    try:
        verdict = scholar.compare(row, record)
    except Exception:
        verdict = None
    # arXiv versions (B-41, B-46). scholar.compare reads a missing version on the record as a mismatch
    # against a versioned candidate; here a missing version claims nothing. The explicit arXiv
    # identifiers are compared pair by pair: the candidate's id and the cited record, the candidate's
    # link and the cited record, and the candidate's id and its own link. Another identifier scheme
    # on the candidate does not hide a version difference that its link or id shows.
    mine = record_identifier(record, "arxiv")
    linked = link_identifier(row.get("url"))
    link_value = linked.split(":", 1)[1] if linked and linked.startswith("arxiv:") else None
    relations = [version_relation("arxiv", mine, value) if mine and scheme == "arxiv" else None,
                 version_relation("arxiv", mine, link_value) if mine and link_value else None,
                 version_relation("arxiv", value, link_value) if scheme == "arxiv" and link_value else None]
    # B-67: when the candidate's own identifier and its link name two different papers, that is the
    # finding, whatever their versions say about the cited source; it is never reduced to a version
    # difference.
    if relations[2] == "mismatch" or (verdict is not None and verdict["id"] in ("match", "version_mismatch")
                                       and verdict["url"] == "mismatch"):
        return "clash", cid
    if "version_mismatch" in relations and "mismatch" not in relations:
        return "version", cid
    # scholar.compare and this function read the record's identifiers by one rule now (B-50, B-57), so a
    # version mismatch it reports is kept; it is never turned into a match here.
    if verdict is not None and verdict["id"] == "match":
        if verdict["url"] == "mismatch":
            return "clash", cid
        return ("version" if verdict["url"] == "version_mismatch" else "own"), cid
    if verdict is not None and verdict["id"] == "version_mismatch":
        return "version", cid                  # the cited paper's identifier at another version
    if verdict is not None and verdict["url"] == "match" and scheme in record_schemes(record):
        return "clash", cid                    # same scheme, another value, on the cited paper's own link
    if linked and linked.split(":", 1)[0] == scheme:
        same = version_relation(scheme, value, linked.split(":", 1)[1])
        if same == "mismatch":
            return "clash", cid
        if same == "version_mismatch":
            return "version", cid              # one arXiv paper, two versions: not two papers
    return "other", cid


def scholar_outcome(run, line, limit):
    """One of SEARCH_STATES for a saved or attempted search (section 4.4). Read only."""
    import sqlite3
    import scholar
    try:
        _, key, path = scholar.prepare(run, line, limit)
    except Exception:
        return "not_run", None
    if path.exists():
        record = scholar.load(path, key, limit)
        papers = record["result"]["data"]
        # B-27: more results than were returned make the list partial even when it is empty.
        if record["result"]["has_more"] or (papers and len(papers) >= limit):
            return "partial", record
        if not papers:
            return "succeeded_empty", record
        return "succeeded_with_results", record
    budget = Path(run)/"scholar"/scholar.BUDGET_FILE
    if budget.exists() and not budget.is_symlink():
        # A file URI quotes "#", "%" and spaces in the path (PR #3 fix B-4).
        db = sqlite3.connect(budget.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            states = [s for (s,) in db.execute("SELECT state FROM entries WHERE request_sha256=?", (key,))]
            approved = db.execute("SELECT approved FROM limits ORDER BY id DESC LIMIT 1").fetchone()
            summary = scholar.summary(db)
        finally:
            db.close()
        if states:
            return "transport_failed", None       # reserved or unknown, and no saved result
        if approved is not None and summary["committed"] >= approved[0]:
            return "budget_exhausted", None
    return "not_run", None


def _registered_output(run, run_id, output):
    """The record of a registered run that outputs this file. The file is found by its identity in
    the case (B-62: "./out.json", and "OUT.JSON" where the file system folds case, are out.json), with
    the name checked first as a safe case file name (no parent steps, links or files outside the case)."""
    import execution_record
    record = execution_record.assess(run).get(run_id)
    _require(record is not None and record["status"] == "registered", "no_registered_run")
    _require(isinstance(output, str) and execution_record.safe_name(output), "no_registered_run")
    try:
        execution_record.hash_file(run, output)
    except execution_record.RecordError:
        raise Refusal("no_registered_run") from None
    key = _keyer(run)
    _require(any(key(n) == key(output) for n in record["outputs"]), "no_registered_run")
    return record


def resolve(run, spec, case_evidence):
    """The evidence as it is now: {sha256, values, verification, conditions, ...}."""
    run = Path(run)
    _require(isinstance(spec, dict) and isinstance(spec.get("id"), str), "invalid_evidence")
    kind = spec.get("kind")
    out = {"id": spec["id"], "kind": kind, "values": []}
    if kind == "run_record":
        record = _registered_output(run, spec.get("run_id"), spec.get("output"))
        rows = results_table(json.loads((run/spec["output"]).read_bytes().decode("utf-8-sig")))
        out["values"] = [dict(r, locator=spec["output"]) for r in _select(rows, spec.get("select", []))]
        out.update(sha256=digest([record["record_sha256"], _file_sha(run, spec["output"]), spec.get("select")]),
                   verification="registered", run_id=spec["run_id"], output=spec["output"],
                   inputs=record["inputs"], output_sha256=_file_sha(run, spec["output"]))
    elif kind == "manuscript_span":
        name, start, end = spec.get("file"), spec.get("start"), spec.get("end")
        _require(isinstance(start, int) and isinstance(end, int) and 0 <= start < end, "invalid_evidence")
        text = (run/name).read_text(encoding="utf-8") if name and (run/name).is_file() else None
        _require(text is not None and end <= len(text), "location_missing")
        span = text[start:end]
        _require(digest(span.encode()) == spec.get("text_sha256"), "location_changed")
        label = spec.get("label", "")
        _require(isinstance(label, str) and LOCATION.fullmatch(label), "invalid_location_label")
        out.update(sha256=digest(span.encode()), verification="located", label=label)
    elif kind == "source_record":
        sid = spec.get("source")
        _require(isinstance(sid, str) and re.fullmatch(r"S\d+", sid), "invalid_evidence")
        source = (case_evidence.get("sources") or {}).get(sid)
        _require(isinstance(source, dict), "source_not_found")
        record_file = run/f"{sid}.source.json"
        _require(record_file.is_file(), "source_not_found")
        import review
        record_sha = review.digest(review.read(record_file).encode())
        _require(record_sha == source.get("record_sha256"), "source_record_changed")
        record = review.parse(review.read(record_file))
        verification = "candidate"
        if source.get("verified") is True:
            verification = "metadata_matched"
            check = spec.get("primary_check") or {}
            import execution_record
            if all(isinstance(check.get(k), str) and not execution_record.vacuous(check[k], 4)
                   for k in ("checked_on", "locator")):
                verification = "primary_verified"
        # The source record (hashed in evidence.json, covered by the primary-source signature)
        # holds the value table; the finding or a passage must state each value (fix B-1/B-2).
        rows = results_table({"format": RESULTS_FORMAT, "results": record.get("values", [])})
        # B-68: the roles of the texts. The finding is the person's verified summary of what the source says
        # (README: 要旨); it is the only text a value can be confirmed from. The passages are the answer's own
        # paragraphs that were checked against the source (README: 照合済みの回答段落, not a transcription);
        # they never confirm a source value by themselves, but every sentence of the finding and of each
        # passage is read for a statement that takes the value back (a correction, a denial, another value
        # of the same metric under the same conditions). A conflict anywhere holds the value for a person.
        finding = str(source.get("finding", ""))
        passages = [str(p) for p in record.get("passages", [])]
        source_texts = [finding]
        # Fix B-7: each value needs a person's confirmation that quotes the verified text. The quote
        # must be in the finding and must state the value, whole, with its unit, next to the metric word.
        # Entity, conditions and location are what the person confirms.
        confirmations = (spec.get("primary_check") or {}).get("values", [])
        values = []
        for row, item in zip(_select(rows, spec.get("select", [])), spec.get("select", [])):
            locator = item.get("locator", "")
            _require(isinstance(locator, str) and LOCATION.fullmatch(locator), "invalid_location_label")
            _require(any(value == Decimal(row["value"]) for t in source_texts + passages
                         for value, _, _, _ in number_tokens(t)), "value_not_in_source")
            # B-10/B-14: the evaluation split is read from the sentence that states the confirmed
            # value, never from words elsewhere in the source (see quote_verdict).
            match, verdicts = [], []
            for c in confirmations:
                if not (isinstance(c, dict) and c.get("entity") == row["entity"] and c.get("metric") == row["metric"]
                        and c.get("value") == row["value"] and c.get("locator") == locator
                        and isinstance(c.get("quote"), str)
                        and all(c.get(k) == row["conditions"].get(k) for k in CONDITION_KEYS)
                        and c["quote"] in finding and quote_confirms(c["quote"], row)):
                    continue
                # B-14: the split is read from the sentence that states the value, wherever the
                # quotation begins and however many sentences it spans.
                verdict = quote_verdict(c["quote"], source_texts, row)
                if verdict == "contradictory":
                    raise Refusal("source_condition_mismatch")
                if verdict in ("ambiguous", "unlocated"):
                    continue                       # not machine-confirmed: waits for a person
                match.append(c)
                verdicts.append(verdict)
            named = [("finding", finding)] + [(f"passage {i + 1}", p) for i, p in enumerate(passages)]
            conflict_detail = source_conflict_detail(named, row)
            conflict = None if conflict_detail is None else (
                f"{conflict_detail['where']}: {CONFLICT_REASONS[conflict_detail['kind']]}")
            if conflict:
                match, verdicts = [], []
            stated = bool(verdicts) and all(v == "consistent" for v in verdicts)
            if verification == "primary_verified" and not match:
                verification = "metadata_matched"   # not confirmed value by value: not a verified claim
            values.append(dict(row, locator=locator, confirmed=dict(
                machine=["value", "unit", "metric word next to the value"] + (["split"] if stated and match else []),
                person=["entity", "dataset", "location"] + ([] if stated and match else ["split"]) + ["setting"],
                confirmed_from="finding", read_for_conflicts=["finding"] + [f"passage {i + 1}" for i in range(len(passages))],
                conflict=conflict, conflict_detail=conflict_detail)))
        out["values"] = values
        # B-21: the searches this builder uses are the searches the source record verified. Each link
        # of the record (line, limit, purpose and the digest of the saved result) must still be what
        # the cache holds and use a distinct request; every saved search the builder cites must be one
        # of those links; and no link may be left out, given another role or replaced by another
        # search, because that could drop candidates that were found.
        import scholar
        links = record.get("searches") if isinstance(record.get("searches"), list) else []
        keys = set()
        for link in links:
            try:
                ref, entry = scholar.trace(run, link["line"], link["limit"], link["purpose"])
            except Exception:
                raise Refusal("search_record_mismatch") from None
            _require(ref == link and entry["request_sha256"] not in keys, "search_record_mismatch")
            keys.add(entry["request_sha256"])
        asked = [(x.get("line"), x.get("limit"), x.get("purpose")) for x in spec.get("searches", [])
                 if isinstance(x, dict)]
        _require(len(asked) == len(set(asked)), "search_record_mismatch")
        _require({(l["line"], l["limit"], l["purpose"]) for l in links} <= set(asked), "search_record_mismatch")
        searches, requests = [], set()
        for s in spec.get("searches", []):
            _require(isinstance(s, dict) and type(s.get("line")) is int and type(s.get("limit")) is int
                     and s.get("purpose") in ("support", "challenge"), "invalid_evidence")
            state, saved = scholar_outcome(run, s["line"], s["limit"])
            if saved is not None:
                # The same saved search cannot serve two purposes, and only a verified link counts.
                _require(saved["request_sha256"] not in requests, "search_record_mismatch")
                requests.add(saved["request_sha256"])
                _require(dict(line=s["line"], limit=s["limit"], purpose=s["purpose"], sha256=scholar.digest(saved))
                         in links, "search_record_mismatch")
            rows = (saved or {}).get("result", {}).get("data", [])
            # B-11/B-15/B-27/B-31: every result is classified once (see classify_candidate). Listed
            # identifiers are canonical; everything that cannot be listed is counted and holds the summary.
            classes = [classify_candidate(p, record) for p in rows]
            searches.append(dict(line=s["line"], limit=s["limit"], purpose=s["purpose"], outcome=state,
                                 candidates=sorted({cid for kind, cid in classes if kind in ("own", "other", "version")}),
                                 cited=sorted({cid for kind, cid in classes if kind == "own"}),
                                 unlisted=sum(kind == "unlisted" for kind, _ in classes),
                                 inconsistent=sum(kind == "clash" for kind, _ in classes),
                                 versioned=sorted({cid for kind, cid in classes if kind == "version"}),
                                 includes_source=any(kind == "own" for kind, _ in classes)))
        # F7: what a person recorded about each candidate of a challenge search. A candidate alone
        # never refutes or withdraws anything; it is reported and holds the summary until reviewed.
        reviews = {}
        for item in spec.get("challenge_review", []):
            _require(isinstance(item, dict) and item.get("status") in ("not_relevant", "supports", "unclear",
                                                                      "contradicts")
                     and isinstance(item.get("reason"), str) and len(item["reason"].strip()) >= 8, "invalid_evidence")
            # B-11/B-15: one judgement per candidate, found by its canonical identifier. A second one
            # (even with another status or another spelling) is refused; changing a judgement means
            # editing the record in the open and re-confirming. An identifier that is not supported
            # cannot name a candidate and is refused rather than ignored.
            cid = canonical_candidate_id(item.get("id"))
            _require(cid is not None and cid not in reviews, "challenge_review_duplicate" if cid else
                     "challenge_review_unmatched")
            reviews[cid] = item["status"]
        # B-15: every judgement must belong to a candidate of a recorded challenge search.
        challenged = {c for s in searches if s["purpose"] == "challenge" for c in s["candidates"]}
        _require(set(reviews) <= challenged, "challenge_review_unmatched")
        out["challenge_review"] = reviews
        out.update(sha256=digest([record_sha, searches, verification, spec.get("select")]),
                   verification=verification, source=sid, public_id=str(record.get("url", "")), searches=searches)
    elif kind == "inference":
        # A stats_check result registered as an output of a run (fix B-3). Its link to the
        # compared values is checked by the template, not here.
        record = _registered_output(run, spec.get("run_id"), spec.get("output"))
        data = json.loads((run/spec["output"]).read_bytes().decode("utf-8-sig"))
        _require(isinstance(data.get("comparisons"), list), "inference_not_available")
        row = next((r for r in data["comparisons"] if isinstance(r, dict) and r.get("id") == spec.get("comparison")), None)
        _require(row is not None, "inference_not_available")
        # Fix B-6: the stats run must have read a registered comparison plan that names what each
        # comparison is about. Fix B-5: every p-value is recomputed from the counts.
        plan_name = spec.get("plan")
        key = _keyer(run)
        _require(isinstance(plan_name, str) and any(key(n) == key(plan_name) for n in record["inputs"]),
                 "inference_mismatch")
        plan = comparison_plan(json.loads((run/plan_name).read_bytes().decode("utf-8-sig")))
        family_ids = [r.get("id") for r in data["comparisons"] if isinstance(r, dict)]
        _require(sorted(plan) == sorted(family_ids), "inference_mismatch")
        target = plan[row["id"]]
        results_names = set(spec.get("results") or [])
        _require(results_names, "inference_mismatch")
        # B-8/B-9/B-12/B-17/B-19: every comparison of the family is checked against its registered
        # results, conditions, design, observation file and plan, not only the one that is cited. The
        # check returns the evidence it used; later steps read that set, not the specification's list.
        checks, used = verify_family(run, data, plan, plan_name, spec["run_id"], results_names)
        design_check = checks[row["id"]]
        withheld = data.get("inference") in (None, "withheld")
        recomputed = {} if withheld else recompute(data)
        p, q, disagree = recomputed.get(row["id"], (None, None, False))
        # F2: a plan counts as registered before the results only when the local record of runs
        # shows the plan in an earlier record than any run that produced these results. The order
        # is the authors' own record; it is not an outside time stamp.
        import execution_record
        records = execution_record.load(run)
        plan_sha = _file_sha(run, plan_name)
        key = _keyer(run)
        # B-44/B-47/B-48. What counts as "the results existed before the plan":
        #  * a registered file (an output, or an input the case could read) is the same file by its
        #    identity on the file system (any spelling, any hard link);
        #  * a file that is only DECLARED by digest has no file in the case. It is known by its logical
        #    name (the normalised path) alone, whatever file may later appear under that name or another
        #    (B-47), and it counts only when that name is a results file and its declared digest is that
        #    file's current digest (it can only make the analysis exploratory, never confirmatory);
        #  * the plan is the plan only through a registered file (B-44), never through a declaration;
        #  * an earlier registration of a results file with ANOTHER digest than the current one is not
        #    evidence that these results existed: the order of plan and results is then uncertain (B-48),
        #    which is treated as exploratory with its own wording and is recorded with its reason.
        import execution_record
        logical = execution_record.logical_name
        material = {t["name"] for t in used["tables"]} | {n for names in used["outcome_files"].values() for n in names}
        material_sha = {key(n): _file_sha(run, n) for n in material}

        def entries(r):
            return [dict(x, verifiable=True) for x in r["outputs"]] + r["inputs"]

        def registered_names(k):
            """Every name the case's run records give to this file, as a file the case could read."""
            return {f["name"] for r in records for f in entries(r) if f["verifiable"] and key(f["name"]) == k}
        # B-51: a declaration is related to a file used here through the names that file was REGISTERED
        # under in the records (not the one name this check happened to use, and not names found by
        # searching the file system, B-47): the same physical file registered as obs.csv and used as
        # alias.csv is one results file with two registered names.
        material_logical = {logical(name): _file_sha(run, n) for n in material
                            for name in registered_names(key(n)) | {n}}
        plan_logical = {logical(name) for name in registered_names(key(plan_name)) | {plan_name}}

        def is_plan(f):
            return f["verifiable"] and key(f["name"]) == key(plan_name) and f["sha256"] == plan_sha

        def same_results(f):
            if f["verifiable"]:
                return key(f["name"]) in material_sha and f["sha256"] == material_sha[key(f["name"])]
            return logical(f["name"]) in material_logical and f["sha256"] == material_logical[logical(f["name"])]

        def other_results(f):       # the same file by identity, registered with another content
            return f["verifiable"] and key(f["name"]) in material_sha and f["sha256"] != material_sha[key(f["name"])]
        first_plan = next((i for i, r in enumerate(records) if any(is_plan(f) for f in entries(r))), None)
        first_results = next((i for i, r in enumerate(records) if any(same_results(f) for f in entries(r))), None)
        first_other = next((i for i, r in enumerate(records) if any(other_results(f) for f in entries(r))), None)
        _require(first_results is not None, "inference_mismatch")
        if first_plan is None or first_plan > first_results:
            order, reason = "results_first", "a record of this very content comes before the plan"
        elif first_plan == first_results:
            # B-52: both are first named in one run record; its entries have no order among themselves,
            # and an input is older than an output only by what the run did, which is not recorded.
            order = "uncertain"
            reason = ("the plan and these results are first named in the same run record, whose entries carry no "
                      "order; whether the plan or the results came first cannot be told from the run records")
        elif first_other is not None and first_other < first_plan:
            order = "uncertain"
            reason = ("a file with the name of a results file but another content was recorded before the plan; "
                      "whether these results existed then cannot be told from the run records")
        else:
            order, reason = "plan_first", "the plan is recorded before every record of these results"
        preregistered = order == "plan_first"
        declared = [dict(run=r["run_id"], position=i, name=f["name"],
                         role="plan" if logical(f["name"]) in plan_logical else "results",
                         same_digest=f["sha256"] == (plan_sha if logical(f["name"]) in plan_logical
                                                     else material_logical[logical(f["name"])]))
                    for i, r in enumerate(records) for f in r["inputs"] if not f["verifiable"]
                    and (logical(f["name"]) in plan_logical or logical(f["name"]) in material_logical)]
        other = [dict(run=records[i]["run_id"], position=i, name=f["name"], registered_sha256=f["sha256"])
                 for i, r in enumerate(records) for f in entries(r) if other_results(f) and (first_plan is None or i < first_plan)]
        registration = dict(
            order=order, reason=reason, plan_run=None if first_plan is None else records[first_plan]["run_id"],
            plan_position=first_plan, results_run=records[first_results]["run_id"], results_position=first_results,
            results_files=sorted(f["name"] for f in entries(records[first_results]) if same_results(f)),
            material=sorted(material), declared_by_digest=declared, other_content_before_plan=other)
        caveats = sorted(set(str(w) for w in data.get("warnings", []) if isinstance(w, str))
                         | ({"methods_disagree"} if row.get("methods_disagree") or disagree else set()))
        out.update(sha256=digest([record["record_sha256"], _file_sha(run, spec["output"]), plan_sha, used, registration,
                                  [r["record_sha256"] for r in records]]),
                   verification="registered", run_id=spec["run_id"], inputs=record["inputs"], comparison=row["id"],
                   results=sorted(results_names), plan=plan_name, target=target, preregistered=preregistered,
                   design_check=design_check, evidence_set=used, registration=registration,
                   caveats=caveats,
                   inference=dict(tested=not withheld, planned=data.get("planned_count"), a=row.get("a"),
                                  b=row.get("b"), basis=row.get("basis"),
                                  p=None if p is None else decimal_text(p),
                                  # 25 significant digits and the exact comparison with 0.05 (F13: the
                                  # exact fraction of a large table does not fit a JSON number or string).
                                  p_holm=None if q is None else format(significant(q, 25), "e"),
                                  below_alpha=None if q is None else q < Fraction(1, 20)))
    else:
        raise Refusal("invalid_evidence")
    return out


# ---------------------------------------------------------------------------------------------
# Display rules (section 3).

def display(value, precision):
    """The value rounded half-even to the evidence's precision, as a string."""
    if not isinstance(value, Fraction):
        value = Fraction(_decimal(value))
    return str(round_fraction(value, precision))


def _shown(v, precision=None):
    """Value, unit and count of a row, from the closed tables only."""
    text = display(exact_value(v), precision or v["precision"]) + UNITS[v["unit"]]
    if v.get("count"):
        text += f" ({v['count'][0]}/{v['count'][1]})"
    return text


def compare(a, b):
    """The aspects that a value pair alone determines (observed, display). Section 3.1."""
    va, vb = exact_value(a), exact_value(b)
    observed = "higher" if va > vb else "lower" if va < vb else "equal"
    precision = max(_decimal(a["precision"]), _decimal(b["precision"]))
    same = display(va, precision) == display(vb, precision)
    return dict(observed=observed, display="same_at_display" if same else "distinct", precision=str(precision))


# ---------------------------------------------------------------------------------------------
# Templates (section 2.4). Each is a pure function of (slots, resolved evidence, request text).

def _a(word):
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def public_identifier(url):
    """The identifier a reader can look up, not a link ("doi:10.x/y", "arXiv:2507.23158v2")."""
    m = re.match(r"https://(?:dx\.)?doi\.org/(10\.\d{4,9}/[A-Za-z0-9._;()/:-]+)$", url or "")
    if m:
        return "doi:" + m.group(1)
    m = re.match(r"https://arxiv\.org/(?:abs|html|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?)$", url or "")
    if m:
        return "arXiv:" + m.group(1)
    raise Refusal("no_public_identifier")


def _quote(request):
    return 'the request for "' + request + '"'


def _value(slots, ev, name):
    ref = slots.get(name)
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    values = ev[ref["evidence"]]["values"]
    index = ref.get("index", 0)
    _require(type(index) is int and 0 <= index < len(values), "invalid_slot")
    return ev[ref["evidence"]], values[index]


def _scope_check(claim, *values):
    scope = claim.get("scope") or {}
    _require(isinstance(scope, dict) and set(scope) <= set(CONDITION_KEYS), "scope_mismatch")
    for v in values:
        for key, value in scope.items():
            _require(v["conditions"].get(key) == value, "scope_mismatch")
    if len(values) > 1:
        _require(all(v["conditions"] == values[0]["conditions"] for v in values[1:]), "scope_mismatch")


def _number(e, v, shown):
    return dict(evidence=e["id"], entity=v["entity"], metric=v["metric"], unit=v["unit"], value=v["value"],
                count=v.get("count"), conditions=v["conditions"], shown=shown)


def t_done_value(claim, ev, request):
    e, v = _value(claim["slots"], ev, "value")
    _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _scope_check(claim, v)
    shown = _shown(v)
    return (f"In response to {_quote(request)}, we ran the analysis; the {METRICS[v['metric']][0]} of "
            f"{v['entity']} was {shown}."), [_number(e, v, shown)], None


def _inference_matches(info, e_inf, ea, a, eb, b):
    """The test must be about exactly these two rows (fixes B-3, B-6). The registered comparison
    plan names the subject, object, metric, unit and conditions; they must equal the two rows. The
    counts must be the rows' counts in the same order. The stats run must have read the results
    file these rows come from, as it is now."""
    target = e_inf["target"]
    _require({k: target[k] for k in ("subject", "object", "metric", "unit", "conditions")} == dict(
        subject=a["entity"], object=b["entity"], metric=a["metric"], unit=a["unit"], conditions=a["conditions"])
             and b["metric"] == a["metric"] and b["conditions"] == a["conditions"], "inference_mismatch")
    key = _keyer(Path(e_inf["_run"]))
    _require(any(key(n) == key(ea["output"]) for n in (e_inf.get("results") or [])), "inference_mismatch")
    _require(METRICS[a["metric"]][1] == "proportion" and a["count"] and b["count"], "inference_mismatch")
    _require(info["a"] == a["count"] and info["b"] == b["count"], "inference_mismatch")
    _require(ea["id"] == eb["id"] or (key(ea["output"]) == key(eb["output"]) and ea["output_sha256"] == eb["output_sha256"]),
             "inference_mismatch")
    import execution_record
    records = {r["run_id"]: r for r in execution_record.load(Path(e_inf["_run"]))}
    artifact = [f for f in records[e_inf["run_id"]]["inputs"] if key(f["name"]) == key(ea["output"])]
    _require(artifact and artifact[0]["sha256"] == ea["output_sha256"], "inference_mismatch")


def t_done_comparison(claim, ev, request):
    ea, a = _value(claim["slots"], ev, "subject")
    eb, b = _value(claim["slots"], ev, "object")
    for e in (ea, eb):
        _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _require(a["metric"] == b["metric"] and a["unit"] == b["unit"], "incomparable_metrics")
    _require((a["entity"], a["conditions"]) != (b["entity"], b["conditions"]), "invalid_slot")
    _scope_check(claim, a, b)
    c = compare(a, b)
    sa, sb = _shown(a, c["precision"]), _shown(b, c["precision"])
    metric = METRICS[a["metric"]][0]
    if c["display"] == "same_at_display":
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} and {b['entity']} "
                f"both had {_a(metric)} of {display(exact_value(a), c['precision']) + UNITS[a['unit']]} at the "
                f"reported precision.")
    else:
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} had a "
                f"{c['observed']} observed {metric} than {b['entity']} ({sa} vs {sb}).")
    inference = None
    ref = claim["slots"].get("inference")
    if ref is not None:
        _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
        e = ev[ref["evidence"]]
        _require(e["kind"] == "inference", "inference_not_available")
        info = e["inference"]
        _inference_matches(info, e, ea, a, eb, b)
        if info["tested"]:
            adjusted = Fraction(Decimal(info["p_holm"]))
            planned = info["planned"]
            test = ("exact McNemar test on the paired outcomes" if e["target"]["design"] == "paired"
                    else "two-sided Fisher exact test")
            if e["preregistered"]:
                text += (f" The {test}, Holm-adjusted over the {planned} comparison"
                         f"{'s' if planned != 1 else ''} of the registered plan, gave p = "
                         f"{show_p(adjusted, below=info['below_alpha'])}")
                text += ("." if info["below_alpha"] else "; it did not reach significance at α = 0.05.")
            else:
                # F2: a plan recorded after the results is exploratory; no significance is stated.
                # B-40: the shown p is Holm-adjusted here too, and the text says so and over how many.
                when = ("the order of the comparison plan and the results could not be established from the run "
                        "records" if e["registration"]["order"] == "uncertain" else
                        "the comparison plan was recorded after the results")
                text += (f" As an exploratory analysis ({when}), the "
                         f"{test}, Holm-adjusted over the {planned} comparison{'s' if planned != 1 else ''} of the "
                         f"plan, gave p = {show_p(adjusted)}; no confirmatory conclusion is drawn.")
            text += (" The comparison plan, its family and the design are recorded by the authors; the timing"
                     " of the plan is not independently time-stamped.")
            if "methods_disagree" in e["caveats"]:
                # F5: the calculation's own warning is kept in the sentence.
                text += (" The exact test and the conservative paired interval disagree, so no direction is"
                         " claimed from the test.")
        inference = dict(evidence=e["id"], comparison=e["comparison"], tested=info["tested"],
                         p_holm=info["p_holm"], planned=info["planned"], a=info["a"], b=info["b"],
                         design=e["target"]["design"], preregistered=e["preregistered"], caveats=e["caveats"],
                         design_check=e["design_check"], evidence_set=e["evidence_set"], registration=e["registration"])
        notes = ["plan_self_recorded"] + ([] if e["preregistered"] else ["inference_exploratory"]) + \
            (["inference_order_uncertain"] if e["registration"]["order"] == "uncertain" else []) + \
            (["methods_disagree"] if "methods_disagree" in e["caveats"] else []) + sorted({n for f in e["design_check"]["family"].values() for n in f["notes"]})
    return text, [_number(ea, a, sa), _number(eb, b, sb)], dict(
        subject=a["entity"], object=b["entity"], metric=a["metric"], observed=c["observed"],
        display=c["display"], inference=inference, notes=notes if inference else [])


def t_planned_action(claim, ev, request):
    action = claim["slots"].get("action")
    _require(action in ACTIONS, "invalid_slot")
    return f"In response to {_quote(request)}, we will {action} this in the revision.", [], None


def t_existing_pointer(claim, ev, request):
    ref = claim["slots"].get("location")
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    e = ev[ref["evidence"]]
    _require(e["kind"] == "manuscript_span", "location_missing")
    return f"Regarding {_quote(request)}, {e['label']} of the manuscript addresses this point.", [], None


def _search(e, purpose):
    return [s for s in e["searches"] if s["purpose"] == purpose]


def t_literature_value(claim, ev, request):
    e, v = _value(claim["slots"], ev, "value")
    _require(e["kind"] == "source_record", "invalid_slot")
    if e["verification"] != "primary_verified":
        held = [dict(v["confirmed"]["conflict_detail"], metric=v["metric"]) for v in e["values"]
                if (v.get("confirmed") or {}).get("conflict_detail")]
        raise Refusal("source_not_primary_verified", dict(evidence=e["id"], source=e.get("source"), conflicts=held)
                      if held else None)
    support, challenge = _search(e, "support"), _search(e, "challenge")
    _require(support and challenge, "search_not_usable")
    for s in support + challenge:
        _require(s["outcome"] not in ("not_run", "budget_exhausted", "transport_failed"), "search_not_usable")
    _require(any(s["includes_source"] for s in support), "search_not_usable")
    # B-10: a value without its dataset and split is not a match for a claim without them.
    scope = claim.get("scope") or {}
    for key in ("dataset", "split"):
        _require(v["conditions"].get(key) and scope.get(key), "source_condition_missing")
    _scope_check(claim, v)
    shown = _shown(v)
    text = (f"Regarding {_quote(request)}, [{e['source']}] ({public_identifier(e['public_id'])}) reports "
            f"{_a(METRICS[v['metric']][0])} of {shown} for {v['entity']} ({v['locator']}).")
    if any(s["outcome"] == "succeeded_empty" for s in challenge):
        text += (" A recorded search for contradicting work returned no candidates; this does not show that "
                 "no such work exists.")
    # B-22/B-31: the cited source returning in a challenge search is an ordinary duplicate and is not
    # listed, under any identifier the source record carries, unless a person judged it contradicting
    # or unclear; those judgements stand.
    own = {c for s in challenge for c in s["cited"]}
    found = sorted({c for s in challenge for c in s["candidates"]
                    if c not in own or e["challenge_review"].get(c) in ("contradicts", "unclear")})
    name = lambda c: c + (" (the cited source itself)" if c in own else "")
    unreviewed = [c for c in found if e["challenge_review"].get(c) in (None, "unclear")]
    contradicting = [c for c in found if e["challenge_review"].get(c) == "contradicts"]
    unlisted = sum(s["unlisted"] for s in challenge)
    inconsistent = sum(s["inconsistent"] for s in challenge)
    if unreviewed:
        text += (f" A recorded search for contradicting work found {len(unreviewed)} candidate"
                 f"{'s' if len(unreviewed) != 1 else ''} ({', '.join(name(c) for c in unreviewed)}) not yet checked "
                 "against the original text.")
    if unlisted:
        text += (f" The same search returned {unlisted} further candidate{'s' if unlisted != 1 else ''} whose "
                 "identifier is not in a supported format; not listed here and not yet checked against the "
                 "original text.")
    if inconsistent:
        text += (f" The same search returned {inconsistent} further candidate{'s' if inconsistent != 1 else ''} "
                 "whose identifier and link name different papers; not listed here and not yet checked "
                 "against the original text.")
    versioned = sorted({c for s in challenge for c in s["versioned"]})
    if versioned:
        text += (f" {', '.join(versioned)} name{'s' if len(versioned) == 1 else ''} different versions of one paper "
                 "in the identifier and the link or the cited source; the version difference is not resolved.")
    if contradicting:
        text += (f" The authors judged {', '.join(name(c) for c in contradicting)} to report a contradicting result.")
    notes = (["challenge_candidates_unreviewed"] if unreviewed or unlisted or inconsistent else []) + \
            (["contradicting_source_recorded"] if contradicting else []) + \
            (["challenge_version_conflict"] if versioned else [])
    if any(s["outcome"] == "partial" for s in support + challenge):
        text += " The recorded searches returned partial result lists and are not exhaustive."
    number = dict(_number(e, v, shown), confirmed=v.get("confirmed"))
    return text, [number], dict(notes=notes) if notes else None


def t_literature_candidate(claim, ev, request):
    ref = claim["slots"].get("source")
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    e = ev[ref["evidence"]]
    _require(e["kind"] == "source_record", "invalid_slot")
    _require(any(s["outcome"] in ("succeeded_with_results", "partial") and s["includes_source"]
                 for s in e["searches"]), "search_not_usable")
    return (f"Regarding {_quote(request)}, a recorded search identified [{e['source']}] "
            f"({public_identifier(e['public_id'])}) as a candidate source; it has not been checked against "
            "the original text."), [], None


TEMPLATES = {
    "done.value": ("done", t_done_value),
    "done.comparison": ("done", t_done_comparison),
    "planned.action": ("planned", t_planned_action),
    "existing.pointer": ("existing", t_existing_pointer),
    "literature.value": ("literature", t_literature_value),
    "literature.candidate": ("literature", t_literature_candidate),
}


def template_sha(template_id):
    import inspect
    return digest([template_id, inspect.getsource(TEMPLATES[template_id][1])])


# ---------------------------------------------------------------------------------------------
# Request text (section 5.1): untrusted reviewer text, quoted, screened, never a claim.

def request_text(run, reviews, claim):
    import privacy
    import review
    import untrusted
    issue, span = claim.get("issue"), claim.get("request")
    _require(issue in reviews, "invalid_claim")
    _require(isinstance(span, list) and len(span) == 2 and all(isinstance(x, int) for x in span)
             and 0 <= span[0] < span[1] <= len(reviews[issue]), "invalid_claim")
    text = untrusted.clean(reviews[issue][span[0]:span[1]], 160)
    text = text.strip().rstrip(".?!").replace('"', "'")
    _require(text and re.search(r"[A-Za-z]", text), "invalid_claim")
    private = review.private_terms(Path(run))
    _require(not privacy.risks(text, private) and not untrusted.flags(text), "request_text_failed_screening")
    _require(not re.search(r"\d", text), "request_text_has_number")
    return text


# --- What the reviewer's request asks for (B-96, B-104 to B-107) ---------------------------------------
# The request text is untrusted. It is read in a judging copy (NFKC, format characters removed, white space
# collapsed) whose characters are never shown or stored; the original text keeps its offsets, so the read
# range and its digest refer to what the reviewer wrote. Only closed values leave this reader: metric keys
# from METRICS, split names from SPLIT_ALTERNATION and dataset names that fit CONDITION.
ASPECTS = ("metric", "split", "dataset")
ABBREVIATION = re.compile(r"\b(?:e\.g|i\.e|etc|vs|cf|fig|figs|sec|eq|approx)\.(?=\s)", re.I)
LIST_LINE = re.compile(r"\s{0,3}(?:#{1,6}\s|[-*+\u2022>]\s|\d{1,3}[.)]\s|[A-Za-z][.)]\s)")
OPENER = re.compile(r"(?:(?:and|also|but|so|then|ok|okay|thanks|thank you)\b[\s,]*)*(?:please|kindly|could you|can you|"
                    r"would you|will you|we (?:would like|ask|request|suggest|recommend|encourage)|"
                    r"i (?:would like|ask|request|suggest|recommend)|(?:the )?authors (?:should|must|need|are asked)|"
                    r"you should|it would be)\b", re.I)
CONTINUATION = re.compile(r"(?:also|additionally|in addition|furthermore|moreover|besides|plus|and|likewise|similarly|"
                          r"specifically|in particular|more precisely|namely|that is)\b", re.I)
REQUEST_METRICS = {"accuracy": r"accuracy", "error_rate": r"error[ _-]?rates?", "precision": r"precision",
                   "recall": r"recall", "f1": r"f[ -]?1(?:[ -]?scores?)?", "auc": r"(?:roc[ -]?)?auc|auroc",
                   "bleu": r"bleu(?:[ -]?scores?)?", "latency_ms": r"latency"}
# Metrics the closed table does not know: named in a request they cannot be matched, and are not "no request".
OTHER_METRICS = re.compile(r"\b(?:perplexity|exact match|f-?measure|f-?score|f2|rouge|meteor|bertscore|specificity|sensitivity|"
                           r"kappa|throughput|flops|calibration)\b")
OTHER_METRICS_CASE = re.compile(r"\b(?:WER|CER|MRR|NDCG|MSE|RMSE|MAE|MCC|AUPRC|ECE|mAP)\b")
CLAUSE_CUT = re.compile(r";|,(?!\d{3}\b)|\s(?:but|however|while|whereas|although|though|yet)\s|\s[\u2014-]\s|\u2014", re.I)
NEGATION_CUE = re.compile(r"(?<![\w-])(?:not(?!\s+only\b)|never|no|nor|neither|without|except|excepting|excluding|exclude|excluded|"
                          r"avoid|avoiding|skip|skipping|omit|omitting|ignore|ignoring|cannot|\w+n't|other than|rather than|"
                          r"instead of|apart from|aside from)(?![\w-])", re.I)
EXAMPLE_CUE = re.compile(r"(?<![\w])(?:e\.g[.\u2024]?|for example|for instance|such as)(?![\w])", re.I)
CORRECTION_CUE = re.compile(r"(?<![\w-])(?:actually|sorry|apologi[sz]e|apologies|correction|corrected|i meant|i mean|"
                            r"scratch that|never ?mind|on second thought|disregard|ignore (?:that|this|the above|the previous|"
                            r"my previous|what i)|instead(?! of)|rather(?! than)|should (?:be|read)|to clarify|clarif\w+)"
                            r"(?![\w-])", re.I)
PROCEDURE_CUE = re.compile(r"(?<![\w-])(?:after|before|following|during|having|tun\w*|train\w*|fit\w*|optimi[sz]\w*|select\w*|"
                           r"calibrat\w*|pretrain\w*|fine-?tun\w*|prun\w*|distill\w*)(?![\w-])(?:\s+[a-z-]+){0,2}\s*$", re.I)
SPLIT_MENTION = re.compile(r"(?<![\w-])(test|dev|validation|val|held-out|development(?=\s+(?:split|set|data|partition))|"
                           r"train(?:ing)?(?=\s+(?:split|set|data|partition|portion)))(?![\w-])"
                           r"(?:\s+(?:split|set|data|partition|portion)\b)?", re.I)
SPLIT_VERB_BEFORE = re.compile(r"(?:please|to|should|could|can|would|will|we|you|i|do|don't|must|may|let's)\s+$", re.I)
SPLIT_VERB_AFTER = re.compile(r"\s+(?:the|a|an|this|that|these|those|it|them|whether|if|our|your|their|its|how|why|which|what)\b", re.I)
DATASET_WORD = re.compile(r"(?<![\w-])datasets?(?![\w-])", re.I)
DATASET_FILLER = re.compile(r"\s*(?:(?:named|called|labell?ed|titled|known as|namely|id|name)\b\s*[:=]?|[:=])\s*", re.I)
# Words that sit next to "dataset" without naming it. A lower-case word from this list is never a name; a
# single capital letter ("dataset A") is.
DATASET_STOP = frozenset((
    "the a an this that these those each every our your their its any same whole entire full other another others "
    "of on in for from with by and or to at as new public standard benchmark main original only please using use used "
    "uses also too again instead rather than then so if when where which who what while whereas although though "
    "is are was were be been being has have had do does did not no nor never but yet via per versus vs like such "
    "report reports reported reporting show shows shown give gives given provide provides provided include includes "
    "included evaluate evaluated evaluating describe described mention mentioned list listed state stated see "
    "split splits set sets data partition portion section table figure appendix paper manuscript study studies "
    "experiment experiments results result score scores accuracy "
    "can could would should will may might must we you i it they he she them us me my mine yours "
    "train training dev development validation val test held-out".split()))
NAME_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
QUOTES = "\"'`\u201c\u201d\u2018\u2019"


def _judging(raw):
    """The copy of a piece of request text that is read (never shown): NFKC, format characters removed,
    apostrophes plain, every run of white space (spaces, tabs, line breaks, no-break spaces) one space, and the
    full stop of an abbreviation ("e.g.") set aside so it does not end a sentence."""
    text = unicodedata.normalize("NFKC", raw)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf").replace("\u2019", "'")
    text = " ".join(text.split())
    return ABBREVIATION.sub(lambda m: m.group(0)[:-1] + "\u2024", text)


def _sentences(text):
    """[(start, end, block)] of the sentences of a review text, in the offsets of the original. A blank line, a
    heading or list marker, and a line that opens a new request start a new block; any other line break is a
    wrap and joins its lines ("... of the proposed model" / "on the test split ...") (B-104). A sentence ends
    at . ! ? followed by white space, inside a block."""
    abbreviations = {m.end() - 1 for m in ABBREVIATION.finditer(text)}
    lines, offset, cuts, previous_blank = text.splitlines(keepends=True), 0, [0], True
    for line in lines:
        plain = line.strip()
        if offset and (previous_blank or not plain or LIST_LINE.match(line) or OPENER.match(plain)):
            cuts.append(offset)
        previous_blank = not plain
        offset += len(line)
    cuts = sorted(set(cuts)) + [len(text)]
    out = []
    for block, (x, y) in enumerate(zip(cuts, cuts[1:])):
        start = x
        for m in re.finditer(r"[.!?](?=\s|$)", text[x:y]):
            end = x + m.end()
            if end - 1 in abbreviations:
                continue
            out.append((start, end, block))
            start = end
        out.append((start, y, block))
    kept = []
    for s, e, block in out:
        piece = text[s:e]
        lead = len(piece) - len(piece.lstrip())
        if piece.strip():
            kept.append((s + lead, e, block))
    return kept


def _clauses(copy):
    """[(start, end)] of the clauses of one sentence of the judging copy."""
    spans, last = [], 0
    for m in CLAUSE_CUT.finditer(copy):
        spans.append((last, m.start()))
        last = m.end()
    spans.append((last, len(copy)))
    return [(a, b) for a, b in spans if copy[a:b].strip()]


def _dataset_names(copy):
    """([(position, name)], [position of a dataset word that names something unreadable]) (B-106). Each
    occurrence of the word "dataset" is read ONCE, either with the name before it ("the example-set dataset")
    or with the name after it ("dataset example-set", "dataset: example-set", 'dataset "example-set"', "dataset
    (example-set)", "the dataset named example-set", "datasets A, B and C"), never both, so a word next to it
    ("only", "please", "using", "named") is not a name. A name that is cut off by a character a name does not
    have ("alpha/beta"), too long, or quoted with spaces is unreadable, never a prefix match."""
    names, unreadable = [], []
    for m in DATASET_WORD.finditer(copy):
        plural = m.group(0).lower().endswith("s")
        before = None
        tail = re.search(r"([\"'`\u201c\u2018(\[]?)([A-Za-z0-9][A-Za-z0-9._-]*)([\"'`\u201d\u2019)\]]?)\s*$", copy[:m.start()])
        if tail:
            word = tail.group(2).rstrip(".-_")
            if word and not _stop(word) and CONDITION.fullmatch(word):
                before = (tail.start(2), word)
        after, bad = [], False
        rest = copy[m.end():]
        offset = m.end()
        filler = DATASET_FILLER.match(rest)
        if filler:
            offset += filler.end()
        first = True
        while True:
            lead = re.match(r"\s*([\"'`\u201c\u2018(\[]?)\s*", copy[offset:])
            quote = lead.group(1)
            start = offset + lead.end()
            token = NAME_TOKEN.match(copy, start)
            if not token:
                shape = re.match(r"\S+", copy[start:])
                if first and (quote or (shape and re.search(r"[/\\]|\.\.", shape.group(0)))):
                    bad = True                       # a quoted or path-like name that is not an identifier
                break
            word, stop_at = token.group(0), token.end()
            nxt = copy[stop_at:stop_at + 1]
            if nxt and not (nxt.isspace() or nxt in ".,;:!?)]\"'`\u201d\u2019"):
                bad = True                           # "alpha/beta": cut off by a character a name does not have
                break
            if quote and not re.match(r"[\"'`\u201d\u2019)\]]", copy[stop_at:]):
                bad = True                           # a quoted name that goes on ("my set")
                break
            word = word.rstrip(".-_")
            if first and not quote and _stop(word):
                break
            if not first and not quote and (_stop(word) or not (plural or re.search(r"[A-Z0-9._-]", word))):
                bad = bad or not _stop(word)         # a plain word after "and": a name or something unknown
                break
            if not CONDITION.fullmatch(word):
                bad = True
                break
            after.append((start, word))
            offset = stop_at
            if quote:
                close = re.match(r"\s*[\"'`\u201d\u2019)\]]", copy[offset:])
                offset += close.end() if close else 0
            more = re.match(r"\s*(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or|&)\s+|\s*/\s+)", copy[offset:])
            if not more:
                break
            offset += more.end()
            first = False
        if before and after:
            bad = True                               # a name on each side of the word: which one is it?
        if before and not after:
            names.append(before)
        elif after:
            names.extend(after)
        if bad:
            unreadable.append(m.start())
    return names, unreadable


def _stop(word):
    return word.lower() in DATASET_STOP and not (len(word) == 1 and word.isupper())


def _read_sentence(raw):
    """What one sentence names, as mentions (aspect, value, position, role) of the judging copy, the roles
    being "request", "forbidden", "procedure" and "example", with the negative clauses (a clause that says
    not to use or report something holds every condition it names together), and flags (B-105)."""
    copy = _judging(raw)
    low = copy.lower()
    mentions, span_end = [], {}
    for key, pattern in REQUEST_METRICS.items():
        for m in re.finditer(r"(?<![A-Za-z0-9_])(?:" + pattern + r")(?![A-Za-z0-9_])", low):
            mentions.append(("metric", key, m.start()))
    for m in SPLIT_MENTION.finditer(low):
        before = low[max(0, m.start() - 12):m.start()]
        if m.group(1).lower() == "test" and SPLIT_VERB_BEFORE.search(before) and SPLIT_VERB_AFTER.match(low, m.end()):
            continue
        mentions.append(("split", split_alias(m.group(1)), m.start()))
        span_end[mentions[-1]] = m.end()
    names, unreadable_at = _dataset_names(copy)
    mentions += [("dataset", name, at) for at, name in names]
    span_end.update({("dataset", name, at): at + len(name) for at, name in names})
    clauses = _clauses(copy)
    unreadable = set()
    if unreadable_at:
        unreadable.add("dataset")
    if OTHER_METRICS.search(low) or OTHER_METRICS_CASE.search(copy):
        unreadable.add("metric")                   # a metric the closed table does not know
    roles = {}
    carried = {"negative": None, "example": None}
    last_split, carry_procedure = {}, ()
    ordered = sorted(mentions, key=lambda x: x[2])
    negative_groups = {}
    for index, (a, b) in enumerate(clauses):
        text = copy[a:b]
        cue = NEGATION_CUE.search(text)
        example = EXAMPLE_CUE.search(text)
        inside = [x for x in ordered if a <= x[2] < b]
        cue_at = a + cue.start() if cue else None
        example_at = a + example.start() if example else None
        if cue and not any(x[2] > cue_at for x in inside):
            carried["negative"] = index + 1          # "..., not, in this case, ..." the next clause is negative
        if example and not any(x[2] > example_at for x in inside):
            carried["example"] = index + 1
        for x in inside:
            aspect, value, pos = x
            role = "request"
            if carried["negative"] == index or (cue_at is not None and pos > cue_at):
                role = "forbidden"
            elif carried["example"] == index or (example_at is not None and pos > example_at):
                role = "example"
            if aspect in ("split", "dataset") and role != "example":
                # a split or dataset a procedure names ("after tuning on the test set", "do not tune on test") is the
                # procedure's, not the evaluation's; the procedure reaches the items of a list ("on dev and test")
                window = copy[a:pos]
                previous = [p for p in last_split.get(index, ()) if p[1] <= pos]
                listed = False
                if previous:
                    gap = copy[previous[-1][1]:pos]
                    listed = re.fullmatch(r"\s*(?:,|and|or|&|/|as well as)\s*(?:(?:on|in|for|over|from|with)\s+)?(?:the\s+)?",
                                         gap, re.I) is not None
                    window = gap
                window = re.sub(r"(?:(?:on|in|for|over|from|with|of|the|a|an|its|our|your|their)\s+)+$", "", window, flags=re.I)
                continued = (not previous and re.match(r"\s*(?:and\s+|or\s+)?(?:on|in|for|over|from|with)\b", text, re.I)
                             and carry_procedure and index == carry_procedure[0] + 1)
                if (listed and previous[-1][2] == "procedure") or continued or \
                        (not listed and PROCEDURE_CUE.search(window.lower())):
                    role = "procedure"
            roles[(aspect, value, pos)] = (role, index)
            if aspect in ("split", "dataset"):
                last_split.setdefault(index, []).append((pos, span_end[x], role))
                carry_procedure = (index,) if role == "procedure" else ()
            if role == "forbidden":
                negative_groups.setdefault(index, []).append(x)
    for index, items in negative_groups.items():
        items.sort(key=lambda x: x[2])
        for first, second in zip(items, items[1:]):
            if first[0] != second[0] and re.search(r"\b(?:and|or|as well as)\b|&", copy[first[2]:second[2]], re.I):
                unreadable |= {first[0], second[0]}    # "do not use test and report accuracy": the reach of "not" is unclear
    english = not any(c.isalpha() and not c.isascii() for c in copy)
    return dict(copy=copy, roles=roles, negative=negative_groups, unreadable=unreadable,
                correction=bool(CORRECTION_CUE.search(copy)), english=english,
                metric=any(a == "metric" for a, _, _ in mentions),
                cond=any(a != "metric" for a, _, _ in mentions),
                opener=bool(OPENER.match(copy)), marker=bool(CONTINUATION.match(copy)))


def request_conditions(reviews, claim):
    """What the reviewer's request asks for (B-96, B-104 to B-107). The sentences the selected span touches
    are read WHOLE, with the sentences after them that add to the request, so a shorter quotation cannot drop
    a condition (B-96) and a line break in the middle of a sentence does not end it (B-104). A sentence after
    the selection joins it when it states a split or a dataset, or corrects, and the next request ("Please
    report ...", with its own metric) does not. The read range and a digest of it are returned, so a change of
    the request lapses the record even when its conditions stay the same (B-107).
    Returns {"metric", "split", "dataset"} (values asked for), "forbidden" (the conditions of negative
    clauses, each clause together), "procedure" and "example" (conditions that are not the evaluation's),
    "unreadable" (aspects named in a way that cannot be read), "read" and "sha256"."""
    text = reviews[claim["issue"]]
    a, b = claim["request"]
    sentences = _sentences(text)
    chosen = [i for i, (s, e, _) in enumerate(sentences) if s < b and e > a]
    empty = {"metric": [], "split": [], "dataset": [], "forbidden": [], "procedure": {}, "example": {},
             "unreadable": list(ASPECTS), "read": [a, b], "sha256": digest(text[a:b].encode())}
    if not chosen:
        return empty
    reads = {i: _read_sentence(text[sentences[i][0]:sentences[i][1]]) for i in chosen}
    group, last = list(chosen), chosen[-1]
    examined = last
    for j in range(last + 1, len(sentences)):
        if sentences[j][2] != sentences[last][2]:
            examined = j
            break
        read = reads[j] = _read_sentence(text[sentences[j][0]:sentences[j][1]])
        examined = j
        if read["correction"]:
            group.append(j)
        elif read["metric"] and (read["opener"] and not read["marker"]):
            break                                   # the next request, with its own metric: not merged
        elif read["metric"] or read["cond"]:
            group.append(j)
    hi = sentences[min(examined + 1, len(sentences) - 1)][1] if examined + 1 < len(sentences) else sentences[examined][1]
    lo = sentences[chosen[0]][0]
    values = {x: set() for x in ASPECTS}
    forbidden, procedure, example = [], {x: set() for x in ASPECTS}, {x: set() for x in ASPECTS}
    unreadable = set()
    corrected = False
    for i in group:
        read = reads[i]
        unreadable |= read["unreadable"]
        corrected = corrected or read["correction"]
        for (aspect, value, pos), (role, clause) in read["roles"].items():
            if role == "request":
                values[aspect].add(value)
            elif role == "procedure":
                procedure[aspect].add(value)
            elif role == "example":
                example[aspect].add(value)
        for items in read["negative"].values():
            one = {}
            for aspect, value, _ in items:
                one.setdefault(aspect, set()).add(value)
            forbidden.append({k: sorted(v) for k, v in sorted(one.items())})
        if not read["english"]:
            unreadable |= {x for x in ASPECTS if not values[x]}
    named = {x for x in ASPECTS if values[x] or procedure[x] or example[x] or any(x in f for f in forbidden)}
    if corrected:
        unreadable |= named                         # a correction or an addition that changes the request
    for aspect in ASPECTS:
        if procedure[aspect] and not values[aspect] and not any(aspect in f for f in forbidden):
            unreadable.add(aspect)                  # only a procedure names it: the evaluation's condition is not stated
    return {"metric": sorted(values["metric"]), "split": sorted(values["split"]), "dataset": sorted(values["dataset"]),
            "forbidden": sorted(forbidden, key=lambda f: json.dumps(f, sort_keys=True)),
            "procedure": {k: sorted(v) for k, v in procedure.items() if v},
            "example": {k: sorted(v) for k, v in example.items() if v},
            "unreadable": sorted(unreadable), "read": [lo, hi], "sha256": digest(text[lo:hi].encode())}


def request_fit(requested, numbers):
    """How the values a sentence states fit the request (B-96, B-105, B-107), kept apart from the check of
    the evidence. For each of metric, split and dataset:
      matched        the request names exactly one value to ask for and every stated value has it;
      person         it names several (a person decides which part is answered);
      unreadable     it names the condition in a way that cannot be read: a correction, only a procedure
                     ("after tuning on the test set"), a negation that cannot be placed, a name that is cut off;
      not_requested  it names none;
      not_applicable it is named but the sentence states no number, so nothing was compared.
    A stated value outside what the request asks for, or a value that has every condition a negative clause
    forbids, is a scope_mismatch; one that has only some of them waits for a person (`unreadable`); one that
    avoids them is recorded in `avoided`. A condition that is only a procedure or an example is not an
    evaluation condition and is not matched. An omitted condition is not a match."""
    fit = {"matched": [], "person": [], "not_requested": [], "not_applicable": [], "unreadable": [], "avoided": [],
           "requested": requested}
    unreadable = set(requested.get("unreadable", ()))
    forbidden = requested.get("forbidden", [])
    partial = set()

    def have(n, aspect):
        got = n["metric"] if aspect == "metric" else (n.get("conditions") or {}).get(aspect)
        return split_alias(got) if aspect == "split" and got else got
    for group in forbidden:
        if set(group) & unreadable:
            continue                                # the reach of the negation is unclear: a person decides
        for n in numbers:
            hits = [have(n, aspect) in values for aspect, values in group.items()]
            _require(not all(hits), "scope_mismatch")
            if any(hits):
                partial |= set(group)
    for aspect in ASPECTS:
        wanted = set(requested[aspect])
        named = bool(wanted) or any(aspect in f for f in forbidden) or aspect in unreadable
        if not numbers:
            fit["not_applicable" if named else "not_requested"].append(aspect)
            continue
        if aspect in unreadable or aspect in partial:
            fit["unreadable"].append(aspect)
            continue
        if not wanted:
            fit["not_requested"].append(aspect)
        else:
            for n in numbers:
                got = have(n, aspect)
                _require(got is not None and got in wanted, "scope_mismatch")
            (fit["matched"] if len(wanted) == 1 else fit["person"]).append(aspect)
        if any(aspect in f for f in forbidden):
            fit["avoided"].append(aspect)
    fit["notes"] = ["request_fit_unconfirmed"] if (fit["person"] or fit["unreadable"]) and numbers else []
    return fit


def _conditions_sentence(numbers):
    """A sentence that tells the reader the conditions the values are for (B-96), from closed values."""
    if not numbers:
        return ""
    conditions = numbers[0].get("conditions") or {}
    if any((n.get("conditions") or {}) != conditions for n in numbers):
        return ""
    parts = []
    if conditions.get("split"):
        parts.append(f"the {conditions['split']} split")
    if conditions.get("dataset"):
        parts.append(f"the {conditions['dataset']} dataset")
    return (" These values are for " + " of ".join(parts) + ".") if parts else ""


# ---------------------------------------------------------------------------------------------
# Generation and validation.

def _load(run):
    folder = Path(run)/FOLDER
    return (_read_json(folder/"evidence.json", []), _read_json(folder/"claims.json", []),
            _read_json(folder/"rendered.json", {}))


def duplicate_ids(items):
    """The identifiers that appear more than once among the dictionaries of a list (B-26). Evidence
    and claims are looked up by identifier; two entries with one identifier would make the answer
    depend on their order, so none of them is used."""
    seen, repeated = set(), set()
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            (repeated if item["id"] in seen else seen).add(item["id"])
    return sorted(repeated)


def generate(run, claim, specs, reviews, case_evidence):
    """(Rendered record) or raise Refusal. Pure in the files it reads."""
    _require(isinstance(claim, dict) and isinstance(claim.get("id"), str), "invalid_claim")
    template_id = claim.get("template")
    _require(template_id in TEMPLATES, "no_template")
    state, function = TEMPLATES[template_id]
    _require(claim.get("state") == state, "no_template")
    _require(isinstance(claim.get("slots"), dict), "invalid_slot")
    wanted = sorted({ref["evidence"] for ref in claim["slots"].values()
                     if isinstance(ref, dict) and "evidence" in ref})
    _require(not duplicate_ids(specs), "duplicate_evidence_id")
    by_id = {s.get("id"): s for s in specs if isinstance(s, dict)}
    _require(all(w in by_id for w in wanted), "invalid_slot")
    ev = {w: resolve(run, by_id[w], case_evidence) for w in wanted}
    for item in ev.values():
        item["_run"] = str(run)
    request = request_text(run, reviews, claim)
    text, numbers, comparison = function(claim, ev, request)
    _require(isinstance(claim.get("scope") or {}, dict), "scope_mismatch")
    # B-96: the request, the claim and the evidence are three things. The values must fit what the review
    # sentence asks for, whatever the claim's scope says; the fit is recorded apart from the evidence check.
    fit = request_fit(request_conditions(reviews, claim), numbers)
    text += _conditions_sentence(numbers)
    return dict(claim_id=claim["id"], issue=claim["issue"], state=state, template=template_id, text=text,
                text_sha256=digest(text.encode()), template_sha256=template_sha(template_id),
                claim_sha256=digest(claim), evidence_sha256s={k: v["sha256"] for k, v in ev.items()},
                numbers=numbers, comparison=comparison, scope=claim.get("scope") or {},
                request=claim["request"], request_fit=fit, rules_version=RULES)


def contradictions(records):
    """Codes for generated sentences that disagree with each other (section 6)."""
    codes, seen, requests = [], {}, {}
    for r in records:
        for n in r["numbers"]:
            key = (n["entity"], n["metric"], n["unit"], canonical(n["conditions"]).decode())
            if key in seen and seen[key] != n["value"]:
                codes.append(r["issue"] + ":generated_contradiction")
            seen.setdefault(key, n["value"])
        req = (r["issue"], tuple(r["request"]))
        requests.setdefault(req, set()).add(r["state"])
    for (issue, _), states in requests.items():
        if {"planned", "done"} <= states:
            codes.append(issue + ":generated_contradiction")
    return sorted(set(codes))


def _paragraphs(answer):
    import review
    return [p.strip() for p in review.PARAGRAPH.split(answer) if p.strip()]


def free_text_conflicts(records, answers, generated):
    """A free-text paragraph that names a generated entity with another number for the same metric."""
    codes = []
    for r in records:
        for n in r["numbers"]:
            for paragraph in _paragraphs(answers.get(r["issue"], "")):
                if paragraph in generated.get(r["issue"], {}):
                    continue
                pattern = re.escape(n["entity"]) + r"[^.]{0,40}?" + re.escape(METRICS[n["metric"]][0]) + \
                    r"[^.\d]{0,20}?(\d+(?:\.\d+)?)"
                for m in re.finditer(pattern, paragraph, re.I):
                    if _decimal(m.group(1)) != _decimal(n["value"]) and not n["shown"].startswith(m.group(1)):
                        codes.append(r["issue"] + ":generated_contradiction")
    return sorted(set(codes))


def validate(run, reviews, answers, case_evidence):
    """({issue: {paragraph: claim_id}}, codes, records) for the bindings that hold now.

    A binding holds when re-generating the claim from the current files gives exactly the stored
    record and the stored text is one paragraph of the issue's answer. Otherwise the paragraph is
    free text again (it is not in the returned map) and a code says why."""
    run = Path(run)
    if not (run/FOLDER).exists():
        return {}, [], []
    specs, claim_list, rendered = _load(run)
    valid, codes, records = {}, [], []
    if duplicate_ids(specs) or duplicate_ids(claim_list):
        # B-26: with a repeated identifier no stored binding can be trusted, whichever entry comes first.
        return {}, sorted({f"{stored.get('issue')}:generated_evidence_changed" for stored in rendered.values()}), []
    claims_by_id = {c.get("id"): c for c in claim_list if isinstance(c, dict)}
    for claim_id, stored in sorted(rendered.items()):
        issue = stored.get("issue")
        claim = claims_by_id.get(claim_id)
        try:
            _require(claim is not None, "claim_missing")
            fresh = generate(run, claim, specs, reviews, case_evidence)
        except Refusal:
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        except (OSError, KeyError, TypeError, ValueError):
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        if fresh != stored:
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        paragraphs = _paragraphs(answers.get(issue, ""))
        if paragraphs.count(stored["text"]) != 1:
            codes.append(f"{issue}:generated_text_edited")
            continue
        valid.setdefault(issue, {})[stored["text"]] = claim_id
        records.append(stored)
        for note in (((stored.get("comparison") or {}).get("notes") or []) + ((stored.get("request_fit") or {}).get("notes")
                                                                             or [])):
            codes.append(f"{issue}:generated_{note}")
    codes += contradictions(records) + free_text_conflicts(records, answers, valid)
    return valid, sorted(set(codes)), records


def _safe_detail(detail):
    """A refusal's detail reduced to closed codes and short identifiers (B-78): no source text and no
    free strings are copied into refusals.json."""
    if not isinstance(detail, dict):
        return None
    ident = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
    out = {}
    for key in ("evidence", "source"):
        if isinstance(detail.get(key), str) and ident.fullmatch(detail[key]):
            out[key] = detail[key]
    conflicts = []
    for item in detail.get("conflicts") or []:
        if not isinstance(item, dict):
            continue
        where, kind, metric = item.get("where"), item.get("kind"), item.get("metric")
        if (isinstance(where, str) and re.fullmatch(r"finding|passage [1-9]\d{0,3}", where) and kind in CONFLICT_REASONS
                and metric in METRICS):
            conflicts.append(dict(where=where, kind=kind, metric=metric))
    if conflicts:
        out["conflicts"] = conflicts[:20]
    return out or None


def render(run, insert=False):
    """Generate every claim; write rendered.json and refusals.json; optionally append each new
    paragraph to its issue in response.md. Returns a summary."""
    import review
    run = Path(run)
    specs, claim_list, _ = _load(run)
    reviews = review.sections(review.read(run/"reviews.md"))
    case_evidence = review.parse(review.read(run/"evidence.json"))
    rendered, refusals = {}, []
    repeated = [reason for reason, ids in (("duplicate_evidence_id", duplicate_ids(specs)),
                                           ("duplicate_claim_id", duplicate_ids(claim_list))) if ids]
    for claim in claim_list if repeated else []:
        refusals.append(dict(claim=claim.get("id") if isinstance(claim, dict) else None,
                             issue=claim.get("issue") if isinstance(claim, dict) else None,
                             template=claim.get("template") if isinstance(claim, dict) else None,
                             reason=repeated[0]))
    if repeated:
        _write_json(run/FOLDER/"rendered.json", {})
        _write_json(run/FOLDER/"refusals.json", refusals)
        return dict(rendered=[], refusals=refusals)
    for claim in claim_list:
        try:
            record = generate(run, claim, specs, reviews, case_evidence)
            rendered[record["claim_id"]] = record
        except Refusal as exc:
            entry = dict(claim=claim.get("id") if isinstance(claim, dict) else None,
                         issue=claim.get("issue") if isinstance(claim, dict) else None,
                         template=claim.get("template") if isinstance(claim, dict) else None,
                         reason=str(exc))
            detail = _safe_detail(getattr(exc, "detail", None))
            if detail:
                entry["detail"] = detail
            refusals.append(entry)
    bad = contradictions(list(rendered.values()))
    for code in bad:
        issue = code.split(":", 1)[0]
        for cid in [c for c, r in rendered.items() if r["issue"] == issue]:
            refusals.append(dict(claim=cid, issue=issue, template=rendered[cid]["template"], reason="contradiction"))
            del rendered[cid]
    _write_json(run/FOLDER/"rendered.json", rendered)
    _write_json(run/FOLDER/"refusals.json", refusals)
    if insert and rendered:
        draft = review.read(run/"response.md")
        answers = review.sections(draft)
        for record in rendered.values():
            if record["text"] in _paragraphs(answers.get(record["issue"], "")):
                continue
            draft = _append(draft, record["issue"], record["text"])
            answers = review.sections(draft)
        (run/"response.md").write_text(draft, encoding="utf-8", newline="\n")
    return dict(rendered=sorted(rendered), refusals=refusals)


def _append(draft, issue, text):
    """The draft with the paragraph added at the end of the issue's answer."""
    import review
    answers = review.sections(draft)
    answers[issue] = (answers.get(issue, "").rstrip() + "\n\n" + text).strip()
    return "".join(f"## {k}\n\n{v.strip()}\n\n" for k, v in answers.items()).rstrip("\n") + "\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = cli.add_subparsers(dest="action", required=True)
    r = sub.add_parser("render")
    r.add_argument("run", type=Path)
    r.add_argument("--insert", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("run", type=Path)
    args = cli.parse_args(argv)
    import review
    try:
        if args.action == "render":
            result = render(args.run, args.insert)
        else:
            reviews = review.sections(review.read(args.run/"reviews.md"))
            answers = review.sections(review.read(args.run/"response.md"))
            valid, codes, _ = validate(args.run, reviews, answers, review.parse(review.read(args.run/"evidence.json")))
            result = dict(valid={k: sorted(v.values()) for k, v in valid.items()}, codes=codes)
    except (Refusal, review.Invalid) as exc:
        print(json.dumps({"errors": [str(exc)]}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
