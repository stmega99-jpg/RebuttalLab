"""P1b-1 controls (added to the 287 of P1a, whose names and expectations are untouched).

Kinds: `twin_b` the ORIGINAL construction of a P1a control whose input the P1a evaluator accepted for the wrong reason (built with
fixtures.original_edits(); its expected value is written out by hand below); `normal` a good v2 input; `anomaly` an input a new check
must refuse or hold. Expected values are hand-written from SPEC 13 / P1B1-NUMERIC.md.
"""
import copy

from refeval import digest

from . import controls as p1a
from .fixtures import Case, ORIGINAL_EDITS, SLOTS, VALUE_TEXT, base_fact, original_edits, ready_case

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
    6: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    27: ("blocked", {"approval_impact_pending", "numeric_source_changed"}),
    28: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    29: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    30: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    31: ("blocked", {"approval_invalidated", "signature_not_applicable", "numeric_source_changed"}),
    32: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    62: ("blocked", {"approval_impact_pending", "numeric_source_changed"}),
    63: ("blocked", {"approval_impact_pending", "approval_invalidated", "numeric_source_changed"}),
    64: ("blocked", {"approval_impact_pending", "numeric_source_changed"}),
    65: ("blocked", {"approval_impact_pending", "dependency_stale", "numeric_source_changed"}),
    145: ("blocked", {"approval_impact_pending", "dependency_stale", "numeric_source_changed"}),
    146: ("blocked", {"dependency_stale", "lineage_inconsistent", "numeric_source_changed"}),
    153: ("blocked", {"numeric_source_changed"}),
    154: ("blocked", {"approval_invalidated", "numeric_source_changed"}),
    165: ("blocked", {"approval_impact_pending", "signature_not_applicable", "numeric_source_changed"}),
    242: ("blocked", {"approval_impact_pending", "numeric_source_changed"}),
    282: ("blocked", {"approval_invalidated", "lineage_inconsistent", "signature_not_applicable", "numeric_source_changed"}),
    283: ("blocked", {"approval_impact_pending", "dependency_stale", "signature_not_applicable", "version_content_conflict",
                      "numeric_source_changed"}),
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
def restate(case, value_slot, text, **slot_extra):
    """Change what the single value statement says (slots, rendering text, C1 text, document text and span) before approvals."""
    claim = case.claim()
    claim["rendering"]["slots"] = dict(claim["rendering"]["slots"], value=value_slot, **slot_extra)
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


@new("rounded 0.7 with a declared hundredths resolution shown as 70%", "normal", "ready")
def _():
    case = Case()
    value = dict(original_string="0.7", scale="proportion", exactness="rounded", rounding="nearest_even", resolution_places=2)
    with_fact(case, value="0.7", value_object=value)
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    restate(case, pct(0, decimal="70"), "The accuracy of ours was 70% on the example-set test split.")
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


@new("a duplicate registration retired with a record (A-64)", "normal", "ready")
def _():
    case = conflicting(Case())
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    return finished(case)


@new("a retired fact is bound (A-64)", "anomaly", "blocked", "numeric_source_retired")
def _():
    case = Case()
    resolve(case, "RES-1", "retired", entry_of(case, "E1", "F1"), reason="withdrawn_by_source")
    return finished(case)


@new("a resolution after the approval leaves the approval pending (A-64)", "anomaly", "draft_only", "approval_impact_pending")
def _():
    case = conflicting(Case())
    case.standard_approvals()
    resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
    return case.finish()


@new("a resolution after an independent approval cannot be judged away (A-64)", "anomaly", "draft_only", "approval_impact_pending",
     "signature_not_applicable")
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


@new("two resolutions of one row (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = conflicting(Case())
    row = entry_of(case, "E2", "F2")
    resolve(case, "RES-1", "retired", row, reason="duplicate_registration")
    resolve(case, "RES-2", "retired", row, reason="data_entry_error")
    return finished(case)


@new("corrections that form a cycle (A-64)", "anomaly", "blocked", "evidence_resolution_invalid", "numeric_fact_contradiction")
def _():
    case = conflicting(Case())
    a, b = entry_of(case, "E1", "F1"), entry_of(case, "E2", "F2")
    resolve(case, "RES-1", "corrected", a, b)
    resolve(case, "RES-2", "corrected", b, a)
    return finished(case)


@new("a retired fact id is used again in a later version (A-64)", "anomaly", "blocked", "evidence_resolution_invalid")
def _():
    case = Case()
    resolve(case, "RES-1", "retired", entry_of(case, "E1", "F1"), reason="withdrawn_by_source")
    case.set_content("E1", dict(case.el("E1")["content"], note="used again"))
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


@new("best of one run when two are registered (A-66)", "anomaly", "blocked", "numeric_selection_conflict")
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
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (a run selected before the evaluation).",
            selection="preselected_run")
    return finished(case)


@new("a mean over registered runs of one group (A-66)", "normal", "ready")
def _():
    run = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="GRP-1", k=3)
    case = Case()
    case.reset_fact(aggregation="mean", run=run)
    restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (mean over 3 runs).",
            aggregation="mean", selection="group_statistic", k=3)
    return finished(case)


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


@twin(137, "draft_only", "approval_impact_pending", "numeric_selection_undisclosed")
def _():
    case = cited_second("self_confirmed")
    with original_edits():
        case.set_content("E2", dict(case.el("E2")["content"], value="61.00"))
    return case.finish()


@twin(138, "draft_only", "approval_impact_pending", "signature_not_applicable", "numeric_selection_undisclosed")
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


@new("a secondary citation with a recorded check that agrees", "normal", "ready")
def _():
    return finished(lit(kind="secondary_citation"))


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
