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
EVALUATOR_VERSION = "p1b-1.3"
NUMERIC_RULES_VERSION = "ref-numeric-2"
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
