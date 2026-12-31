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


# ---------------------------------------------------------------- A-171: the cited primary of a mate of the same observation is not lost when another mate is bound
def build171(mode, config="A", bind="S3", n1=5000, n2=2500, s4=False, retire=None, by="P-rev", p_value="74.845", rule="nearest_unspecified", s3_cp=True,
             s1_cp=False, corrected=False, cited=True, retire_primary=None, p_dataset=None, cite_primary=True, s1_items=True):
    """S1/FS1 and S3/FS3 are two secondary_citation records of ONE observation (STUDY-1, V1, Table-2, single_run), both 74.84, both checked (T1, T3, agrees),
    all of them cited by the claim. S3 names the primary S2/FP1 (primary_text of STUDY-0) when `s3_cp`. S1 names nothing, or (s4) the primary S4/FP4 (STUDY-4,
    consistent with S1). config A: S1, S3 and S4 have n_eval `n1`, FP1 `n2`. config B: S1 and S3 are 74.84 `rule`, FP1 is exact `p_value`. bind: the record
    the claim is bound to. retire: S3 retired as that reason by `by` (None: not retired; withdrawn_by_source is a formal withdrawal). corrected: S3 (n_eval
    3000 in config A) is formally corrected (data_entry_error) to S5, the same source with the right content. s1_cp: S1 names FP1 as well. cited: S3, T3 and S4 are cited.
    config C: like A without counts, the primary prints a coarser value (74.8, nearest_even). retire_primary: the primary S2 is retired as that reason.
    p_dataset: the primary measures another dataset. s1_items: S1 states its n_eval (config A). cite_primary: S2 is cited by the claim."""
    from .controls_p1b1 import s_fact as _s_fact
    from refeval.canon import element_digest
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")

    def mk(fid, vo=None, **over):
        fact = _s_fact(fid, value="74.84", **over)
        if vo is not None:
            fact["value"] = vo
        return fact
    c = Case(mode)
    src0 = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text", group_id=None, k=None,
                cited_primary=None)
    own = dict(n_eval=n1) if config == "A" else ({} if config == "C" else dict(vo=ROUND("74.84", rule)))
    c.add("S2", "S", dict(title="The original", facts=[mk("FP1", source_kind="primary_text", source=dict(src0),
                                                  **(dict(n_eval=n2) if config == "A" else (dict(vo=ROUND("74.8")) if config == "C" else dict(vo=EXACT(p_value)))),
                                                  **(dict(dataset=p_dataset) if p_dataset else {}))]))
    if s4:
        src4 = dict(src0, study_id="STUDY-4", locator="Table-4")
        c.add("S4", "S", dict(title="Another original", facts=[mk("FP4", source_kind="primary_text", source=src4, **own)]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1") if s1_cp else (c.primary_ref("S4", "FP4") if s4 else None))
    s1 = c.el("S1")
    s1["content"]["facts"][0].update({("value" if k == "vo" else k): v for k, v in own.items()})
    if not s1_items:
        s1["content"]["facts"][0]["n_eval"] = None
    s1["content_digest"] = element_digest("S", s1["content"])
    c.reg_log = {}
    c.log_register()
    t1 = c.el("T1")
    t1["content"]["check"]["fact"]["fact_digest"] = next(f for f in c.facts() if f.id == "FS1").digest
    t1["content_digest"] = element_digest("T", t1["content"])
    c.reg_log = {}
    c.log_register()
    chk = dict(check_state="checked", check_element="T3", checked_by="P-rev", checked_version=1)
    cp3 = c.primary_ref("S2", "FP1") if s3_cp else None
    f3 = mk("FS3", source_kind="secondary_citation", check=chk, **(dict(own, n_eval=3000) if corrected else own))
    f3["source"]["cited_primary"] = cp3
    c.add("S3", "S", dict(title="Another record of the study", facts=[f3]))
    dig = next(f for f in c.facts() if f.id == "FS3").digest
    c.add("T3", "T", dict(check=dict(fact=dict(element_id="S3", fact_id="FS3", fact_digest=dig),
                                     source=dict(study_id="STUDY-1", source_version="V1", locator="Table-2"), checked_by="P-rev", checked_at=400,
                                     outcome="agrees")))
    if corrected:
        f5 = mk("FS5", source_kind="secondary_citation", **own)
        f5["source"] = dict(f3["source"])
        c.add("S5", "S", dict(title="The corrected record", facts=[f5]))
        resolve(c, "RES-1", "corrected", entry_of(c, "S3", "FS3"), corrected_row=entry_of(c, "S5", "FS5"), reason="data_entry_error", by=by)
    elif retire:
        resolve(c, "RES-1", "retired", entry_of(c, "S3", "FS3"), reason=retire, by=by, at=400)
    if retire_primary:
        resolve(c, "RES-2", "retired", entry_of(c, "S2", "FP1"), reason=retire_primary, by=by, at=410)
    cites = (["S2"] if cite_primary else []) + (["S3", "T3"] if cited else []) + (["S4"] if s4 and cited else []) + (["S5"] if corrected else [])
    c.claim()["cites"] += cites
    c.refresh_deps()
    c.bind("CL1", bind, "FS1" if bind == "S1" else "FS3")
    return c.standard_approvals().finish()


_mism171 = lambda r: r["submission"] != "ready" and "numeric_source_record_mismatch" in r["reason_codes"]
_bound171 = lambda r: r["submission"] != "ready" and "numeric_rounding_boundary" in r["reason_codes"]
for _mode in MODES:
    for _n1 in (5000, 10000):
        for _s4 in (False, True):
            for _bind in ("S3", "S1"):
                case("A-171", f"config A n_eval {_n1} vs primary 2500, S1 {'cites S4' if _s4 else 'cites nothing'}, bound {_bind} is a count mismatch ({_mode})", _mism171)(
                    lambda m=_mode, n=_n1, s=_s4, b=_bind: build171(m, "A", b, n1=n, s4=s))
            for _reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed"):
                for _by in ("P-author", "P-rev"):
                    case("A-171", f"config A n_eval {_n1}, S1 {'cites S4' if _s4 else 'cites nothing'}, S3 retired as {_reason} by {_by}, bound S1 is a count mismatch ({_mode})", _mism171)(
                        lambda m=_mode, n=_n1, s=_s4, r=_reason, b=_by: build171(m, "A", "S1", n1=n, s4=s, retire=r, by=b))
            case("A-171", f"control: config A n_eval {_n1}, S1 cites {'S4' if _s4 else 'nothing'}, S3 withdrawn by its source, bound S1 is ready ({_mode})", "ready")(
                lambda m=_mode, n=_n1, s=_s4: build171(m, "A", "S1", n1=n, s4=s, retire="withdrawn_by_source"))
            case("A-171", f"control: config A n_eval {_n1}, S1 cites {'S4' if _s4 else 'nothing'}, the primary has the same count, S3 (wrong count) formally corrected, bound S1 is ready ({_mode})", "ready")(
                lambda m=_mode, n=_n1, s=_s4: build171(m, "A", "S1", n1=n, n2=n, s4=s, corrected=True))
            case("A-171", f"control: config A n_eval {_n1}, S1 cites {'S4' if _s4 else 'nothing'}, S3 names no primary, bound S1 is ready ({_mode})", "ready")(
                lambda m=_mode, n=_n1, s=_s4: build171(m, "A", "S1", n1=n, s4=s, s3_cp=False))
            for _bind in ("S3", "S1"):
                case("A-171", f"control: config A n_eval {_n1}, S1 cites {'S4' if _s4 else 'nothing'}, the primary has the same count, bound {_bind} is ready ({_mode})", "ready")(
                    lambda m=_mode, n=_n1, s=_s4, b=_bind: build171(m, "A", b, n1=n, n2=n, s4=s))
    for _pv in ("74.845", "74.835"):
        for _bind in ("S3", "S1"):
            case("A-171", f"config B primary exact {_pv}, S1 and S3 nearest_unspecified, bound {_bind} is held for the boundary ({_mode})", _bound171)(
                lambda m=_mode, p=_pv, b=_bind: build171(m, "B", b, p_value=p))
        for _reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed"):
            for _by in ("P-author", "P-rev"):
                case("A-171", f"config B primary exact {_pv}, S3 retired as {_reason} by {_by}, bound S1 is held for the boundary ({_mode})", _bound171)(
                    lambda m=_mode, p=_pv, r=_reason, b=_by: build171(m, "B", "S1", p_value=p, retire=r, by=b))
        case("A-171", f"control: config B primary exact {_pv}, S3 withdrawn by its source, bound S1 is ready ({_mode})", "ready")(
            lambda m=_mode, p=_pv: build171(m, "B", "S1", p_value=p, retire="withdrawn_by_source"))
    case("A-171", f"config A n_eval 5000 vs primary 2500, S1 states no count (S3 does), bound S1 is a count mismatch ({_mode})", _mism171)(
        lambda m=_mode: build171(m, "A", "S1", s1_items=False))
    case("A-171", f"config B the primary named by S3 is exact 70.00, bound S1 is a contradiction ({_mode})", _mism171)(
        lambda m=_mode: build171(m, "B", "S1", p_value="70.00"))
    case("A-171", f"control: config A n_eval 5000, the primary named by S3 was retired (protocol_change), bound S1 is ready ({_mode})", "ready")(
        lambda m=_mode: build171(m, "A", "S1", retire_primary="protocol_change"))
    case("A-171", f"control: config A n_eval 5000, the primary named by S3 was withdrawn by its source, bound S1 is ready ({_mode})", "ready")(
        lambda m=_mode: build171(m, "A", "S1", retire_primary="withdrawn_by_source"))
    case("A-171", f"control: config A n_eval 5000, the primary named by S3 measures another dataset, bound S1 is ready ({_mode})", "ready")(
        lambda m=_mode: build171(m, "A", "S1", p_dataset="other-set"))
    case("A-171", f"control: config A n_eval 5000, the primary named by S3 is not cited by the claim, bound S1 is ready ({_mode})", "ready")(
        lambda m=_mode: build171(m, "A", "S1", cite_primary=False))
    case("A-171", f"control: config C the primary named by S3 prints 74.8, bound S1 keeps its own printing and is ready ({_mode})", "ready")(
        lambda m=_mode: build171(m, "C", "S1"))
    for _bind in ("S3", "S1"):
        case("A-171", f"control: config B primary exact 74.840 (interior), bound {_bind} is ready ({_mode})", "ready")(
            lambda m=_mode, b=_bind: build171(m, "B", b, p_value="74.840"))
        case("A-171", f"control: config B S1 and S3 nearest_even, primary exact 74.845, bound {_bind} is ready ({_mode})", "ready")(
            lambda m=_mode, b=_bind: build171(m, "B", b, rule="nearest_even"))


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
