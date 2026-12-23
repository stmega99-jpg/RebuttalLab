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
    """Replace the fact F1 of E1 (a new version) and bind to it."""
    case.set_content("E1", dict(facts=[base_fact(**over)]))
    case.refresh_deps()
    case.rebind()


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
    fact = base_fact(aggregation="mean", observed_counts=dict(numerator=7484, denominator=10000))
    fact["run"] = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="GRP-1", k=3)
    case.set_content("E1", dict(facts=[fact]))
    case.refresh_deps()
    case.rebind()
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
