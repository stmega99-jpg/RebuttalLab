"""The counterexamples of the twelfth independent audit (A-165 ..), built with the fixtures API of the audited commit (6962e0e) so that the same
file runs against it and the corrected tree: `python -B -m tests.repro_audit13`. Same conventions as tests.repro_audit12. Each stage of the round
appends its section."""
import json

from refeval import evaluate

from .fixtures import Case
from .repro_audit9 import EXACT, ROUND, MODES, agg_run, run, say, second, _ctl

CASES = []


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


# ---------------------------------------------------------------- A-165: several retirements of aggregate and configuration runs
def build165(mode, agg="mean", v="50.5", config="A", retire=("E2", "E3"), reason3="protocol_change", by="P-author", order="12", e1_rule="nearest_even",
             e2_rule="nearest_unspecified", e5_rule="nearest_even", corrected=False, v5="50"):
    """Accuracy, group G, k=2, n_eval 1000. The aggregate observation (RUN-G, seed 1, `agg` of the two runs): E1/F1 rounded 50 under `e1_rule` is bound,
    E2/F2 rounded 50 under `e2_rule` is its duplicate. The registered runs are E3/F3 (RUN-1 seed 1) and E4/F4 (RUN-3 seed 3), exact_decimal `v` each, so the
    recomputed statistic is `v` (on an end of the rounding interval of 50 when 50.5 or 49.5). config B: E5/F5 is a second record of RUN-1 (rounded `v5`
    under `e5_rule`, the same run as E3) that stays live. retire: the records retired (E2 as duplicate_registration, E3 and E4 as `reason3`, but E3 as
    duplicate_registration in config B). order 12 / 21: the order of the resolution records. corrected: E2 is formally corrected instead of retired."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    one = dict(run_id="RUN-G", seed=1, run=agg_run("G", 2, "RUN-G", 1), aggregation=agg, n_eval=1000)
    c.reset_fact(value="50", value_object=ROUND("50", e1_rule), **one)
    second(c, "E2", "F2", value="50", value_object=ROUND("50", e2_rule), **one)
    for eid, seed in (("E3", 1), ("E4", 3)):
        second(c, eid, "F" + eid[1], cite=False, run_id=f"RUN-{seed}", seed=seed, run=run("G", seed, f"RUN-{seed}"), value=v, value_object=EXACT(v), n_eval=1000)
    if config == "B":
        second(c, "E5", "F5", cite=False, run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value=v5, value_object=ROUND(v5, e5_rule), n_eval=1000)
    say(c, "50", 0, selection="group_statistic", aggregation=agg, k=2)
    seq = list(retire if order == "12" else reversed(retire))
    for i, e in enumerate(seq):
        why = "duplicate_registration" if e == "E2" or (config == "B" and e == "E3") else reason3
        if corrected and e == "E2":
            second(c, "E6", "F6", cite=False, value="50", value_object=ROUND("50", "nearest_even"), **one)
            resolve(c, f"RES-{i + 1}", "corrected", entry_of(c, "E2", "F2"), corrected_row=entry_of(c, "E6", "F6"), reason="data_entry_error", by=by, at=400 + 10 * i)
        else:
            resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=why, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def _held165(r):
    return r["submission"] != "ready" and "numeric_rounding_boundary" in r["reason_codes"]


for _mode in MODES:
    for _agg in ("mean", "median"):
        for _v in ("50.5", "49.5"):
            for _by in ("P-author", "P-rev"):
                for _order in ("12", "21"):
                    for _r3 in ("protocol_change", "data_entry_error", "relevance_changed"):
                        case("A-165", f"{_agg} of exact {_v}: E2 duplicate and E3 ({_r3}) retired by {_by}, order {_order} ({_mode})", _held165)(
                            lambda m=_mode, a=_agg, v=_v, b=_by, o=_order, r=_r3: build165(m, a, v, "A", ("E2", "E3"), r, b, o))
                        case("A-165", f"{_agg} of exact {_v}: E2 duplicate, E3 and E4 ({_r3}) retired by {_by}, order {_order} ({_mode})", _held165)(
                            lambda m=_mode, a=_agg, v=_v, b=_by, o=_order, r=_r3: build165(m, a, v, "A", ("E2", "E3", "E4"), r, b, o))
                    case("A-165", f"{_agg} of exact {_v}: config B, E2 and E3 (duplicate of live E5 rounded 50) retired by {_by}, order {_order} ({_mode})", _held165)(
                        lambda m=_mode, a=_agg, v=_v, b=_by, o=_order: build165(m, a, v, "B", ("E2", "E3"), "duplicate_registration", b, o))
            for _retire in (("E2",), ("E3",), ("E3", "E4")):
                case("A-165", f"{_agg} of exact {_v}: only {list(_retire)} retired stays held ({_mode})", _held165)(
                    lambda m=_mode, a=_agg, v=_v, r=_retire: build165(m, a, v, "A", r))
        for _order in ("12", "21"):
            case("A-165", f"control: {_agg} of exact 50.1 (interior), E2 and E3 retired, order {_order} is ready ({_mode})", "ready")(
                lambda m=_mode, a=_agg, o=_order: build165(m, a, "50.1", "A", ("E2", "E3"), order=o))
            for _v in ("50.5", "49.5"):
                case("A-165", f"control: {_agg} of exact {_v}, both records nearest_even, E2 and E3 retired, order {_order} is ready ({_mode})", "ready")(
                    lambda m=_mode, a=_agg, v=_v, o=_order: build165(m, a, v, "A", ("E2", "E3"), e2_rule="nearest_even", order=o))
                case("A-165", f"control: {_agg} of exact {_v}, formal correction of E2 and E3 retired, order {_order} is judged as before ({_mode})",
                     lambda r: "numeric_rounding_boundary" not in r["reason_codes"])(
                    lambda m=_mode, a=_agg, v=_v, o=_order: build165(m, a, v, "A", ("E2", "E3"), order=o, corrected=True))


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
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=shown, established=bad and not rejected, rejected=rejected,
                        false_ready=bad and not rejected and r["submission"] == "ready",
                        over_rejection=bad and not rejected and expect == "ready" and r["submission"] != "ready",
                        missing_reason=bad and not rejected and r["submission"] != "ready" and callable(expect)))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows), "false_ready": sum(r.get("false_ready", False) for r in rows),
                      "over_rejection": sum(r.get("over_rejection", False) for r in rows), "missing_reason": sum(r.get("missing_reason", False) for r in rows),
                      "rejected": sum(r["rejected"] for r in rows), "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
