"""The counterexamples of the fourth independent audit (A-111 .. A-119), built with the fixtures API of 5729adf so that the same file runs
against the audited commit and the corrected tree: `python -B -m tests.repro_audit5`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result (A-118, A-119: what the result reports); established = it says otherwise. Inputs refused
as invalid (input_invalid, schema errors) are `rejected` and never counted as a fix."""
import json

from refeval import element_digest, evaluate

from .controls_p1b1 import EXACT, ROUND, conflicting, entry_of, finished, pct, resolve, restate, second
from .fixtures import SLOTS, VALUE_TEXT, Case, base_fact, s_fact

CASES = []
MODES = ("self_confirmed", "independent")


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role="single_run", group_id=group, k=None)


def agg_run(group, k, rid="RUN-G"):
    return dict(run_id=rid, seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id=group, k=k)


def refresh(c, eid):
    c.el(eid)["content_digest"] = element_digest(c.el(eid)["kind"], c.el(eid)["content"])
    c.reg_log = {}
    c.log_register()
    c.refresh_deps()
    c.rebind()


# ---------------------------------------------------------------- A-111: the internal agreement of every related record
def related(mode, other, bind_other=False, cite=True):
    c = Case(mode)
    c.add("E2", "E", dict(facts=[other]))
    if cite:
        c.claim()["cites"].append("E2")
    if bind_other:
        if "E2" not in c.claim()["cites"]:
            c.claim()["cites"].append("E2")
        c.bind("CL1", "E2", other["fact_id"])
    return finished(c)


BROKEN_SAME = lambda: base_fact("F2", value_object=ROUND("61.00"), value="61.00", observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)
GOOD_SAME = lambda: base_fact("F2", observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)
BROKEN_OTHER = lambda: base_fact("F2", run_id="RUN-2", seed=2, n_eval=100)
GOOD_OTHER = lambda: base_fact("F2", run_id="RUN-2", seed=2, n_eval=10000)

for _mode in MODES:
    for _cite in (True, False):
        case("A-111", f"E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 ({_mode}, cited {_cite})", "blocked")(
            lambda m=_mode, ci=_cite: related(m, BROKEN_SAME(), cite=ci))
        case("A-111", f"E1 74.84; another run 74.84 over 100 items (impossible); no selection ({_mode}, cited {_cite})", "blocked")(
            lambda m=_mode, ci=_cite: related(m, BROKEN_OTHER(), cite=ci))
    case("A-111", f"the same, bound to the broken record ({_mode})", "blocked")(lambda m=_mode: related(m, BROKEN_SAME(), bind_other=True))
    case("A-111", f"E1 74.84; the same observation 74.84 with counts 7484/10000 ({_mode})", "ready")(lambda m=_mode: related(m, GOOD_SAME()))
    case("A-111", f"E1 74.84; another run 74.84 over 10000 items ({_mode})", "ready")(lambda m=_mode: related(m, GOOD_OTHER()))


# ---------------------------------------------------------------- A-112: an aggregate observation has all its records
def two_aggregates(mode, aggregation, second_value, second_k=2, second_group="G", bind_second=False, cite_second=True):
    c = Case(mode)
    c.reset_fact(aggregation=aggregation, run=agg_run("G", 2), value="50.0", value_object=ROUND("50.0"))
    for i, v in enumerate(("20.0", "80.0")):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value_object=ROUND(v),
               n_eval=10, cite=False)
    c.add("E9", "E", dict(facts=[base_fact("F9", aggregation=aggregation, run=agg_run(second_group, second_k), run_id="RUN-G", seed=None,
                                           value_object=second_value)]))
    if cite_second or bind_second:
        c.claim()["cites"].append("E9")
    word = dict(mean="mean", median="median")[aggregation]
    if bind_second:
        c.bind("CL1", "E9", "F9")
    restate(c, pct(1, decimal="50.0"), f"The accuracy of ours was 50.0% on the example-set test split ({word} over 2 runs).",
            aggregation=aggregation, selection="group_statistic", k=2)
    return finished(c)


for _mode in MODES:
    for _agg in ("mean", "median"):
        for _cite in (True, False):
            case("A-112", f"{_agg} 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 ({_mode}, cited {_cite})",
                 "blocked")(lambda m=_mode, a=_agg, ci=_cite: two_aggregates(m, a, EXACT("50.04"), cite_second=ci))
        case("A-112", f"{_agg}: the same, bound to the exact 50.04 ({_mode})", "blocked")(
            lambda m=_mode, a=_agg: two_aggregates(m, a, EXACT("50.04"), bind_second=True))
        case("A-112", f"{_agg} 50.0 bound; the same aggregate recorded as exact 50.00 ({_mode})", "ready")(
            lambda m=_mode, a=_agg: two_aggregates(m, a, EXACT("50.00")))
    # A-119: the same aggregate observation with two numbers of runs
    case("A-119", f"mean 50.0 over 2 runs bound; the same aggregate recorded with k=99 ({_mode})", "blocked")(
        lambda m=_mode: two_aggregates(m, "mean", ROUND("50.0"), second_k=99))
    case("A-119", f"mean 50.0 over 2 runs; another group's mean 50.0 over 99 runs ({_mode})", "ready")(
        lambda m=_mode: two_aggregates(m, "mean", ROUND("50.0"), second_k=99, second_group="G2"))


# ---------------------------------------------------------------- A-113: every record of the cited primary
def two_primaries(mode, secondary_n, cite="P1", swap=False):
    c = Case(mode)
    src = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
               group_id=None, k=None, cited_primary=None)
    rows = [s_fact("P1", value="74.84", source_kind="primary_text", source=dict(src)),
            s_fact("P2", value="74.84", source_kind="primary_text", source=dict(src), n_eval=10000)]
    c.add("S2", "S", dict(title="The original", facts=rows[::-1] if swap else rows))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", cite))
    s1 = c.el("S1")
    s1["content"]["facts"][0]["n_eval"] = secondary_n
    refresh(c, "S1")
    now = next(f for f in c.facts() if f.id == "FS1")
    c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
    refresh(c, "T1")
    c.claim()["cites"].append("S2")
    return finished(c)


for _mode in MODES:
    for _cite in ("P1", "P2"):
        for _swap in (False, True):
            case("A-113", f"the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited {_cite} ({_mode}, swapped {_swap})",
                 "blocked")(lambda m=_mode, ci=_cite, sw=_swap: two_primaries(m, 20000, ci, sw))
    case("A-113", f"the same with the citation over 10000 items ({_mode})", "ready")(lambda m=_mode: two_primaries(m, 10000))


# ---------------------------------------------------------------- A-114: a boundary that does not depend on how it was recorded
U = lambda v: ROUND(v, "nearest_unspecified")


def boundary(mode, own, other=None, value="14.37"):
    c = Case(mode)
    c.reset_fact(value=value, value_object=U(value), **own)
    if other is not None:
        second(c, run_id="RUN-1", seed=1, cite=False, **other)
    places = len(value.split(".")[1])
    restate(c, pct(places, decimal=value), f"The accuracy of ours was {value}% on the example-set test split.")
    return finished(c)


def boundary_mean(mode, claimed="14.37", members=("12.50", "16.25")):
    c = Case(mode)
    c.reset_fact(aggregation="mean", run=agg_run("G", 2), value=claimed, value_object=U(claimed))
    for i, v in enumerate(members):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value_object=EXACT(v),
               n_eval=160, cite=False)
    restate(c, pct(len(claimed.split(".")[1]), decimal=claimed), f"The accuracy of ours was {claimed}% on the example-set test split (mean over 2 runs).",
            aggregation="mean", selection="group_statistic", k=2)
    return finished(c)


C23 = dict(numerator=23, denominator=160)
for _mode in MODES:
    case("A-114", f"(1) 14.37 unspecified over 160 items ({_mode})", "not_ready")(lambda m=_mode: boundary(m, dict(n_eval=160)))
    case("A-114", f"(2) the same record with counts 23/160 ({_mode})", "not_ready")(lambda m=_mode: boundary(m, dict(n_eval=160, observed_counts=C23)))
    case("A-114", f"(3) n_eval 160, and an exact 14.375 with counts 23/160 of the same observation ({_mode})", "not_ready")(
        lambda m=_mode: boundary(m, dict(n_eval=160), dict(value_object=EXACT("14.375"), observed_counts=C23, n_eval=160)))
    case("A-114", f"(4) no n_eval, and an exact 14.375 of the same observation ({_mode})", "not_ready")(
        lambda m=_mode: boundary(m, {}, dict(value_object=EXACT("14.375"))))
    case("A-114", f"(5) a mean 14.37 unspecified of exact 12.50 and 16.25 over 160 items each ({_mode})", "not_ready")(lambda m=_mode: boundary_mean(m))
    case("A-114", f"14.4 unspecified over 160 items: 23/160 is inside its interval ({_mode})", "ready")(
        lambda m=_mode: boundary(m, dict(n_eval=160), value="14.4"))
    case("A-114", f"a mean 14.4 unspecified of exact 12.50 and 16.25 over 160 items each ({_mode})", "ready")(
        lambda m=_mode: boundary_mean(m, "14.4"))


# ---------------------------------------------------------------- A-115: evaluated items are not a metric's denominator
def precision_runs(mode, first, second_, metric="precision"):
    c = Case(mode)
    over = dict(metric=metric, metric_variant="per_class", class_name="cat")
    (v1, c1, n1), (v2, c2, n2) = first, second_
    c.reset_fact(run=run("G", 1, "RUN-1"), value=v1, value_object=ROUND(v1), observed_counts=c1, n_eval=n1, **over)
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=ROUND(v2), observed_counts=c2, n_eval=n2, cite=False, **over)
    c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
    c.refresh_deps()
    c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    restate(c, pct(1, decimal=v1), f"The per-class {metric} for class cat of ours was {v1}% on the example-set test split (best of 2 runs).",
            selection="best_of_runs", k=2)
    return finished(c)


for _mode in MODES:
    for _metric in ("precision", "recall"):
        case("A-115", f"{_metric} 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample ({_mode})", "not_ready")(
            lambda m=_mode, me=_metric: precision_runs(m, ("75.0", dict(numerator=30, denominator=40), 100), ("50.0", dict(numerator=20, denominator=40), 200), me))
        case("A-115", f"{_metric} 75.0 (30/40) and 50.0 (30/60), both over 100 items ({_mode})", "ready")(
            lambda m=_mode, me=_metric: precision_runs(m, ("75.0", dict(numerator=30, denominator=40), 100), ("50.0", dict(numerator=30, denominator=60), 100), me))


# ---------------------------------------------------------------- A-116: a correction to another id that is corrected further
def chained(mode, steps):
    c = conflicting(Case(mode))
    second(c, "E3", "F3", run_id="RUN-1", seed=1, value="67.00", cite=False)
    v1 = entry_of(c, "E3", "F3")
    c.set_content("E3", dict(facts=[base_fact("F3", run_id="RUN-1", seed=1, value="74.84")]))
    v2 = entry_of(c, "E3", "F3")
    e2 = entry_of(c, "E2", "F2")
    rows = dict(e2=e2, v1=v1, v2=v2)
    for i, (kind, a, b, at) in enumerate(steps):
        resolve(c, f"RES-{i + 1}", kind, rows[a], rows[b] if b else None, at=at, **({"reason": "withdrawn_by_source"} if kind == "retired" else {}))
    return finished(c)


for _mode in MODES:
    case("A-116", f"E2 -> E3 v1 (at 200), E3 v1 -> E3 v2 (at 300), approvals at 500 ({_mode})", "ready")(
        lambda m=_mode: chained(m, [("corrected", "e2", "v1", 200), ("corrected", "v1", "v2", 300)]))
    case("A-116", f"E2 -> E3 v1, and the change of E3 is not recorded ({_mode})", "not_ready")(
        lambda m=_mode: chained(m, [("corrected", "e2", "v1", 200)]))
    case("A-116", f"E2 -> E3 v1 -> E3 v2, and E3 v2 is retired ({_mode})", "not_ready")(
        lambda m=_mode: chained(m, [("corrected", "e2", "v1", 200), ("corrected", "v1", "v2", 300), ("retired", "v2", None, 350)]))
    case("A-116", f"E2 -> E3 v2 directly, and E3 v1 -> E3 v2 ({_mode})", "ready")(
        lambda m=_mode: chained(m, [("corrected", "e2", "v2", 200), ("corrected", "v1", "v2", 300)]))


# ---------------------------------------------------------------- A-117: the lower bound of runs for the only result
def only_of(mode, others):
    c = Case(mode)
    c.reset_fact(run=run("G", None, "RUN-1"), run_id="RUN-1", seed=None, value_object=EXACT("74.84"))
    if others:
        c.add("E2", "E", dict(facts=[base_fact(f"F{n}", run_id=r, seed=s, run=run("G", s, r), value_object=EXACT("74.84")) for n, (r, s) in enumerate(others)]))
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (the only run).", selection="only_result")
    return finished(c)


for _mode in MODES:
    case("A-117", f"the only run RUN-1 (seed unknown); RUN-2 seed 2 and RUN-3 seed 3 are two runs ({_mode})", "blocked")(
        lambda m=_mode: only_of(m, [("RUN-2", 2), ("RUN-3", 3)]))
    case("A-117", f"the only run RUN-1 (seed unknown); RUN-2 seed 2 may be the same run ({_mode})", "draft_only")(
        lambda m=_mode: only_of(m, [("RUN-2", 2)]))
    case("A-117", f"the only run RUN-1 (seed unknown), nothing else ({_mode})", "ready")(lambda m=_mode: only_of(m, []))


# ---------------------------------------------------------------- A-118: a check that did not run is not a pass
def missing_document(mode):
    data = Case(mode).standard_approvals().finish()
    data["document"]["element_id"] = "D-MISSING"
    return data


def not_passed(name):
    def check(result):
        status = result.get("claims", {}).get("CL1", {}).get("check_status", {})
        return result["submission"] == "blocked" and status.get(name) != "pass"
    return check


for _mode in MODES:
    case("A-118", f"the document element is missing: the document check is not a pass ({_mode})", not_passed("document"))(
        lambda m=_mode: missing_document(m))


# ---------------------------------------------------------------- A-119: the sentence says registered runs
def says_registered(result_text_of):
    def check(result):
        return "registered" in result_text_of(result)
    return check


def text_of(data):
    return data["claims"][0]["rendering"]["text"]


def sentence_case(mode, selection):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=EXACT("61.00"), cite=False)
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
    return finished(c)


_TEXTS = {}


def sentence_builder(mode):
    def build():
        data = sentence_case(mode, "best_of_runs")
        _TEXTS[mode] = text_of(data)
        return data
    return build


for _mode in MODES:
    case("A-119", f"best of 2 runs is said of the registered runs ({_mode})",
         lambda r, m=_mode: r["submission"] == "ready" and "registered runs" in _TEXTS.get(m, ""))(sentence_builder(_mode))


def run_all():
    out = []
    for ident, label, build, expect in CASES:
        try:
            r = evaluate(build())
        except Exception as exc:
            out.append(dict(id=ident, label=label, submission="builder_error", codes=[type(exc).__name__ + ": " + str(exc)[:100]], established=False, rejected=False))
            continue
        codes = sorted(r["reason_codes"])
        rejected = bool({"input_invalid", "unsupported_schema_version", "input_schema_superseded"} & set(codes))
        if callable(expect):
            bad, shown = not expect(r), "predicate"
        else:
            bad = r["submission"] == "ready" if expect == "not_ready" else r["submission"] != expect
            shown = expect
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=shown, established=bad and not rejected, rejected=rejected))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows), "rejected": sum(r["rejected"] for r in rows),
                      "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
