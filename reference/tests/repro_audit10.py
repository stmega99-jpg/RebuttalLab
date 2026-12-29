"""The counterexamples of the ninth independent audit (A-150 .. A-154), built with the fixtures API of the audited commit (0050a6f) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit10`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result. Inputs refused as invalid are `rejected`, builder failures `builder_error`: neither is counted as
a counterexample or as a fix. Every finding has normal controls that must stay as they are, and every case is built in both modes. Each stage of the
round appends its section."""
import json

from refeval import evaluate

from . import repro_audit9 as r9
from .fixtures import Case, base_fact
from .repro_audit9 import EXACT, ROUND, MODES, REASONS, agg_run, blocked_with, not_ready, run, say, second, _ctl

CASES = []


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def drop_element(c, eid):
    """The element leaves the current input; the trusted register and the recorded resolutions are kept."""
    c.inp["elements"] = [e for e in c.inp["elements"] if e["id"] != eid]
    for cl in c.inp["claims"]:
        cl["cites"] = [x for x in cl["cites"] if x != eid]
    for e in c.inp["elements"]:
        e["depends_on"] = [d for d in e["depends_on"] if d["id"] != eid]
    c.refresh_deps()


# ---------------------------------------------------------------- A-150: a retired record removed from the current facts must not drop the competition
def build150(mode, selection, reason, by, f2="distinct", at=400, how="element", retire=True):
    """The construction of A-146 (tests.repro_audit9.retire_case) with the retired record F2 then removed from the current facts.
    how: element = its element E2 leaves the input (group_statistic: the 90 % run); later_version = F1 and F2 are facts of E1 and the second
    version of E1 has F1 only; kept = F2 stays (the A-146 construction); retire=False: no retirement record (the removal itself is unrecorded)."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    spec = dict(distinct=("RUN-2", 2, "90.00"), same=("RUN-1", 1, "74.84"), conflicting=("RUN-1", 1, "61.00"))[f2]
    f2fact = dict(run_id=spec[0], seed=spec[1], run=run("G", spec[1], spec[0]), value=spec[2], value_object=EXACT(spec[2]))
    if selection == "group_statistic":
        c.reset_fact(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value="75.0", value_object=EXACT("75.0"), n_eval=1000)
        for i, v in enumerate(("70.0", "80.0")):
            second(c, f"E{i + 3}", f"F{i + 3}", cite=False, run_id=f"RUN-{i + 3}", seed=i + 3, run=run("G", i + 3, f"RUN-{i + 3}"), value=v,
                   value_object=EXACT(v), n_eval=1000)
        second(c, "E2", "F2", **dict(f2fact, n_eval=1000))
        say(c, "75.0", 1, aggregation="mean", selection="group_statistic", k=2)
    else:
        c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=EXACT("74.84"))
        extra = {}
        if how == "later_version":
            c.set_content("E1", dict(facts=[c.el("E1")["content"]["facts"][0], base_fact("F2", **f2fact)]))
            c.refresh_deps()
        else:
            second(c, "E2", "F2", **f2fact)
        if selection == "best_of_runs":
            second(c, "E3", "F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="60.00", value_object=EXACT("60.00"))
            extra = dict(selection="best_of_runs", k=2)
        elif selection != "none":
            extra = dict(selection=selection)
        say(c, "74.84", 2, **extra)
    if retire:
        resolve(c, "RES-1", "retired", entry_of(c, "E1" if how == "later_version" else "E2", "F2"), reason=reason, by=by, at=at)
    if how == "element":
        drop_element(c, "E2")
    elif how == "later_version":
        c.set_content("E1", dict(facts=[c.el("E1")["content"]["facts"][0]]))
        c.refresh_deps()
    return c.standard_approvals().finish()


SELECTIONS = ("only_result", "none", "preselected_run", "best_of_runs", "group_statistic")
for _mode in MODES:
    for _sel in SELECTIONS:
        for _by in ("P-author", "P-rev"):
            for _reason in REASONS:
                _hows = ("element",) if _sel == "group_statistic" else ("element", "later_version")
                for _how in _hows:
                    case("A-150", f"{_sel}: another run retired as {_reason} by {_by} and removed ({_how}) ({_mode})", not_ready)(
                        lambda m=_mode, s=_sel, r=_reason, b=_by, h=_how: build150(m, s, r, b, how=h))
    for _by in ("P-author", "P-rev"):
        for _how in ("element", "later_version"):
            case("A-150", f"control: a true duplicate retired as duplicate_registration by {_by} and removed ({_how}) stays ready ({_mode})", "ready")(
                lambda m=_mode, b=_by, h=_how: build150(m, "only_result", "duplicate_registration", b, f2="same", how=h))
    case("A-150", f"control: the removal of a registered record without a retirement is evidence_change_unrecorded ({_mode})",
         blocked_with("evidence_change_unrecorded"))(lambda m=_mode: build150(m, "only_result", "data_entry_error", "P-rev", how="element", retire=False))
    case("A-150", f"control: a retirement recorded at 600, after the approvals, still reports approval_predates_record ({_mode})",
         lambda r: "approval_predates_record" in r["reason_codes"] and r["submission"] != "ready")(
        lambda m=_mode: build150(m, "only_result", "duplicate_registration", "P-rev", f2="same", at=600))
    case("A-150", f"the retired record kept in the facts still blocks as before (A-146) ({_mode})", blocked_with("numeric_selection_conflict"))(
        lambda m=_mode: build150(m, "only_result", "duplicate_registration", "P-rev", how="kept"))


def build150x(mode, kind, rid="RES-1", first=True):
    """Variants of A-150. other_core: a record of another core key (dataset other-set) retired and removed (no effect on the claim);
    other_core_and_dup: the same together with a true duplicate of the bound record retired and removed; literature: another study S9 withdrawn_by_source
    whose fact is removed from the still existing element S9. `first` = the order of the two retirement records."""
    from . import repro_audit6 as r6
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    if kind == "literature":
        c = r6.lit(mode)
        r6.other_study(c, "61.00", group=None)
        r6.say(c, "74.84", 2)
        resolve(c, rid, "retired", entry_of(c, "S9", "FS9"), reason="withdrawn_by_source", by="P-rev", at=400)
        c.set_content("S9", dict(title="Another study", facts=[]))
        c.refresh_deps()
        return c.standard_approvals().finish()
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=EXACT("74.84"))
    steps = []
    if kind in ("other_core", "other_core_and_dup"):
        second(c, "E5", "F5", cite=False, dataset="other-set", run_id="RUN-5", seed=5, run=run("G", 5, "RUN-5"), value="90.00", value_object=EXACT("90.00"))
        steps.append(("E5", "F5", "RES-5" if rid == "RES-1" else rid + "-5"))
    if kind == "other_core_and_dup":
        second(c, "E2", "F2", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value="74.84", value_object=EXACT("74.84"))
        steps.append(("E2", "F2", rid))
    say(c, "74.84", 2)
    for eid, fid, r in (steps if first else steps[::-1]):
        resolve(c, r, "retired", entry_of(c, eid, fid), reason="duplicate_registration", by="P-rev", at=400)
    for eid, _, _ in steps:
        drop_element(c, eid)
    return c.standard_approvals().finish()


for _mode in MODES:
    for _first in (True, False):
        for _kind in ("other_core", "other_core_and_dup"):
            for _rid in ("RES-1", "RES-Z"):
                case("A-150", f"control: {_kind} retired and removed stays ready, ids {_rid}, order {'first' if _first else 'reversed'} ({_mode})", "ready")(
                    lambda m=_mode, k=_kind, r=_rid, f=_first: build150x(m, k, r, f))
    # A-156 (tenth audit): the register cannot prove that a record that is gone was a literature record, so this is held (was ready)
    case("A-150", f"control: a literature study withdrawn_by_source whose fact is removed leaves the set ({_mode})",
         lambda r: r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"])(
        lambda m=_mode: build150x(m, "literature"))
    for _by in ("P-author", "P-rev"):
        case("A-150", f"one observation recorded twice with another value, the second retired as duplicate_registration and removed, is held ({_by}, {_mode})",
             lambda r: r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"])(
            lambda m=_mode, b=_by: build150(m, "only_result", "duplicate_registration", b, f2="conflicting"))


# ---------------------------------------------------------------- A-151, A-152: a duplicate removed from the evidence must not drop a numeric constraint
def build151(mode, retired=("E2",), reason="duplicate_registration", by="P-rev", variant="exact", e2="49.9", e3="50.1", rids=("RES-1", "RES-2"),
             order=("E2", "E3"), retire_first="E2", at=400):
    """Accuracy, n_eval 1000, group G, protocol PROT-1, E1/F1, E2/F2, E3/F3 all the SAME observation (RUN-1 seed 1). E1 rounded 50 % (nearest_even,
    bound, no selection disclosed). exact: E2 and E3 exact decimals e2 and e3; counts: all printed 50 % rounded, the counts of E2 and E3 are
    int(e2*10)/1000 and int(e3*10)/1000. `retired` = the records retired as `reason` by `by` at `at` (the approvals are at 500); `order` = the
    order of the elements; `retire_first` = the record whose resolution is listed first."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, n_eval=1000, value="50", value_object=ROUND("50"))
    for eid in order:
        fid, v = "F" + eid[1:], dict(E2=e2, E3=e3)[eid]
        if variant == "exact":
            over = dict(value=v, value_object=EXACT(v))
        else:
            over = dict(value="50", value_object=ROUND("50"), observed_counts=dict(numerator=int(round(float(v) * 10)), denominator=1000))
        second(c, eid, fid, run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), n_eval=1000, **over)
    say(c, "50", 0)
    ordered = sorted(retired, key=lambda e: (e != retire_first, e))
    for rid, eid in zip(rids, ordered):
        resolve(c, rid, "retired", entry_of(c, eid, "F" + eid[1:]), reason=reason, by=by, at=at)
    return c.standard_approvals().finish()


for _mode in MODES:
    for _ret in (("E2",), ("E3",), ("E2", "E3")):
        for _by in ("P-author", "P-rev"):
            for _reason in REASONS:
                case("A-151", f"E1 50 % rounded, E2 49.9 %, E3 50.1 % of one observation: {'+'.join(_ret)} retired as {_reason} by {_by} is a contradiction ({_mode})",
                     blocked_with("numeric_fact_contradiction"))(lambda m=_mode, t=_ret, r=_reason, b=_by: build151(m, t, r, b))
            case("A-151", f"the same with counts 499/1000 and 501/1000 under one printed 50 %: {'+'.join(_ret)} retired as duplicate_registration by {_by} ({_mode})",
                 blocked_with("numeric_fact_contradiction"))(lambda m=_mode, t=_ret, b=_by: build151(m, t, "duplicate_registration", b, variant="counts"))
    case("A-151", f"the contradiction without any retirement stays blocked ({_mode})", blocked_with("numeric_fact_contradiction"))(
        lambda m=_mode: build151(m, ()))
    for _ret in (("E2",), ("E3",), ("E2", "E3")):
        for _variant, _e3 in (("exact", "49.9"), ("counts", "49.9")):
            for _rids, _order, _first in ((("RES-1", "RES-2"), ("E2", "E3"), "E2"), (("RES-Z", "RES-A"), ("E3", "E2"), "E3")):
                case("A-151", f"control: E2 and E3 both 49.9 % ({_variant}), {'+'.join(_ret)} retired, ids {_rids[0]}, order {''.join(_order)} stays ready ({_mode})", "ready")(
                    lambda m=_mode, t=_ret, v=_variant, e=_e3, ri=_rids, o=_order, f=_first: build151(m, t, e3=e, variant=v, rids=ri, order=o, retire_first=f))
    case("A-151", f"control: a retirement at 600, after the approvals, of a compatible duplicate reports approval_predates_record ({_mode})",
         lambda r: "approval_predates_record" in r["reason_codes"] and r["submission"] != "ready")(
        lambda m=_mode: build151(m, ("E2",), e3="49.9", at=600))


def build152(mode, bound="E1", reason="duplicate_registration", by="P-rev", retire=True, e3="50.1", selection=None, rid="RES-1", e2_run="RUN-1"):
    """Accuracy, n_eval 1000, protocol PROT-1, group G. E1 RUN-1 seed 1 rounded 50 % (nearest_even); E2 the same observation with the exact value
    49.9 % (compatible with E1 but narrowing what E1 allows); E3 RUN-3 seed 3 exact `e3`. E2 is retired as `reason` by `by` at 400. The claim binds
    `bound` (E1 or E3) and prints that record's value; `selection`: None or best_of_runs (k=2, E3 in the group)."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, n_eval=1000, value="50", value_object=ROUND("50"))
    second(c, "E2", "F2", run_id=e2_run, seed=1, run=run("G", 1, e2_run), value="49.9", value_object=EXACT("49.9"), n_eval=1000)
    second(c, "E3", "F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value=e3, value_object=EXACT(e3), n_eval=1000)
    extra = dict(selection="best_of_runs", k=2) if selection == "best_of_runs" else {}
    say(c, "50" if bound == "E1" else e3, 0 if bound == "E1" else 1, **extra)
    if bound != "E1":
        c.bind("CL1", bound, "F" + bound[1:])
    if retire:
        resolve(c, rid, "retired", entry_of(c, "E2", "F2"), reason=reason, by=by, at=400)
    return c.standard_approvals().finish()


_held = lambda r: r["submission"] != "ready" and "numeric_selection_undisclosed" in r["reason_codes"]
for _mode in MODES:
    for _bound in ("E1", "E3"):
        case("A-152", f"without a retirement the {_bound} claim is held by the undisclosed selection ({_mode})", _held)(
            lambda m=_mode, b=_bound: build152(m, b, retire=False))
        for _by in ("P-author", "P-rev"):
            for _reason in REASONS:
                case("A-152", f"E2 (same observation, 49.9 %) retired as {_reason} by {_by} does not free the {_bound} claim from E3 ({_mode})", _held)(
                    lambda m=_mode, b=_bound, r=_reason, y=_by: build152(m, b, r, y))
        for _rid in ("RES-1", "RES-Z"):
            case("A-152", f"control: E3 = 49.9 %, E2 retired, {_bound} bound, id {_rid} stays ready ({_mode})", "ready")(
                lambda m=_mode, b=_bound, i=_rid: build152(m, b, e3="49.9", rid=i))
        case("A-152", f"control: E3 = 49.9 %, no retirement, {_bound} bound stays ready ({_mode})", "ready")(
            lambda m=_mode, b=_bound: build152(m, b, e3="49.9", retire=False))
    case("A-152", f"control: a disclosed best_of_runs does not require its group runs to share a value, E3 the best run, E2 retired ({_mode})", "ready")(
        lambda m=_mode: build152(m, "E3", selection="best_of_runs"))


# ---------------------------------------------------------------- A-153: a retired primary text kept for the competition is not a usable primary
def build153(mode, reason="protocol_change", by="P-rev", at=400, retire=True, kind="retire", cite_primary=True):
    """The A-74 normal control (a secondary citation S1/FS1 that names its primary fact S2/FP1, registered as a primary text, both 74.84 %, the
    check of S1 agrees, S2 cited by the claim), then S2/FP1 retired as `reason` by `by` at `at`. kind: retire (kind retired) or correct
    (the fact is corrected by a second version FP1b of S2 and the old one stays named)."""
    from .controls_p1b1 import s_fact
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.add("S2", "S", dict(title="The original", facts=[s_fact("FP1", source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "FP1"))
    c.claim()["cites"].append("S2")
    if retire:
        resolve(c, "RES-1", "retired", entry_of(c, "S2", "FP1"), reason=reason, by=by, at=at)
    return c.standard_approvals().finish()


_mism = lambda r: r["submission"] != "ready" and "numeric_source_record_mismatch" in r["reason_codes"]
for _mode in MODES:
    case("A-153", f"control: the secondary citation of a live primary text stays ready ({_mode})", "ready")(lambda m=_mode: build153(m, retire=False))
    for _by in ("P-author", "P-rev"):
        for _reason in REASONS:
            case("A-153", f"the primary text retired as {_reason} by {_by} at 400 is still a retired primary ({_mode})", _mism)(
                lambda m=_mode, r=_reason, b=_by: build153(m, r, b))
            case("A-153", f"the primary text retired as {_reason} by {_by} at 600 keeps its mismatch beside approval_predates_record ({_mode})",
                 lambda r: _mism(r) and "approval_predates_record" in r["reason_codes"])(
                lambda m=_mode, r=_reason, b=_by: build153(m, r, b, at=600))


# ---------------------------------------------------------------- A-154: three hidden conditions, a conflict between two of them is not exempted by the coarse bound value
def build154(mode, bound=1, hidden="dataset_version", selection="none", e2="49.9", e3="50.1", qualified=False, reverse=False, ids=(1, 2, 3)):
    """Accuracy, n_eval 1000, one core key, protocol PROT-1, run ids and seeds 1..3. E1 rounded 50 % (nearest_even) with the condition `hidden`
    = COND-A, E2 exact `e2` with COND-B, E3 exact `e3` with COND-C. The sentence does not name the condition (qualified: it names the condition of the
    bound record). The claim binds `bound` and prints its value. `ids` permutes the run ids and seeds."""
    c = Case(mode)
    cond = {1: "COND-A", 2: "COND-B", 3: "COND-C"}
    c.reset_fact(run=run(None, ids[0], f"RUN-{ids[0]}"), run_id=f"RUN-{ids[0]}", seed=ids[0], value_object=ROUND("50"), n_eval=1000, **{hidden: cond[1]})
    second(c, "E2", "F2", cite=False, run_id=f"RUN-{ids[1]}", seed=ids[1], run=run(None, ids[1], f"RUN-{ids[1]}"), value_object=EXACT(e2), value=e2,
           n_eval=1000, **{hidden: cond[2]})
    second(c, "E3", "F3", cite=False, run_id=f"RUN-{ids[2]}", seed=ids[2], run=run(None, ids[2], f"RUN-{ids[2]}"), value_object=EXACT(e3), value=e3,
           n_eval=1000, **{hidden: cond[3]})
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"]
    c.bind("CL1", f"E{bound}", f"F{bound}")
    shown = {1: ("50", 0), 2: (e2, 1), 3: (e3, 1)}[bound]
    slots = {} if selection == "none" else dict(selection=selection)
    if qualified:
        slots["qualifiers"] = {hidden: cond[bound]}
    say(c, shown[0], shown[1], **slots)
    c.refresh_deps()
    data = c.standard_approvals().finish()
    if reverse:
        data["elements"] = data["elements"][::-1]
    return data


_cu = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" in r["reason_codes"]
for _mode in MODES:
    for _hid in r9.HIDDEN:
        for _bound in (1, 2, 3):
            for _sel in ("none", "preselected_run"):
                case("A-154", f"{_sel}: E{_bound} bound, three conditions differ in {_hid}, E2 and E3 conflict ({_mode})", _cu)(
                    lambda m=_mode, b=_bound, h=_hid, s=_sel: build154(m, b, h, s))
        case("A-154", f"none: E1 bound, three conditions differ in {_hid}, the elements in the reverse order ({_mode})", _cu)(
            lambda m=_mode, h=_hid: build154(m, 1, h, reverse=True))
        case("A-154", f"none: E1 bound, three conditions differ in {_hid}, other run ids and seeds ({_mode})", _cu)(
            lambda m=_mode, h=_hid: build154(m, 1, h, ids=(3, 1, 2)))
        case("A-154", f"control: E2 and E3 both 49.9 % (a common value), three conditions differ in {_hid}, E1 bound ({_mode})", "ready")(
            lambda m=_mode, h=_hid: build154(m, 1, h, e3="49.9"))
        for _bound in (1, 2, 3):
            case("A-154", f"control: the sentence names the condition of E{_bound} ({_hid}), three conditions differ, E{_bound} bound ({_mode})", "ready")(
                lambda m=_mode, b=_bound, h=_hid: build154(m, b, h, qualified=True))


def build154s(mode):
    """Scope of A-154 (not a registered case): E3 (50.1 %) is a run of the bound group G in the condition of the bound record E1 (rounded 50 %);
    E2 (49.9 %, group H) has another dataset_version and conflicts with E3 only. The conflict is with a record of the bound condition, not
    between two records of other conditions: no numeric_condition_unreviewed (the selection stays held by its own check)."""
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=ROUND("50"), n_eval=1000, dataset_version="COND-A")
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=2, run=run("H", 2, "RUN-2"), value="49.9", value_object=EXACT("49.9"), n_eval=1000,
           dataset_version="COND-B")
    second(c, "E3", "F3", cite=False, run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="50.1", value_object=EXACT("50.1"), n_eval=1000,
           dataset_version="COND-A")
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"]
    say(c, "50", 0, selection="best_of_runs", k=2)
    c.refresh_deps()
    return c.standard_approvals().finish()


def build154m(mode, h_seed=1, h_run="RUN-3", selection="best_of_runs"):
    """The normal control of the in-group exclusion of best_of_runs (A-142): same protocol PROT-1, exact_decimal, n_eval 10000. G RUN-1 seed 1 74.84 %
    (bound), G RUN-2 seed 2 60.00 %, H `h_run` seed `h_seed` 74.84 % (outside the group, with the seed of the bound record: its identity to the bound
    one is unknown); best_of_runs k=2. The group G runs are the disclosed selection: the lower one need not conflict with an outside candidate."""
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=EXACT("74.84"), n_eval=10000)
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="60.00", value_object=EXACT("60.00"), n_eval=10000)
    second(c, "E3", "F3", cite=False, run_id=h_run, seed=h_seed, run=run("H", h_seed, h_run), value="74.84", value_object=EXACT("74.84"), n_eval=10000)
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"]
    say(c, "74.84", 2, selection=selection, k=2)
    c.refresh_deps()
    return c.standard_approvals().finish()


for _mode in MODES:
    case("A-154", f"control: best_of_runs k=2, G RUN-1 bound, G RUN-2 lower, H RUN-3 outside with the bound value and the seed of RUN-1 ({_mode})", "ready")(
        lambda m=_mode: build154m(m))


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
