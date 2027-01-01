"""P1b-1 controls (added to the 287 of P1a, whose names and expectations are untouched).

Kinds: `twin_b` the ORIGINAL construction of a P1a control whose input the P1a evaluator accepted for the wrong reason (built with
fixtures.original_edits(); its expected value is written out by hand below); `normal` a good v2 input; `anomaly` an input a new check
must refuse or hold. Expected values are hand-written from SPEC 13 / P1B1-NUMERIC.md.
"""
import copy
import re

from refeval import render as render_mod

from refeval import digest

from . import controls as p1a
from .fixtures import Case, ORIGINAL_EDITS, SLOTS, s_fact, VALUE_TEXT, base_fact, original_edits, ready_case

NEW = []          # (name, kind, builder, state, frozenset(codes), twin_of)


def new(name, kind, state, *codes, twin_of=None):
    def register(fn):
        NEW.append((name, kind, fn, state, frozenset(codes), twin_of))
        return fn
    return register


# ---- twin B: the original construction of the 19 controls whose value edit used to be invisible --------------------------
# (number in P1a CONTROLS.md, extra reasons beyond the P1a expectation, state). numeric_source_changed is the new reason; an own
# pseudo id (evidence_set) that changed cannot be judged away, which is what adds approval_impact_pending to No.6.
TWIN_B = {
    6: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    27: ("blocked", {"approval_impact_pending", "numeric_source_changed", "evidence_change_unrecorded"}),
    28: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    29: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    30: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    31: ("blocked", {"approval_invalidated", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    32: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    62: ("blocked", {"approval_impact_pending", "numeric_source_changed", "evidence_change_unrecorded"}),
    63: ("blocked", {"approval_impact_pending", "approval_invalidated", "numeric_source_changed", "evidence_change_unrecorded"}),
    64: ("blocked", {"approval_impact_pending", "numeric_source_changed", "evidence_change_unrecorded"}),
    65: ("blocked", {"approval_impact_pending", "dependency_stale", "numeric_source_changed", "evidence_change_unrecorded"}),
    145: ("blocked", {"approval_impact_pending", "dependency_stale", "numeric_source_changed", "evidence_change_unrecorded"}),
    146: ("blocked", {"dependency_stale", "lineage_inconsistent", "numeric_source_changed", "evidence_change_unrecorded"}),
    153: ("blocked", {"numeric_source_changed", "evidence_change_unrecorded"}),
    154: ("blocked", {"approval_invalidated", "numeric_source_changed", "evidence_change_unrecorded"}),
    165: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    242: ("blocked", {"approval_impact_pending", "numeric_source_changed", "evidence_change_unrecorded"}),
    282: ("blocked", {"approval_invalidated", "lineage_inconsistent", "signature_not_applicable", "numeric_source_changed", "evidence_change_unrecorded"}),
    283: ("blocked", {"approval_impact_pending", "dependency_stale", "signature_not_applicable", "version_content_conflict",
                      "numeric_source_changed", "evidence_change_unrecorded"}),
}


def _twin_b(number):
    name, build = p1a.CONTROLS[number - 1][0], p1a.CONTROLS[number - 1][1]
    state, codes = TWIN_B[number]

    def builder():
        with original_edits():
            return build()
    NEW.append((f"{name} (original construction: the fact value really changes) [P1a No.{number}]", "twin_b", builder, state,
                frozenset(codes), number))


for _n in TWIN_B:
    _twin_b(_n)


# ---- helpers ---------------------------------------------------------------------------------------------------------
_OLD_RUNS = re.compile(r" \((?:the only run|best of (\d+) runs|(mean|median|maximum|minimum) over (\d+) runs)\)")
_WORD = dict(mean="mean", median="median", maximum="max", minimum="min")


def current_text(text, slots):
    """A-119: the builders write the sentence with the earlier short phrases ("best of 2 runs"); this gives the sentence of the current
    templates (registered runs, or the runs a source reports), with the aggregation, selection, k and role of the slots. Only the
    phrase changes: what the sentence says about the number is the same, and a sentence written this way is approved afresh (the
    approvals of a control are made after its text)."""
    role = slots.get("source_role", "own_experiment")

    def one(m):
        if m.group(0) == " (the only run)":
            return render_mod.runs_phrase("single", "only_result", None, role)
        if m.group(1):
            return render_mod.runs_phrase("single", "best_of_runs", int(m.group(1)), role)
        return render_mod.runs_phrase(_WORD[m.group(2)], "none", int(m.group(3)), role)
    return _OLD_RUNS.sub(one, text)


def restate(case, value_slot, text, **slot_extra):
    """Change what the single value statement says (slots, rendering text, C1 text, document text and span) before approvals."""
    claim = case.claim()
    claim["rendering"]["slots"] = dict(claim["rendering"]["slots"], value=value_slot, **slot_extra)
    text = current_text(text, claim["rendering"]["slots"])
    claim["rendering"]["text"] = text
    case.set_content("C1", dict(text=text))
    case.set_content("D1", Case.doc_content(text))
    case.refresh_deps()


def with_fact(case, **over):
    """The case is built with another fact F1 in E1 from the start (not an edit: an edit that changes what the fact is about needs
    an evidence resolution, see the evidence controls)."""
    case.reset_fact(**over)


def exact_ratio(n, d):
    return dict(original_string=f"{n}/{d}", scale="proportion", exactness="exact_ratio", ratio=[n, d])


def finished(case):
    return case.standard_approvals().finish()


def pct(places, decimal=None, ratio=None):
    out = dict(places=places, display_unit="percent")
    out.update(decimal=decimal) if ratio is None else out.update(ratio=ratio)
    return out


# ---- normal controls: numbers of every resolution the design allows ----------------------------------------------------------
@new("exact ratio 7/10 shown as 70%", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value="7/10", value_object=exact_ratio(7, 10))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, ratio=[7, 10]), "The accuracy of ours was 70% on the example-set test split.")
    return finished(case)


@new("observed counts 70/100 shown as 70%", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value="70/100", value_object=exact_ratio(70, 100), observed_counts=dict(numerator=70, denominator=100), n_eval=100)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent", basis="observed_counts")
    restate(case, pct(0, ratio=[70, 100]), "The accuracy of ours was 70% on the example-set test split.")
    return finished(case)


@new("a printed 0.7 shown as 70% (the printed resolution is a tenth)", "anomaly", "blocked", "numeric_precision_overstated")
def _():
    case = Case()
    value = dict(original_string="0.7", scale="proportion", exactness="rounded", rounding="nearest_even")
    with_fact(case, value="0.7", value_object=value)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, decimal="70"), "The accuracy of ours was 70% on the example-set test split.")
    return finished(case)


@new("a finer resolution than the printed digits is not a thing a value can declare (A-79)", "anomaly", "blocked", "input_invalid")
def _():
    case = Case()
    value = dict(original_string="0.7", scale="proportion", exactness="rounded", rounding="nearest_even", resolution_places=2)
    with_fact(case, value="0.7", value_object=value)
    return finished(case)


@new("a printed 0.7 shown as a proportion with its one printed place (A-79)", "normal", "ready")
def _():
    case = Case()
    value = dict(original_string="0.7", scale="proportion", exactness="rounded", rounding="nearest_even")
    with_fact(case, value="0.7", value_object=value)
    restate(case, dict(decimal="0.7", places=1, display_unit="proportion"), "The accuracy of ours was 0.7 on the example-set test split.")
    return finished(case)


@new("exact ratio 2/3 rounded once from the exact value", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value="2/3", value_object=exact_ratio(2, 3))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(1, ratio=[2, 3]), "The accuracy of ours was 66.7% on the example-set test split.")
    return finished(case)


@new("a printed 74.84% quoted with its two printed places", "normal", "ready")
def _():
    case = Case()
    restate(case, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split.")
    return finished(case)


@new("a proportion fact shown as a proportion", "normal", "ready")
def _():
    case = Case()
    value = dict(original_string="0.75", scale="proportion", exactness="rounded", rounding="nearest_even")
    with_fact(case, value="0.75", value_object=value)
    restate(case, dict(decimal="0.75", places=2, display_unit="proportion"), "The accuracy of ours was 0.75 on the example-set test split.")
    return finished(case)


@new("a very small exact ratio shown with enough places", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value="4/10000", value_object=exact_ratio(4, 10000))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(2, ratio=[4, 10000]), "The accuracy of ours was 0.04% on the example-set test split.")
    return finished(case)


@new("a per-class macro-free recall with its class named (independent)", "normal", "ready")
def _():
    case = Case("independent")
    with_fact(case, metric="recall", metric_variant="per_class", class_name="cat")
    case.set_content("R1", dict(case.el("R1")["content"], metric="recall"))
    case.refresh_deps()
    claim = case.claim()
    claim["rendering"]["slots"] = dict(SLOTS, metric="recall", metric_variant="per_class", class_name="cat")
    restate(case, SLOTS["value"], "The per-class recall for class cat of ours was 74.8% on the example-set test split.")
    return case.standard_approvals().finish()


# ---- anomalies: the number and its fact disagree -----------------------------------------------------------------------------
@new("binding updated to a changed fact, the sentence is stale", "anomaly", "blocked", "numeric_value_mismatch")
def _():
    case = Case()
    with_fact(case, value="61.00")
    return finished(case)


@new("the fact is in percent, the claim says identity but the sentence is a proportion", "anomaly", "blocked", "numeric_scale_mismatch")
def _():
    case = Case()
    restate(case, dict(decimal="0.7484", places=3, display_unit="proportion"), "The accuracy of ours was 0.748 on the example-set test split.")
    return finished(case)


@new("the sentence is about another metric than the bound fact", "anomaly", "blocked", "numeric_context_mismatch")
def _():
    case = Case()
    case.claim()["rendering"]["slots"]["metric"] = "recall"
    case.claim()["rendering"]["text"] = "The recall of ours was 74.8% on the example-set test split."
    case.set_content("C1", dict(text=case.claim()["rendering"]["text"]))
    case.set_content("D1", Case.doc_content(case.claim()["rendering"]["text"]))
    case.refresh_deps()
    return finished(case)


@new("more places than the printed value has", "anomaly", "blocked", "numeric_precision_overstated")
def _():
    case = Case()
    restate(case, pct(3, decimal="74.84"), "The accuracy of ours was 74.840% on the example-set test split.")
    return finished(case)


@new("a reduced display that is not the same over the reported interval", "anomaly", "draft_only", "numeric_display_ambiguous")
def _():
    case = Case()
    with_fact(case, value="74.85")
    restate(case, pct(1, decimal="74.85"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


@new("an unknown rounding method with fewer digits than printed", "anomaly", "draft_only", "numeric_display_ambiguous")
def _():
    case = Case()
    with_fact(case, value="74.84", value_object=dict(original_string="74.84", scale="percent", exactness="rounded", rounding="unknown"))
    return finished(case)


@new("an unknown rounding method quoted verbatim", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value="74.84", value_object=dict(original_string="74.84", scale="percent", exactness="rounded", rounding="unknown"))
    restate(case, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split.")
    return finished(case)


@new("0.04 percent shown as 0.0 percent", "anomaly", "blocked", "numeric_boundary_misrepresented")
def _():
    case = Case()
    with_fact(case, value="4/10000", value_object=exact_ratio(4, 10000))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(1, ratio=[4, 10000]), "The accuracy of ours was 0.0% on the example-set test split.")
    return finished(case)


@new("9999/10000 shown as 100.0 percent", "anomaly", "blocked", "numeric_boundary_misrepresented")
def _():
    case = Case()
    with_fact(case, value="9999/10000", value_object=exact_ratio(9999, 10000))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(1, ratio=[9999, 10000]), "The accuracy of ours was 100.0% on the example-set test split.")
    return finished(case)


@new("observed counts that disagree with the value", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    case = Case()
    with_fact(case, observed_counts=dict(numerator=70, denominator=100), n_eval=100)
    return finished(case)


@new("n_eval that disagrees with the counts", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    case = Case()
    with_fact(case, value="70/100", value_object=exact_ratio(70, 100), observed_counts=dict(numerator=70, denominator=100), n_eval=99)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, ratio=[70, 100]), "The accuracy of ours was 70% on the example-set test split.")
    return finished(case)


@new("counts on a mean over runs", "anomaly", "blocked", "numeric_fact_inconsistent", "numeric_context_mismatch")
def _():
    case = Case()
    run = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="GRP-1", k=3)
    case.reset_fact(aggregation="mean", observed_counts=dict(numerator=7484, denominator=10000), run=run)
    return finished(case)


@new("a ratio slot bound to the counts that is not the counts", "anomaly", "blocked", "numeric_value_mismatch")
def _():
    case = Case()
    with_fact(case, value="60/100", value_object=exact_ratio(60, 100), observed_counts=dict(numerator=60, denominator=100), n_eval=100)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent", basis="observed_counts")
    restate(case, pct(0, ratio=[3, 5]), "The accuracy of ours was 60% on the example-set test split.")
    return finished(case)


@new("a binding to a fact that is not there", "anomaly", "blocked", "numeric_source_not_found")
def _():
    case = Case()
    case.claim()["numeric_bindings"][0]["source"]["fact_id"] = "F9"
    return finished(case)


@new("a binding to a fact the claim does not cite", "anomaly", "blocked", "numeric_source_not_cited")
def _():
    case = Case()
    case.claim()["cites"] = ["S1"]
    return finished(case)


@new("a displayed number with no binding", "anomaly", "draft_only", "numeric_binding_missing")
def _():
    case = Case()
    case.claim()["numeric_bindings"] = []
    return finished(case)


@new("a binding to a slot that does not exist", "anomaly", "blocked", "numeric_binding_unknown_slot")
def _():
    case = Case()
    case.claim()["numeric_bindings"].append(dict(case.claim()["numeric_bindings"][0], slot="split"))
    return finished(case)


@new("a condition of the fact that is not known", "anomaly", "draft_only", "numeric_condition_unknown")
def _():
    case = Case()
    with_fact(case, setting="unknown")
    return finished(case)


@new("a condition that is legitimately not applicable", "normal", "ready")
def _():
    case = Case()
    with_fact(case, dataset_version="not_applicable", time_id="not_applicable")
    return finished(case)


@new("an own experiment said to be an original report", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    case = Case()
    case.claim()["rendering"]["slots"]["source_role"] = "original_report"
    text = "The accuracy of ours was 74.8% on the example-set test split as reported in the original study."
    restate(case, SLOTS["value"], text)
    case.claim()["rendering"]["slots"]["source_role"] = "original_report"
    return finished(case)


@new("a scale conversion that is not in the closed list", "anomaly", "blocked", "unsupported_numeric_rule")
def _():
    case = Case()
    case.claim()["numeric_bindings"][0]["scale_conversion"] = "times_ten"
    return finished(case)


@new("the binding names an older version without a recorded history", "anomaly", "draft_only", "numeric_source_version_unverified")
def _():
    case = Case()
    case.set_content("E1", dict(case.el("E1")["content"], note="a plain edit"))
    case.refresh_deps()
    case.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(case)


@new("the binding names an older version and the lineage records that fact", "normal", "ready")
def _():
    case = Case()
    case.set_content("E1", dict(case.el("E1")["content"], note="a plain edit"))
    case.refresh_deps()
    case.claim()["numeric_bindings"][0]["source"]["version"] = 1
    case.el("E1")["lineage"] = [dict(version=1, digest=digest({"kind": "E", "content": dict(facts=[base_fact()])}),
                                     facts=[dict(fact_id="F1", fact_digest=case.facts()[0].digest)])]
    return finished(case)


@new("the displayed number cannot be rendered: no number mismatch is invented", "anomaly", "blocked", "template_slot_invalid")
def _():
    case = Case()
    case.claim()["rendering"]["slots"]["value"] = dict(decimal="74.84", places=1, percent=True)
    return finished(case)


@new("an old flag instead of display_unit is not accepted", "anomaly", "blocked", "template_slot_invalid")
def _():
    case = Case()
    case.claim()["rendering"]["slots"]["value"] = dict(decimal="74.84", places=1, percent=True, display_unit="percent")
    return finished(case)


@new("the binding names observed counts that the fact does not have", "anomaly", "draft_only", "numeric_fact_incomplete")
def _():
    case = Case()
    case.claim()["numeric_bindings"][0]["basis"] = "observed_counts"
    return finished(case)


# ======================================================================================================================
# evidence: contradictions, the register, resolutions, same observation, selection, conditions (A-63 .. A-67)
# ======================================================================================================================
def second(case, eid="E2", fact_id="F2", cite=True, **over):
    """Another E element with one fact of the same core key. By default another run (RUN-2, seed 2) with the base value."""
    over.setdefault("run_id", "RUN-2")
    over.setdefault("seed", 2)
    case.add(eid, "E", dict(facts=[base_fact(fact_id, **over)]))
    if cite:
        case.claim()["cites"].append(eid)
    return case


def conflicting(case, cite=True):
    """E2 reports 61.00 for the SAME observation as E1 (run, seed, protocol): an explicit contradiction."""
    return second(case, run_id="RUN-1", seed=1, value="61.00", cite=cite)


def entry_of(case, eid, fid, version=None):
    rows = [r for r in case.register() if r["element_id"] == eid and r["fact_id"] == fid]
    return max(rows, key=lambda r: r["version"]) if version is None else next(r for r in rows if r["version"] == version)


def ref_of(row):
    return dict(element_id=row["element_id"], fact_id=row["fact_id"], version=row["version"], fact_digest=row["fact_digest"])


def resolve(case, rid, kind, target_row, corrected_row=None, reason="data_entry_error", by="P-rev", at=400):
    case.inp["evidence_resolutions"].append(dict(
        resolution_id=rid, kind=kind, reason=reason, target=ref_of(target_row),
        corrected_to=None if corrected_row is None else ref_of(corrected_row), recorded_by=by, at=at))


@new("one observation reported twice with different values (A-63)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    return finished(conflicting(Case()))


@new("the contradiction stays when the citation is removed (A-63)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    return finished(conflicting(Case(), cite=False))


@new("the contradiction stays when a third fact is bound instead (A-63)", "anomaly", "blocked", "numeric_fact_contradiction",
     "numeric_selection_undisclosed")
def _():
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-3", seed=3)
    case.bind("CL1", "E3", "F3")
    return finished(case)


@new("the contradiction stays when the elements are listed in another order (A-63)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    case.inp["elements"].reverse()
    return finished(case)


@new("the contradiction stays under independent approvals (A-63)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    return finished(conflicting(Case("independent")))


@new("the contradiction stays when a best_of_runs selection is declared (A-63)", "anomaly", "blocked", "numeric_fact_contradiction",
     "numeric_selection_undisclosed")
def _():
    case = conflicting(Case())
    case.claim()["rendering"]["slots"].update(selection="best_of_runs", k=2)
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 2 runs).")
    case.claim()["rendering"]["slots"].update(selection="best_of_runs", k=2)
    return finished(case)


@new("a contradiction about another estimand does not stop an unrelated claim (A-63)", "normal", "ready")
def _():
    case = Case()
    case.add("E2", "E", dict(facts=[base_fact("F2", entity="other", run_id="RUN-1", seed=1, value="61.00"),
                                    base_fact("F3", entity="other", run_id="RUN-1", seed=1, value="80.00")]))
    return finished(case)


@new("a fact is moved to another split under the same id without a record (A-64)", "anomaly", "blocked", "evidence_change_unrecorded")
def _():
    case = conflicting(Case())
    case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="61.00", split="dev")]))
    case.inp["claims"][0]["cites"].remove("E2")
    return finished(case)


@new("the same move with a recorded relevance change (A-64)", "normal", "ready")
def _():
    case = conflicting(Case())
    old_row = entry_of(case, "E2", "F2")
    case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="61.00", split="dev")]))
    resolve(case, "RES-1", "relevance_changed", old_row, entry_of(case, "E2", "F2"), reason="relevance_changed")
    return finished(case)


@new("a duplicate registration retired with a record (A-64)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    return finished(case)


@new("a retired fact is bound (A-64)", "anomaly", "blocked", "numeric_source_retired")
def _():
    case = Case()
    resolve(case, "RES-1", "retired", entry_of(case, "E1", "F1"), reason="withdrawn_by_source")
    return finished(case)


@new("a resolution after the approval leaves the approval pending (A-64)", "anomaly", "blocked", "approval_impact_pending", "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    case.standard_approvals()
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    return case.finish()


@new("a resolution after an independent approval cannot be judged away (A-64)", "anomaly", "blocked", "approval_impact_pending",
     "numeric_fact_contradiction", "signature_not_applicable")
def _():
    case = conflicting(Case("independent"))
    case.standard_approvals()
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    return case.finish()


@new("a resolution of a row that is not in the register (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = Case()
    row = dict(entry_of(case, "E1", "F1"), fact_digest="a" * 64)
    resolve(case, "RES-1", "retired", row)
    return finished(case)


@new("a resolution that corrects a fact to itself (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = Case()
    row = entry_of(case, "E1", "F1")
    resolve(case, "RES-1", "corrected", row, row)
    return finished(case)


@new("a correction without a correction target (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = Case()
    resolve(case, "RES-1", "corrected", entry_of(case, "E1", "F1"))
    return finished(case)


@new("a correction to a row that does not exist (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = Case()
    resolve(case, "RES-1", "corrected", entry_of(case, "E1", "F1"), dict(entry_of(case, "E1", "F1"), version=9))
    return finished(case)


@new("two resolutions of one row: none is applied, the contradiction stays (A-64, A-73)", "anomaly", "blocked", "evidence_resolution_invalid",
     "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    row = entry_of(case, "E2", "F2")
    resolve(case, "RES-1", "retired", row, reason="duplicate_registration")
    resolve(case, "RES-2", "retired", row, reason="data_entry_error")
    return finished(case)


@new("corrections that form a cycle: every member is invalid, the contradiction stays (A-64)", "anomaly", "blocked", "evidence_resolution_invalid",
     "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    a, b = entry_of(case, "E1", "F1"), entry_of(case, "E2", "F2")
    resolve(case, "RES-1", "corrected", a, b)
    resolve(case, "RES-2", "corrected", b, a)
    return finished(case)


@new("a retired fact id is used again in a later version (A-64)", "anomaly", "blocked", "numeric_source_retired")
def _():
    # A-97: a note-only later version is still the retired fact (one node), so the binding to it is a binding to a retired fact
    case = Case()
    resolve(case, "RES-1", "retired", entry_of(case, "E1", "F1"), reason="withdrawn_by_source")
    case.set_content("E1", dict(case.el("E1")["content"], note="used again"))
    case.refresh_deps()
    return finished(case)


@new("a retired fact id is reused for another content in a later version (A-64, A-97)", "anomaly", "blocked", "evidence_resolution_invalid",
     "numeric_value_mismatch")
def _():
    case = Case()
    old = entry_of(case, "E1", "F1")
    resolve(case, "RES-1", "retired", old, reason="withdrawn_by_source")
    case.set_content("E1", dict(facts=[base_fact("F1", value="61.00")]))
    case.refresh_deps()
    return finished(case)


@new("a fact that is not in the trusted register (A-64)", "anomaly", "blocked", "evidence_register_entry_missing")
def _():
    case = Case()
    case.register_override = []
    return finished(case)


@new("a register row with another digest for the same version (A-64)", "anomaly", "blocked", "evidence_register_conflict")
def _():
    case = Case()
    case.register_override = [dict(case.register()[0], fact_digest="b" * 64)]
    return finished(case)


@new("the same observation registered twice under two ids (A-65)", "normal", "ready")
def _():
    return finished(second(Case(), run_id="RUN-1", seed=1))


@new("equal values of two runs that might be one observation are only recorded (A-65, D-4)", "normal", "ready")
def _():
    return finished(second(Case(), run_id="RUN-2", seed=1))


@new("other values of two runs that might be one observation hold the claim (A-65)", "anomaly", "draft_only", "numeric_competing_candidate")
def _():
    return finished(second(Case(), run_id="RUN-2", seed=1, value="61.00"))


@new("an exact value and a rounded value of one observation are compatible (A-65)", "normal", "ready")
def _():
    exact = dict(original_string="74.84", scale="percent", exactness="exact_decimal")
    return finished(second(Case(), run_id="RUN-1", seed=1, value_object=exact))


@new("an exact value outside the interval of the rounded value of one observation (A-65)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    exact = dict(original_string="74.90", scale="percent", exactness="exact_decimal")
    return finished(second(Case(), run_id="RUN-1", seed=1, value_object=exact))


@new("the same observation with different counts (A-65)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = Case()
    case.reset_fact(value="70/100", value_object=exact_ratio(70, 100), observed_counts=dict(numerator=70, denominator=100))
    second(case, run_id="RUN-1", seed=1, value="70/100", value_object=exact_ratio(70, 100),
           observed_counts=dict(numerator=7, denominator=10))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, ratio=[70, 100]), "The accuracy of ours was 70% on the example-set test split.")
    return finished(case)


@new("two runs with different values and no selection disclosed (A-66)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return finished(second(Case(), value="61.00"))


@new("an uncited run with another value still needs a disclosure (A-66)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return finished(second(Case(), value="61.00", cite=False))


@new("declared the only result while another run exists (A-66)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    case = second(Case(), value="61.00")
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (the only run).", selection="only_result")
    return finished(case)


def best_of(k_said, bound_value="80.00", other_value="74.84", group="GRP-1"):
    run1 = dict(run_id="RUN-1", seed=1, protocol_id="PROT-1", statistic_role="single_run", group_id=group, k=None)
    run2 = dict(run_id="RUN-2", seed=2, protocol_id="PROT-1", statistic_role="single_run", group_id=group, k=None)
    case = Case()
    case.reset_fact(value=bound_value, run=run1)
    second(case, value=other_value, run=run2)
    text = f"The accuracy of ours was {bound_value[:2]}.{bound_value[3:4]}% on the example-set test split (best of {k_said} runs)."
    restate(case, pct(1, decimal=bound_value), text, selection="best_of_runs", k=k_said)
    return finished(case)


@new("best of two runs with both runs registered and the maximum reported (A-66)", "normal", "ready")
def _():
    return best_of(2)


@new("best of three runs when two are registered (A-66)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return best_of(3)


@new("best of one run when two are registered (A-66): k below 2 is no selection, and the registered runs still say so", "anomaly", "blocked",
     "numeric_selection_conflict", "template_slot_invalid")
def _():
    return best_of(1)


@new("best of two runs but the reported value is not the maximum (A-66)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    return best_of(2, bound_value="74.84", other_value="80.00")


@new("best of runs with no run group (A-66)", "anomaly", "draft_only", "numeric_selection_undisclosed", "numeric_competing_candidate")
def _():
    return best_of(2, group=None)


@new("a preselection declared by name does not lift the hold (A-66)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    case = second(Case(), value="61.00")
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (a run that the authors state was selected before the evaluation).",
            selection="preselected_run")
    return finished(case)


def group_mean(registered, k=3, aggregation="mean", claimed="74.84", members=("70.00", "74.84", "79.68"), protocol="PROT-1"):
    exact = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
    agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="GRP-1", k=k)
    case = Case()
    case.reset_fact(aggregation=aggregation, run=agg, value_object=exact(claimed))
    for i, v in enumerate(members[:registered]):
        run = dict(run_id=f"RUN-{i + 2}", seed=i + 2, protocol_id=protocol, statistic_role="single_run", group_id="GRP-1", k=None)
        second(case, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, run=run, value_object=exact(v), cite=False)
    word = dict(mean="mean", median="median", max="maximum", min="minimum")[aggregation]
    restate(case, pct(2, decimal=claimed), f"The accuracy of ours was {claimed}% on the example-set test split ({word} over {k} runs).",
            aggregation=aggregation, selection="group_statistic", k=k)
    return finished(case)


@new("a mean over 3 runs with the 3 single runs registered (A-66, A-78)", "normal", "ready")
def _():
    return group_mean(3)


@new("a mean over 3 runs with no single run registered (A-78; the old normal control)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return group_mean(0)


@new("a mean over 3 runs with one single run registered (A-78)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return group_mean(1)


@new("a mean over 3 runs with 4 single runs registered (A-78)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    return group_mean(4, members=("70.00", "74.84", "79.68", "75.00"))


@new("a mean that lies outside its runs (A-78)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    return group_mean(3, claimed="85.00")


@new("a maximum that is the maximum of its 3 runs (A-78)", "normal", "ready")
def _():
    return group_mean(3, aggregation="max", claimed="79.68")


@new("a maximum that is not the maximum of its runs (A-78)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    return group_mean(3, aggregation="max", claimed="74.84")


@new("a minimum that is not the minimum of its runs (A-78)", "anomaly", "blocked", "numeric_selection_conflict")
def _():
    return group_mean(3, aggregation="min", claimed="74.84")


@new("a minimum that is the minimum of its runs (A-78)", "normal", "ready")
def _():
    return group_mean(3, aggregation="min", claimed="70.00")


@new("a mean over 3 runs whose single runs were made under another protocol (A-78)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    return group_mean(3, protocol="PROT-2")


@new("the same run registered twice does not make the 3 constituent runs (A-77, A-78)", "anomaly", "draft_only", "numeric_selection_undisclosed")
def _():
    case = group_mean(0)
    return case


@new("two populations, the sentence does not say which (A-67)", "anomaly", "draft_only", "numeric_condition_unreviewed")
def _():
    case = Case()
    case.reset_fact(population_id="POP-A")
    second(case, value="61.00", population_id="POP-B")
    return finished(case)


@new("two populations, the sentence names the one it is about (A-67)", "normal", "ready")
def _():
    case = Case()
    case.reset_fact(population_id="POP-A")
    second(case, value="61.00", population_id="POP-B")
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (population: POP-A).",
            qualifiers=dict(population_id="POP-A"))
    return finished(case)


@new("the sentence names a population the fact is not about (A-67)", "anomaly", "blocked", "numeric_context_mismatch")
def _():
    case = Case()
    case.reset_fact(population_id="POP-A")
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (population: POP-B).",
            qualifiers=dict(population_id="POP-B"))
    return finished(case)


# ======================================================================================================================
# document structure, claim templates, free text (A-54, A-55, A-67, A-70). Twin B: the ORIGINAL construction of 13 P1a controls.
# ======================================================================================================================
from .fixtures import descriptive_attributes, procedural_attributes, span  # noqa: E402


def twin(number, state, *codes):
    """Register the original construction of P1a control `number`, written out here as P1a built it."""
    def register(fn):
        NEW.append((f"{p1a.CONTROLS[number - 1][0]} (original construction) [P1a No.{number}]", "twin_b", fn, state, frozenset(codes), number))
        return fn
    return register


@twin(11, "draft_only", "unsupported_free_text")
def _():
    case = Case("self_confirmed")
    case.claim()["rendering"] = None
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "AP-claim", judgment_for=["rendering"])
    return case.finish()


@twin(15, "blocked", "claim_template_mismatch")
def _():
    case = Case("self_confirmed")
    text = "We plan to report the accuracy of ours on the example-set test split."
    case.set_content("C1", dict(text=text))
    case.set_content("D1", dict(text=text))
    case.refresh_deps()
    slots = {k: v for k, v in SLOTS.items() if k != "value"}
    case.claim()["rendering"] = dict(template_id="plan_statement", slots=slots, text=text)
    return case.standard_approvals().finish()


def appended(mode, number, state, *codes):
    @twin(number, state, *codes)
    def _():
        case = ready_case(mode)
        text = VALUE_TEXT + " Added sentence."
        case.set_content("D1", dict(text=text, claim_spans=[span("CL1", text, 0, len(VALUE_TEXT))]))
        return case.finish()


appended("independent", 33, "draft_only", "approval_impact_pending", "signature_not_applicable", "document_unclaimed_text")
appended("self_confirmed", 34, "draft_only", "approval_impact_pending", "document_unclaimed_text")


@twin(59, "draft_only", "approval_missing", "human_judgment_required", "unsupported_free_text")
def _():
    case = Case("self_confirmed")
    case.claim()["rendering"] = None
    return case.standard_approvals().finish()


def with_types(number, types, *codes):
    @twin(number, "blocked", *codes)
    def _():
        case = Case("independent" if number == 82 else "self_confirmed")
        case.claim()["claim_types"] = types
        if types == ["causal"]:
            case.claim()["attributes"].update(comparator=attr("declared", "control"), design=attr("declared", "randomized"),
                                              inference_mode=attr("declared", "estimation_only"))
        if types == ["comparison"]:
            case.claim()["attributes"].update(comparator=attr("declared", "baseline"), inference_mode=attr("declared", "estimation_only"))
        return case.standard_approvals().finish()


from .fixtures import attr  # noqa: E402
with_types(81, ["causal"], "unsupported_rule_required", "claim_template_mismatch")
with_types(82, ["comparison"], "unsupported_rule_required", "claim_template_mismatch")
with_types(86, ["mystery"], "unsupported_claim_type", "claim_template_mismatch")


def replaced(mode, number, *codes):
    @twin(number, "blocked", *codes)
    def _():
        case = ready_case(mode)
        before = case.el("D1")["content"]
        case.set_content("D1", dict(text="A different document.", claim_spans=before["claim_spans"]))      # old spans, new text
        return case.finish()


replaced("independent", 123, "approval_impact_pending", "signature_not_applicable", "document_span_invalid")
replaced("self_confirmed", 124, "approval_impact_pending", "document_span_invalid")


@twin(140, "blocked", "structural_conflict", "document_unclaimed_text")
def _():
    case = Case("independent")
    case.inp["claims"] = []
    case.set_content("D1", dict(text=VALUE_TEXT, claim_spans=[]))
    case.refresh_deps()
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    return case.finish()


@twin(141, "blocked", "structural_conflict", "document_claim_text_missing")
def _():
    case = Case("self_confirmed")
    import copy
    second_claim = copy.deepcopy(case.claim())
    second_claim["claim_id"] = "CL2"
    case.inp["claims"].append(second_claim)
    return case.standard_approvals().finish()


@twin(287, "draft_only", "document_unclaimed_text")
def _():
    case = ready_case("self_confirmed")
    text = VALUE_TEXT + " Added sentence."
    case.set_content("D1", dict(text=text, claim_spans=[span("CL1", text, 0, len(VALUE_TEXT))]))
    case.approve("document", "D1", "AP-doc-2", granted_at=800)
    return case.finish()


# ---- the document stands on its claims (A-54, A-55) -------------------------------------------------------------------------
def doc(case, text, spans):
    case.set_content("D1", dict(text=text, claim_spans=spans))
    case.refresh_deps()
    return case


@new("a document that states the claim sentence and a bibliography number outside the claim spans", "anomaly", "draft_only",
     "document_unclaimed_text")
def _():
    text = VALUE_TEXT + " See [12] on page 3, 2024-05-01."
    return finished(doc(Case(), text, [span("CL1", text, 0, len(VALUE_TEXT))]))


@new("a document with whitespace and line breaks around the claim sentence", "normal", "ready")
def _():
    text = "\n  " + VALUE_TEXT + "  \n"
    return finished(doc(Case(), text, [span("CL1", text, 3, 3 + len(VALUE_TEXT))]))


@new("the claim sentence is contained in the document but its span covers more", "anomaly", "blocked", "document_claim_text_missing")
def _():
    text = VALUE_TEXT + " Extra."
    return finished(doc(Case(), text, [span("CL1", text, 0, len(text))]))


@new("a document whose claim sentence says 61.0% while the claim says 74.8%", "anomaly", "blocked", "document_claim_text_missing")
def _():
    text = VALUE_TEXT.replace("74.8", "61.0")
    return finished(doc(Case(), text, [span("CL1", text, 0, len(text))]))


@new("a span with a wrong digest", "anomaly", "blocked", "document_span_invalid")
def _():
    s = span("CL1", VALUE_TEXT, 0, len(VALUE_TEXT))
    s["text_digest"] = "c" * 64
    return finished(doc(Case(), VALUE_TEXT, [s]))


@new("a span outside the text", "anomaly", "blocked", "document_span_invalid")
def _():
    s = span("CL1", VALUE_TEXT, 0, len(VALUE_TEXT))
    s["end"] += 5
    return finished(doc(Case(), VALUE_TEXT, [s]))


@new("two spans that overlap", "anomaly", "blocked", "document_span_invalid", "document_claim_text_missing", "structural_conflict")
def _():
    case = Case()
    import copy
    other = copy.deepcopy(case.claim())
    other["claim_id"], other["element_id"] = "CL2", "C1"
    text = VALUE_TEXT
    case.inp["claims"].append(other)
    return finished(doc(case, text, [span("CL1", text, 0, len(text)), span("CL2", text, 5, len(text))]))


@new("a claim with no span in the document", "anomaly", "blocked", "document_claim_text_missing", "document_unclaimed_text")
def _():
    return finished(doc(Case(), VALUE_TEXT, []))


@new("a span for a claim that does not exist", "anomaly", "blocked", "document_span_invalid")
def _():
    return finished(doc(Case(), VALUE_TEXT, [span("CL1", VALUE_TEXT, 0, len(VALUE_TEXT)), span("CL9", VALUE_TEXT, 0, 3)]))


@new("full-width spaces before the claim sentence: positions are code points, not bytes", "normal", "ready")
def _():
    text = "\u3000\u3000" + VALUE_TEXT
    return finished(doc(Case(), text, [span("CL1", text, 2, len(text))]))


@new("a claim sentence that cannot be rendered: the document structure is not evaluated", "anomaly", "blocked", "template_slot_invalid")
def _():
    case = Case()
    case.claim()["rendering"]["slots"]["metric"] = "bleu"
    return finished(case)


# ---- free text and templates (A-55, A-67) ---------------------------------------------------------------------------------------
def free_text(types, attributes, free_class, judged=("rendering", "free_text_class"), mode="self_confirmed"):
    case = Case(mode)
    case.claim().update(rendering=None, claim_types=types, attributes=attributes, numeric_bindings=[])
    if free_class is not None:
        case.claim()["free_text_class"] = free_class
    if mode == "independent":
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev", judgment_for=list(judged))
    else:
        case.approve("document", "D1", "AP-doc")
        case.approve("claim", "CL1", "AP-claim", judgment_for=list(judged))
    return case.finish()


@new("a procedural free text classified as a pointer and judged", "normal", "ready")
def _():
    return free_text(["procedural_report"], procedural_attributes(), "pointer")


@new("a procedural free text classified and judged by an independent person", "normal", "ready")
def _():
    return free_text(["procedural_report"], procedural_attributes(), "commitment", mode="independent")


@new("a procedural free text without a class", "anomaly", "draft_only", "unsupported_free_text")
def _():
    return free_text(["procedural_report"], procedural_attributes(), None, judged=("rendering",))


@new("a procedural free text whose class nobody judged", "anomaly", "draft_only", "human_judgment_required")
def _():
    return free_text(["procedural_report"], procedural_attributes(), "reference_candidate", judged=("rendering",))


@new("a procedural free text with a class outside the closed list", "anomaly", "draft_only", "unsupported_free_text")
def _():
    return free_text(["procedural_report"], procedural_attributes(), "result", judged=("rendering",))


@new("a scientific free text is never machine-confirmed by an approval", "anomaly", "draft_only", "unsupported_free_text")
def _():
    return free_text(["descriptive_estimate"], descriptive_attributes(), None, judged=("rendering",))


@new("a scientific free text classified as a pointer is still held", "anomaly", "draft_only", "unsupported_free_text")
def _():
    return free_text(["descriptive_estimate"], descriptive_attributes(), "pointer", judged=("rendering", "free_text_class"))


@new("a free-text class on a claim that has a template", "anomaly", "blocked", "claim_template_mismatch")
def _():
    case = Case()
    case.claim()["free_text_class"] = "pointer"
    return finished(case)


@new("a plan statement for a descriptive estimate", "anomaly", "blocked", "claim_template_mismatch")
def _():
    case = Case()
    text = "We plan to report the accuracy of ours on the example-set test split."
    case.claim()["rendering"] = dict(template_id="plan_statement", slots={k: v for k, v in SLOTS.items() if k != "value"}, text=text)
    case.set_content("C1", dict(text=text))
    return finished(doc(case, text, [span("CL1", text, 0, len(text))]))


@new("a value statement for a procedural report", "anomaly", "blocked", "claim_template_mismatch")
def _():
    case = Case()
    case.claim().update(claim_types=["procedural_report"], attributes=procedural_attributes())
    return finished(case)


# ======================================================================================================================
# literature provenance (A-57) and the remaining twins (16, 70, 77, 83, 137, 138)
# ======================================================================================================================
@twin(16, "blocked", "numeric_value_mismatch")
def _():
    case = Case("self_confirmed")
    text = "The accuracy of ours was 60.0% on the example-set test split."
    case.set_content("C1", dict(text=text))
    case.set_content("D1", dict(text=text))
    case.refresh_deps()
    case.claim()["rendering"] = dict(template_id="value_statement", text=text,
                                     slots=dict(SLOTS, value={"ratio": [60, 100], "places": 1, "display_unit": "percent"}))
    return case.standard_approvals().finish()


@twin(70, "blocked", "joint_condition_violated", "numeric_context_mismatch", "evidence_change_unrecorded")
def _():
    case = Case("self_confirmed")
    case.set_content("E1", dict(case.el("E1")["content"], metric="f1"))
    case.refresh_deps()
    return case.standard_approvals().finish()


@twin(77, "blocked", "structural_conflict", "numeric_source_mode_mismatch")
def _():
    case = Case("self_confirmed")
    case.claim()["claim_types"] = ["literature_report"]
    for name in ("estimand", "inference_mode"):
        case.claim()["attributes"][name] = attr("not_applicable", basis="a literature report")
    return case.standard_approvals().finish()


@twin(83, "blocked", "structural_conflict", "unsupported_rule_required", "numeric_source_mode_mismatch")
def _():
    case = Case("self_confirmed")
    case.claim()["claim_types"] = ["literature_report", "causal"]
    case.claim()["attributes"].update(evidence_basis=attr("declared", "both"), inference_mode=attr("declared", "estimation_only"),
                                      comparator=attr("declared", "control"))
    return case.standard_approvals().finish()


def cited_second(mode):
    case = Case(mode)
    case.add("E2", "E", dict(facts=[base_fact("F2", run_id="RUN-2", seed=2)]))
    case.claim()["cites"].append("E2")
    return case.standard_approvals()


@twin(137, "blocked", "approval_impact_pending", "numeric_selection_undisclosed", "evidence_change_unrecorded")
def _():
    case = cited_second("self_confirmed")
    with original_edits():
        case.set_content("E2", dict(case.el("E2")["content"], value="61.00"))
    return case.finish()


@twin(138, "blocked", "approval_impact_pending", "signature_not_applicable", "numeric_selection_undisclosed", "evidence_change_unrecorded")
def _():
    case = cited_second("independent")
    with original_edits():
        case.set_content("E2", dict(case.el("E2")["content"], value="61.00"))
    return case.finish()


def lit(mode="self_confirmed", **kw):
    case = Case(mode).literature(**kw)
    return case


@new("a published value with a recorded check that agrees", "normal", "ready")
def _():
    return finished(lit())


@new("a published value checked by a non-author in an independent case", "normal", "ready")
def _():
    return finished(lit("independent"))


@new("a secondary citation with a recorded check that agrees, quoted as an original report (A-74)", "anomaly", "blocked",
     "numeric_source_mode_mismatch")
def _():
    return finished(lit(kind="secondary_citation", role="original_report"))


@new("a secondary citation with a recorded check, quoted as a secondary source", "normal", "ready")
def _():
    return finished(lit(kind="secondary_citation"))


@new("an author summary with a recorded check, quoted as an author summary", "normal", "ready")
def _():
    return finished(lit(kind="author_summary"))


@new("a figure reading with a recorded check, quoted as a figure reading", "normal", "ready")
def _():
    return finished(lit(kind="figure_reading"))


@new("an author summary and a figure reading quoted as original reports (A-74)", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    case = lit(kind="author_summary", role="original_report")
    return finished(case)


@new("a primary text quoted as a secondary report (A-74)", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    return finished(lit(kind="primary_text", role="secondary_report"))


@new("a secondary citation that names its primary fact, registered as a primary text (A-74)", "normal", "ready")
def _():
    case = Case()
    case.add("S2", "S", dict(title="The original", facts=[s_fact("FP1", source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))]))
    case.literature(kind="secondary_citation", cited_primary=case.primary_ref("S2", "FP1"))
    case.claim()["cites"].append("S2")
    return finished(case)


@new("a secondary citation naming a primary fact that is not registered (A-74)", "anomaly", "blocked", "numeric_source_record_mismatch")
def _():
    return finished(lit(kind="secondary_citation", cited_primary=dict(element_id="S9", fact_id="FP9", version=1, fact_digest="0" * 64)))


@new("an own experiment with evidence_basis literature (A-74)", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    case = Case()
    case.claim()["attributes"]["evidence_basis"] = dict(declaration="declared", value="literature")
    return finished(case)


@new("a literature fact bound by an own-experiment descriptive estimate (A-74)", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    case = Case().literature()
    case.claim()["claim_types"] = ["descriptive_estimate"]
    case.claim()["attributes"] = descriptive_attributes()
    restate(case, SLOTS["value"], VALUE_TEXT, source_role="own_experiment")
    return finished(case)


@new("a published value declared but never checked", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(checked=False))


@new("a secondary citation never checked", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(kind="secondary_citation", checked=False))


@new("an author summary never checked", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(kind="author_summary", checked=False))


@new("a figure reading never checked", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(kind="figure_reading", checked=False))


@new("a check recorded as withdrawn", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(outcome="withdrawn"))


@new("a check recorded as disagreeing", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(outcome="disagrees"))


@new("a check made by an author in an independent case", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit("independent", checked_by="P-author"))


@new("a check record that is not among the citations", "anomaly", "draft_only", "numeric_source_unverified")
def _():
    return finished(lit(cite_check=False))


@new("a check record that names another content of the fact", "anomaly", "blocked", "numeric_source_record_mismatch")
def _():
    case = Case().literature()
    case.el("T1")["content"]["check"]["fact"]["fact_digest"] = "d" * 64
    case.el("T1")["content_digest"] = digest({"kind": "T", "content": case.el("T1")["content"]})
    case.refresh_deps()
    return finished(case)


@new("a check record for another locator than the fact's", "anomaly", "blocked", "numeric_source_record_mismatch")
def _():
    case = Case().literature()
    case.el("T1")["content"]["check"]["source"]["locator"] = "Table-9"
    case.el("T1")["content_digest"] = digest({"kind": "T", "content": case.el("T1")["content"]})
    case.refresh_deps()
    return finished(case)


@new("a published value bound to a sentence that says own experiment", "anomaly", "blocked", "numeric_source_mode_mismatch")
def _():
    case = Case().literature()
    case.claim()["claim_types"] = ["descriptive_estimate"]
    case.claim()["attributes"] = descriptive_attributes()
    return finished(case)


# ---- downgrade and legacy (SPEC 13.1, 13.12) ------------------------------------------------------------------------------------
@new("the trusted minimum rules version is above the input's", "anomaly", "blocked", "rules_version_below_trusted")
def _():
    case = Case()
    case.inp["rules"]["trusted_min_rules_version"] = "ref-rules-3"
    return finished(case)


@new("a ready P1a input is not submittable", "anomaly", "blocked", "legacy_input_not_submittable")
def _():
    from .legacy.fixtures_v1 import ready_case as v1_ready
    return v1_ready("independent").finish()


@new("an approval of the old rules version", "anomaly", "draft_only", "approval_rules_version_changed")
def _():
    case = Case().standard_approvals()
    case.approval("AP-doc")["rules_version"] = "ref-rules-1"
    return case.finish()


@new("two exact values of one observation that differ (A-50)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = Case()
    case.reset_fact(value_object=dict(original_string="74.84", scale="percent", exactness="exact_decimal"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.85", scale="percent", exactness="exact_decimal"))
    return finished(case)


@new("one run id with another seed: it is not known whether it is one observation (A-50)", "anomaly", "draft_only", "numeric_competing_candidate")
def _():
    return finished(second(Case(), run_id="RUN-1", seed=2, value="61.00"))


# ======================================================================================================================
# the first independent audit (A-71 .. A-81): each anomaly next to the legitimate input it must not be confused with
# ======================================================================================================================
import copy as _copy  # noqa: E402

from refeval import element_digest  # noqa: E402


def bare_doc(mode, spans="absent", text="Accuracy was 99.99%."):
    """A case with no claim, no evidence and one document element (what the first audit reproduced)."""
    case = Case(mode)
    inp = case.inp
    inp["claims"], inp["joint_conditions"] = [], []
    inp["elements"] = [e for e in inp["elements"] if e["id"] not in ("C1", "E1", "S1", "R1", "X1", "U1", "T1")]
    inp["document"]["includes"] = []
    case.reg_log = {}
    content = dict(text=text)
    if spans != "absent":
        content["claim_spans"] = spans
    d1 = case.el("D1")
    d1["content"], d1["depends_on"] = content, []
    d1["content_digest"] = element_digest("D", content)
    if mode == "independent":
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    else:
        case.approve("document", "D1", "AP-doc")
    return case.finish()


for _mode in ("self_confirmed", "independent"):
    for _spans, _name in (("absent", "absent"), (None, "null"), ("x", "not a list")):
        NEW.append((f"no claim and a text of 99.99%, claim_spans {_name} ({_mode}) (A-71)", "anomaly",
                    (lambda m=_mode, sp=_spans: bare_doc(m, sp)), "blocked", frozenset({"document_span_invalid"}), None))
    NEW.append((f"no claim and a text of 99.99%, claim_spans an empty list ({_mode}) (A-71)", "anomaly",
                (lambda m=_mode: bare_doc(m, [])), "draft_only", frozenset({"document_unclaimed_text"}), None))
    NEW.append((f"no claim and an empty document ({_mode}) (A-71)", "normal", (lambda m=_mode: bare_doc(m, "absent", "")), "ready", frozenset(), None))
    NEW.append((f"no claim and a document of white space only ({_mode}) (A-71)", "normal", (lambda m=_mode: bare_doc(m, [], " \n\u3000 ")),
                "ready", frozenset(), None))


@new("the document text is not a string (A-71)", "anomaly", "blocked", "document_span_invalid")
def _():
    return bare_doc("self_confirmed", [], 5)


@new("a claim and a document without claim_spans (A-71)", "anomaly", "blocked", "document_span_invalid")
def _():
    case = Case()
    case.set_content("D1", dict(text=VALUE_TEXT))
    case.el("D1")["content"].pop("claim_spans", None)
    case.el("D1")["content_digest"] = element_digest("D", case.el("D1")["content"])
    case.refresh_deps()
    return finished(case)


@new("a broken sentence and a document without claim_spans (A-71, A-81)", "anomaly", "blocked", "template_slot_invalid", "document_span_invalid")
def _():
    case = Case()
    del case.claim()["rendering"]["slots"]["dataset"]
    case.set_content("D1", dict(text=VALUE_TEXT))
    case.el("D1")["content"].pop("claim_spans", None)
    case.el("D1")["content_digest"] = element_digest("D", case.el("D1")["content"])
    case.refresh_deps()
    return finished(case)


@new("a broken sentence and a span beyond the text: the span is still judged (A-81)", "anomaly", "blocked", "template_slot_invalid", "document_span_invalid")
def _():
    case = Case()
    del case.claim()["rendering"]["slots"]["dataset"]
    d = case.el("D1")
    d["content"]["claim_spans"][0]["end"] = 999
    d["content_digest"] = element_digest("D", d["content"])
    case.refresh_deps()
    return finished(case)


@new("a broken sentence and a literature source role that does not fit: both are reported (A-81)", "anomaly", "blocked", "template_slot_invalid",
     "numeric_source_mode_mismatch")
def _():
    case = Case("independent").literature()
    case.claim()["rendering"]["slots"]["source_role"] = "own_experiment"
    del case.claim()["rendering"]["slots"]["dataset"]
    return finished(case)


@new("three anomalies: a broken sentence, a withdrawn check and a span beyond the text (A-81)", "anomaly", "blocked", "template_slot_invalid",
     "numeric_source_unverified", "document_span_invalid")
def _():
    case = Case().literature(outcome="withdrawn")
    del case.claim()["rendering"]["slots"]["dataset"]
    d = case.el("D1")
    d["content"]["claim_spans"][0]["end"] = 9999
    d["content_digest"] = element_digest("D", d["content"])
    case.refresh_deps()
    return finished(case)


@new("the same three with the sentence repaired: the other two remain (A-81)", "anomaly", "blocked", "numeric_source_unverified", "document_span_invalid")
def _():
    case = Case().literature(outcome="withdrawn")
    d = case.el("D1")
    d["content"]["claim_spans"][0]["end"] = 9999
    d["content_digest"] = element_digest("D", d["content"])
    case.refresh_deps()
    return finished(case)


# ---- A-72, A-73: versions, the register, the lineage, the resolutions
def e2_saved(mode="self_confirmed", value="74.84"):
    case = second(Case(mode), run_id="RUN-1", seed=1, value=value, cite=False)
    return case


def roll_back(mode):
    case = e2_saved(mode)
    saved = _copy.deepcopy(case.el("E2"))
    case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="61.00")]))
    register = case.register()
    case.inp["elements"] = [saved if e["id"] == "E2" else e for e in case.inp["elements"]]
    case.register_override = register
    return finished(case)


for _mode in ("self_confirmed", "independent"):
    NEW.append((f"an element rolled back to a saved version while the register keeps the newer row ({_mode}) (A-72)", "anomaly",
                (lambda m=_mode: roll_back(m)), "blocked", frozenset({"evidence_version_rollback", "evidence_change_unrecorded"}), None))


def value_changed(mode, recorded):
    case = conflicting(Case(mode))
    old_row = entry_of(case, "E2", "F2")
    case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    if recorded:
        resolve(case, "RES-1", "corrected", old_row, entry_of(case, "E2", "F2"), reason="data_entry_error")
    return finished(case)


for _mode in ("self_confirmed", "independent"):
    NEW.append((f"a contradiction removed by changing the value only, without a record ({_mode}) (A-72)", "anomaly",
                (lambda m=_mode: value_changed(m, False)), "blocked", frozenset({"evidence_change_unrecorded"}), None))
    NEW.append((f"the same change with a recorded correction of the old row ({_mode}) (A-72)", "normal",
                (lambda m=_mode: value_changed(m, True)), "ready", frozenset(), None))


@new("a change of a note only leaves the facts and the register as they were (A-72)", "normal", "ready")
def _():
    case = e2_saved()
    case.standard_approvals()
    case.set_content("E2", dict(case.el("E2")["content"], note="only a note"))
    case.approve("document", "D1", "AP-doc-2", granted_at=800)
    case.approve("claim", "CL1", "AP-claim-2", granted_at=800) if False else None
    return case.finish()


@new("a correction to a fact that is retired itself: the correction is not applied, the contradiction stays (A-72)", "anomaly", "blocked",
     "evidence_resolution_invalid", "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-3", seed=3, cite=False)
    resolve(case, "RES-1", "corrected", entry_of(case, "E2", "F2"), entry_of(case, "E3", "F3"))
    resolve(case, "RES-2", "retired", entry_of(case, "E3", "F3"))
    return finished(case)


@new("one resolution id for two retirements (A-73)", "anomaly", "blocked", "input_invalid")
def _():
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-3", seed=3, value="61.00", cite=False)
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"))
    resolve(case, "RES-1", "retired", entry_of(case, "E3", "F3"))
    return finished(case)


def order_case(first):
    case = conflicting(Case())
    row = entry_of(case, "E2", "F2")
    steps = [lambda: resolve(case, "RES-1", "retired", row, reason="duplicate_registration"), lambda: resolve(case, "RES-2", "corrected", row, row)]
    for step in (steps if first == "retired" else steps[::-1]):
        step()
    return finished(case)


for _first in ("retired", "selfref"):
    NEW.append((f"a retirement and a self-referencing correction of one fact, {_first} first (A-73)", "anomaly",
                (lambda f=_first: order_case(f)), "blocked", frozenset({"evidence_resolution_invalid", "numeric_fact_contradiction"}), None))


def lineage_case(rows):
    case = Case()
    first = case.facts()[0]
    old_content = _copy.deepcopy(case.el("E1")["content"])
    case.set_content("E1", dict(case.el("E1")["content"], note="a note only"))
    case.refresh_deps()
    case.el("E1")["lineage"] = [dict(version=1, digest=element_digest("E", old_content), facts=[dict(fact_id="F1", fact_digest=d) for d in rows(first)])]
    case.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(case)


@new("the lineage of version 1 gives the fact the digest of the current one, the register says otherwise (A-73)", "anomaly", "blocked",
     "lineage_inconsistent", "numeric_source_version_unverified", "evidence_change_unrecorded")
def _():
    case = Case()
    case.reset_fact(value="61.00")
    old = _copy.deepcopy(case.el("E1")["content"])
    case.set_content("E1", dict(facts=[base_fact(value="74.84")]))
    case.refresh_deps()
    case.rebind()
    now = case.facts()[0]
    case.el("E1")["lineage"] = [dict(version=1, digest=element_digest("E", old), facts=[dict(fact_id="F1", fact_digest=now.digest)])]
    case.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(case)


for _order, _rows in (("the right row first", lambda f: [f.digest, "0" * 64]), ("the wrong row first", lambda f: ["0" * 64, f.digest])):
    NEW.append((f"two lineage rows for one fact, {_order} (A-73)", "anomaly", (lambda r=_rows: lineage_case(r)), "blocked",
                frozenset({"lineage_inconsistent", "numeric_source_version_unverified"}), None))


@new("one fact listed twice with the same digest in a lineage row (A-73)", "anomaly", "blocked", "lineage_inconsistent", "numeric_source_version_unverified")
def _():
    return lineage_case(lambda f: [f.digest, f.digest])


@new("a complete lineage that agrees with the register: an older version may be bound (A-73)", "normal", "ready")
def _():
    return lineage_case(lambda f: [f.digest])


# ---- A-75: whole successes, the denominators of precision and recall
def accuracy_case(value_object, n_eval, counts=None, value="74.84"):
    case = Case()
    case.reset_fact(value=value, value_object=value_object, n_eval=n_eval, observed_counts=counts)
    if value != "74.84":
        restate(case, pct(1, decimal=value), f"The accuracy of ours was {value}% on the example-set test split.")
    return finished(case)


EX = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
RD = lambda v: dict(original_string=v, scale="percent", exactness="rounded", rounding="nearest_even")


@new("an exact 74.84 percent of 100 items: no whole number of successes (A-75)", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    return accuracy_case(EX("74.84"), 100)


@new("an exact 74.84 percent of 10000 items (A-75)", "normal", "ready")
def _():
    return accuracy_case(EX("74.84"), 10000)


@new("a rounded 74.8 percent of 100 items: 75 successes would print as 75.0 (A-75)", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    return accuracy_case(RD("74.8"), 100, value="74.8")


@new("a rounded 74.8 percent of 1000 items: 748 successes (A-75)", "normal", "ready")
def _():
    return accuracy_case(RD("74.8"), 1000, value="74.8")


def pr_case(metric, numerator, denominator, n_eval, variant="binary"):
    case = Case()
    case.reset_fact(metric=metric, metric_variant=variant, n_eval=n_eval, observed_counts=dict(numerator=numerator, denominator=denominator),
                    value=f"{numerator}/{denominator}", value_object=exact_ratio(numerator, denominator))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    case.set_content("R1", dict(case.el("R1")["content"], metric=metric))
    case.refresh_deps()
    text = f"The binary {metric} for positive class pos of ours was 75.00% on the example-set test split."
    restate(case, pct(2, ratio=[numerator, denominator]), text, metric=metric, metric_variant="binary", positive_class="pos")
    return finished(case)


@new("a binary precision of 30 out of 40 predicted positives among 100 evaluated items (A-75)", "normal", "ready")
def _():
    return pr_case("precision", 30, 40, 100)


@new("a binary recall of 30 out of 40 actual positives among 100 evaluated items (A-75)", "normal", "ready")
def _():
    return pr_case("recall", 30, 40, 100)


@new("a binary precision with more predicted positives than evaluated items (A-75)", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    return pr_case("precision", 30, 40, 30)


# ---- A-76: variants, positive class, states of a condition
def schema_case(**fact):
    case = Case()
    case.inp["joint_conditions"] = []
    case.reset_fact(**fact)
    return finished(case)


for _metric in ("precision", "recall", "f1"):
    NEW.append((f"{_metric} with the variant standard is not a thing (A-76)", "anomaly",
                (lambda m=_metric: schema_case(metric=m, metric_variant="standard")), "blocked", frozenset({"input_invalid"}), None))
    NEW.append((f"{_metric} binary without a positive class is not a thing (A-76)", "anomaly",
                (lambda m=_metric: schema_case(metric=m, metric_variant="binary", positive_class=None)), "blocked", frozenset({"input_invalid"}), None))


@new("accuracy with the variant macro is not a thing (A-76)", "anomaly", "blocked", "input_invalid")
def _():
    return schema_case(metric_variant="macro")


@new("a binary recall names its positive class in the fact, the sentence and the key (A-76)", "normal", "ready")
def _():
    case = Case()
    case.set_content("R1", dict(case.el("R1")["content"], metric="recall"))
    case.reset_fact(metric="recall", metric_variant="binary", positive_class="spam")
    restate(case, SLOTS["value"], "The binary recall for positive class spam of ours was 74.8% on the example-set test split.",
            metric="recall", metric_variant="binary", positive_class="spam")
    return finished(case)


@new("the sentence names another positive class than the fact (A-76)", "anomaly", "blocked", "numeric_context_mismatch")
def _():
    case = Case()
    case.set_content("R1", dict(case.el("R1")["content"], metric="recall"))
    case.reset_fact(metric="recall", metric_variant="binary", positive_class="spam")
    restate(case, SLOTS["value"], "The binary recall for positive class ham of ours was 74.8% on the example-set test split.",
            metric="recall", metric_variant="binary", positive_class="ham")
    return finished(case)


@new("a dataset version 'unspecified' is a state word, not an identifier (A-76)", "anomaly", "blocked", "input_invalid")
def _():
    return schema_case(dataset_version=dict(kind="value", id="unspecified"))


@new("a state word with other separators is refused as well (A-76)", "anomaly", "blocked", "input_invalid")
def _():
    return schema_case(setting=dict(kind="value", id="Not-Applicable"))


@new("a condition given as a bare word is not accepted: the state is stated by kind (A-76)", "anomaly", "blocked", "input_invalid")
def _():
    data = finished(Case())
    e1 = next(e for e in data["elements"] if e["id"] == "E1")
    e1["content"]["facts"][0]["setting"] = "s1"
    e1["content_digest"] = element_digest("E", e1["content"])
    return data


@new("an unknown condition is held and a not-applicable one is allowed (A-76)", "anomaly", "draft_only", "numeric_condition_unknown")
def _():
    return schema_case(dataset_version="unknown", time_id="not_applicable")


@new("a concrete dataset version and population (A-76)", "normal", "ready")
def _():
    return schema_case(dataset_version="v2", population_id="adults")


# ---- A-77: a duplicate registration is not another run
def dup_runs(k, dup_where="element"):
    run = lambda rid, seed: dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None)
    case = Case()
    case.reset_fact(run=run("RUN-1", 1))
    second(case, "E2", "F2", run_id="RUN-2", seed=2, value="61.00", run=run("RUN-2", 2), cite=False)
    dup = base_fact("F3", run_id="RUN-2", seed=2, value="61.00", run=run("RUN-2", 2))
    if dup_where == "element":
        case.el("E2")["content"]["facts"].append(dup)
        case.el("E2")["content_digest"] = element_digest("E", case.el("E2")["content"])
    else:
        case.add("E3", "E", dict(facts=[dup]))
    case.reg_log = {}
    case.log_register()
    case.refresh_deps()
    case.rebind()
    restate(case, SLOTS["value"], f"The accuracy of ours was 74.8% on the example-set test split (best of {k} runs).", selection="best_of_runs", k=k)
    return finished(case)


for _where in ("element", "another element"):
    NEW.append((f"best of 3 runs with two real runs and the second registered twice, in the same {_where} (A-77)" if _where == "element" else
                "best of 3 runs with two real runs and the second registered again in another element (A-77)", "anomaly",
                (lambda w=_where: dup_runs(3, w)), "draft_only", frozenset({"numeric_selection_undisclosed"}), None))
    NEW.append((f"best of 2 runs with two real runs and a duplicate registration ({_where}) (A-77)", "normal",
                (lambda w=_where: dup_runs(2, w)), "ready", frozenset(), None))
# the duplicate that disagrees with its twin is a contradiction, not a run
NEW.append(("best of 2 runs, the second run registered twice with different values (A-77)", "anomaly",
            (lambda: dup_runs(2)), "ready", frozenset(), None))
NEW.pop()


# ---- A-79: printed resolution, display cap
@new("a printed 74.8 shown as 74.80 (A-79)", "anomaly", "blocked", "numeric_precision_overstated")
def _():
    case = Case()
    with_fact(case, value="74.8")
    restate(case, pct(2, decimal="74.8"), "The accuracy of ours was 74.80% on the example-set test split.")
    return finished(case)


@new("a rounded value with display_places_max 0 shown with one decimal (A-79)", "anomaly", "blocked", "numeric_precision_overstated")
def _():
    case = Case()
    with_fact(case, value_object=dict(original_string="74.84", scale="percent", exactness="rounded", rounding="nearest_even", display_places_max=0))
    return finished(case)


@new("the same value shown without decimals, within display_places_max 0 (A-79)", "normal", "ready")
def _():
    case = Case()
    with_fact(case, value_object=dict(original_string="74.84", scale="percent", exactness="rounded", rounding="nearest_even", display_places_max=0))
    restate(case, pct(0, decimal="74.84"), "The accuracy of ours was 75% on the example-set test split.")
    return finished(case)


# ---- A-80: the source's rounding rule, once, from the exact count
def counts_case(n, reported, shown, places=1):
    case = Case()
    case.reset_fact(value=reported, observed_counts=dict(numerator=n, denominator=10000), n_eval=10000, value_object=RD(reported))
    case.bind("CL1", "E1", "F1", basis="observed_counts")
    restate(case, pct(places, ratio=[n, 10000]), f"The accuracy of ours was {shown}% on the example-set test split.")
    return finished(case)


@new("7485/10000 and a reported 74.8: the even rounding (A-80)", "normal", "ready")
def _():
    return counts_case(7485, "74.8", "74.8")


@new("7485/10000 and a reported 74.9: not what the rounding gives (A-80)", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    return counts_case(7485, "74.9", "74.8")


@new("7495/10000 and a reported 75.0: the even rounding (A-80)", "normal", "ready")
def _():
    return counts_case(7495, "75.0", "75.0")


@new("7495/10000 and a reported 74.9 (A-80)", "anomaly", "blocked", "numeric_fact_inconsistent")
def _():
    return counts_case(7495, "74.9", "75.0")


@new("an exact 74.79 and a truncated 74.8 of one observation (A-80)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = Case()
    case.reset_fact(value_object=EX("74.79"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="truncate"))
    restate(case, pct(2, decimal="74.79"), "The accuracy of ours was 74.79% on the example-set test split.")
    return finished(case)


@new("an exact 74.85 and a truncated 74.8 of one observation (A-80)", "normal", "ready")
def _():
    case = Case()
    case.reset_fact(value_object=EX("74.85"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="truncate"))
    restate(case, pct(2, decimal="74.85"), "The accuracy of ours was 74.85% on the example-set test split.")
    return finished(case)


@new("an exact 74.85 and a truncation of an unknown rounding rule: no half-step is assumed (A-80)", "normal", "ready")
def _():
    case = Case()
    case.reset_fact(value_object=EX("74.85"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="unknown"))
    restate(case, pct(2, decimal="74.85"), "The accuracy of ours was 74.85% on the example-set test split.")
    return finished(case)


@new("two rounded values of one observation whose intervals only touch at an excluded end (A-80)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = Case()
    case.reset_fact(value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_away"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.9", scale="percent", exactness="rounded", rounding="nearest_away"))
    restate(case, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


@new("the same two values, rounded half to even with 74.8 even: the touching end belongs to 74.8 only (A-80)", "anomaly", "blocked", "numeric_fact_contradiction")
def _():
    case = Case()
    case.reset_fact(value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_even"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.9", scale="percent", exactness="rounded", rounding="nearest_even"))
    restate(case, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


# A-114: the only value both records allow is 74.85, an END of both intervals whose rounding implementation is not known: the
# observation is consistent, but how each source rounded is not settled (the expectation changed from ready in the fourth audit; the
# input is unchanged). The normal control after it keeps "two unspecified values that may be one value" with an inner common value.
@new("the same two values with an unspecified tie rule: they may be one value (A-80)", "anomaly", "draft_only", "numeric_rounding_boundary")
def _():
    case = Case()
    case.reset_fact(value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_unspecified"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.9", scale="percent", exactness="rounded", rounding="nearest_unspecified"))
    restate(case, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


@new("74.8 and 74.81 with an unspecified tie rule: one observation, an inner common value (A-80, A-114)", "normal", "ready")
def _():
    case = Case()
    case.reset_fact(value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_unspecified"))
    second(case, run_id="RUN-1", seed=1, value_object=dict(original_string="74.81", scale="percent", exactness="rounded", rounding="nearest_unspecified"))
    restate(case, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


@new("74.8 and 74.84 and nothing says they are one observation (A-80)", "anomaly", "draft_only", "numeric_competing_candidate")
def _():
    return finished(second(Case(), run_id="RUN-2", seed=None, value="74.8"))


# ======================================================================================================================
# the second independent audit (A-83 .. A-90): the builders are those of tests/repro_audit2.py (they use the fixtures API only), so the
# same inputs run against the audited commit and the corrected tree
# ======================================================================================================================
def _r2():
    from . import repro_audit2
    return repro_audit2


def add(name, kind, state, codes, builder, twin=None):
    NEW.append((name, kind, builder, state, frozenset(codes), twin))


EXACT = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
ROUND = lambda v, rule="nearest_even": dict(original_string=v, scale="percent", exactness="rounded", rounding=rule)

# ---- A-83: the order of two reported values is decided by their intervals, ends included
for _mode in ("self_confirmed", "independent"):
    # A-93: two PRINTED 74.84 are not a true tie (each may stand for any share that prints so): the order is held until it can be decided
    for _v, _state, _codes in (("74.83", "ready", ()), ("74.84", "draft_only", ("numeric_selection_undisclosed",)), ("74.85", "blocked", ("numeric_selection_conflict",)),
                               ("74.86", "blocked", ("numeric_selection_conflict",))):
        add(f"best of 2 runs, the bound 74.84 and the other run {_v} ({_mode}) (A-83)", "normal" if _state == "ready" else "anomaly", _state, _codes,
            (lambda m=_mode, v=_v: _r2().best_of_pair(m, v)))


def pair(name, bound, other, state, codes, rule=None, other_rule=None, kind=None):
    bo = ROUND(bound, rule) if rule else None
    oo = ROUND(other, other_rule or rule) if (other_rule or rule) else None
    add(name, kind or ("normal" if state == "ready" else "anomaly"), state, codes,
        lambda: _r2().best_of_pair("self_confirmed", other, bound=bound, bound_object=bo, other_object=oo))


pair("an odd last digit: the bound 74.85 above the other run 74.84 (A-83)", "74.85", "74.84", "ready", ())
pair("an odd last digit: the bound 74.85 below the other run 74.86 (A-83)", "74.85", "74.86", "blocked", ("numeric_selection_conflict",))
pair("two exact values: the bound 74.84 below the other run 74.85 (A-83)", "74.84", "74.85", "blocked", ("numeric_selection_conflict",), rule=None)
pair("rounded away from zero: the bound 74.84 and the other run 74.85 meet at an end that belongs to 74.85 only (A-83)", "74.84", "74.85",
     "blocked", ("numeric_selection_conflict",), rule="nearest_away")
pair("an unspecified tie rule: the bound 74.84 and the other run 74.85 may be one value, the order is undecidable (A-83)", "74.84", "74.85",
     "draft_only", ("numeric_selection_undisclosed",), rule="nearest_unspecified")
pair("truncated values: the bound 74.84 and the other run 74.85 do not meet (A-83)", "74.84", "74.85", "blocked", ("numeric_selection_conflict",), rule="truncate")
pair("an unknown rounding: the bound 74.84 and the other run 74.85 overlap (A-83)", "74.84", "74.85", "draft_only", ("numeric_selection_undisclosed",), rule="unknown")
pair("the same reported value twice: the true order is not known (A-83, A-93)", "74.84", "74.84", "draft_only", ("numeric_selection_undisclosed",))
for _mode in ("self_confirmed", "independent"):
    add(f"the same EXACT value twice: a true tie, both are best ({_mode}) (A-93)", "normal", "ready", (),
        (lambda m=_mode: _r2().best_of_pair(m, "74.84", bound_object=EXACT("74.84"), other_object=EXACT("74.84"))))
pair("near zero: the bound 0.00 below the other run 0.01 (A-83)", "0.00", "0.01", "blocked", ("numeric_selection_conflict",))
pair("near one hundred: the bound 100.00 above the other run 99.99 (A-83)", "100.00", "99.99", "ready", ())
pair("near one hundred: the bound 99.99 below the other run 100.00 (A-83)", "99.99", "100.00", "blocked", ("numeric_selection_conflict",))

# ---- A-84: every constituent run is sound on its own, and runs of another protocol are no members
for _mode in ("self_confirmed", "independent"):
    add(f"a constituent run of 61.00 with counts 98/100 ({_mode}) (A-84)", "anomaly", "blocked", ("numeric_fact_inconsistent", "numeric_selection_conflict"),
        (lambda m=_mode: _r2().f2_counts(m, EXACT("61.00"), dict(numerator=98, denominator=100), 100)))
    add(f"a constituent run of exact 61.23 over 100 items ({_mode}) (A-84)", "anomaly", "blocked", ("numeric_fact_inconsistent",),
        (lambda m=_mode: _r2().f2_counts(m, EXACT("61.23"), None, 100, value="61.23")))
    add(f"a constituent run under another protocol is no member ({_mode}) (A-84)", "anomaly", "draft_only",
        ("numeric_selection_undisclosed", "numeric_competing_candidate"),
        (lambda m=_mode: _r2().f2_counts(m, EXACT("61.00"), None, None, protocol="PROT-2")))
add("a maximum over two runs, one with counts that contradict its value (A-84)", "anomaly", "blocked", ("numeric_fact_inconsistent", "numeric_selection_conflict"),
    (lambda: _r2().max_group(True)))
add("a maximum over two sound runs (A-84)", "normal", "ready", (), (lambda: _r2().max_group(False)))

# ---- A-85: a duplicate record, or the id of a record, changes nothing
add("best of 2 runs, the bound run registered a second time (A-85)", "normal", "ready", (), (lambda: _r2().dup_case("bound")))
add("best of 2 runs, the other run registered a second time (A-85)", "normal", "ready", (), (lambda: _r2().dup_case("other")))
add("a maximum over two runs; the exact record of run 1 has the id A and the rounded one Z (A-85)", "normal", "ready", (), (lambda: _r2().max_ids("A", "Z")))
add("the same with the ids exchanged (A-85)", "normal", "ready", (), (lambda: _r2().max_ids("Z", "A")))
for _ids in (("A", "Z"), ("Z", "A")):
    add(f"the same, the rounded record listed before the exact one, ids {_ids} (A-85)", "normal", "ready", (),
        (lambda i=_ids: _r2().max_ids(i[0], i[1], rounded_first=True)))

# ---- A-86: a printed value, a value recomputed from counts and an own experiment are different derivations
add("a printed 74.8 quoted as printed, original report (A-86)", "normal", "ready", (), (lambda: _r2().counts_original("value")))
add("the recomputed 74.84 from the counts quoted as the original report (A-86)", "anomaly", "blocked", ("unsupported_numeric_rule",),
    (lambda: _r2().counts_original("observed_counts")))

# ---- A-87: the cited primary fact must be a live, current, cited fact of the same measure
add("a secondary citation naming its primary fact, current and cited (A-87)", "normal", "ready", (), (lambda: _r2().secondary_with_primary("none")))
add("the cited primary measures another metric (A-87)", "anomaly", "blocked", ("numeric_source_record_mismatch",), (lambda: _r2().secondary_with_primary("metric")))
add("the cited primary is of another split (A-87)", "anomaly", "blocked", ("numeric_source_record_mismatch",), (lambda: _r2().secondary_with_primary("split")))
add("the cited primary was retired (A-87)", "anomaly", "blocked", ("numeric_source_record_mismatch",),
    (lambda: _r2().secondary_with_primary("retired")))
add("the cited primary is not among the claim's citations (A-87)", "anomaly", "blocked", ("numeric_source_record_mismatch",),
    (lambda: _r2().secondary_with_primary("uncited")))


def check_dated(offset, mode="self_confirmed", granted_at=None, also_old=False):
    case = Case(mode).literature()
    case.el("T1")["content"]["check"]["checked_at"] = offset
    case.el("T1")["content_digest"] = element_digest("T", case.el("T1")["content"])
    case.refresh_deps()
    if also_old:
        case.standard_approvals()                      # given at 500, before the check existed
    case.standard_approvals(granted_at=granted_at, suffix="-new" if also_old else "")
    return case.finish()


add("a check dated before the evaluation (A-87)", "anomaly", "draft_only", ("approval_predates_record",), (lambda: check_dated(999)))
add("a check dated after the evaluation (A-87)", "anomaly", "blocked", ("numeric_source_record_mismatch", "approval_predates_record"), (lambda: check_dated(1001)))
# A-98: an approval cannot have covered a record that was made after it; the time of the approval is not earlier than the record's
for _mode in ("self_confirmed", "independent"):
    add(f"a check dated 400, approvals given at 500 ({_mode}) (A-98)", "normal", "ready", (), (lambda m=_mode: check_dated(400, m)))
    add(f"a check dated 500, approvals given at 500: the same time is allowed ({_mode}) (A-98)", "normal", "ready", (), (lambda m=_mode: check_dated(500, m)))
    add(f"a check dated 501, approvals given at 500 ({_mode}) (A-98)", "anomaly", "draft_only", ("approval_predates_record",), (lambda m=_mode: check_dated(501, m)))
    add(f"a check dated 999, approvals given at 500 ({_mode}) (A-98)", "anomaly", "draft_only", ("approval_predates_record",), (lambda m=_mode: check_dated(999, m)))
    add(f"a check dated 999, approvals given afterwards at 999 ({_mode}) (A-98)", "normal", "ready", (), (lambda m=_mode: check_dated(999, m, granted_at=999)))
    add(f"a check dated 999, new approvals at 1000 next to the old ones at 500 ({_mode}) (A-98)", "normal", "ready", (),
        (lambda m=_mode: check_dated(999, m, granted_at=1000, also_old=True)))
    add(f"a check dated 1001, after the evaluation, approvals given at 1000 ({_mode}) (A-98)", "anomaly", "blocked",
        ("numeric_source_record_mismatch", "approval_predates_record"), (lambda m=_mode: check_dated(1001, m, granted_at=1000)))


def retired_at(at, mode="self_confirmed", granted_at=None, unrelated=False):
    case = conflicting(Case(mode))
    if unrelated:
        case.add("E5", "E", dict(facts=[base_fact("F5", entity="other", run_id="RUN-9", seed=9, value="50.00")]))
        resolve(case, "RES-1", "retired", entry_of(case, "E5", "F5"), reason="duplicate_registration", at=at)
        resolve(case, "RES-2", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration", at=400)
    else:
        resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration", at=at)
    case.standard_approvals(granted_at=granted_at)
    return case.finish()


for _mode in ("self_confirmed", "independent"):
    add(f"a retirement recorded at 900, approvals given at 500 ({_mode}) (A-98)", "anomaly", "blocked", ("approval_predates_record", "numeric_fact_contradiction"), (lambda m=_mode: retired_at(900, m)))
    add(f"a retirement recorded at 400, approvals given at 500 ({_mode}) (A-98)", "anomaly", "blocked", ("numeric_fact_contradiction",), (lambda m=_mode: retired_at(400, m)))
    add(f"a retirement recorded at 900, approvals given afterwards at 950 ({_mode}) (A-98)", "anomaly", "blocked", ("numeric_fact_contradiction",), (lambda m=_mode: retired_at(900, m, granted_at=950)))
    add(f"a later retirement of an unrelated fact does not touch the approvals ({_mode}) (A-98)", "anomaly", "blocked", ("numeric_fact_contradiction",), (lambda m=_mode: retired_at(900, m, unrelated=True)))
add("a check record without checked_at (A-87)", "anomaly", "draft_only", ("numeric_source_unverified",), (lambda: _no_checked_at()))


def _no_checked_at():
    case = Case().literature()
    del case.el("T1")["content"]["check"]["checked_at"]
    case.el("T1")["content_digest"] = element_digest("T", case.el("T1")["content"])
    case.refresh_deps()
    return finished(case)


# ---- A-88: a register key that is listed twice is trusted for nothing, in any order
for _first, _name in ((False, "the sound row first"), (True, "the unsound row first")):
    add(f"a duplicated register row, {_name}: the same stop reasons (A-88)", "anomaly", "blocked",
        ("evidence_register_conflict", "evidence_resolution_invalid", "numeric_fact_contradiction"), (lambda f=_first: _r2().dup_register(f)))


def triple_register(order):
    case = conflicting(Case())
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    rows = case.register()
    target = next(r for r in rows if r["element_id"] == "E2" and r["fact_id"] == "F2")
    copies = [dict(target), dict(target, fact_digest="0" * 64), dict(target)]
    case.register_override = [r for r in rows if r is not target] + [copies[i] for i in order]
    return finished(case)


for _order in ((0, 1, 2), (1, 0, 2), (2, 1, 0)):
    add(f"a register key listed three times, two of them identical, order {_order} (A-88)", "anomaly", "blocked",
        ("evidence_register_conflict", "evidence_resolution_invalid", "numeric_fact_contradiction"), (lambda o=_order: triple_register(o)))


def identical_duplicate():
    case = Case()
    rows = case.register()
    case.register_override = rows + [dict(rows[0])]
    return finished(case)


add("a register row repeated unchanged (A-88)", "anomaly", "blocked", ("evidence_register_conflict",),
    (lambda: identical_duplicate()))

# ---- A-89: a correction names the successor of what changed, and survives a later note-only edit
add("an in-place change of E2 explained by a correction to an unrelated fact E3 (A-89)", "anomaly", "blocked",
    ("evidence_change_unrecorded", "evidence_resolution_invalid"), (lambda: _r2().corrected_elsewhere()))
add("a legitimate correction to version 2, then a note-only version 3 (A-89)", "normal", "ready", (), (lambda: _r2().note_after_correction()))
for _kind in ("secondary_citation", "author_summary", "figure_reading"):
    add(f"a {_kind} changed to a primary text in place, without a record (A-89)", "anomaly", "blocked", ("evidence_change_unrecorded",),
        (lambda k=_kind: _r2().source_kind_change(k)))
add("the k of a registered maximum changed from 2 to 3 without a record (A-89)", "anomaly", "blocked", ("evidence_change_unrecorded",), (lambda: _r2().k_changed()))

# ---- A-90: the counts of a record are a constraint of the observation
for _n, _state, _codes in ((7481, "blocked", ("numeric_fact_contradiction",)), (7484, "ready", ()), (7485, "blocked", ("numeric_fact_contradiction",))):
    add(f"one observation: counts {_n}/10000 printed 74.8, and an exact 74.84 (A-90)", "normal" if _state == "ready" else "anomaly", _state, _codes,
        (lambda n=_n: _r2().counts_vs_exact(n)))

# ---- A-99: an earlier /2 input is identified, not evaluated
def superseded(name):
    import json
    import pathlib
    path = pathlib.Path(__file__).resolve().parent / "legacy2" / "frozen_c8bd0da.json"
    return next(r["input"] for r in json.loads(path.read_text(encoding="utf-8"))["inputs"] if r["name"] == name)


add("an input of the earlier schema refeval-input/2 that was ready is identified and not evaluated (A-99)", "anomaly", "blocked", ("input_schema_superseded",),
    (lambda: superseded("normal independent confirmation")))


# ---- A-91: the depth of the input is limited as a whole, at the boundary
def nested_note(depth):
    case = Case("independent")
    note = "note"
    for _ in range(depth):
        note = [note]
    case.set_content("U1", dict(note=note))
    case.refresh_deps()
    return case.standard_approvals().finish()


for _depth, _state, _codes in ((10, "ready", ()), (12, "ready", ()), (13, "blocked", ("input_invalid",)), (14, "blocked", ("input_invalid",)),
                               (15, "blocked", ("input_invalid",)), (16, "blocked", ("input_invalid",)), (18, "blocked", ("input_invalid",))):
    add(f"a note nested {_depth} lists deep inside an unrelated element (A-91)", "normal" if _state == "ready" else "anomaly", _state, _codes,
        (lambda d=_depth: nested_note(d)))


def n_eval_pair(other):
    """A printed 75 over 100 items, and an exact record of the same observation: 74.84 lies inside the interval of 75 but needs more than
    100 items, so only the n_eval constraint (not the intervals) can tell."""
    case = Case()
    case.reset_fact(value="75", value_object=ROUND("75"), n_eval=100)
    second(case, run_id="RUN-1", seed=1, value_object=EXACT(other))
    restate(case, pct(0, decimal="75"), "The accuracy of ours was 75% on the example-set test split.")
    return finished(case)


add("one observation: 100 items and a record that needs more items for its exact value (A-90)", "anomaly", "blocked", ("numeric_fact_contradiction",),
    (lambda: n_eval_pair("74.84")))
add("one observation: 100 items and a record whose exact value fits (A-90)", "normal", "ready", (), (lambda: n_eval_pair("75.00")))


def cited(change):
    """A secondary citation of a primary fact; `change` damages the reference or the primary in one way."""
    case = Case()
    over = dict(value="61.00") if change == "value" else {}
    primary = s_fact("FP1", source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None), **over)
    case.add("S2", "S", dict(title="The original", facts=[primary]))
    ref = case.primary_ref("S2", "FP1")
    if change == "version":
        ref = dict(ref, version=ref["version"] + 1)
    elif change == "digest":
        ref = dict(ref, fact_digest="0" * 64)
    case.literature(kind="secondary_citation", cited_primary=ref)
    case.claim()["cites"].append("S2")
    return finished(case)


for _change, _text in (("version", "another version"), ("digest", "another content"), ("value", "another value")):
    add(f"a cited primary with {_text} than the secondary citation names or says (A-87)", "anomaly", "blocked",
        ("numeric_source_record_mismatch",) + (("numeric_selection_undisclosed",) if _change == "value" else ()), (lambda c=_change: cited(c)))


def correction_to_a_changed_fact():
    """E2/F2 contradicts E1 and is corrected to E3/F3 version 1, but E3/F3 has changed since (version 2, itself properly corrected): the
    row it names no longer carries on, so the correction is not valid and the contradiction stays."""
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-3", seed=3, value="33.00", split="dev", cite=False)
    old_f3 = entry_of(case, "E3", "F3")
    case.set_content("E3", dict(facts=[base_fact("F3", run_id="RUN-3", seed=3, value="34.00", split="dev")]))
    resolve(case, "RES-1", "corrected", old_f3, entry_of(case, "E3", "F3"), reason="data_entry_error")
    resolve(case, "RES-2", "corrected", entry_of(case, "E2", "F2"), old_f3, reason="duplicate_registration")
    return finished(case)


add("a correction to a row that no longer carries on (A-89)", "anomaly", "blocked", ("evidence_resolution_invalid", "numeric_fact_contradiction"),
    (lambda: correction_to_a_changed_fact()))


def counts_unknown_identity():
    case = Case()
    case.reset_fact(value="74.8", value_object=ROUND("74.8"), observed_counts=dict(numerator=7481, denominator=10000), n_eval=10000)
    second(case, run_id="RUN-2", seed=1, value_object=ROUND("74.8"))
    restate(case, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(case)


add("exact counts 74.81 against a printed 74.8 of a record whose identity is not known (A-90)", "anomaly", "draft_only", ("numeric_competing_candidate",),
    (lambda: counts_unknown_identity()))


# ==== supplementary instructions of the third audit: DOTS (run identity, correction terminals, approval order) and A-101 .. A-106 ====
def _r4():
    from . import repro_audit4
    return repro_audit4


_PROBE = {}


def _from_repro(ident, label):
    """The builder of a case of tests/repro_audit4.py (the same inputs that were run against c8bd0da)."""
    def build():
        return next(fn for i, lab, fn, _e in _r4().CASES if i == ident and lab == label)()
    return build


_SUPPLEMENT = [
    # (repro id, repro label, kind, state, codes)
    ("DOTS-1", "three distinct runs, best of 2 (self_confirmed)", "anomaly", "blocked", ("numeric_selection_conflict",)),
    ("DOTS-1", "three distinct runs and an unknown bridge, best of 2 (self_confirmed, (0, 1, 2))", "anomaly", "blocked", ("numeric_selection_conflict",)),
    ("DOTS-1", "three distinct runs and an unknown bridge, best of 2 (independent, (2, 1, 0))", "anomaly", "blocked", ("numeric_selection_conflict",)),
    ("DOTS-3", "the only run (self_confirmed)", "normal", "ready", ()),
    ("DOTS-3", "the only run, and an equal value of unknown identity (self_confirmed)", "anomaly", "draft_only", ("numeric_selection_undisclosed",)),
    ("DOTS-3", "the only run, and an equal value of unknown identity (independent)", "anomaly", "draft_only", ("numeric_selection_undisclosed",)),
    ("DOTS-5", "A corrected to B v1, a note-only v2 of B, B v2 retired (self_confirmed)", "anomaly", "draft_only", ("evidence_correction_unresolved",)),
    ("DOTS-5", "A corrected to B v1, a note-only v2 of B, B v2 retired (independent)", "anomaly", "draft_only", ("evidence_correction_unresolved",)),
    ("DOTS-7", "X approved, corrected to Y and back to X: the old approval does not come back (self_confirmed)", "anomaly", "draft_only",
     ("approval_impact_pending", "approval_revoked")),
    ("DOTS-7", "X approved, corrected to Y and back to X: the old approval does not come back (independent)", "anomaly", "draft_only",
     ("approval_impact_pending", "approval_revoked", "signature_not_applicable")),
    ("DOTS-7", "X, Y, X with the corrections recorded and approved again (self_confirmed)", "normal", "ready", ()),
    ("DOTS-7", "X, Y, X with the corrections recorded and approved again (independent)", "normal", "ready", ()),
]
for _mode in ("self_confirmed", "independent"):
    _SUPPLEMENT += [
        ("A-101", f"74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all ({_mode}, order (0, 1), cited True)", "anomaly",
         "blocked", ("numeric_fact_contradiction",)),
        ("A-101", f"74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all ({_mode}, order (1, 0), cited False)", "anomaly",
         "blocked", ("numeric_fact_contradiction",)),
        ("A-101", f"the same over 1000 items: 748 successes fit all ({_mode})", "normal", "ready", ()),
        ("A-103", f"best 66.7 over 3 items (2/3) next to 66.7 over 1000 (667/1000): the other is higher ({_mode})", "anomaly", "blocked",
         ("numeric_selection_conflict", "numeric_sample_size_differs")),
        ("A-103", f"best 66.7 over 1000 next to 66.7 over 3: higher, but the samples differ ({_mode})", "anomaly", "draft_only", ("numeric_sample_size_differs",)),
        ("A-103", f"best 74.8 over 5000 next to 74.8 over 4000: the order is not known ({_mode})", "anomaly", "draft_only",
         ("numeric_selection_undisclosed", "numeric_sample_size_differs")),
        ("A-105", f"14.37 over 160 items, decimal nearest_even (23/160 = 14.375 rounds to 14.38) ({_mode})", "anomaly", "blocked", ("numeric_fact_inconsistent",)),
        ("A-105", f"14.37 over 160 items, rounding implementation not known: only the end 14.375 fits ({_mode})", "anomaly", "draft_only", ("numeric_rounding_boundary",)),
        ("A-105", f"14.38 over 160 items, nearest_even ({_mode})", "normal", "ready", ()),
        ("A-105", f"0.00 over 160 items, implementation not known ({_mode})", "normal", "ready", ()),
        ("A-105", f"100.00 over 160 items, implementation not known ({_mode})", "normal", "ready", ()),
        ("A-106", f"primary 74.8, citation 74.84 ({_mode})", "anomaly", "draft_only", ("numeric_source_unverified",)),
        ("A-106", f"primary 74.84, citation 74.8 ({_mode})", "normal", "ready", ()),
    ]
    for _metric in ("precision", "recall"):
        for _where in ("split over two records", "in one record"):
            _SUPPLEMENT += [
                ("A-102", f"{_metric} 60/120 and n_eval 100, {_where} ({_mode})", "anomaly", "blocked",
                 ("numeric_fact_contradiction",) if _where.startswith("split") else ("numeric_fact_inconsistent",)),
                ("A-102", f"{_metric} 30/40 and n_eval 100, 75.0, {_where} ({_mode})", "normal", "ready", ()),
            ]
    for _claimed, _state in (("41.7", "blocked"), ("49.9", "blocked"), ("50.0", "ready")):
        _SUPPLEMENT.append(("A-104", f"mean {_claimed} of 1/3 (33.3) and 2/3 (66.7) over 3 items ({_mode})", "normal" if _state == "ready" else "anomaly",
                            _state, () if _state == "ready" else ("numeric_selection_conflict",)))
    for _claimed, _state in (("45.0", "blocked"), ("50.0", "ready")):
        _SUPPLEMENT.append(("A-104", f"mean {_claimed} of 2/10 and 8/10 ({_mode})", "normal" if _state == "ready" else "anomaly",
                            _state, () if _state == "ready" else ("numeric_selection_conflict",)))
    for _claimed, _state in (("60.0", "blocked"), ("50.0", "ready")):
        _SUPPLEMENT.append(("A-104", f"median {_claimed} of 2/10, 5/10 and 8/10 ({_mode})", "normal" if _state == "ready" else "anomaly",
                            _state, () if _state == "ready" else ("numeric_selection_conflict",)))

for _ident, _label, _kind, _state, _codes in _SUPPLEMENT:
    add(f"{_label} ({_ident})", _kind, _state, _codes, _from_repro(_ident, _label))


def unknown_then_confirmed(confirmed, mode="self_confirmed"):
    """A record of the same run with no seed is of unknown identity (a competing candidate); version 2 records its seed, with the
    correction of version 1, and the record becomes the same observation as E1 (DOTS: an unknown identity confirmed with a basis)."""
    case = Case(mode)
    second(case, run_id="RUN-1", seed=None, value_object=ROUND("74.8"), value="74.8")
    if confirmed:
        old = entry_of(case, "E2", "F2")
        case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value_object=ROUND("74.8"), value="74.8")]))
        resolve(case, "RES-1", "corrected", old, entry_of(case, "E2", "F2"), reason="data_entry_error")
    return finished(case)


add("a record of the same run without its seed: identity unknown (DOTS)", "anomaly", "draft_only", ("numeric_competing_candidate",),
    (lambda: unknown_then_confirmed(False)))
for _mode in ("self_confirmed", "independent"):
    add(f"the seed recorded with a correction: the record is the same observation ({_mode}) (DOTS)", "normal", "ready", (),
        (lambda m=_mode: unknown_then_confirmed(True, m)))


def another_metric_of_a_run(mode="self_confirmed"):
    """Best of 2 runs; run 2 also reports its balanced accuracy: another measure of the same run, not a third run (DOTS)."""
    case = Case(mode)
    case.reset_fact(run=dict(run_id="RUN-1", seed=1, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None), value_object=EXACT("74.84"))
    grun = dict(run_id="RUN-2", seed=2, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None)
    case.add("E2", "E", dict(facts=[base_fact("F2", run_id="RUN-2", seed=2, run=grun, value_object=EXACT("61.00")),
                                    base_fact("F3", run_id="RUN-2", seed=2, run=grun, metric_variant="balanced", value_object=EXACT("90.00"))]))
    restate(case, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
    return finished(case)


for _mode in ("self_confirmed", "independent"):
    add(f"best of 2 runs, run 2 also reports another metric (balanced accuracy 90.00): still 2 runs ({_mode}) (DOTS)", "normal", "ready", (),
        (lambda m=_mode: another_metric_of_a_run(m)))


def merged_corrections():
    """Two different wrong records of E1's observation are both corrected to E1/F1 itself: a legitimate merge (DOTS)."""
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-1", seed=1, value="62.00", cite=False)
    resolve(case, "RES-1", "corrected", entry_of(case, "E2", "F2"), entry_of(case, "E1", "F1"))
    resolve(case, "RES-2", "corrected", entry_of(case, "E3", "F3"), entry_of(case, "E1", "F1"))
    return finished(case)


add("two different wrong records corrected to the same live fact: a legitimate merge (DOTS)", "normal", "ready", (), merged_corrections)


def replaced_by_another_observation():
    """E2/F2 (the observation of E1, 61.00) is 'corrected' to E3/F3, which is another run (RUN-3): a replacement by another observation
    does not remove the original one, so the correction is invalid and the contradiction stays (DOTS)."""
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-3", seed=3, value="74.84", cite=False)
    resolve(case, "RES-1", "corrected", entry_of(case, "E2", "F2"), entry_of(case, "E3", "F3"))
    return finished(case)


add("a correction to another observation does not remove the original one (DOTS)", "anomaly", "blocked",
    ("evidence_resolution_invalid", "numeric_fact_contradiction"), replaced_by_another_observation)


def unrelated_evidence_after_approval(mode):
    """The approvals are given; afterwards an element with evidence of ANOTHER core key (another dataset) is added. Nothing the claim
    or the document stands on changes: every approval stays valid (DOTS: an unrelated later change does not revoke an approval)."""
    case = Case(mode).standard_approvals()
    case.add("E9", "E", dict(facts=[base_fact("F9", dataset="other-set", run_id="RUN-9", seed=9, value="50.00")]))
    return case.finish()


for _mode in ("self_confirmed", "independent"):
    add(f"evidence of another core key added after the approvals ({_mode}) (DOTS)", "normal", "ready", (),
        (lambda m=_mode: unrelated_evidence_after_approval(m)))


# ---- controls added after the mutation run of the third audit (each names the mutant it separates from the evaluator)
for _mode in ("self_confirmed", "independent"):
    # A-104: the mean of runs that share 1000 items, each printed without decimals (20 -> 195..205 successes, 80 -> 795..805): the
    # mean is S/2000 for S in 990..1010 (not the 1/1000 lattice of one run)
    add(f"mean 50 of runs printed 20 and 80 over 1000 items each: every combination gives 50 ({_mode}) (A-104)", "normal", "ready", (),
        (lambda m=_mode: _r4().statistic(m, "mean", "50", ("20", "80"), 1000)))
    add(f"mean 50.0 of runs printed 20 and 80 over 1000 items each: only some combinations give 50.0 ({_mode}) (A-104)", "anomaly",
        "draft_only", ("numeric_selection_undisclosed",), (lambda m=_mode: _r4().statistic(m, "mean", "50.0", ("20", "80"), 1000)))
    add(f"mean 52.0 of runs printed 20 and 80 over 1000 items each: no combination gives it ({_mode}) (A-104)", "anomaly", "blocked",
        ("numeric_selection_conflict",), (lambda m=_mode: _r4().statistic(m, "mean", "52.0", ("20", "80"), 1000)))
# A-78: a mean outside the range of runs whose numbers of items are not known is refused (the mean itself is not recomputed)
add("mean 90.0 of runs printed 70.0 and 79.7 with no numbers of items: outside their range (A-78, A-104)", "anomaly", "blocked",
    ("numeric_selection_conflict",), (lambda: _r4().statistic("self_confirmed", "mean", "90.0", ("70.0", "79.7"), None)))
add("mean 75.0 of runs printed 70.0 and 79.7 with no numbers of items: not recomputed, held (A-104)", "anomaly", "draft_only",
    ("numeric_selection_undisclosed",), (lambda: _r4().statistic("self_confirmed", "mean", "75.0", ("70.0", "79.7"), None)))


def _r3():
    from . import repro_audit3
    return repro_audit3


# A-96: the number of runs of a cited aggregate
# A-137 (sixth audit): the selection check of a literature aggregate cannot run (no registered members), and the literature reasons are
# independent of it: it keeps its own required_check_unknown beside them
add("a mean over 99 runs cited from a primary mean over 2 runs (A-96)", "anomaly", "blocked", ("numeric_source_record_mismatch", "required_check_unknown"),
    (lambda: _r3().cited_aggregate(99)))
add("a mean over 2 runs cited from a primary mean over 2 runs: group_id is a local name (A-96)", "anomaly", "draft_only",
    ("numeric_source_unverified", "required_check_unknown"), (lambda: _r3().cited_aggregate(2)))


def correction_to_a_stale_version():
    """E2/F2 (61.00, the observation of E1) is corrected to E3/F3 version 1, the same observation; E3/F3 has since changed to version 2
    (its own correction recorded). The row named is not live: the correction is invalid and the contradiction stays (A-89)."""
    case = conflicting(Case())
    second(case, "E3", "F3", run_id="RUN-1", seed=1, value="74.80", cite=False)
    old = entry_of(case, "E3", "F3")
    case.set_content("E3", dict(facts=[base_fact("F3", run_id="RUN-1", seed=1, value="74.84")]))
    resolve(case, "RES-1", "corrected", old, entry_of(case, "E3", "F3"))
    resolve(case, "RES-2", "corrected", entry_of(case, "E2", "F2"), old)
    return finished(case)


# A-116 (fourth audit): the version named is not current, but the path goes on through the recorded correction of E3 v1 to E3 v2, which is
# live and the same observation: a valid path with an active terminal (the expectation changed from blocked; the input is unchanged).
# The anomaly it stood for (a stale version with no recorded way on) is kept by the A-116 control with the change of E3 unrecorded.
add("a correction of another fact to a version that no longer carries on (A-89, DOTS)", "normal", "ready", (), correction_to_a_stale_version)


def cited_lattice():
    """A-106: the primary prints 75 over 701 items; the citation prints 74.9 (truncated). Each alone is possible and their intervals meet,
    but no whole number of successes of 701 truncates to 74.9: one measurement cannot be both."""
    case = Case()
    primary = s_fact("FP1", value="75", source_kind="primary_text", n_eval=701, source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))
    case.add("S2", "S", dict(title="The original", facts=[primary]))
    case.literature(kind="secondary_citation", cited_primary=case.primary_ref("S2", "FP1"), value="74.9")
    s1 = case.el("S1")
    s1["content"]["facts"][0]["value"] = ROUND("74.9", "truncate")
    from refeval import element_digest
    s1["content_digest"] = element_digest("S", s1["content"])
    case.reg_log = {}
    case.log_register()
    now = next(f for f in case.facts() if f.id == "FS1")
    case.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
    case.el("T1")["content_digest"] = element_digest("T", case.el("T1")["content"])
    case.refresh_deps()
    case.rebind()
    case.claim()["cites"].append("S2")
    case.claim()["rendering"]["slots"]["value"] = dict(case.claim()["rendering"]["slots"]["value"], decimal="74.9")
    text = case.claim()["rendering"]["text"].replace("74.8%", "74.9%")
    case.claim()["rendering"]["text"] = text = current_text(text, case.claim()["rendering"]["slots"])
    case.set_content("C1", dict(text=text))
    case.set_content("D1", Case.doc_content(text))
    case.refresh_deps()
    return finished(case)


# A-121 (fifth audit): the primary is also another observation of the same core key whose possible values (k/701) cannot be the
# citation's (74.9 truncated): a different value, so the selection is undisclosed as well (the expectation gained that code)
add("a citation 74.9 (truncated) of a primary 75 over 701 items: not one measurement (A-106)", "anomaly", "blocked",
    ("numeric_source_record_mismatch", "numeric_source_unverified", "numeric_selection_undisclosed"), cited_lattice)


# ==== fourth independent audit (A-111 .. A-119): the cases of tests/repro_audit5.py (run against 5729adf as well) ====
def _r5():
    from . import repro_audit5
    return repro_audit5


# (repro id, the label without its mode, state, codes): written by hand from SPEC.md 13.16
_FOURTH = [
    ("A-111", "E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 ({mode}, cited True)", "blocked",
     ("numeric_fact_contradiction", "numeric_fact_inconsistent")),
    ("A-111", "E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 ({mode}, cited False)", "blocked",
     ("numeric_fact_contradiction", "numeric_fact_inconsistent")),
    ("A-111", "E1 74.84; another run 74.84 over 100 items (impossible); no selection ({mode}, cited True)", "blocked", ("numeric_fact_inconsistent",)),
    ("A-111", "E1 74.84; another run 74.84 over 100 items (impossible); no selection ({mode}, cited False)", "blocked", ("numeric_fact_inconsistent",)),
    ("A-111", "the same, bound to the broken record ({mode})", "blocked",
     ("numeric_fact_contradiction", "numeric_fact_inconsistent", "numeric_value_mismatch")),
    ("A-111", "E1 74.84; the same observation 74.84 with counts 7484/10000 ({mode})", "ready", ()),
    ("A-111", "E1 74.84; another run 74.84 over 10000 items ({mode})", "ready", ()),
    ("A-119", "mean 50.0 over 2 runs bound; the same aggregate recorded with k=99 ({mode})", "blocked", ("numeric_fact_contradiction",)),
    ("A-119", "mean 50.0 over 2 runs; another group's mean 50.0 over 99 runs ({mode})", "ready", ()),
    ("A-113", "the same with the citation over 10000 items ({mode})", "ready", ()),
    ("A-114", "(1) 14.37 unspecified over 160 items ({mode})", "draft_only", ("numeric_rounding_boundary",)),
    ("A-114", "(2) the same record with counts 23/160 ({mode})", "draft_only", ("numeric_rounding_boundary",)),
    ("A-114", "(3) n_eval 160, and an exact 14.375 with counts 23/160 of the same observation ({mode})", "draft_only", ("numeric_rounding_boundary",)),
    ("A-114", "(4) no n_eval, and an exact 14.375 of the same observation ({mode})", "draft_only", ("numeric_rounding_boundary",)),
    ("A-114", "(5) a mean 14.37 unspecified of exact 12.50 and 16.25 over 160 items each ({mode})", "draft_only", ("numeric_rounding_boundary",)),
    ("A-114", "14.4 unspecified over 160 items: 23/160 is inside its interval ({mode})", "ready", ()),
    ("A-114", "a mean 14.4 unspecified of exact 12.50 and 16.25 over 160 items each ({mode})", "ready", ()),
    ("A-116", "E2 -> E3 v1 (at 200), E3 v1 -> E3 v2 (at 300), approvals at 500 ({mode})", "ready", ()),
    ("A-116", "E2 -> E3 v1, and the change of E3 is not recorded ({mode})", "blocked", ("evidence_change_unrecorded", "evidence_correction_unresolved")),
    ("A-116", "E2 -> E3 v1 -> E3 v2, and E3 v2 is retired ({mode})", "draft_only", ("evidence_correction_unresolved",)),
    ("A-116", "E2 -> E3 v2 directly, and E3 v1 -> E3 v2 ({mode})", "ready", ()),
    ("A-117", "the only run RUN-1 (seed unknown); RUN-2 seed 2 and RUN-3 seed 3 are two runs ({mode})", "blocked", ("numeric_selection_conflict",)),
    ("A-117", "the only run RUN-1 (seed unknown); RUN-2 seed 2 may be the same run ({mode})", "draft_only", ("numeric_selection_undisclosed",)),
    ("A-117", "the only run RUN-1 (seed unknown), nothing else ({mode})", "ready", ()),
]
for _agg in ("mean", "median"):
    _FOURTH += [
        ("A-112", _agg + " 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 ({mode}, cited True)", "blocked",
         ("numeric_selection_conflict",)),
        ("A-112", _agg + " 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 ({mode}, cited False)", "blocked",
         ("numeric_selection_conflict",)),
        ("A-112", _agg + ": the same, bound to the exact 50.04 ({mode})", "blocked", ("numeric_selection_conflict", "numeric_value_mismatch")),
        ("A-112", _agg + " 50.0 bound; the same aggregate recorded as exact 50.00 ({mode})", "ready", ()),
    ]
for _cite in ("P1", "P2"):
    for _swap in (False, True):
        _FOURTH.append(("A-113", f"the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited {_cite} ({{mode}}, swapped {_swap})",
                        "blocked", ("numeric_source_record_mismatch",)))
for _metric in ("precision", "recall"):
    _FOURTH += [
        ("A-115", f"{_metric} 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample ({{mode}})", "draft_only", ("numeric_sample_size_differs",)),
        ("A-115", f"{_metric} 75.0 (30/40) and 50.0 (30/60), both over 100 items ({{mode}})", "ready", ()),
    ]


def _from_repro5(ident, label):
    def build():
        return next(fn for i, lab, fn, _e in _r5().CASES if i == ident and lab == label)()
    return build


for _mode in ("self_confirmed", "independent"):
    for _ident, _label, _state, _codes in _FOURTH:
        _name = _label.format(mode=_mode)
        add(f"{_name} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro5(_ident, _name))


# ---- controls added after the mutation run of the fourth audit
def two_unspecified_ends():
    """A-114: proportion 0.2 and 0.25, both nearest_unspecified, one observation of 200 items: the possible values are 49/200 (an end of
    0.25) and 50/200 (an end of 0.2) only. Each relies on the tie rounding of one record: the computation path must be confirmed."""
    case = Case()
    prop = lambda v: dict(original_string=v, scale="proportion", exactness="rounded", rounding="nearest_unspecified")
    case.reset_fact(value="0.25", value_object=prop("0.25"), n_eval=200)
    second(case, run_id="RUN-1", seed=1, value_object=prop("0.2"), cite=False)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, decimal="25"), "The accuracy of ours was 25% on the example-set test split.")
    return finished(case)


add("0.2 and 0.25 unspecified over 200 items: each possible value is an end of one of them (A-114)", "anomaly", "draft_only",
    ("numeric_rounding_boundary",), two_unspecified_ends)


def correction_to_an_earlier_content():
    """A-116: E2 (the observation of E1) changed from 61.00 to 62.00 without a record, and its current version is 'corrected' to its own
    earlier content: a fact that does not continue is not corrected to what it was before (invalid), the change stays unrecorded and
    the contradiction stays."""
    case = conflicting(Case())
    v1 = entry_of(case, "E2", "F2")
    case.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="62.00")]))
    resolve(case, "RES-1", "corrected", entry_of(case, "E2", "F2"), v1)
    return finished(case)


add("the current version of a fact corrected to its own earlier content (A-116)", "anomaly", "blocked",
    ("evidence_change_unrecorded", "evidence_resolution_invalid", "numeric_fact_contradiction"), correction_to_an_earlier_content)


# ==== fifth independent audit (A-120 .. A-130): the cases of tests/repro_audit6.py (run against ca70869 as well) ====
def _r6():
    from . import repro_audit6
    return repro_audit6


SU, CC, CU, BR, FI = ("numeric_selection_undisclosed",), "numeric_competing_candidate", "numeric_condition_unreviewed", "numeric_rounding_boundary", "numeric_fact_inconsistent"
_FIFTH = [
    ("A-120", "literature best of 2 with one run of the source ({mode})", "draft_only", SU),
    ("A-120", "literature best of 2, another study with the same group_id ({mode})", "draft_only", SU + (CC,)),
    ("A-120", "literature only_result, the source alone ({mode})", "draft_only", SU),
    ("A-120", "literature only_result, another study: held, not refused ({mode})", "draft_only", SU + (CC,)),
    ("A-120", "literature preselected_run, the source alone ({mode})", "draft_only", SU),
    ("A-120", "literature preselected_run, another study: held, not refused ({mode})", "draft_only", SU + (CC,)),
    ("A-120", "literature value quoted with no selection ({mode})", "ready", ()),
    ("A-121", "exact 74.00 and another run 74 over 159 items (117 or 118 successes) ({mode})", "draft_only", SU),
    ("A-121", "exact 74.00 and another run 74 over 200 items (148/200 possible) ({mode})", "ready", ()),
    ("A-122", "primary 74.9 and citation 74.8, both unspecified: one measurement only at 74.85 ({mode})", "draft_only", (BR,)),
    ("A-122", "primary 74.8 and citation 74.9, both unspecified ({mode})", "draft_only", (BR,)),
    ("A-122", "primary 74.8 and citation 74.8, both unspecified ({mode})", "ready", ()),
    ("A-122", "primary 74.7 and citation 74.9, nearest_even: not one measurement ({mode})", "blocked", SU + ("numeric_source_record_mismatch",)),
    ("A-123", "primary 74.8 with counts 7484/10000, citation 74.84 ({mode})", "draft_only", ("numeric_source_unverified",)),
    ("A-123", "primary 74.8 without counts, citation 74.84 ({mode})", "draft_only", ("numeric_source_unverified",)),
    ("A-123", "primary 74.84 with counts, citation 74.8 ({mode})", "ready", ()),
    ("A-124", "E2 -> E3 v1 -> E3 v2 where v2 is RUN-9 seed 9 ({mode})", "blocked", ("evidence_resolution_invalid", "numeric_fact_contradiction")),
    ("A-124", "E2 -> E3 v1 -> E3 v2 where v2 is on the dev split ({mode})", "blocked", ("evidence_resolution_invalid", "numeric_fact_contradiction")),
    ("A-124", "E2 -> E3 v1 -> E3 v2, the same observation, the value corrected ({mode})", "ready", ()),
    ("A-126", "100 shown, the same observation recorded as exact 99.9 ({mode})", "blocked", ("numeric_boundary_misrepresented",)),
    ("A-127", "100 nearest_even with n_eval 1000, no counts ({mode})", "ready", ()),
    ("A-128", "a lineage at the current version with another fact digest: register is not a pass ({mode})", "blocked", ("lineage_inconsistent",)),
    ("A-129", "a literature mean of 2: the selection check is unknown and keeps its reason (approved False, {mode})", "draft_only",
     ("approval_missing", "required_check_unknown")),
    ("A-129", "a literature mean of 2: the selection check is unknown and keeps its reason (approved True, {mode})", "draft_only", ("required_check_unknown",)),
    ("A-130", "a cited primary on dev over 100 items (impossible) is reported as inconsistent ({mode})", "blocked", (FI, "numeric_source_record_mismatch")),
]
for _bind in ("E1", "E2"):
    for _sel in ("none", "preselected_run"):
        _FIFTH += [("A-121", f"E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound {_bind}, {_sel} ({{mode}})", "draft_only", SU),
                   ("A-121", f"the same with E3 74.84; bound {_bind}, {_sel} ({{mode}})", "ready", ())]
    _FIFTH += [("A-121", f"E3 74.76 in another setting; bound {_bind} ({{mode}})", "draft_only", (CU,)),
               ("A-121", f"best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound {_bind} ({{mode}})", "draft_only", (CC,))]
for _metric in ("precision", "recall"):
    for _variant in ("binary", "per_class"):
        for _kind, _cases in (("rounded", ((10, "blocked"), (154, "blocked"), (155, "ready"))), ("exact", ((10, "blocked"), (2499, "blocked"), (2500, "ready")))):
            for _n, _want in _cases:
                _FIFTH.append(("A-125", f"{_metric} {_variant} {_kind} 74.84 with n_eval {_n} ({{mode}})", _want, (FI,) if _want == "blocked" else ()))
for _basis in ("value", "observed_counts"):
    _FIFTH += [("A-126", f"0 shown, counts 1/1000, basis {_basis} ({{mode}})", "blocked", ("numeric_boundary_misrepresented",)),
               ("A-126", f"100 shown, counts 999/1000, basis {_basis} ({{mode}})", "blocked", ("numeric_boundary_misrepresented",)),
               ("A-126", f"0 shown, counts 0/1000, basis {_basis} ({{mode}})", "ready", ()),
               ("A-126", f"100 shown, counts 1000/1000, basis {_basis} ({{mode}})", "ready", ())]
for _n in (399, 400, 1000):
    _FIFTH.append(("A-127", f"0 nearest_even with n_eval {_n}, no counts ({{mode}})", "ready", ()))


def _from_repro6(ident, label):
    def build():
        return next(fn for i, lab, fn, _e in _r6().CASES if i == ident and lab == label)()
    return build


for _mode in ("self_confirmed", "independent"):
    for _ident, _label, _state, _codes in _FIFTH:
        _name = _label.format(mode=_mode)
        add(f"{_name} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro6(_ident, _name))


# ---- controls added after the mutation run of the fifth audit
def truncated_precision(n_eval):
    """A-125: a per-class precision printed 49 % (truncated: [49 %, 50 %)) with at most n_eval positives. 1/2 is on the excluded upper end;
    the smallest denominator that gives a value in the interval is 51 (25/51)."""
    c = Case()
    obj = dict(original_string="49", scale="percent", exactness="rounded", rounding="truncate")
    c.reset_fact(metric="precision", metric_variant="per_class", class_name="cat", value="49", value_object=obj, n_eval=n_eval)
    c.set_content("R1", dict(c.el("R1")["content"], metric="precision"))
    c.refresh_deps()
    c.claim()["rendering"]["slots"] = dict(SLOTS, metric="precision", metric_variant="per_class", class_name="cat")
    _r6().say(c, "49", 0)
    return finished(c)


add("a truncated precision 49 % with at most 50 positives: 1/2 is not in [49 %, 50 %) (A-125)", "anomaly", "blocked",
    ("numeric_fact_inconsistent",), lambda: truncated_precision(50))
add("a truncated precision 49 % with at most 51 positives: 25/51 (A-125)", "normal", "ready", (), lambda: truncated_precision(51))


def corrected_through_another_observation():
    """DOTS, A-124: E2 (the observation of E1) is corrected to E3, another run (RUN-9); E3 is then corrected to E4, the observation of E1.
    The first step already replaces E2 by another observation: invalid, whatever the path reaches afterwards."""
    case = conflicting(Case())
    case.add("E3", "E", dict(facts=[base_fact("F3", run_id="RUN-9", seed=9, value="74.84")]))
    case.add("E4", "E", dict(facts=[base_fact("F4", run_id="RUN-1", seed=1, value="74.84")]))
    resolve(case, "RES-1", "corrected", entry_of(case, "E2", "F2"), entry_of(case, "E3", "F3"), at=200)
    resolve(case, "RES-2", "corrected", entry_of(case, "E3", "F3"), entry_of(case, "E4", "F4"), at=300)
    return finished(case)


add("a correction to another observation, then on to the right one: the first step is invalid (DOTS, A-124)", "anomaly", "blocked",
    ("evidence_resolution_invalid", "numeric_fact_contradiction"), corrected_through_another_observation)


def cited_one_of_two_primaries():
    """A-106, A-113: the primary reports 75 twice, once with 701 items; the citation (74.9, truncated) names the record WITHOUT n_eval. Alone
    the two values may be one; with all records of the primary (k/701) they cannot: not one measurement."""
    c = Case()
    src = dict(study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
               group_id=None, k=None, cited_primary=None)
    p1, p2 = s_fact("P1", value="75", source=dict(src)), s_fact("P2", value="75", source=dict(src), n_eval=701)
    for p in (p1, p2):
        p["value"] = ROUND("75")
    c.add("S2", "S", dict(title="The original", facts=[p1, p2]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "P1"), value="74.9")
    c.el("S1")["content"]["facts"][0]["value"] = ROUND("74.9", "truncate")
    _r6().refresh(c, "S1")
    c.el("S1")["content"]["facts"][0]["source"]["cited_primary"] = c.primary_ref("S2", "P1")
    _r6().refresh(c, "S1")
    c.claim()["cites"].append("S2")
    _r6().say(c, "74.9", 1)
    return finished(c)


add("a citation 74.9 (truncated) of one of two records of a primary 75, the other over 701 items (A-106, A-113)", "anomaly", "blocked",
    ("numeric_source_record_mismatch", "numeric_selection_undisclosed", "numeric_source_unverified"), cited_one_of_two_primaries)


# ==== sixth independent audit (A-131 .. A-137): the cases of tests/repro_audit7.py (run against 94bc1aa as well) ====
def _r7():
    from . import repro_audit7
    return repro_audit7


def _sixth_expectation(ident, label):
    """(state, codes) written by hand from the audit's requirements, per finding and per kind of case; never taken from a run."""
    approved = "approved True" in label
    if ident == "A-131":
        if "a citation 50 over 200001" in label:
            return "blocked", ("numeric_selection_undisclosed", "numeric_source_record_mismatch")
        if "one record exact 50.0001 with n_eval 200001" in label:
            return "blocked", ("numeric_fact_inconsistent",)
        if "N=200001" in label or "N=200000" in label:
            return "blocked", ("numeric_fact_contradiction",)
        return "ready", ()                                  # a citation over 10^6 items, one record over 10^6, N=1000000: 500001/1000000
    if ident == "A-132":
        if "over 159, E2 exact" in label or "over 155, E2 exact" in label:
            return "draft_only", ("numeric_selection_undisclosed",)
        if "unspecified over 160" in label:
            return "draft_only", ("numeric_rounding_boundary",)
        if "unspecified over 159" in label:
            return "blocked", ("numeric_fact_inconsistent",)
        return "ready", ()                                  # over 2500 both, 14.37 over 320
    if ident == "A-133":
        if "seed 2" in label:
            return "draft_only", ("numeric_selection_undisclosed",)
        if "compatible" in label:
            return "ready", ()
        return "draft_only", ("numeric_competing_candidate",)
    if ident == "A-134":
        return ("ready", ()) if "(control)" in label else ("blocked", ("numeric_boundary_misrepresented",))
    if ident == "A-135":
        return ("ready", ()) if "exact 50.00;" in label else ("draft_only", ("numeric_competing_candidate",))
    if ident == "A-136":
        return ("blocked", ("numeric_fact_inconsistent",)) if "impossible record" in label else ("ready", ())
    held = () if approved else ("approval_missing",)
    if "setting.kind unknown" in label:
        return "draft_only", held + ("numeric_condition_unknown", "required_check_unknown")
    if "disagreeing" in label:
        return "draft_only", held + ("numeric_source_unverified", "required_check_unknown")
    if "reported 35.00" in label:
        return "blocked", held + ("numeric_value_mismatch", "required_check_unknown")
    return "draft_only", held + ("required_check_unknown",)


def _from_repro7(ident, label):
    def build():
        return next(fn for i, lab, fn, _e in _r7().CASES if i == ident and lab == label)()
    return build


for _ident, _label, _fn, _e in _r7().CASES:
    _state, _codes = _sixth_expectation(_ident, _label)
    add(f"{_label} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro7(_ident, _label))


# ---- controls added after the mutation run of the sixth audit
# A-134: the values of the constituent runs narrow an aggregate only when they are exactly the k runs of its group; fewer or more
# registered runs leave it as printed (the count is reported by the selection check: held when fewer, refused when more)
for _mode in ("self_confirmed", "independent"):
    for _agg in ("mean", "median"):
        for _parts, _shown, _state, _codes in ((("0.1",), "0", "draft_only", ("numeric_selection_undisclosed",)),
                                               (("99.9",), "100", "draft_only", ("numeric_selection_undisclosed",)),
                                               (("0.1", "0.3", "0.2"), "0", "blocked", ("numeric_selection_conflict",))):
            add(f"{_agg} of 2 shown as {_shown} with {len(_parts)} registered run(s) of 0.1 .. 99.9: the runs do not narrow it ({_mode}) (A-134)",
                "anomaly", _state, _codes, (lambda m=_mode, a=_agg, p=_parts, s=_shown: _r7().aggregate_display(m, a, p, s)))


def mean_with_two_values(mode, other):
    """A-134, A-135: a mean of two runs over 125 items. RUN-1 prints 50 (62 or 63 successes), RUN-2 prints 48 (60): the mean is 122/250 = 48.8 % or
    123/250 = 49.2 %; the aggregate prints 48.8, so only the first value is the mean it can have. Another aggregate observation of 49.2 % (or
    48.8 %) is then a competing candidate (or not): the narrowing to the values that the reported statistic allows is kept."""
    r7 = _r7()
    c = Case(mode)
    c.reset_fact(aggregation="mean", run=r7.agg_run("G", 2, "RUN-G", 1), value="48.8", value_object=ROUND("48.8"))
    for i, v in enumerate(("50", "48")):
        r7.second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=r7.run("G", i + 1, f"RUN-{i + 1}"), value=v,
                  value_object=ROUND(v), n_eval=125, cite=False)
    c.add("E9", "E", dict(facts=[base_fact("F9", aggregation="mean", run=r7.agg_run("H", 2, "RUN-H", 2), run_id="RUN-H", seed=2, value=other,
                                           value_object=EXACT(other))]))
    c.claim()["cites"].append("E9")
    restate(c, pct(1, decimal="48.8"), "The accuracy of ours was 48.8% on the example-set test split (mean over 2 runs).",
            aggregation="mean", selection="group_statistic", k=2)
    return finished(c)


for _mode in ("self_confirmed", "independent"):
    add(f"a mean of 48.8 from runs of 50 and 48 over 125 items (122/250 or 123/250), another aggregate observation 49.2 ({_mode}) (A-134, A-135)",
        "anomaly", "draft_only", ("numeric_selection_undisclosed", "numeric_competing_candidate"), lambda m=_mode: mean_with_two_values(m, "49.2"))
    add(f"the same, the other aggregate observation 48.8 ({_mode}) (A-134, A-135)", "anomaly", "draft_only", ("numeric_selection_undisclosed",),
        lambda m=_mode: mean_with_two_values(m, "48.8"))


# ======================================================================================================================
# Seventh audit (A-138 .. A-141): the cases of tests/repro_audit8.py, one control each (184), in both modes; the expectation of each is
# written here by hand from the requirement of the finding and the label of the case, never taken from a run
# ======================================================================================================================
def _r8():
    from . import repro_audit8
    return repro_audit8


# A-139: the expected state of the two comparisons of the mean of G (shown 50.0 over 100000 items with exact-to-2-places runs 20.00 / 80.00, or
# shown 50 over 10000 items with runs 20.0 / 80.0): the runs narrow G's mean to 50.00 +- 0.005 (lattice of 1/200000) or 50.00 +- 0.05 (lattice
# of 1/20000); another aggregate observation H is a competing candidate when its exact value cannot be that mean
_A139_COMPETING = {(100000, "50.04"): True, (100000, "50.004"): False, (100000, "50.00"): False, (100000, "51.00"): True,
                   (10000, "50.001"): True, (10000, "50.04"): False, (10000, "50.00"): False, (10000, "51.00"): True}


def _seventh_expectation(ident, label):
    import re
    if ident == "A-138":
        return ("ready", ()) if "(control)" in label else ("blocked", ("numeric_boundary_misrepresented",))
    if ident == "A-139":
        h = re.search(r"(?:H exact|H =) (\S+?)(?: |,|$)", label).group(1)
        n = int(re.search(r"(?:over|n) (\d+)", label).group(1))
        return ("draft_only", ("numeric_competing_candidate",)) if _A139_COMPETING[(n, h)] else ("ready", ())
    if ident == "A-140":
        if "control" in label:
            return "ready", ()
        if "other groups" in label:
            return "draft_only", ("numeric_competing_candidate",)
        return "draft_only", ("numeric_selection_undisclosed",)
    # A-141: the first record is RUN-1 seed 1 of protocol P1; another protocol is a distinct observation whatever the run id and the seeds
    if label.startswith("grid:"):
        run_id, seed, protocol = re.match(r"grid: RUN-1 seed 1 P1 against (\S+) seed (\S+) (\S+) \(", label).groups()
        if (run_id, seed, protocol) == ("RUN-1", "1", "P1"):
            return "ready", ()
        if protocol == "P2" or (run_id == "RUN-2" and seed == "2"):
            return "blocked", ("numeric_selection_conflict",)
        return "draft_only", ("numeric_selection_undisclosed",)
    if "the same observation" in label:
        return "ready", ()
    if "another seed: unknown" in label or "the same seed: unknown" in label:
        return "draft_only", ("numeric_selection_undisclosed",)
    return "blocked", ("numeric_selection_conflict",)


def _from_repro8(ident, label):
    def build():
        return next(fn for i, lab, fn, _e in _r8().CASES if i == ident and lab == label)()
    return build


for _ident, _label, _fn, _e in _r8().CASES:
    _state, _codes = _seventh_expectation(_ident, _label)
    add(f"{_label} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro8(_ident, _label))


# ======================================================================================================================
# Seventh audit, the mutation round (FEAT-006): the three places where the common value of the whole comparable set (A-140) is asked, and
# that no run of the mutation table touched through the cases above: a literature fact (only_result, preselected_run), a best_of_runs whose
# bound fact has no run group, and a group statistic with two other statistics. Each has the abnormal case (the reported value meets each
# other value, the other values cannot meet each other) and the normal control (all of them can be one value). Expectations by hand.
# ======================================================================================================================
def _lit_three(mode, e2, e3, selection):
    from . import repro_audit6 as r6
    c = r6.lit(mode, value="50")
    for i, v in ((9, e2), (8, e3)):
        fact = s_fact(f"FS{i}", value=v, source=dict(study_id=f"STUDY-{i}", source_version="V1", locator="Table-3", statistic_role="single_run",
                                                      source_kind="primary_text", group_id=None, k=None, cited_primary=None))
        fact["value"] = EXACT(v)
        c.add(f"S{i}", "S", dict(title="Another study", facts=[fact]))
    r6.say(c, "50", 0, selection=selection)
    return finished(c)


def _no_group_best(mode, e2, e3):
    from . import repro_audit8 as r8
    c = Case(mode)
    c.reset_fact(run=r8.run(None, 1, "RUN-1"), value="50", value_object=ROUND("50"), n_eval=1000)
    for i, v in enumerate((e2, e3)):
        r8.second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, run=r8.run(None, i + 2, f"RUN-{i + 2}"), value=v,
                  value_object=EXACT(v), n_eval=1000)
    r8.say(c, "50", 0, selection="best_of_runs", k=2)
    return finished(c)


def _three_means(mode, h, j):
    """G: the mean of the registered runs 20.0 and 80.0 over 10000 items, shown 50 (a lattice of 1/20000 between 49.95 and 50.05); H and J:
    other aggregate statistics, exact h and j, each of which G can equal (49.98, 50.02 are multiples of 1/20000) while they cannot be equal."""
    from . import repro_audit8 as r8
    c = Case(mode)
    c.reset_fact(aggregation="mean", run=r8.agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value="50", value_object=ROUND("50"))
    for i, v in enumerate(("20.0", "80.0")):
        r8.second(c, f"E{i + 2}", f"F{i + 2}", cite=False, run_id=f"RUN-{i + 1}", seed=i + 1, run=r8.run("G", i + 1, f"RUN-{i + 1}"), value=v,
                  value_object=ROUND(v), n_eval=10000)
    for eid, group, seed, v in (("E7", "H", 7, h), ("E8", "I", 8, j)):
        c.add(eid, "E", dict(facts=[base_fact("F" + eid[1:], aggregation="mean", run=r8.agg_run(group, 2, "RUN-" + group, seed),
                                              run_id="RUN-" + group, seed=seed, value=v, value_object=EXACT(v))]))
        c.claim()["cites"].append(eid)
    r8.say(c, "50", 0, aggregation="mean", selection="group_statistic", k=2)
    return finished(c)


for _mode in ("self_confirmed", "independent"):
    for _sel in ("only_result", "preselected_run"):
        add(f"literature {_sel}, a rounded 50 and two other studies 49.9 and 50.1: each meets 50, not each other ({_mode}) (A-140)", "anomaly", "draft_only",
            ("numeric_selection_undisclosed", "numeric_competing_candidate"), lambda m=_mode, s=_sel: _lit_three(m, "49.9", "50.1", s))
        add(f"literature {_sel}, a rounded 50 and two other studies 50.0 and 50.0: one common value (control) ({_mode}) (A-140)", "anomaly", "draft_only",
            ("numeric_selection_undisclosed",), lambda m=_mode, s=_sel: _lit_three(m, "50.0", "50.0", s))
    add(f"best_of_runs with no run group on the bound fact, a rounded 50 and two runs 49.9 and 50.1 ({_mode}) (A-140)", "anomaly", "draft_only",
        ("numeric_selection_undisclosed", "numeric_competing_candidate"), lambda m=_mode: _no_group_best(m, "49.9", "50.1"))
    add(f"best_of_runs with no run group on the bound fact, a rounded 50 and two runs 50.0 and 50.0: one common value (control) ({_mode}) (A-140)",
        "anomaly", "draft_only", ("numeric_selection_undisclosed",), lambda m=_mode: _no_group_best(m, "50.0", "50.0"))
    add(f"group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 49.98 and 50.02 ({_mode}) (A-140)", "anomaly", "draft_only",
        ("numeric_competing_candidate",), lambda m=_mode: _three_means(m, "49.98", "50.02"))
    add(f"group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 50.00 and 50.00: one common value (control) ({_mode}) (A-140)",
        "normal", "ready", (), lambda m=_mode: _three_means(m, "50.00", "50.00"))


def _mean_of_three(mode, parts, shown, n_eval):
    """A-138 for more than two runs: accuracy, group G, the mean of k=3 runs (nearest_even, no counts) shown with no decimal."""
    from . import repro_audit8 as r8
    c = Case(mode)
    c.reset_fact(aggregation="mean", run=r8.agg_run("G", 3), value=shown, value_object=ROUND(shown))
    for i, v in enumerate(parts):
        r8.second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=r8.run("G", i + 1, f"RUN-{i + 1}"), value=v,
                  value_object=ROUND(v), n_eval=n_eval, cite=False)
    restate(c, pct(0, decimal=shown), f"The accuracy of ours was {shown}% on the example-set test split (mean over 3 runs).",
            aggregation="mean", selection="group_statistic", k=3)
    return finished(c)


for _mode in ("self_confirmed", "independent"):
    add(f"mean of rounded 0.1, 0.2 and 0.3 over 10000 items shown as 0 (three runs) ({_mode}) (A-138)", "anomaly", "blocked",
        ("numeric_boundary_misrepresented",), lambda m=_mode: _mean_of_three(m, ("0.1", "0.2", "0.3"), "0", 10000))
    add(f"mean of rounded 0.0, 0.0 and 0.0 over 10000 items shown as 0 (three runs, control) ({_mode}) (A-138)", "normal", "ready", (),
        lambda m=_mode: _mean_of_three(m, ("0.0", "0.0", "0.0"), "0", 10000))


# ======================================================================================================================
# Eighth audit (A-142 .. A-149): the cases of tests/repro_audit9.py, one control each, in both modes. The expectation of each is written
# here from the requirement of the finding (the instruction of the audit) and the label of the case, never taken from a run. Not taken
# as controls: the cases that bind the impossible aggregate itself (A-143, A-144: the old verdict is kept, numeric_selection_conflict is
# not new) and the combinations of A-147 that the finding does not require (they stay in repro_audit9 and tests/test_audit8.py).
# ======================================================================================================================
def _r9():
    from . import repro_audit9
    return repro_audit9


def _eighth_expectation(ident, label):
    """(state, codes) or None for a case that is not a control."""
    import re
    label = re.sub(r" \((?:self_confirmed|independent)(?:, exact=\w+)?\)", "", label).replace(": the arithmetic contradiction is found", "")
    ready = label.startswith("control") and "stays blocked" not in label and "the real conflict is kept" not in label
    if ident == "A-146":
        if "two values" in label:      # the same observation with an incompatible value is no duplicate: the contradiction is reported
            return "blocked", ("numeric_fact_contradiction",)
        if ready:
            if "recorded at 600" in label:
                return "draft_only", ("approval_predates_record",)
            return "ready", ()
        if "the bound fact itself" in label:
            return "blocked", ("numeric_source_retired",)
        if "is blocked as a conflict" in label or "reported as an invalid resolution" in label:
            return "blocked", ("evidence_resolution_invalid", "numeric_selection_conflict")
        selection = label.split(":")[0]
        duplicate = "retired as duplicate_registration" in label    # a duplicate of a distinct run is no duplicate: invalid resolution
        undisclosed = ("numeric_selection_undisclosed",) if selection in ("none", "preselected_run") else ("numeric_selection_conflict",)
        if duplicate:
            return "blocked", ("evidence_resolution_invalid",) + undisclosed
        return ("draft_only" if selection in ("none", "preselected_run") else "blocked"), undisclosed
    if ident == "A-146S":      # a literature study: the only run of the claim is held anyway (A-120); the other study competes unless withdrawn
        return "draft_only", (("numeric_selection_undisclosed",) if "withdrawn_by_source" in label
                              else ("numeric_competing_candidate", "numeric_selection_undisclosed"))
    if ident == "A-142":
        if ready:
            return "ready", ()
        if "bound record E2 has" in label or "bound record E3 has" in label or "reuses the run id" in label or "conflict outside the group" in label:
            return "draft_only", ("numeric_competing_candidate",)
        if "E1 and E4 unknown" in label:
            return "draft_only", ("numeric_selection_undisclosed", "numeric_competing_candidate")
        return "draft_only", ("numeric_selection_undisclosed",)
    if ident == "A-145":
        return ("ready", ()) if ready else ("draft_only", ("numeric_condition_unreviewed",))
    if ident in ("A-143", "A-144"):
        if "bound (the same" in label or "aggregate of H bound" in label:
            return None
        if ready:
            return "ready", ()
        return ("blocked", ("numeric_selection_conflict",)) if ident == "A-143" else ("draft_only", ("numeric_competing_candidate",))
    if ident == "A-147":
        if label.startswith("control"):
            return "ready", ()
        if label.startswith("combination") or label.startswith("normal combination"):
            return None
        if label[:2] in ("A:", "B:", "C:") or "role and method do not fit" in label:
            if "bound role single" in label or label[:2] in ("B:", "C:"):
                return "blocked", ("numeric_context_mismatch", "required_check_unknown")      # the selection is not evaluated, the checks run
            return "blocked", ("numeric_context_mismatch", "numeric_selection_conflict")       # an aggregate record against its own runs
        return None
    if ident == "A-148":
        if ready:
            return "ready", ()
        if "the real conflict is kept" in label:
            return "blocked", ("numeric_selection_conflict",)
        return "blocked", ("numeric_fact_contradiction", "numeric_selection_undisclosed")      # the contradiction stays; no rank is invented
    if ident == "A-149":
        if label.startswith("control") or "recorded check that agrees stays ready" in label:
            return "ready", ()
        if "promoted to an original report" in label:
            return "blocked", ("numeric_source_mode_mismatch",)
        return "draft_only", ("numeric_source_unverified",)
    raise AssertionError(ident)


def _from_repro9(index):
    def build():
        return _r9().CASES[index][2]()
    return build


_seen9 = {}
for _index, (_ident, _label, _fn, _e) in enumerate(_r9().CASES):
    _exp = _eighth_expectation(_ident, _label)
    if _exp is None:
        continue
    _state, _codes = _exp
    _seen9[_label] = _seen9.get(_label, 0) + 1
    # the audit repeats one label for the two recorders of a retirement (P-author, P-rev): the second is named for it
    _shown = _label if _seen9[_label] == 1 else _label.replace("retired as duplicate_registration", "retired as duplicate_registration by the second recorder", 1)
    add(f"{_shown} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro9(_index))


# ---- ninth audit (A-151, A-152): the cases of tests/repro_audit10.py, expectations written by hand from the requirement of each finding
# (A-150 is not added here: stage 1 kept its cases in repro_audit10.py and test_audit9.py only; A-153 is added below, A-154 by its stage)
def _r10():
    from . import repro_audit10
    return repro_audit10


def _ninth_expectation(ident, label):
    """(state, codes). A-151: one observation recorded three times with values that cannot be one value: the contradiction is blocked whichever
    record is retired and whatever the reason; the normal controls (compatible values) stay ready; a retirement after the approvals is only
    approval_predates_record. A-152: E3 is another run that E1 and the narrowing E2 together cannot equal: held (numeric_selection_undisclosed)
    with or without the retirement; E3 = 49.9 % and a disclosed best_of_runs are ready."""
    if ident == "A-151":
        if "approval_predates_record" in label:
            return "draft_only", ("approval_predates_record",)
        return ("ready", ()) if label.startswith("control") else ("blocked", ("numeric_fact_contradiction",))
    if ident == "A-152":
        return ("ready", ()) if label.startswith("control") else ("draft_only", ("numeric_selection_undisclosed",))
    if ident == "A-153":
        # a retired primary text is never a usable primary: numeric_source_record_mismatch, whoever recorded it and for whatever reason (a
        # duplicate_registration of a record that is no duplicate of a live one is also evidence_resolution_invalid; a retirement after the
        # approvals is also approval_predates_record); the secondary citation of a live primary text is ready
        if label.startswith("control"):
            return "ready", ()
        codes = ["numeric_source_record_mismatch"]
        if "duplicate_registration" in label:
            codes.append("evidence_resolution_invalid")
        if "at 600" in label:
            codes.append("approval_predates_record")
        return "blocked", tuple(sorted(codes))
    if ident == "A-154":
        # three hidden conditions: E2 and E3 cannot share a value, so the unshown condition is reported whichever record is bound; a common value, a
        # sentence that names the bound condition and the in-group exclusion of a disclosed best_of_runs are ready
        return ("ready", ()) if label.startswith("control") else ("draft_only", ("numeric_condition_unreviewed",))
    raise AssertionError(ident)


def _from_repro10(index):
    def build():
        return _r10().CASES[index][2]()
    return build


for _index, (_ident, _label, _fn, _e) in enumerate(_r10().CASES):
    if _ident not in ("A-151", "A-152", "A-153", "A-154"):
        continue
    _state, _codes = _ninth_expectation(_ident, _label)
    add(f"{_label} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro10(_index))


# ---- tenth audit (A-155 .. A-159, rulings 1, 2 and 5): a selection of the cases of tests/repro_audit11.py (both modes; for a retirement the
# recorder P-rev), expectations written by hand from the requirement of each finding. The full grid stays in repro_audit11.py and test_audit10.py.
def _r11():
    from . import repro_audit11
    return repro_audit11


# (finding, needles that all occur in the label of the case)
_TENTH = [
    ("A-155", ("only_result: F2 retired as duplicate_registration by P-rev, then version 2 is the observation of F1, not retired again", ", 12)")),
    ("A-155", ("only_result: F2 retired as duplicate_registration by P-rev, version 2 the observation of F1 retired again", ", 12)")),
    ("A-155", ("only_result: F2 retired as data_entry_error by P-rev, version 2 the observation of F1 retired again", ", 21)")),
    ("A-155", ("control: a true duplicate retired, then a note-only change of the same content stays ready", "P-rev")),
    ("A-155", ("X, Y, X of a distinct run", "P-rev")),
    ("A-156", ("only_result: F2 of another run retired as withdrawn_by_source by P-rev, E2 becomes a literature element",)),
    ("A-156", ("only_result: F2 retired as withdrawn_by_source by P-rev, E2 stays an experiment element",)),
    ("A-156", ("best_of_runs: F2 retired as protocol_change by P-rev, E2 becomes a literature element",)),
    ("A-156", ("group_statistic: F2 of another run retired as withdrawn_by_source by P-author, E2 becomes a literature element",)),
    ("A-156", ("control: a literature fact withdrawn_by_source that stays in its element", "P-rev")),
    ("A-157", ("precision/per_class: three records of one observation with n_eval None, 1000, 2000, retired ['E2', 'E3']",)),
    ("A-157", ("recall/per_class: three records of one observation with n_eval None, 1000, 2000, retired ['E3']",)),
    ("A-157", ("control: precision/per_class: n_eval None, 1000, 1000, E2 and E3 retired as duplicates",)),
    ("A-157", ("control: accuracy/mean: n_eval 1000 on all three records, E2 and E3 retired",)),
    ("A-157", ("f1: best_of_runs k=2, E1 and E2 one run (50.0, n_eval None and 1000), E3 another run (40.0, n_eval 2000), retired ['E2']",)),
    ("A-157", ("control: precision: best_of_runs k=2, E2 retired, the other run has the same n_eval 1000",)),
    ("A-158", ("accuracy 50.5 exact, a rounded 50 nearest_unspecified duplicate retired as duplicate_registration", "(none,")),
    ("A-158", ("accuracy 49.5 exact, a rounded 50 nearest_unspecified duplicate retired as data_entry_error", "(none,")),
    ("A-158", ("control: nearest_even 50 with both ends valid, retired as a duplicate of 50.5", "(none,")),
    ("A-158", ("only the two retirements together put the value on an end", "(none,")),
    ("A-158", ("control: the interior 50.0 exact with the rounded 50 nearest_unspecified duplicate retired", "(none,")),
    ("A-158", ("control: a formal correction (not a duplicate retirement)", "(none,")),
    ("A-159", ("E1 dataset_version=A setting=X rounded 50, E2 and E3 dataset_version=B, the sentence states dataset_version=A and omits setting",)),
    ("A-159", ("control: E2 and E3 match the stated dataset_version=A and conflict in the unshown setting",)),
    ("A-159", ("control: setting not shown, s1 75 rounded, s2 74.6, s3 75.4 (A, B, C) is held",)),
    ("A-159", ("control: setting not shown, s1 75 rounded, s2 and s3 74.6 is ready",)),
    ("A-159", ("control: time_id not shown, s1 75 rounded, s2 74.6, s3 75.4 (A, B, C) is held",)),
    ("A-159", ("control: best_of_runs k=2, a record of the stated dataset_version outside the group agrees",)),
    ("R-1", ("the rounded duplicate stays in its element, retired", "P-rev")),
    ("R-1", ("the rounded duplicate removed and retired is held", "P-rev")),
    ("R-1", ("restored_new_id", "P-rev")),
    ("R-1", ("the original lost, another content under the same ID", "P-rev")),
    ("R-2", ("control: 74.8 % without counts (n_eval None) and a retired duplicate with 748/1000", "P-rev")),
    ("R-2", ("control: 74.8 % without counts (n_eval 1000) and a live record with 748/1000",)),
    ("R-5", ("selection none, split test", "P-rev")),
    ("R-5", ("selection only_result, split test", "P-rev")),
    ("R-5", ("from test to dev, selection only_result", "P-rev")),
    ("R-5", ("selection only_result, split test", "P-author")),
]


def _tenth_expectation(ident, label):
    """(state, codes). A-155: a retired fact ID that is used again keeps evidence_resolution_invalid; when the reused ID is retired again the past
    competition cannot be shown and the selection is held too; a note-only change of a true duplicate stays ready; a reuse with another content also
    leaves the contradiction of the two contents (numeric_selection_conflict); X, Y, X also leaves the unrecorded change. A-156: a retired record
    that has vanished from the register's elements cannot be shown to be literature: held (numeric_selection_undisclosed), even if it is the fact of
    a literature element that stays: it still competes as a retired fact of unknown observation. A-157: the retirement candidates are judged
    together; a candidate with another n_eval is a contradiction and in a best_of_runs the lost n_eval is held. A-158: a retired nearest_unspecified
    duplicate that puts the value on an end of the interval keeps the boundary check. A-159: a clear difference in the stated condition leaves the
    record out, otherwise the unshown condition is reported. Rulings 1, 2, 5: the release paths of A-150, a count supplied by a true duplicate and the
    trust boundary of a formal correction."""
    if ident == "A-155":
        if label.startswith("control"):
            return "ready", ()
        if label.startswith("X, Y, X"):
            return "blocked", ("evidence_change_unrecorded", "evidence_resolution_invalid", "numeric_selection_conflict", "numeric_selection_undisclosed")
        if label.startswith("a true duplicate retired, then another content"):
            return "blocked", ("evidence_resolution_invalid", "numeric_selection_conflict")
        if "retired again" in label and "not retired again" not in label:
            return "blocked", ("evidence_resolution_invalid", "numeric_selection_undisclosed")
        return "blocked", ("evidence_resolution_invalid",)
    if ident == "A-156":
        return "draft_only", ("numeric_selection_undisclosed",)
    if ident == "A-157":
        if label.startswith("control"):
            return "ready", ()
        if "best_of_runs" in label:
            return "draft_only", ("numeric_sample_size_differs",)
        return "blocked", ("numeric_fact_contradiction",)
    if ident == "A-158":
        if label.startswith("control"):
            return "ready", ()
        if "only the two retirements together" in label:
            return "blocked", ("numeric_precision_overstated", "numeric_rounding_boundary")
        return "draft_only", ("numeric_rounding_boundary",)
    if ident == "A-159":
        if "best_of_runs k=2" in label:
            return "draft_only", ("numeric_condition_unreviewed", "numeric_selection_undisclosed")
        if "is ready" in label or label.startswith("E1 "):
            return "ready", ()
        return "draft_only", ("numeric_condition_unreviewed",)
    if ident == "R-1":
        if "removed and retired is held" in label:
            return "draft_only", ("numeric_selection_undisclosed",)
        if "the original lost" in label:
            return "blocked", ("evidence_resolution_invalid", "numeric_fact_contradiction")
        return "ready", ()
    if ident == "R-2":
        return "ready", ()
    if ident == "R-5":
        return ("blocked", ("numeric_selection_conflict",)) if "selection only_result, split test" in label else ("ready", ())
    raise AssertionError(ident)


def _from_repro11(index):
    def build():
        return _r11().CASES[index][2]()
    return build


_seen11 = set()
for _ident, _needles in _TENTH:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r11().CASES) if _i == _ident and all(n in _l for n in _needles)]
    assert _hits, (_ident, _needles)
    for _index in _hits:
        _label = _r11().CASES[_index][1]
        if _index in _seen11 or f"{_label} ({_ident})" in _seen11:     # the audit repeats a label for its three hidden conditions: the first of each mode
            continue
        _seen11.update((_index, f"{_label} ({_ident})"))
        _state, _codes = _tenth_expectation(_ident, _label)
        add(f"{_label} ({_ident})", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro11(_index))


# ---- eleventh audit, stage 1 (A-161): a selection of the cases of tests/repro_audit12.py (both modes), expectations written by hand: the retirements of
# several observations must not drop the evaluated items that the comparison between the observations needs (numeric_sample_size_differs, a hold);
# a comparison that is consistent (the same n_eval) is ready. The full grid stays in repro_audit12.py and test_audit11.py.
def _r12():
    from . import repro_audit12
    return repro_audit12


_ELEVENTH = [
    ("A-161", ("precision: best_of_runs, config A, E2 (1000) and E3 (RUN-3, 2000, protocol_change) retired by P-author, order 12",)),
    ("A-161", ("recall: group_statistic:mean, config A, E2 (1000) and E3 (RUN-3, 2000, data_entry_error) retired by P-rev, order 21",)),
    ("A-161", ("f1: group_statistic:median, config A, E2 (1000) and E3 (RUN-3, 2000, relevance_changed) retired by P-author, order 21",)),
    ("A-161", ("precision: group_statistic:min, config A, E2 (1000) and E3 (RUN-3, 2000, protocol_change) retired by P-rev, order 12",)),
    ("A-161", ("f1: group_statistic:max, config A, E2 (1000) and E3 (RUN-3, 2000, protocol_change) retired by P-author, order 12",)),
    ("A-161", ("recall: best_of_runs, config B, E2 and E4 retired by P-rev, order 21",)),
    ("A-161", ("f1: group_statistic:max, config B, E2 and E4 retired by P-author, order 12",)),
    ("A-161", ("precision: best_of_runs, config A, retired ['E2'] stays held",)),
    ("A-161", ("recall: best_of_runs, config A, retired ['E3'] stays held",)),
    ("A-161", ("f1: best_of_runs, config A, retired [] stays held",)),
    ("A-161", ("accuracy: best_of_runs, config A, E2 and E3 retired stays held (the accuracy stop)",)),
    ("A-161", ("control: precision: best_of_runs, config B, E2 and E4 both n_eval 1000, retired is ready",)),
    ("A-161", ("control: f1: group_statistic:max, config A, n_eval 1000 on E2 and E3, retired is ready",)),
    ("A-161", ("control: accuracy: best_of_runs, config A, n_eval 1000 on E2 and E3, retired is ready",)),
]


def _from_repro12(index):
    def build():
        return _r12().CASES[index][2]()
    return build


_seen12 = set()
for _ident, _needles in _ELEVENTH:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r12().CASES) if _i == _ident and all(n in _l for n in _needles)]
    assert _hits, (_ident, _needles)
    for _index in _hits:
        if _index in _seen12:
            continue
        _seen12.add(_index)
        _label = _r12().CASES[_index][1]
        _ready = _label.startswith("control")
        add(f"{_label} ({_ident})", "normal" if _ready else "anomaly", "ready" if _ready else "draft_only", () if _ready else ("numeric_sample_size_differs",),
            _from_repro12(_index))


# ---- eleventh audit, stage 2 (A-162): a selection of the cases of tests/repro_audit12.py (both modes), expectations written by hand: the retirement of a
# duplicate of unknown rounding (nearest_unspecified) must not drop a rounding boundary that only the recomputation of the aggregate from its runs
# finds (numeric_rounding_boundary, a hold); a known rule (nearest_even), an interior value and a formal correction are ready.
_ELEVENTH2 = [
    "accuracy mean of two runs both exact 50.5, the nearest_unspecified duplicate retired as duplicate_registration by P-author keeps",
    "accuracy median of two runs both exact 49.5, the nearest_unspecified duplicate retired as duplicate_registration by P-rev keeps",
    "accuracy mean of two runs both exact 49.5, the nearest_unspecified duplicate retired as data_entry_error by P-author keeps",
    "accuracy median of two runs both exact 50.5, the nearest_unspecified duplicate retired as protocol_change by P-rev keeps",
    "accuracy mean of two runs both exact 50.5, no retirement",
    "accuracy median of two runs both exact 49.5, no retirement",
    "control: mean of two runs both exact 50.5, the duplicate is nearest_even too",
    "control: median of two runs both exact 49.5, both records nearest_even, no retirement",
    "control: mean of two runs both exact 50.0 (interior), the nearest_unspecified duplicate retired",
    "control: median of two runs both exact 50.0 (interior), no retirement",
    "control: mean of two runs both exact 50.5, a formal correction",
]
for _needle in _ELEVENTH2:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r12().CASES) if _i == "A-162" and _needle in _l]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        _label = _r12().CASES[_index][1]
        _ready = _label.startswith("control")
        add(f"{_label} (A-162)", "normal" if _ready else "anomaly", "ready" if _ready else "draft_only", () if _ready else ("numeric_rounding_boundary",),
            _from_repro12(_index))


# ---- eleventh audit, stage 3 (A-160): a selection of the cases of tests/repro_audit12.py (both modes), expectations written by hand: a retired fact ID that
# is used again with another content is evidence_resolution_invalid (a block) from the order of the history nodes, whether or not the fact is still a
# current fact (removed from its element, or its element removed); a note-only change and consecutive identical versions are one node (ready).
_ELEVENTH3 = [
    ("best_of_runs: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as duplicate_registration by P-author (12), v3 removes the fact", "blocked", ("evidence_resolution_invalid",)),
    ("best_of_runs: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as data_entry_error by P-rev (21), v3 removes the element", "blocked", ("evidence_resolution_invalid",)),
    ("group_statistic: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as duplicate_registration by P-rev (12), v3 removes the element", "blocked", ("evidence_resolution_invalid",)),
    ("none: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as data_entry_error by P-author (21), v3 removes the fact", "blocked", ("evidence_resolution_invalid",)),
    ("preselected_run: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as duplicate_registration by P-author (12), v3 removes the element", "blocked", ("evidence_resolution_invalid",)),
    ("preselected_run: F2 v1 duplicate of F1 retired, v2 duplicate of F3 retired as data_entry_error by P-rev (21), v3 removes the fact", "blocked", ("evidence_resolution_invalid",)),
    ("best_of_runs: the original content restored in v3 and retired again, then removed (", "blocked", ("evidence_resolution_invalid",)),
    ("none: the original content restored in v3 and retired again, then removed (", "blocked", ("evidence_resolution_invalid",)),
    ("control: best_of_runs: one true duplicate retired, a note-only v2, v3 removes the fact", "ready", ()),
    ("control: group_statistic: one true duplicate retired, a note-only v2, v3 removes the element", "ready", ()),
    ("control: none: one true duplicate retired, consecutive identical v2, v3 removes the fact", "ready", ()),
    ("control: preselected_run: one true duplicate retired, consecutive identical v2, v3 removes the element", "ready", ()),
]
for _needle, _state, _codes in _ELEVENTH3:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r12().CASES) if _i == "A-160" and _needle in _l]
    assert len(_hits) in (2, 4), (_needle, _hits)
    for _index in _hits:
        _label = _r12().CASES[_index][1]
        add(f"{_label} (A-160)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro12(_index))


# ---- eleventh audit, stage 4 (A-163): a selection of the cases of tests/repro_audit12.py (both modes), expectations written by hand: a condition the
# sentence states that another record leaves unknown or not applicable is no clear difference, so a competing value stays unreviewed (a hold); a known
# other value excludes the record, compatible values are ready, the same stated value is the ordinary selection check.
_A163 = [
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=unknown time_id=same,", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=not_applicable time_id=same,", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 dataset_version=A population_id=X exact 50.0, E2 exact 80.0 dataset_version=unknown population_id=same,", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 time_id=A setting=X exact 50.0, E2 exact 80.0 time_id=not_applicable setting=other,", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 population_id=A dataset_version=X exact 50.0, E2 exact 80.0 population_id=unknown dataset_version=unknown,", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=known time_id=same,", "ready", ()),
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=known time_id=other,", "ready", ()),
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=same time_id=same,", "draft_only", ("numeric_selection_undisclosed",)),
    ("E1 setting=A time_id=X exact 50.0, E2 exact 80.0 setting=same time_id=other,", "draft_only", ("numeric_condition_unreviewed",)),
    ("control: E2 exact 50.0 agrees, setting=unknown time_id=X", "ready", ()),
    ("control: E2 exact 50.0 agrees, time_id=not_applicable setting=X", "ready", ()),
    ("two stated conditions setting and dataset_version: E2 setting=unknown dataset_version=known B", "ready", ()),
    ("two stated conditions setting and dataset_version: E2 setting=not_applicable dataset_version=unknown", "draft_only", ("numeric_condition_unreviewed",)),
    ("two stated conditions population_id and setting: E2 population_id=A setting=A", "draft_only", ("numeric_selection_undisclosed",)),
]
_seen163 = set()
for _needle, _state, _codes in _A163:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r12().CASES) if _i == "A-163" and _needle in _l]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        assert _index not in _seen163, _needle
        _seen163.add(_index)
        _label = _r12().CASES[_index][1]
        add(f"{_label} (A-163)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro12(_index))


# A-160 (review note): the current version of a retired-and-reused fact ID is NOT in the trusted register. F2 version 1 (a duplicate of F1) is retired,
# version 2 (another content) is the current fact without a register row: the register has no row (evidence_register_entry_missing) and the current
# version is a later node after the retired one (evidence_resolution_invalid). Both are blocks; written by hand from the ruling.
add("F2 v1 duplicate of F1 retired, the current v2 (another content) has no row in the trusted register: the reuse is reported with the missing row (A-160)",
    "anomaly", "blocked", ("evidence_register_entry_missing", "evidence_resolution_invalid"),
    lambda: _r12().build160_unregistered("self_confirmed"))



# ---- twelfth audit, stage 1 (A-165): a selection of the cases of tests/repro_audit13.py (both modes), expectations written by hand: a retired run that is
# not a confirmed duplicate stays in A and is still a constituent of the aggregate, so the retirement of a nearest_unspecified duplicate of the aggregate
# keeps its rounding boundary (numeric_rounding_boundary, a hold) whatever the order, the recorder or the number of retirements; a known rule, an interior
# value and a formal correction are ready.
def _r13():
    from . import repro_audit13
    return repro_audit13


def _from_repro13(index):
    def build():
        return _r13().CASES[index][2]()
    return build


_TWELFTH1 = [
    "mean of exact 50.5: E2 duplicate and E3 (protocol_change) retired by P-author, order 12",
    "median of exact 49.5: E2 duplicate and E3 (data_entry_error) retired by P-rev, order 21",
    "mean of exact 49.5: E2 duplicate, E3 and E4 (relevance_changed) retired by P-author, order 21",
    "median of exact 50.5: E2 duplicate, E3 and E4 (protocol_change) retired by P-rev, order 12",
    "mean of exact 50.5: config B, E2 and E3 (duplicate of live E5 rounded 50) retired by P-author, order 12",
    "median of exact 49.5: config B, E2 and E3 (duplicate of live E5 rounded 50) retired by P-rev, order 21",
    "mean of exact 50.5: only ['E3'] retired stays held",
    "median of exact 49.5: only ['E3', 'E4'] retired stays held",
    "median of exact 50.5: only ['E2'] retired stays held",
    "control: mean of exact 50.1 (interior), E2 and E3 retired, order 12 is ready",
    "control: median of exact 50.1 (interior), E2 and E3 retired, order 21 is ready",
    "control: mean of exact 50.5, both records nearest_even, E2 and E3 retired, order 12 is ready",
    "control: median of exact 49.5, both records nearest_even, E2 and E3 retired, order 21 is ready",
    "control: mean of exact 50.5, formal correction of E2 and E3 retired, order 21 is judged as before",
    "control: median of exact 49.5, formal correction of E2 and E3 retired, order 12 is judged as before",
]
for _needle in _TWELFTH1:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r13().CASES) if _i == "A-165" and _needle in _l]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        _label = _r13().CASES[_index][1]
        _ready = _label.startswith("control")
        add(f"{_label} (A-165)", "normal" if _ready else "anomaly", "ready" if _ready else "draft_only", () if _ready else ("numeric_rounding_boundary",),
            _from_repro13(_index))


# ---- twelfth audit, stage 2 (A-166): a selection of the cases of tests/repro_audit13.py (both modes), expectations written by hand: a retired record of the
# SAME observation as the secondary citation or as its cited primary (S3, also S4) still constrains the observation (its evaluated items, its rounding),
# whatever the side, the order, the recorder, the reason (not withdrawn_by_source) or the number of retirements. The cited primary itself must still be live
# (A-153). Config A (the primary says 2500 items, S3 5000): numeric_source_record_mismatch, a block; config B (S3 74.84 nearest_unspecified beside an exact
# 74.845 or 74.835): numeric_rounding_boundary, a hold. A retired S3 on the primary's own source whose count contradicts the live primary stays a
# numeric_fact_contradiction only (A-153: it is no second record of a live primary). Normal controls: withdrawn_by_source, the same count, a known rounding rule, an interior value.
_TWELFTH2 = [
    ("config A, S3 on S1, retired as duplicate_registration by P-author, order 12", "blocked", ("numeric_source_record_mismatch",)),
    ("config A, S3 on S1, retired as data_entry_error by P-rev, order 21", "blocked", ("numeric_source_record_mismatch",)),
    ("config A, S3 and S4 on S1 both retired by P-rev, order 12", "blocked", ("numeric_source_record_mismatch",)),
    ("config A, S3 on S2e, retired as protocol_change by P-author, order 21", "blocked", ("numeric_source_record_mismatch",)),
    ("config A, S3 on S2e, retired as relevance_changed by P-rev, order 12", "blocked", ("numeric_source_record_mismatch",)),
    ("config A, S3 on S2, retired as duplicate_registration by P-rev, order 12", "blocked", ("numeric_fact_contradiction",)),
    ("config A, S3 on S1, not retired stays as before", "blocked", ("numeric_source_record_mismatch",)),
    ("config B/74.845, S3 on S1, retired as duplicate_registration by P-author, order 12", "draft_only", ("numeric_rounding_boundary",)),
    ("config B/74.835, S3 on S1, retired as relevance_changed by P-rev, order 21", "draft_only", ("numeric_rounding_boundary",)),
    ("config B/74.845, S3 on S2e, retired as protocol_change by P-author, order 12", "draft_only", ("numeric_rounding_boundary",)),
    ("config B/74.835, S3 on S2e, retired as duplicate_registration by P-rev, order 21", "draft_only", ("numeric_rounding_boundary",)),
    ("config B, S3 on S1, not retired stays as before", "draft_only", ("numeric_rounding_boundary",)),
    ("control: config A, S3 on S1 retired as withdrawn_by_source is ready", "ready", ()),
    ("control: config A, S3 on S2e retired as withdrawn_by_source is ready", "ready", ()),
    ("control: config B, S3 on S1 retired as withdrawn_by_source is ready", "ready", ()),
    ("control: config A, S3 on S1 with the same n_eval 2500 retired as duplicate_registration is ready", "ready", ()),
    ("control: config A, S3 on S2e with the same n_eval 2500 retired as data_entry_error is ready", "ready", ()),
    ("control: config B, S3 nearest_even retired is ready", "ready", ()),
    ("control: config B, interior exact primary 74.84 (internal 74.840) retired S3 is ready", "ready", ()),
    ("control: config A, S3 formally corrected to S5 by P-rev is ready", "ready", ()),
    ("control: config B, S3 formally corrected to S5 by P-author is ready", "ready", ()),
]
for _needle, _state, _codes in _TWELFTH2:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r13().CASES) if _i == "A-166" and _needle in _l]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r13().CASES[_index][1]} (A-166)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro13(_index))


# ---- twelfth audit, stage 3 (A-167): a selection of the cases of tests/repro_audit13.py (both modes), expectations written by hand: E1 (bound, 50 rounded) and
# E2 (exact 50.0, the same condition, run RUN-2 with the seed of E1) are of UNKNOWN identity; E3 (another run, seed 3) leaves a condition unknown or not applicable.
# E2 and E3 are known distinct runs whose values cannot be one value (50.0 against 50.1 or 49.9): whichever E2 is, E3 competes with the reported value, so the
# condition is unreviewed (numeric_condition_unreviewed), for the stated condition and for an unshown one, with or without a selection (preselected_run), in either
# record order, with E2 or E3 retired (a retirement that is no confirmed duplicate keeps the record in A). Normal controls: E3 also 50.0, a known other condition B of
# a stated condition, E2 rounded 50 (no conflict), an exclusion within a disclosed run group.
_P = "E1 50 rounded, E2 50.0 (seed 1: identity unknown), E3 "
_TWELFTH3 = [
    (_P + "50.1 setting=unknown, stated=same, order 23, selection none", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "50.1 setting=not_applicable, stated=same, order 32, selection preselected_run", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "49.9 setting=unknown, stated=same, order 32, selection none", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "49.9 setting=not_applicable, stated=none, order 23, selection preselected_run", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "50.1 dataset_version=unknown, stated=same, order 23, selection none", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "50.1 population_id=not_applicable, stated=other, order 32, selection none", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "49.9 time_id=unknown, stated=none, order 23, selection none", "draft_only", ("numeric_condition_unreviewed",)),
    (_P + "50.1 time_id=not_applicable, stated=other, order 32, selection preselected_run", "draft_only", ("numeric_condition_unreviewed",)),
    ("E3 setting=B known but the sentence states no condition: unreviewed", "draft_only", ("numeric_condition_unreviewed",)),
    ("E2 seed 2 (another run), E3 50.1 setting=unknown: held as before", "draft_only", ("numeric_condition_unreviewed",)),
    ("E3 retired as protocol_change by P-rev still constrains, setting=unknown, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("E2 and E3 both retired as data_entry_error by P-author (not confirmed duplicates: they stay in A), time_id=unknown, order 23", "draft_only", ("numeric_condition_unreviewed",)),
    ("E2 retired as relevance_changed stays in A, E3 50.1 population_id=unknown", "draft_only", ("numeric_condition_unreviewed",)),
    ("control: E3 also 50.0, setting=unknown, stated=same", "ready", ()),
    ("control: E3 also 50.0, dataset_version=not_applicable, stated=none", "ready", ()),
    ("control: E3 also 50.0, time_id=unknown, stated=other", "ready", ()),
    ("control: stated setting=A, E3 setting=B (a known other condition) is ready", "ready", ()),
    ("control: stated time_id=A, E3 time_id=B (a known other condition) is ready", "ready", ()),
    ("E3 50.1 setting=unknown, stated=same, E2 rounded 50 nearest_even is no conflict", "ready", ()),
    ("control: E1 and E2 (49.0) a disclosed run group of 2 (seed 2), E3 outside setting=unknown 50.1 compatible with E1", "ready", ()),
    ("control: E1 and E2 (49.0) a disclosed run group of 2 (seed 2), E3 outside population_id=unknown 50.1 compatible with E1", "ready", ()),
    ("control: group G of 2 runs with E2 of unknown identity, E3 outside setting=unknown 50.1: the group is the selection, no unreviewed condition", "draft_only", ("numeric_selection_undisclosed",)),
    ("control: group G of 3 runs with E2 of unknown identity, E3 outside time_id=unknown 50.1: the group is the selection, no unreviewed condition", "draft_only", ("numeric_selection_undisclosed",)),
]
for _needle, _state, _codes in _TWELFTH3:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r13().CASES) if _i == "A-167" and _needle in _l]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r13().CASES[_index][1]} (A-167)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro13(_index))


# ---- A-168 (twelfth audit): the verdict and the codes of these cases are the same before and after the text fix; the detail text itself is asserted in
# tests/test_wording168.py (the controls compare the state and the codes only)
_r13_168 = [(i, row) for i, row in enumerate(_r13().CASES) if row[0] == "A-168"]
for _i, (_id, _label, _f, _e) in _r13_168:
    if "vanished" in _label or "names both" in _label or "conflicting pair" in _label:
        continue
    _ready = _e == "ready"
    add(f"{_label} (A-168)", "normal" if _ready else "anomaly", "ready" if _ready else "draft_only", () if _ready else ("numeric_condition_unreviewed",), _from_repro13(_i))


# ---- twelfth audit, stage 5b (A-169): the n_eval comparison of a retirement uses the evaluated items of the retirement candidates taken together.
# Expectations written by hand: E2 (rounded 50, no n_eval) is not the same observation as E5 (RUN-5, 50.1) and the retired E4 (n_eval 1000) differs from
# the n_eval 2000 of the live E3, so E2 stays in A (its retirement is not complete) and competes with E5 (numeric_competing_candidate, a hold). Equal
# n_eval, a run of seed 5 for E5 and an exact 50.1 for E2 leave no competing candidate: ready.
_TWELFTH5 = [
    ("f1: E2 (50) and E4 (n_eval 1000) retired by P-author, order 12, E3 live", "draft_only", ("numeric_competing_candidate",)),
    ("precision: E2 (50) and E4 (n_eval 1000) retired by P-rev, order 21, E3 retired (protocol_change)", "draft_only", ("numeric_competing_candidate",)),
    ("recall: E2 and E4 retired, preselected_run", "draft_only", ("numeric_competing_candidate",)),
    ("control: f1: E3 also n_eval 1000, E2 and E4 retired is ready", "ready", ()),
    ("control: precision: E5 is a run of seed 5, E2 and E4 retired is ready", "ready", ()),
    ("control: recall: E2 is exactly 50.1 too, E2 and E4 retired is ready", "ready", ()),
]
for _needle, _state, _codes in _TWELFTH5:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r13().CASES) if _i == "A-169" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r13().CASES[_index][1]} (A-169)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro13(_index))


# ---- thirteenth audit, stage 1 (A-170): a selection of the cases of tests/repro_audit14.py (both modes), expectations written by hand: the rounding boundary
# of a recomputed aggregate of the relevant set (the statistic of its registered constituent runs is on an end of the rounding interval of a
# nearest_unspecified record) is reported whichever record is bound, a single run, the aggregate of another group or the aggregate itself (mean, median,
# max, min); an interior value and a known rule are ready.
def _r14():
    from . import repro_audit14
    return repro_audit14


def _from_repro14(index):
    def build():
        return _r14().CASES[index][2]()
    return build


_THIRTEENTH1 = [
    ("mean of exact 50.5: G1 nearest_even, G2 nearest_unspecified, bound g1 is held", "draft_only", ("numeric_rounding_boundary",)),
    ("median of exact 49.5: G1 nearest_even, G2 nearest_unspecified, bound single is held", "draft_only", ("numeric_rounding_boundary",)),
    ("max of exact 50.5: G1 nearest_even, G2 nearest_unspecified, bound single is held", "draft_only", ("numeric_rounding_boundary",)),
    ("min of exact 49.5: G1 nearest_even, G2 nearest_unspecified, bound single is held", "draft_only", ("numeric_rounding_boundary",)),
    ("mean of exact 50.5: G1 and G2 nearest_unspecified, bound g1 is held", "draft_only", ("numeric_rounding_boundary",)),
    ("median of exact 49.5: G1 nearest_even, G2 nearest_unspecified, bound g2 is held", "draft_only", ("numeric_rounding_boundary",)),
    ("mean of exact 50.5: bound G1, constituent duplicates dup retired by P-author, order 12 is held", "draft_only", ("numeric_rounding_boundary",)),
    ("median of exact 49.5: bound G1, constituent duplicates dup2 retired by P-rev, order 21 is held", "draft_only", ("numeric_rounding_boundary",)),
    ("control: mean of 50.1, both groups nearest_even, bound g1 is ready", "ready", ()),
    ("control: median of exact 50.5, both groups nearest_even, bound single is ready", "ready", ()),
    ("control: max of 50.1, G2 nearest_unspecified (interior), bound single is ready", "ready", ()),
    ("control: min of 50.1, both groups nearest_even, bound single is ready", "ready", ()),
    ("control: median of 50.1, G2 nearest_unspecified (interior), bound g2 is ready", "ready", ()),
]
for _needle, _state, _codes in _THIRTEENTH1:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r14().CASES) if _i == "A-170" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r14().CASES[_index][1]} (A-170)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro14(_index))


# ---- thirteenth audit, stage 2 (A-171): a selection of the cases of tests/repro_audit14.py (both modes), expectations written by hand: the cited primary
# named by another record of the same proven observation (a mate of the citation: same study, version, locator and statistic role) is not lost when the claim
# is bound to another mate, or when the mate that names it is only retired; its count and its rounding boundary are kept. A mate withdrawn by its source,
# a formally corrected mate, a primary with the same count and an observation none of whose records names a primary are as before.
_THIRTEENTH2 = [
    ("config A n_eval 5000 vs primary 2500, S1 cites nothing, bound S3 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config A n_eval 5000 vs primary 2500, S1 cites nothing, bound S1 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config A n_eval 10000 vs primary 2500, S1 cites S4, bound S1 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config A n_eval 5000, S1 cites nothing, S3 retired as duplicate_registration by P-author, bound S1 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config A n_eval 10000, S1 cites S4, S3 retired as protocol_change by P-rev, bound S1 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config B primary exact 74.845, S1 and S3 nearest_unspecified, bound S3 is held for the boundary", "draft_only", ("numeric_rounding_boundary",)),
    ("config B primary exact 74.845, S1 and S3 nearest_unspecified, bound S1 is held for the boundary", "draft_only", ("numeric_rounding_boundary",)),
    ("config B primary exact 74.835, S3 retired as data_entry_error by P-rev, bound S1 is held for the boundary", "draft_only", ("numeric_rounding_boundary",)),
    ("control: config A n_eval 5000, S1 cites S4, S3 withdrawn by its source, bound S1 is ready", "ready", ()),
    ("control: config A n_eval 10000, S1 cites nothing, the primary has the same count, S3 (wrong count) formally corrected, bound S1 is ready", "ready", ()),
    ("control: config A n_eval 5000, S1 cites nothing, S3 names no primary, bound S1 is ready", "ready", ()),
    ("control: config A n_eval 10000, S1 cites S4, the primary has the same count, bound S1 is ready", "ready", ()),
    ("control: config B primary exact 74.845, S3 withdrawn by its source, bound S1 is ready", "ready", ()),
    ("control: config B primary exact 74.840 (interior), bound S1 is ready", "ready", ()),
    ("control: config A n_eval 5000, the primary named by S3 was withdrawn by its source, bound S1 is ready", "ready", ()),
    ("control: config A n_eval 5000, the primary named by S3 measures another dataset, bound S1 is ready", "ready", ()),
    ("control: config A n_eval 5000, the primary named by S3 is not cited by the claim, bound S1 is ready", "ready", ()),
    ("config A n_eval 5000 vs primary 2500, S1 states no count (S3 does), bound S1 is a count mismatch", "blocked", ("numeric_source_record_mismatch",)),
    ("config B the primary named by S3 is exact 70.00, bound S1 is a contradiction", "blocked", ("numeric_selection_undisclosed", "numeric_source_record_mismatch")),
    ("control: config A n_eval 5000, the primary named by S3 was retired (protocol_change), bound S1 is ready", "ready", ()),
    ("control: config C the primary named by S3 prints 74.8, bound S1 keeps its own printing and is ready", "ready", ()),
]
for _needle, _state, _codes in _THIRTEENTH2:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r14().CASES) if _i == "A-171" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r14().CASES[_index][1]} (A-171)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro14(_index))


# ---- thirteenth audit, stage 3 (A-172): a selection of the cases of tests/repro_audit14.py (both modes), expectations written by hand: the observations of
# conditions the sentence does not show (all of them known other observations) are one set with the records that must agree: pairs that meet are not a common
# value (50 % printed over 202, 206 and 10403 items: 1/2, 50/101 or 51/101, 51/103 or 52/103, no value of the three), whichever record is bound, in whichever
# order, with selection none or preselected_run and for each of the four condition items. A condition the sentence names, a common value that exists
# (10404 items) and the conditions all equal (the ordinary selection check) are as before.
_THIRTEENTH3 = [
    ("202/206/10403 all 50 nearest_even, setting=A,B,B, order 123, E1 bound, selection none is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("202/206/10403 all 50 nearest_even, setting=A,B,B, order 321, E2 bound, selection none is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("202/206/10403 all 50 nearest_even, setting=A,B,B, order 231, E3 bound, selection preselected_run is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("202/206/10403 all 50 nearest_even, dataset_version=A,B,B, order 132, E1 bound, selection preselected_run is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("202/206/10403 all 50 nearest_even, population_id=A,B,B, order 213, E1 bound, selection none is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("202/206/10403 all 50 nearest_even, time_id=A,B,B, order 312, E1 bound, selection none is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("setting=A,B,C: E1 bound is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("setting=A,B,C: E3 bound is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("time_id=A,B,C: E2 bound is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("all in condition A (setting), E1 bound is held as before", "draft_only", ("numeric_selection_undisclosed",)),
    ("setting=A,B,B, E3 retired as protocol_change by P-rev still constrains, E1 bound is held", "draft_only", ("numeric_condition_unreviewed",)),
    ("control: 10403 -> 10404 (a common value 1/2 exists), setting=A,B,B, E1 bound is ready", "ready", ()),
    ("control: 10403 -> 10404 (a common value 1/2 exists), population_id=A,B,B, E3 bound is ready", "ready", ()),
    ("control: the sentence names the condition of E1, setting=A,B,B, the other conditions are out of the competition", "ready", ()),
    ("control: the sentence names the condition of E2, time_id=A,B,B, the other conditions are out of the competition", "ready", ()),
]
for _needle, _state, _codes in _THIRTEENTH3:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r14().CASES) if _i == "A-172" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r14().CASES[_index][1]} (A-172)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro14(_index))


# ---- thirteenth audit, stage 4 (A-173): a selection of the cases of tests/repro_audit14.py (both modes), expectations written by hand: a record replaced by a formal
# correction (E3 with 2000 items corrected to E6 with 1000) and a literature record withdrawn by its source (S4, a count or a value of its own) are not other
# observations of the comparison of the evaluated items and not candidates of the retirement of another record: the duplicates E2/E4 and S3 leave as before.
# A correction that keeps the old count, an ordinary retirement (also one of an experiment record "withdrawn by a source") and a live E3 are as before.
_THIRTEENTH4 = [
    ("f1: E3 (2000) formally corrected to E6 (1000), E2 and E4 retired by P-author, order 12 is ready", "ready", ()),
    ("f1: E3 (2000) formally corrected to E6 (1000), E2 and E4 retired by P-rev, order 21 is ready", "ready", ()),
    ("precision: E3 (2000) formally corrected to E6 (1000), E2 and E4 retired by P-rev, order 12 is ready", "ready", ()),
    ("recall: E3 (2000) formally corrected to E6 (1000), E2 and E4 retired by P-author, order 21 is ready", "ready", ()),
    ("f1: E3 corrected to E6, preselected_run is ready", "ready", ()),
    ("control: f1: only the corrected E6 registered (E3 never), E2 and E4 retired is ready", "ready", ()),
    ("control: f1: E3 (2000) corrected to E6 with the same 2000, E2 and E4 retired stays held", "draft_only", ("numeric_competing_candidate",)),
    ("control: f1: E3 (2000) retired (protocol_change) instead of corrected, E2 and E4 retired stays held", "draft_only", ("numeric_competing_candidate",)),
    ("control: recall: E3 (2000) retired as withdrawn_by_source (an experiment record is not withdrawn by a source), E2 and E4 retired stays held", "draft_only", ("numeric_competing_candidate",)),
    ("control: precision: E3 live (2000), E2 and E4 retired stays held", "draft_only", ("numeric_competing_candidate",)),
    ("config B: S4 (items) withdrawn by its source, S3 retired as duplicate, by P-author, order 12, S2-S4 cited is ready", "ready", ()),
    ("config B: S4 (value) withdrawn by its source, S3 retired as duplicate, by P-rev, order 21, S2-S4 not cited is ready", "ready", ()),
    ("control: config B without S4 is ready", "ready", ()),
    ("control: config B: S4 (items) retired as protocol_change (not withdrawn by its source) stays held", "blocked", ("numeric_competing_candidate", "numeric_fact_contradiction")),
    ("control: config B: S4 (value) retired as duplicate_registration stays held", "blocked", ("numeric_competing_candidate", "numeric_fact_contradiction")),
]
for _needle, _state, _codes in _THIRTEENTH4:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r14().CASES) if _i == "A-173" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r14().CASES[_index][1]} (A-173)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro14(_index))


# ---- thirteenth audit, stage 5 (A-174): a selection of the cases of tests/repro_audit14.py (both modes), expectations written by hand: the relation of two
# observations (same, unknown, distinct) presumes one measurement: records of other conditions are other observations whatever their run, seed and protocol say.
# E1 50 rounded (setting A, bound), E2 50.0 (setting A), E3 50.1 of another setting, unknown or not applicable, the sentence stating no condition or setting A, the
# run of E3 another one or the run of E2 itself, and E2 of a third setting, are held
# (numeric_condition_unreviewed). Values that agree, a sentence that names the condition, a record of the condition of E2 and a retired record that stays in A
# are as before (controls).
_THIRTEENTH5 = [
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-3 seed 1) setting=known, stated=none, selection none, order 23", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-3 seed 1) setting=unknown, stated=same, selection preselected_run, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-3 seed 1) setting=not_applicable, stated=none, selection none, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-2 seed 1) setting=known, stated=none, selection none, order 23", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-2 seed 1) setting=unknown, stated=same, selection none, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 (RUN-2 seed 1, setting A), E3 50.1 (RUN-2 seed 1) setting=not_applicable, stated=none, selection preselected_run, order 23", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 setting C, E3 50.1 setting=known, no condition stated, selection none, order 23", "draft_only", ("numeric_condition_unreviewed",)),
    ("E1 50 rounded setting A bound, E2 50.0 setting C, E3 50.1 setting=unknown, no condition stated, selection preselected_run, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("E3 (RUN-2 seed 1, setting B) retired as protocol_change by P-rev still constrains, order 32", "draft_only", ("numeric_condition_unreviewed",)),
    ("control: E3 (RUN-2 seed 1, setting B) retired as duplicate_registration of E2 by P-rev", "draft_only", ("numeric_condition_unreviewed",)),
    ("control: E3 also 50.0 (RUN-2 seed 1), setting=known, stated=none is ready", "ready", ()),
    ("control: E3 also 50.0 (RUN-3 seed 1), setting=unknown, stated=same is ready", "ready", ()),
    ("control: the sentence names setting A, E3 (RUN-2 seed 1) setting=B known is out of the competition is ready", "ready", ()),
    ("control: the sentence names setting A, E2 setting C and E3 setting B are out of the competition is ready", "ready", ()),
    ("control: E2 setting C, E3 setting B 50.0 (no conflict between them) is ready", "ready", ()),
    ("control: E3 (RUN-3 seed 1) in the same setting A as E2 (the ordinary selection check)", "draft_only", ("numeric_competing_candidate",)),
    ("control: E3 (RUN-2 seed 1) in the same setting A as E2 (the ordinary selection check)", "blocked", ("numeric_competing_candidate", "numeric_fact_contradiction")),
]
for _needle, _state, _codes in _THIRTEENTH5:
    _hits = [i for i, (_i, _l, _f, _e) in enumerate(_r14().CASES) if _i == "A-174" and _l.startswith(_needle)]
    assert len(_hits) == 2, (_needle, _hits)
    for _index in _hits:
        add(f"{_r14().CASES[_index][1]} (A-174)", "normal" if _state == "ready" else "anomaly", _state, _codes, _from_repro14(_index))
