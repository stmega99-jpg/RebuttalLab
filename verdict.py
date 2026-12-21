"""Separate judgement axes and the final verdict for Rebuttal Lab v2.2.

Every reason code produced by the checks is mapped to one axis and one severity.
The verdict is recomputed from these codes. Fields in input JSON never set it.
"""
import re

RULES_VERSION = "rebuttallab-rules-2.2.0-r4.0"  # r3: decisions are bound to it; r4: run records

# Axis names follow SPEC-v2.2 section 2. "format" (length limits, heading order and
# citation syntax) is an extra mandatory gate kept from v2.1.
AXES = ("requests", "numbers", "completion", "anonymity", "semantics", "independence",
        "provenance", "format")
LABELS = {"requests": "要求網羅", "numbers": "数値整合", "completion": "完了根拠",
          "anonymity": "匿名性", "semantics": "意味確認", "independence": "独立確認",
          "provenance": "来歴", "format": "形式"}
FAIL, REVIEW, NOTE = "fail", "review_required", "note"

# Suffix (text after the last colon) -> (axis, severity).
TABLE = {
    # Requests and answers.
    "missing_answer": ("requests", FAIL), "missing_evidence": ("requests", FAIL),
    "unexpected_id": ("requests", FAIL), "answer_sequence_mismatch": ("requests", FAIL),
    "raw_review_mismatch": ("requests", FAIL), "raw_review_uncovered_tail": ("requests", FAIL),
    "request_text_mismatch": ("requests", FAIL), "stale_answer_span": ("requests", FAIL),
    "invalid_request_map": ("requests", FAIL),
    "request_merge_reason_required": ("requests", REVIEW),
    "unmapped_requests": ("requests", REVIEW), "shared_answer_span": ("requests", NOTE),
    "raw_review_not_supplied": ("requests", REVIEW),
    "empty_or_unfinished_answer": ("requests", REVIEW), "incomplete_evidence": ("requests", REVIEW),
    "missing_decision": ("requests", REVIEW), "unresolved": ("requests", REVIEW),
    "request_unresolved": ("requests", REVIEW), "request_rejected": ("requests", FAIL),
    "request_courtesy_only": ("requests", REVIEW), "request_reason_missing": ("requests", REVIEW), "request_unclassified": ("requests", REVIEW),
    "request_decision_stale": ("requests", REVIEW), "requests_ledger_missing": ("requests", REVIEW),
    # Numbers.
    "unmatched_number": ("numbers", FAIL), "group_value_mismatch": ("numbers", FAIL),
    "quantity_not_in_finding": ("numbers", FAIL), "result_mismatch": ("numbers", FAIL),
    "unsupported_quantitative_claim": ("numbers", REVIEW),
    "quantity_review_incomplete": ("numbers", REVIEW), "additional_finding_values": ("numbers", NOTE),
    "quantity_unconfirmed": ("numbers", REVIEW), "quantity_mismatch": ("numbers", FAIL),
    "quantity_target_mismatch": ("numbers", FAIL), "quantity_unit_mismatch": ("numbers", FAIL),
    "quantity_alias_unconfirmed": ("numbers", REVIEW), "quantity_ref_unresolved": ("numbers", REVIEW),
    "quantity_decision_stale": ("numbers", REVIEW), "quantity_count_mismatch": ("numbers", FAIL),
    "quantity_rejected": ("numbers", FAIL), "local_result_must_be_standalone": ("numbers", FAIL),
    # Completion claims.
    "completion_requires_manual_review": ("completion", REVIEW),
    "completion_unsupported": ("completion", REVIEW), "completion_rejected": ("completion", FAIL),
    "completion_decision_stale": ("completion", REVIEW),
    # r4: a "supported" decision must match a registered run whose files are unchanged.
    "completion_run_unregistered": ("completion", REVIEW), "completion_run_changed": ("completion", REVIEW),
    "completion_record_stale": ("completion", REVIEW), "completion_record_mismatch": ("completion", REVIEW),
    "completion_manual_basis": ("completion", REVIEW), "completion_stage_mismatch": ("completion", REVIEW),
    # r5: structured answer builder. A broken binding means the paragraph is free text again.
    "generated_evidence_changed": ("completion", REVIEW), "generated_text_edited": ("completion", REVIEW),
    "generated_contradiction": ("numbers", FAIL),
    # r5 (statistics audit): what a generated sentence carries forward from its calculation.
    "generated_methods_disagree": ("numbers", REVIEW), "generated_inference_exploratory": ("numbers", NOTE),
    "generated_inference_order_uncertain": ("numbers", NOTE),
    "generated_plan_self_recorded": ("provenance", NOTE),
    # r5 (audit B-28): separate per-entity files that share unit identifiers, or paired files that do not.
    "generated_independence_unconfirmed": ("numbers", REVIEW), "generated_pairing_unconfirmed": ("numbers", REVIEW),
    "generated_challenge_candidates_unreviewed": ("provenance", REVIEW),
    "generated_contradicting_source_recorded": ("provenance", REVIEW),
    "generated_challenge_version_conflict": ("provenance", REVIEW),
    "generated_request_fit_unconfirmed": ("completion", REVIEW),
    "revision_not_rendered": ("completion", FAIL), "revision_render_unverified": ("completion", REVIEW),
    "revision_hidden_text": ("completion", FAIL),
    "original_change_not_found": ("completion", FAIL), "revised_change_not_found": ("completion", FAIL),
    "revision_answer_mismatch": ("completion", FAIL), "not_an_editorial_statement": ("completion", FAIL),
    "ambiguous_change": ("completion", FAIL), "revision_target_mismatch": ("completion", FAIL),
    "conflicting_revision_claims": ("completion", FAIL), "shared_revision": ("completion", NOTE),
    # Semantics (interpretation, direction, references).
    "interpretation_requires_manual_review": ("semantics", REVIEW),
    "structural_reference_unverified": ("semantics", NOTE),
    "direction_reversed": ("semantics", FAIL), "alias_rejected": ("semantics", FAIL), "direction_unresolved": ("semantics", REVIEW),
    # r1: result claims that no rule classified (re-audit condition 1).
    "claim_unclassified": ("semantics", REVIEW), "claim_screening_partial": ("semantics", REVIEW), "claim_rejected": ("semantics", FAIL),
    "inference_beyond_evidence": ("semantics", REVIEW), "semantic_decision_stale": ("semantics", REVIEW),
    "unverified_passage": ("semantics", FAIL), "citation_mismatch": ("semantics", FAIL),
    "unrecognized_citation": ("semantics", FAIL), "public_identifier_missing": ("semantics", FAIL),
    "new_claim_after_generation": ("semantics", FAIL),
    # Anonymity and confidentiality.
    "email": ("anonymity", FAIL), "path": ("anonymity", FAIL), "url": ("anonymity", FAIL),
    "identifier": ("anonymity", FAIL), "credential": ("anonymity", FAIL),
    "attribution": ("anonymity", FAIL), "private_term": ("anonymity", FAIL),
    "invisible_character": ("anonymity", FAIL), "possible_embedded_instruction": ("anonymity", FAIL),
    "possible_private_term": ("anonymity", REVIEW), "name_hold": ("anonymity", REVIEW),
    "name_hold_rejected": ("anonymity", FAIL), "name_decision_stale": ("anonymity", REVIEW),
    "external_use_not_confirmed": ("anonymity", FAIL), "missing_policy_venue_rules": ("anonymity", FAIL),
    "missing_policy_disclosure": ("anonymity", FAIL), "missing_policy_data_terms": ("anonymity", FAIL),
    "invalid_policy_claim_screening": ("format", FAIL),
    "policy_unrecorded": ("anonymity", REVIEW), "copied_passage": ("anonymity", FAIL),
    "possible_private_id": ("anonymity", FAIL), "query_format": ("anonymity", FAIL),
    # Independent confirmation.
    "independent_review_missing": ("independence", REVIEW),
    "independent_review_outdated": ("independence", REVIEW),
    "independent_review_incomplete": ("independence", REVIEW),
    "independent_review_rejected": ("independence", FAIL),
    "independent_signature_invalid": ("independence", FAIL),
    "independent_materials_required": ("independence", REVIEW),
    "independent_signature_required": ("independence", REVIEW),
    "reviewer_key_pin_required": ("independence", REVIEW),
    "pinned_reviewer_key_required": ("independence", REVIEW),
    "reviewer_key_is_author": ("independence", FAIL), "unsigned_decision": ("independence", REVIEW),
    "reviewer_key_not_pinned": ("independence", REVIEW),
    "legacy_attestation_ignored": ("independence", REVIEW),
    "attestation_outdated": ("independence", REVIEW), "attestation_scope_incomplete": ("independence", REVIEW),
    "attestation_binding_mismatch": ("independence", FAIL),
    "attestation_target_mismatch": ("independence", FAIL),
    "primary_source_rejected": ("independence", FAIL),
    # Provenance of sources and local results.
    "incomplete_verification": ("provenance", REVIEW), "invalid_public_url": ("provenance", FAIL),
    "missing_source_record": ("provenance", FAIL), "source_record_mismatch": ("provenance", FAIL),
    "missing_search_history": ("provenance", REVIEW), "conflicting_origin": ("provenance", FAIL),
    "manual_source_provenance_missing": ("provenance", REVIEW),  # r3: filled in, not approved
    "missing_metadata": ("provenance", REVIEW), "metadata_digest_mismatch": ("provenance", FAIL),
    "missing_bibliographic_id": ("provenance", FAIL), "invalid_metadata": ("provenance", FAIL),
    "invalid_public_identifier": ("provenance", FAIL), "bibliography_unverified": ("provenance", REVIEW),
    "uncached_search": ("provenance", REVIEW), "one_sided_search": ("provenance", REVIEW),
    "invalid_search_evidence": ("provenance", FAIL), "imported_search_unverified": ("provenance", NOTE),
    "challenge_no_candidates": ("provenance", NOTE), "no_balanced_search_recorded": ("provenance", NOTE),
    "source_digest_mismatch": ("provenance", FAIL), "unstructured_result": ("provenance", FAIL),
    "replay_mismatch": ("provenance", FAIL), "multiple_study_runs": ("provenance", REVIEW),
    "exploration_overlap_possible": ("provenance", REVIEW), "invalid_result": ("provenance", FAIL),
    "missing_sampling_limits": ("provenance", REVIEW), "unmatched_replay_source": ("provenance", FAIL),
    "separate_statistical_families": ("provenance", REVIEW), "shared_observations": ("provenance", REVIEW),
    "primary_source_review_required": ("provenance", REVIEW), "replay_required": ("provenance", REVIEW),
    "metadata_not_checked": ("provenance", REVIEW), "operator_transcription": ("provenance", NOTE),
    "arxiv_version_unpinned": ("provenance", NOTE), "authors_not_checked": ("provenance", NOTE),
    "year_not_checked": ("provenance", NOTE), "retraction_unconfirmed": ("provenance", NOTE),
    "retraction_status_stale": ("provenance", REVIEW), "retraction_status_undated": ("provenance", REVIEW),
    "retraction_status_future": ("provenance", FAIL), "retraction_rechecked": ("provenance", NOTE),
    "is_retracted": ("provenance", FAIL), "is_pulled": ("provenance", FAIL),
    "retraction_or_notice": ("provenance", FAIL), "correction_or_notice": ("provenance", FAIL),
    "possible_notice_title": ("provenance", FAIL), "status_update": ("provenance", FAIL),
    "preregistration_local_only": ("provenance", NOTE), "exploration_overlap": ("provenance", REVIEW),
    "ledger_anchor_mismatch": ("provenance", FAIL), "ledger_anchor_missing": ("provenance", REVIEW),
    "url_unverified": ("provenance", NOTE), "url_identifier_mismatch": ("provenance", FAIL),
    # Corpus and statistics (v2.2 P1-C).
    "methods_disagree": ("numbers", REVIEW), "family_scope_undeclared": ("provenance", REVIEW),
    "family_split_without_basis": ("provenance", REVIEW), "separate_family_declared": ("provenance", NOTE),
    "ambiguous_event_timestamp": ("provenance", NOTE), "identity_unknown": ("provenance", NOTE),
    # Format and venue limits.
    "over_max_words": ("format", FAIL), "over_max_chars": ("format", FAIL),
    "legacy_exports_present": ("format", NOTE), "draft_flag_ignored": ("format", NOTE),
}
# Informational warnings that statistical and corpus tools attach to a result.
RESULT_NOTES = {
    "family_and_design_self_reported", "single_comparison_family", "conversation_length_sensitive",
    "substring_matching", "missing_event_timestamp", "timeout_rows_excluded",
    "unequal_length_distribution", "interval_withheld", "nominal_coverage_unverified",
    "clusters_concentrated",
}
TEX_ERRORS = {"float_mismatch", "unsupported_argument", "invalid_reference_key", "unclosed_float",
              "missing_citations", "missing_references", "invalid_include", "duplicate_label"}
TEX_REVIEW = {"external_file_not_read", "incomplete_manuscript"}


def classify(code, origin="error"):
    """Return (axis, severity) for a reason code. Unknown codes never pass silently."""
    prefix, _, suffix = code.rpartition(":")
    head = code.split(":", 1)[0]
    if re.fullmatch(r"query_\d+", head):
        if suffix == "duplicate_query_variant":
            return "provenance", FAIL
        return "anonymity", FAIL
    if head == "tex":
        if suffix in TEX_ERRORS or origin == "error":
            return "format", FAIL
        return "format", REVIEW if suffix in TEX_REVIEW else NOTE
    if head == "bib":
        return "format", FAIL if origin == "error" else NOTE
    if head == "manuscript":
        if suffix in ("no_changes",):
            return "completion", NOTE
        if suffix == "unmapped_changes":
            return "completion", NOTE
        return "format", FAIL
    if head == "changes":
        return "completion", FAIL
    if suffix in TABLE:
        return TABLE[suffix]
    if re.fullmatch(r"metadata_\w+_mismatch", suffix):
        return "provenance", FAIL
    if suffix in RESULT_NOTES:
        return "provenance", NOTE
    # Anything unrecognised: an error blocks; a warning still needs a human.
    return ("format", FAIL) if origin == "error" else ("provenance", REVIEW)


def judge(errors, warnings, *, mandatory_independence, independence_reason=None,
          not_applicable=None):
    """Build per-axis results and the verdict. not_applicable maps axis -> reason code."""
    not_applicable = dict(not_applicable or {})
    axes = {axis: {"status": "pass", "fail": [], "review_required": [], "notes": []} for axis in AXES}
    for origin, codes in (("error", errors), ("warning", warnings)):
        for code in codes:
            axis, severity = classify(code, origin)
            bucket = {"fail": "fail", "review_required": "review_required", "note": "notes"}[severity]
            if code not in axes[axis][bucket]:
                axes[axis][bucket].append(code)
    if not mandatory_independence:
        independence = axes["independence"]
        # A self check is not an independent confirmation. Unsigned or legacy records are
        # kept as notes, but explicit rejections and invalid signatures still block.
        independence["notes"].extend(c for c in independence["review_required"]
                                     if c not in independence["notes"])
        independence["review_required"] = []
        if not independence["fail"]:
            not_applicable.setdefault("independence", independence_reason or "self_check_only")
    for axis, item in axes.items():
        if item["fail"]:
            item["status"] = "fail"
        elif item["review_required"]:
            item["status"] = "review_required"
        elif axis in not_applicable:
            item["status"] = "not_applicable"
            item["reason"] = not_applicable[axis]
    axes["scientific_validity"] = {"status": "out_of_scope",
                                   "reason": "scientific_validity_not_assessed"}
    failing = [a for a in AXES if axes[a]["status"] == "fail"]
    pending = [a for a in AXES if axes[a]["status"] == "review_required"]
    verdict = "blocked" if failing else "draft_only" if pending else "submission_ready"
    return verdict, axes


def assurance(kind, completions, attestation="absent"):
    """What a submission_ready verdict does and does not cover, in plain Japanese (r4).

    kind is "independent", "self" or "legacy"; completions counts the cleared execution and result
    claims by basis: {"registered": n, "manual": n}."""
    registered, manual = completions.get("registered", 0), completions.get("manual", 0)
    covered = ["回答と査読要求の対応、数値・出典・匿名性・禁止語の機械照合",
               "完了報告ごとの人の判断の記入（空虚な記入は無効）"]
    if registered:
        covered.append(f"実行・結果の完了報告 {registered} 件と登録済み実行記録の対応"
                       "（入力・出力・版の記載、出力ファイルのSHA-256が登録時のまま）")
    if manual:
        covered.append(f"実行・結果の完了報告 {manual} 件は人が書いた代替根拠と確認範囲のみ")
    if kind == "independent":
        covered.append("独立確認者が署名した範囲: 数値の対象、出典、指摘ごとの判断、"
                       "実行・結果の完了報告と記録の対応")
    not_covered = ["実験が実際に行われたこと、記録のファイルが文の主張どおりの内容であること",
                   "科学的妥当性、情報源の実在、完全な匿名性"]
    if kind != "independent":
        not_covered.insert(0, "独立した第三者による確認（自己確認のみ。著者が記録と判断の両方を書ける）")
    if kind == "independent":
        not_covered.insert(0, "確認者が著者から独立していること（鍵の登録は案件内の利用方針に依存する）")
    return {"kind": kind, "attestation": attestation, "covered": covered, "not_covered": not_covered}


# r4 (SG-7): the state of the v2.2 signed record, as report["attestation"] gives it. The
# PDF used to read the v2.1 file status instead and never showed a verified v2.2 signature.
SIGNATURE = {
    "absent": "[未署名] v2.2 署名票はありません。",
    "unverified": "[未検証] 署名票はありますが、確認者の鍵が利用方針に登録されていない、または鍵が指定されていないため、署名を検証していません。",
    "attested": "[検証成功] 登録済みの確認者の鍵で署名を検証し、現在の入力・回答・対応表と一致しました。確認者が著者から独立している保証ではありません。",
    "invalid": "[無効] 署名の検証に失敗したか、確認者の鍵が著者の鍵です。",
    "outdated": "[無効] 署名後に入力・回答・対応表が変わったため、この署名は現在の版に使えません。",
    "incomplete": "[無効] 署名票の記入が不完全です。",
    "rejected": "[拒否] 確認者が差し戻したか、数値の対象が対応表と一致しません。",
}


def signature_lines(report):
    """Plain lines on the v2.2 signature (and on a v2.1 file, which no longer counts)."""
    state = report.get("attestation", "absent")
    lines = [SIGNATURE.get(state, "[未検証] 署名票の状態を判別できません: " + str(state))]
    if report.get("independent") == "legacy":
        lines.append("旧方式（v2.1）の判定票があります。v2.2 の判定には使いません。")
    return lines


def display(verdict, axes, independence_kind, attestation="absent"):
    """Plain Japanese summary for people. It contains codes and counts only."""
    head = {"blocked": "提出不可（必須の確認で不一致あり）",
            "draft_only": "草稿のみ（未確認の項目あり）",
            "submission_ready": "この版の指定項目を確認済み"}[verdict]
    lines = [head, "確認の種類: " + {"independent": "独立確認", "self": "自己確認のみ",
                                       "legacy": "旧方式の記録（判定に使わない）"}[independence_kind],
             SIGNATURE.get(attestation, SIGNATURE["unverified"]),
             "対象外: 科学的妥当性、情報源の実在、完全な匿名性、他の作業環境を含めた未閲覧性"]
    for axis in AXES:
        item = axes[axis]
        count = len(item["fail"]) + len(item["review_required"])
        lines.append(f"{LABELS[axis]}: {item['status']}" + (f"（{count}件）" if count else "")
                     + (f"（{item['reason']}）" if item.get("reason") else ""))
    return lines
