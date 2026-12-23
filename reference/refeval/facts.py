"""Structured facts of E and S elements (content.facts): closed shape, digests, identity keys and pair classification.

A fact is a record of ONE observation of ONE statistic. Its identity (what is measured, under which conditions, which
observation) is kept apart from its value, so that two facts can be compared without reading any sentence.
"""
import re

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
_COMMON = ("fact_id", "entity", "metric", "metric_variant", "class_name", "aggregation", "dataset", "dataset_version", "split",
           "setting", "population_id", "time_id", "value", "observed_counts", "n_eval")
_E_EXTRA = ("run",)
_S_EXTRA = ("source", "source_check")


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _id(v):
    return isinstance(v, str) and bool(_ID.fullmatch(v))


def _cond(v):
    return v in (NOT_APPLICABLE, UNKNOWN) or _id(v)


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
    elif fact["metric_variant"] == "balanced" and fact["metric"] != "accuracy":
        out.append("metric_variant: balanced applies to accuracy only")
    elif fact["metric_variant"] in ("binary", "micro", "macro", "weighted", "per_class") and fact["metric"] == "accuracy":
        out.append("metric_variant: not defined for accuracy")
    if fact["metric_variant"] == "per_class":
        if not _id(fact["class_name"]):
            out.append("class_name: required for per_class")
    elif fact["class_name"] is not None:
        out.append("class_name: only for per_class")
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
        if run["group_id"] is None or not (_int(run["k"]) and 1 <= run["k"] <= 1000):
            out.append("run: an aggregate needs group_id and k")
    elif run["k"] is not None:
        out.append("run.k: only for an aggregate")
    return out


def _source_problems(source, check, aggregation):
    out = []
    if not (isinstance(source, dict) and set(source) == {"study_id", "source_version", "locator", "statistic_role", "source_kind",
                                                          "group_id", "k"}):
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
    if source["statistic_role"] == "aggregate" and (source["group_id"] is None or not (_int(source["k"]) and 1 <= source["k"] <= 1000)):
        out.append("source: an aggregate needs group_id and k")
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

    @property
    def measure(self):
        d = self.d
        return (d["entity"], d["metric"], d["metric_variant"], d["class_name"], d["aggregation"], d["dataset"], d["split"]) + \
            tuple(d[k] for k in CONDITION_KEYS)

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

    def identity_digest(self):
        """What the trusted register pins besides the value: measure, conditions and observation identity."""
        return digest({"kind": self.kind, "measure": list(self.measure), "obs": list(self.obs)})

    def interval(self):
        iv = nm.interval_of(self.fv)
        if iv is None:                                        # unknown rounding: at most one resolution step either way
            return self.fv.exact - self.fv.step, self.fv.exact + self.fv.step
        return iv


def collect(elements):
    """Every current fact of every E and S element, in a fixed order. Elements without facts have none."""
    out = []
    for eid in sorted(elements):
        e = elements[eid]
        if e["kind"] in ("E", "S"):
            out += [Fact(e, d) for d in e["content"].get("facts", [])]
    return out


def overlap(a, b):
    ia, ib = a.interval(), b.interval()
    return ia[0] <= ib[1] and ib[0] <= ia[1]


def same_value(a, b):
    return a.fv.exact == b.fv.exact


def observation_relation(a, b):
    """'same', 'distinct' or 'unknown' for two facts of one family with one measure. Different ids alone never prove
    independence; missing information gives 'unknown'."""
    if a.kind == "E":
        ra, rb = a.d["run"], b.d["run"]
        if a.obs == b.obs:
            return "same"
        if ra["run_id"] == rb["run_id"]:
            return "unknown"                                  # one run id with another seed, protocol, role or group
        if ra["protocol_id"] != rb["protocol_id"]:
            return "distinct"
        if ra["seed"] is not None and rb["seed"] is not None and ra["seed"] != rb["seed"]:
            return "distinct"
        return "unknown"                                      # another run id, but no seed or protocol difference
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
        return ("UNKNOWN", "identity of the observation cannot be decided") if not overlap(a, b) or not same_value(a, b) else \
            ("UNKNOWN", "same value, identity of the observation not confirmed")
    if a.digest == b.digest:
        return "SAME", "identical record"
    ca, cb, na, nb = a.d["observed_counts"], b.d["observed_counts"], a.d["n_eval"], b.d["n_eval"]
    if (ca is not None and cb is not None and (ca["denominator"], ca["numerator"]) != (cb["denominator"], cb["numerator"])) or \
            (na is not None and nb is not None and na != nb):
        return "CONFLICT", "the same observation has different counts"
    if same_value(a, b):
        return "COMPATIBLE", "same observation, same value, another notation"
    ea, eb = a.fv.exactness != "rounded", b.fv.exactness != "rounded"
    ia, ib = a.interval(), b.interval()
    if ea and eb:
        return "CONFLICT", "two exact values of one observation differ"
    if ea:
        return ("COMPATIBLE", "exact value inside the reported interval") if ib[0] <= a.fv.exact <= ib[1] else \
            ("CONFLICT", "exact value outside the reported interval")
    if eb:
        return ("COMPATIBLE", "exact value inside the reported interval") if ia[0] <= b.fv.exact <= ia[1] else \
            ("CONFLICT", "exact value outside the reported interval")
    return ("COMPATIBLE", "intervals of one observation overlap") if overlap(a, b) else ("CONFLICT", "intervals do not overlap")
