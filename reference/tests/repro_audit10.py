"""The counterexamples of the ninth independent audit (A-150 .. A-154), built with the fixtures API of the audited commit (0050a6f) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit10`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result. Inputs refused as invalid are `rejected`, builder failures `builder_error`: neither is counted as
a counterexample or as a fix. Every finding has normal controls that must stay as they are, and every case is built in both modes. Each stage of the
round appends its section."""
import json

from refeval import evaluate

from . import repro_audit9 as r9
from .fixtures import Case, base_fact
from .repro_audit9 import EXACT, MODES, REASONS, agg_run, blocked_with, not_ready, run, say, second, _ctl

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
    case("A-150", f"control: a literature study withdrawn_by_source whose fact is removed leaves the set ({_mode})", "ready")(
        lambda m=_mode: build150x(m, "literature"))
    for _by in ("P-author", "P-rev"):
        case("A-150", f"one observation recorded twice with another value, the second retired as duplicate_registration and removed, is held ({_by}, {_mode})",
             lambda r: r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"])(
            lambda m=_mode, b=_by: build150(m, "only_result", "duplicate_registration", b, f2="conflicting"))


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
