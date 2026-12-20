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
    """Message is a reason code from BUILDER-SPEC.md section 7."""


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
        if "unit_id" in columns and len(columns) >= 3:
            return delimiter, columns
    return None


def holds_both_entities(run, name, subject, object_):
    """True when the file is a per-unit table that carries both compared entities (the same units
    measured twice). The one reader behind paired_cells and the independent-design check."""
    header = _table_header(run, name)
    return header is not None and {subject, object_} <= set(header[1])


def read_units(run, name, subject, object_):
    """{unit_id: (subject outcome, object outcome)} from a per-unit file. The columns `unit_id`, the
    subject and the object must each appear exactly once in the header (a repeated column name is
    ambiguous and refused, B-17); every row has the header's width; unit identifiers are unique and
    the outcomes are 0 or 1."""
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
        _require(uid and uid not in units and a in ("0", "1") and b in ("0", "1"), "inference_mismatch")
        units[uid] = (a == "1", b == "1")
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


def _makers(records, name, sha=None):
    return [r for r in records if any(f["name"] == name and (sha is None or f["sha256"] == sha) for f in r["outputs"])]


def _trace(run, records, state, index, roots):
    """The files that fed `roots`, found by following registered runs backwards, and the inputs
    that cannot be followed. `roots` is [(name, sha256 as the consumer registered it, index of the
    consumer)]. A file is followed to the runs that output the same name with the same digest and
    were registered before the consumer. Rules:
      * no such run: the file is an outside input; it is examined itself and goes no further;
      * the same digest is output only by a LATER run: contradictory record order, refused;
      * a followed run that is not `registered` now (changed or missing artifact): refused;
      * an input registered by digest only (not rechecked) cannot be read: listed as untraced, not
        treated as evidence of pairing or of independence;
      * each (file, digest) is visited once, so a cycle cannot loop.
    Runs unrelated to the roots are never visited."""
    files, untraced, seen, stack = [], set(), set(), list(roots)
    while stack:
        name, sha, bound = stack.pop()
        if (name, sha) in seen:
            continue
        seen.add((name, sha))
        files.append(name)
        makers = _makers(records, name, sha)
        earlier = [m for m in makers if index[m["run_id"]] < bound]
        _require(earlier or not makers, "inference_design_unknown")
        for m in earlier:
            _require(state[m["run_id"]]["status"] == "registered", "inference_design_unknown")
            for f in m["inputs"]:
                if f["verifiable"]:
                    stack.append((f["name"], f["sha256"], index[m["run_id"]]))
                else:
                    untraced.add(f["name"])
    return files, sorted(untraced)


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
        inputs = {f["name"]: f for f in stats["inputs"] if f["verifiable"]}
        _require(set(results_names) <= set(inputs), "inference_mismatch")
        _require(plan_name in inputs and inputs[plan_name]["sha256"] == _file_sha(run, plan_name), "inference_mismatch")
        declared = {f["name"] for f in stats["inputs"] if not f["verifiable"]}
        tables = {}
        for name in sorted(inputs):
            rows = _maybe_results(run, name)
            if rows is not None:
                tables[name] = rows
        _require(set(results_names) <= set(tables), "inference_mismatch")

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
            makers = _makers(records, name)
            _require(len(makers) == 1, "inference_mismatch")
            maker = makers[0]
            _require(state[maker["run_id"]]["status"] == "registered" and index[maker["run_id"]] < index[stats_id],
                     "inference_mismatch")
            _require(next(f["sha256"] for f in maker["outputs"] if f["name"] == name) == inputs[name]["sha256"],
                     "inference_mismatch")
        checks, observations, listed_untraced = {}, set(), set(declared)
        for r in data["comparisons"]:
            t = plan[r["id"]]
            (name_a, row_a), (name_b, row_b) = matched[r["id"]]
            ca, cb = row_a["count"], row_b["count"]
            obs = t["observations"]
            from_tables = [(n, inputs[n]["sha256"], index[stats_id]) for n in sorted({name_a, name_b})]
            if t["design"] == "paired":
                _require(isinstance(obs, str) and obs in inputs, "inference_mismatch")
                units = read_units(run, obs, t["subject"], t["object"])
                cells = [0, 0, 0, 0]
                for a, b in units.values():
                    cells[0 if a and b else 1 if a else 2 if b else 3] += 1
                total = sum(cells)
                _require(r.get("basis") == "paired" and r.get("pairs") == cells, "inference_mismatch")
                _require(r.get("a") == [cells[0] + cells[1], total] and r.get("b") == [cells[0] + cells[2], total],
                         "inference_mismatch")
                _require(r["a"] == ca and r["b"] == cb, "inference_mismatch")
                # B-17: the per-unit files behind the results tables must agree with the test's file.
                files, untraced = _trace(run, records, state, index, from_tables)
                not_compared = []
                for name in sorted(set(files) - {obs}):
                    if not holds_both_entities(run, name, t["subject"], t["object"]):
                        continue
                    try:
                        source = read_units(run, name, t["subject"], t["object"])
                    except Refusal:
                        not_compared.append(name)
                        continue
                    cells_source = [0, 0, 0, 0]
                    for a, b in source.values():
                        cells_source[0 if a and b else 1 if a else 2 if b else 3] += 1
                    total_source = sum(cells_source)
                    # A file whose margins are the results tables' counts is where those counts came
                    # from: same cells, and the same outcome for every unit identifier both files
                    # hold. A file with other margins (another split, another sample) is not that
                    # source and is left alone.
                    if ([cells_source[0] + cells_source[1], total_source] == ca
                            and [cells_source[0] + cells_source[2], total_source] == cb):
                        if cells_source != cells or any(units[u] != v for u, v in source.items() if u in units):
                            raise Refusal("inference_observation_conflict")
                observations.add(obs)
                listed_untraced |= set(untraced)
                checks[r["id"]] = dict(
                    machine=["counts", "order", "conditions", "pair counts from the per-unit file",
                             "unit-by-unit agreement with per-unit files behind the results tables"],
                    person=["that the unit identifiers are the same experimental units"]
                    + ([f"per-unit files not comparable: {', '.join(not_compared)}"] if not_compared else []))
            else:
                _require(r.get("basis") in INDEPENDENT_BASES, "inference_mismatch")
                _require(r.get("a") == ca and r.get("b") == cb, "inference_mismatch")
                _require(obs is None or obs in inputs, "inference_design_unknown")
                roots = [(n, f["sha256"], index[stats_id]) for n, f in inputs.items()] + from_tables
                files, untraced = _trace(run, records, state, index, roots)
                for name in sorted(set(files) | ({obs} if obs else set())):
                    if holds_both_entities(run, name, t["subject"], t["object"]):
                        raise Refusal("inference_design_conflict")
                listed_untraced |= set(untraced)
                checks[r["id"]] = dict(
                    machine=["counts", "order", "conditions", "registered provenance of the results tables",
                             "no per-unit file holding both entities among the traced inputs"],
                    person=["that the two samples are independent"])
        # Inputs that could not be read are one list for the whole check, direct inputs included (B-19).
        for check in checks.values():
            if listed_untraced:
                check["person"] = check["person"] + [
                    f"inputs not traced (registered by digest only): {', '.join(sorted(listed_untraced))}"]
        used = dict(tables=[dict(name=n, sha256=inputs[n]["sha256"],
                                 run_id=_makers(records, n)[0]["run_id"]) for n in sorted(relevant)],
                    plan=plan_name, observations=sorted(observations))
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


NEGATION = re.compile(r"\b(?:not|no|never|without|neither|nor|cannot|isn't|wasn't|didn't|doesn't|don't|hasn't|haven't)\b|n't\b")
# Words that make a bare number a quantity of something else (time, size, rate), by exact word.
OTHER_UNIT = re.compile(r"\s*(?:ms|milliseconds?|s|secs?|seconds?|mins?|minutes?|h|hours?|us|\u00b5s|\u03bcs|ns|"
                        r"kb|mb|gb|tb|bytes?|percent|points?|pp|x|fps)\b")
MS_UNIT = re.compile(r"\s*(?:ms|milliseconds?)\b")
SENTENCE_END = re.compile(r"[.!?](?=\s)")


def _word(word):
    """A pattern that finds the word only as a whole word ("accuracy" is not in "inaccuracy")."""
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])", re.I)


def confirming_tokens(text, row):
    """[(start, end)] of the numbers in `text` that state this row's value (fixes B-7, B-20): whole,
    with the row's unit, next to this row's metric word in the same sentence, with no other metric
    word or number between them and no negation earlier in the sentence. The metric word is matched
    as a whole word; the unit after the number must be the row's (a percent sign for "%", "ms" or
    "milliseconds" for "ms") and no time, size or rate unit may follow a unitless number. Offsets
    are in the NFKC-normalised text. Where this cannot tell, it does not confirm."""
    text = unicodedata.normalize("NFKC", text)
    metric_words = {k: v[0].lower() for k, v in METRICS.items()}
    wanted = Decimal(row["value"])
    ends = [m.end() for m in SENTENCE_END.finditer(text)]
    found = []
    for value, percent, start, end in number_tokens(text):
        if value != wanted or percent != (row["unit"] == "%"):
            continue
        rest = text[end:end + 24].lower()
        if row["unit"] == "ms":
            if not MS_UNIT.match(rest):
                continue
        elif OTHER_UNIT.match(rest):
            continue
        sentence_start = max([0] + [e for e in ends if e <= start])
        prefix = text[sentence_start:start].lower()
        if NEGATION.search(prefix):
            continue
        before = prefix[-40:]
        positions = [m for m in _word(metric_words[row["metric"]]).finditer(before)]
        if not positions:
            continue
        between = before[positions[-1].end():]
        others = [w for k, w in metric_words.items() if k != row["metric"] and _word(w).search(between)]
        if not others and not number_tokens(between):
            found.append((start, end))
    return found


def quote_confirms(quote, row):
    """True when a quotation states this row's value (see confirming_tokens)."""
    return bool(confirming_tokens(quote, row))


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
                named = split_names(text[own[0]:own[1]])
                others = set().union(*[split_names(text[x:y]) for x, y in covered if (x, y) != own])
                if named:
                    verdicts.append("consistent" if named == {want} else "ambiguous" if want in named
                                    else "contradictory")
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
        if not papers:
            return "succeeded_empty", record
        if record["result"]["has_more"] or len(papers) >= limit:
            return "partial", record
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
    import execution_record
    record = execution_record.assess(run).get(run_id)
    _require(record is not None and record["status"] == "registered" and output in record["outputs"],
             "no_registered_run")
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
        texts = [str(source.get("finding", ""))] + [str(p) for p in record.get("passages", [])]
        # Fix B-7: each value needs a person's confirmation that quotes the verified text. The quote
        # must be in the finding or a checked passage and must state the value, whole, with its unit,
        # next to the metric word. Entity, conditions and location are what the person confirms.
        confirmations = (spec.get("primary_check") or {}).get("values", [])
        values = []
        for row, item in zip(_select(rows, spec.get("select", [])), spec.get("select", [])):
            locator = item.get("locator", "")
            _require(isinstance(locator, str) and LOCATION.fullmatch(locator), "invalid_location_label")
            _require(any(value == Decimal(row["value"]) for t in texts for value, _, _, _ in number_tokens(t)),
                     "value_not_in_source")
            # B-10/B-14: the evaluation split is read from the sentence that states the confirmed
            # value, never from words elsewhere in the source (see quote_verdict).
            match, verdicts = [], []
            for c in confirmations:
                if not (isinstance(c, dict) and c.get("entity") == row["entity"] and c.get("metric") == row["metric"]
                        and c.get("value") == row["value"] and c.get("locator") == locator
                        and isinstance(c.get("quote"), str)
                        and all(c.get(k) == row["conditions"].get(k) for k in CONDITION_KEYS)
                        and any(c["quote"] in t for t in texts) and quote_confirms(c["quote"], row)):
                    continue
                # B-14: the split is read from the sentence that states the value, wherever the
                # quotation begins and however many sentences it spans.
                verdict = quote_verdict(c["quote"], texts, row)
                if verdict == "contradictory":
                    raise Refusal("source_condition_mismatch")
                if verdict in ("ambiguous", "unlocated"):
                    continue                       # not machine-confirmed: waits for a person
                match.append(c)
                verdicts.append(verdict)
            stated = bool(verdicts) and all(v == "consistent" for v in verdicts)
            if verification == "primary_verified" and not match:
                verification = "metadata_matched"   # not confirmed value by value: not a verified claim
            values.append(dict(row, locator=locator, confirmed=dict(
                machine=["value", "unit", "metric word next to the value"] + (["split"] if stated and match else []),
                person=["entity", "dataset", "location"] + ([] if stated and match else ["split"]) + ["setting"])))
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
        try:
            own = canonical_candidate_id(public_identifier(str(record.get("url", ""))))
        except Refusal:
            own = None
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
            ids = [p.get("id") for p in (saved or {}).get("result", {}).get("data", [])]
            # B-11/B-15: an identifier is listed once, in its canonical form; every other candidate is
            # counted, never dropped, and holds the summary (it cannot be reviewed by id).
            known = [canonical_candidate_id(i) for i in ids]
            searches.append(dict(line=s["line"], limit=s["limit"], purpose=s["purpose"], outcome=state,
                                 candidates=sorted({k for k in known if k}), unlisted=known.count(None),
                                 includes_source=own is not None and own in known))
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
        _require(isinstance(plan_name, str) and plan_name in record["inputs"], "inference_mismatch")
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
        first_plan = next((i for i, r in enumerate(records) if any(
            f["name"] == plan_name and f["sha256"] == plan_sha for f in r["outputs"] + r["inputs"])), None)
        used_names = {t["name"] for t in used["tables"]}
        first_results = next((i for i, r in enumerate(records) if any(
            f["name"] in used_names for f in r["outputs"])), None)
        _require(first_results is not None, "inference_mismatch")
        preregistered = first_plan is not None and first_plan < first_results
        caveats = sorted(set(str(w) for w in data.get("warnings", []) if isinstance(w, str))
                         | ({"methods_disagree"} if row.get("methods_disagree") or disagree else set()))
        out.update(sha256=digest([record["record_sha256"], _file_sha(run, spec["output"]), plan_sha, used,
                                  [r["record_sha256"] for r in records]]),
                   verification="registered", run_id=spec["run_id"], inputs=record["inputs"], comparison=row["id"],
                   results=sorted(results_names), plan=plan_name, target=target, preregistered=preregistered,
                   design_check=design_check, evidence_set=used,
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
    _require(ea["output"] in (e_inf.get("results") or []), "inference_mismatch")
    _require(METRICS[a["metric"]][1] == "proportion" and a["count"] and b["count"], "inference_mismatch")
    _require(info["a"] == a["count"] and info["b"] == b["count"], "inference_mismatch")
    _require(ea["id"] == eb["id"] or (ea["output"] == eb["output"] and ea["output_sha256"] == eb["output_sha256"]),
             "inference_mismatch")
    import execution_record
    records = {r["run_id"]: r for r in execution_record.load(Path(e_inf["_run"]))}
    artifact = [f for f in records[e_inf["run_id"]]["inputs"] if f["name"] == ea["output"]]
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
                text += (f" As an exploratory analysis (the comparison plan was recorded after the results), the "
                         f"{test} gave p = {show_p(adjusted)}; no confirmatory conclusion is drawn.")
            text += (" The comparison plan, its family and the design are recorded by the authors; the timing"
                     " of the plan is not independently time-stamped.")
            if "methods_disagree" in e["caveats"]:
                # F5: the calculation's own warning is kept in the sentence.
                text += (" The exact test and the conservative paired interval disagree, so no direction is"
                         " claimed from the test.")
        inference = dict(evidence=e["id"], comparison=e["comparison"], tested=info["tested"],
                         p_holm=info["p_holm"], planned=info["planned"], a=info["a"], b=info["b"],
                         design=e["target"]["design"], preregistered=e["preregistered"], caveats=e["caveats"],
                         design_check=e["design_check"], evidence_set=e["evidence_set"])
        notes = ["plan_self_recorded"] + ([] if e["preregistered"] else ["inference_exploratory"]) + \
            (["methods_disagree"] if "methods_disagree" in e["caveats"] else [])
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
    _require(e["verification"] == "primary_verified", "source_not_primary_verified")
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
    try:
        own = canonical_candidate_id(public_identifier(e["public_id"]))
    except Refusal:
        own = None
    # B-22: the cited source returning in a challenge search is an ordinary duplicate and is not
    # listed, unless a person judged it contradicting or unclear; those judgements stand.
    found = sorted({c for s in challenge for c in s["candidates"]
                    if c != own or e["challenge_review"].get(c) in ("contradicts", "unclear")})
    name = lambda c: c + (" (the cited source itself)" if c == own else "")
    unreviewed = [c for c in found if e["challenge_review"].get(c) in (None, "unclear")]
    contradicting = [c for c in found if e["challenge_review"].get(c) == "contradicts"]
    unlisted = sum(s["unlisted"] for s in challenge)
    if unreviewed:
        text += (f" A recorded search for contradicting work found {len(unreviewed)} candidate"
                 f"{'s' if len(unreviewed) != 1 else ''} ({', '.join(name(c) for c in unreviewed)}) not yet checked "
                 "against the original text.")
    if unlisted:
        text += (f" The same search returned {unlisted} further candidate{'s' if unlisted != 1 else ''} whose "
                 "identifier is not in a supported format; not listed here and not yet checked against the "
                 "original text.")
    if contradicting:
        text += (f" The authors judged {', '.join(name(c) for c in contradicting)} to report a contradicting result.")
    notes = (["challenge_candidates_unreviewed"] if unreviewed or unlisted else []) + \
            (["contradicting_source_recorded"] if contradicting else [])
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


# ---------------------------------------------------------------------------------------------
# Generation and validation.

def _load(run):
    folder = Path(run)/FOLDER
    return (_read_json(folder/"evidence.json", []), _read_json(folder/"claims.json", []),
            _read_json(folder/"rendered.json", {}))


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
    by_id = {s.get("id"): s for s in specs if isinstance(s, dict)}
    _require(all(w in by_id for w in wanted), "invalid_slot")
    ev = {w: resolve(run, by_id[w], case_evidence) for w in wanted}
    for item in ev.values():
        item["_run"] = str(run)
    request = request_text(run, reviews, claim)
    text, numbers, comparison = function(claim, ev, request)
    _require(isinstance(claim.get("scope") or {}, dict), "scope_mismatch")
    return dict(claim_id=claim["id"], issue=claim["issue"], state=state, template=template_id, text=text,
                text_sha256=digest(text.encode()), template_sha256=template_sha(template_id),
                claim_sha256=digest(claim), evidence_sha256s={k: v["sha256"] for k, v in ev.items()},
                numbers=numbers, comparison=comparison, scope=claim.get("scope") or {},
                request=claim["request"], rules_version=RULES)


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
    claims_by_id = {c.get("id"): c for c in claim_list if isinstance(c, dict)}
    valid, codes, records = {}, [], []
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
        for note in ((stored.get("comparison") or {}).get("notes") or []):
            codes.append(f"{issue}:generated_{note}")
    codes += contradictions(records) + free_text_conflicts(records, answers, valid)
    return valid, sorted(set(codes)), records


def render(run, insert=False):
    """Generate every claim; write rendered.json and refusals.json; optionally append each new
    paragraph to its issue in response.md. Returns a summary."""
    import review
    run = Path(run)
    specs, claim_list, _ = _load(run)
    reviews = review.sections(review.read(run/"reviews.md"))
    case_evidence = review.parse(review.read(run/"evidence.json"))
    rendered, refusals = {}, []
    for claim in claim_list:
        try:
            record = generate(run, claim, specs, reviews, case_evidence)
            rendered[record["claim_id"]] = record
        except Refusal as exc:
            refusals.append(dict(claim=claim.get("id") if isinstance(claim, dict) else None,
                                 issue=claim.get("issue") if isinstance(claim, dict) else None,
                                 template=claim.get("template") if isinstance(claim, dict) else None,
                                 reason=str(exc)))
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
