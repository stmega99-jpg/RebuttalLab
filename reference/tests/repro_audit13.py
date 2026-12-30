"""The counterexamples of the twelfth independent audit (A-165 ..), built with the fixtures API of the audited commit (6962e0e) so that the same
file runs against it and the corrected tree: `python -B -m tests.repro_audit13`. Same conventions as tests.repro_audit12. Each stage of the round
appends its section."""
import json

from refeval import element_digest, evaluate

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


# ---------------------------------------------------------------- A-166: a retired same-observation S record still constrains the citation and its primary
def build166(mode, config="A", side="S1", retire=("S3",), reason="duplicate_registration", by="P-rev", order="12", n3=5000, n2=2500, p_value="74.845",
             s1_value="74.84", s3_rule="nearest_unspecified", reg="late", s4=False, corrected=False):
    """A secondary citation S1/FS1 (74.84, rounded nearest_even, no item count, checked, agrees) names its primary S2/FP1 (primary_text of STUDY-0,
    cited and registered). config A: both 74.84 percent, FP1 n_eval `n2`; S3/FS3 is another record of the SAME observation as `side` (S1: the
    citation's study, or S2: the primary's), n_eval `n3`, retired as `reason` by `by`. config B: FP1 is exact `p_value` (74.845 or 74.835), S3/FS3
    is 74.84 `s3_rule` of the citation's observation. retire: the S records retired (S3, and S4 = a second same-observation record with n_eval
    `n3` in config A). corrected: S3 is formally corrected (data_entry_error) to S5, a record of the observation with the right count (n2) or rule
    (nearest_even), instead of retired. order 12 / 21: the order of the resolution records. reg early / late: S3 registered before / after S2. s4: a second record."""
    from .controls_p1b1 import s_fact as _s_fact

    def s_fact(fid, vo=None, **over):
        fact = _s_fact(fid, value="74.84", **over)
        if vo is not None:
            fact["value"] = vo
        return fact
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    src0 = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text", group_id=None, k=None,
                cited_primary=None)
    primary = s_fact("FP1", source_kind="primary_text",
                     source=dict(src0), **(dict(n_eval=n2) if config == "A" else dict(vo=EXACT(p_value))))
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"), value=s1_value)
    c.claim()["cites"].append("S2")
    on_primary = side == "S2"
    extra = ["S3"] + (["S4"] if s4 else [])
    for eid in extra:
        if side == "S2e":
            over = dict(n_eval=n3) if config == "A" else dict(vo=ROUND("74.84", s3_rule))
            c.el("S2")["content"]["facts"].append(s_fact("F" + eid, source_kind="secondary_citation", **over))
            c.el("S2")["content_digest"] = element_digest("S", c.el("S2")["content"])
            c.reg_log = {}
            c.log_register()
            continue
        if config == "A":
            over = dict(n_eval=n3)
        else:
            over = dict(vo=ROUND("74.84", s3_rule))
        if on_primary:
            fact = s_fact("F" + eid, source_kind="primary_text", source=dict(src0), **over)
        else:
            fact = s_fact("F" + eid, source_kind="secondary_citation", **over)
        c.add(eid, "S", dict(title="Another record", facts=[fact]))
    if corrected:
        over = dict(n_eval=n2) if config == "A" else dict(vo=ROUND("74.84", "nearest_even"))
        c.add("S5", "S", dict(title="The corrected record", facts=[s_fact("FS5", source_kind="secondary_citation", **over)]))
        resolve(c, "RES-1", "corrected", entry_of(c, "S2" if side == "S2e" else "S3", "FS3"), corrected_row=entry_of(c, "S5", "FS5"), reason="data_entry_error", by=by)
        retire = ()
    seq = list(retire if order == "12" else reversed(retire))
    for i, e in enumerate(seq):
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, "S2" if side == "S2e" else e, "F" + e), reason=reason, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def _rows166(m):
    return m


_mism166 = lambda r: r["submission"] != "ready" and bool({"numeric_source_record_mismatch", "numeric_rounding_boundary", "numeric_fact_contradiction"} & set(r["reason_codes"]))
_sides = (("A", "S1"), ("A", "S2"), ("A", "S2e"), ("B", "S1"), ("B", "S2e"))
for _mode in MODES:
    for _cfg, _side in _sides:
        for _pv in (("74.845", "74.835") if _cfg == "B" else ("74.84",)):
            for _by in ("P-author", "P-rev"):
                for _order in ("12", "21"):
                    for _reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed"):
                        case("A-166", f"config {_cfg}{'/' + _pv if _cfg == 'B' else ''}, S3 on {_side}, retired as {_reason} by {_by}, order {_order} ({_mode})", _mism166)(
                            lambda m=_mode, c=_cfg, s=_side, p=_pv, b=_by, o=_order, r=_reason: build166(m, c, s, ("S3",), r, b, o, p_value=p))
                    if _cfg == "A":
                        case("A-166", f"config A, S3 and S4 on {_side} both retired by {_by}, order {_order} ({_mode})", _mism166)(
                            lambda m=_mode, s=_side, b=_by, o=_order: build166(m, "A", s, ("S3", "S4"), "duplicate_registration", b, o, s4=True))
        case("A-166", f"config {_cfg}, S3 on {_side}, not retired stays as before ({_mode})", _mism166)(
            lambda m=_mode, c=_cfg, s=_side: build166(m, c, s, ()))
        # normal controls
        case("A-166", f"control: config {_cfg}, S3 on {_side} retired as withdrawn_by_source is ready ({_mode})", "ready")(
            lambda m=_mode, c=_cfg, s=_side: build166(m, c, s, ("S3",), "withdrawn_by_source"))
    for _side in ("S1", "S2", "S2e"):
        for _reason in ("duplicate_registration", "data_entry_error"):
            case("A-166", f"control: config A, S3 on {_side} with the same n_eval 2500 retired as {_reason} is ready ({_mode})", "ready")(
                lambda m=_mode, s=_side, r=_reason: build166(m, "A", s, ("S3",), r, n3=2500))
    for _cfg in ("A", "B"):
        for _by in ("P-author", "P-rev"):
            case("A-166", f"control: config {_cfg}, S3 formally corrected to S5 by {_by} is ready ({_mode})", "ready")(
                lambda m=_mode, c=_cfg, b=_by: build166(m, c, "S1", ("S3",), by=b, corrected=True))
    case("A-166", f"control: config B, S3 nearest_even retired is ready ({_mode})", "ready")(
        lambda m=_mode: build166(m, "B", "S1", ("S3",), s3_rule="nearest_even"))
    case("A-166", f"control: config B, interior exact primary 74.84 (internal 74.840) retired S3 is ready ({_mode})", "ready")(
        lambda m=_mode: build166(m, "B", "S1", ("S3",), p_value="74.840"))

# ---------------------------------------------------------------- A-167: records of unknown identity next to a conflict with a record of another condition
ITEMS167 = ("dataset_version", "setting", "population_id", "time_id")


def build167(mode, differ="setting", stated="same", state="unknown", v2="50.0", v3="50.1", e2_seed=1, selection="none", order="23", e3_seed=3, retire=(),
             by="P-author", reason="protocol_change", rule1="nearest_even", e2_rule="exact", group=False):
    """Accuracy, n_eval 1000. E1 (bound) RUN-1 seed 1 rounded 50 (`rule1`), the condition `differ` = COND-A. E2: RUN-2 seed `e2_seed` (1: identity to E1 unknown;
    2: another run), exact `v2` (rounded 50 when e2_rule is rounded), `differ` = COND-A. E3: RUN-3 seed `e3_seed`, exact `v3`, `differ` = `state`
    (unknown, not_applicable, known = COND-B). stated: same (the sentence states `differ` = COND-A), none (no condition is stated), other (it states another item,
    which all three records carry as COND-A). selection: the slot (none, preselected_run). order 23 / 32: the order of the records E2, E3. retire: the records retired by
    `by` for `reason`. group: E1 and E2 form the disclosed run group (best_of_runs, k=2) and E3 is outside it."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    other = next(i for i in ITEMS167 if i != differ)
    base = {differ: "COND-A"}
    if stated == "other":
        base[other] = "COND-A"
    grp = "G" if group else None
    c.reset_fact(run=run(grp, 1, "RUN-1"), run_id="RUN-1", seed=1, value="50", value_object=ROUND("50", rule1), n_eval=1000, **base)
    specs = {"E2": (2, e2_seed, v2, EXACT(v2) if e2_rule == "exact" else ROUND(v2, e2_rule), dict(base), grp),
             "E3": (3, e3_seed, v3, EXACT(v3), dict(base, **{differ: {"unknown": "unknown", "not_applicable": "not_applicable", "known": "COND-B", "same": "COND-A"}[state]}), None)}
    for eid in ("E2", "E3") if order == "23" else ("E3", "E2"):
        n, seed, v, vo, conds, g = specs[eid]
        second(c, eid, "F" + eid[1], cite=False, run_id=f"RUN-{n}", seed=seed, run=run(g, seed, f"RUN-{n}"), value=v, value_object=vo, n_eval=1000, **conds)
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"] if order == "23" else ["E1", "S1", "E3", "E2"]
    extra = dict(selection="best_of_runs", k=2) if group else dict(selection=selection)
    if stated == "same":
        extra["qualifiers"] = {differ: "COND-A"}
    elif stated == "other":
        extra["qualifiers"] = {other: "COND-A"}
    say(c, "50", 0, **extra)
    c.refresh_deps()
    for i, e in enumerate(retire):
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=reason, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


_unrev167 = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" in r["reason_codes"]
for _mode in MODES:
    for _d in ITEMS167:
        for _state in ("unknown", "not_applicable"):
            for _stated in ("same", "none", "other"):
                for _v3 in ("50.1", "49.9"):
                    for _order in ("23", "32"):
                        for _sel in ("none", "preselected_run"):
                            case("A-167", f"E1 50 rounded, E2 50.0 (seed 1: identity unknown), E3 {_v3} {_d}={_state}, stated={_stated}, order {_order}, selection {_sel} ({_mode})",
                                 _unrev167)(
                                lambda m=_mode, d=_d, st=_state, sd=_stated, v=_v3, o=_order, s=_sel: build167(m, d, sd, st, v3=v, order=o, selection=s))
                case("A-167", f"E1 50 rounded, E2 50.0 (seed 1), E3 50.1 {_d}={_state}, stated={_stated}, E2 rounded 50 nearest_even is no conflict ({_mode})", "ready")(
                    lambda m=_mode, d=_d, st=_state, sd=_stated: build167(m, d, sd, st, v2="50", e2_rule="nearest_even"))
                case("A-167", f"control: E3 also 50.0, {_d}={_state}, stated={_stated} ({_mode})", "ready")(
                    lambda m=_mode, d=_d, st=_state, sd=_stated: build167(m, d, sd, st, v3="50.0"))
        # identity known: the pair is a conflict already before the fix
        case("A-167", f"E2 seed 2 (another run), E3 50.1 {_d}=unknown: held as before ({_mode})", _unrev167)(
            lambda m=_mode, d=_d: build167(m, d, "same", "unknown", e2_seed=2))
        # the stated condition and E3 a known other condition B
        case("A-167", f"control: stated {_d}=A, E3 {_d}=B (a known other condition) is ready ({_mode})", "ready")(
            lambda m=_mode, d=_d: build167(m, d, "same", "known"))
        case("A-167", f"E3 {_d}=B known but the sentence states no condition: unreviewed ({_mode})", _unrev167)(
            lambda m=_mode, d=_d: build167(m, d, "none", "known"))
        case("A-167", f"control: E3 {_d}=A as E2 (the same condition) 50.1 against E2 50.0 is the ordinary check ({_mode})",
             lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" not in r["reason_codes"])(
            lambda m=_mode, d=_d: build167(m, d, "same", "same"))
        # exclusion within a disclosed group
        case("A-167", f"control: E1 and E2 (49.0) a disclosed run group of 2 (seed 2), E3 outside {_d}=unknown 50.1 compatible with E1 ({_mode})", "ready")(
            lambda m=_mode, d=_d: build167(m, d, "same", "unknown", v2="49.0", e2_seed=2, group=True))
        # retirements and recorders
        for _by in ("P-author", "P-rev"):
            for _ord in ("23", "32"):
                case("A-167", f"E3 retired as protocol_change by {_by} still constrains, {_d}=unknown, order {_ord} ({_mode})", _unrev167)(
                    lambda m=_mode, d=_d, b=_by, o=_ord: build167(m, d, "same", "unknown", order=o, retire=("E3",), by=b))
                case("A-167", f"E2 and E3 both retired as data_entry_error by {_by} (not confirmed duplicates: they stay in A), {_d}=unknown, order {_ord} ({_mode})", _unrev167)(
                    lambda m=_mode, d=_d, b=_by, o=_ord: build167(m, d, "same", "unknown", order=o, retire=("E2", "E3"), by=b, reason="data_entry_error"))
        case("A-167", f"E2 retired as relevance_changed stays in A, E3 50.1 {_d}=unknown ({_mode})", _unrev167)(
            lambda m=_mode, d=_d: build167(m, d, "same", "unknown", retire=("E2",), reason="relevance_changed"))


def build167_group(mode, differ="setting", k=2, v3="50.1"):
    """The runs of a disclosed group are the selection: E1 (bound, 50 rounded), E2 (exact 50.0, seed 1, identity to E1 unknown) and E4 (exact 49.0, another run) are
    the group G of `k` runs, E3 (exact `v3`, `differ` unknown) is outside it. The group is not settled (unknown identity: undisclosed), but the conflict of E2 with E3
    is the selection of the group, no unreviewed condition."""
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="50", value_object=ROUND("50"), n_eval=1000, **{differ: "COND-A"})
    for eid, n, seed, v, g, st in (("E2", 2, 1, "50.0", "G", "COND-A"), ("E4", 4, 4, "49.0", "G", "COND-A"), ("E3", 3, 3, v3, None, "unknown")):
        second(c, eid, "F" + eid[1], cite=False, run_id=f"RUN-{n}", seed=seed, run=run(g, seed, f"RUN-{n}"), value=v, value_object=EXACT(v), n_eval=1000, **{differ: st})
    c.claim()["cites"] = ["E1", "S1", "E2", "E3", "E4"]
    say(c, "50", 0, selection="best_of_runs", k=k, qualifiers={differ: "COND-A"})
    c.refresh_deps()
    return c.standard_approvals().finish()


_group167 = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" not in r["reason_codes"]
for _mode in MODES:
    for _d in ITEMS167:
        for _k in (2, 3):
            case("A-167", f"control: group G of {_k} runs with E2 of unknown identity, E3 outside {_d}=unknown 50.1: the group is the selection, no unreviewed condition ({_mode})", _group167)(
                lambda m=_mode, d=_d, k=_k: build167_group(m, d, k))


# ---------------------------------------------------------------- A-168: the diagnostic texts
def _details168(r, code, key=None):
    return [x["detail"] for x in r["reasons"] if x["code"] == code and (key is None or x["refs"].get(key))]


_STATES168 = ("unknown", "not_applicable")
_SAYS168 = "which the sentence states but this record does not confirm"
_hold168 = lambda r: r["submission"] == "draft_only" and r["reason_codes"] == ["numeric_condition_unreviewed"]


def _stated_only168(r):
    d = _details168(r, "numeric_condition_unreviewed")
    return _hold168(r) and len(d) == 1 and _SAYS168 in d[0] and "does not show" not in d[0]


def _shown_only168(r):
    d = _details168(r, "numeric_condition_unreviewed")
    return _hold168(r) and len(d) == 1 and "which the sentence does not show" in d[0] and _SAYS168 not in d[0]


def _both168(r):
    d = _details168(r, "numeric_condition_unreviewed")
    return _hold168(r) and len(d) == 1 and "which the sentence does not show" in d[0] and _SAYS168 in d[0]


def _pair168(r):
    d = _details168(r, "numeric_condition_unreviewed")
    return _hold168(r) and d and all(_SAYS168 in x for x in d)


for _mode in MODES:
    for _item in ("dataset_version", "setting", "population_id", "time_id"):
        _hid = next(i for i in ("time_id", "setting") if i != _item)
        for _state in _STATES168:
            case("A-168", f"the sentence states {_item}=A, E2 has {_item}={_state} and the same unshown condition: the text says the record does not confirm it, not 'does not show' ({_mode})",
                 _stated_only168)(lambda m=_mode, i=_item, h=_hid, st=_state: _b163(m, i, h, st, "same"))
            case("A-168", f"the sentence states {_item}=A, E2 has {_item}={_state} and another unshown condition: the text names both ({_mode})", _both168)(
                lambda m=_mode, i=_item, h=_hid, st=_state: _b163(m, i, h, st, "other"))
            case("A-168", f"the sentence states {_item}=A, E2 and E3 conflicting pair with {_item}={_state}: the text says the record does not confirm it ({_mode})", _pair168)(
                lambda m=_mode, i=_item, h=_hid, st=_state: _pair163(m, i, h, st))
        case("A-168", f"the sentence states {_item}=A, E2 has the same {_item}=A and another unshown condition: the text says 'does not show' only ({_mode})", _shown_only168)(
            lambda m=_mode, i=_item, h=_hid: _b163(m, i, h, "same", "other"))
        case("A-168", f"control: the sentence states {_item}=A, E2 has {_item}=B (a known other condition) is ready ({_mode})", "ready")(
            lambda m=_mode, i=_item, h=_hid: _b163(m, i, h, "known", "other"))
        case("A-168", f"control: E2 also 50.0 with {_item}=unknown is ready ({_mode})", "ready")(
            lambda m=_mode, i=_item, h=_hid: _b163(m, i, h, "unknown", "same", v2="50.0"))


def _b163(m, stated, hidden, state, hid, v2="80.0"):
    from .repro_audit12 import build163
    return build163(m, stated, hidden, state, hid, v2=v2)


def _pair163(m, stated, hidden, state):
    from .repro_audit12 import build163_pair
    return build163_pair(m, stated, hidden, state, state)


# the hold of a vanished retired record: the text is kind-neutral and keeps the literature guidance
_VANISHED168 = ("restore the original record, whatever its kind", "under the same ID in a later version", "keep the original literature record", "approved again",
                "never inferred")


def _vanished168(r):
    d = _details168(r, "numeric_selection_undisclosed", "retired_absent")
    return r["submission"] == "draft_only" and len(d) == 1 and all(x in d[0] for x in _VANISHED168)


for _mode in MODES:
    for _sel in ("only_result", "none"):
        for _by in ("P-author", "P-rev"):
            for _kind in ("S", "E"):
                case("A-168", f"vanished retired record (now a {_kind} element), selection {_sel}, retired by {_by}: the restore guidance is kind-neutral and keeps the literature guidance ({_mode})",
                     _vanished168)(lambda m=_mode, s=_sel, b=_by, k=_kind: _b156(m, s, b, k))


def _b156(m, sel, by, kind="S"):
    from .repro_audit11 import build156
    return build156(m, sel, by, kind2=kind)


# ---------------------------------------------------------------- A-169b: the n_eval comparison of a retirement uses the items of the retirement candidates taken together
def build169(mode, metric="f1", retire=("E2", "E4"), reason3="protocol_change", by="P-author", order="12", n3=2000, seed5=1, v2="50", e2_rule="nearest_even",
             preselected=False):
    """F1 (`metric`, per_class, class cat), selection none, group G. E1/F1 RUN-1 seed 1 exact 50.1 without n_eval (the bound record), E2/F2 RUN-1 seed 1
    `v2` under `e2_rule` without n_eval, E3/F3 RUN-3 seed 3 exact 50.1 with n_eval `n3`, E4/F4 RUN-1 seed 1 exact 50.1 with n_eval 1000, E5/F5 RUN-5 (seed
    `seed5`) exact 50.1 without n_eval. precision / recall carry the counts 501/1000 on every record but E2. retire: E2 and E4 as duplicate_registration, E3
    as `reason3` when it is in the list. order 12 / 21: the order of the resolution records. preselected: the claim is preselected_run instead of none."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    from .fixtures import SLOTS
    c = Case(mode)
    over = dict(metric=metric, metric_variant="per_class", class_name="cat")
    cnt = dict(numerator=501, denominator=1000) if metric in ("precision", "recall") else None
    r1 = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, **over)
    c.reset_fact(value="50.1", value_object=EXACT("50.1"), observed_counts=cnt, n_eval=None, **r1)
    second(c, "E2", "F2", cite=False, value=v2, value_object=ROUND(v2, e2_rule) if e2_rule else EXACT(v2), n_eval=None,
           observed_counts=cnt if v2 == "50.1" else None, **r1)
    second(c, "E3", "F3", cite=False, run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="50.1", value_object=EXACT("50.1"), n_eval=n3, observed_counts=cnt, **over)
    second(c, "E4", "F4", cite=False, value="50.1", value_object=EXACT("50.1"), n_eval=1000, observed_counts=cnt, **r1)
    second(c, "E5", "F5", cite=False, run_id="RUN-5", seed=seed5, run=run("G", seed5, "RUN-5"), value="50.1", value_object=EXACT("50.1"), n_eval=None,
           observed_counts=cnt, **over)
    if metric != "accuracy":
        c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
        c.refresh_deps()
        c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    say(c, "50.1", 1, **({"selection": "preselected_run"} if preselected else {}))
    for i, e in enumerate(retire if order == "12" else tuple(reversed(retire))):
        why = reason3 if e == "E3" else "duplicate_registration"
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=why, by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


def _held169(r):
    return r["submission"] != "ready" and "numeric_competing_candidate" in r["reason_codes"]


for _mode in MODES:
    for _metric in ("f1", "precision", "recall"):
        for _by in ("P-author", "P-rev"):
            for _order in ("12", "21"):
                for _retire, _lab in ((("E2", "E4"), "E3 live"), (("E2", "E3", "E4"), "E3 retired (protocol_change)")):
                    case("A-169", f"{_metric}: E2 (50) and E4 (n_eval 1000) retired by {_by}, order {_order}, {_lab} ({_mode})", _held169)(
                        lambda m=_mode, me=_metric, b=_by, o=_order, r=_retire: build169(m, me, r, by=b, order=o))
        case("A-169", f"{_metric}: E2 and E4 retired, preselected_run ({_mode})", _held169)(lambda m=_mode, me=_metric: build169(m, me, preselected=True))
        case("A-169", f"control: {_metric}: E3 also n_eval 1000, E2 and E4 retired is ready ({_mode})", "ready")(
            lambda m=_mode, me=_metric: build169(m, me, n3=1000))
        case("A-169", f"control: {_metric}: E5 is a run of seed 5, E2 and E4 retired is ready ({_mode})", "ready")(
            lambda m=_mode, me=_metric: build169(m, me, seed5=5))
        case("A-169", f"control: {_metric}: E2 is exactly 50.1 too, E2 and E4 retired is ready ({_mode})", "ready")(
            lambda m=_mode, me=_metric: build169(m, me, v2="50.1", e2_rule=None))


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
