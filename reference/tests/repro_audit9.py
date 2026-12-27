"""The counterexamples of the eighth independent audit (A-142 .. A-149), built with the fixtures API of the audited commit (032f9f0) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit9`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result; established = it says otherwise. Inputs refused as invalid are `rejected`, builder failures
`builder_error`: neither is counted as a counterexample or as a fix. Every finding has normal controls that must stay as they are, and every case
is built in both modes. Each stage of the round appends its section."""
import json

from refeval import evaluate
from refeval.render import render

from .fixtures import Case, base_fact
from refeval.canon import element_digest

CASES = []
EXACT = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
ROUND = lambda v, rule="nearest_even": dict(original_string=v, scale="percent", exactness="rounded", rounding=rule)
MODES = ("self_confirmed", "independent")


def _ctl(name):
    from . import controls_p1b1
    return getattr(controls_p1b1, name)


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role="single_run", group_id=group, k=None)


def agg_run(group, k, rid="RUN-G", seed=None):
    return dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="aggregate", group_id=group, k=k)


def say(c, value, places, **slot_extra):
    claim = c.claim()
    slots = dict(claim["rendering"]["slots"], value=dict(decimal=value, places=places, display_unit="percent"), **slot_extra)
    claim["rendering"]["slots"] = slots
    text = render(claim["rendering"]["template_id"], slots)
    claim["rendering"]["text"] = text
    c.set_content("C1", dict(text=text))
    c.set_content("D1", Case.doc_content(text))
    c.refresh_deps()


def second(c, eid, fid, cite=True, **over):
    c.add(eid, "E", dict(facts=[base_fact(fid, **over)]))
    if cite:
        c.claim()["cites"].append(eid)


def blocked_with(*codes):
    return lambda r: r["submission"] == "blocked" and set(codes) <= set(r["reason_codes"])


def not_ready(r):
    return r["submission"] != "ready"


# ---------------------------------------------------------------- A-146: a retirement must not remove a competing run
REASONS = ("duplicate_registration", "withdrawn_by_source", "protocol_change", "relevance_changed", "data_entry_error")


def retire_case(mode, selection, reason, by, f2="distinct", at=400, retire="F2"):
    """E1/F1 RUN-1 seed 1 accuracy 74.84 % (bound), group G, protocol PROT-1. E2/F2 retired with `reason`, recorded by `by`:
    distinct = RUN-2 seed 2, 90.00; same = RUN-1 seed 1, 74.84 (a true duplicate); conflicting = RUN-1 seed 1, 61.00 (one observation, two values).
    selection: only_result, none, preselected_run, best_of_runs (k=2 after the retirement, F3 RUN-3 60.00 registered), group_statistic."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    if selection == "group_statistic":
        c.reset_fact(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value="75.0", value_object=EXACT("75.0"), n_eval=1000)
        for i, v in enumerate(("70.0", "80.0")):
            second(c, f"E{i + 3}", f"F{i + 3}", cite=False, run_id=f"RUN-{i + 3}", seed=i + 3, run=run("G", i + 3, f"RUN-{i + 3}"), value=v,
                   value_object=EXACT(v), n_eval=1000)
        second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="90.0", value_object=EXACT("90.0"), n_eval=1000)
        say(c, "75.0", 1, aggregation="mean", selection="group_statistic", k=2)
    else:
        c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=EXACT("74.84"))
        spec = dict(distinct=("RUN-2", 2, "90.00"), same=("RUN-1", 1, "74.84"), conflicting=("RUN-1", 1, "61.00"))[f2]
        second(c, "E2", "F2", run_id=spec[0], seed=spec[1], run=run("G", spec[1], spec[0]), value=spec[2], value_object=EXACT(spec[2]))
        extra = {}
        if selection == "best_of_runs":
            second(c, "E3", "F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="60.00", value_object=EXACT("60.00"))
            extra = dict(selection="best_of_runs", k=2)
        elif selection != "none":
            extra = dict(selection=selection)
        say(c, "74.84", 2, **extra)
    resolve(c, "RES-1", "retired", entry_of(c, "E1" if retire == "F1" else "E2", retire), reason=reason, by=by, at=at)
    return c.standard_approvals().finish()


for _mode in MODES:
    for _sel in ("only_result", "none", "preselected_run", "best_of_runs", "group_statistic"):
        for _by in ("P-author", "P-rev"):
            for _reason in REASONS:
                # a retirement of ANOTHER run is not accepted: the run still competes (not ready, never ready as before)
                case("A-146", f"{_sel}: another run retired as {_reason} by {_by} ({_mode})", not_ready)(
                    lambda m=_mode, s=_sel, r=_reason, b=_by: retire_case(m, s, r, b))
    for _by in ("P-author", "P-rev"):
        case("A-146", f"only_result: another run (RUN-2 seed 2) retired as duplicate_registration by {_by} is blocked as a conflict ({_mode})",
             blocked_with("numeric_selection_conflict"))(lambda m=_mode, b=_by: retire_case(m, "only_result", "duplicate_registration", b))
        case("A-146", f"only_result: the distinct run retired as duplicate_registration is reported as an invalid resolution ({_mode})",
             blocked_with("evidence_resolution_invalid"))(lambda m=_mode, b=_by: retire_case(m, "only_result", "duplicate_registration", b))
        # normal controls: a true duplicate (the same run id, seed, protocol, conditions and value) retired with any recorder
        case("A-146", f"control: a true duplicate retired as duplicate_registration by {_by}, only_result ({_mode})", "ready")(
            lambda m=_mode, b=_by: retire_case(m, "only_result", "duplicate_registration", b, f2="same"))
    case("A-146", f"control: a true duplicate retired as data_entry_error, none ({_mode})", "ready")(
        lambda m=_mode: retire_case(m, "none", "data_entry_error", "P-rev", f2="same"))
    # second ruling: the same observation with a value that cannot be the live record's is no duplicate: it stays and the contradiction is reported
    case("A-146", f"one observation recorded twice with two values, one retired as duplicate_registration is blocked as a contradiction ({_mode})",
         blocked_with("numeric_fact_contradiction"))(
        lambda m=_mode: retire_case(m, "only_result", "duplicate_registration", "P-rev", f2="conflicting"))
    case("A-146", f"control: a retirement recorded at 600, after the approvals at 500, still reports approval_predates_record ({_mode})",
         lambda r: r["submission"] == "draft_only" and "approval_predates_record" in r["reason_codes"])(
        lambda m=_mode: retire_case(m, "only_result", "duplicate_registration", "P-rev", f2="same", at=600))
    case("A-146", f"control: the bound fact itself retired stays blocked ({_mode})", blocked_with("numeric_source_retired"))(
        lambda m=_mode: retire_case(m, "only_result", "withdrawn_by_source", "P-rev", f2="distinct", retire="F1"))


# ---------------------------------------------------------------- A-142: a conflict between two other observations is not hidden by a bound one of unknown identity
def build142(mode, bound=1, selection="none", n1=310000, seeds=(None, 2, 3), ns=(None, 155, 10000), cite="all", reverse=False, extra=(),
             protocols=("PROT-1", "PROT-1", "PROT-1"), run_ids=("RUN-1", "RUN-2", "RUN-3"), groups=("G", "G", "G"), k=None):
    """E1, E2, E3 (printed 74.84 %, rounded nearest_even, no counts), ns = their n_eval (E1: n1), `seeds` their seeds (None = unknown),
    all in group G of protocol PROT-1 unless said. `extra` = more (n_eval, seed) records E4... of the same printed value. `bound` = the
    observation (1-based) the claim binds; cite: all, bound (only the bound element)."""
    c = Case(mode)
    rows = [(n1 if i == 0 else ns[i], seeds[i], run_ids[i], protocols[i], groups[i]) for i in range(3)]
    rows += [(x[0], x[1], f"RUN-{i + 4}", "PROT-1", "G") for i, x in enumerate(extra)]
    for i, (n, sd, rid, prot, grp) in enumerate(rows):
        over = dict(run_id=rid, seed=sd, run=run(grp, sd, rid, prot), n_eval=n)
        if i >= 3 and len(extra[i - 3]) > 2:
            over.update(value=extra[i - 3][2], value_object=ROUND(extra[i - 3][2]))
        if i == 0:
            c.reset_fact(**over)
        else:
            second(c, f"E{i + 1}", f"F{i + 1}", cite=False, **over)
    cl = c.claim()
    cl["cites"] = ["E1", "S1"] if cite == "all" else [f"E{bound}", "S1"]
    if cite == "all":
        cl["cites"] += [f"E{i + 2}" for i in range(len(rows) - 1)]
    c.bind("CL1", f"E{bound}", f"F{bound}")
    extra_slots = {} if selection == "none" else dict(selection=selection)
    if selection == "best_of_runs":
        extra_slots["k"] = k or 1
    say(c, "74.84", 2, **extra_slots)
    c.refresh_deps()
    data = c.standard_approvals().finish()
    if reverse:
        data["elements"] = data["elements"][::-1]
    return data


for _mode in MODES:
    for _sel in ("none", "preselected_run"):
        for _n1 in (310000, None):
            case("A-142", f"{_sel}: E1 (seed unknown, n_eval {_n1}) bound, E2 and E3 distinct with other true values ({_mode})", not_ready)(
                lambda m=_mode, s=_sel, n=_n1: build142(m, 1, s, n1=n))
        for _b in (2, 3):
            case("A-142", f"{_sel}: E{_b} bound, the same three records ({_mode})", not_ready)(lambda m=_mode, s=_sel, b=_b: build142(m, b, s))
    case("A-142", f"none: E1 bound, the claim cites only E1 ({_mode})", not_ready)(lambda m=_mode: build142(m, 1, cite="bound"))
    case("A-142", f"none: E1 bound, the elements in the reverse order ({_mode})", not_ready)(lambda m=_mode: build142(m, 1, reverse=True))
    case("A-142", f"none: E1 bound, the claim says nothing about runs and E3 reuses the run id of E2 ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, run_ids=("RUN-1", "RUN-2", "RUN-2")))
    case("A-142", f"none: E1 bound, E3 of another protocol ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, protocols=("PROT-1", "PROT-1", "PROT-2")))
    case("A-142", f"none: E1 bound, E2 of another protocol (E1 is distinct from E2) ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, protocols=("PROT-1", "PROT-2", "PROT-1")))
    # the unknown seed in every position: the bound record is the one of unknown identity
    for _pos in (1, 2, 3):
        _seeds = tuple(None if i + 1 == _pos else i + 1 for i in range(3))
        case("A-142", f"none: the bound record E{_pos} has the unknown seed ({_mode})", not_ready)(
            lambda m=_mode, p=_pos, sd=_seeds: build142(m, p, seeds=sd))
    # 4 and 5 observations, the unknown seed on the bound one and another one unknown too
    case("A-142", f"none: four observations, E1 unknown, E2 and E3 conflict, E4 agrees with E2 ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, extra=((155, 4),)))
    case("A-142", f"none: five observations, E1 unknown, three distinct values ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, extra=((155, 4), (20000, 5))))
    case("A-142", f"none: four observations, E1 and E4 unknown, E2 and E3 conflict ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, extra=((155, None),)))
    # best_of_runs: the conflict is outside the disclosed group
    # (E1 and E2 share a run id of one protocol: unknown to each other; E4 is the second run of the group G, lower than E1)
    case("A-142", f"best_of_runs k=2: E2 and E3 conflict outside the group G of the bound E1 and E4 ({_mode})", not_ready)(
        lambda m=_mode: build142(m, 1, "best_of_runs", seeds=(1, 2, 3), run_ids=("RUN-1", "RUN-1", "RUN-3"), groups=("G", "H", "H"),
                                 extra=((None, 4, "60.00"),), k=2))
    # normal controls
    case("A-142", f"control: E2 and E3 print alike with n_eval 155 (one value), E1 bound ({_mode})", "ready")(
        lambda m=_mode: build142(m, 1, ns=(None, 155, 155)))
    case("A-142", f"control: E2 and E3 with n_eval 155, E1 n_eval None, preselected_run ({_mode})", "ready")(
        lambda m=_mode: build142(m, 1, "preselected_run", n1=None, ns=(None, 155, 155)))
    case("A-142", f"control: E2 and E3 with n_eval 155, E4 n_eval 155 and E5 unknown ({_mode})", "ready")(
        lambda m=_mode: build142(m, 1, ns=(None, 155, 155), extra=((155, 4), (155, None))))
    case("A-142", f"control: best_of_runs k=2, E2 and E3 outside the group G with one value ({_mode})", "ready")(
        lambda m=_mode: build142(m, 1, "best_of_runs", seeds=(1, 2, 3), run_ids=("RUN-1", "RUN-1", "RUN-3"), groups=("G", "H", "H"),
                                 ns=(None, 155, 155), extra=((None, 4, "60.00"),), k=2))
    case("A-142", f"control: best_of_runs k=3 over the group G, the runs of the group differ and are disclosed ({_mode})", "ready")(
        lambda m=_mode: build142(m, 1, "best_of_runs", n1=None, seeds=(1, 2, 3), groups=("G", "H", "H"), ns=(None, 155, 155),
                                 extra=((None, 4, "60.00"), (None, 5, "50.00")), k=3))


# ---------------------------------------------------------------- A-145: a conflict across a hidden condition is not hidden by a coarse bound value
HIDDEN = ("dataset_version", "setting", "population_id", "time_id")


def build145(mode, bound=1, selection="none", e3="50.1", hidden="dataset_version", qualified=False, reverse=False, other_is="other", e2="49.9"):
    """E1 rounded 50 % (nearest_even), E2 exact `e2`, E3 exact `e3`, accuracy, n_eval 1000, one core key, run ids and seeds 1..3. E3 alone has
    the condition `hidden` set to `other_is`; the sentence does not say it (qualified: the sentence names the condition of E1 and E2)."""
    c = Case(mode)
    common = dict(n_eval=1000)
    if qualified:
        common[hidden] = "COND-A"
    c.reset_fact(run=run(None, 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=ROUND("50"), **common)
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=2, run=run(None, 2, "RUN-2"), value_object=EXACT(e2), value=e2, **common)
    third = dict(common, **{hidden: other_is})
    second(c, "E3", "F3", cite=False, run_id="RUN-3", seed=3, run=run(None, 3, "RUN-3"), value_object=EXACT(e3), value=e3, **third)
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"]
    c.bind("CL1", f"E{bound}", f"F{bound}")
    shown = {1: ("50", 0), 2: (e2, 1), 3: (e3, 1)}[bound]
    slots = {} if selection == "none" else dict(selection=selection)
    if qualified:
        slots["qualifiers"] = {hidden: "COND-A"}
    say(c, shown[0], shown[1], **slots)
    c.refresh_deps()
    data = c.standard_approvals().finish()
    if reverse:
        data["elements"] = data["elements"][::-1]
    return data


for _mode in MODES:
    for _hid in HIDDEN:
        for _sel in ("none", "preselected_run"):
            case("A-145", f"{_sel}: E1 (rounded 50 %) bound, E3 differs in {_hid} ({_mode})", not_ready)(
                lambda m=_mode, s=_sel, h=_hid: build145(m, 1, s, hidden=h))
        case("A-145", f"none: E2 bound, E3 differs in {_hid} ({_mode})", not_ready)(lambda m=_mode, h=_hid: build145(m, 2, hidden=h))
        case("A-145", f"none: E3 bound, E1 and E2 differ from it in {_hid} ({_mode})", not_ready)(lambda m=_mode, h=_hid: build145(m, 3, hidden=h))
        # normal controls
        case("A-145", f"control: E3 49.9 % (one common value), E3 differs in {_hid}, E1 bound ({_mode})", "ready")(
            lambda m=_mode, h=_hid: build145(m, 1, e3="49.9", hidden=h))
        case("A-145", f"control: the sentence names the condition of E1 and E2 ({_hid}), E3 differs ({_mode})", "ready")(
            lambda m=_mode, h=_hid: build145(m, 1, hidden=h, qualified=True))
    case("A-145", f"none: E1 bound, the elements in the reverse order ({_mode})", not_ready)(lambda m=_mode: build145(m, 1, reverse=True))
    case("A-145", f"none: E1 bound, the condition of E3 is unknown ({_mode})", not_ready)(lambda m=_mode: build145(m, 1, other_is="unknown"))


# ---------------------------------------------------------------- A-143, A-144: the aggregate observations of A are recomputed, bound or not
def build143(mode, agg="mean", g=("20.0", "80.0"), gv="50.0", h=("20.0", "40.0"), hv="50", hexact=False, bound="G", cite=True, reverse=False,
             ids=0, runs_exact=True, drop_h=False, h_items=(10000, 10000), selection="group_statistic"):
    """E1 = the aggregate (`agg`, k=2, exact `gv`) of the group G, bound unless bound == "H"; its constituent runs g (exact, n_eval 10000); the aggregate
    of the group H (a rounded or exact `hv`) and its constituent runs h. drop_h = only one constituent run of H registered; runs_exact False = the
    constituent runs of H are rounded (not single numbers); `ids` shifts the ids and seeds of every record; reverse = the elements in the reverse
    order."""
    c = Case(mode)
    n = 10000
    sd = lambda i: i + ids
    c.reset_fact(aggregation=agg, run=agg_run("G", 2, "RUN-G", sd(1)), run_id="RUN-G", seed=sd(1), value=gv, value_object=EXACT(gv), n_eval=n)
    ix = 2
    for grp, vals in (("G", g), ("H", h[:1] if drop_h else h)):
        for i, v in enumerate(vals):
            ne = n if grp == "G" else h_items[i]
            obj = EXACT(v) if (grp == "G" or runs_exact) else ROUND(v)
            second(c, f"E{ix}", f"F{ix}", cite=cite, run_id=f"RUN-{ix + ids}", seed=sd(ix), run=run(grp, sd(ix), f"RUN-{ix + ids}"), value=v,
                   value_object=obj, n_eval=ne)
            ix += 1
    obj = EXACT(hv) if hexact else ROUND(hv)
    second(c, f"E{ix}", f"F{ix}", cite=cite, aggregation=agg, run_id="RUN-H", seed=sd(7), run=agg_run("H", 2, "RUN-H", sd(7)), value=hv, value_object=obj,
           n_eval=n)
    if bound == "H":
        c.bind("CL1", f"E{ix}", f"F{ix}")
        say(c, hv, 1, aggregation=agg, selection=selection, k=2)
    else:
        say(c, gv, 1, aggregation=agg, selection=selection, k=2)
    c.refresh_deps()
    data = c.standard_approvals().finish()
    if reverse:
        data["elements"] = data["elements"][::-1]
    return data


IMPOSSIBLE = (("mean", ("20.0", "80.0"), "50.0"), ("median", ("20.0", "80.0"), "50.0"), ("max", ("20.0", "50.0"), "50.0"), ("min", ("50.0", "80.0"), "50.0"))
for _mode in MODES:
    for _agg, _g, _gv in IMPOSSIBLE:
        for _exact in (False, True):
            _tag = f"{_agg}: G bound (exact {_gv} %), H runs 20.0 and 40.0, H aggregate 50 % {'exact' if _exact else 'rounded'} ({_mode})"
            case("A-143", _tag + ": the arithmetic contradiction of H is reported", blocked_with("numeric_selection_conflict"))(
                lambda m=_mode, a=_agg, g=_g, v=_gv, e=_exact: build143(m, a, g, v, hexact=e))
        case("A-143", f"{_agg}: H bound (the same contradiction, kept) ({_mode})", blocked_with("numeric_selection_conflict"))(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, bound="H"))
        case("A-143", f"{_agg}: G bound, the records of H are not cited ({_mode})", blocked_with("numeric_selection_conflict"))(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, cite=False))
        case("A-143", f"{_agg}: G bound, the elements in the reverse order ({_mode})", blocked_with("numeric_selection_conflict"))(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, reverse=True))
        case("A-143", f"{_agg}: G bound, other ids and seeds ({_mode})", blocked_with("numeric_selection_conflict"))(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, ids=20))
        # normal and non-contradiction controls
        case("A-143", f"control: {_agg}, G bound, the aggregate of H follows from its runs 50.0, 50.0 ({_mode})", "ready")(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, h=("50.0", "50.0")))
        case("A-143", f"control: {_agg}, G bound, only one of the two constituent runs of H is registered: not a contradiction ({_mode})",
             lambda r: "numeric_selection_conflict" not in r["reason_codes"])(
            lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, drop_h=True))
        if _agg != "mean":                    # a mean of rounded runs over one n IS recomputed (a lattice, A-138): 20 % and 40 % never give 50 %
            case("A-143", f"control: {_agg}, G bound, the runs of H are rounded (not single numbers): not an arithmetic contradiction ({_mode})",
                 lambda r: "numeric_selection_conflict" not in r["reason_codes"])(
                lambda m=_mode, a=_agg, g=_g, v=_gv: build143(m, a, g, v, runs_exact=False))
    case("A-143", f"control: mean, the constituent runs of H have two numbers of items (no recomputation): not a contradiction ({_mode})",
         lambda r: "numeric_selection_conflict" not in r["reason_codes"])(
        lambda m=_mode: build143(m, "mean", h_items=(10000, 5000), runs_exact=False))
    # A-144: the exact extreme of the runs of H cannot be the exact extreme 50.0 of G
    for _agg, _g, _gv, _h, _ok in (("max", ("20.0", "50.0"), "50.0", ("49.9", "50.1"), False), ("min", ("50.0", "80.0"), "50.0", ("49.9", "50.1"), False),
                                   ("max", ("20.0", "50.0"), "50.0", ("49.9", "50.0"), True), ("min", ("50.0", "80.0"), "50.0", ("50.0", "50.1"), True)):
        for _exact in (False, True):
            if _ok:
                case("A-144", f"control: {_agg}, H runs {_h[0]} and {_h[1]} (the extreme can be 50.0), H aggregate 50 % ({_mode}, exact={_exact})", "ready")(
                    lambda m=_mode, a=_agg, g=_g, v=_gv, h=_h, e=_exact: build143(m, a, g, v, h=h, hexact=e))
            elif not _exact:
                case("A-144", f"{_agg}: G bound, H runs {_h[0]} and {_h[1]}, H aggregate 50 % rounded: a competing statistic, held ({_mode})",
                     lambda r: r["submission"] == "draft_only" and "numeric_competing_candidate" in r["reason_codes"]
                     and "numeric_selection_conflict" not in r["reason_codes"])(
                    lambda m=_mode, a=_agg, g=_g, v=_gv, h=_h: build143(m, a, g, v, h=h))
        if not _ok:
            case("A-144", f"{_agg}: the same, not cited and in the reverse order, other ids ({_mode})", not_ready)(
                lambda m=_mode, a=_agg, g=_g, v=_gv, h=_h: build143(m, a, g, v, h=h, cite=False, reverse=True, ids=20))
            case("A-144", f"{_agg}: the same with the aggregate of H bound ({_mode})", not_ready)(
                lambda m=_mode, a=_agg, g=_g, v=_gv, h=_h: build143(m, a, g, v, h=h, bound="H"))


# ---------------------------------------------------------------- A-147: a valid combination of schema-correct inputs is never an evaluator_error
def build147(mode, bound_role="single", group="G", selection="none", slot_agg="single", k=None, runs=3, cite_all=True):
    """E1/F1 = the bound fact: a single run RUN-1 (bound_role single) or the aggregate (mean, median, max, min) RUN-G of k=`runs` runs, group
    `group` (None = no group); `runs` more single runs of the group G (RUN-2..) as E2... The sentence says `selection`, aggregation `slot_agg`,
    `k`, and the printed value of the bound fact."""
    c = Case(mode)
    if bound_role == "single":
        c.reset_fact(run=run(group, 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.8", value_object=EXACT("74.8"), n_eval=1000)
    else:
        c.reset_fact(aggregation=bound_role, run=agg_run(group, runs, "RUN-G", 1), run_id="RUN-G", seed=1, value="75.0", value_object=EXACT("75.0"),
                     n_eval=1000)
    for i in range(runs - (1 if bound_role == "single" else 0)):
        v = f"{60 + 5 * i}.0"
        second(c, f"E{i + 2}", f"F{i + 2}", cite=cite_all, run_id=f"RUN-{i + 2}", seed=i + 2, run=run("G", i + 2, f"RUN-{i + 2}"), value=v,
               value_object=EXACT(v), n_eval=1000)
    extra = {} if selection == "none" else dict(selection=selection)
    if k is not None:
        extra["k"] = k
    if slot_agg != "single":
        extra["aggregation"] = slot_agg
    say(c, "74.8" if bound_role == "single" else "75.0", 1, **extra)
    return c.standard_approvals().finish()


def concrete(r):
    """A concrete reason, not the evaluator fault, and the checks that do not depend on the failed one are kept."""
    st = r["claims"].get("CL1", {}).get("check_status", {})
    return ("evaluator_error" not in r["reason_codes"] and "numeric_context_mismatch" in r["reason_codes"] and r["submission"] == "blocked"
            and st.get("value") == "pass" and st.get("source") == "pass")


A147 = (
    ("A", dict(bound_role="mean", selection="best_of_runs", slot_agg="single", k=3, runs=3), "a mean record k=3 bound, best_of_runs k=3, aggregation single"),
    ("B", dict(bound_role="single", selection="group_statistic", slot_agg="mean", k=2, runs=2), "a single run bound, group_statistic mean k=2"),
    ("C", dict(bound_role="single", group=None, selection="group_statistic", slot_agg="mean", k=2, runs=2), "the same, the bound fact has no group"),
)
for _mode in MODES:
    for _tag, _kw, _what in A147:
        case("A-147", f"{_tag}: {_what} ({_mode}): a concrete reason (numeric_context_mismatch), no evaluator_error, independent checks kept", concrete)(
            lambda m=_mode, kw=_kw: build147(m, **kw))
    # every sentence the template allows (single: none, only_result, preselected_run, best_of_runs k; an aggregate: group_statistic k) against
    # every role of the bound fact and its group
    for _role in ("single", "mean", "median", "max", "min"):
        for _sel, _agg, _k in (("none", "single", None), ("only_result", "single", None), ("preselected_run", "single", None),
                               ("best_of_runs", "single", 2)) + tuple(("group_statistic", a, 2) for a in ("mean", "median", "max", "min")):
            for _group in ("G", None):
                if _role != "single" and _group is None:
                    continue
                _name = f"bound role {_role}, selection {_sel}, sentence aggregation {_agg}, group {_group} ({_mode})"
                _fits = _agg == _role and (_sel != "best_of_runs" or _group is not None)
                if _fits and _group is not None:        # a normal combination is not an error and is not turned into a mismatch
                    case("A-147", "normal combination: " + _name + ": no evaluator_error, no context mismatch",
                         lambda r: "evaluator_error" not in r["reason_codes"] and "numeric_context_mismatch" not in r["reason_codes"])(
                        lambda m=_mode, ro=_role, se=_sel, ag=_agg, gr=_group, kk=_k: build147(m, ro, gr, se, ag, kk, 2))
                elif _agg != _role:
                    case("A-147", "role and method do not fit: " + _name + ": numeric_context_mismatch, not evaluator_error", concrete)(
                        lambda m=_mode, ro=_role, se=_sel, ag=_agg, gr=_group, kk=_k: build147(m, ro, gr, se, ag, kk, 2))
                else:
                    case("A-147", "combination: " + _name + ": never evaluator_error", lambda r: "evaluator_error" not in r["reason_codes"])(
                        lambda m=_mode, ro=_role, se=_sel, ag=_agg, gr=_group, kk=_k: build147(m, ro, gr, se, ag, kk, 2))
    # a normal single run with each selection method stays ready (the other runs of the group are lower, or there are none)
    for _sel, _k, _n in (("none", None, 1), ("only_result", None, 1), ("preselected_run", None, 1), ("best_of_runs", 3, 3)):
        case("A-147", f"control: a normal single run, selection {_sel} ({_mode})", "ready")(
            lambda m=_mode, se=_sel, kk=_k, n=_n: build147(m, "single", "G", se, "single", kk, n))


# ---------------------------------------------------------------- A-148: the findings do not depend on the order of the records of a contradictory observation
def build148(mode, order=("A1", "A2", "F1"), split=False, rename=False, bound="F1", a2="60.0", f1="70.0", agg=False):
    """group G, best_of_runs k=2 (agg: group_statistic mean k=2: the aggregate AG, 70.0, is bound and RUN-1 and RUN-2 are its constituent runs).
    A1 and A2 = RUN-1 seed 1 rounded 74.8 and `a2` (one observation, two values: a contradiction), F1 = RUN-2 seed 2 rounded `f1`, all n_eval
    1000, nearest_even. `order` = the order of the facts (in the element E1; split: one element per fact in that order); rename = other fact
    ids; bound = the fact the claim binds (a name of order)."""
    c = Case(mode)
    ids = dict(A1="F1", A2="F2", F1="F3", AG="F4") if not rename else dict(A1="F9", A2="F5", F1="F1", AG="F8")
    spec = dict(A1=("RUN-1", 1, "74.8"), A2=("RUN-1", 1, a2), F1=("RUN-2", 2, f1))
    facts = {n: base_fact(ids[n], run_id=r, seed=sd, run=run("G", sd, r), value=v, value_object=ROUND(v), n_eval=1000) for n, (r, sd, v) in spec.items()}
    order = tuple(order)
    if agg:
        facts["AG"] = base_fact(ids["AG"], aggregation="mean", run_id="RUN-G", seed=7, run=agg_run("G", 2, "RUN-G", 7), value="70.0",
                                value_object=ROUND("70.0"), n_eval=1000)
        order += ("AG",)
    e = c.el("E1")                                              # E1 from the start with these facts (version 1, a fresh register), like reset_fact
    e["content"] = dict(facts=[facts[n] for n in order] if not split else [facts[order[0]]])
    e["content_digest"] = element_digest("E", e["content"])
    e["version"] = 1
    c.reg_log = {}
    c.log_register()
    if split:
        for i, n in enumerate(order[1:]):
            c.add(f"E{i + 2}", "E", dict(facts=[facts[n]]))
            c.claim()["cites"].append(f"E{i + 2}")
    c.refresh_deps()
    c.inp["joint_conditions"][0]["params"]["resolvers"] = dict(E1=ids[order[0]])      # the joint condition of the fixture reads a fact of E1
    c.bind("CL1", "E1" if not split else f"E{order.index(bound) + 1}", ids[bound])
    shown = dict(A1="74.8", A2=a2, F1=f1, AG="70.0")[bound]
    say(c, shown, 1, **(dict(selection="group_statistic", aggregation="mean", k=2) if agg else dict(selection="best_of_runs", k=2)))
    return c.standard_approvals().finish()


def view148(r, refs=True):
    """What must not depend on the order: the state, every reason with its detail (and structured refs), the status of every check. Without
    refs (a split into elements or other ids) the ids inside a detail are not compared (they name the records, not what is found)."""
    plain = (lambda t: t) if refs else (lambda t: __import__("re").sub(r"E\d+/F\d+", "<fact>", t))
    return (r["submission"], sorted((x["code"], x["subject"] or "", plain(x["detail"]), json.dumps(x.get("refs"), sort_keys=True) if refs else "")
                                    for x in r["reasons"]), sorted(r["claims"].get("CL1", {}).get("check_status", {}).items()))


def same_as(m, ref_kw, refs=True, **kw):
    """The predicate: the result equals that of the reference construction (the order A1, A2, F1 in one element)."""
    return lambda r: view148(r, refs) == view148(evaluate(build148(m, **ref_kw)), refs)


def contradictory(r):
    return "numeric_fact_contradiction" in r["reason_codes"] and r["submission"] == "blocked"


from itertools import permutations as _perm
for _mode in MODES:
    for _agg in (False, True):
        for _b in ("F1", "A1", "A2") if not _agg else ("AG",):
            _ref = dict(bound=_b, agg=_agg)
            _what = f"{'group_statistic mean' if _agg else 'best_of_runs'} k=2, {_b} bound"
            for _o in _perm(("A1", "A2", "F1")):
                case("A-148", f"{_what}: the facts in the order {','.join(_o)} give the reasons and diagnostics of the order A1,A2,F1 ({_mode})",
                     same_as(_mode, _ref, **{}))(lambda m=_mode, o=_o, kw=_ref: build148(m, o, **kw))
            case("A-148", f"{_what}: the contradiction is kept and no order of the runs is invented from a record of the contradictory one ({_mode})",
                 lambda r: contradictory(r) and "numeric_selection_conflict" not in r["reason_codes"]
                 and "numeric_selection_undisclosed" in r["reason_codes"])(lambda m=_mode, kw=_ref: build148(m, **kw))
            for _o in (("A1", "A2", "F1"), ("F1", "A2", "A1"), ("A2", "F1", "A1")):
                case("A-148", f"{_what}: one element per fact, order {','.join(_o)}: the same codes, details and check states ({_mode})",
                     same_as(_mode, _ref, refs=False))(lambda m=_mode, o=_o, kw=_ref: build148(m, o, split=True, **kw))
            case("A-148", f"{_what}: other fact ids: the same codes, details and check states ({_mode})", same_as(_mode, _ref, refs=False))(
                lambda m=_mode, kw=_ref: build148(m, rename=True, **kw))
    # normal controls: the observation is recorded twice with one value, or the runs have no contradiction; the verdict is ready in every order
    for _o in _perm(("A1", "A2", "F1")):
        case("A-148", f"control: A1 and A2 one value 74.8 (a duplicate record), F1 bound 80.0 (higher), order {','.join(_o)}: ready ({_mode})", "ready")(
            lambda m=_mode, o=_o: build148(m, o, a2="74.8", f1="80.0"))
    case("A-148", f"control: A1 and A2 agree, F1 bound 70.0 (certainly lower): the real conflict is kept in the same way ({_mode})",
         lambda r: "numeric_selection_conflict" in r["reason_codes"] and "numeric_fact_contradiction" not in r["reason_codes"])(
        lambda m=_mode: build148(m, a2="74.8"))


# ---------------------------------------------------------------- A-149: a recorded check is not a promotion to an original report (SPEC 9 wording)
def lit149(mode, kind, role=None, **kw):
    case = Case(mode).literature(kind=kind, role=role, **kw)
    return case.standard_approvals().finish()


# a kind -> its own role; no state is changed by A-149 (a spec wording and an unused constant), the cases pin what the wording now says
for _mode in MODES:
    for _kind in ("primary_text", "secondary_citation", "author_summary", "figure_reading"):
        case("A-149", f"control: a {_kind} with a recorded check that agrees stays ready in its own role ({_mode})", "ready")(
            lambda m=_mode, k=_kind: lit149(m, k))
        case("A-149", f"a {_kind} with no recorded check is held as numeric_source_unverified ({_mode})",
             lambda r: r["submission"] == "draft_only" and "numeric_source_unverified" in r["reason_codes"])(
            lambda m=_mode, k=_kind: lit149(m, k, checked=False))
        case("A-149", f"a {_kind} whose recorded check says disagrees is held as numeric_source_unverified ({_mode})",
             lambda r: "numeric_source_unverified" in r["reason_codes"] and r["submission"] != "ready")(
            lambda m=_mode, k=_kind: lit149(m, k, outcome="disagrees"))
        if _kind != "primary_text":
            case("A-149", f"a {_kind} with a recorded check that agrees is not promoted to an original report ({_mode})",
                 blocked_with("numeric_source_mode_mismatch"))(lambda m=_mode, k=_kind: lit149(m, k, role="original_report"))


# ---------------------------------------------------------------- A-146, literature: only a withdrawal by the source removes another study (final stage)
def lit_retired(mode, reason, selection="only_result", by="P-rev"):
    """The bound literature fact S1 (74.84) and another study S9 (61.00), retired with `reason`. Only a literature source withdrawn by its source
    leaves the set of competing values; any other reason keeps the other study as a competing candidate."""
    from . import repro_audit6 as r6
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = r6.lit(mode)
    r6.other_study(c, "61.00", group=None)
    r6.say(c, "74.84", 2, selection=selection)
    resolve(c, "RES-1", "retired", entry_of(c, "S9", "FS9"), reason=reason, by=by, at=400)
    return c.standard_approvals().finish()


def competes(r):
    return "numeric_competing_candidate" in r["reason_codes"]


for _mode in MODES:
    for _sel in ("only_result", "preselected_run"):
        case("A-146S", f"literature {_sel}: another study withdrawn_by_source leaves the set ({_mode})", lambda r: not competes(r))(
            lambda m=_mode, s=_sel: lit_retired(m, "withdrawn_by_source", s))
        case("A-146S", f"literature {_sel}: another study retired as protocol_change still competes ({_mode})", competes)(
            lambda m=_mode, s=_sel: lit_retired(m, "protocol_change", s))
    case("A-146S", f"literature only_result: another study retired as data_entry_error by P-author still competes ({_mode})", competes)(
        lambda m=_mode: lit_retired(m, "data_entry_error", by="P-author"))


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
