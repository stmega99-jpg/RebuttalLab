"""The counterexamples of the eleventh independent audit (A-160 .. A-164), built with the fixtures API of the audited commit (35a56f7) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit12`. Same conventions as tests.repro_audit11. Each stage of the
round appends its section."""
import json

from refeval import evaluate

from .fixtures import Case, base_fact
from .repro_audit9 import EXACT, ROUND, MODES, REASONS, agg_run, blocked_with, not_ready, run, say, second, _ctl

CASES = []


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


# ---------------------------------------------------------------- A-161: several retirements lose the comparison of the evaluated items
def build161(mode, metric, selection, config="A", retire=("E2", "E3"), reason3="protocol_change", by="P-author", order="12", n2=1000, n3=2000, n4=2000):
    """Config A: E1/F1 RUN-1 seed 1 50.0 % (n_eval None, bound), E2/F2 RUN-1 again 50.0 % (n_eval `n2`, the same observation), E3/F3 RUN-3 seed 3 40.0 %
    (n_eval `n3`, another run). Config B: E3/F3 RUN-3 40.0 % without n_eval and E4/F4 RUN-3 again with `n4`. All exact_decimal; precision / recall (per_class, class
    cat) carry the counts 5/10 (RUN-1) and 4/10 (RUN-3), f1 none. selection: best_of_runs (k=2) or group_statistic with the aggregation mean / median / max / min
    (an aggregate record RUN-G, group G, k=2: the statistic of 50.0 and 40.0; E1 is a single run of its group). retire: the records retired (E2 and the record of
    RUN-3 with n_eval as `duplicate_registration`; the RUN-3 record of config A as `reason3`). order 12 / 21: the order of the resolution records."""
    from .fixtures import SLOTS
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    over = {} if metric == "accuracy" else dict(metric=metric, metric_variant="per_class", class_name="cat")
    cnt = lambda a: dict(numerator=a, denominator=10) if metric in ("precision", "recall") else None
    r1 = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="50.0", value_object=EXACT("50.0"), observed_counts=cnt(5), **over)
    r3 = dict(run=run("G", 3, "RUN-3"), run_id="RUN-3", seed=3, value="40.0", value_object=EXACT("40.0"), observed_counts=cnt(4), **over)
    extra = dict(selection="best_of_runs", k=2)
    if selection == "best_of_runs":
        c.reset_fact(n_eval=None, **r1)
        second(c, "E2", "F2", n_eval=n2, **r1)
        second(c, "E3", "F3", cite=(False), n_eval=n3 if config == "A" else None, **r3)
        if config == "B":
            second(c, "E4", "F4", cite=False, n_eval=n4, **r3)
        c.claim()["cites"] = ["E1", "S1", "E2"] + (["E3"] if config == "A" else []) if False else c.claim()["cites"]
        value = "50.0"
    else:
        agg = selection.split(":")[1]
        value = dict(mean="45.0", median="45.0", max="50.0", min="40.0")[agg]
        c.reset_fact(aggregation=agg, run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value=value, value_object=EXACT(value), n_eval=None,
                     **{k: v for k, v in over.items()})
        second(c, "E5", "F5", cite=False, n_eval=None, **r1)
        second(c, "E2", "F2", cite=False, n_eval=n2, **r1)
        second(c, "E3", "F3", cite=False, n_eval=n3 if config == "A" else None, **r3)
        if config == "B":
            second(c, "E4", "F4", cite=False, n_eval=n4, **r3)
        extra = dict(aggregation=agg, selection="group_statistic", k=2)
    if metric != "accuracy":
        c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
        c.refresh_deps()
        c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    say(c, value, 1, **extra)
    for i, e in enumerate(retire if order == "12" else tuple(reversed(retire))):
        why = reason3 if (config == "A" and e == "E3") else "duplicate_registration"
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=why, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def _reason161(r):
    return r["submission"] != "ready" and "numeric_sample_size_differs" in r["reason_codes"]


SEL161 = ("best_of_runs", "group_statistic:mean", "group_statistic:median", "group_statistic:max", "group_statistic:min")
for _mode in MODES:
    for _metric in ("precision", "recall", "f1"):
        for _sel in SEL161:
            for _by in ("P-author", "P-rev"):
                for _order in ("12", "21"):
                    for _r3 in ("protocol_change", "data_entry_error", "relevance_changed"):
                        case("A-161", f"{_metric}: {_sel}, config A, E2 (1000) and E3 (RUN-3, 2000, {_r3}) retired by {_by}, order {_order} ({_mode})", _reason161)(
                            lambda m=_mode, me=_metric, s=_sel, b=_by, o=_order, r=_r3: build161(m, me, s, "A", reason3=r, by=b, order=o))
                    for _retire in (("E2",), ("E3",), ()):
                        if _by == "P-author" and _order == "12":
                            case("A-161", f"{_metric}: {_sel}, config A, retired {list(_retire)} stays held ({_mode})", _reason161)(
                                lambda m=_mode, me=_metric, s=_sel, r=_retire: build161(m, me, s, "A", retire=r))
    for _metric in ("precision", "recall", "f1", "accuracy"):
        for _sel in ("best_of_runs", "group_statistic:max"):
            for _by in ("P-author", "P-rev"):
                for _order in ("12", "21"):
                    case("A-161", f"{_metric}: {_sel}, config B, E2 and E4 retired by {_by}, order {_order} ({_mode})", _reason161)(
                        lambda m=_mode, me=_metric, s=_sel, b=_by, o=_order: build161(m, me, s, "B", retire=("E2", "E4"), by=b, order=o))
            case("A-161", f"{_metric}: {_sel}, config B, only E2 or only E4 retired stays held ({_mode})", _reason161)(
                lambda m=_mode, me=_metric, s=_sel: build161(m, me, s, "B", retire=("E2",)))
            case("A-161", f"control: {_metric}: {_sel}, config B, E2 and E4 both n_eval 1000, retired is ready ({_mode})", "ready")(
                lambda m=_mode, me=_metric, s=_sel: build161(m, me, s, "B", retire=("E2", "E4"), n2=1000, n4=1000))
            case("A-161", f"control: {_metric}: {_sel}, config A, n_eval 1000 on E2 and E3, retired is ready ({_mode})", "ready")(
                lambda m=_mode, me=_metric, s=_sel: build161(m, me, s, "A", n3=1000))
    for _sel in ("best_of_runs", "group_statistic:mean"):
        case("A-161", f"accuracy: {_sel}, config A, E2 and E3 retired stays held (the accuracy stop) ({_mode})", _reason161)(
            lambda m=_mode, s=_sel: build161(m, "accuracy", s, "A"))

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
