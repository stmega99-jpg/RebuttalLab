"""The counterexamples of the thirteenth independent audit (A-170 ..), built with the fixtures API of the audited commit (8391b8b) so that the same
file runs against it and the corrected tree: `python -B -m tests.repro_audit14`. Same conventions as tests.repro_audit13. Each stage of the round
appends its section."""
import json

from refeval import evaluate

from .fixtures import Case
from refeval.canon import element_digest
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


# ---------------------------------------------------------------- A-172: the common value of the whole set across conditions the sentence does not show
ITEMS172 = ("dataset_version", "setting", "population_id", "time_id")


def build172(mode, differ="setting", conds=("A", "B", "B"), ns=(202, 206, 10403), bind=1, selection="none", order="123", stated=None, retire=(),
             by="P-author", reason="duplicate_registration", rules=("nearest_even",) * 3, seeds=(1, 2, 3), v3=None):
    """Accuracy; E1, E2, E3 are three runs (RUN-i, seed i), each printed 50 (rounded, `rules`) with n_eval `ns`, the item `differ` = COND-`conds` (the
    others are not applicable). bind: the record the claim is bound to (1, 2, 3). selection none / preselected_run. order: the order of the records
    and of the citations. stated: the sentence names the condition of the bound record (qualifier). retire: the records retired by `by` for `reason`.
    seeds: the seed of each run (equal seeds of two runs: their identity is unknown). v3: E3 is exact `v3` instead of the rounded 50."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    cond = lambda i: {differ: "COND-" + conds[i - 1]}
    spec = lambda i: dict(run_id=f"RUN-{i}", seed=seeds[i - 1], run=run(None, seeds[i - 1], f"RUN-{i}"), n_eval=ns[i - 1], **cond(i),
                          **(dict(value=v3, value_object=EXACT(v3)) if (i == 3 and v3) else dict(value="50", value_object=ROUND("50", rules[i - 1]))))
    c.reset_fact(**spec(bind))
    names = {}
    for i in (int(x) for x in order):
        if i == bind:
            names[i] = ("E1", "F1")
            continue
        names[i] = (f"E{i + 1}" if i < bind else f"E{i}", None)
    ids = [e for e in range(2, 10)]
    for i in (int(x) for x in order):
        if i == bind:
            continue
        eid = f"E{ids.pop(0)}"
        names[i] = (eid, "F" + eid[1:])
        second(c, eid, "F" + eid[1:], cite=False, **spec(i))
    c.claim()["cites"] = ["E1", "S1"] + [names[int(x)][0] for x in order if int(x) != bind]
    extra = dict(selection=selection)
    if stated:
        extra["qualifiers"] = {differ: "COND-" + conds[bind - 1]}
    say(c, "50", 0, **extra)
    c.refresh_deps()
    for j, i in enumerate(retire):
        eid, fid = (names[i][0], names[i][1]) if i != bind else ("E1", "F1")
        resolve(c, f"RES-{j + 1}", "retired", entry_of(c, eid, fid), reason=reason, by=by, at=400 + 10 * j)
    return c.standard_approvals().finish()


_unrev172 = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" in r["reason_codes"]
_held172 = lambda r: r["submission"] != "ready" and bool({"numeric_condition_unreviewed", "numeric_selection_undisclosed"} & set(r["reason_codes"]))
for _mode in MODES:
    for _d in ITEMS172:
        for _sel in ("none", "preselected_run"):
            for _order in ("123", "132", "213", "231", "312", "321"):
                for _bind in (1, 2, 3):
                    case("A-172", f"202/206/10403 all 50 nearest_even, {_d}=A,B,B, order {_order}, E{_bind} bound, selection {_sel} is held ({_mode})", _held172)(
                        lambda m=_mode, d=_d, s=_sel, o=_order, b=_bind: build172(m, d, selection=s, order=o, bind=b))
        for _bind in (1, 2, 3):
            case("A-172", f"{_d}=A,B,C: E{_bind} bound is held (each pair of other conditions is a conflict) ({_mode})", _held172)(
                lambda m=_mode, d=_d, b=_bind: build172(m, d, ("A", "B", "C"), bind=b))
            case("A-172", f"control: 10403 -> 10404 (a common value 1/2 exists), {_d}=A,B,B, E{_bind} bound is ready ({_mode})", "ready")(
                lambda m=_mode, d=_d, b=_bind: build172(m, d, ns=(202, 206, 10404), bind=b))
            case("A-172", f"control: the sentence names the condition of E{_bind}, {_d}=A,B,B, the other conditions are out of the competition ({_mode})", "ready")(
                lambda m=_mode, d=_d, b=_bind: build172(m, d, bind=b, stated=True))
        for _bind in (1, 2, 3):
            case("A-172", f"all in condition A ({_d}), E{_bind} bound is held as before ({_mode})", _held172)(
                lambda m=_mode, d=_d, b=_bind: build172(m, d, ("A", "A", "A"), bind=b))
    for _by in ("P-author", "P-rev"):
        for _ret in (2, 3):
            for _reason in ("protocol_change", "relevance_changed"):
                case("A-172", f"setting=A,B,B, E{_ret} retired as {_reason} by {_by} still constrains, E1 bound is held ({_mode})", _held172)(
                    lambda m=_mode, b=_by, t=_ret, r=_reason: build172(m, "setting", bind=1, retire=(t,), by=b, reason=r))


def build172_unknown(mode, v2="49.9", v4="50.1"):
    """Scope of A-172 (not a registered case; the A-145 check of a record whose identity to the bound record is unknown): accuracy, n_eval 1000. E1 (bound) RUN-1 seed 1
    rounded 50, setting A; E4 RUN-4 seed 4 exact `v4`, setting A (a distinct run of the bound condition: the set that must agree is E1 and E4); E2 RUN-2 seed 1 (identity
    to E1 unknown) exact `v2`, setting B."""
    c = Case(mode)
    c.reset_fact(run_id="RUN-1", seed=1, run=run(None, 1, "RUN-1"), value="50", value_object=ROUND("50"), n_eval=1000, setting="COND-A")
    second(c, "E4", "F4", cite=False, run_id="RUN-4", seed=4, run=run(None, 4, "RUN-4"), value=v4, value_object=EXACT(v4), n_eval=1000, setting="COND-A")
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=1, run=run(None, 1, "RUN-2"), value=v2, value_object=EXACT(v2), n_eval=1000, setting="COND-B")
    c.claim()["cites"] = ["E1", "S1", "E4", "E2"]
    say(c, "50", 0)
    c.refresh_deps()
    return c.standard_approvals().finish()


# ---------------------------------------------------------------- A-173: a formal correction or a legitimate literature withdrawal does not keep its old record in the comparison
def build173a(mode, metric="f1", corrected=True, order="12", by="P-author", preselected=False, e6_n=1000, e2_retired=True, e4_retired=True, e3_retire="corrected",
              e6_first=False, e3_reason="data_entry_error"):
    """The A-169 configuration (F1 per_class cat, selection none, group G; build169): E1 RUN-1 seed 1 exact 50.1 without n_eval (bound), E2 RUN-1 seed 1 50
    nearest_even without n_eval, E3 RUN-3 seed 3 exact 50.1 n_eval 2000, E4 RUN-1 seed 1 exact 50.1 n_eval 1000, E5 RUN-5 seed 1 exact 50.1 without n_eval.
    E3 is formally corrected (`e3_reason`) to E6 (RUN-3 seed 3 exact 50.1, n_eval `e6_n`); E2 and E4 are retired as duplicate_registration. e3_retire: corrected,
    or a retirement of E3 (protocol_change) instead; None: E3 stays live and no E6. e6_first: E6 only, E3 never registered. order 12 / 21: the order of the
    resolution records."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    from .fixtures import SLOTS
    c = Case(mode)
    over = dict(metric=metric, metric_variant="per_class", class_name="cat")
    cnt = dict(numerator=501, denominator=1000) if metric in ("precision", "recall") else None
    r1 = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, **over)
    r3 = dict(run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="50.1", value_object=EXACT("50.1"), observed_counts=cnt, **over)
    c.reset_fact(value="50.1", value_object=EXACT("50.1"), observed_counts=cnt, n_eval=None, **r1)
    second(c, "E2", "F2", cite=False, value="50", value_object=ROUND("50"), n_eval=None, **r1)
    if not e6_first:
        second(c, "E3", "F3", cite=False, n_eval=2000, **r3)
    second(c, "E4", "F4", cite=False, value="50.1", value_object=EXACT("50.1"), n_eval=1000, observed_counts=cnt, **r1)
    second(c, "E5", "F5", cite=False, run_id="RUN-5", seed=1, run=run("G", 1, "RUN-5"), value="50.1", value_object=EXACT("50.1"), n_eval=None,
           observed_counts=cnt, **over)
    if e3_retire == "corrected" or e6_first:
        second(c, "E6", "F6", cite=False, n_eval=e6_n, **r3)
    if metric != "accuracy":
        c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
        c.refresh_deps()
        c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    say(c, "50.1", 1, **({"selection": "preselected_run"} if preselected else {}))
    steps = []
    if e2_retired:
        steps.append(("retired", "E2", "duplicate_registration"))
    if e4_retired:
        steps.append(("retired", "E4", "duplicate_registration"))
    if not e6_first and e3_retire == "corrected":
        steps.append(("corrected", "E3", e3_reason))
    elif not e6_first and e3_retire:
        steps.append(("retired", "E3", e3_retire))
    for i, (kind, e, why) in enumerate(steps if order == "12" else reversed(steps)):
        if kind == "corrected":
            resolve(c, f"RES-{i + 1}", "corrected", entry_of(c, e, "F" + e[1]), corrected_row=entry_of(c, "E6", "F6"), reason=why, by=by, at=400 + 10 * i)
        else:
            resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=why, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def build173b(mode, s4="items", by="P-rev", reason4="withdrawn_by_source", s3_retired="duplicate_registration", with_s4=True, order="12", cite_all=True,
              s2=True, s4_n=2500):
    """S1/FS1 primary_text 74.84 n_eval 5000 (STUDY-1, V1, Table-2, checked, agrees, bound). S2/FS2 the same study at another locator (Table-3), the same value
    and count. S3/FS3 the same observation as S1 (same locator) printed 75 nearest_even, n_eval 5000, retired as `s3_retired`. S4/FS4 the same observation
    too, withdrawn as `reason4`: s4 = items (n_eval `s4_n`, value 74.84) or value (60.00 exact, n_eval 5000). with_s4 False: no S4. S1 is bound."""
    from .controls_p1b1 import s_fact as _s_fact
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")

    def mk(fid, vo=None, **over):
        fact = _s_fact(fid, value="74.84", source_kind="primary_text", **over)
        if vo is not None:
            fact["value"] = vo
        return fact
    c = Case(mode)
    c.literature(kind="primary_text")
    c.el("S1")["content"]["facts"][0]["n_eval"] = 5000
    c.el("S1")["content_digest"] = element_digest("S", c.el("S1")["content"])
    c.reg_log = {}
    c.log_register()
    t1 = c.el("T1")
    t1["content"]["check"]["fact"]["fact_digest"] = next(f for f in c.facts() if f.id == "FS1").digest
    t1["content_digest"] = element_digest("T", t1["content"])
    c.reg_log = {}
    c.log_register()
    f2 = mk("FS2", n_eval=5000)
    f2["source"]["locator"] = "Table-3"
    if s2:
        c.add("S2", "S", dict(title="The same study, another table", facts=[f2]))
    c.add("S3", "S", dict(title="Another record", facts=[mk("FS3", ROUND("75"), n_eval=5000)]))
    if with_s4:
        over = dict(n_eval=s4_n) if s4 == "items" else dict(vo=EXACT("60.00"), n_eval=5000)
        c.add("S4", "S", dict(title="A withdrawn record", facts=[mk("FS4", **over)]))
    steps = [("S3", "FS3", s3_retired)] + ([("S4", "FS4", reason4)] if with_s4 else [])
    for i, (e, f, why) in enumerate(steps if order == "12" else reversed(steps)):
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, f), reason=why, by=by, at=400 + 10 * i)
    if cite_all:
        c.claim()["cites"] += (["S2"] if s2 else []) + ["S3"] + (["S4"] if with_s4 else [])
    c.refresh_deps()
    c.bind("CL1", "S1", "FS1")
    return c.standard_approvals().finish()


_cand173 = lambda r: r["submission"] != "ready" and "numeric_competing_candidate" in r["reason_codes"]
for _mode in MODES:
    for _metric in ("f1", "precision", "recall"):
        for _by in ("P-author", "P-rev"):
            for _order in ("12", "21"):
                case("A-173", f"{_metric}: E3 (2000) formally corrected to E6 (1000), E2 and E4 retired by {_by}, order {_order} is ready ({_mode})", "ready")(
                    lambda m=_mode, me=_metric, b=_by, o=_order: build173a(m, me, by=b, order=o))
        case("A-173", f"{_metric}: E3 corrected to E6, preselected_run is ready ({_mode})", "ready")(lambda m=_mode, me=_metric: build173a(m, me, preselected=True))
        case("A-173", f"control: {_metric}: only the corrected E6 registered (E3 never), E2 and E4 retired is ready ({_mode})", "ready")(
            lambda m=_mode, me=_metric: build173a(m, me, e6_first=True))
        case("A-173", f"control: {_metric}: E3 (2000) corrected to E6 with the same 2000, E2 and E4 retired stays held ({_mode})", _cand173)(
            lambda m=_mode, me=_metric: build173a(m, me, e6_n=2000))
        case("A-173", f"control: {_metric}: E3 (2000) retired (protocol_change) instead of corrected, E2 and E4 retired stays held ({_mode})", _cand173)(
            lambda m=_mode, me=_metric: build173a(m, me, e3_retire="protocol_change"))
        case("A-173", f"control: {_metric}: E3 (2000) retired as withdrawn_by_source (an experiment record is not withdrawn by a source), E2 and E4 retired stays held ({_mode})", _cand173)(
            lambda m=_mode, me=_metric: build173a(m, me, e3_retire="withdrawn_by_source"))
        case("A-173", f"control: {_metric}: E3 live (2000), E2 and E4 retired stays held ({_mode})", _cand173)(
            lambda m=_mode, me=_metric: build173a(m, me, e3_retire=None))
    for _s4 in ("items", "value"):
        for _by in ("P-author", "P-rev"):
            for _order in ("12", "21"):
                for _cite in (True, False):
                    case("A-173", f"config B: S4 ({_s4}) withdrawn by its source, S3 retired as duplicate, by {_by}, order {_order}, S2-S4 {'cited' if _cite else 'not cited'} is ready ({_mode})", "ready")(
                        lambda m=_mode, s=_s4, y=_by, o=_order, ci=_cite: build173b(m, s, by=y, order=o, cite_all=ci))
    case("A-173", f"control: config B without S4 is ready ({_mode})", "ready")(lambda m=_mode: build173b(m, with_s4=False))
    for _s4 in ("items", "value"):
        case("A-173", f"control: config B: S4 ({_s4}) retired as protocol_change (not withdrawn by its source) stays held ({_mode})",
             lambda r: r["submission"] != "ready")(lambda m=_mode, s=_s4: build173b(m, s, reason4="protocol_change"))
        case("A-173", f"control: config B: S4 ({_s4}) retired as duplicate_registration stays held ({_mode})", lambda r: r["submission"] != "ready")(
            lambda m=_mode, s=_s4: build173b(m, s, reason4="duplicate_registration"))


# ---------------------------------------------------------------- A-174: records of other measurement conditions: the relation of observations presumes one condition
def build174(mode, stated="none", state="known", e3_run="RUN-3", e2_setting="A", selection="none", order="23", v2="50.0", v3="50.1", e3_seed=1, retire=(), by="P-author",
             reason="protocol_change"):
    """Accuracy, n_eval 1000. E1 (bound) RUN-1 seed 1 rounded 50 nearest_even, setting A. E2 RUN-2 seed 1 exact `v2`, setting `e2_setting`. E3 run `e3_run` seed
    `e3_seed` exact `v3`, setting `state` (known = B, unknown, not_applicable, same = A). With e3_run RUN-2 and seed 1 the run, seed and protocol of E3 are those of E2:
    the relation of the two observations says `same`, although their settings differ. stated: none (the sentence states no condition), same (it states setting A).
    selection: none, preselected_run. order 23 / 32: the order of E2, E3. retire: the records retired by `by` for `reason`."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run(None, 1, "RUN-1"), run_id="RUN-1", seed=1, value="50", value_object=ROUND("50"), n_eval=1000, setting="A")
    e3_setting = {"known": "B", "unknown": "unknown", "not_applicable": "not_applicable", "same": "A"}[state]
    specs = {"E2": ("RUN-2", 1, v2, e2_setting), "E3": (e3_run, e3_seed, v3, e3_setting)}
    for eid in ("E2", "E3") if order == "23" else ("E3", "E2"):
        rid, seed, v, st = specs[eid]
        second(c, eid, "F" + eid[1], cite=False, run_id=rid, seed=seed, run=run(None, seed, rid), value=v, value_object=EXACT(v), n_eval=1000, setting=st)
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"] if order == "23" else ["E1", "S1", "E3", "E2"]
    extra = dict(selection=selection)
    if stated == "same":
        extra["qualifiers"] = {"setting": "A"}
    say(c, "50", 0, **extra)
    c.refresh_deps()
    for i, e in enumerate(retire):
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=reason, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def build174b(mode, e3_setting="B", v2="49.9", v3="50.1"):
    """Scope of the pair check of two records of other conditions (A-154, kept by A-174): E1 (bound) RUN-1 seed 1 rounded 50, setting A; E4 RUN-4 seed 4 exact 80,
    setting A (a distinct run that cannot agree with E1: the set that must agree has no common value on its own); E2 RUN-2 seed 2 exact `v2`, setting B; E3 RUN-3
    seed 3 exact `v3`, setting `e3_setting` (B or C). E2 and E3 are distinct runs whose values cannot be one value, each meets the bound value."""
    c = Case(mode)
    c.reset_fact(run=run(None, 1, "RUN-1"), run_id="RUN-1", seed=1, value="50", value_object=ROUND("50"), n_eval=1000, setting="A")
    for eid, rid, seed, v, st in (("E4", "RUN-4", 4, "80", "A"), ("E2", "RUN-2", 2, v2, "B"), ("E3", "RUN-3", 3, v3, e3_setting)):
        second(c, eid, "F" + eid[1], cite=False, run_id=rid, seed=seed, run=run(None, seed, rid), value=v, value_object=EXACT(v), n_eval=1000, setting=st)
    c.claim()["cites"] = ["E1", "S1", "E4", "E2", "E3"]
    say(c, "50", 0)
    c.refresh_deps()
    return c.standard_approvals().finish()


_unrev174 = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" in r["reason_codes"]
for _mode in MODES:
    for _sel in ("none", "preselected_run"):
        for _order in ("23", "32"):
            for _stated, _state in (("none", "unknown"), ("none", "not_applicable"), ("none", "known"), ("same", "unknown"), ("same", "not_applicable")):
                for _run in ("RUN-3", "RUN-2"):
                    case("A-174", f"E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 ({_run} seed 1) setting={_state}, stated={_stated}, "
                         f"selection {_sel}, order {_order} ({_mode})", _unrev174)(
                        lambda m=_mode, st=_stated, s=_state, r=_run, se=_sel, o=_order: build174(m, st, s, r, selection=se, order=o))
            for _state in ("known", "unknown", "not_applicable"):
                case("A-174", f"E1 50 rounded setting A bound, E2 50.0 setting C, E3 50.1 setting={_state}, no condition stated, selection {_sel}, order {_order} ({_mode})",
                     _unrev174)(lambda m=_mode, s=_state, se=_sel, o=_order: build174(m, "none", s, e2_setting="C", selection=se, order=o))
    # normal controls: no conflict between the records, the sentence names the condition, a distinct run as before
    for _stated, _state in (("none", "unknown"), ("none", "not_applicable"), ("none", "known"), ("same", "unknown"), ("same", "not_applicable")):
        for _run in ("RUN-3", "RUN-2"):
            case("A-174", f"control: E3 also 50.0 ({_run} seed 1), setting={_state}, stated={_stated} is ready ({_mode})", "ready")(
                lambda m=_mode, st=_stated, s=_state, r=_run: build174(m, st, s, r, v3="50.0"))
    for _run in ("RUN-3", "RUN-2"):
        case("A-174", f"control: the sentence names setting A, E3 ({_run} seed 1) setting=B known is out of the competition is ready ({_mode})", "ready")(
            lambda m=_mode, r=_run: build174(m, "same", "known", r))
        case("A-174", f"control: E3 ({_run} seed 1) in the same setting A as E2 (the ordinary selection check) 50.1 is not an unreviewed condition ({_mode})",
             lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" not in r["reason_codes"])(
            lambda m=_mode, r=_run: build174(m, "none", "same", r))
    case("A-174", f"control: E2 setting C, E3 setting B 50.0 (no conflict between them) is ready ({_mode})", "ready")(lambda m=_mode: build174(m, "none", "known", e2_setting="C", v3="50.0"))
    case("A-174", f"control: the sentence names setting A, E2 setting C and E3 setting B are out of the competition is ready ({_mode})", "ready")(
        lambda m=_mode: build174(m, "same", "known", e2_setting="C"))
    for _by in ("P-author", "P-rev"):
        for _order in ("23", "32"):
            case("A-174", f"E3 (RUN-2 seed 1, setting B) retired as protocol_change by {_by} still constrains, order {_order} ({_mode})", _unrev174)(
                lambda m=_mode, b=_by, o=_order: build174(m, "none", "known", "RUN-2", order=o, retire=("E3",), by=b))
    for _e3 in ("B", "C"):
        case("A-174", f"E2 49.9 setting B and E3 50.1 setting {_e3} (distinct runs that cannot be one value), E4 80 of the condition of E1 (the set cannot agree on its own): still unreviewed ({_mode})",
             _unrev174)(lambda m=_mode, e=_e3: build174b(m, e))
    case("A-174", f"control: E3 (RUN-2 seed 1, setting B) retired as duplicate_registration of E2 by P-rev (the same observation as E2 only in name) still constrains ({_mode})",
         _unrev174)(lambda m=_mode: build174(m, "none", "known", "RUN-2", retire=("E3",), by="P-rev", reason="duplicate_registration"))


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
