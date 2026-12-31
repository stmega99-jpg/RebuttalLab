"""The counterexamples of the thirteenth independent audit (A-170 ..), built with the fixtures API of the audited commit (8391b8b) so that the same
file runs against it and the corrected tree: `python -B -m tests.repro_audit14`. Same conventions as tests.repro_audit13. Each stage of the round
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


# ---------------------------------------------------------------- A-170: a rounding boundary of an aggregate that is not the bound one
def build170(mode, agg="mean", bind="g2", v="50.5", g1_rule="nearest_even", g2_rule="nearest_unspecified", retire=None, by="P-author", order="12",
             skip=()):
    """Accuracy, n_eval 1000, two run groups G1 and G2 of k=2 (aggregation `agg`). The aggregate of Gi (RUN-Gi, seed i) is printed 50 under its rule
    (G1 `g1_rule`, G2 `g2_rule`), its two constituent runs (RUN-i1, RUN-i2) are exact_decimal `v` each. bind: g1, g2 = the aggregate of that group is
    bound (selection group_statistic), single = a single run RUN-0 exact_decimal `v` is bound (selection none) and G1, G2 are only related.
    retire: "dup" = a second, exact record of RUN-21 (same value) is retired as duplicate_registration by `by`; "dup2" = such a record of RUN-11 and
    of RUN-21, in the order `order`. skip: the constituent run records (E21, E22 ..) that are not registered at all."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    n = [0]

    def add(eid, bound, **over):
        n[0] += 1
        if bound:
            c.reset_fact(**over)             # the bound record is E1/F1
        else:
            second(c, eid, "F" + eid[1:], cite=False, **over)

    def group(g, rule, bound_here):
        n_bound = bound_here
        one = dict(run_id=f"RUN-G{g}", seed=g, run=agg_run(f"G{g}", 2, f"RUN-G{g}", g), aggregation=agg, n_eval=1000)
        add(f"E{g}0", n_bound, value="50", value_object=ROUND("50", rule), **one)
        for j in (1, 2):
            if f"E{g}{j}" in skip:
                continue
            rid = f"RUN-{g}{j}"
            add(f"E{g}{j}", False, run_id=rid, seed=10 * g + j, run=run(f"G{g}", 10 * g + j, rid), value=v, value_object=EXACT(v), n_eval=1000)
    if bind == "single":
        c.reset_fact(run_id="RUN-0", seed=7, run=run("G0", 7, "RUN-0"), value=v, value_object=EXACT(v), n_eval=1000)
        group(1, g1_rule, False)
        group(2, g2_rule, False)
        say(c, v, 1)
    else:
        group(2, g2_rule, bind == "g2")
        group(1, g1_rule, bind == "g1")
        say(c, "50", 0, selection="group_statistic", aggregation=agg, k=2)
    todo = {"dup": ("E21",), "dup2": ("E11", "E21")}.get(retire, ())
    for i, e in enumerate(todo if order == "12" else reversed(todo)):
        g = e[1]
        second(c, "E9" + e[1:], "F9" + e[1:], cite=False, run_id=f"RUN-{g}{e[2]}", seed=10 * int(g) + int(e[2]), run=run(f"G{g}", 10 * int(g) + int(e[2]), f"RUN-{g}{e[2]}"),
               value=v, value_object=EXACT(v), n_eval=1000)
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, "E9" + e[1:], "F9" + e[1:]), reason="duplicate_registration", by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def _held170(r):
    return r["submission"] != "ready" and "numeric_rounding_boundary" in r["reason_codes"]


for _mode in MODES:
    for _agg in ("mean", "median", "max", "min"):
        for _v in ("50.5", "49.5"):
            for _bind in (("g2", "g1", "single") if _agg in ("mean", "median") else ("single",)):
                case("A-170", f"{_agg} of exact {_v}: G1 nearest_even, G2 nearest_unspecified, bound {_bind} is held for the rounding boundary of G2 ({_mode})", _held170)(
                    lambda m=_mode, a=_agg, v=_v, b=_bind: build170(m, a, b, v))
            for _bind in (("g2", "g1", "single") if _agg in ("mean", "median") else ("single",)):
                case("A-170", f"{_agg} of exact {_v}: G1 and G2 nearest_unspecified, bound {_bind} is held ({_mode})", _held170)(
                    lambda m=_mode, a=_agg, v=_v, b=_bind: build170(m, a, b, v, g1_rule="nearest_unspecified"))
            for _retire in (("dup", "dup2") if _agg in ("mean", "median") else ()):
                for _by in ("P-author", "P-rev"):
                    for _order in ("12", "21"):
                        case("A-170", f"{_agg} of exact {_v}: bound G1, constituent duplicates {_retire} retired by {_by}, order {_order} is held ({_mode})", _held170)(
                            lambda m=_mode, a=_agg, v=_v, r=_retire, b=_by, o=_order: build170(m, a, "g1", v, retire=r, by=b, order=o))
        for _bind in (("g2", "g1", "single") if _agg in ("mean", "median") else ("single",)):
            case("A-170", f"control: {_agg} of 50.1, both groups nearest_even, bound {_bind} is ready ({_mode})", "ready")(
                lambda m=_mode, a=_agg, b=_bind: build170(m, a, b, "50.1", g2_rule="nearest_even"))
            case("A-170", f"control: {_agg} of 50.1, G2 nearest_unspecified (interior), bound {_bind} is ready ({_mode})", "ready")(
                lambda m=_mode, a=_agg, b=_bind: build170(m, a, b, "50.1"))
            case("A-170", f"control: {_agg} of exact 50.5, both groups nearest_even, bound {_bind} is ready ({_mode})", "ready")(
                lambda m=_mode, a=_agg, b=_bind: build170(m, a, b, "50.5", g2_rule="nearest_even"))

for _mode in MODES:
    for _agg in ("mean", "median", "max", "min"):
        for _bind in (("g1", "single") if _agg in ("mean", "median") else ("single",)):
            case("A-170", f"control: {_agg} of exact 50.5, G2 has one registered constituent run of two (not recomputed), bound {_bind} is not held for the boundary ({_mode})",
                 lambda r: "numeric_rounding_boundary" not in r["reason_codes"])(
                lambda m=_mode, a=_agg, b=_bind: build170(m, a, b, "50.5", skip=("E22",)))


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
