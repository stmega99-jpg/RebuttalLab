"""Structured facts of E and S elements (content.facts): closed shape, digests, identity keys and pair classification.

A fact is a record of ONE observation of ONE statistic. Its identity (what is measured, under which conditions, which
observation) is kept apart from its value, so that two facts can be compared without reading any sentence.
"""
import re

import math
from fractions import Fraction

from . import numeric as nm
from . import vocab
from .canon import digest

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_ENTITY = re.compile(r"[a-z][a-z0-9_-]{0,31}")
CONDITION_KEYS = ("dataset_version", "setting", "population_id", "time_id")
NOT_APPLICABLE, UNKNOWN = "not_applicable", "unknown"
VARIANTS = ("standard", "balanced", "binary", "micro", "macro", "weighted", "per_class")
AGGREGATIONS = ("single", "mean", "median", "max", "min")
ROLES = ("single_run", "aggregate")
SOURCE_KINDS = ("primary_text", "secondary_citation", "author_summary", "figure_reading")
UNVERIFIED_KINDS = ("secondary_citation", "author_summary", "figure_reading")
RESERVED_CONTENT_KEYS = frozenset({"metric", "dataset", "split", "value", "entity", "scale", "unit", "setting", "population_id",
                                   "time_id"})
MAX_FACTS_PER_ELEMENT = 50
MAX_FACTS_TOTAL = 400
MAX_GROUP = 40
# which variants a metric has (accuracy has no averaging; precision, recall and f1 need one: there is no unqualified "standard" there)
VARIANTS_OF = {"accuracy": ("standard", "balanced"), "precision": ("binary", "micro", "macro", "weighted", "per_class"),
               "recall": ("binary", "micro", "macro", "weighted", "per_class"), "f1": ("binary", "micro", "macro", "weighted", "per_class")}
CONDITION_KINDS = ("value", "unknown", "not_applicable")
# Words that name a STATE of a condition. The state is stated by `kind`; such a word as the identifier of a concrete value is refused
# (compared without case and without the separators - _ .), so that "unspecified" cannot pass as a dataset version or a population.
# The list is a second guard: the first one is the structure, which does not depend on any word.
STATE_WORDS = frozenset({"unknown", "unspecified", "notapplicable", "na", "none", "null", "nil", "tbd", "undefined", "unset", "notstated",
                         "notreported", "notgiven", "unreported", "default", "any", "all"})
_COMMON = ("fact_id", "entity", "metric", "metric_variant", "class_name", "positive_class", "aggregation", "dataset", "dataset_version", "split",
           "setting", "population_id", "time_id", "value", "observed_counts", "n_eval")
_E_EXTRA = ("run",)
_S_EXTRA = ("source", "source_check")


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _id(v):
    return isinstance(v, str) and bool(_ID.fullmatch(v))


def _cond(v):
    """A condition is stated, not guessed from a word: {"kind": "value", "id": <identifier>}, {"kind": "unknown"} or
    {"kind": "not_applicable"} (an id only with kind value). No identifier is reserved, so none can pass as a state."""
    if not (isinstance(v, dict) and set(v) == {"kind", "id"} and v["kind"] in CONDITION_KINDS):
        return False
    if v["kind"] != "value":
        return v["id"] is None
    return _id(v["id"]) and re.sub(r"[-_.]", "", v["id"]).casefold() not in STATE_WORDS


def fact_problems(kind, fact):
    """Problems of one fact record (closed shape); empty when well-formed."""
    if not isinstance(fact, dict):
        return ["fact: expected_object"]
    allowed = set(_COMMON) | set(_E_EXTRA if kind == "E" else _S_EXTRA) | {"verification"}
    out = [f"{k}: unknown_key" for k in sorted(set(fact) - allowed)]
    out += [f"{k}: missing_key" for k in sorted((set(_COMMON) | set(_E_EXTRA if kind == "E" else _S_EXTRA)) - set(fact))]
    if out:
        return out
    if not _id(fact["fact_id"]):
        out.append("fact_id: bad_id")
    if not (isinstance(fact["entity"], str) and _ENTITY.fullmatch(fact["entity"])):
        out.append("entity: bad_entity")
    if fact["metric"] not in vocab.METRICS:
        out.append("metric: not_in_vocabulary")
    if fact["metric_variant"] not in VARIANTS:
        out.append("metric_variant: not_in_vocabulary")
    elif fact["metric"] in vocab.METRICS and fact["metric_variant"] not in VARIANTS_OF[fact["metric"]]:
        out.append(f"metric_variant: {fact['metric_variant']} is not a variant of {fact['metric']}")
    if fact["metric_variant"] == "per_class":
        if not _id(fact["class_name"]):
            out.append("class_name: required for per_class")
    elif fact["class_name"] is not None:
        out.append("class_name: only for per_class")
    if fact["metric_variant"] == "binary":
        if not _id(fact["positive_class"]):
            out.append("positive_class: required for binary")
    elif fact["positive_class"] is not None:
        out.append("positive_class: only for binary")
    if fact["aggregation"] not in AGGREGATIONS:
        out.append("aggregation: not_in_vocabulary")
    if not _id(fact["dataset"]):
        out.append("dataset: bad_id")
    if fact["split"] not in vocab.SPLITS:
        out.append("split: not_in_vocabulary")
    for key in CONDITION_KEYS:
        if not _cond(fact[key]):
            out.append(f"{key}: bad_condition")
    out += ["value." + p if not p.startswith("value") else p for p in nm.value_problems(fact["value"])]
    out += nm.counts_problems(fact["observed_counts"], fact["n_eval"])
    if kind == "E":
        out += _run_problems(fact["run"], fact["aggregation"])
    else:
        out += _source_problems(fact["source"], fact["source_check"], fact["aggregation"])
    return out


def _run_problems(run, aggregation):
    if not (isinstance(run, dict) and set(run) == {"run_id", "seed", "protocol_id", "statistic_role", "group_id", "k"}):
        return ["run: bad_shape"]
    out = []
    if not _id(run["run_id"]):
        out.append("run.run_id: bad_id")
    if not (run["seed"] is None or (_int(run["seed"]) and 0 <= run["seed"] <= nm.MAX_INT)):
        out.append("run.seed: bad_seed")
    if not _id(run["protocol_id"]):
        out.append("run.protocol_id: bad_id")
    if run["statistic_role"] not in ROLES:
        out.append("run.statistic_role: not_in_vocabulary")
    elif (run["statistic_role"] == "single_run") != (aggregation == "single"):
        out.append("run.statistic_role: must be single_run exactly when the aggregation is single")
    if not (run["group_id"] is None or _id(run["group_id"])):
        out.append("run.group_id: bad_id")
    if run["statistic_role"] == "aggregate":
        if run["group_id"] is None or not (_int(run["k"]) and 2 <= run["k"] <= 1000):
            out.append("run: an aggregate needs group_id and k of at least 2")
    elif run["k"] is not None:
        out.append("run.k: only for an aggregate")
    return out


def _source_problems(source, check, aggregation):
    out = []
    if not (isinstance(source, dict) and set(source) == {"study_id", "source_version", "locator", "statistic_role", "source_kind",
                                                          "group_id", "k", "cited_primary"}):
        return ["source: bad_shape"]
    for k in ("study_id", "source_version", "locator"):
        if not _id(source[k]):
            out.append(f"source.{k}: bad_id")
    if source["source_kind"] not in SOURCE_KINDS:
        out.append("source.source_kind: not_in_vocabulary")
    if source["statistic_role"] not in ROLES:
        out.append("source.statistic_role: not_in_vocabulary")
    elif (source["statistic_role"] == "single_run") != (aggregation == "single"):
        out.append("source.statistic_role: must be single_run exactly when the aggregation is single")
    if not (source["group_id"] is None or _id(source["group_id"])):
        out.append("source.group_id: bad_id")
    if source["statistic_role"] == "aggregate" and (source["group_id"] is None or not (_int(source["k"]) and 2 <= source["k"] <= 1000)):
        out.append("source: an aggregate needs group_id and k of at least 2")
    cp = source["cited_primary"]
    if not (cp is None or (isinstance(cp, dict) and set(cp) == {"element_id", "fact_id", "version", "fact_digest"} and _id(cp["element_id"])
                           and _id(cp["fact_id"]) and _int(cp["version"]) and cp["version"] >= 1
                           and isinstance(cp["fact_digest"], str) and re.fullmatch(r"[0-9a-f]{64}", cp["fact_digest"]))):
        out.append("source.cited_primary: null or {element_id, fact_id, version, fact_digest}")
    elif cp is not None and source["source_kind"] == "primary_text":
        out.append("source.cited_primary: a primary text cites no other primary")
    if source["statistic_role"] == "single_run" and source["k"] is not None:
        out.append("source.k: only for an aggregate")
    if not (isinstance(check, dict) and set(check) == {"check_state", "check_element", "checked_by", "checked_version"}):
        return out + ["source_check: bad_shape"]
    if check["check_state"] not in ("not_checked", "checked"):
        out.append("source_check.check_state: not_in_vocabulary")
    elif check["check_state"] == "not_checked" and any(check[k] is not None for k in ("check_element", "checked_by", "checked_version")):
        out.append("source_check: a not_checked record carries no check data")
    elif check["check_state"] == "checked" and not (_id(check["check_element"]) and _id(check["checked_by"]) and _int(check["checked_version"])
                                              and check["checked_version"] >= 1):
        out.append("source_check: a checked record needs check_element, checked_by and checked_version")
    return out


def content_problems(kind, content):
    """Reserved flat keys are refused (the facts are the only place of a measured value); then every fact is checked."""
    if kind not in ("E", "S"):
        return []
    out = [f"content.{k}: reserved_key_use_facts" for k in sorted(set(content) & RESERVED_CONTENT_KEYS)]
    facts = content.get("facts", [])
    if not isinstance(facts, list):
        return out + ["content.facts: expected_list"]
    if len(facts) > MAX_FACTS_PER_ELEMENT:
        out.append("content.facts: too_many_facts")
        return out
    ids = [f.get("fact_id") for f in facts if isinstance(f, dict)]
    out += [f"content.facts: duplicate fact_id {d}" for d in sorted({i for i in ids if ids.count(i) > 1}, key=str)]
    for i, fact in enumerate(facts):
        out += [f"content.facts[{i}].{p}" for p in fact_problems(kind, fact)]
    return out


def fact_digest(fact):
    """The digest of a fact: original notation, resolution, counts and every identity field; NOT the verification record."""
    return digest({k: v for k, v in fact.items() if k != "verification"})


class Fact:
    def __init__(self, element, d):
        self.eid, self.kind, self.version, self.d = element["id"], element["kind"], element["version"], d
        self.id = d["fact_id"]
        self.digest = fact_digest(d)
        self.fv = nm.FactValue(d["value"])
        self.family = element["kind"]

    @property
    def ref(self):
        return (self.eid, self.id)

    @property
    def core(self):
        d = self.d
        return (d["entity"], d["metric"], d["dataset"], d["split"])

    def cond(self, key):
        """(kind, id) of a condition."""
        c = self.d[key]
        return (c["kind"], c["id"])

    @property
    def measure(self):
        d = self.d
        return (d["entity"], d["metric"], d["metric_variant"], d["class_name"], d["positive_class"], d["aggregation"], d["dataset"],
                d["split"]) + tuple(self.cond(k) for k in CONDITION_KEYS)

    @property
    def measure_without_aggregation(self):
        m = self.measure
        return m[:5] + m[6:]

    @property
    def what(self):
        """What is measured, without the conditions (a variant, a class, an aggregation, a dataset, a split)."""
        return self.measure[:8]

    @property
    def obs(self):
        d = self.d
        if self.kind == "E":
            r = d["run"]
            return (r["run_id"], r["seed"], r["protocol_id"], r["statistic_role"], d["aggregation"], r["group_id"])
        s = d["source"]
        return (s["study_id"], s["source_version"], s["locator"], s["statistic_role"])

    @property
    def group_id(self):
        return (self.d["run"] if self.kind == "E" else self.d["source"])["group_id"]

    @property
    def k(self):
        return (self.d["run"] if self.kind == "E" else self.d["source"])["k"]

    def value_digest(self):
        """What a number depends on: the value, the observed counts and n_eval (not the notes, the source or the check)."""
        return digest({"value": self.d["value"], "observed_counts": self.d["observed_counts"], "n_eval": self.d["n_eval"]})

    def identity_digest(self):
        """What the trusted register pins besides the value: what is measured under which conditions (measure) and the WHOLE observation
        record (run, or source with its kind, its cited primary and its k): changing any of them is another fact, not an edit.
        Not covered, on purpose: the value, the counts and n_eval (value_digest), the optional `verification` annotation, and the
        source_check (a check record: it changes when a person checks, bound to its record by digest, and is not science)."""
        return digest({"kind": self.kind, "measure": list(self.measure), "observation": self.d["run" if self.kind == "E" else "source"]})

    def count_point(self):
        c = self.d["observed_counts"]
        return None if c is None else Fraction(c["numerator"], c["denominator"])

    def value_key(self):
        """The exact value the fact stands for: the count ratio when there are counts, else the reported value."""
        p = self.count_point()
        return self.fv.exact if p is None else p

    def eval_denominator(self):
        """The number of evaluated items this record puts behind a single accuracy: the denominator of its counts, else its n_eval
        (None for any other metric or aggregate, and when the record says nothing)."""
        if not _single_proportion(self):
            return None
        c = self.d["observed_counts"]
        return c["denominator"] if c is not None else self.d["n_eval"]

    def interval(self, n=None):
        """What the TRUE value can be: the exact count ratio when the fact has observed counts (a point); else the Interval of the
        reported value under its rounding rule, narrowed to the whole numbers of successes that the number of items allows (the own
        denominator, or `n` given by the observation it belongs to). The faithful QUOTATION of the printed value is a separate
        constraint (numeric.compare_display); a printed value is never a true tie by itself (A-93)."""
        p = self.count_point()
        if p is not None:
            return nm.Interval(p, True, p, True)
        iv = self.fv.interval()
        den = n if n is not None else self.eval_denominator()
        if den and _single_proportion(self):
            iv = nm.refine_successes(iv, den)
        return iv


def collect(elements):
    """Every current fact of every E and S element, in a fixed order. Elements without facts have none."""
    out = []
    for eid in sorted(elements):
        e = elements[eid]
        if e["kind"] in ("E", "S"):
            out += [Fact(e, d) for d in e["content"].get("facts", [])]
    return out


def overlap(a, b, n=None):
    """The true values the two records could stand for can be one value (the Intervals meet), with the number of items `n` of their
    observation when it is known."""
    return a.interval(n).intersects(b.interval(n))


def same_value(a, b):
    return a.value_key() == b.value_key()


def _single_proportion(f):
    return (f.d["metric"], f.d["metric_variant"]) == ("accuracy", "standard") and f.d["aggregation"] == "single"


COUNT_RATIOS = {("precision", "binary"), ("precision", "per_class"), ("recall", "binary"), ("recall", "per_class")}


def _count_ratio(f):
    return (f.d["metric"], f.d["metric_variant"]) in COUNT_RATIOS and f.d["aggregation"] == "single"


def _k_range(iv, den):
    """The whole numbers k, 0 <= k <= den, with k/den in the Interval (numeric.success_range: one implementation, A-127)."""
    return nm.success_range(iv, den)


class Feasible:
    """What one observation can be, given ALL its records at once (A-101, A-111): `empty` with `why` when no value satisfies every record;
    else `interval` (the exact hull of the possible true values), `den` (the denominator of the metric the records agree on: the evaluated
    items for accuracy, the predicted or actual positives for precision and recall; None when unknown), `items` (the number of evaluated
    items, n_eval or, for accuracy, the denominator of the counts; never inferred from a precision or recall denominator, A-115), `ks`
    (lowest and highest whole number of successes when `den` is known), `point` (the value when it is one number), `values` (the possible
    values when there are at most two, else None) and `boundary` (A-105, A-114: every possible value lies on an end of the rounding
    interval of a record whose rounding implementation is not known)."""

    def __init__(self, empty=False, why=None, interval=None, den=None, ks=None, items=None, records=(), undecided=None,
                 ratio_n=None, given_values=None):
        self.empty, self.why, self.interval, self.den, self.ks, self.items = empty, why, interval, den, ks, items
        self.undecided = undecided                   # why a question about this set could not be decided: held by the caller, never "empty"
        self.ratio_n = ratio_n                       # A-132: no counts, so the true value is p/q with ANY 1 <= q <= ratio_n (not only n)
        exact_values = list(given_values) if given_values else None   # a set known to be these numbers (a recomputed statistic, A-135)
        if given_values:
            interval = self.interval = nm.Interval(min(given_values), True, max(given_values), True)
        if ratio_n is not None and den is None and interval is not None and not empty:
            exact_values = nm.ratio_values(interval, ratio_n)
            if exact_values:                         # at most two values: the set IS them, the hull narrows to them (A-132)
                interval = self.interval = nm.Interval(exact_values[0], True, exact_values[-1], True)
        self.point = interval.lo if interval is not None and interval.is_point() else None
        if exact_values:
            self.values = tuple(exact_values)
        elif self.point is not None:
            self.values = (self.point,)
        elif den is not None and ks is not None and ks[1] - ks[0] <= 1:
            self.values = tuple(Fraction(k, den) for k in range(ks[0], ks[1] + 1))
        else:
            self.values = None
        self.boundary = not empty and boundary_only(self.values, records)

    @property
    def lattice(self):
        """The possible values are k/den for every whole k in ks (the discrete set, not only its hull)."""
        return self.den is not None and self.ks is not None


def boundary_only(values, records):
    """A-114: the possible true values are known to be at most two numbers, and each of them is on an END of the rounding interval of some
    record whose rounding implementation is not known (nearest_unspecified): how the source rounded is then not settled by the number,
    however the number itself was found (from n_eval, counts in the same record, an exact record, a recomputed statistic). The constraint
    of the reported value is kept even when the record also has counts. An exact record, 0 % and 100 % (the interval is clipped, the value
    is not on an end) are not boundary cases."""
    if not values:
        return False
    ends = set()
    for f in records:
        fv = f.fv
        if fv.exactness == "rounded" and fv.rounding == "nearest_unspecified":
            iv = fv.interval()
            ends |= {iv.lo, iv.hi}
    # every possible value is an end of SOME such record (two values may lean on the ends of two different records)
    return all(v in ends and 0 < v < 1 for v in values)


def feasible(records):
    """Intersect every constraint of the records of ONE observation (same measure; the caller has proven the identity), in this order:
    (1) the measure, the aggregation and the number of runs k are one (k differs: empty), (2) every value is an exact rational in the
    proportion scale (FactValue), (3) the intersection of the exact values, the printed values under their rounding rules AND the counts
    (the counts never replace the printed value of their record: both hold, A-111), (4) the numbers of items: accuracy (standard, single):
    the denominators of the counts and every n_eval are one number; precision and recall (binary, per_class): the denominators of the
    counts are one number, the n_eval are one number, the denominator is positive, at most n_eval and the numerator at most the
    denominator (n_eval itself is never the denominator), (5) the whole successes of that denominator. Other metrics: (1) and (3).
    Nothing is enumerated."""
    records = list(records)
    if len({f.k for f in records}) > 1:
        return Feasible(True, f"the records of the observation give {sorted(f.k for f in records)} runs")
    iv = None
    for f in records:
        own = f.fv.interval()
        p = f.count_point()
        if p is not None:
            own = own.intersection(nm.Interval(p, True, p, True))
            if own is None:
                return Feasible(True, f"{f.eid}/{f.id}: its counts are not its reported value")
        iv = own if iv is None else iv.intersection(own)
        if iv is None:
            return Feasible(True, "no value satisfies every record of the observation at once")
    den = items = None
    nevals = {f.d["n_eval"] for f in records if f.d["n_eval"] is not None}
    if all(_single_proportion(f) for f in records):
        dens = {f.d["observed_counts"]["denominator"] for f in records if f.d["observed_counts"] is not None} | nevals
        if len(dens) > 1:
            return Feasible(True, f"the records of the observation give {sorted(dens)} evaluated items")
        den = items = next(iter(dens)) if dens else None
    elif all(_count_ratio(f) for f in records):
        counts = [f.d["observed_counts"] for f in records if f.d["observed_counts"] is not None]
        cdens = {c["denominator"] for c in counts}
        if len(cdens) > 1:
            return Feasible(True, f"the records of the observation give the denominators {sorted(cdens)}")
        if len(nevals) > 1:
            return Feasible(True, f"the records of the observation give {sorted(nevals)} evaluated items")
        if any(c["denominator"] <= 0 or c["numerator"] < 0 or c["numerator"] > c["denominator"] for c in counts):
            return Feasible(True, "a count is outside 0..denominator or the denominator is not positive")
        if cdens and nevals and next(iter(cdens)) > next(iter(nevals)):
            return Feasible(True, "more predicted or actual positives than evaluated items, across the records of the observation")
        den = next(iter(cdens)) if cdens else None
        items = next(iter(nevals)) if nevals else None
        if den is None and items is not None:
            # A-125, A-131: no counts, n_eval known: the denominator (predicted or actual positives) is some q with 1 <= q <= n_eval, never
            # n_eval by assumption. Decided exactly (a single point by its reduced denominator): never left open, never searched.
            if not nm.ratio_possible(iv, items):
                return Feasible(True, f"no ratio with a denominator of at most {items} evaluated items gives the value")
            return Feasible(interval=iv, items=items, records=records, ratio_n=items)
    else:
        items = next(iter(nevals)) if len(nevals) == 1 else None
        if len(nevals) > 1:
            return Feasible(True, f"the records of the observation give {sorted(nevals)} evaluated items")
    if den is None:
        return Feasible(interval=iv, items=items, records=records)
    ks = _k_range(iv, den)
    if ks is None:
        return Feasible(True, f"no whole number of successes out of {den} satisfies every record of the observation at once")
    hull = nm.Interval(Fraction(ks[0], den), True, Fraction(ks[1], den), True)
    return Feasible(interval=hull, den=den, ks=ks, items=items, records=records)


def resolution_step(f):
    """The resolution of the PRINTED value of this record in the proportion scale (None for an exact value). A-123: counts in the record
    do not make what the source printed more precise: the printed value is the record's report, the counts are another derivation."""
    if f.fv.exactness != "rounded":
        return None
    return f.fv.step


def can_hold(fe, v):
    """Is the number v one of the true values the Feasible allows (not only inside its hull): a whole multiple of 1/den inside the range of
    successes for a lattice, a ratio of denominator at most ratio_n (no counts), inside the interval always."""
    if fe.empty or not fe.interval.contains(v):
        return False
    if fe.lattice:
        return (v * fe.den).denominator == 1 and nm.success_range(nm.Interval(v, True, v, True), fe.den) is not None
    return fe.ratio_n is None or v.denominator <= fe.ratio_n


def can_be_equal(fa, fb):
    """A-121, A-132: can two observations have the SAME true value? See can_all_equal (the pair is the set of two)."""
    return can_all_equal([fa, fb])


def can_all_equal(fes):
    """A-121, A-132, A-140: can ALL the observations (each a Feasible of ALL its records) have ONE common true value? True (proven possible),
    False (proven impossible) or None (not decided: never False for want of an answer). Pairwise answers are not enough: sets whose every two
    members meet can have no common value. The constraints each observation keeps are the ones that decided its existence: the interval, a
    lattice of k/den (counts, or accuracy over n items), a ratio with ANY denominator up to ratio_n (no counts), a point or a set of given
    values. A common value lies in the intersection of all the intervals; on every lattice it is a multiple of 1/gcd of all the den; as a ratio
    it has a reduced denominator of at most the smallest ratio_n; a listed set of values must contain it. Arithmetic on the constraints, no
    enumeration of candidates. An empty Feasible (a contradiction, reported elsewhere) takes no part: no second reason is invented from it."""
    fes = [f for f in fes if not f.empty]
    if len(fes) < 2:
        return True
    common = fes[0].interval
    for fe in fes[1:]:
        common = common.intersection(fe.interval) if common is not None else None
        if common is None:
            return False
    listed = [fe for fe in fes if fe.values is not None and not fe.lattice]
    if listed:                                               # a set of one or two numbers (or a recomputed set): look at them
        return any(all(can_hold(fe, v) for fe in fes) for v in listed[0].values if common.contains(v))
    lattices = [x.den for x in fes if x.lattice]
    bounds = [x.ratio_n for x in fes if x.ratio_n is not None]
    if not lattices:
        return True if not bounds else (min_den := nm.min_denominator(common)) is not None and min_den <= min(bounds)
    g = math.gcd(*lattices)
    ks = nm.success_range(common, g)
    if ks is None:
        return False
    if not bounds or g <= min(bounds):
        return True
    # a multiple m/g whose reduced denominator g / gcd(m, g) is at most the bound: m must share a large factor with g
    limit = min(bounds)
    if ks[1] - ks[0] <= nm.RATIO_SEARCH_LIMIT:
        return any(g // math.gcd(m, g) <= limit for m in range(ks[0], ks[1] + 1))
    if limit <= nm.RATIO_SEARCH_LIMIT:
        for q in range(1, limit + 1):
            if g % q == 0 and nm.success_range(common, q) is not None:
                return True
        return False
    return None


def observation_relation(a, b):
    """'same', 'distinct' or 'unknown' for two facts of one family with one measure. Different ids alone never prove
    independence; missing information gives 'unknown'."""
    if a.kind == "E":
        ra, rb = a.d["run"], b.d["run"]
        if a.obs == b.obs:
            return "same"
        if ra["protocol_id"] != rb["protocol_id"]:
            return "distinct"                                 # A-141: another protocol is another registered observation, whatever run id and seeds
        if ra["run_id"] == rb["run_id"]:
            return "unknown"                                  # one protocol and run id with another seed, role or group
        if ra["seed"] is not None and rb["seed"] is not None and ra["seed"] != rb["seed"]:
            return "distinct"
        return "unknown"                                      # another run id of one protocol, but no known seed difference
    sa, sb = a.d["source"], b.d["source"]
    if a.obs == b.obs:
        return "same"
    if sa["study_id"] != sb["study_id"]:
        return "distinct"
    return "unknown"


def classify(a, b):
    """SAME, COMPATIBLE, DISTINCT, CONFLICT or UNKNOWN for two facts (of any family) with the same core key."""
    if a.family != b.family or a.measure != b.measure:
        return "DISTINCT", "another family or measure"
    rel = observation_relation(a, b)
    if rel == "distinct":
        return "DISTINCT", "another observation"
    if rel == "unknown":
        # overlapping intervals are not equal values: without a confirmed observation a different value is a different candidate
        return ("UNKNOWN", "identity of the observation cannot be decided") if not same_value(a, b) else \
            ("UNKNOWN", "same value, identity of the observation not confirmed")
    if a.digest == b.digest:
        return "SAME", "identical record"
    ca, cb, na, nb = a.d["observed_counts"], b.d["observed_counts"], a.d["n_eval"], b.d["n_eval"]
    if (ca is not None and cb is not None and (ca["denominator"], ca["numerator"]) != (cb["denominator"], cb["numerator"])) or \
            (na is not None and nb is not None and na != nb):
        return "CONFLICT", "the same observation has different counts"
    da, db = a.eval_denominator(), b.eval_denominator()                  # one observation has one number of items (A-95)
    if da is not None and db is not None and da != db:
        return "CONFLICT", f"the same observation has {da} and {db} evaluated items"
    den = da if da is not None else db
    for x, y in ((a, b), (b, a)):                           # the other record must allow a whole number of successes for it
        if den is not None and _single_proportion(y) and y.eval_denominator() is None and not nm.successes_in(y.fv.interval(), den):
            return "CONFLICT", "no whole number of successes out of the other record's items gives this record's value"
    if same_value(a, b) and a.interval(den).intersects(b.interval(den)):
        return "COMPATIBLE", "same observation, same value, another notation"
    return ("COMPATIBLE", "the reported values of one observation can be one value") if overlap(a, b, den) else \
        ("CONFLICT", "the reported values of one observation cannot be one value")
