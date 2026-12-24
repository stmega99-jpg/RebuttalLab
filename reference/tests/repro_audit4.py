"""The counterexamples of the supplementary instructions of the third audit: the DOTS design review (run identity, correction terminals,
approval order) and the review of numbers, counts and order (A-101 .. A-106). Built with the fixtures API of c8bd0da only, so that the
same file runs against the audited commit and the corrected tree: `python -B -m tests.repro_audit4`. As in repro_audit3, a case states
what the evaluator must say (a state or `not_ready`); established = it says otherwise; inputs refused as invalid are `rejected`."""
import itertools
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


# ---------------------------------------------------------------- DOTS-1: an unknown bridge does not weaken a proven excess
def bridged(mode, bridge, order=(0, 1, 2)):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
    rows = [base_fact("F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=EXACT("61.00")),
            base_fact("F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value_object=EXACT("61.00")),
            base_fact("F4", run_id="RUN-2", seed=3, run=run("G", 3, "RUN-2"), value_object=EXACT("61.00"))]
    chosen = [rows[i] for i in order if bridge or i != 2]
    c.add("E2", "E", dict(facts=chosen))
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
    return finished(c)


for _mode in MODES:
    case("DOTS-1", f"three distinct runs, best of 2 ({_mode})", "blocked")(lambda m=_mode: bridged(m, False))
    for _order in itertools.permutations(range(3)):
        case("DOTS-1", f"three distinct runs and an unknown bridge, best of 2 ({_mode}, {_order})", "blocked")(
            lambda m=_mode, o=_order: bridged(m, True, o))


# ---------------------------------------------------------------- DOTS-3: only_result next to an equal value of unknown identity
def only_with_unknown(mode, extra):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
    if extra:
        second(c, run_id="RUN-1", seed=2, run=run("G", 2, "RUN-1"), value_object=EXACT("74.84"), cite=False)
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (the only run).", selection="only_result")
    return finished(c)


for _mode in MODES:
    case("DOTS-3", f"the only run ({_mode})", "ready")(lambda m=_mode: only_with_unknown(m, False))
    case("DOTS-3", f"the only run, and an equal value of unknown identity ({_mode})", "not_ready")(lambda m=_mode: only_with_unknown(m, True))


# ---------------------------------------------------------------- DOTS-5: a correction whose terminal is retired through a note-only version
def corrected_then_retired(mode):
    c = conflicting(Case(mode))
    second(c, "E3", "F3", run_id="RUN-1", seed=1, value_object=EXACT("74.84"), cite=False)      # the same observation as E1
    resolve(c, "RES-1", "corrected", entry_of(c, "E2", "F2"), entry_of(c, "E3", "F3"))
    c.set_content("E3", dict(c.el("E3")["content"], note="a note only"))
    resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"), reason="withdrawn_by_source")
    return finished(c)


for _mode in MODES:
    case("DOTS-5", f"A corrected to B v1, a note-only v2 of B, B v2 retired ({_mode})", "not_ready")(lambda m=_mode: corrected_then_retired(m))


# ---------------------------------------------------------------- DOTS-7: X approved, corrected to Y, corrected back to X
def x_y_x(mode, fresh):
    c = Case(mode)
    if not fresh:
        c.standard_approvals()                                   # given while the fact was X
    v1 = entry_of(c, "E1", "F1")
    c.set_content("E1", dict(facts=[base_fact("F1", value="61.00")]))
    v2 = entry_of(c, "E1", "F1")
    c.set_content("E1", dict(facts=[base_fact("F1", value="74.84")]))
    v3 = entry_of(c, "E1", "F1")
    resolve(c, "RES-1", "corrected", v1, v2)
    resolve(c, "RES-2", "corrected", v2, v3)
    c.rebind()
    c.refresh_deps()
    if fresh:
        return finished(c)
    c.revoke("AP-doc", "explicit_revocation", at=900)
    return c.finish()


for _mode in MODES:
    case("DOTS-7", f"X approved, corrected to Y and back to X: the old approval does not come back ({_mode})", "not_ready")(lambda m=_mode: x_y_x(m, False))
    case("DOTS-7", f"X, Y, X with the corrections recorded and approved again ({_mode})", "ready")(lambda m=_mode: x_y_x(m, True))


# ---------------------------------------------------------------- A-101: the records of one observation are satisfied at once
def three_records(mode, n_eval, order=(0, 1), cite=True):
    c = Case(mode)
    c.reset_fact(value="74.8", value_object=ROUND("74.8"))
    rows = [base_fact("F2", value_object=ROUND("74.8", "truncate")), base_fact("F3", value_object=ROUND("75"), n_eval=n_eval)]
    c.add("E2", "E", dict(facts=[rows[i] for i in order]))
    if cite:
        c.claim()["cites"].append("E2")
    restate(c, pct(1, decimal="74.8"), VALUE_TEXT)
    return finished(c)


for _mode in MODES:
    for _order in ((0, 1), (1, 0)):
        for _cite in (True, False):
            case("A-101", f"74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all ({_mode}, order {_order}, cited {_cite})",
                 "blocked")(lambda m=_mode, o=_order, ci=_cite: three_records(m, 701, o, ci))
    case("A-101", f"the same over 1000 items: 748 successes fit all ({_mode})", "ready")(lambda m=_mode: three_records(m, 1000))


# ---------------------------------------------------------------- A-102: precision and recall counts across the records
def split_counts(mode, metric, counts, n_eval, value, split=True):
    c = Case(mode)
    over = dict(metric=metric, metric_variant="per_class", class_name="cat", value=value, value_object=ROUND(value))
    if split:
        c.reset_fact(observed_counts=counts, **over)
        c.add("E2", "E", dict(facts=[base_fact("F2", n_eval=n_eval, **over)]))
        c.claim()["cites"].append("E2")
    else:
        c.reset_fact(observed_counts=counts, n_eval=n_eval, **over)
    c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
    c.refresh_deps()
    c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    restate(c, pct(1, decimal=value), f"The per-class {metric} for class cat of ours was {value}% on the example-set test split.")
    return finished(c)


for _mode in MODES:
    for _metric in ("precision", "recall"):
        for _split in (True, False):
            where = "split over two records" if _split else "in one record"
            case("A-102", f"{_metric} 60/120 and n_eval 100, {where} ({_mode})", "blocked")(
                lambda m=_mode, me=_metric, sp=_split: split_counts(m, me, dict(numerator=60, denominator=120), 100, "50.0", sp))
            case("A-102", f"{_metric} 30/40 and n_eval 100, 75.0, {where} ({_mode})", "ready")(
                lambda m=_mode, me=_metric, sp=_split: split_counts(m, me, dict(numerator=30, denominator=40), 100, "75.0", sp))


# ---------------------------------------------------------------- A-103: order of true values
def pair_runs(mode, bound, bound_n, other, other_n):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value=bound, value_object=ROUND(bound), n_eval=bound_n)
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=ROUND(other), n_eval=other_n, cite=False)
    places = len(bound.split(".")[1]) if "." in bound else 0
    restate(c, pct(places, decimal=bound), f"The accuracy of ours was {bound}% on the example-set test split (best of 2 runs).",
            selection="best_of_runs", k=2)
    return finished(c)


for _mode in MODES:
    case("A-103", f"best 66.7 over 3 items (2/3) next to 66.7 over 1000 (667/1000): the other is higher ({_mode})", "blocked")(
        lambda m=_mode: pair_runs(m, "66.7", 3, "66.7", 1000))
    case("A-103", f"best 66.7 over 1000 next to 66.7 over 3: higher, but the samples differ ({_mode})", "not_ready")(
        lambda m=_mode: pair_runs(m, "66.7", 1000, "66.7", 3))
    case("A-103", f"best 74.8 over 5000 next to 74.8 over 4000: the order is not known ({_mode})", "not_ready")(
        lambda m=_mode: pair_runs(m, "74.8", 5000, "74.8", 4000))


# ---------------------------------------------------------------- A-104: a mean or a median follows from its runs
def statistic(mode, aggregation, claimed, members, n_eval):
    c = Case(mode)
    agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=len(members))
    c.reset_fact(aggregation=aggregation, run=agg, value=claimed, value_object=ROUND(claimed))
    for i, v in enumerate(members):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value_object=ROUND(v),
               n_eval=n_eval, cite=False)
    word = dict(mean="mean", median="median")[aggregation]
    places = len(claimed.split(".")[1]) if "." in claimed else 0
    restate(c, pct(places, decimal=claimed), f"The accuracy of ours was {claimed}% on the example-set test split ({word} over {len(members)} runs).",
            aggregation=aggregation, selection="group_statistic", k=len(members))
    return finished(c)


for _mode in MODES:
    for _claimed, _want in (("41.7", "blocked"), ("49.9", "blocked"), ("50.0", "ready")):
        case("A-104", f"mean {_claimed} of 1/3 (33.3) and 2/3 (66.7) over 3 items ({_mode})", _want)(
            lambda m=_mode, cl=_claimed: statistic(m, "mean", cl, ("33.3", "66.7"), 3))
    for _claimed, _want in (("45.0", "blocked"), ("50.0", "ready")):
        case("A-104", f"mean {_claimed} of 2/10 and 8/10 ({_mode})", _want)(lambda m=_mode, cl=_claimed: statistic(m, "mean", cl, ("20.0", "80.0"), 10))
    for _claimed, _want in (("60.0", "blocked"), ("50.0", "ready")):
        case("A-104", f"median {_claimed} of 2/10, 5/10 and 8/10 ({_mode})", _want)(
            lambda m=_mode, cl=_claimed: statistic(m, "median", cl, ("20.0", "50.0", "80.0"), 10))


# ---------------------------------------------------------------- A-105: an end of a rounding interval and the computation path
def single(mode, value, n_eval, rule):
    c = Case(mode)
    c.reset_fact(value=value, value_object=ROUND(value, rule), n_eval=n_eval)
    places = len(value.split(".")[1]) if "." in value else 0
    restate(c, pct(places, decimal=value), f"The accuracy of ours was {value}% on the example-set test split.")
    return finished(c)


for _mode in MODES:
    case("A-105", f"14.37 over 160 items, decimal nearest_even (23/160 = 14.375 rounds to 14.38) ({_mode})", "blocked")(
        lambda m=_mode: single(m, "14.37", 160, "nearest_even"))
    case("A-105", f"14.37 over 160 items, rounding implementation not known: only the end 14.375 fits ({_mode})", "not_ready")(
        lambda m=_mode: single(m, "14.37", 160, "nearest_unspecified"))
    case("A-105", f"14.38 over 160 items, nearest_even ({_mode})", "ready")(lambda m=_mode: single(m, "14.38", 160, "nearest_even"))
    case("A-105", f"0.00 over 160 items, implementation not known ({_mode})", "ready")(lambda m=_mode: single(m, "0.00", 160, "nearest_unspecified"))
    case("A-105", f"100.00 over 160 items, implementation not known ({_mode})", "ready")(lambda m=_mode: single(m, "100.00", 160, "nearest_unspecified"))


# ---------------------------------------------------------------- A-106: a citation more precise than its primary
def cited_precision(mode, primary_value, secondary_value):
    c = Case(mode)
    primary = s_fact("FP1", value=primary_value, source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"), value=secondary_value)
    c.claim()["cites"].append("S2")
    c.claim()["rendering"]["slots"]["value"] = dict(c.claim()["rendering"]["slots"]["value"], decimal=secondary_value)
    c.refresh_deps()
    return finished(c)


for _mode in MODES:
    case("A-106", f"primary 74.8, citation 74.84 ({_mode})", "not_ready")(lambda m=_mode: cited_precision(m, "74.8", "74.84"))
    case("A-106", f"primary 74.84, citation 74.8 ({_mode})", "ready")(lambda m=_mode: cited_precision(m, "74.84", "74.8"))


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
        bad = r["submission"] == "ready" if expect == "not_ready" else r["submission"] != expect
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=expect, established=bad and not rejected, rejected=rejected))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows), "rejected": sum(r["rejected"] for r in rows),
                      "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
