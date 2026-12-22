# 合成対照の期待結果と実測結果

期待は手作業で確定した値（`tests/controls.py`）。実測は `refeval.evaluate` の結果。`tests/test_spec_consistency.py` が、この表が最新であることを確認する。

| # | 対照 | 期待の状態 | 実測の状態 | 期待の理由集合 | 実測の理由集合 | 一致 |
|---|---|---|---|---|---|---|
| 1 | normal self-confirmation | ready | ready | （なし） | （なし） | はい |
| 2 | normal independent confirmation | ready | ready | （なし） | （なし） | はい |
| 3 | unrelated change (self) | ready | ready | （なし） | （なし） | はい |
| 4 | unrelated change (independent) | ready | ready | （なし） | （なし） | はい |
| 5 | revert X -> Y -> X keeps the approval | ready | ready | （なし） | （なし） | はい |
| 6 | evidence change judged no_impact by an independent person | ready | ready | （なし） | （なし） | はい |
| 7 | withdrawn approval replaced by a new one | ready | ready | （なし） | （なし） | はい |
| 8 | information and minor warnings do not stop | ready | ready | （なし） | （なし） | はい |
| 9 | critical warning with a recorded resolution | ready | ready | （なし） | （なし） | はい |
| 10 | human judgment covered by the claim approval | ready | ready | （なし） | （なし） | はい |
| 11 | free-text claim judged by a person | ready | ready | （なし） | （なし） | はい |
| 12 | draft equal to the committed version | ready | ready | （なし） | （なし） | はい |
| 13 | joint condition satisfied and approved | ready | ready | （なし） | （なし） | はい |
| 14 | declared_in joint condition satisfied | ready | ready | （なし） | （なし） | はい |
| 15 | plan template | ready | ready | （なし） | （なし） | はい |
| 16 | percent rendering of a ratio | ready | ready | （なし） | （なし） | はい |
| 17 | required element approval present (independent) | ready | ready | （なし） | （なし） | はい |
| 18 | new dependency covered by a judgement | ready | ready | （なし） | （なし） | はい |
| 19 | minimum spec version equals the approval's | ready | ready | （なし） | （なし） | はい |
| 20 | approval expires after the evaluation time | ready | ready | （なし） | （なし） | はい |
| 21 | required document approval missing (self) | draft_only | draft_only | `approval_missing` | `approval_missing` | はい |
| 22 | required claim approval missing (independent) | draft_only | draft_only | `approval_missing` | `approval_missing` | はい |
| 23 | required element approval missing | draft_only | draft_only | `approval_missing` | `approval_missing` | はい |
| 24 | required joint approval missing | draft_only | draft_only | `approval_missing` | `approval_missing` | はい |
| 25 | serious warning after the signature | draft_only | draft_only | `critical_warning_open` | `critical_warning_open` | はい |
| 26 | serious warning before the approval, never resolved | draft_only | draft_only | `critical_warning_open` | `critical_warning_open` | はい |
| 27 | evidence changed (self) | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 28 | evidence changed (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 29 | evidence change judged by an author | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 30 | evidence change judged at a lower level | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 31 | evidence change judged as invalidating | draft_only | draft_only | `approval_invalidated`, `signature_not_applicable` | `approval_invalidated`, `signature_not_applicable` | はい |
| 32 | judgement about another element does not cover | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 33 | document changed (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 34 | document changed (self) | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 35 | claim attribute changed after approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 36 | new dependency not covered | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 37 | new dependency outside the claim's old closure hits the document too | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 38 | withdrawn approval | draft_only | draft_only | `approval_withdrawn` | `approval_withdrawn` | はい |
| 39 | explicitly revoked approval | draft_only | draft_only | `approval_revoked` | `approval_revoked` | はい |
| 40 | revert X -> Y -> X after an explicit revocation | draft_only | draft_only | `approval_revoked` | `approval_revoked` | はい |
| 41 | revert X -> Y -> X after a withdrawal | draft_only | draft_only | `approval_withdrawn` | `approval_withdrawn` | はい |
| 42 | rules version changed after approval | draft_only | draft_only | `approval_rules_version_changed` | `approval_rules_version_changed` | はい |
| 43 | expired approval | draft_only | draft_only | `approval_expired` | `approval_expired` | はい |
| 44 | approval in a format below the minimum (self) | draft_only | draft_only | `approval_below_min_spec` | `approval_below_min_spec` | はい |
| 45 | signed approval in a format below the minimum | draft_only | draft_only | `approval_below_min_spec`, `signature_not_applicable` | `approval_below_min_spec`, `signature_not_applicable` | はい |
| 46 | approval given for another submission version | draft_only | draft_only | `approval_target_mismatch`, `signature_not_applicable` | `approval_target_mismatch`, `signature_not_applicable` | はい |
| 47 | signature not checked by the verifier | draft_only | draft_only | `signature_unverified` | `signature_unverified` | はい |
| 48 | approval record changed after it was signed | draft_only | draft_only | `signature_not_applicable` | `signature_not_applicable` | はい |
| 49 | signature made by someone else | draft_only | draft_only | `signature_not_applicable` | `signature_not_applicable` | はい |
| 50 | independent approval without a signature | draft_only | draft_only | `approval_signature_missing` | `approval_signature_missing` | はい |
| 51 | independent approval given by an author | draft_only | draft_only | `approval_not_independent` | `approval_not_independent` | はい |
| 52 | self-level approvals in the independent mode | draft_only | draft_only | `approval_level_insufficient` | `approval_level_insufficient` | はい |
| 53 | an attribute that applies is unknown | draft_only | draft_only | `missing_information` | `missing_information` | はい |
| 54 | missing information is not cleared by approvals of every kind | draft_only | draft_only | `missing_information` | `missing_information` | はい |
| 55 | two claim types keep the attribute of the other type | draft_only | draft_only | `missing_information` | `missing_information` | はい |
| 56 | multiplicity applies once a test is declared | draft_only | draft_only | `missing_information` | `missing_information` | はい |
| 57 | human judgment required, no claim approval | draft_only | draft_only | `approval_missing`, `human_judgment_required` | `approval_missing`, `human_judgment_required` | はい |
| 58 | human judgment required, approval does not cover it | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| 59 | free-text claim without approval | draft_only | draft_only | `approval_missing`, `human_judgment_required` | `approval_missing`, `human_judgment_required` | はい |
| 60 | uncommitted draft edit | draft_only | draft_only | `uncommitted_draft_edit` | `uncommitted_draft_edit` | はい |
| 61 | several reasons at once | draft_only | draft_only | `approval_missing`, `approval_withdrawn`, `critical_warning_open`, `missing_information` | `approval_missing`, `approval_withdrawn`, `critical_warning_open`, `missing_information` | はい |
| 62 | joint approval, one of two members changed, tolerance 2 | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 63 | joint approval, both members changed, tolerance 2 | draft_only | draft_only | `approval_impact_pending`, `approval_invalidated` | `approval_impact_pending`, `approval_invalidated` | はい |
| 64 | joint approval, one member changed, tolerance 1 | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 65 | evidence changed, derived claim not regenerated | blocked | blocked | `approval_impact_pending`, `dependency_stale` | `approval_impact_pending`, `dependency_stale` | はい |
| 66 | approval of another case alongside a valid one | blocked | blocked | `approval_foreign_case` | `approval_foreign_case` | はい |
| 67 | only an approval of another case | blocked | blocked | `approval_foreign_case`, `approval_missing` | `approval_foreign_case`, `approval_missing` | はい |
| 68 | signature rejected by the verifier | blocked | blocked | `signature_not_authentic` | `signature_not_authentic` | はい |
| 69 | joint condition violated (independent) | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 70 | joint condition violated (self) | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 71 | declared_in joint condition violated | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 72 | joint member missing | blocked | blocked | `joint_member_missing` | `joint_member_missing` | はい |
| 73 | unknown joint rule | blocked | blocked | `unsupported_joint_rule` | `unsupported_joint_rule` | はい |
| 74 | applicable attribute declared not_applicable | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 75 | attribute declared although it does not apply | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 76 | declared value outside the closed vocabulary | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 77 | literature report resting on own experiment only | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 78 | claim cites an element that does not exist | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 79 | claim element is not a C element | blocked | blocked | `render_mismatch`, `structural_conflict` | `render_mismatch`, `structural_conflict` | はい |
| 80 | structural conflict is not cleared by approvals | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 81 | causal claim needs rules that are not implemented | blocked | blocked | `unsupported_rule_required` | `unsupported_rule_required` | はい |
| 82 | comparison claim needs rules that are not implemented | blocked | blocked | `unsupported_rule_required` | `unsupported_rule_required` | はい |
| 83 | literature report and causal claim together keep both frames | blocked | blocked | `structural_conflict`, `unsupported_rule_required` | `structural_conflict`, `unsupported_rule_required` | はい |
| 84 | an unknown rule is required | blocked | blocked | `unknown_rule` | `unknown_rule` | はい |
| 85 | an implemented-looking rule is still not implemented | blocked | blocked | `unsupported_rule_required` | `unsupported_rule_required` | はい |
| 86 | unknown claim type | blocked | blocked | `unsupported_claim_type` | `unsupported_claim_type` | はい |
| 87 | rules version not supported | blocked | blocked | `rules_version_unsupported` | `rules_version_unsupported` | はい |
| 88 | input schema version not supported | blocked | blocked | `unsupported_schema_version` | `unsupported_schema_version` | はい |
| 89 | approval format newer than the evaluator | blocked | blocked | `unsupported_spec_version` | `unsupported_spec_version` | はい |
| 90 | unknown template | blocked | blocked | `unsupported_template` | `unsupported_template` | はい |
| 91 | incomplete template is not accepted | blocked | blocked | `template_incomplete` | `template_incomplete` | はい |
| 92 | slot outside its closed vocabulary | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| 93 | slot missing | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| 94 | number with too many places | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| 95 | declared text differs from the rendering | blocked | blocked | `render_mismatch` | `render_mismatch` | はい |
| 96 | claim element text differs from the rendering | blocked | blocked | `render_mismatch` | `render_mismatch` | はい |
| 97 | rounding changed the shown number | blocked | blocked | `render_mismatch` | `render_mismatch` | はい |
| 98 | declared digest differs from the content | blocked | blocked | `content_digest_mismatch` | `content_digest_mismatch` | はい |
| 99 | dependency on an unknown element | blocked | blocked | `dependency_missing` | `dependency_missing` | はい |
| 100 | dependency cycle | blocked | blocked | `dependency_cycle` | `dependency_cycle` | はい |
| 101 | lineage disagrees with the current version | blocked | blocked | `lineage_inconsistent` | `lineage_inconsistent` | はい |
| 102 | document includes an unknown element | blocked | blocked | `document_reference_invalid` | `document_reference_invalid` | はい |
| 103 | artifact digest differs | blocked | blocked | `artifact_digest_mismatch` | `artifact_digest_mismatch` | はい |
| 104 | document missing from the inventory | blocked | blocked | `artifact_missing_from_inventory` | `artifact_missing_from_inventory` | はい |
| 105 | inventory lists an element outside the document | blocked | blocked | `artifact_not_in_document` | `artifact_not_in_document` | はい |
| 106 | a pre-judged ready flag at the top | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 107 | a pre-judged flag on an element | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 108 | a pre-judged flag on an approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 109 | a pre-judged flag on a claim attribute | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 110 | an unknown key | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 111 | a missing key | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 112 | a float in the content | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 113 | a float as the evaluation time | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 114 | a boolean where an integer is required | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 115 | a malformed digest | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 116 | a duplicate element id | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 117 | an approval granted in the future | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 118 | a revocation before the grant | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 119 | a signature reference that does not exist | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 120 | a judgement about an unknown approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 121 | a warning resolved before it was raised | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 122 | only the schema key is left | blocked | blocked | `input_invalid` | `input_invalid` | はい |

合計 122 件（ready 20、draft_only 44、blocked 58）。期待と実測の一致 122 件。
