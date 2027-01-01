"""Closed vocabularies and rule tables of the reference evaluator.

This module is the explicit data specification (closed words, tables). It contains no judgement logic.
Everything here is documented in SPEC.md; tests/test_spec_consistency.py keeps the two in step.
"""

SCHEMA_INPUT_V1 = "refeval-input/1"            # P1a input: viewable and migratable, never submittable (SPEC section 12)
# Four different version numbers, four different roles (A-99):
#   the INPUT schema (its shape and meaning),  the RESULT schema (the shape of what evaluate returns),
#   the EVALUATOR version (the implementation), the NUMERIC rules version (how numbers are judged; bound by every approval via rules:),
# and the approval/signature format (MAX_SPEC_VERSION, spec_version of approvals and signatures) which did not change and stays 2.
SCHEMA_INPUT = "refeval-input/3"
SCHEMA_INPUT_SUPERSEDED = ("refeval-input/2",)     # the P1b-1 input before the audit round that made /3: identified, never evaluated
SCHEMA_RESULT_V1 = "refeval-result/1"
SCHEMA_RESULT = "refeval-result/3"
EVALUATOR_VERSION = "p1b-1.13"
NUMERIC_RULES_VERSION = "ref-numeric-12"
RULES_V1 = "ref-rules-1"
SUPPORTED_RULES_VERSIONS = frozenset({"ref-rules-2"})
LEGACY_RULES_VERSIONS = frozenset({RULES_V1})
# The checks a v2 input needs before it may be ready. An input is never ready while a required check is not implemented
# (the gate reason below); IMPLEMENTED_V2_CHECKS grows with the commits and equals V2_REQUIRED_CHECKS at the end.
V2_REQUIRED_CHECKS = ("schema", "numeric_binding", "evidence_registry", "competition", "selection", "document", "free_text",
                      "literature", "pseudo_bindings", "downgrade")
IMPLEMENTED_V2_CHECKS = ("schema", "pseudo_bindings", "numeric_binding", "evidence_registry", "competition", "selection", "document", "free_text", "literature", "downgrade")
MAX_SPEC_VERSION = 2            # the newest approval/signature format this evaluator understands

KINDS = ("E", "S", "C", "R", "X", "T", "D")
MODES = ("self_confirmed", "independent")
LEVEL_RANK = {"self": 1, "independent": 2}
APPROVAL_KINDS = ("element", "claim", "document", "joint")
VERIFICATIONS = ("verified", "failed", "not_checked")      # result given by the outside signature verifier
OUTCOMES = ("no_impact", "invalidates")
REVOCATION_KINDS = ("withdrawn", "explicit_revocation", "invalidated_by_combined_change")
WARNING_SEVERITIES = ("info", "minor", "critical")
SUBMISSION_STATES = ("ready", "draft_only", "blocked")
ATTRIBUTE_STATES = ("declared", "unknown", "not_applicable")

# keys that would be a judgement made by someone else; they are never accepted as input
FORBIDDEN_FLAGS = frozenset({
    "ready", "valid", "verified", "approved", "verdict", "status", "is_valid", "signature_valid", "authentic",
    "submission", "state", "passed", "ok", "applies", "applicable", "current", "fresh", "stale"})

BLOCK, HOLD = "block", "hold"
# code -> (severity, family, resolvable_by_human_approval)
REASONS = {
    # input and evaluator limits
    "input_invalid": (BLOCK, "input", False),
    "unsupported_schema_version": (BLOCK, "input", False),
    "rules_version_unsupported": (BLOCK, "input", False),
    "unsupported_spec_version": (BLOCK, "input", False),
    "unsupported_claim_type": (BLOCK, "input", False),
    "unsupported_joint_rule": (BLOCK, "input", False),
    "unknown_rule": (BLOCK, "input", False),
    "unsupported_rule_required": (BLOCK, "input", False),
    "evaluator_error": (BLOCK, "input", False),
    "p1b1_checks_incomplete": (BLOCK, "input", False),
    "legacy_input_not_submittable": (BLOCK, "input", False),
    "input_schema_superseded": (BLOCK, "input", False),
    "rules_version_below_trusted": (BLOCK, "input", False),
    # integrity of the frozen input
    "content_digest_mismatch": (BLOCK, "integrity", False),
    "dependency_missing": (BLOCK, "integrity", False),
    "dependency_cycle": (BLOCK, "integrity", False),
    "dependency_stale": (BLOCK, "integrity", False),
    "dependency_version_unknown": (BLOCK, "integrity", False),
    "version_content_conflict": (BLOCK, "integrity", False),
    "min_spec_below_trusted": (BLOCK, "integrity", False),
    "lineage_inconsistent": (BLOCK, "integrity", False),
    "document_reference_invalid": (BLOCK, "integrity", False),
    "artifact_digest_mismatch": (BLOCK, "integrity", False),
    "artifact_missing_from_inventory": (BLOCK, "integrity", False),
    "artifact_not_in_document": (BLOCK, "integrity", False),
    "joint_member_missing": (BLOCK, "integrity", False),
    "joint_condition_violated": (BLOCK, "integrity", False),
    # scientific claim frame
    "missing_information": (HOLD, "science", False),
    "human_judgment_required": (HOLD, "science", True),
    "structural_conflict": (BLOCK, "science", False),
    # templates and numbers
    "unsupported_template": (BLOCK, "template", False),
    "template_incomplete": (BLOCK, "template", False),
    "template_slot_invalid": (BLOCK, "template", False),
    "render_mismatch": (BLOCK, "template", False),
    # numbers and evidence (P1b-1, SPEC 13)
    "numeric_value_mismatch": (BLOCK, "numeric", False),
    "numeric_source_changed": (BLOCK, "numeric", False),
    "numeric_scale_mismatch": (BLOCK, "numeric", False),
    "numeric_context_mismatch": (BLOCK, "numeric", False),
    "numeric_precision_overstated": (BLOCK, "numeric", False),
    "numeric_boundary_misrepresented": (BLOCK, "numeric", False),
    "numeric_fact_inconsistent": (BLOCK, "numeric", False),
    "numeric_source_not_found": (BLOCK, "numeric", False),
    "numeric_source_not_cited": (BLOCK, "numeric", False),
    "numeric_binding_unknown_slot": (BLOCK, "numeric", False),
    "numeric_source_mode_mismatch": (BLOCK, "numeric", False),
    "unsupported_numeric_rule": (BLOCK, "numeric", False),
    "claim_template_mismatch": (BLOCK, "template", False),
    "document_claim_text_missing": (BLOCK, "document", False),
    "document_span_invalid": (BLOCK, "document", False),
    "unsupported_free_text": (HOLD, "template", False),
    "document_unclaimed_text": (HOLD, "document", False),
    "numeric_source_record_mismatch": (BLOCK, "numeric", False),
    "numeric_source_unverified": (HOLD, "numeric", False),
    "numeric_fact_contradiction": (BLOCK, "numeric", False),
    "numeric_source_retired": (BLOCK, "numeric", False),
    "numeric_selection_conflict": (BLOCK, "numeric", False),
    "run_identity_contradiction": (BLOCK, "numeric", False),
    "numeric_rounding_boundary": (HOLD, "numeric", False),
    "numeric_sample_size_differs": (HOLD, "numeric", False),
    "required_check_unknown": (HOLD, "numeric", False),
    "evidence_register_entry_missing": (BLOCK, "evidence", False),
    "evidence_register_conflict": (BLOCK, "evidence", False),
    "evidence_version_rollback": (BLOCK, "evidence", False),
    "evidence_change_unrecorded": (BLOCK, "evidence", False),
    "evidence_resolution_invalid": (BLOCK, "evidence", False),
    "evidence_correction_unresolved": (HOLD, "evidence", False),
    "numeric_competing_candidate": (HOLD, "numeric", False),
    "numeric_selection_undisclosed": (HOLD, "numeric", False),
    "numeric_condition_unreviewed": (HOLD, "numeric", False),
    "numeric_binding_missing": (HOLD, "numeric", False),
    "numeric_fact_incomplete": (HOLD, "numeric", False),
    "numeric_condition_unknown": (HOLD, "numeric", False),
    "numeric_display_ambiguous": (HOLD, "numeric", False),
    "numeric_source_version_unverified": (HOLD, "numeric", False),
    # approvals
    "approval_missing": (HOLD, "approval", False),
    "approval_withdrawn": (HOLD, "approval", False),
    "approval_revoked": (HOLD, "approval", False),
    "approval_impact_pending": (HOLD, "approval", False),
    "approval_invalidated": (HOLD, "approval", False),
    "approval_rules_version_changed": (HOLD, "approval", False),
    "approval_expired": (HOLD, "approval", False),
    "approval_below_min_spec": (HOLD, "approval", False),
    "approval_target_mismatch": (HOLD, "approval", False),
    "approval_predates_record": (HOLD, "approval", False),
    "approval_record_order_unknown": (HOLD, "approval", False),
    "approval_not_independent": (HOLD, "approval", False),
    "approval_level_insufficient": (HOLD, "approval", False),
    "approval_signature_missing": (HOLD, "approval", False),
    "approval_foreign_case": (BLOCK, "approval", False),
    # signatures
    "signature_not_authentic": (BLOCK, "signature", False),
    "signature_unverified": (HOLD, "signature", False),
    "signature_not_applicable": (HOLD, "signature", False),
    # process
    "critical_warning_open": (HOLD, "process", False),
    "uncommitted_draft_edit": (HOLD, "process", False),
}

# ---- scientific claim frame (provisional names; see SPEC.md section 7) -------------------------------------
CLAIM_TYPES = ("descriptive_estimate", "comparison", "association", "causal", "literature_report", "procedural_report")
ATTRIBUTES = ("estimand", "population", "comparator", "inference_mode", "multiplicity", "design", "evidence_basis")
ATTRIBUTE_VALUES = {
    "estimand": ("proportion", "mean", "difference", "ratio", "correlation"),
    "population": ("sample", "population", "subgroup"),
    "comparator": ("baseline", "control", "prior_work"),
    "inference_mode": ("hypothesis_test", "estimation_only", "descriptive_only"),
    "multiplicity": ("single_test", "corrected", "uncorrected_declared"),
    "design": ("randomized", "observational"),
    "evidence_basis": ("own_experiment", "literature", "both"),
}
# attribute -> claim types for which it applies (an attribute applies if it applies for ANY of the claim's types)
APPLIES_TO = {
    "estimand": ("descriptive_estimate", "comparison", "association", "causal"),
    "population": CLAIM_TYPES,
    "comparator": ("comparison", "causal"),
    "inference_mode": ("descriptive_estimate", "comparison", "association", "causal"),
    "multiplicity": ("descriptive_estimate", "comparison", "association", "causal"),   # and inference_mode == hypothesis_test
    "design": ("causal",),
    "evidence_basis": CLAIM_TYPES,
}
RULE_IDS = tuple(f"R{n}" for n in range(1, 15))
IMPLEMENTED_RULES = frozenset()          # P1a implements none of R1..R14 (P1b)
# provisional: which rules a claim type needs. Types that need rules cannot become ready in P1a.
RULES_NEEDED = {
    "descriptive_estimate": (), "literature_report": (), "procedural_report": (),
    "comparison": ("R1", "R2"), "association": ("R3",), "causal": ("R4", "R5"),
}

JOINT_RULES = ("equal_field", "declared_in")
FREE_TEXT_CLASSES = ("commitment", "pointer", "reference_candidate")      # the classes of a procedural free text (ATTRIBUTE-MIGRATION 3.5)

# ---- templates -------------------------------------------------------------------------------------------------
METRICS = ("accuracy", "recall", "precision", "f1")
SPLITS = ("train", "dev", "test")
TEMPLATES = {
    "value_statement": dict(
        complete=True, pattern="The {metric} of {entity} was {value} on the {dataset} {split} split.",
        slots=dict(metric=("choice", METRICS), entity=("entity",), value=("number",), dataset=("dataset",),
                   split=("choice", SPLITS))),            # the optional slots and the phrase table are in render.py
    "plan_statement": dict(
        complete=True, pattern="We plan to report the {metric} of {entity} on the {dataset} {split} split.",
        slots=dict(metric=("choice", METRICS), entity=("entity",), dataset=("dataset",), split=("choice", SPLITS))),
    "comparison_statement": dict(          # deliberately incomplete: the closed spec is not finished
        complete=False, pattern="{subject} was higher than {object}.", slots=dict(subject=("entity",), object=("entity",))),
}

# ---- P1b-1: evidence resolutions (SPEC section 9)
RESOLUTION_KINDS = ("retired", "corrected", "relevance_changed")
RESOLUTION_REASONS = ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed", "withdrawn_by_source")


# ---- A-107, A-108: what a result means. Fixed by the evaluator version; no input field can change it.
CHECK_STATUSES = ("pass", "fail", "unknown", "not_applicable")
# the reasons that decide each per-claim check (a block reason: fail; a hold reason: unknown; none: pass when the check ran)
CHECK_REASONS = {
    "source": ("numeric_source_not_found", "numeric_source_not_cited", "numeric_binding_unknown_slot", "numeric_binding_missing"),
    "version": ("numeric_source_changed", "numeric_source_version_unverified", "numeric_source_retired"),
    "literature": ("numeric_source_record_mismatch", "numeric_source_unverified"),
    "mode": ("numeric_source_mode_mismatch",),
    "context": ("numeric_context_mismatch", "numeric_condition_unknown"),
    "value": ("numeric_value_mismatch", "numeric_scale_mismatch", "numeric_precision_overstated", "numeric_boundary_misrepresented",
              "numeric_display_ambiguous", "unsupported_numeric_rule", "numeric_fact_inconsistent", "numeric_fact_incomplete"),
    "competition": ("numeric_fact_contradiction", "numeric_competing_candidate", "numeric_condition_unreviewed", "numeric_rounding_boundary"),
    "selection": ("numeric_selection_conflict", "numeric_selection_undisclosed", "run_identity_contradiction", "numeric_sample_size_differs"),
    "register": ("evidence_register_entry_missing", "evidence_register_conflict", "evidence_version_rollback", "evidence_change_unrecorded",
                 "evidence_resolution_invalid", "evidence_correction_unresolved"),
    "document": ("document_claim_text_missing", "document_span_invalid", "document_unclaimed_text", "document_reference_invalid"),
}
# A-137: the reasons that DIRECTLY explain why a check did not run (its input is missing or unusable): the bound fact is not there or was
# retired, the sentence cannot be rendered, or (for the checks that read the numbers) the binding or the numbers themselves cannot be
# compared. Any other reason of the same claim is an independent finding about another check and does not explain this one.
_SOURCE_CAUSES = ("numeric_source_not_found", "numeric_binding_missing", "numeric_source_retired")
_TEMPLATE_CAUSES = ("unsupported_template", "template_incomplete", "template_slot_invalid", "render_mismatch", "claim_template_mismatch",
                    "unsupported_free_text")
DIRECT_CAUSES = {
    "source": _SOURCE_CAUSES, "version": _SOURCE_CAUSES, "mode": _SOURCE_CAUSES, "literature": _SOURCE_CAUSES,
    "context": _SOURCE_CAUSES + _TEMPLATE_CAUSES + ("numeric_source_changed",),
    "value": _SOURCE_CAUSES + _TEMPLATE_CAUSES + ("numeric_source_changed", "numeric_scale_mismatch", "unsupported_numeric_rule",
                                                  "numeric_fact_incomplete"),
    "competition": _SOURCE_CAUSES + _TEMPLATE_CAUSES,
    "selection": _SOURCE_CAUSES + _TEMPLATE_CAUSES,
}
NOT_APPLICABLE_RECORDS = ("not_evaluated: not a literature fact",)
EVALUATION_SCOPE = dict(
    evaluator_version=EVALUATOR_VERSION, input_schema=SCHEMA_INPUT, result_schema=SCHEMA_RESULT, rules_version="ref-rules-2",
    numeric_rules_version=NUMERIC_RULES_VERSION,
    ready_means=("within what this evaluator version handles, every required machine check passed on the given input snapshot under "
                 "the stated assumptions, the recorded approval conditions hold, and no stop reason remains"),
    product_gate="this is the reference evaluator's verdict on one input snapshot; it is not the product's submission gate and not a "
                 "permission to submit",
    assumptions=(
        "the input is the trusted snapshot handed over by the caller (trusted_evidence_register, rules.trusted_min_rules_version and the "
        "author set come from outside the input and are not authenticated here)",
        "the input reached evaluate() as Python values parsed by a trusted boundary: duplicate keys refused, no non-finite numbers, UTF-8 "
        "text, the canonical JSON of refeval.canon used by the evaluator, the display and the signer alike",
        "signature verification states are given by an outside verifier",
        "person identifiers stand for persons as the input says; times are the recorded integers"),
    guarantees=(
        "the bound numbers, their facts and the trusted register agree under exact rational arithmetic and the declared rounding rules",
        "the records proven to be one observation are satisfiable together; the registered runs of a group agree with the stated count, "
        "order and statistic as far as section 13.14 of SPEC.md computes them",
        "approvals are bound to the current content, given after the records they cover, and not revoked or impacted",
        "the document text is exactly the rendered claims within their spans",
        "the verdict is a function of the input: the order of arrays, approvals added, signatures added or no_impact judgements never lift a "
        "numeric, evidence or document reason"),
    out_of_scope=(
        "scientific truth, reproducibility, strength or causal meaning of any number",
        "that the experiments were really run, and that every run or result was registered (only the registered group is checked)",
        "that a publication really says what its record says (only the recorded check is compared)",
        "that a person identifier is the real person; independence of persons beyond the declared author set",
        "statistical independence of runs or samples",
        "authenticity of times (no external timestamp) and of the history as a whole",
        "cryptographic signature verification",
        "byte identity with the file finally submitted",
        "permission to submit in the product",
        "content rules R1..R14 (P1b-2): claims that need them are refused as unsupported_rule_required",
        "recomputation of a mean of runs with different or unknown numbers of items, of a weighted mean, of a median of values that are not "
        "single numbers (held, not passed)",
        "field-level relevance of a change (any change of a bound element counts as a change)",
        "semantics of T elements beyond schema, digest and dependency checks",
        "finite-model exhaustive checking"),
)
