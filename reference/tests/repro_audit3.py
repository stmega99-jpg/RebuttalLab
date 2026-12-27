"""The independent counterexamples of the third P1b-1 audit (A-93 .. A-98), built with the fixtures API of c8bd0da so that the same file
runs against the audited commit and the corrected tree: `python -B -m tests.repro_audit3`. Each case states what the evaluator must say
(a state, `not_ready`, or `same` for a pair of orders); established = it says otherwise. Inputs that only fail because a field is new or
the schema is refused (input_invalid, schema errors) are reported as `rejected` and never counted as a fix."""
import itertools
import json

from refeval import evaluate

from . import repro_audit2 as r2
from .controls_p1b1 import EXACT, ROUND, entry_of, finished, lit, pct, resolve, restate, second
from .fixtures import SLOTS, Case, base_fact, s_fact

CASES = []


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return r2.run(group, seed, rid, protocol)


def best(mode, e2_object, e2_extra=None, e1_n=10000, k=2):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"), n_eval=e1_n)
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=e2_object, cite=False, **(e2_extra or {}))
    restate(c, pct(2, decimal="74.84"), f"The accuracy of ours was 74.84% on the example-set test split (best of {k} runs).", selection="best_of_runs", k=k)
    return finished(c)


# ---------------------------------------------------------------- A-93
for _mode in ("self_confirmed", "independent"):
    case("A-93", f"E2 printed 74.84 over 159 items (only 119/159 prints so): above the exact 74.84 ({_mode})", "not_ready")(
        lambda m=_mode: best(m, ROUND("74.84"), dict(n_eval=159)))
    case("A-93", f"the same with the counts 119/159 written out ({_mode})", "not_ready")(
        lambda m=_mode: best(m, ROUND("74.84"), dict(n_eval=159, observed_counts=dict(numerator=119, denominator=159))))
    case("A-93", f"E2 printed 74.84 over 10000 items: 7484 is the only possible count, a true tie ({_mode})", "ready")(
        lambda m=_mode: best(m, ROUND("74.84"), dict(n_eval=10000)))


def min_truncate():
    c = Case()
    agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=2)
    c.reset_fact(aggregation="min", run=agg, value_object=EXACT("74.84"))
    second(c, "E2", "F2", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=ROUND("74.84", "truncate"), n_eval=159, cite=False)
    second(c, "E3", "F3", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=EXACT("90.00"), cite=False)
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (minimum over 2 runs).",
            aggregation="min", selection="group_statistic", k=2)
    return finished(c)


case("A-93", "an exact min 74.84 over a truncated 74.84 of 159 items (really 119/159 = 74.8427) and an exact 90.00", "not_ready")(min_truncate)

# ---------------------------------------------------------------- A-94
def unknown_row(mode, kind, order, extra):
    c = Case(mode)
    if kind == "best":
        c.reset_fact(run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
    else:
        agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=2)
        c.reset_fact(aggregation="max", run=agg, value_object=EXACT("74.84"))
        second(c, "E9", "F1x", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"), cite=False)
    facts = {"F2": base_fact("F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=EXACT("61.00")),
             "F3": base_fact("F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value_object=EXACT("61.00")),
             "F4": base_fact("F4", run_id="RUN-2", seed=3, run=run("G", 3, "RUN-2"), value_object=EXACT("61.00"))}
    names = [n for n in order if extra or n != "F4"]
    c.add("E2", "E", dict(facts=[facts[n] for n in names]))
    word = "best of 2 runs" if kind == "best" else "maximum over 2 runs"
    kw = dict(selection="best_of_runs", k=2) if kind == "best" else dict(aggregation="max", selection="group_statistic", k=2)
    restate(c, pct(2, decimal="74.84"), f"The accuracy of ours was 74.84% on the example-set test split ({word}).", **kw)
    return finished(c)


for _kind in ("best", "max"):
    for _mode in ("self_confirmed", "independent"):
        for _order in itertools.permutations(("F2", "F3", "F4")):
            case("A-94", f"{_kind}: 3 runs, then a fourth row of unknown identity ({_mode}, {','.join(_order)})", "not_ready")(
                lambda k=_kind, m=_mode, o=_order: unknown_row(m, k, o, True))

# ---------------------------------------------------------------- A-95
def denominators(first, second_kw):
    c = Case()
    c.reset_fact(value_object=EXACT("75.00"), **first)
    second(c, run_id="RUN-1", seed=1, value_object=EXACT("75.00"), cite=False, **second_kw)
    restate(c, pct(2, decimal="75.00"), "The accuracy of ours was 75.00% on the example-set test split.")
    return finished(c)


case("A-95", "one observation: counts 75/100 in one record, n_eval 200 in the other", "not_ready")(
    lambda: denominators(dict(observed_counts=dict(numerator=75, denominator=100)), dict(n_eval=200)))
case("A-95", "the same with the two records exchanged", "not_ready")(
    lambda: denominators(dict(n_eval=200), dict(observed_counts=dict(numerator=75, denominator=100))))
case("A-95", "one observation: counts 150/200 in one record, n_eval 200 in the other", "ready")(
    lambda: denominators(dict(observed_counts=dict(numerator=150, denominator=200)), dict(n_eval=200)))

# ---------------------------------------------------------------- A-96
def cited_case(kind):
    """Builds like tests.repro_audit2.secondary_with_primary but with a damaged primary, then fixes digests and approves."""
    c = Case()
    over = {}
    if kind == "n_eval_impossible":
        over = dict(value=ROUND("74.84"), n_eval=100)
    elif kind == "counts_contradict_value":
        over = dict(value=EXACT("61.00"), observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)
    elif kind == "n_eval_differs":
        over = dict(value=EXACT("74.84"), n_eval=10000)
    where = ("STUDY-1", "V1", "Table-2") if kind == "self_reference" else ("STUDY-0", "V1", "Table-1")     # the citation itself is STUDY-1 V1 Table-2
    primary = s_fact("FP1", source_kind="primary_text", source=dict(
        study_id=where[0], source_version=where[1], locator=where[2], statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))
    primary.update(over)
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    ref = c.primary_ref("S2", "FP1")
    c.literature(kind="secondary_citation", cited_primary=ref)
    if kind == "n_eval_differs":
        s1 = c.el("S1")
        s1["content"]["facts"][0]["n_eval"] = 20000
        from refeval import element_digest
        s1["content_digest"] = element_digest("S", s1["content"])
        c.reg_log = {}
        c.log_register()
        now = next(f for f in c.facts() if f.id == "FS1")
        c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
        c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
        c.refresh_deps()
        c.rebind()
    c.claim()["cites"].append("S2")
    return finished(c)


def cited_aggregate(k=99):
    from refeval import element_digest
    c = Case()
    run_p = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="aggregate", source_kind="primary_text",
                 group_id="G", k=2, cited_primary=None)
    primary = s_fact("FP1", source_kind="primary_text", source=run_p, aggregation="mean")
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"))
    s1 = c.el("S1")
    f = s1["content"]["facts"][0]
    f["aggregation"] = "mean"
    f["source"].update(statistic_role="aggregate", group_id="G", k=k)
    s1["content_digest"] = element_digest("S", s1["content"])
    c.reg_log = {}
    c.log_register()
    now = next(x for x in c.facts() if x.id == "FS1")
    c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
    c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
    c.refresh_deps()
    c.claim()["cites"].append("S2")
    c.bind("CL1", "S1", "FS1")
    restate(c, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (mean over " + str(k) + " runs) as cited from a secondary source.",
            aggregation="mean", selection="group_statistic", k=k, source_role="secondary_report")
    c.inp["approvals"], c.inp["signatures"] = [], []
    return c.standard_approvals().finish()


for _kind in ("n_eval_impossible", "counts_contradict_value", "n_eval_differs"):
    for _mode in ("self_confirmed",):
        case("A-96", f"a secondary citation of a primary fact that is damaged: {_kind}", "not_ready")(lambda k=_kind: cited_case(k))
case("A-96", "a mean over 99 runs cited from a primary mean over 2 runs", "not_ready")(cited_aggregate)
case("A-96", "a mean over 2 runs cited from a primary mean over 2 runs: group_id is only a local name", "not_ready")(lambda: cited_aggregate(2))
case("A-96", "a secondary citation of the very study, version and locator it cites as its primary", "not_ready")(lambda: cited_case("self_reference"))

# ---------------------------------------------------------------- A-97
def corrected_to_noted_then_retired():
    c = r2.conflicting(Case()) if hasattr(r2, "conflicting") else None
    from .controls_p1b1 import conflicting
    c = conflicting(Case())
    second(c, "E3", "F3", run_id="RUN-3", seed=3, value="74.84", cite=False)
    row_v1 = entry_of(c, "E3", "F3")
    resolve(c, "RES-1", "corrected", entry_of(c, "E2", "F2"), row_v1)
    c.set_content("E3", dict(c.el("E3")["content"], note="a note only"))
    resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"), reason="withdrawn_by_source")
    return finished(c)


case("A-97", "a correction to E3 version 1, then E3 gets a note-only version 2 and is retired", "not_ready")(corrected_to_noted_then_retired)


def stepwise(records):
    from .controls_p1b1 import conflicting
    c = conflicting(Case())
    v1 = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="67.00")]))
    v2 = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    v3 = entry_of(c, "E2", "F2")
    rows = dict(v1=v1, v2=v2, v3=v3)
    for i, (a, b) in enumerate(records):
        resolve(c, f"RES-{i + 1}", "corrected", rows[a], rows[b])
    return finished(c)


case("A-97", "E2 61 -> 67 -> 74.84 with the two corrections in sequence", "ready")(lambda: stepwise([("v1", "v2"), ("v2", "v3")]))
case("A-97", "E2 61 -> 67 -> 74.84 with both corrections pointing at the last version", "not_ready")(lambda: stepwise([("v1", "v3"), ("v2", "v3")]))

# ---------------------------------------------------------------- A-98
def check_time(at, granted=500):
    c = Case().literature()
    c.el("T1")["content"]["check"]["checked_at"] = at
    from refeval import element_digest
    c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
    c.refresh_deps()
    return c.standard_approvals().finish()


for _at, _exp in ((400, "ready"), (500, "ready"), (501, "not_ready"), (999, "not_ready"), (1001, "not_ready")):
    case("A-98", f"a check dated {_at}, approvals granted at 500, evaluated at 1000", _exp)(lambda a=_at: check_time(a))


def retired_late(at):
    from .controls_p1b1 import second
    c = second(Case(), run_id="RUN-1", seed=1)       # a true duplicate (the same run, the same value 74.84); with another value the retirement
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration", at=at)   # would hide a contradiction (A-146, second ruling)
    return finished(c)


case("A-98", "a retirement recorded at 400, approvals granted at 500", "ready")(lambda: retired_late(400))
case("A-98", "a retirement recorded at 900, approvals granted at 500", "not_ready")(lambda: retired_late(900))


def run_all():
    out, pairs = [], {}
    for ident, label, build, expect in CASES:
        try:
            r = evaluate(build())
        except Exception as exc:
            out.append(dict(id=ident, label=label, submission="builder_error", codes=[type(exc).__name__ + ": " + str(exc)[:100]], established=False, rejected=False))
            continue
        codes = sorted(r["reason_codes"])
        rejected = bool({"input_invalid", "unsupported_schema_version", "input_schema_superseded"} & set(codes))
        bad = r["submission"] == "ready" if expect == "not_ready" else r["submission"] != expect
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=expect, established=bad and not rejected, rejected=rejected))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows), "rejected": sum(r["rejected"] for r in rows),
                      "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
