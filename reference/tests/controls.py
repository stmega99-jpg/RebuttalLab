"""Hand-labelled synthetic controls: (name, builder, expected submission state, expected set of reason codes).

The expected values were fixed by hand from the specification (SPEC.md), before running the evaluator. A control that
fails means the evaluator or the hand reasoning is wrong; both are looked at, never silently aligned.
"""
import copy

from refeval import digest, element_digest

from .fixtures import SLOTS, Case, VALUE_TEXT, attr, base_fact, descriptive_attributes, procedural_attributes, ready_case, span

CONTROLS = []


def control(name, state, *codes):
    def register(fn):
        CONTROLS.append((name, fn, state, frozenset(codes)))
        return fn
    return register


def old_digest(case, eid):
    return element_digest(case.el(eid)["kind"], case.el(eid)["content"])


def evidence_changed(mode):
    case = ready_case(mode)
    before = old_digest(case, "E1")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.refresh_deps()
    return case, before


def claim_first(mutate, mode="self_confirmed"):
    """A case whose claim record is changed BEFORE the approvals are given (the approvals bind the claim record)."""
    case = Case(mode)
    mutate(case.claim())
    return case.standard_approvals().finish()


# ======================================================================== ready
@control("normal self-confirmation", "ready")
def _():
    return ready_case("self_confirmed").finish()


@control("normal independent confirmation", "ready")
def _():
    return ready_case("independent").finish()


@control("unrelated change (self)", "ready")
def _():
    case = ready_case("self_confirmed")
    case.set_content("U1", dict(note="changed, still not part of the document"))
    return case.finish()


@control("unrelated change (independent)", "ready")
def _():
    case = ready_case("independent")
    case.set_content("U1", dict(note="changed, still not part of the document"))
    case.set_content("T1", dict(note="log reference 2"))
    return case.finish()


@control("revert X -> Y -> X keeps the approval", "ready")
def _():
    case = ready_case("independent")
    x = dict(case.el("E1")["content"])
    dx = old_digest(case, "E1")
    case.set_content("E1", dict(x, value="75.10"))
    dy = old_digest(case, "E1")
    case.set_content("E1", x)
    case.el("E1")["lineage"] = [dict(version=1, digest=dx), dict(version=2, digest=dy)]
    case.refresh_deps()
    return case.finish()


@control("evidence change judged no_impact by an independent person", "ready")
def _():
    case, before = evidence_changed("independent")
    after = old_digest(case, "E1")
    case.judge("AP-doc", "E1", before, after)
    case.judge("AP-claim", "E1", before, after)
    return case.finish()


@control("withdrawn approval replaced by a new one", "ready")
def _():
    case = ready_case("self_confirmed")
    case.revoke("AP-doc", "withdrawn")
    case.approve("document", "D1", "AP-doc-2", granted_at=800)
    return case.finish()


@control("information and minor warnings do not stop", "ready")
def _():
    case = ready_case("self_confirmed")
    case.warn("W1", "info")
    case.warn("W2", "minor")
    return case.finish()


@control("critical warning with a recorded resolution", "ready")
def _():
    case = ready_case("self_confirmed")
    case.warn("W1", "critical", raised_at=900, resolved_at=950, resolved_by="P-rev")
    return case.finish()


@control("human judgment covered by the claim approval", "ready")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "AP-claim", judgment_for=["population"])
    return case.finish()


@control("free-text claim judged by a person", "ready")
def _():
    case = Case("self_confirmed")
    case.claim().update(rendering=None, claim_types=["procedural_report"], attributes=procedural_attributes(), free_text_class="pointer")
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "AP-claim", judgment_for=["rendering", "free_text_class"])
    return case.finish()


@control("draft equal to the committed version", "ready")
def _():
    case = Case("self_confirmed")
    case.el("E1")["draft_digest"] = old_digest(case, "E1")
    return case.standard_approvals().finish()


@control("joint condition satisfied and approved", "ready")
def _():
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0]["requires_approval"] = True
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    return case.finish()


@control("declared_in joint condition satisfied", "ready")
def _():
    case = Case("self_confirmed")
    case.set_content("R1", dict(case.el("R1")["content"], allowed_metrics=["accuracy", "recall"]))
    case.inp["joint_conditions"].append(dict(id="J2", members=["E1", "R1"], rule="declared_in",
                                             params=dict(field="metric", list_field="allowed_metrics", resolvers=dict(E1="F1")),
                                             requires_approval=False, min_changed_members=1))
    return case.standard_approvals().finish()


@control("plan template", "ready")
def _():
    case = Case("self_confirmed")
    text = "We plan to report the accuracy of ours on the example-set test split."
    case.set_content("C1", dict(text=text))
    case.set_content("D1", dict(text=text))
    case.refresh_deps()
    case.claim().update(claim_types=["procedural_report"], attributes=procedural_attributes(), numeric_bindings=[])
    slots = {k: v for k, v in SLOTS.items() if k != "value"}
    case.claim()["rendering"] = dict(template_id="plan_statement", slots=slots, text=text)
    return case.standard_approvals().finish()


@control("percent rendering of a ratio", "ready")
def _():
    case = Case("self_confirmed")
    text = "The accuracy of ours was 60.0% on the example-set test split."
    case.set_content("C1", dict(text=text))
    case.set_content("D1", dict(text=text))
    ratio = dict(original_string="60/100", scale="proportion", exactness="exact_ratio", ratio=[60, 100])
    case.set_content("E1", dict(facts=[base_fact(value="60/100", value_object=ratio)]))
    case.refresh_deps()
    case.claim()["rendering"] = dict(template_id="value_statement", text=text,
                                     slots=dict(SLOTS, value={"ratio": [60, 100], "places": 1, "display_unit": "percent"}))
    case.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    return case.standard_approvals().finish()


@control("required element approval present (independent)", "ready")
def _():
    case = Case("independent")
    case.el("E1")["requires_approval"] = True
    case.standard_approvals()
    case.approve("element", "E1", "AP-e1", level="independent", approver="P-rev")
    return case.finish()


@control("new dependency covered by a judgement", "ready")
def _():
    # construction changed with the A-27 / A-37 fixes (expectation unchanged): X1 was already part of the document, so the
    # new edge C1 -> X1 is a change of the document's relations that needs its own judgement; for the claim approval X1 is
    # new and its judgement covers the edge
    case = ready_case("independent")
    case.depend("C1", "X1")
    case.judge("AP-claim", "X1", None, old_digest(case, "X1"))
    edge, edge_digest_ = case.edge("C1", "X1")
    case.judge("AP-doc", edge, None, edge_digest_)
    return case.finish()


@control("minimum spec version equals the approval's", "ready")
def _():
    case = Case("self_confirmed")
    case.inp["rules"]["min_spec_version"] = 1
    case.inp["rules"]["trusted_min_spec_version"] = 1       # construction changed with the A-45 fix: the trusted floor must not exceed it
    case.approve("document", "D1", "AP-doc", spec=1)
    return case.finish()


@control("approval expires after the evaluation time", "ready")
def _():
    case = Case("self_confirmed")
    case.approve("document", "D1", "AP-doc", expires_at=1001)
    return case.finish()


# ======================================================================== draft_only
@control("required document approval missing (self)", "draft_only", "approval_missing")
def _():
    return Case("self_confirmed").finish()


@control("required claim approval missing (independent)", "draft_only", "approval_missing")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    return case.finish()


@control("required element approval missing", "draft_only", "approval_missing")
def _():
    case = Case("self_confirmed")
    case.el("E1")["requires_approval"] = True
    return case.standard_approvals().finish()


@control("required joint approval missing", "draft_only", "approval_missing")
def _():
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0]["requires_approval"] = True
    return case.standard_approvals().finish()


@control("serious warning after the signature", "draft_only", "critical_warning_open")
def _():
    case = ready_case("independent")
    case.warn("W1", "critical", raised_at=900)
    return case.finish()


@control("serious warning before the approval, never resolved", "draft_only", "critical_warning_open")
def _():
    case = ready_case("self_confirmed")
    case.warn("W1", "critical", raised_at=400)
    return case.finish()


@control("evidence changed (self)", "draft_only", "approval_impact_pending")
def _():
    return evidence_changed("self_confirmed")[0].finish()


@control("evidence changed (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    return evidence_changed("independent")[0].finish()


@control("evidence change judged by an author", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case, before = evidence_changed("independent")
    case.judge("AP-doc", "E1", before, old_digest(case, "E1"), by="P-author")
    case.judge("AP-claim", "E1", before, old_digest(case, "E1"), by="P-author")
    return case.finish()


@control("evidence change judged at a lower level", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case, before = evidence_changed("independent")
    case.judge("AP-doc", "E1", before, old_digest(case, "E1"), level="self")
    case.judge("AP-claim", "E1", before, old_digest(case, "E1"), level="self")
    return case.finish()


@control("evidence change judged as invalidating", "draft_only", "approval_invalidated", "signature_not_applicable")
def _():
    case, before = evidence_changed("independent")
    case.judge("AP-doc", "E1", before, old_digest(case, "E1"), outcome="invalidates")
    case.judge("AP-claim", "E1", before, old_digest(case, "E1"), outcome="invalidates")
    return case.finish()


@control("judgement about another element does not cover", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case, before = evidence_changed("independent")
    case.judge("AP-doc", "S1", before, old_digest(case, "E1"))
    case.judge("AP-claim", "E1", "0" * 64, old_digest(case, "E1"))
    return case.finish()


@control("document changed (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.set_content("D1", dict(case.el("D1")["content"], note="Added sentence."))
    return case.finish()


@control("document changed (self)", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.set_content("D1", dict(case.el("D1")["content"], note="Added sentence."))
    return case.finish()


@control("claim attribute changed after approval", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "population")
    return case.finish()


@control("new dependency not covered", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.depend("C1", "X1")
    return case.finish()


@control("new dependency outside the claim's old closure hits the document too", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.depend("C1", "U1")
    return case.finish()


@control("withdrawn approval", "draft_only", "approval_withdrawn")
def _():
    case = ready_case("self_confirmed")
    case.revoke("AP-doc", "withdrawn")
    return case.finish()


@control("explicitly revoked approval", "draft_only", "approval_revoked")
def _():
    case = ready_case("self_confirmed")
    case.revoke("AP-doc", "explicit_revocation")
    return case.finish()


@control("revert X -> Y -> X after an explicit revocation", "draft_only", "approval_revoked")
def _():
    case = ready_case("self_confirmed")
    x, dx = dict(case.el("E1")["content"]), old_digest(case, "E1")
    case.set_content("E1", dict(x, value="75.10"))
    case.revoke("AP-doc", "explicit_revocation", at=700)
    case.set_content("E1", x)
    case.el("E1")["lineage"] = [dict(version=1, digest=dx)]
    case.refresh_deps()
    return case.finish()


@control("revert X -> Y -> X after a withdrawal", "draft_only", "approval_withdrawn")
def _():
    case = ready_case("self_confirmed")
    x = dict(case.el("E1")["content"])
    case.set_content("E1", dict(x, value="75.10"))
    case.revoke("AP-doc", "withdrawn", at=700)
    case.set_content("E1", x)
    case.refresh_deps()
    return case.finish()


@control("rules version changed after approval", "draft_only", "approval_rules_version_changed")
def _():
    case = ready_case("self_confirmed")
    case.approval("AP-doc")["rules_version"] = "ref-rules-0"
    return case.finish()


@control("expired approval", "draft_only", "approval_expired")
def _():
    case = Case("self_confirmed")
    case.approve("document", "D1", "AP-doc", expires_at=900)
    return case.finish()


@control("approval in a format below the minimum (self)", "draft_only", "approval_below_min_spec")
def _():
    case = Case("self_confirmed")
    case.approve("document", "D1", "AP-doc", spec=1)
    return case.finish()


@control("signed approval in a format below the minimum", "draft_only", "approval_below_min_spec", "signature_not_applicable")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", spec=1)
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("approval given for another submission version", "draft_only", "approval_target_mismatch", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.approval("AP-doc")["target"]["submission_version"] = "SUB-0"
    case.resign("AP-doc")
    return case.finish()


@control("signature not checked by the verifier", "draft_only", "signature_unverified")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", verification="not_checked")
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("approval record changed after it was signed", "draft_only", "signature_not_applicable")
def _():
    case = Case("self_confirmed")
    case.approve("document", "D1", "AP-doc", signed=True)
    case.approval("AP-doc")["granted_at"] = 501
    return case.finish()


@control("signature made by someone else", "draft_only", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.signature("AP-doc")["signer"] = "P-other"
    return case.finish()


@control("independent approval without a signature", "draft_only", "approval_signature_missing")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", signed=False)
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("independent approval given by an author", "draft_only", "approval_not_independent")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-author")
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("self-level approvals in the independent mode", "draft_only", "approval_level_insufficient")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="self", signed=False)
    case.approve("claim", "CL1", "AP-claim", level="self", signed=False)
    return case.finish()


@control("an attribute that applies is unknown", "draft_only", "missing_information")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["estimand"] = attr("unknown")
    return case.standard_approvals().finish()


@control("missing information is not cleared by approvals of every kind", "draft_only", "missing_information")
def _():
    case = Case("independent")
    case.claim()["attributes"]["estimand"] = attr("unknown")
    case.standard_approvals()
    case.approve("claim", "CL1", "AP-claim-2", level="independent", approver="P-rev", judgment_for=["estimand", "rendering"])
    return case.finish()


@control("two claim types keep the attribute of the other type", "draft_only", "missing_information")
def _():
    case = Case("self_confirmed")
    case.claim()["claim_types"] = ["procedural_report", "descriptive_estimate"]
    case.claim()["attributes"]["estimand"] = attr("unknown")
    return case.standard_approvals().finish()


@control("multiplicity applies once a test is declared", "draft_only", "missing_information")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["inference_mode"] = attr("declared", "hypothesis_test")
    case.claim()["attributes"]["multiplicity"] = attr("unknown")
    return case.standard_approvals().finish()


@control("human judgment required, no claim approval", "draft_only", "human_judgment_required", "approval_missing")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    return case.standard_approvals().finish()


@control("human judgment required, approval does not cover it", "draft_only", "human_judgment_required")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "AP-claim", judgment_for=["estimand"])
    return case.finish()


@control("free-text claim without approval", "draft_only", "human_judgment_required", "approval_missing")
def _():
    case = Case("self_confirmed")
    case.claim().update(rendering=None, claim_types=["procedural_report"], attributes=procedural_attributes(), free_text_class="pointer")
    return case.standard_approvals().finish()


@control("uncommitted draft edit", "draft_only", "uncommitted_draft_edit")
def _():
    case = Case("self_confirmed")
    case.el("E1")["draft_digest"] = digest({"draft": "something else"})
    return case.standard_approvals().finish()


@control("several reasons at once", "draft_only", "approval_withdrawn", "approval_missing", "critical_warning_open", "missing_information")
def _():
    case = Case("independent")
    case.claim()["attributes"]["estimand"] = attr("unknown")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    case.revoke("AP-doc", "withdrawn")
    case.warn("W1", "critical", raised_at=900)
    return case.finish()


def joint_case(k, changes):
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=k)
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    if "E1" in changes:
        case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    if "R1" in changes:
        case.set_content("R1", dict(case.el("R1")["content"], request="Please report the accuracy, thank you."))
    case.refresh_deps()
    return case.finish()


@control("joint approval, one of two members changed, tolerance 2", "draft_only", "approval_impact_pending")
def _():
    return joint_case(2, ("E1",))


@control("joint approval, both members changed, tolerance 2", "draft_only", "approval_impact_pending", "approval_invalidated")
def _():
    return joint_case(2, ("E1", "R1"))


@control("joint approval, one member changed, tolerance 1", "draft_only", "approval_impact_pending")
def _():
    return joint_case(1, ("E1",))


# ======================================================================== blocked
@control("evidence changed, derived claim not regenerated", "blocked", "dependency_stale", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    return case.finish()


@control("approval of another case alongside a valid one", "blocked", "approval_foreign_case")
def _():
    case = ready_case("independent")
    foreign = copy.deepcopy(case.approval("AP-doc"))
    foreign.update(approval_id="AP-foreign", case_id="CASE-B", signature_id=None)
    for row in foreign["bound"]:                           # construction changed with the A-46 fix: bound to its own case's authors
        if row["id"].startswith("authors:"):
            row["id"] = "authors:CASE-B"
    case.inp["approvals"].append(foreign)
    return case.finish()


@control("only an approval of another case", "blocked", "approval_foreign_case", "approval_missing")
def _():
    case = ready_case("self_confirmed")
    case.approval("AP-doc")["case_id"] = "CASE-B"
    return case.finish()


@control("signature rejected by the verifier", "blocked", "signature_not_authentic")
def _():
    case = Case("independent")
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", verification="failed")
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("joint condition violated (independent)", "blocked", "joint_condition_violated")
def _():
    case = Case("independent")
    case.set_content("R1", dict(case.el("R1")["content"], metric="recall"))
    return case.standard_approvals().finish()


@control("joint condition violated (self)", "blocked", "joint_condition_violated")
def _():
    case = Case("self_confirmed")
    case.set_content("R1", dict(case.el("R1")["content"], metric="f1"))        # the request asks for another metric than the evidence
    case.refresh_deps()
    return case.standard_approvals().finish()


@control("declared_in joint condition violated", "blocked", "joint_condition_violated")
def _():
    case = Case("self_confirmed")
    case.set_content("R1", dict(case.el("R1")["content"], allowed_metrics=["recall"]))
    case.inp["joint_conditions"].append(dict(id="J2", members=["E1", "R1"], rule="declared_in",
                                             params=dict(field="metric", list_field="allowed_metrics"),
                                             requires_approval=False, min_changed_members=1))
    return case.standard_approvals().finish()


@control("joint member missing", "blocked", "joint_member_missing")
def _():
    # construction changed with the A-38 fix (expectation unchanged): the approvals bind the approval policy, which includes
    # the joint conditions, so the condition is set up before the approvals are given
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0]["members"] = ["E1", "ZZ"]
    return case.standard_approvals().finish()


@control("unknown joint rule", "blocked", "unsupported_joint_rule")
def _():
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0]["rule"] = "magic"
    return case.standard_approvals().finish()


@control("applicable attribute declared not_applicable", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["estimand"] = attr("not_applicable", basis="the author says so")
    return case.standard_approvals().finish()


@control("attribute declared although it does not apply", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["design"] = attr("declared", "randomized")
    return case.standard_approvals().finish()


@control("declared value outside the closed vocabulary", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["estimand"] = attr("declared", "banana")
    return case.standard_approvals().finish()


@control("literature report resting on own experiment only", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed").literature()
    case.claim()["attributes"]["evidence_basis"] = attr("declared", "own_experiment")     # the conflict this control is about
    return case.standard_approvals().finish()


@control("claim cites an element that does not exist", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed")
    case.claim()["cites"] = ["E1", "S9"]
    return case.standard_approvals().finish()


@control("claim element is not a C element", "blocked", "structural_conflict", "render_mismatch")
def _():
    case = Case("self_confirmed")
    case.claim()["element_id"] = "E1"
    return case.standard_approvals().finish()


@control("structural conflict is not cleared by approvals", "blocked", "structural_conflict")
def _():
    case = Case("independent")
    case.claim()["attributes"]["estimand"] = attr("not_applicable", basis="the author says so")
    case.standard_approvals()
    case.approve("claim", "CL1", "AP-claim-2", level="independent", approver="P-rev", judgment_for=["estimand", "rendering"])
    return case.finish()


@control("causal claim needs rules that are not implemented", "blocked", "unsupported_rule_required")
def _():
    case = Case("self_confirmed")
    case.claim()["claim_types"] = ["causal", "descriptive_estimate"]
    attrs = case.claim()["attributes"]
    attrs.update(comparator=attr("declared", "control"), design=attr("declared", "randomized"),
                 inference_mode=attr("declared", "estimation_only"))
    return case.standard_approvals().finish()


@control("comparison claim needs rules that are not implemented", "blocked", "unsupported_rule_required")
def _():
    case = Case("independent")
    case.claim()["claim_types"] = ["comparison", "descriptive_estimate"]
    case.claim()["attributes"].update(comparator=attr("declared", "baseline"), inference_mode=attr("declared", "estimation_only"))
    return case.standard_approvals().finish()


@control("literature report and causal claim together keep both frames", "blocked", "unsupported_rule_required", "structural_conflict")
def _():
    case = Case("self_confirmed").literature()
    case.claim()["claim_types"] = ["literature_report", "causal"]
    case.claim()["attributes"] = descriptive_attributes()
    case.claim()["attributes"].update(evidence_basis=attr("declared", "both"), inference_mode=attr("declared", "estimation_only"),
                                      comparator=attr("declared", "control"))      # design stays not_applicable: wrong
    return case.standard_approvals().finish()


@control("an unknown rule is required", "blocked", "unknown_rule")
def _():
    case = Case("self_confirmed")
    case.claim()["rules_required"] = ["R99"]
    return case.standard_approvals().finish()


@control("an implemented-looking rule is still not implemented", "blocked", "unsupported_rule_required")
def _():
    case = Case("self_confirmed")
    case.claim()["rules_required"] = ["R7"]
    return case.standard_approvals().finish()


@control("unknown claim type", "blocked", "unsupported_claim_type")
def _():
    case = Case("self_confirmed")
    case.claim()["claim_types"] = ["mystery", "descriptive_estimate"]
    return case.standard_approvals().finish()


@control("rules version not supported", "blocked", "rules_version_unsupported")
def _():
    case = ready_case("self_confirmed")
    case.inp["rules"]["rules_version"] = "ref-rules-9"
    return case.finish()


@control("input schema version not supported", "blocked", "unsupported_schema_version")
def _():
    case = ready_case("self_confirmed")
    case.inp["schema"] = "refeval-input/9"
    return case.finish()


@control("approval format newer than the evaluator", "blocked", "unsupported_spec_version")
def _():
    case = Case("self_confirmed")
    case.approve("document", "D1", "AP-doc", spec=3)
    return case.finish()


@control("unknown template", "blocked", "unsupported_template")
def _():
    return claim_first(lambda c: c["rendering"].update(template_id="poem"))


@control("incomplete template is not accepted", "blocked", "template_incomplete")
def _():
    return claim_first(lambda c: c.update(rendering=dict(template_id="comparison_statement", slots=dict(subject="ours", object="base"), text="x")))


@control("slot outside its closed vocabulary", "blocked", "template_slot_invalid")
def _():
    return claim_first(lambda c: c["rendering"]["slots"].update(metric="bleu"))


@control("slot missing", "blocked", "template_slot_invalid")
def _():
    return claim_first(lambda c: c["rendering"]["slots"].pop("split"))


@control("number with too many places", "blocked", "template_slot_invalid")
def _():
    return claim_first(lambda c: c["rendering"]["slots"].update(value={"decimal": "74.84", "places": 9}))


@control("declared text differs from the rendering", "blocked", "render_mismatch")
def _():
    return claim_first(lambda c: c["rendering"].update(text="The accuracy of ours was 74.9 on the example-set test split."))


@control("claim element text differs from the rendering", "blocked", "render_mismatch")
def _():
    case = Case("self_confirmed")
    case.set_content("C1", dict(text="The accuracy of ours was 99.9 on the example-set test split."))
    case.refresh_deps()
    return case.standard_approvals().finish()


@control("rounding changed the shown number", "blocked", "render_mismatch")
def _():
    case = Case("self_confirmed")
    exact = dict(original_string="74.85", scale="percent", exactness="exact_decimal")
    case.set_content("E1", dict(facts=[base_fact(value="74.85", value_object=exact)]))
    case.refresh_deps()
    case.claim()["rendering"]["slots"]["value"] = {"decimal": "74.85", "places": 1, "display_unit": "percent"}     # half-even gives 74.8 ...
    case.claim()["rendering"]["text"] = "The accuracy of ours was 74.9% on the example-set test split."   # ... not 74.9
    return case.standard_approvals().finish()


@control("declared digest differs from the content", "blocked", "content_digest_mismatch")
def _():
    case = ready_case("self_confirmed")
    case.el("U1")["content_digest"] = "0" * 64
    return case.finish()


@control("dependency on an unknown element", "blocked", "dependency_missing")
def _():
    case = ready_case("self_confirmed")
    case.el("U1")["depends_on"].append(dict(id="ZZ", version=1, digest="0" * 64))
    return case.finish()


@control("dependency cycle", "blocked", "dependency_cycle")
def _():
    case = Case("self_confirmed")
    case.depend("E1", "D1")
    return case.standard_approvals().finish()


@control("lineage disagrees with the current version", "blocked", "lineage_inconsistent")
def _():
    case = ready_case("self_confirmed")
    case.el("U1")["lineage"] = [dict(version=1, digest="1" * 64)]
    return case.finish()


@control("document includes an unknown element", "blocked", "document_reference_invalid")
def _():
    case = ready_case("self_confirmed")
    case.inp["document"]["includes"].append("ZZ")
    return case.finish()


@control("artifact digest differs", "blocked", "artifact_digest_mismatch")
def _():
    # construction changed with the A-25 fix (expectation unchanged): approvals bind the inventory, so it is fixed first
    case = Case("self_confirmed")
    case.set_inventory([dict(name="response.md", element_id="D1", digest="2" * 64)])
    return case.standard_approvals().finish()


@control("document missing from the inventory", "blocked", "artifact_missing_from_inventory")
def _():
    case = Case("self_confirmed")
    case.set_inventory([])
    return case.standard_approvals().finish()


@control("inventory lists an element outside the document", "blocked", "artifact_not_in_document")
def _():
    case = Case("self_confirmed")
    case.set_inventory(case.current_inventory() + [dict(name="notes.txt", element_id="U1", digest=old_digest(case, "U1"))])
    return case.standard_approvals().finish()


# ---- input that is not a judgement-free fact: refused as invalid input
def invalid(name, mutate):
    @control(name, "blocked", "input_invalid")
    def _():
        case = ready_case("self_confirmed")
        data = case.finish()
        mutate(data)
        return data


invalid("a pre-judged ready flag at the top", lambda d: d.update(ready=True))
invalid("a pre-judged flag on an element", lambda d: d["elements"][0].update(verified=True))
invalid("a pre-judged flag on an approval", lambda d: d["approvals"][0].update(valid=True))
invalid("a pre-judged flag on a claim attribute", lambda d: d["claims"][0]["attributes"]["estimand"].update(status="ok"))
invalid("an unknown key", lambda d: d.update(extra=1))
invalid("a missing key", lambda d: d.pop("authors"))
invalid("a float in the content", lambda d: d["elements"][0]["content"].update(value=74.84))
invalid("a float as the evaluation time", lambda d: d.update(evaluation_time=1000.0))
invalid("a boolean where an integer is required", lambda d: d.update(evaluation_time=True))
invalid("a malformed digest", lambda d: d["elements"][0].update(content_digest="XYZ"))
invalid("a duplicate element id", lambda d: d["elements"].append(copy.deepcopy(d["elements"][0])))
invalid("an approval granted in the future", lambda d: d["approvals"][0].update(granted_at=2000))
invalid("a revocation before the grant", lambda d: d["revocation_history"].append(
    dict(record_id="R1", approval_id="AP-doc", kind="withdrawn", by="P-author", at=100)))
invalid("a signature reference that does not exist", lambda d: d["approvals"][0].update(signature_id="SIG-none"))
invalid("a judgement about an unknown approval", lambda d: d["impact_judgements"].append(
    dict(judgement_id="J9", approval_id="AP-none", element_id="E1", from_digest=None, to_digest=None, outcome="no_impact",
         judged_by="P-rev", level="independent", at=700)))
invalid("a warning resolved before it was raised", lambda d: d["warnings"].append(
    dict(warning_id="W9", severity="critical", raised_at=900, resolved_at=800, resolved_by="P-rev")))
invalid("only the schema key is left", lambda d: d.clear() or d.update(schema="refeval-input/2"))


# ======================================================================================================================
# Controls added for the audit findings A-24 .. A-34 (appended after the first 122; those are unchanged).
# ======================================================================================================================
# ---- A-24: an own change of the signed thing cannot be waved through by an impact judgement
@control("document change judged no_impact is not enough (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    before = old_digest(case, "D1")
    case.set_content("D1", dict(case.el("D1")["content"], note="A different document."))
    case.judge("AP-doc", "D1", before, old_digest(case, "D1"))
    return case.finish()


@control("document change judged no_impact is not enough (self)", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    before = old_digest(case, "D1")
    case.set_content("D1", dict(case.el("D1")["content"], note="A different document."))
    case.judge("AP-doc", "D1", before, old_digest(case, "D1"), level="self", by="P-author")
    return case.finish()


@control("claim element change: judgement covers the document but not the claim approval", "draft_only",
         "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    before = old_digest(case, "C1")
    case.set_content("C1", dict(text=VALUE_TEXT, note="edited"))
    case.refresh_deps()
    case.judge("AP-doc", "C1", before, old_digest(case, "C1"))
    case.judge("AP-claim", "C1", before, old_digest(case, "C1"))
    return case.finish()


@control("change of an included element judged no_impact for the document", "ready")
def _():
    case = ready_case("independent")
    before = old_digest(case, "R1")
    case.set_content("R1", dict(case.el("R1")["content"], request="Please report the accuracy, thank you."))
    case.judge("AP-doc", "R1", before, old_digest(case, "R1"))
    return case.finish()


# ---- A-25: the artifact inventory is bound to the document approval
@control("inventory entry renamed after the signature", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    data = ready_case("independent").finish()
    data["artifact_inventory"][0]["name"] = "revision.md"
    return data


@control("inventory gains a correct entry for S1", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    data = ready_case("independent").finish()
    data["artifact_inventory"].append(dict(name="supplement.txt", element_id="S1", digest=old_digest(ready_case("independent"), "S1")))
    return data


@control("inventory entry points to another element with a correct digest", "draft_only", "approval_impact_pending")
def _():
    case = Case("self_confirmed")
    case.set_inventory(case.current_inventory() + [dict(name="evidence.json", element_id="E1", digest=old_digest(case, "E1"))])
    case.standard_approvals()
    data = case.finish()
    data["artifact_inventory"][1]["element_id"] = "S1"
    data["artifact_inventory"][1]["digest"] = old_digest(case, "S1")
    return data


@control("the same inventory in another order", "ready")
def _():
    case = Case("independent")
    case.set_inventory(case.current_inventory() + [dict(name="evidence.json", element_id="E1", digest=old_digest(case, "E1"))])
    case.standard_approvals()
    data = case.finish()
    data["artifact_inventory"].reverse()
    return data


# ---- A-26: a recorded invalidation is final for that approval id
def invalidated_then_reverted():
    case = ready_case("independent")
    x, dx = dict(case.el("E1")["content"]), old_digest(case, "E1")
    case.set_content("E1", dict(x, value="61.0"))
    dy = old_digest(case, "E1")
    case.refresh_deps()
    case.judge("AP-doc", "E1", dx, dy, outcome="invalidates")
    case.judge("AP-claim", "E1", dx, dy, outcome="invalidates")
    case.set_content("E1", x)
    case.el("E1")["lineage"] = [dict(version=1, digest=dx), dict(version=2, digest=dy)]
    case.refresh_deps()
    return case


@control("invalidated, then the content goes back", "draft_only", "approval_invalidated")
def _():
    return invalidated_then_reverted().finish()


@control("invalidated approval replaced by approvals with new ids", "ready")
def _():
    case = invalidated_then_reverted()
    case.approve("document", "D1", "AP-doc-2", level="independent", approver="P-rev", granted_at=800)
    case.approve("claim", "CL1", "AP-claim-2", level="independent", approver="P-rev", granted_at=800)
    return case.finish()


@control("an invalidating judgement is final even without a present change", "draft_only", "approval_invalidated")
def _():
    case = ready_case("self_confirmed")
    case.judge("AP-doc", "U1", "a" * 64, "b" * 64, outcome="invalidates", by="P-author", level="self")
    return case.finish()


@control("a no_impact judgement about something else is harmless", "ready")
def _():
    case = ready_case("self_confirmed")
    case.judge("AP-doc", "U1", "a" * 64, "b" * 64, by="P-author", level="self")
    return case.finish()


@control("undecided change that is reverted is not an invalidation", "ready")
def _():
    case = ready_case("independent")
    x = dict(case.el("E1")["content"])
    case.set_content("E1", dict(x, value="61.0"))
    case.set_content("E1", x)
    case.refresh_deps()
    return case.finish()


# ---- A-27: every claim of the document, with its citations and their dependencies, is part of the document's evaluation
def cited_e2(mode="self_confirmed"):
    case = Case(mode)
    case.add("E2", "E", dict(facts=[base_fact("F2", run_id="RUN-2", seed=2)]))      # another run, the same value
    case.claim()["cites"].append("E2")
    return case


@control("a cited element, unchanged", "ready")
def _():
    return cited_e2().standard_approvals().finish()


@control("a cited element changed after the document approval", "draft_only", "approval_impact_pending")
def _():
    case = cited_e2().standard_approvals()
    case.set_content("E2", dict(case.el("E2")["content"], value="61.00"))
    return case.finish()


@control("a cited element changed (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = cited_e2("independent").standard_approvals()
    case.set_content("E2", dict(case.el("E2")["content"], value="61.00"))
    return case.finish()


@control("a dependency of a cited element changed", "draft_only", "approval_impact_pending")
def _():
    case = cited_e2()
    case.depend("E2", "U1")
    case.standard_approvals()
    case.set_content("U1", dict(note="changed"))
    case.refresh_deps()
    return case.finish()


@control("C element present, no claim record", "blocked", "structural_conflict")
def _():
    case = Case("independent")
    case.inp["claims"] = []
    case.set_content("D1", dict(text="", claim_spans=[]))                 # nothing is said that no claim stands behind
    case.refresh_deps()
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    return case.finish()


@control("two claim records for one C element", "blocked", "structural_conflict")
def _():
    case = Case("self_confirmed")
    second = copy.deepcopy(case.claim())
    second["claim_id"] = "CL2"
    case.inp["claims"].append(second)
    both = VALUE_TEXT + " " + VALUE_TEXT
    n = len(VALUE_TEXT)
    case.set_content("D1", dict(text=both, claim_spans=[span("CL1", both, 0, n), span("CL2", both, n + 1, 2 * n + 1)]))
    case.refresh_deps()
    return case.standard_approvals().finish()


@control("relations changed between the same reachable ids", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.depend("D1", "E1")                       # E1 was already reachable through C1
    return case.finish()


@control("the same change of relations, judged", "ready")
def _():
    case = ready_case("self_confirmed")
    case.depend("D1", "E1")
    edge, edge_digest_ = case.edge("D1", "E1")
    case.judge("AP-doc", edge, None, edge_digest_, by="P-author", level="self")
    return case.finish()


# ---- A-28: versions of dependencies
@control("dependency on a version that does not exist", "blocked", "dependency_version_unknown")
def _():
    case = ready_case("independent")
    case.el("C1")["depends_on"][0]["version"] = 999
    return case.finish()


@control("dependency recorded against a past version", "blocked", "dependency_stale", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    d0 = old_digest(case, "E1")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.el("E1")["lineage"] = [dict(version=1, digest=d0)]
    return case.finish()


@control("dependency digest contradicts the lineage of its version", "blocked", "lineage_inconsistent", "dependency_stale")
def _():
    case = Case("self_confirmed")
    d0 = old_digest(case, "E1")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.el("E1")["lineage"] = [dict(version=1, digest=d0)]
    next(d for d in case.el("C1")["depends_on"] if d["id"] == "E1")["digest"] = "3" * 64
    return case.standard_approvals().finish()


@control("dependency recorded against a past version whose content is current again", "ready")
def _():
    case = ready_case("self_confirmed")
    x, dx = dict(case.el("E1")["content"]), old_digest(case, "E1")
    case.set_content("E1", dict(x, value="75.10"))
    dy = old_digest(case, "E1")
    case.set_content("E1", x)
    case.el("E1")["lineage"] = [dict(version=1, digest=dx), dict(version=2, digest=dy)]      # C1 still says version 1
    return case.finish()


@control("approval bound to a version that does not exist", "draft_only", "approval_invalidated")
def _():
    case = ready_case("self_confirmed")
    next(b for b in case.approval("AP-doc")["bound"] if b["id"] == "E1")["version"] = 999
    return case.finish()


# ---- A-29: the joint condition itself is bound to its approval
def joint_approved(k=1):
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=k)
    return case


@control("threshold rewritten after the joint approval", "draft_only", "approval_impact_pending")
def _():
    case = joint_approved(1)
    case.approve("joint", "J1", "AP-joint")
    case.set_content("R1", dict(case.el("R1")["content"], request="Please report the accuracy, thank you."))
    case.refresh_deps()
    case.approve("document", "D1", "AP-doc")
    case.inp["joint_conditions"][0]["min_changed_members"] = 2
    return case.finish()


@control("parameters rewritten after the joint approval", "draft_only", "approval_impact_pending")
def _():
    case = joint_approved(1)
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    case.inp["joint_conditions"][0]["params"] = dict(field="dataset", resolvers=dict(E1="F1"))
    return case.finish()


@control("members reordered after the joint approval", "draft_only", "approval_impact_pending")
def _():
    case = joint_approved(1)
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    case.inp["joint_conditions"][0]["members"] = ["R1", "E1"]
    return case.finish()


@control("joint approval given under another rules version", "draft_only", "approval_rules_version_changed")
def _():
    case = joint_approved(1)
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    case.approval("AP-joint")["rules_version"] = "ref-rules-0"
    return case.finish()


@control("tolerated single-member change, document approved afterwards", "ready")
def _():
    case = joint_approved(2)
    case.approve("joint", "J1", "AP-joint")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.refresh_deps()
    case.approve("document", "D1", "AP-doc")
    return case.finish()


@control("two members changed beyond the tolerance", "draft_only", "approval_invalidated")
def _():
    case = joint_approved(2)
    case.approve("joint", "J1", "AP-joint")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.set_content("R1", dict(case.el("R1")["content"], request="Please report the accuracy, thank you."))
    case.refresh_deps()
    case.approve("document", "D1", "AP-doc")
    return case.finish()


def joint_value(mutate, k=1):
    def make():
        case = joint_approved(k)
        mutate(case.inp["joint_conditions"][0])
        return case.standard_approvals().finish()
    return make


invalid("a threshold of 99 for two members", lambda d: d["joint_conditions"][0].update(min_changed_members=99))
invalid("a threshold above the number of members", lambda d: d["joint_conditions"][0].update(min_changed_members=3))
invalid("a duplicated member", lambda d: d["joint_conditions"][0].update(members=["E1", "E1"]))


# ---- A-30: independence needs the author list, and identifiers are exact
invalid("no author information at all", lambda d: d.update(authors=[]))
invalid("an author id with a trailing newline", lambda d: d.update(authors=["P-author\n"]))
invalid("an approver id with a trailing newline", lambda d: d["approvals"][0].update(approver="P-author\n"))
invalid("a digest with a trailing newline", lambda d: d["elements"][0].update(content_digest=d["elements"][0]["content_digest"][:-1] + "\n"))
invalid("a judge id with a trailing newline", lambda d: d["impact_judgements"].append(
    dict(judgement_id="J9", approval_id="AP-doc", element_id="E1", from_digest=None, to_digest=None, outcome="no_impact",
         judged_by="P-rev\n", level="independent", at=700)))
invalid("a bound id with a trailing newline", lambda d: d["approvals"][0]["bound"][0].update(id=d["approvals"][0]["bound"][0]["id"] + "\n"))


@control("an author whose id differs only in case gives an independent approval", "draft_only", "approval_not_independent")
def _():
    case = Case("independent")
    case.inp["authors"] = ["P-Author"]
    case.approve("document", "D1", "AP-doc", level="independent", approver="P-author")
    case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
    return case.finish()


@control("an author (case differs) judges the impact of a change", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case, before = evidence_changed("independent")
    case.inp["authors"] = ["P-Author"]
    case.judge("AP-doc", "E1", before, old_digest(case, "E1"), by="P-author")
    case.judge("AP-claim", "E1", before, old_digest(case, "E1"), by="P-author")
    return case.finish()


@control("entity slot with a trailing newline", "blocked", "template_slot_invalid")
def _():
    return claim_first(lambda c: c["rendering"]["slots"].update(entity="ours\n"))


@control("an independent approval by someone who is not an author", "ready")
def _():
    case = Case("independent")
    case.inp["authors"] = ["P-author", "P-second-author"]
    return case.standard_approvals().finish()


# ---- A-31: a repeated id is an invalid input, never a silent overwrite
def with_wrong_first(d):
    d["approvals"][0]["bound"].insert(0, dict(id="E1", version=1, digest="0" * 64))


invalid("a repeated bound id, wrong row first", with_wrong_first)
invalid("a repeated bound id, wrong row last", lambda d: d["approvals"][0]["bound"].append(dict(id="E1", version=1, digest="0" * 64)))
invalid("a repeated include", lambda d: d["document"]["includes"].append("E1"))
invalid("a repeated dependency", lambda d: d["elements"][-2]["depends_on"].append(dict(d["elements"][-2]["depends_on"][0])))
invalid("a repeated citation", lambda d: d["claims"][0]["cites"].append("E1"))
invalid("a repeated author", lambda d: d["authors"].append("P-author"))
invalid("a repeated claim type", lambda d: d["claims"][0]["claim_types"].append("descriptive_estimate"))
invalid("a repeated judged attribute", lambda d: d["approvals"][0].update(judgment_for=["population", "population"]))


# ---- A-32: sound approvals of a claim add up; none hides another
def judged_population(*approvals):
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.approve("document", "D1", "AP-doc")
    for aid, covers in approvals:
        case.approve("claim", "CL1", aid, **({"judgment_for": covers} if covers else {}))
    return case


@control("covering approval and an incomplete one (Z before A)", "ready")
def _():
    return judged_population(("Z", ["population"]), ("A", None)).finish()


@control("covering approval and an incomplete one (A before Z)", "ready")
def _():
    return judged_population(("A", ["population"]), ("Z", None)).finish()


@control("only incomplete approvals of the claim", "draft_only", "human_judgment_required")
def _():
    return judged_population(("A", None), ("Z", None)).finish()


@control("two approvals, each covering one of two needed judgements", "ready")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.claim()["attributes"]["estimand"] = attr("declared", "proportion", needs_judgment=True)
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "X", judgment_for=["population"])
    case.approve("claim", "CL1", "Y", judgment_for=["estimand"])
    return case.finish()


@control("two judgements needed, only one covered", "draft_only", "human_judgment_required")
def _():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.claim()["attributes"]["estimand"] = attr("declared", "proportion", needs_judgment=True)
    case.approve("document", "D1", "AP-doc")
    case.approve("claim", "CL1", "X", judgment_for=["population"])
    return case.finish()


@control("the covering approval is withdrawn", "draft_only", "human_judgment_required")
def _():
    case = judged_population(("Z", ["population"]), ("A", None))
    case.revoke("Z", "withdrawn")
    return case.finish()


# ---- A-33: JSON types are kept apart in joint conditions
def group_case(a, b, field="group"):
    def make():
        case = Case("self_confirmed")
        case.set_content("E1", dict(case.el("E1")["content"], **{field: a}))
        case.set_content("R1", dict(case.el("R1")["content"], **{field: b}))
        case.refresh_deps()
        case.inp["joint_conditions"][0]["params"] = dict(field=field)
        return case.standard_approvals().finish()
    return make


for label, a, b, state, codes in (
        ("true and 1", True, 1, "blocked", ("joint_condition_violated",)),
        ("false and 0", False, 0, "blocked", ("joint_condition_violated",)),
        ("true and true", True, True, "ready", ()),
        ("1 and 1", 1, 1, "ready", ()),
        ("null and a string", None, "x", "blocked", ("joint_condition_violated",)),
        ("lists with true and 1 inside", [1, True], [1, 1], "blocked", ("joint_condition_violated",)),
        ("equal nested lists", [1, [True, {"k": None}]], [1, [True, {"k": None}]], "ready", ()),
        ("objects differing by a boolean", {"a": True}, {"a": 1}, "blocked", ("joint_condition_violated",)),
        ("equal objects in another key order", {"a": 1, "b": 2}, {"b": 2, "a": 1}, "ready", ())):
    control(f"joint equal_field: {label}", state, *codes)(group_case(a, b))


def declared_in_case(value, allowed):
    def make():
        case = Case("self_confirmed")
        case.set_content("E1", dict(case.el("E1")["content"], v=value))
        case.set_content("R1", dict(case.el("R1")["content"], allowed=allowed))
        case.refresh_deps()
        case.inp["joint_conditions"][0].update(rule="declared_in", params=dict(field="v", list_field="allowed"))
        return case.standard_approvals().finish()
    return make


for label, value, allowed, state, codes in (
        ("true in [1]", True, [1], "blocked", ("joint_condition_violated",)),
        ("1 in [true]", 1, [True], "blocked", ("joint_condition_violated",)),
        ("true in [0, true]", True, [0, True], "ready", ()),
        ("a list inside a list", [1, 2], [[1, 2], [3]], "ready", ()),
        ("a list with true against [1, 2]", [True, 2], [[1, 2]], "blocked", ("joint_condition_violated",))):
    control(f"joint declared_in: {label}", state, *codes)(declared_in_case(value, allowed))


# ---- A-34: machine keys that name a judgement are refused at any depth; free text is not a key
invalid("judgement keys inside an element's content", lambda d: d["elements"][4].update(content={"verified": True, "ready": True}))
invalid("a judgement key nested deep in a content", lambda d: d["elements"][4].update(content={"a": [{"b": {"valid": 1}}]}))
invalid("a judgement key among the slots", lambda d: d["claims"][0]["rendering"]["slots"].update(status="ok"))
invalid("a judgement key among the joint parameters", lambda d: d["joint_conditions"][0]["params"].update(approved=True))


@control("the words ready and verified inside free text are only text", "ready")
def _():
    case = Case("self_confirmed")
    case.set_content("U1", dict(note="ready, verified and approved elsewhere; status ok"))
    case.set_content("X1", dict(scope="verified_by is another key", verified_by="P-rev"))
    case.refresh_deps()
    return case.standard_approvals().finish()


# ======================================================================================================================
# Controls added for the second audit round, findings A-36 .. A-42 (appended after the first 200; those are unchanged).
# ======================================================================================================================
# ---- A-36: which pseudo ids an approval may carry is decided per kind and subject
def bound_row(item_id, version=1, digest="0" * 64):
    return dict(id=item_id, version=version, digest=digest)


def with_bound(row, approval=0):
    def mutate(d):
        d["approvals"][approval]["bound"].append(row)
    return mutate


invalid("an unknown pseudo kind in a bound list", with_bound(bound_row("graph:X9")))
invalid("a claim record bound by an element approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-e", kind="element", subject="E1", bound=[bound_row("claim:CL1")], signature_id=None)))
invalid("another claim's record bound by a claim approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-c", kind="claim", subject="CL1", bound=[bound_row("claim:CL2")], signature_id=None)))
invalid("the inventory bound by a claim approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-c", kind="claim", subject="CL1", bound=[bound_row("inventory:D1")], signature_id=None)))
invalid("the policy bound by a claim approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-c", kind="claim", subject="CL1", bound=[bound_row("policy:D1")], signature_id=None)))
invalid("the inventory of another document bound", with_bound(bound_row("inventory:X9")))
invalid("a joint definition bound by a document approval", with_bound(bound_row("joint:J1")))
invalid("an edge bound by a joint approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-j", kind="joint", subject="J1", bound=[bound_row("edge:C1>E1")], signature_id=None)))
invalid("another joint definition bound by a joint approval", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-j", kind="joint", subject="J1", bound=[bound_row("joint:J2")], signature_id=None)))
invalid("a pseudo id with version 999 (inventory)", lambda d: next(b for b in d["approvals"][0]["bound"] if b["id"] == "inventory:D1").update(version=999))
invalid("a pseudo id with version 2 (policy)", lambda d: next(b for b in d["approvals"][0]["bound"] if b["id"] == "policy:D1").update(version=2))
invalid("a pseudo id with version 0 is below the minimum", lambda d: next(b for b in d["approvals"][0]["bound"] if b["id"] == "claim:CL1").update(version=0))
invalid("an edge with a pseudo version of 999", lambda d: next(b for b in d["approvals"][0]["bound"] if b["id"].startswith("edge:")).update(version=999))
invalid("a judgement about an unknown pseudo item", lambda d: d["impact_judgements"].append(
    dict(judgement_id="J9", approval_id="AP-doc", element_id="graph:X9", from_digest="0" * 64, to_digest=None, outcome="no_impact",
         judged_by="P-author", level="self", at=700)))
invalid("a judgement about a pseudo item of another kind of approval", lambda d: d["impact_judgements"].append(
    dict(judgement_id="J9", approval_id="AP-doc", element_id="joint:J1", from_digest=None, to_digest="1" * 64, outcome="no_impact",
         judged_by="P-author", level="self", at=700)))


@control("a removed element and a removed claim are legitimate history in a document approval", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.approval("AP-doc")["bound"] += [bound_row("claim:OLD", digest="1" * 64), bound_row("Z9", version=3, digest="2" * 64)]
    return case.finish()


# ---- A-37: a judgement about a new element does not excuse another change of the relations
def independent_with_u1():
    case = ready_case("independent")
    case.depend("D1", "U1")
    case.judge("AP-doc", "U1", None, old_digest(case, "U1"))
    return case


@control("a new edge between elements that were there all along (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.depend("D1", "R1")
    return case.finish()


@control("a new dependency on a new element, judged for that element", "ready")
def _():
    return independent_with_u1().finish()


@control("... and a second new edge between old elements, not judged", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = independent_with_u1()
    case.depend("D1", "R1")
    return case.finish()


@control("... and the second edge judged as well", "ready")
def _():
    case = independent_with_u1()
    case.depend("D1", "R1")
    edge, digest_ = case.edge("D1", "R1")
    case.judge("AP-doc", edge, None, digest_)
    return case.finish()


@control("... and an old edge removed, not judged", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = independent_with_u1()
    case.el("D1")["depends_on"] = [d for d in case.el("D1")["depends_on"] if d["id"] != "C1"]
    return case.finish()


@control("... and the removed edge judged", "ready")
def _():
    case = independent_with_u1()
    edge, digest_ = case.edge("D1", "C1")
    case.el("D1")["depends_on"] = [d for d in case.el("D1")["depends_on"] if d["id"] != "C1"]
    case.judge("AP-doc", edge, digest_, None)
    return case.finish()


@control("the old edge removed first, then the new dependency added (operation order)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.el("D1")["depends_on"] = [d for d in case.el("D1")["depends_on"] if d["id"] != "C1"]
    case.depend("D1", "U1")
    case.judge("AP-doc", "U1", None, old_digest(case, "U1"))
    return case.finish()


@control("an edge added and removed again leaves nothing to judge", "ready")
def _():
    case = ready_case("independent")
    case.depend("D1", "R1")
    case.el("D1")["depends_on"] = [d for d in case.el("D1")["depends_on"] if d["id"] != "R1"]
    return case.finish()


@control("an edge touching a new element that is not judged", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.depend("D1", "U1")
    return case.finish()


@control("an edge between old elements inside the claim's closure (independent)", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.depend("E1", "S1")
    return case.finish()


@control("an included element dropped from the document, judged", "ready")
def _():
    case = ready_case("self_confirmed")
    case.inp["document"]["includes"].remove("X1")
    case.judge("AP-doc", "X1", old_digest(case, "X1"), None, by="P-author", level="self")
    return case.finish()


@control("an included element dropped from the document, not judged", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.inp["document"]["includes"].remove("X1")
    return case.finish()


# ---- A-38: what is required is part of what the document approval approved
def joint_required(mode="independent"):
    case = Case(mode)
    case.inp["joint_conditions"][0]["requires_approval"] = True
    if mode == "independent":
        case.approve("joint", "J1", "AP-joint", level="independent", approver="P-rev")
    else:
        case.approve("joint", "J1", "AP-joint")
    case.standard_approvals()
    return case


@control("a required joint approval is present (independent)", "ready")
def _():
    return joint_required().finish()


@control("the required joint approval is withdrawn", "draft_only", "approval_withdrawn")
def _():
    case = joint_required()
    case.revoke("AP-joint", "withdrawn")
    return case.finish()


@control("... and the requirement is switched off", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = joint_required()
    case.revoke("AP-joint", "withdrawn")
    case.inp["joint_conditions"][0]["requires_approval"] = False
    return case.finish()


@control("... and the joint condition is deleted altogether", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = joint_required()
    case.revoke("AP-joint", "withdrawn")
    case.inp["joint_conditions"] = []
    return case.finish()


@control("a required element approval is withdrawn and the requirement removed", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = Case("independent")
    case.el("E1")["requires_approval"] = True
    case.standard_approvals()
    case.approve("element", "E1", "AP-e1", level="independent", approver="P-rev")
    case.revoke("AP-e1", "withdrawn")
    case.el("E1")["requires_approval"] = False
    return case.finish()


@control("the requirement removed and the document approved anew", "ready")
def _():
    case = joint_required()
    case.revoke("AP-joint", "withdrawn")
    case.inp["joint_conditions"][0]["requires_approval"] = False
    case.approve("document", "D1", "AP-doc-2", level="independent", approver="P-rev", granted_at=800)
    return case.finish()


@control("a requirement added after the document approval (self)", "draft_only", "approval_impact_pending", "approval_missing")
def _():
    case = ready_case("self_confirmed")
    case.inp["joint_conditions"][0]["requires_approval"] = True
    return case.finish()


@control("a requirement added after the document approval (independent)", "draft_only",
         "approval_impact_pending", "approval_missing", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.el("E1")["requires_approval"] = True
    return case.finish()


@control("the operating mode relaxed after the document approval", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.inp["mode"] = "self_confirmed"
    return case.finish()


@control("a joint condition weakened after the document approval", "draft_only", "approval_impact_pending")
def _():
    case = ready_case("self_confirmed")
    case.inp["joint_conditions"][0]["params"] = dict(field="dataset", resolvers=dict(E1="F1"))
    return case.finish()


@control("a policy change judged no_impact is not enough", "draft_only", "approval_impact_pending")
def _():
    case = Case("self_confirmed")
    case.inp["joint_conditions"][0]["requires_approval"] = True
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    before = next(b["digest"] for b in case.bound_for("document", "D1") if b["id"] == "policy:D1")
    case.inp["joint_conditions"][0]["requires_approval"] = False
    after = next(b["digest"] for b in case.bound_for("document", "D1") if b["id"] == "policy:D1")
    case.judge("AP-doc", "policy:D1", before, after, level="self", by="P-author")
    return case.finish()


# ---- A-39: one id and one version never have two contents
@control("a content changed without a new version, judged no_impact", "blocked",
         "version_content_conflict", "approval_invalidated", "signature_not_applicable")
def _():
    case = ready_case("independent")
    before = old_digest(case, "E1")
    case.el("E1")["content"] = dict(case.el("E1")["content"], note="change")
    case.el("E1")["content_digest"] = old_digest(case, "E1")
    case.refresh_deps()
    case.judge("AP-doc", "E1", before, old_digest(case, "E1"))
    case.judge("AP-claim", "E1", before, old_digest(case, "E1"))
    return case.finish()


@control("a dependency records another content for the current version", "blocked", "version_content_conflict")
def _():
    case = Case("self_confirmed")
    case.el("E1")["content"] = dict(case.el("E1")["content"], note="change")
    case.el("E1")["content_digest"] = old_digest(case, "E1")
    return case.standard_approvals().finish()


@control("a normal version increase", "draft_only", "approval_impact_pending")
def _():
    return evidence_changed("self_confirmed")[0].finish()


# ---- A-40: a joint approval must be bound to every member of the definition it approved
@control("joint approval without the E1 row, signed consistently", "draft_only", "approval_invalidated", "signature_not_applicable")
def _():
    case = Case("independent")
    case.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2)
    case.approve("joint", "J1", "AP-joint", level="independent", approver="P-rev")
    case.approval("AP-joint")["bound"] = [b for b in case.approval("AP-joint")["bound"] if b["id"] != "E1"]
    case.resign("AP-joint")
    return case.standard_approvals().finish()


@control("joint approval without the R1 row (self)", "draft_only", "approval_invalidated")
def _():
    case = joint_approved(1)
    case.approve("joint", "J1", "AP-joint")
    case.approval("AP-joint")["bound"] = [b for b in case.approval("AP-joint")["bound"] if b["id"] != "R1"]
    return case.standard_approvals().finish()


@control("a member added to the definition after the joint approval", "draft_only", "approval_impact_pending")
def _():
    case = joint_approved(1)
    case.add("E3", "E", dict(facts=[base_fact("F3", entity="third", run_id="RUN-3")]))     # a third member with the same metric
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    case.inp["joint_conditions"][0]["members"] = ["E1", "R1", "E3"]
    case.inp["joint_conditions"][0]["params"]["resolvers"]["E3"] = "F3"
    return case.finish()


# ---- A-41: a recorded combined-change invalidation is final; an unrecorded one is only a state
def combined_change(record=False, restore=False):
    case = joint_approved(2)
    case.approve("joint", "J1", "AP-joint")
    for eid in ("E1", "R1"):
        case.set_content(eid, dict(case.el(eid)["content"], note="new"))
    case.refresh_deps()
    case.approve("document", "D1", "doc1", granted_at=800)
    if record:
        case.revoke("AP-joint", "invalidated_by_combined_change", at=850)
    if restore:
        case.set_content("R1", {k: v for k, v in case.el("R1")["content"].items() if k != "note"})
        case.refresh_deps()
        case.approve("document", "D1", "doc2", granted_at=900)
    return case


@control("both members changed: the joint approval is invalidated", "draft_only", "approval_invalidated")
def _():
    return combined_change().finish()


@control("combined-change invalidation recorded, one member restored", "draft_only", "approval_invalidated")
def _():
    return combined_change(record=True, restore=True).finish()


@control("combined-change invalidation recorded, then re-approved under a new id", "ready")
def _():
    case = combined_change(record=True, restore=True)
    case.approve("joint", "J1", "AP-joint-2", granted_at=950)
    return case.finish()


@control("a recorded combined-change invalidation is final even if nothing changed", "draft_only", "approval_invalidated")
def _():
    case = joint_approved(2)
    case.standard_approvals()
    case.approve("joint", "J1", "AP-joint")
    case.revoke("AP-joint", "invalidated_by_combined_change")
    return case.finish()


invalid("a combined-change record on a document approval", lambda d: d["revocation_history"].append(
    dict(record_id="REV1", approval_id="AP-doc", kind="invalidated_by_combined_change", by="P-author", at=700)))


# ======================================================================================================================
# Controls added for the third audit round, findings A-44 .. A-47 (appended after the first 250; those are unchanged).
# ======================================================================================================================
from refeval.canon import authors_digest   # noqa: E402


# ---- A-44: which claims need an approval, and which human judgements, is part of the approval policy
def judged_claim():
    case = Case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    case.standard_approvals()
    case.approve("claim", "CL1", "Z", judgment_for=["population"])
    return case


def drop_need(variant, case, judge_claim=True, judge_policy=False):
    """Remove the need for the judgement in one of three ways and judge the change of the claim record as no_impact."""
    claim_before, policy_before = digest(case.claim()), next(b["digest"] for b in case.bound_for("document", "D1") if b["id"] == "policy:D1")
    if variant == "flag_false":
        case.claim()["attributes"]["population"]["needs_judgment"] = False
    elif variant == "key_removed":
        del case.claim()["attributes"]["population"]["needs_judgment"]
    else:                                                     # a free-text claim becomes a template claim
        case.claim()["rendering"] = dict(template_id="value_statement", slots=copy.deepcopy(SLOTS), text=VALUE_TEXT)
    if judge_claim:
        case.judge("AP-doc", "claim:CL1", claim_before, digest(case.claim()), level="self", by="P-author")
    if judge_policy:
        policy_after = next(b["digest"] for b in case.bound_for("document", "D1") if b["id"] == "policy:D1")
        case.judge("AP-doc", "policy:D1", policy_before, policy_after, level="self", by="P-author")


def free_text_claim():
    case = Case("self_confirmed")
    case.claim()["rendering"] = None
    case.standard_approvals()
    case.approve("claim", "CL1", "Z", judgment_for=["rendering"])
    return case


@control("a claim with its judgement provided by an individual approval", "ready")
def _():
    return judged_claim().finish()


@control("... the individual approval is withdrawn", "draft_only", "approval_withdrawn", "human_judgment_required")
def _():
    case = judged_claim()
    case.revoke("Z", "withdrawn")
    return case.finish()


for variant in ("flag_false", "key_removed"):
    @control(f"... and the need is dropped ({variant}), the claim record judged no_impact", "draft_only", "approval_impact_pending")
    def _(variant=variant):
        case = judged_claim()
        case.revoke("Z", "withdrawn")
        drop_need(variant, case)
        return case.finish()


@control("... and a free-text claim turned into a template claim, judged no_impact", "draft_only", "approval_impact_pending")
def _():
    case = free_text_claim()
    case.revoke("Z", "withdrawn")
    drop_need("template", case)
    return case.finish()


@control("... and the policy change judged no_impact as well", "draft_only", "approval_impact_pending")
def _():
    case = judged_claim()
    case.revoke("Z", "withdrawn")
    drop_need("flag_false", case, judge_policy=True)
    return case.finish()


@control("the need dropped while the individual approval stands", "draft_only", "approval_impact_pending")
def _():
    case = judged_claim()
    drop_need("flag_false", case)
    return case.finish()


@control("the need dropped and the document approved anew", "ready")
def _():
    case = judged_claim()
    case.revoke("Z", "withdrawn")
    drop_need("flag_false", case, judge_claim=False)
    case.approve("document", "D1", "AP-doc-2", granted_at=800)
    return case.finish()


@control("a need for a judgement added after the document approval", "draft_only",
         "approval_impact_pending", "approval_missing", "human_judgment_required")
def _():
    case = ready_case("self_confirmed")
    case.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    return case.finish()


@control("the needed judgement moved to another attribute", "draft_only", "approval_impact_pending", "human_judgment_required")
def _():
    case = judged_claim()
    case.claim()["attributes"]["population"] = attr("declared", "sample")
    case.claim()["attributes"]["estimand"] = attr("declared", "proportion", needs_judgment=True)
    return case.finish()


# ---- A-45: the minimum accepted format is part of the policy, and a trusted floor cannot be lowered
def format_case():
    case = Case("independent")
    case.approve("document", "D1", "Doc", level="independent", approver="P-rev", spec=2)
    case.approve("claim", "CL1", "Old", level="independent", approver="P-rev", spec=1)
    return case


@control("an approval in an older format is refused at the minimum 2", "draft_only", "approval_below_min_spec", "signature_not_applicable")
def _():
    return format_case().finish()


@control("the minimum lowered below the trusted minimum", "blocked", "min_spec_below_trusted", "approval_impact_pending", "signature_not_applicable")
def _():
    case = format_case()
    case.inp["rules"]["min_spec_version"] = 1
    return case.finish()


@control("the minimum and the trusted minimum both lowered: the document approval is stale", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = format_case()
    case.inp["rules"].update(min_spec_version=1, trusted_min_spec_version=1)
    return case.finish()


@control("... and the change of the policy judged no_impact", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = format_case()
    before = next(b["digest"] for b in case.bound_for("document", "D1", "independent") if b["id"] == "policy:D1")
    case.inp["rules"].update(min_spec_version=1, trusted_min_spec_version=1)
    after = next(b["digest"] for b in case.bound_for("document", "D1", "independent") if b["id"] == "policy:D1")
    case.judge("Doc", "policy:D1", before, after)
    return case.finish()


@control("the minimum raised with its trusted minimum, approvals renewed", "ready")
def _():
    case = Case("independent")
    case.inp["rules"].update(min_spec_version=2, trusted_min_spec_version=2)
    return case.standard_approvals().finish()


invalid("no trusted minimum format given", lambda d: d["rules"].pop("trusted_min_spec_version"))
invalid("a trusted minimum format of zero", lambda d: d["rules"].update(trusted_min_spec_version=0))


# ---- A-46: an independent approval is given against the author set it was judged with
def authored_by(*authors, approver="P-rev"):
    case = Case("independent")
    case.inp["authors"] = list(authors)
    case.approve("document", "D1", "AP-doc", level="independent", approver=approver)
    case.approve("claim", "CL1", "AP-claim", level="independent", approver=approver)
    return case


@control("the reviewer is an author", "draft_only", "approval_not_independent")
def _():
    return authored_by("P-author", "P-rev").finish()


@control("... and the reviewer is removed from the author list afterwards", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = authored_by("P-author", "P-rev")
    case.inp["authors"] = ["P-author"]
    return case.finish()


@control("... removed from the author list, the removal judged no_impact", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = authored_by("P-author", "P-rev")
    before = authors_digest(case.inp["authors"])
    case.inp["authors"] = ["P-author"]
    for aid in ("AP-doc", "AP-claim"):
        case.judge(aid, "authors:CASE-A", before, authors_digest(case.inp["authors"]), by="P-other")
    return case.finish()


@control("... removed from the author list, a new independent reviewer approves", "ready")
def _():
    case = authored_by("P-author", "P-rev")
    case.inp["authors"] = ["P-author"]
    case.approve("document", "D1", "AP-doc-2", level="independent", approver="P-new", granted_at=800)
    case.approve("claim", "CL1", "AP-claim-2", level="independent", approver="P-new", granted_at=800)
    return case.finish()


@control("... removed from the author list, the same person approves anew", "ready")
def _():
    case = authored_by("P-author", "P-rev")
    case.inp["authors"] = ["P-author"]
    case.approve("document", "D1", "AP-doc-2", level="independent", approver="P-rev", granted_at=800)
    case.approve("claim", "CL1", "AP-claim-2", level="independent", approver="P-rev", granted_at=800)
    return case.finish()


@control("an author added after the independent approvals", "draft_only", "approval_impact_pending", "signature_not_applicable")
def _():
    case = authored_by("P-author")
    case.inp["authors"] = ["P-author", "P-second"]
    return case.finish()


@control("the author list reordered", "ready")
def _():
    case = authored_by("P-author", "P-second")
    case.inp["authors"] = ["P-second", "P-author"]
    return case.finish()


@control("the author list in another letter case", "ready")
def _():
    case = authored_by("P-author", "P-second")
    case.inp["authors"] = ["P-AUTHOR", "p-second"]
    return case.finish()


@control("the reviewer is an author under another letter case", "draft_only", "approval_not_independent")
def _():
    return authored_by("P-author", "P-REV").finish()


invalid("the same author twice in another letter case", lambda d: d["authors"].append("P-AUTHOR"))
invalid("a self-level approval carrying an author-set binding", lambda d: d["approvals"][0]["bound"].append(
    dict(id="authors:CASE-A", version=1, digest="0" * 64)))
invalid("an independent approval bound to another case's author set", lambda d: d["approvals"].append(
    dict(d["approvals"][0], approval_id="AP-i", level="independent", approver="P-rev", signature_id=None,
         bound=[dict(id="authors:CASE-B", version=1, digest="0" * 64)])))


# ---- A-47: one version of one element has one content, whatever the current version is
def two_contents(third=False):
    case = Case("independent")
    d0 = old_digest(case, "E1")
    case.approve("document", "D1", "Doc", level="independent", approver="P-rev")
    case.el("E1")["content"] = dict(case.el("E1")["content"], note="alternate")
    case.el("E1")["content_digest"] = old_digest(case, "E1")
    case.refresh_deps()
    d1 = old_digest(case, "E1")
    case.approve("claim", "CL1", "Claim", level="independent", approver="P-rev")
    if third:
        case.el("E1")["content"] = dict(case.el("E1")["content"], note="third")
        case.el("E1")["content_digest"] = old_digest(case, "E1")
        case.el("E1")["version"] = 2
        case.refresh_deps()
        case.rebind()
        case.judge("Doc", "E1", d0, old_digest(case, "E1"))
        case.judge("Claim", "E1", d1, old_digest(case, "E1"))
    return case


@control("two contents for version 1 of E1 (current version 1)", "blocked", "version_content_conflict", "approval_invalidated", "signature_not_applicable")
def _():
    return two_contents().finish()


@control("two contents for version 1 of E1 remain after the current version moved on", "blocked", "version_content_conflict")
def _():
    return two_contents(third=True).finish()


@control("the lineage contradicts what an approval recorded for a version", "blocked",
         "lineage_inconsistent", "approval_invalidated", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    case.refresh_deps()
    case.el("E1")["lineage"] = [dict(version=1, digest="9" * 64)]
    return case.finish()


@control("a dependency record contradicts what an approval recorded for a version", "blocked",
         "version_content_conflict", "dependency_stale", "approval_impact_pending", "signature_not_applicable")
def _():
    case = ready_case("independent")
    case.set_content("E1", dict(case.el("E1")["content"], value="75.10"))
    next(d for d in case.el("C1")["depends_on"] if d["id"] == "E1").update(version=1, digest="5" * 64)
    return case.finish()


@control("an approval of another case is not part of the registry", "blocked", "approval_foreign_case")
def _():
    case = ready_case("independent")
    foreign = copy.deepcopy(case.approval("AP-doc"))
    foreign.update(approval_id="AP-foreign", case_id="CASE-B", signature_id=None)
    for row in foreign["bound"]:
        if row["id"].startswith("authors:"):
            row["id"] = "authors:CASE-B"
        if row["id"] == "E1":
            row["digest"] = "7" * 64
    case.inp["approvals"].append(foreign)
    return case.finish()


@control("the same content under different versions is not a conflict", "ready")
def _():
    case = ready_case("independent")
    x, dx = dict(case.el("E1")["content"]), old_digest(case, "E1")
    case.set_content("E1", dict(x, value="75.10"))
    dy = old_digest(case, "E1")
    case.set_content("E1", x)
    case.el("E1")["lineage"] = [dict(version=1, digest=dx), dict(version=2, digest=dy)]
    case.refresh_deps()
    return case.finish()


@control("a missing history is not a conflict: several versions later, no lineage, judged", "ready")
def _():
    case = ready_case("independent")
    before = old_digest(case, "E1")
    for note in ("a", "b", "c"):
        case.set_content("E1", dict(case.el("E1")["content"], note=note))
    case.refresh_deps()
    for aid in ("AP-doc", "AP-claim"):
        case.judge(aid, "E1", before, old_digest(case, "E1"))
    return case.finish()


@control("pseudo items with other digests in an old and a new approval are history", "ready")
def _():
    case = ready_case("self_confirmed")
    case.set_content("D1", dict(case.el("D1")["content"], note="Added sentence."))
    case.approve("document", "D1", "AP-doc-2", granted_at=800)
    return case.finish()
