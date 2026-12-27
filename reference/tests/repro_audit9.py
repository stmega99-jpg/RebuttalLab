"""The counterexamples of the eighth independent audit (A-142 .. A-149), built with the fixtures API of the audited commit (032f9f0) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit9`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result; established = it says otherwise. Inputs refused as invalid are `rejected`, builder failures
`builder_error`: neither is counted as a counterexample or as a fix. Every finding has normal controls that must stay as they are, and every case
is built in both modes. Each stage of the round appends its section."""
import json

from refeval import evaluate
from refeval.render import render

from .fixtures import Case, base_fact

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
    case("A-146", f"control: one observation recorded twice with two values, one retired as duplicate_registration ({_mode})", "ready")(
        lambda m=_mode: retire_case(m, "only_result", "duplicate_registration", "P-rev", f2="conflicting"))
    case("A-146", f"control: a retirement recorded at 600, after the approvals at 500, still reports approval_predates_record ({_mode})",
         lambda r: r["submission"] == "draft_only" and "approval_predates_record" in r["reason_codes"])(
        lambda m=_mode: retire_case(m, "only_result", "duplicate_registration", "P-rev", f2="same", at=600))
    case("A-146", f"control: the bound fact itself retired stays blocked ({_mode})", blocked_with("numeric_source_retired"))(
        lambda m=_mode: retire_case(m, "only_result", "withdrawn_by_source", "P-rev", f2="distinct", retire="F1"))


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
