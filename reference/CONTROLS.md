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
| 123 | document change judged no_impact is not enough (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 124 | document change judged no_impact is not enough (self) | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 125 | claim element change: judgement covers the document but not the claim approval | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 126 | change of an included element judged no_impact for the document | ready | ready | （なし） | （なし） | はい |
| 127 | inventory entry renamed after the signature | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 128 | inventory gains a correct entry for S1 | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 129 | inventory entry points to another element with a correct digest | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 130 | the same inventory in another order | ready | ready | （なし） | （なし） | はい |
| 131 | invalidated, then the content goes back | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 132 | invalidated approval replaced by approvals with new ids | ready | ready | （なし） | （なし） | はい |
| 133 | an invalidating judgement is final even without a present change | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 134 | a no_impact judgement about something else is harmless | ready | ready | （なし） | （なし） | はい |
| 135 | undecided change that is reverted is not an invalidation | ready | ready | （なし） | （なし） | はい |
| 136 | a cited element, unchanged | ready | ready | （なし） | （なし） | はい |
| 137 | a cited element changed after the document approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 138 | a cited element changed (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 139 | a dependency of a cited element changed | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 140 | C element present, no claim record | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 141 | two claim records for one C element | blocked | blocked | `structural_conflict` | `structural_conflict` | はい |
| 142 | relations changed between the same reachable ids | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 143 | the same change of relations, judged | ready | ready | （なし） | （なし） | はい |
| 144 | dependency on a version that does not exist | blocked | blocked | `dependency_version_unknown` | `dependency_version_unknown` | はい |
| 145 | dependency recorded against a past version | blocked | blocked | `approval_impact_pending`, `dependency_stale` | `approval_impact_pending`, `dependency_stale` | はい |
| 146 | dependency digest contradicts the lineage of its version | blocked | blocked | `dependency_stale`, `lineage_inconsistent` | `dependency_stale`, `lineage_inconsistent` | はい |
| 147 | dependency recorded against a past version whose content is current again | ready | ready | （なし） | （なし） | はい |
| 148 | approval bound to a version that does not exist | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 149 | threshold rewritten after the joint approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 150 | parameters rewritten after the joint approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 151 | members reordered after the joint approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 152 | joint approval given under another rules version | draft_only | draft_only | `approval_rules_version_changed` | `approval_rules_version_changed` | はい |
| 153 | tolerated single-member change, document approved afterwards | ready | ready | （なし） | （なし） | はい |
| 154 | two members changed beyond the tolerance | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 155 | a threshold of 99 for two members | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 156 | a threshold above the number of members | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 157 | a duplicated member | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 158 | no author information at all | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 159 | an author id with a trailing newline | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 160 | an approver id with a trailing newline | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 161 | a digest with a trailing newline | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 162 | a judge id with a trailing newline | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 163 | a bound id with a trailing newline | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 164 | an author whose id differs only in case gives an independent approval | draft_only | draft_only | `approval_not_independent` | `approval_not_independent` | はい |
| 165 | an author (case differs) judges the impact of a change | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 166 | entity slot with a trailing newline | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| 167 | an independent approval by someone who is not an author | ready | ready | （なし） | （なし） | はい |
| 168 | a repeated bound id, wrong row first | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 169 | a repeated bound id, wrong row last | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 170 | a repeated include | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 171 | a repeated dependency | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 172 | a repeated citation | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 173 | a repeated author | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 174 | a repeated claim type | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 175 | a repeated judged attribute | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 176 | covering approval and an incomplete one (Z before A) | ready | ready | （なし） | （なし） | はい |
| 177 | covering approval and an incomplete one (A before Z) | ready | ready | （なし） | （なし） | はい |
| 178 | only incomplete approvals of the claim | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| 179 | two approvals, each covering one of two needed judgements | ready | ready | （なし） | （なし） | はい |
| 180 | two judgements needed, only one covered | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| 181 | the covering approval is withdrawn | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| 182 | joint equal_field: true and 1 | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 183 | joint equal_field: false and 0 | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 184 | joint equal_field: true and true | ready | ready | （なし） | （なし） | はい |
| 185 | joint equal_field: 1 and 1 | ready | ready | （なし） | （なし） | はい |
| 186 | joint equal_field: null and a string | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 187 | joint equal_field: lists with true and 1 inside | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 188 | joint equal_field: equal nested lists | ready | ready | （なし） | （なし） | はい |
| 189 | joint equal_field: objects differing by a boolean | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 190 | joint equal_field: equal objects in another key order | ready | ready | （なし） | （なし） | はい |
| 191 | joint declared_in: true in [1] | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 192 | joint declared_in: 1 in [true] | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 193 | joint declared_in: true in [0, true] | ready | ready | （なし） | （なし） | はい |
| 194 | joint declared_in: a list inside a list | ready | ready | （なし） | （なし） | はい |
| 195 | joint declared_in: a list with true against [1, 2] | blocked | blocked | `joint_condition_violated` | `joint_condition_violated` | はい |
| 196 | judgement keys inside an element's content | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 197 | a judgement key nested deep in a content | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 198 | a judgement key among the slots | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 199 | a judgement key among the joint parameters | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 200 | the words ready and verified inside free text are only text | ready | ready | （なし） | （なし） | はい |
| 201 | an unknown pseudo kind in a bound list | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 202 | a claim record bound by an element approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 203 | another claim's record bound by a claim approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 204 | the inventory bound by a claim approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 205 | the policy bound by a claim approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 206 | the inventory of another document bound | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 207 | a joint definition bound by a document approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 208 | an edge bound by a joint approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 209 | another joint definition bound by a joint approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 210 | a pseudo id with version 999 (inventory) | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 211 | a pseudo id with version 2 (policy) | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 212 | a pseudo id with version 0 is below the minimum | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 213 | an edge with a pseudo version of 999 | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 214 | a judgement about an unknown pseudo item | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 215 | a judgement about a pseudo item of another kind of approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 216 | a removed element and a removed claim are legitimate history in a document approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 217 | a new edge between elements that were there all along (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 218 | a new dependency on a new element, judged for that element | ready | ready | （なし） | （なし） | はい |
| 219 | ... and a second new edge between old elements, not judged | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 220 | ... and the second edge judged as well | ready | ready | （なし） | （なし） | はい |
| 221 | ... and an old edge removed, not judged | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 222 | ... and the removed edge judged | ready | ready | （なし） | （なし） | はい |
| 223 | the old edge removed first, then the new dependency added (operation order) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 224 | an edge added and removed again leaves nothing to judge | ready | ready | （なし） | （なし） | はい |
| 225 | an edge touching a new element that is not judged | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 226 | an edge between old elements inside the claim's closure (independent) | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 227 | an included element dropped from the document, judged | ready | ready | （なし） | （なし） | はい |
| 228 | an included element dropped from the document, not judged | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 229 | a required joint approval is present (independent) | ready | ready | （なし） | （なし） | はい |
| 230 | the required joint approval is withdrawn | draft_only | draft_only | `approval_withdrawn` | `approval_withdrawn` | はい |
| 231 | ... and the requirement is switched off | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 232 | ... and the joint condition is deleted altogether | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 233 | a required element approval is withdrawn and the requirement removed | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 234 | the requirement removed and the document approved anew | ready | ready | （なし） | （なし） | はい |
| 235 | a requirement added after the document approval (self) | draft_only | draft_only | `approval_impact_pending`, `approval_missing` | `approval_impact_pending`, `approval_missing` | はい |
| 236 | a requirement added after the document approval (independent) | draft_only | draft_only | `approval_impact_pending`, `approval_missing`, `signature_not_applicable` | `approval_impact_pending`, `approval_missing`, `signature_not_applicable` | はい |
| 237 | the operating mode relaxed after the document approval | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 238 | a joint condition weakened after the document approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 239 | a policy change judged no_impact is not enough | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 240 | a content changed without a new version, judged no_impact | blocked | blocked | `approval_invalidated`, `signature_not_applicable`, `version_content_conflict` | `approval_invalidated`, `signature_not_applicable`, `version_content_conflict` | はい |
| 241 | a dependency records another content for the current version | blocked | blocked | `version_content_conflict` | `version_content_conflict` | はい |
| 242 | a normal version increase | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 243 | joint approval without the E1 row, signed consistently | draft_only | draft_only | `approval_invalidated`, `signature_not_applicable` | `approval_invalidated`, `signature_not_applicable` | はい |
| 244 | joint approval without the R1 row (self) | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 245 | a member added to the definition after the joint approval | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 246 | both members changed: the joint approval is invalidated | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 247 | combined-change invalidation recorded, one member restored | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 248 | combined-change invalidation recorded, then re-approved under a new id | ready | ready | （なし） | （なし） | はい |
| 249 | a recorded combined-change invalidation is final even if nothing changed | draft_only | draft_only | `approval_invalidated` | `approval_invalidated` | はい |
| 250 | a combined-change record on a document approval | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 251 | a claim with its judgement provided by an individual approval | ready | ready | （なし） | （なし） | はい |
| 252 | ... the individual approval is withdrawn | draft_only | draft_only | `approval_withdrawn`, `human_judgment_required` | `approval_withdrawn`, `human_judgment_required` | はい |
| 253 | ... and the need is dropped (flag_false), the claim record judged no_impact | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 254 | ... and the need is dropped (key_removed), the claim record judged no_impact | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 255 | ... and a free-text claim turned into a template claim, judged no_impact | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 256 | ... and the policy change judged no_impact as well | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 257 | the need dropped while the individual approval stands | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| 258 | the need dropped and the document approved anew | ready | ready | （なし） | （なし） | はい |
| 259 | a need for a judgement added after the document approval | draft_only | draft_only | `approval_impact_pending`, `approval_missing`, `human_judgment_required` | `approval_impact_pending`, `approval_missing`, `human_judgment_required` | はい |
| 260 | the needed judgement moved to another attribute | draft_only | draft_only | `approval_impact_pending`, `human_judgment_required` | `approval_impact_pending`, `human_judgment_required` | はい |
| 261 | an approval in an older format is refused at the minimum 2 | draft_only | draft_only | `approval_below_min_spec`, `signature_not_applicable` | `approval_below_min_spec`, `signature_not_applicable` | はい |
| 262 | the minimum lowered below the trusted minimum | blocked | blocked | `approval_impact_pending`, `min_spec_below_trusted`, `signature_not_applicable` | `approval_impact_pending`, `min_spec_below_trusted`, `signature_not_applicable` | はい |
| 263 | the minimum and the trusted minimum both lowered: the document approval is stale | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 264 | ... and the change of the policy judged no_impact | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 265 | the minimum raised with its trusted minimum, approvals renewed | ready | ready | （なし） | （なし） | はい |
| 266 | no trusted minimum format given | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 267 | a trusted minimum format of zero | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 268 | the reviewer is an author | draft_only | draft_only | `approval_not_independent` | `approval_not_independent` | はい |
| 269 | ... and the reviewer is removed from the author list afterwards | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 270 | ... removed from the author list, the removal judged no_impact | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 271 | ... removed from the author list, a new independent reviewer approves | ready | ready | （なし） | （なし） | はい |
| 272 | ... removed from the author list, the same person approves anew | ready | ready | （なし） | （なし） | はい |
| 273 | an author added after the independent approvals | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| 274 | the author list reordered | ready | ready | （なし） | （なし） | はい |
| 275 | the author list in another letter case | ready | ready | （なし） | （なし） | はい |
| 276 | the reviewer is an author under another letter case | draft_only | draft_only | `approval_not_independent` | `approval_not_independent` | はい |
| 277 | the same author twice in another letter case | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 278 | a self-level approval carrying an author-set binding | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 279 | an independent approval bound to another case's author set | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| 280 | two contents for version 1 of E1 (current version 1) | blocked | blocked | `approval_invalidated`, `signature_not_applicable`, `version_content_conflict` | `approval_invalidated`, `signature_not_applicable`, `version_content_conflict` | はい |
| 281 | two contents for version 1 of E1 remain after the current version moved on | blocked | blocked | `version_content_conflict` | `version_content_conflict` | はい |
| 282 | the lineage contradicts what an approval recorded for a version | blocked | blocked | `approval_invalidated`, `lineage_inconsistent`, `signature_not_applicable` | `approval_invalidated`, `lineage_inconsistent`, `signature_not_applicable` | はい |
| 283 | a dependency record contradicts what an approval recorded for a version | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `signature_not_applicable`, `version_content_conflict` | `approval_impact_pending`, `dependency_stale`, `signature_not_applicable`, `version_content_conflict` | はい |
| 284 | an approval of another case is not part of the registry | blocked | blocked | `approval_foreign_case` | `approval_foreign_case` | はい |
| 285 | the same content under different versions is not a conflict | ready | ready | （なし） | （なし） | はい |
| 286 | a missing history is not a conflict: several versions later, no lineage, judged | ready | ready | （なし） | （なし） | はい |
| 287 | pseudo items with other digests in an old and a new approval are history | ready | ready | （なし） | （なし） | はい |

合計 287 件（ready 58、draft_only 107、blocked 122）。期待と実測の一致 287 件。

## P1b-1 の追加対照（上の 287 件は変更しない）

`ID` は挿入で変わらない識別子（`tests/control_ids.json`）で、`N` の番号は並びの位置。種別: `twin_b` は P1a の対照の**元の構築**（根拠の値を本当に変える）、`normal` は正常入力、`anomaly` は新しい検査が止める入力。

| # | ID | 対照 | 種別 | P1a の元 | 期待の状態 | 実測の状態 | 期待の理由集合 | 実測の理由集合 | 一致 |
|---|---|---|---|---|---|---|---|---|---|
| N1 | P1B1-001 | evidence change judged no_impact by an independent person (original construction: the fact value really changes) [P1a No.6] | twin_b | 6 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N2 | P1B1-002 | evidence changed (self) (original construction: the fact value really changes) [P1a No.27] | twin_b | 27 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N3 | P1B1-003 | evidence changed (independent) (original construction: the fact value really changes) [P1a No.28] | twin_b | 28 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N4 | P1B1-004 | evidence change judged by an author (original construction: the fact value really changes) [P1a No.29] | twin_b | 29 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N5 | P1B1-005 | evidence change judged at a lower level (original construction: the fact value really changes) [P1a No.30] | twin_b | 30 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N6 | P1B1-006 | evidence change judged as invalidating (original construction: the fact value really changes) [P1a No.31] | twin_b | 31 | blocked | blocked | `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N7 | P1B1-007 | judgement about another element does not cover (original construction: the fact value really changes) [P1a No.32] | twin_b | 32 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N8 | P1B1-008 | joint approval, one of two members changed, tolerance 2 (original construction: the fact value really changes) [P1a No.62] | twin_b | 62 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N9 | P1B1-009 | joint approval, both members changed, tolerance 2 (original construction: the fact value really changes) [P1a No.63] | twin_b | 63 | blocked | blocked | `approval_impact_pending`, `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N10 | P1B1-010 | joint approval, one member changed, tolerance 1 (original construction: the fact value really changes) [P1a No.64] | twin_b | 64 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N11 | P1B1-011 | evidence changed, derived claim not regenerated (original construction: the fact value really changes) [P1a No.65] | twin_b | 65 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N12 | P1B1-012 | dependency recorded against a past version (original construction: the fact value really changes) [P1a No.145] | twin_b | 145 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N13 | P1B1-013 | dependency digest contradicts the lineage of its version (original construction: the fact value really changes) [P1a No.146] | twin_b | 146 | blocked | blocked | `dependency_stale`, `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_changed` | `dependency_stale`, `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_changed` | はい |
| N14 | P1B1-014 | tolerated single-member change, document approved afterwards (original construction: the fact value really changes) [P1a No.153] | twin_b | 153 | blocked | blocked | `evidence_change_unrecorded`, `numeric_source_changed` | `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N15 | P1B1-015 | two members changed beyond the tolerance (original construction: the fact value really changes) [P1a No.154] | twin_b | 154 | blocked | blocked | `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_invalidated`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N16 | P1B1-016 | an author (case differs) judges the impact of a change (original construction: the fact value really changes) [P1a No.165] | twin_b | 165 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N17 | P1B1-017 | a normal version increase (original construction: the fact value really changes) [P1a No.242] | twin_b | 242 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_source_changed` | はい |
| N18 | P1B1-018 | the lineage contradicts what an approval recorded for a version (original construction: the fact value really changes) [P1a No.282] | twin_b | 282 | blocked | blocked | `approval_invalidated`, `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_changed`, `signature_not_applicable` | `approval_invalidated`, `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N19 | P1B1-019 | a dependency record contradicts what an approval recorded for a version (original construction: the fact value really changes) [P1a No.283] | twin_b | 283 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable`, `version_content_conflict` | `approval_impact_pending`, `dependency_stale`, `evidence_change_unrecorded`, `numeric_source_changed`, `signature_not_applicable`, `version_content_conflict` | はい |
| N20 | P1B1-020 | exact ratio 7/10 shown as 70% | normal |  | ready | ready | （なし） | （なし） | はい |
| N21 | P1B1-021 | observed counts 70/100 shown as 70% | normal |  | ready | ready | （なし） | （なし） | はい |
| N22 | P1B1-022 | a printed 0.7 shown as 70% (the printed resolution is a tenth) | anomaly |  | blocked | blocked | `numeric_precision_overstated` | `numeric_precision_overstated` | はい |
| N23 | P1B1-023 | a finer resolution than the printed digits is not a thing a value can declare (A-79) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N24 | P1B1-024 | a printed 0.7 shown as a proportion with its one printed place (A-79) | normal |  | ready | ready | （なし） | （なし） | はい |
| N25 | P1B1-025 | exact ratio 2/3 rounded once from the exact value | normal |  | ready | ready | （なし） | （なし） | はい |
| N26 | P1B1-026 | a printed 74.84% quoted with its two printed places | normal |  | ready | ready | （なし） | （なし） | はい |
| N27 | P1B1-027 | a proportion fact shown as a proportion | normal |  | ready | ready | （なし） | （なし） | はい |
| N28 | P1B1-028 | a very small exact ratio shown with enough places | normal |  | ready | ready | （なし） | （なし） | はい |
| N29 | P1B1-029 | a per-class macro-free recall with its class named (independent) | normal |  | ready | ready | （なし） | （なし） | はい |
| N30 | P1B1-030 | binding updated to a changed fact, the sentence is stale | anomaly |  | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N31 | P1B1-031 | the fact is in percent, the claim says identity but the sentence is a proportion | anomaly |  | blocked | blocked | `numeric_scale_mismatch` | `numeric_scale_mismatch` | はい |
| N32 | P1B1-032 | the sentence is about another metric than the bound fact | anomaly |  | blocked | blocked | `numeric_context_mismatch` | `numeric_context_mismatch` | はい |
| N33 | P1B1-033 | more places than the printed value has | anomaly |  | blocked | blocked | `numeric_precision_overstated` | `numeric_precision_overstated` | はい |
| N34 | P1B1-034 | a reduced display that is not the same over the reported interval | anomaly |  | draft_only | draft_only | `numeric_display_ambiguous` | `numeric_display_ambiguous` | はい |
| N35 | P1B1-035 | an unknown rounding method with fewer digits than printed | anomaly |  | draft_only | draft_only | `numeric_display_ambiguous` | `numeric_display_ambiguous` | はい |
| N36 | P1B1-036 | an unknown rounding method quoted verbatim | normal |  | ready | ready | （なし） | （なし） | はい |
| N37 | P1B1-037 | 0.04 percent shown as 0.0 percent | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N38 | P1B1-038 | 9999/10000 shown as 100.0 percent | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N39 | P1B1-039 | observed counts that disagree with the value | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N40 | P1B1-040 | n_eval that disagrees with the counts | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N41 | P1B1-041 | counts on a mean over runs | anomaly |  | blocked | blocked | `numeric_context_mismatch`, `numeric_fact_inconsistent` | `numeric_context_mismatch`, `numeric_fact_inconsistent` | はい |
| N42 | P1B1-042 | a ratio slot bound to the counts that is not the counts | anomaly |  | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N43 | P1B1-043 | a binding to a fact that is not there | anomaly |  | blocked | blocked | `numeric_source_not_found` | `numeric_source_not_found` | はい |
| N44 | P1B1-044 | a binding to a fact the claim does not cite | anomaly |  | blocked | blocked | `numeric_source_not_cited` | `numeric_source_not_cited` | はい |
| N45 | P1B1-045 | a displayed number with no binding | anomaly |  | draft_only | draft_only | `numeric_binding_missing` | `numeric_binding_missing` | はい |
| N46 | P1B1-046 | a binding to a slot that does not exist | anomaly |  | blocked | blocked | `numeric_binding_unknown_slot` | `numeric_binding_unknown_slot` | はい |
| N47 | P1B1-047 | a condition of the fact that is not known | anomaly |  | draft_only | draft_only | `numeric_condition_unknown` | `numeric_condition_unknown` | はい |
| N48 | P1B1-048 | a condition that is legitimately not applicable | normal |  | ready | ready | （なし） | （なし） | はい |
| N49 | P1B1-049 | an own experiment said to be an original report | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N50 | P1B1-050 | a scale conversion that is not in the closed list | anomaly |  | blocked | blocked | `unsupported_numeric_rule` | `unsupported_numeric_rule` | はい |
| N51 | P1B1-051 | the binding names an older version without a recorded history | anomaly |  | draft_only | draft_only | `numeric_source_version_unverified` | `numeric_source_version_unverified` | はい |
| N52 | P1B1-052 | the binding names an older version and the lineage records that fact | normal |  | ready | ready | （なし） | （なし） | はい |
| N53 | P1B1-053 | the displayed number cannot be rendered: no number mismatch is invented | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N54 | P1B1-054 | an old flag instead of display_unit is not accepted | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N55 | P1B1-055 | the binding names observed counts that the fact does not have | anomaly |  | draft_only | draft_only | `numeric_fact_incomplete` | `numeric_fact_incomplete` | はい |
| N56 | P1B1-056 | one observation reported twice with different values (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N57 | P1B1-057 | the contradiction stays when the citation is removed (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N58 | P1B1-058 | the contradiction stays when a third fact is bound instead (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | はい |
| N59 | P1B1-059 | the contradiction stays when the elements are listed in another order (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N60 | P1B1-060 | the contradiction stays under independent approvals (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N61 | P1B1-061 | the contradiction stays when a best_of_runs selection is declared (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | はい |
| N62 | P1B1-062 | a contradiction about another estimand does not stop an unrelated claim (A-63) | normal |  | ready | ready | （なし） | （なし） | はい |
| N63 | P1B1-063 | a fact is moved to another split under the same id without a record (A-64) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N64 | P1B1-064 | the same move with a recorded relevance change (A-64) | normal |  | ready | ready | （なし） | （なし） | はい |
| N65 | P1B1-065 | a duplicate registration retired with a record (A-64) | normal |  | ready | ready | （なし） | （なし） | はい |
| N66 | P1B1-066 | a retired fact is bound (A-64) | anomaly |  | blocked | blocked | `numeric_source_retired` | `numeric_source_retired` | はい |
| N67 | P1B1-067 | a resolution after the approval leaves the approval pending (A-64) | anomaly |  | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| N68 | P1B1-068 | a resolution after an independent approval cannot be judged away (A-64) | anomaly |  | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| N69 | P1B1-069 | a resolution of a row that is not in the register (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N70 | P1B1-070 | a resolution that corrects a fact to itself (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N71 | P1B1-071 | a correction without a correction target (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N72 | P1B1-072 | a correction to a row that does not exist (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N73 | P1B1-073 | two resolutions of one row: none is applied, the contradiction stays (A-64, A-73) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N74 | P1B1-074 | corrections that form a cycle: every member is invalid, the contradiction stays (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N75 | P1B1-075 | a retired fact id is used again in a later version (A-64) | anomaly |  | blocked | blocked | `numeric_source_retired` | `numeric_source_retired` | はい |
| N76 | P1B1-321 | a retired fact id is reused for another content in a later version (A-64, A-97) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_value_mismatch` | `evidence_resolution_invalid`, `numeric_value_mismatch` | はい |
| N77 | P1B1-076 | a fact that is not in the trusted register (A-64) | anomaly |  | blocked | blocked | `evidence_register_entry_missing` | `evidence_register_entry_missing` | はい |
| N78 | P1B1-077 | a register row with another digest for the same version (A-64) | anomaly |  | blocked | blocked | `evidence_register_conflict` | `evidence_register_conflict` | はい |
| N79 | P1B1-078 | the same observation registered twice under two ids (A-65) | normal |  | ready | ready | （なし） | （なし） | はい |
| N80 | P1B1-079 | equal values of two runs that might be one observation are only recorded (A-65, D-4) | normal |  | ready | ready | （なし） | （なし） | はい |
| N81 | P1B1-080 | other values of two runs that might be one observation hold the claim (A-65) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N82 | P1B1-081 | an exact value and a rounded value of one observation are compatible (A-65) | normal |  | ready | ready | （なし） | （なし） | はい |
| N83 | P1B1-082 | an exact value outside the interval of the rounded value of one observation (A-65) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N84 | P1B1-083 | the same observation with different counts (A-65) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N85 | P1B1-084 | two runs with different values and no selection disclosed (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N86 | P1B1-085 | an uncited run with another value still needs a disclosure (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N87 | P1B1-086 | declared the only result while another run exists (A-66) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N88 | P1B1-087 | best of two runs with both runs registered and the maximum reported (A-66) | normal |  | ready | ready | （なし） | （なし） | はい |
| N89 | P1B1-088 | best of three runs when two are registered (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N90 | P1B1-089 | best of one run when two are registered (A-66): k below 2 is no selection, and the registered runs still say so | anomaly |  | blocked | blocked | `numeric_selection_conflict`, `template_slot_invalid` | `numeric_selection_conflict`, `template_slot_invalid` | はい |
| N91 | P1B1-090 | best of two runs but the reported value is not the maximum (A-66) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N92 | P1B1-091 | best of runs with no run group (A-66) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N93 | P1B1-092 | a preselection declared by name does not lift the hold (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N94 | P1B1-093 | a mean over 3 runs with the 3 single runs registered (A-66, A-78) | normal |  | ready | ready | （なし） | （なし） | はい |
| N95 | P1B1-094 | a mean over 3 runs with no single run registered (A-78; the old normal control) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N96 | P1B1-095 | a mean over 3 runs with one single run registered (A-78) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N97 | P1B1-096 | a mean over 3 runs with 4 single runs registered (A-78) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N98 | P1B1-097 | a mean that lies outside its runs (A-78) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N99 | P1B1-098 | a maximum that is the maximum of its 3 runs (A-78) | normal |  | ready | ready | （なし） | （なし） | はい |
| N100 | P1B1-099 | a maximum that is not the maximum of its runs (A-78) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N101 | P1B1-100 | a minimum that is not the minimum of its runs (A-78) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N102 | P1B1-101 | a minimum that is the minimum of its runs (A-78) | normal |  | ready | ready | （なし） | （なし） | はい |
| N103 | P1B1-102 | a mean over 3 runs whose single runs were made under another protocol (A-78) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N104 | P1B1-103 | the same run registered twice does not make the 3 constituent runs (A-77, A-78) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N105 | P1B1-104 | two populations, the sentence does not say which (A-67) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N106 | P1B1-105 | two populations, the sentence names the one it is about (A-67) | normal |  | ready | ready | （なし） | （なし） | はい |
| N107 | P1B1-106 | the sentence names a population the fact is not about (A-67) | anomaly |  | blocked | blocked | `numeric_context_mismatch` | `numeric_context_mismatch` | はい |
| N108 | P1B1-107 | free-text claim judged by a person (original construction) [P1a No.11] | twin_b | 11 | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N109 | P1B1-108 | plan template (original construction) [P1a No.15] | twin_b | 15 | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N110 | P1B1-109 | document changed (independent) (original construction) [P1a No.33] | twin_b | 33 | draft_only | draft_only | `approval_impact_pending`, `document_unclaimed_text`, `signature_not_applicable` | `approval_impact_pending`, `document_unclaimed_text`, `signature_not_applicable` | はい |
| N111 | P1B1-110 | document changed (self) (original construction) [P1a No.34] | twin_b | 34 | draft_only | draft_only | `approval_impact_pending`, `document_unclaimed_text` | `approval_impact_pending`, `document_unclaimed_text` | はい |
| N112 | P1B1-111 | free-text claim without approval (original construction) [P1a No.59] | twin_b | 59 | draft_only | draft_only | `approval_missing`, `human_judgment_required`, `unsupported_free_text` | `approval_missing`, `human_judgment_required`, `unsupported_free_text` | はい |
| N113 | P1B1-112 | causal claim needs rules that are not implemented (original construction) [P1a No.81] | twin_b | 81 | blocked | blocked | `claim_template_mismatch`, `unsupported_rule_required` | `claim_template_mismatch`, `unsupported_rule_required` | はい |
| N114 | P1B1-113 | comparison claim needs rules that are not implemented (original construction) [P1a No.82] | twin_b | 82 | blocked | blocked | `claim_template_mismatch`, `unsupported_rule_required` | `claim_template_mismatch`, `unsupported_rule_required` | はい |
| N115 | P1B1-114 | unknown claim type (original construction) [P1a No.86] | twin_b | 86 | blocked | blocked | `claim_template_mismatch`, `unsupported_claim_type` | `claim_template_mismatch`, `unsupported_claim_type` | はい |
| N116 | P1B1-115 | document change judged no_impact is not enough (independent) (original construction) [P1a No.123] | twin_b | 123 | blocked | blocked | `approval_impact_pending`, `document_span_invalid`, `signature_not_applicable` | `approval_impact_pending`, `document_span_invalid`, `signature_not_applicable` | はい |
| N117 | P1B1-116 | document change judged no_impact is not enough (self) (original construction) [P1a No.124] | twin_b | 124 | blocked | blocked | `approval_impact_pending`, `document_span_invalid` | `approval_impact_pending`, `document_span_invalid` | はい |
| N118 | P1B1-117 | C element present, no claim record (original construction) [P1a No.140] | twin_b | 140 | blocked | blocked | `document_unclaimed_text`, `structural_conflict` | `document_unclaimed_text`, `structural_conflict` | はい |
| N119 | P1B1-118 | two claim records for one C element (original construction) [P1a No.141] | twin_b | 141 | blocked | blocked | `document_claim_text_missing`, `structural_conflict` | `document_claim_text_missing`, `structural_conflict` | はい |
| N120 | P1B1-119 | pseudo items with other digests in an old and a new approval are history (original construction) [P1a No.287] | twin_b | 287 | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N121 | P1B1-120 | a document that states the claim sentence and a bibliography number outside the claim spans | anomaly |  | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N122 | P1B1-121 | a document with whitespace and line breaks around the claim sentence | normal |  | ready | ready | （なし） | （なし） | はい |
| N123 | P1B1-122 | the claim sentence is contained in the document but its span covers more | anomaly |  | blocked | blocked | `document_claim_text_missing` | `document_claim_text_missing` | はい |
| N124 | P1B1-123 | a document whose claim sentence says 61.0% while the claim says 74.8% | anomaly |  | blocked | blocked | `document_claim_text_missing` | `document_claim_text_missing` | はい |
| N125 | P1B1-124 | a span with a wrong digest | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N126 | P1B1-125 | a span outside the text | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N127 | P1B1-126 | two spans that overlap | anomaly |  | blocked | blocked | `document_claim_text_missing`, `document_span_invalid`, `structural_conflict` | `document_claim_text_missing`, `document_span_invalid`, `structural_conflict` | はい |
| N128 | P1B1-127 | a claim with no span in the document | anomaly |  | blocked | blocked | `document_claim_text_missing`, `document_unclaimed_text` | `document_claim_text_missing`, `document_unclaimed_text` | はい |
| N129 | P1B1-128 | a span for a claim that does not exist | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N130 | P1B1-129 | full-width spaces before the claim sentence: positions are code points, not bytes | normal |  | ready | ready | （なし） | （なし） | はい |
| N131 | P1B1-130 | a claim sentence that cannot be rendered: the document structure is not evaluated | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N132 | P1B1-131 | a procedural free text classified as a pointer and judged | normal |  | ready | ready | （なし） | （なし） | はい |
| N133 | P1B1-132 | a procedural free text classified and judged by an independent person | normal |  | ready | ready | （なし） | （なし） | はい |
| N134 | P1B1-133 | a procedural free text without a class | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N135 | P1B1-134 | a procedural free text whose class nobody judged | anomaly |  | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| N136 | P1B1-135 | a procedural free text with a class outside the closed list | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N137 | P1B1-136 | a scientific free text is never machine-confirmed by an approval | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N138 | P1B1-137 | a scientific free text classified as a pointer is still held | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N139 | P1B1-138 | a free-text class on a claim that has a template | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N140 | P1B1-139 | a plan statement for a descriptive estimate | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N141 | P1B1-140 | a value statement for a procedural report | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N142 | P1B1-141 | percent rendering of a ratio (original construction) [P1a No.16] | twin_b | 16 | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N143 | P1B1-142 | joint condition violated (self) (original construction) [P1a No.70] | twin_b | 70 | blocked | blocked | `evidence_change_unrecorded`, `joint_condition_violated`, `numeric_context_mismatch` | `evidence_change_unrecorded`, `joint_condition_violated`, `numeric_context_mismatch` | はい |
| N144 | P1B1-143 | literature report resting on own experiment only (original construction) [P1a No.77] | twin_b | 77 | blocked | blocked | `numeric_source_mode_mismatch`, `structural_conflict` | `numeric_source_mode_mismatch`, `structural_conflict` | はい |
| N145 | P1B1-144 | literature report and causal claim together keep both frames (original construction) [P1a No.83] | twin_b | 83 | blocked | blocked | `numeric_source_mode_mismatch`, `structural_conflict`, `unsupported_rule_required` | `numeric_source_mode_mismatch`, `structural_conflict`, `unsupported_rule_required` | はい |
| N146 | P1B1-145 | a cited element changed after the document approval (original construction) [P1a No.137] | twin_b | 137 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_selection_undisclosed` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_selection_undisclosed` | はい |
| N147 | P1B1-146 | a cited element changed (independent) (original construction) [P1a No.138] | twin_b | 138 | blocked | blocked | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_selection_undisclosed`, `signature_not_applicable` | `approval_impact_pending`, `evidence_change_unrecorded`, `numeric_selection_undisclosed`, `signature_not_applicable` | はい |
| N148 | P1B1-147 | a published value with a recorded check that agrees | normal |  | ready | ready | （なし） | （なし） | はい |
| N149 | P1B1-148 | a published value checked by a non-author in an independent case | normal |  | ready | ready | （なし） | （なし） | はい |
| N150 | P1B1-149 | a secondary citation with a recorded check that agrees, quoted as an original report (A-74) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N151 | P1B1-150 | a secondary citation with a recorded check, quoted as a secondary source | normal |  | ready | ready | （なし） | （なし） | はい |
| N152 | P1B1-151 | an author summary with a recorded check, quoted as an author summary | normal |  | ready | ready | （なし） | （なし） | はい |
| N153 | P1B1-152 | a figure reading with a recorded check, quoted as a figure reading | normal |  | ready | ready | （なし） | （なし） | はい |
| N154 | P1B1-153 | an author summary and a figure reading quoted as original reports (A-74) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N155 | P1B1-154 | a primary text quoted as a secondary report (A-74) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N156 | P1B1-155 | a secondary citation that names its primary fact, registered as a primary text (A-74) | normal |  | ready | ready | （なし） | （なし） | はい |
| N157 | P1B1-156 | a secondary citation naming a primary fact that is not registered (A-74) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N158 | P1B1-157 | an own experiment with evidence_basis literature (A-74) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N159 | P1B1-158 | a literature fact bound by an own-experiment descriptive estimate (A-74) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N160 | P1B1-159 | a published value declared but never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N161 | P1B1-160 | a secondary citation never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N162 | P1B1-161 | an author summary never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N163 | P1B1-162 | a figure reading never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N164 | P1B1-163 | a check recorded as withdrawn | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N165 | P1B1-164 | a check recorded as disagreeing | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N166 | P1B1-165 | a check made by an author in an independent case | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N167 | P1B1-166 | a check record that is not among the citations | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N168 | P1B1-167 | a check record that names another content of the fact | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N169 | P1B1-168 | a check record for another locator than the fact's | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N170 | P1B1-169 | a published value bound to a sentence that says own experiment | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N171 | P1B1-170 | the trusted minimum rules version is above the input's | anomaly |  | blocked | blocked | `rules_version_below_trusted` | `rules_version_below_trusted` | はい |
| N172 | P1B1-171 | a ready P1a input is not submittable | anomaly |  | blocked | blocked | `legacy_input_not_submittable` | `legacy_input_not_submittable` | はい |
| N173 | P1B1-172 | an approval of the old rules version | anomaly |  | draft_only | draft_only | `approval_rules_version_changed` | `approval_rules_version_changed` | はい |
| N174 | P1B1-173 | two exact values of one observation that differ (A-50) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N175 | P1B1-174 | one run id with another seed: it is not known whether it is one observation (A-50) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N176 | P1B1-175 | no claim and a text of 99.99%, claim_spans absent (self_confirmed) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N177 | P1B1-176 | no claim and a text of 99.99%, claim_spans null (self_confirmed) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N178 | P1B1-177 | no claim and a text of 99.99%, claim_spans not a list (self_confirmed) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N179 | P1B1-178 | no claim and a text of 99.99%, claim_spans an empty list (self_confirmed) (A-71) | anomaly |  | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N180 | P1B1-179 | no claim and an empty document (self_confirmed) (A-71) | normal |  | ready | ready | （なし） | （なし） | はい |
| N181 | P1B1-180 | no claim and a document of white space only (self_confirmed) (A-71) | normal |  | ready | ready | （なし） | （なし） | はい |
| N182 | P1B1-181 | no claim and a text of 99.99%, claim_spans absent (independent) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N183 | P1B1-182 | no claim and a text of 99.99%, claim_spans null (independent) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N184 | P1B1-183 | no claim and a text of 99.99%, claim_spans not a list (independent) (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N185 | P1B1-184 | no claim and a text of 99.99%, claim_spans an empty list (independent) (A-71) | anomaly |  | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N186 | P1B1-185 | no claim and an empty document (independent) (A-71) | normal |  | ready | ready | （なし） | （なし） | はい |
| N187 | P1B1-186 | no claim and a document of white space only (independent) (A-71) | normal |  | ready | ready | （なし） | （なし） | はい |
| N188 | P1B1-187 | the document text is not a string (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N189 | P1B1-188 | a claim and a document without claim_spans (A-71) | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N190 | P1B1-189 | a broken sentence and a document without claim_spans (A-71, A-81) | anomaly |  | blocked | blocked | `document_span_invalid`, `template_slot_invalid` | `document_span_invalid`, `template_slot_invalid` | はい |
| N191 | P1B1-190 | a broken sentence and a span beyond the text: the span is still judged (A-81) | anomaly |  | blocked | blocked | `document_span_invalid`, `template_slot_invalid` | `document_span_invalid`, `template_slot_invalid` | はい |
| N192 | P1B1-191 | a broken sentence and a literature source role that does not fit: both are reported (A-81) | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch`, `template_slot_invalid` | `numeric_source_mode_mismatch`, `template_slot_invalid` | はい |
| N193 | P1B1-192 | three anomalies: a broken sentence, a withdrawn check and a span beyond the text (A-81) | anomaly |  | blocked | blocked | `document_span_invalid`, `numeric_source_unverified`, `template_slot_invalid` | `document_span_invalid`, `numeric_source_unverified`, `template_slot_invalid` | はい |
| N194 | P1B1-193 | the same three with the sentence repaired: the other two remain (A-81) | anomaly |  | blocked | blocked | `document_span_invalid`, `numeric_source_unverified` | `document_span_invalid`, `numeric_source_unverified` | はい |
| N195 | P1B1-194 | an element rolled back to a saved version while the register keeps the newer row (self_confirmed) (A-72) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_version_rollback` | `evidence_change_unrecorded`, `evidence_version_rollback` | はい |
| N196 | P1B1-195 | an element rolled back to a saved version while the register keeps the newer row (independent) (A-72) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_version_rollback` | `evidence_change_unrecorded`, `evidence_version_rollback` | はい |
| N197 | P1B1-196 | a contradiction removed by changing the value only, without a record (self_confirmed) (A-72) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N198 | P1B1-197 | the same change with a recorded correction of the old row (self_confirmed) (A-72) | normal |  | ready | ready | （なし） | （なし） | はい |
| N199 | P1B1-198 | a contradiction removed by changing the value only, without a record (independent) (A-72) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N200 | P1B1-199 | the same change with a recorded correction of the old row (independent) (A-72) | normal |  | ready | ready | （なし） | （なし） | はい |
| N201 | P1B1-200 | a change of a note only leaves the facts and the register as they were (A-72) | normal |  | ready | ready | （なし） | （なし） | はい |
| N202 | P1B1-201 | a correction to a fact that is retired itself: the correction is not applied, the contradiction stays (A-72) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N203 | P1B1-202 | one resolution id for two retirements (A-73) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N204 | P1B1-203 | a retirement and a self-referencing correction of one fact, retired first (A-73) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N205 | P1B1-204 | a retirement and a self-referencing correction of one fact, selfref first (A-73) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N206 | P1B1-205 | the lineage of version 1 gives the fact the digest of the current one, the register says otherwise (A-73) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_version_unverified` | `evidence_change_unrecorded`, `lineage_inconsistent`, `numeric_source_version_unverified` | はい |
| N207 | P1B1-206 | two lineage rows for one fact, the right row first (A-73) | anomaly |  | blocked | blocked | `lineage_inconsistent`, `numeric_source_version_unverified` | `lineage_inconsistent`, `numeric_source_version_unverified` | はい |
| N208 | P1B1-207 | two lineage rows for one fact, the wrong row first (A-73) | anomaly |  | blocked | blocked | `lineage_inconsistent`, `numeric_source_version_unverified` | `lineage_inconsistent`, `numeric_source_version_unverified` | はい |
| N209 | P1B1-208 | one fact listed twice with the same digest in a lineage row (A-73) | anomaly |  | blocked | blocked | `lineage_inconsistent`, `numeric_source_version_unverified` | `lineage_inconsistent`, `numeric_source_version_unverified` | はい |
| N210 | P1B1-209 | a complete lineage that agrees with the register: an older version may be bound (A-73) | normal |  | ready | ready | （なし） | （なし） | はい |
| N211 | P1B1-210 | an exact 74.84 percent of 100 items: no whole number of successes (A-75) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N212 | P1B1-211 | an exact 74.84 percent of 10000 items (A-75) | normal |  | ready | ready | （なし） | （なし） | はい |
| N213 | P1B1-212 | a rounded 74.8 percent of 100 items: 75 successes would print as 75.0 (A-75) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N214 | P1B1-213 | a rounded 74.8 percent of 1000 items: 748 successes (A-75) | normal |  | ready | ready | （なし） | （なし） | はい |
| N215 | P1B1-214 | a binary precision of 30 out of 40 predicted positives among 100 evaluated items (A-75) | normal |  | ready | ready | （なし） | （なし） | はい |
| N216 | P1B1-215 | a binary recall of 30 out of 40 actual positives among 100 evaluated items (A-75) | normal |  | ready | ready | （なし） | （なし） | はい |
| N217 | P1B1-216 | a binary precision with more predicted positives than evaluated items (A-75) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N218 | P1B1-217 | precision with the variant standard is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N219 | P1B1-218 | precision binary without a positive class is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N220 | P1B1-219 | recall with the variant standard is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N221 | P1B1-220 | recall binary without a positive class is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N222 | P1B1-221 | f1 with the variant standard is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N223 | P1B1-222 | f1 binary without a positive class is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N224 | P1B1-223 | accuracy with the variant macro is not a thing (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N225 | P1B1-224 | a binary recall names its positive class in the fact, the sentence and the key (A-76) | normal |  | ready | ready | （なし） | （なし） | はい |
| N226 | P1B1-225 | the sentence names another positive class than the fact (A-76) | anomaly |  | blocked | blocked | `numeric_context_mismatch` | `numeric_context_mismatch` | はい |
| N227 | P1B1-226 | a dataset version 'unspecified' is a state word, not an identifier (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N228 | P1B1-227 | a state word with other separators is refused as well (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N229 | P1B1-228 | a condition given as a bare word is not accepted: the state is stated by kind (A-76) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N230 | P1B1-229 | an unknown condition is held and a not-applicable one is allowed (A-76) | anomaly |  | draft_only | draft_only | `numeric_condition_unknown` | `numeric_condition_unknown` | はい |
| N231 | P1B1-230 | a concrete dataset version and population (A-76) | normal |  | ready | ready | （なし） | （なし） | はい |
| N232 | P1B1-231 | best of 3 runs with two real runs and the second registered twice, in the same element (A-77) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N233 | P1B1-232 | best of 2 runs with two real runs and a duplicate registration (element) (A-77) | normal |  | ready | ready | （なし） | （なし） | はい |
| N234 | P1B1-233 | best of 3 runs with two real runs and the second registered again in another element (A-77) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N235 | P1B1-234 | best of 2 runs with two real runs and a duplicate registration (another element) (A-77) | normal |  | ready | ready | （なし） | （なし） | はい |
| N236 | P1B1-235 | a printed 74.8 shown as 74.80 (A-79) | anomaly |  | blocked | blocked | `numeric_precision_overstated` | `numeric_precision_overstated` | はい |
| N237 | P1B1-236 | a rounded value with display_places_max 0 shown with one decimal (A-79) | anomaly |  | blocked | blocked | `numeric_precision_overstated` | `numeric_precision_overstated` | はい |
| N238 | P1B1-237 | the same value shown without decimals, within display_places_max 0 (A-79) | normal |  | ready | ready | （なし） | （なし） | はい |
| N239 | P1B1-238 | 7485/10000 and a reported 74.8: the even rounding (A-80) | normal |  | ready | ready | （なし） | （なし） | はい |
| N240 | P1B1-239 | 7485/10000 and a reported 74.9: not what the rounding gives (A-80) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N241 | P1B1-240 | 7495/10000 and a reported 75.0: the even rounding (A-80) | normal |  | ready | ready | （なし） | （なし） | はい |
| N242 | P1B1-241 | 7495/10000 and a reported 74.9 (A-80) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N243 | P1B1-242 | an exact 74.79 and a truncated 74.8 of one observation (A-80) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N244 | P1B1-243 | an exact 74.85 and a truncated 74.8 of one observation (A-80) | normal |  | ready | ready | （なし） | （なし） | はい |
| N245 | P1B1-244 | an exact 74.85 and a truncation of an unknown rounding rule: no half-step is assumed (A-80) | normal |  | ready | ready | （なし） | （なし） | はい |
| N246 | P1B1-245 | two rounded values of one observation whose intervals only touch at an excluded end (A-80) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N247 | P1B1-246 | the same two values, rounded half to even with 74.8 even: the touching end belongs to 74.8 only (A-80) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N248 | P1B1-247 | the same two values with an unspecified tie rule: they may be one value (A-80) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N249 | P1B1-436 | 74.8 and 74.81 with an unspecified tie rule: one observation, an inner common value (A-80, A-114) | normal |  | ready | ready | （なし） | （なし） | はい |
| N250 | P1B1-248 | 74.8 and 74.84 and nothing says they are one observation (A-80) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N251 | P1B1-249 | best of 2 runs, the bound 74.84 and the other run 74.83 (self_confirmed) (A-83) | normal |  | ready | ready | （なし） | （なし） | はい |
| N252 | P1B1-250 | best of 2 runs, the bound 74.84 and the other run 74.84 (self_confirmed) (A-83) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N253 | P1B1-251 | best of 2 runs, the bound 74.84 and the other run 74.85 (self_confirmed) (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N254 | P1B1-252 | best of 2 runs, the bound 74.84 and the other run 74.86 (self_confirmed) (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N255 | P1B1-253 | best of 2 runs, the bound 74.84 and the other run 74.83 (independent) (A-83) | normal |  | ready | ready | （なし） | （なし） | はい |
| N256 | P1B1-254 | best of 2 runs, the bound 74.84 and the other run 74.84 (independent) (A-83) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N257 | P1B1-255 | best of 2 runs, the bound 74.84 and the other run 74.85 (independent) (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N258 | P1B1-256 | best of 2 runs, the bound 74.84 and the other run 74.86 (independent) (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N259 | P1B1-257 | an odd last digit: the bound 74.85 above the other run 74.84 (A-83) | normal |  | ready | ready | （なし） | （なし） | はい |
| N260 | P1B1-258 | an odd last digit: the bound 74.85 below the other run 74.86 (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N261 | P1B1-259 | two exact values: the bound 74.84 below the other run 74.85 (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N262 | P1B1-260 | rounded away from zero: the bound 74.84 and the other run 74.85 meet at an end that belongs to 74.85 only (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N263 | P1B1-261 | an unspecified tie rule: the bound 74.84 and the other run 74.85 may be one value, the order is undecidable (A-83) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N264 | P1B1-262 | truncated values: the bound 74.84 and the other run 74.85 do not meet (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N265 | P1B1-263 | an unknown rounding: the bound 74.84 and the other run 74.85 overlap (A-83) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N266 | P1B1-264 | the same reported value twice: the true order is not known (A-83, A-93) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N267 | P1B1-322 | the same EXACT value twice: a true tie, both are best (self_confirmed) (A-93) | normal |  | ready | ready | （なし） | （なし） | はい |
| N268 | P1B1-323 | the same EXACT value twice: a true tie, both are best (independent) (A-93) | normal |  | ready | ready | （なし） | （なし） | はい |
| N269 | P1B1-265 | near zero: the bound 0.00 below the other run 0.01 (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N270 | P1B1-266 | near one hundred: the bound 100.00 above the other run 99.99 (A-83) | normal |  | ready | ready | （なし） | （なし） | はい |
| N271 | P1B1-267 | near one hundred: the bound 99.99 below the other run 100.00 (A-83) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N272 | P1B1-268 | a constituent run of 61.00 with counts 98/100 (self_confirmed) (A-84) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent`, `numeric_selection_conflict` | `numeric_fact_inconsistent`, `numeric_selection_conflict` | はい |
| N273 | P1B1-269 | a constituent run of exact 61.23 over 100 items (self_confirmed) (A-84) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N274 | P1B1-270 | a constituent run under another protocol is no member (self_confirmed) (A-84) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N275 | P1B1-271 | a constituent run of 61.00 with counts 98/100 (independent) (A-84) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent`, `numeric_selection_conflict` | `numeric_fact_inconsistent`, `numeric_selection_conflict` | はい |
| N276 | P1B1-272 | a constituent run of exact 61.23 over 100 items (independent) (A-84) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N277 | P1B1-273 | a constituent run under another protocol is no member (independent) (A-84) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N278 | P1B1-274 | a maximum over two runs, one with counts that contradict its value (A-84) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent`, `numeric_selection_conflict` | `numeric_fact_inconsistent`, `numeric_selection_conflict` | はい |
| N279 | P1B1-275 | a maximum over two sound runs (A-84) | normal |  | ready | ready | （なし） | （なし） | はい |
| N280 | P1B1-276 | best of 2 runs, the bound run registered a second time (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N281 | P1B1-277 | best of 2 runs, the other run registered a second time (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N282 | P1B1-278 | a maximum over two runs; the exact record of run 1 has the id A and the rounded one Z (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N283 | P1B1-279 | the same with the ids exchanged (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N284 | P1B1-280 | the same, the rounded record listed before the exact one, ids ('A', 'Z') (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N285 | P1B1-281 | the same, the rounded record listed before the exact one, ids ('Z', 'A') (A-85) | normal |  | ready | ready | （なし） | （なし） | はい |
| N286 | P1B1-282 | a printed 74.8 quoted as printed, original report (A-86) | normal |  | ready | ready | （なし） | （なし） | はい |
| N287 | P1B1-283 | the recomputed 74.84 from the counts quoted as the original report (A-86) | anomaly |  | blocked | blocked | `unsupported_numeric_rule` | `unsupported_numeric_rule` | はい |
| N288 | P1B1-284 | a secondary citation naming its primary fact, current and cited (A-87) | normal |  | ready | ready | （なし） | （なし） | はい |
| N289 | P1B1-285 | the cited primary measures another metric (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N290 | P1B1-286 | the cited primary is of another split (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N291 | P1B1-287 | the cited primary was retired (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N292 | P1B1-288 | the cited primary is not among the claim's citations (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N293 | P1B1-289 | a check dated before the evaluation (A-87) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N294 | P1B1-290 | a check dated after the evaluation (A-87) | anomaly |  | blocked | blocked | `approval_predates_record`, `numeric_source_record_mismatch` | `approval_predates_record`, `numeric_source_record_mismatch` | はい |
| N295 | P1B1-324 | a check dated 400, approvals given at 500 (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N296 | P1B1-325 | a check dated 500, approvals given at 500: the same time is allowed (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N297 | P1B1-326 | a check dated 501, approvals given at 500 (self_confirmed) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N298 | P1B1-327 | a check dated 999, approvals given at 500 (self_confirmed) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N299 | P1B1-328 | a check dated 999, approvals given afterwards at 999 (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N300 | P1B1-329 | a check dated 999, new approvals at 1000 next to the old ones at 500 (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N301 | P1B1-330 | a check dated 1001, after the evaluation, approvals given at 1000 (self_confirmed) (A-98) | anomaly |  | blocked | blocked | `approval_predates_record`, `numeric_source_record_mismatch` | `approval_predates_record`, `numeric_source_record_mismatch` | はい |
| N302 | P1B1-331 | a check dated 400, approvals given at 500 (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N303 | P1B1-332 | a check dated 500, approvals given at 500: the same time is allowed (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N304 | P1B1-333 | a check dated 501, approvals given at 500 (independent) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N305 | P1B1-334 | a check dated 999, approvals given at 500 (independent) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N306 | P1B1-335 | a check dated 999, approvals given afterwards at 999 (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N307 | P1B1-336 | a check dated 999, new approvals at 1000 next to the old ones at 500 (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N308 | P1B1-337 | a check dated 1001, after the evaluation, approvals given at 1000 (independent) (A-98) | anomaly |  | blocked | blocked | `approval_predates_record`, `numeric_source_record_mismatch` | `approval_predates_record`, `numeric_source_record_mismatch` | はい |
| N309 | P1B1-338 | a retirement recorded at 900, approvals given at 500 (self_confirmed) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N310 | P1B1-339 | a retirement recorded at 400, approvals given at 500 (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N311 | P1B1-340 | a retirement recorded at 900, approvals given afterwards at 950 (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N312 | P1B1-341 | a later retirement of an unrelated fact does not touch the approvals (self_confirmed) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N313 | P1B1-342 | a retirement recorded at 900, approvals given at 500 (independent) (A-98) | anomaly |  | draft_only | draft_only | `approval_predates_record` | `approval_predates_record` | はい |
| N314 | P1B1-343 | a retirement recorded at 400, approvals given at 500 (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N315 | P1B1-344 | a retirement recorded at 900, approvals given afterwards at 950 (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N316 | P1B1-345 | a later retirement of an unrelated fact does not touch the approvals (independent) (A-98) | normal |  | ready | ready | （なし） | （なし） | はい |
| N317 | P1B1-291 | a check record without checked_at (A-87) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N318 | P1B1-292 | a duplicated register row, the sound row first: the same stop reasons (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N319 | P1B1-293 | a duplicated register row, the unsound row first: the same stop reasons (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N320 | P1B1-294 | a register key listed three times, two of them identical, order (0, 1, 2) (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N321 | P1B1-295 | a register key listed three times, two of them identical, order (1, 0, 2) (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N322 | P1B1-296 | a register key listed three times, two of them identical, order (2, 1, 0) (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_register_conflict`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N323 | P1B1-297 | a register row repeated unchanged (A-88) | anomaly |  | blocked | blocked | `evidence_register_conflict` | `evidence_register_conflict` | はい |
| N324 | P1B1-298 | an in-place change of E2 explained by a correction to an unrelated fact E3 (A-89) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_resolution_invalid` | `evidence_change_unrecorded`, `evidence_resolution_invalid` | はい |
| N325 | P1B1-299 | a legitimate correction to version 2, then a note-only version 3 (A-89) | normal |  | ready | ready | （なし） | （なし） | はい |
| N326 | P1B1-300 | a secondary_citation changed to a primary text in place, without a record (A-89) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N327 | P1B1-301 | a author_summary changed to a primary text in place, without a record (A-89) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N328 | P1B1-302 | a figure_reading changed to a primary text in place, without a record (A-89) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N329 | P1B1-303 | the k of a registered maximum changed from 2 to 3 without a record (A-89) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N330 | P1B1-304 | one observation: counts 7481/10000 printed 74.8, and an exact 74.84 (A-90) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N331 | P1B1-305 | one observation: counts 7484/10000 printed 74.8, and an exact 74.84 (A-90) | normal |  | ready | ready | （なし） | （なし） | はい |
| N332 | P1B1-306 | one observation: counts 7485/10000 printed 74.8, and an exact 74.84 (A-90) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N333 | P1B1-346 | an input of the earlier schema refeval-input/2 that was ready is identified and not evaluated (A-99) | anomaly |  | blocked | blocked | `input_schema_superseded` | `input_schema_superseded` | はい |
| N334 | P1B1-307 | a note nested 10 lists deep inside an unrelated element (A-91) | normal |  | ready | ready | （なし） | （なし） | はい |
| N335 | P1B1-308 | a note nested 12 lists deep inside an unrelated element (A-91) | normal |  | ready | ready | （なし） | （なし） | はい |
| N336 | P1B1-309 | a note nested 13 lists deep inside an unrelated element (A-91) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N337 | P1B1-310 | a note nested 14 lists deep inside an unrelated element (A-91) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N338 | P1B1-311 | a note nested 15 lists deep inside an unrelated element (A-91) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N339 | P1B1-312 | a note nested 16 lists deep inside an unrelated element (A-91) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N340 | P1B1-313 | a note nested 18 lists deep inside an unrelated element (A-91) | anomaly |  | blocked | blocked | `input_invalid` | `input_invalid` | はい |
| N341 | P1B1-314 | one observation: 100 items and a record that needs more items for its exact value (A-90) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N342 | P1B1-315 | one observation: 100 items and a record whose exact value fits (A-90) | normal |  | ready | ready | （なし） | （なし） | はい |
| N343 | P1B1-316 | a cited primary with another version than the secondary citation names or says (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N344 | P1B1-317 | a cited primary with another content than the secondary citation names or says (A-87) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N345 | P1B1-318 | a cited primary with another value than the secondary citation names or says (A-87) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N346 | P1B1-319 | a correction to a row that no longer carries on (A-89) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N347 | P1B1-320 | exact counts 74.81 against a printed 74.8 of a record whose identity is not known (A-90) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N348 | P1B1-347 | three distinct runs, best of 2 (self_confirmed) (DOTS-1) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N349 | P1B1-348 | three distinct runs and an unknown bridge, best of 2 (self_confirmed, (0, 1, 2)) (DOTS-1) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N350 | P1B1-349 | three distinct runs and an unknown bridge, best of 2 (independent, (2, 1, 0)) (DOTS-1) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N351 | P1B1-350 | the only run (self_confirmed) (DOTS-3) | normal |  | ready | ready | （なし） | （なし） | はい |
| N352 | P1B1-351 | the only run, and an equal value of unknown identity (self_confirmed) (DOTS-3) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N353 | P1B1-352 | the only run, and an equal value of unknown identity (independent) (DOTS-3) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N354 | P1B1-353 | A corrected to B v1, a note-only v2 of B, B v2 retired (self_confirmed) (DOTS-5) | anomaly |  | draft_only | draft_only | `evidence_correction_unresolved` | `evidence_correction_unresolved` | はい |
| N355 | P1B1-354 | A corrected to B v1, a note-only v2 of B, B v2 retired (independent) (DOTS-5) | anomaly |  | draft_only | draft_only | `evidence_correction_unresolved` | `evidence_correction_unresolved` | はい |
| N356 | P1B1-355 | X approved, corrected to Y and back to X: the old approval does not come back (self_confirmed) (DOTS-7) | anomaly |  | draft_only | draft_only | `approval_impact_pending`, `approval_revoked` | `approval_impact_pending`, `approval_revoked` | はい |
| N357 | P1B1-356 | X approved, corrected to Y and back to X: the old approval does not come back (independent) (DOTS-7) | anomaly |  | draft_only | draft_only | `approval_impact_pending`, `approval_revoked`, `signature_not_applicable` | `approval_impact_pending`, `approval_revoked`, `signature_not_applicable` | はい |
| N358 | P1B1-357 | X, Y, X with the corrections recorded and approved again (self_confirmed) (DOTS-7) | normal |  | ready | ready | （なし） | （なし） | はい |
| N359 | P1B1-358 | X, Y, X with the corrections recorded and approved again (independent) (DOTS-7) | normal |  | ready | ready | （なし） | （なし） | はい |
| N360 | P1B1-359 | 74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all (self_confirmed, order (0, 1), cited True) (A-101) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N361 | P1B1-360 | 74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all (self_confirmed, order (1, 0), cited False) (A-101) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N362 | P1B1-361 | the same over 1000 items: 748 successes fit all (self_confirmed) (A-101) | normal |  | ready | ready | （なし） | （なし） | はい |
| N363 | P1B1-362 | best 66.7 over 3 items (2/3) next to 66.7 over 1000 (667/1000): the other is higher (self_confirmed) (A-103) | anomaly |  | blocked | blocked | `numeric_sample_size_differs`, `numeric_selection_conflict` | `numeric_sample_size_differs`, `numeric_selection_conflict` | はい |
| N364 | P1B1-363 | best 66.7 over 1000 next to 66.7 over 3: higher, but the samples differ (self_confirmed) (A-103) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N365 | P1B1-364 | best 74.8 over 5000 next to 74.8 over 4000: the order is not known (self_confirmed) (A-103) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs`, `numeric_selection_undisclosed` | `numeric_sample_size_differs`, `numeric_selection_undisclosed` | はい |
| N366 | P1B1-365 | 14.37 over 160 items, decimal nearest_even (23/160 = 14.375 rounds to 14.38) (self_confirmed) (A-105) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N367 | P1B1-366 | 14.37 over 160 items, rounding implementation not known: only the end 14.375 fits (self_confirmed) (A-105) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N368 | P1B1-367 | 14.38 over 160 items, nearest_even (self_confirmed) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N369 | P1B1-368 | 0.00 over 160 items, implementation not known (self_confirmed) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N370 | P1B1-369 | 100.00 over 160 items, implementation not known (self_confirmed) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N371 | P1B1-370 | primary 74.8, citation 74.84 (self_confirmed) (A-106) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N372 | P1B1-371 | primary 74.84, citation 74.8 (self_confirmed) (A-106) | normal |  | ready | ready | （なし） | （なし） | はい |
| N373 | P1B1-372 | precision 60/120 and n_eval 100, split over two records (self_confirmed) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N374 | P1B1-373 | precision 30/40 and n_eval 100, 75.0, split over two records (self_confirmed) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N375 | P1B1-374 | precision 60/120 and n_eval 100, in one record (self_confirmed) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N376 | P1B1-375 | precision 30/40 and n_eval 100, 75.0, in one record (self_confirmed) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N377 | P1B1-376 | recall 60/120 and n_eval 100, split over two records (self_confirmed) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N378 | P1B1-377 | recall 30/40 and n_eval 100, 75.0, split over two records (self_confirmed) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N379 | P1B1-378 | recall 60/120 and n_eval 100, in one record (self_confirmed) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N380 | P1B1-379 | recall 30/40 and n_eval 100, 75.0, in one record (self_confirmed) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N381 | P1B1-380 | mean 41.7 of 1/3 (33.3) and 2/3 (66.7) over 3 items (self_confirmed) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N382 | P1B1-381 | mean 49.9 of 1/3 (33.3) and 2/3 (66.7) over 3 items (self_confirmed) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N383 | P1B1-382 | mean 50.0 of 1/3 (33.3) and 2/3 (66.7) over 3 items (self_confirmed) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N384 | P1B1-383 | mean 45.0 of 2/10 and 8/10 (self_confirmed) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N385 | P1B1-384 | mean 50.0 of 2/10 and 8/10 (self_confirmed) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N386 | P1B1-385 | median 60.0 of 2/10, 5/10 and 8/10 (self_confirmed) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N387 | P1B1-386 | median 50.0 of 2/10, 5/10 and 8/10 (self_confirmed) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N388 | P1B1-387 | 74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all (independent, order (0, 1), cited True) (A-101) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N389 | P1B1-388 | 74.8 nearest_even, 74.8 truncate, 75 over 701 items: no whole success fits all (independent, order (1, 0), cited False) (A-101) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N390 | P1B1-389 | the same over 1000 items: 748 successes fit all (independent) (A-101) | normal |  | ready | ready | （なし） | （なし） | はい |
| N391 | P1B1-390 | best 66.7 over 3 items (2/3) next to 66.7 over 1000 (667/1000): the other is higher (independent) (A-103) | anomaly |  | blocked | blocked | `numeric_sample_size_differs`, `numeric_selection_conflict` | `numeric_sample_size_differs`, `numeric_selection_conflict` | はい |
| N392 | P1B1-391 | best 66.7 over 1000 next to 66.7 over 3: higher, but the samples differ (independent) (A-103) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N393 | P1B1-392 | best 74.8 over 5000 next to 74.8 over 4000: the order is not known (independent) (A-103) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs`, `numeric_selection_undisclosed` | `numeric_sample_size_differs`, `numeric_selection_undisclosed` | はい |
| N394 | P1B1-393 | 14.37 over 160 items, decimal nearest_even (23/160 = 14.375 rounds to 14.38) (independent) (A-105) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N395 | P1B1-394 | 14.37 over 160 items, rounding implementation not known: only the end 14.375 fits (independent) (A-105) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N396 | P1B1-395 | 14.38 over 160 items, nearest_even (independent) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N397 | P1B1-396 | 0.00 over 160 items, implementation not known (independent) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N398 | P1B1-397 | 100.00 over 160 items, implementation not known (independent) (A-105) | normal |  | ready | ready | （なし） | （なし） | はい |
| N399 | P1B1-398 | primary 74.8, citation 74.84 (independent) (A-106) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N400 | P1B1-399 | primary 74.84, citation 74.8 (independent) (A-106) | normal |  | ready | ready | （なし） | （なし） | はい |
| N401 | P1B1-400 | precision 60/120 and n_eval 100, split over two records (independent) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N402 | P1B1-401 | precision 30/40 and n_eval 100, 75.0, split over two records (independent) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N403 | P1B1-402 | precision 60/120 and n_eval 100, in one record (independent) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N404 | P1B1-403 | precision 30/40 and n_eval 100, 75.0, in one record (independent) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N405 | P1B1-404 | recall 60/120 and n_eval 100, split over two records (independent) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N406 | P1B1-405 | recall 30/40 and n_eval 100, 75.0, split over two records (independent) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N407 | P1B1-406 | recall 60/120 and n_eval 100, in one record (independent) (A-102) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N408 | P1B1-407 | recall 30/40 and n_eval 100, 75.0, in one record (independent) (A-102) | normal |  | ready | ready | （なし） | （なし） | はい |
| N409 | P1B1-408 | mean 41.7 of 1/3 (33.3) and 2/3 (66.7) over 3 items (independent) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N410 | P1B1-409 | mean 49.9 of 1/3 (33.3) and 2/3 (66.7) over 3 items (independent) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N411 | P1B1-410 | mean 50.0 of 1/3 (33.3) and 2/3 (66.7) over 3 items (independent) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N412 | P1B1-411 | mean 45.0 of 2/10 and 8/10 (independent) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N413 | P1B1-412 | mean 50.0 of 2/10 and 8/10 (independent) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N414 | P1B1-413 | median 60.0 of 2/10, 5/10 and 8/10 (independent) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N415 | P1B1-414 | median 50.0 of 2/10, 5/10 and 8/10 (independent) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N416 | P1B1-415 | a record of the same run without its seed: identity unknown (DOTS) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N417 | P1B1-416 | the seed recorded with a correction: the record is the same observation (self_confirmed) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N418 | P1B1-417 | the seed recorded with a correction: the record is the same observation (independent) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N419 | P1B1-418 | best of 2 runs, run 2 also reports another metric (balanced accuracy 90.00): still 2 runs (self_confirmed) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N420 | P1B1-419 | best of 2 runs, run 2 also reports another metric (balanced accuracy 90.00): still 2 runs (independent) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N421 | P1B1-420 | two different wrong records corrected to the same live fact: a legitimate merge (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N422 | P1B1-421 | a correction to another observation does not remove the original one (DOTS) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N423 | P1B1-422 | evidence of another core key added after the approvals (self_confirmed) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N424 | P1B1-423 | evidence of another core key added after the approvals (independent) (DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N425 | P1B1-424 | mean 50 of runs printed 20 and 80 over 1000 items each: every combination gives 50 (self_confirmed) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N426 | P1B1-425 | mean 50.0 of runs printed 20 and 80 over 1000 items each: only some combinations give 50.0 (self_confirmed) (A-104) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N427 | P1B1-426 | mean 52.0 of runs printed 20 and 80 over 1000 items each: no combination gives it (self_confirmed) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N428 | P1B1-427 | mean 50 of runs printed 20 and 80 over 1000 items each: every combination gives 50 (independent) (A-104) | normal |  | ready | ready | （なし） | （なし） | はい |
| N429 | P1B1-428 | mean 50.0 of runs printed 20 and 80 over 1000 items each: only some combinations give 50.0 (independent) (A-104) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N430 | P1B1-429 | mean 52.0 of runs printed 20 and 80 over 1000 items each: no combination gives it (independent) (A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N431 | P1B1-430 | mean 90.0 of runs printed 70.0 and 79.7 with no numbers of items: outside their range (A-78, A-104) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N432 | P1B1-431 | mean 75.0 of runs printed 70.0 and 79.7 with no numbers of items: not recomputed, held (A-104) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N433 | P1B1-432 | a mean over 99 runs cited from a primary mean over 2 runs (A-96) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch`, `required_check_unknown` | `numeric_source_record_mismatch`, `required_check_unknown` | はい |
| N434 | P1B1-433 | a mean over 2 runs cited from a primary mean over 2 runs: group_id is a local name (A-96) | anomaly |  | draft_only | draft_only | `numeric_source_unverified`, `required_check_unknown` | `numeric_source_unverified`, `required_check_unknown` | はい |
| N435 | P1B1-434 | a correction of another fact to a version that no longer carries on (A-89, DOTS) | normal |  | ready | ready | （なし） | （なし） | はい |
| N436 | P1B1-435 | a citation 74.9 (truncated) of a primary 75 over 701 items: not one measurement (A-106) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch`, `numeric_source_unverified` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch`, `numeric_source_unverified` | はい |
| N437 | P1B1-437 | E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 (self_confirmed, cited True) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | はい |
| N438 | P1B1-438 | E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 (self_confirmed, cited False) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | はい |
| N439 | P1B1-439 | E1 74.84; another run 74.84 over 100 items (impossible); no selection (self_confirmed, cited True) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N440 | P1B1-440 | E1 74.84; another run 74.84 over 100 items (impossible); no selection (self_confirmed, cited False) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N441 | P1B1-441 | the same, bound to the broken record (self_confirmed) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent`, `numeric_value_mismatch` | `numeric_fact_contradiction`, `numeric_fact_inconsistent`, `numeric_value_mismatch` | はい |
| N442 | P1B1-442 | E1 74.84; the same observation 74.84 with counts 7484/10000 (self_confirmed) (A-111) | normal |  | ready | ready | （なし） | （なし） | はい |
| N443 | P1B1-443 | E1 74.84; another run 74.84 over 10000 items (self_confirmed) (A-111) | normal |  | ready | ready | （なし） | （なし） | はい |
| N444 | P1B1-444 | mean 50.0 over 2 runs bound; the same aggregate recorded with k=99 (self_confirmed) (A-119) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N445 | P1B1-445 | mean 50.0 over 2 runs; another group's mean 50.0 over 99 runs (self_confirmed) (A-119) | normal |  | ready | ready | （なし） | （なし） | はい |
| N446 | P1B1-446 | the same with the citation over 10000 items (self_confirmed) (A-113) | normal |  | ready | ready | （なし） | （なし） | はい |
| N447 | P1B1-447 | (1) 14.37 unspecified over 160 items (self_confirmed) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N448 | P1B1-448 | (2) the same record with counts 23/160 (self_confirmed) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N449 | P1B1-449 | (3) n_eval 160, and an exact 14.375 with counts 23/160 of the same observation (self_confirmed) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N450 | P1B1-450 | (4) no n_eval, and an exact 14.375 of the same observation (self_confirmed) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N451 | P1B1-451 | (5) a mean 14.37 unspecified of exact 12.50 and 16.25 over 160 items each (self_confirmed) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N452 | P1B1-452 | 14.4 unspecified over 160 items: 23/160 is inside its interval (self_confirmed) (A-114) | normal |  | ready | ready | （なし） | （なし） | はい |
| N453 | P1B1-453 | a mean 14.4 unspecified of exact 12.50 and 16.25 over 160 items each (self_confirmed) (A-114) | normal |  | ready | ready | （なし） | （なし） | はい |
| N454 | P1B1-454 | E2 -> E3 v1 (at 200), E3 v1 -> E3 v2 (at 300), approvals at 500 (self_confirmed) (A-116) | normal |  | ready | ready | （なし） | （なし） | はい |
| N455 | P1B1-455 | E2 -> E3 v1, and the change of E3 is not recorded (self_confirmed) (A-116) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_correction_unresolved` | `evidence_change_unrecorded`, `evidence_correction_unresolved` | はい |
| N456 | P1B1-456 | E2 -> E3 v1 -> E3 v2, and E3 v2 is retired (self_confirmed) (A-116) | anomaly |  | draft_only | draft_only | `evidence_correction_unresolved` | `evidence_correction_unresolved` | はい |
| N457 | P1B1-457 | E2 -> E3 v2 directly, and E3 v1 -> E3 v2 (self_confirmed) (A-116) | normal |  | ready | ready | （なし） | （なし） | はい |
| N458 | P1B1-458 | the only run RUN-1 (seed unknown); RUN-2 seed 2 and RUN-3 seed 3 are two runs (self_confirmed) (A-117) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N459 | P1B1-459 | the only run RUN-1 (seed unknown); RUN-2 seed 2 may be the same run (self_confirmed) (A-117) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N460 | P1B1-460 | the only run RUN-1 (seed unknown), nothing else (self_confirmed) (A-117) | normal |  | ready | ready | （なし） | （なし） | はい |
| N461 | P1B1-461 | mean 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (self_confirmed, cited True) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N462 | P1B1-462 | mean 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (self_confirmed, cited False) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N463 | P1B1-463 | mean: the same, bound to the exact 50.04 (self_confirmed) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict`, `numeric_value_mismatch` | `numeric_selection_conflict`, `numeric_value_mismatch` | はい |
| N464 | P1B1-464 | mean 50.0 bound; the same aggregate recorded as exact 50.00 (self_confirmed) (A-112) | normal |  | ready | ready | （なし） | （なし） | はい |
| N465 | P1B1-465 | median 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (self_confirmed, cited True) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N466 | P1B1-466 | median 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (self_confirmed, cited False) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N467 | P1B1-467 | median: the same, bound to the exact 50.04 (self_confirmed) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict`, `numeric_value_mismatch` | `numeric_selection_conflict`, `numeric_value_mismatch` | はい |
| N468 | P1B1-468 | median 50.0 bound; the same aggregate recorded as exact 50.00 (self_confirmed) (A-112) | normal |  | ready | ready | （なし） | （なし） | はい |
| N469 | P1B1-469 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P1 (self_confirmed, swapped False) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N470 | P1B1-470 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P1 (self_confirmed, swapped True) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N471 | P1B1-471 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P2 (self_confirmed, swapped False) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N472 | P1B1-472 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P2 (self_confirmed, swapped True) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N473 | P1B1-473 | precision 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample (self_confirmed) (A-115) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N474 | P1B1-474 | precision 75.0 (30/40) and 50.0 (30/60), both over 100 items (self_confirmed) (A-115) | normal |  | ready | ready | （なし） | （なし） | はい |
| N475 | P1B1-475 | recall 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample (self_confirmed) (A-115) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N476 | P1B1-476 | recall 75.0 (30/40) and 50.0 (30/60), both over 100 items (self_confirmed) (A-115) | normal |  | ready | ready | （なし） | （なし） | はい |
| N477 | P1B1-477 | E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 (independent, cited True) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | はい |
| N478 | P1B1-478 | E1 74.84; the same observation 61.00 with counts 7484/10000; bound to E1 (independent, cited False) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | `numeric_fact_contradiction`, `numeric_fact_inconsistent` | はい |
| N479 | P1B1-479 | E1 74.84; another run 74.84 over 100 items (impossible); no selection (independent, cited True) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N480 | P1B1-480 | E1 74.84; another run 74.84 over 100 items (impossible); no selection (independent, cited False) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N481 | P1B1-481 | the same, bound to the broken record (independent) (A-111) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_fact_inconsistent`, `numeric_value_mismatch` | `numeric_fact_contradiction`, `numeric_fact_inconsistent`, `numeric_value_mismatch` | はい |
| N482 | P1B1-482 | E1 74.84; the same observation 74.84 with counts 7484/10000 (independent) (A-111) | normal |  | ready | ready | （なし） | （なし） | はい |
| N483 | P1B1-483 | E1 74.84; another run 74.84 over 10000 items (independent) (A-111) | normal |  | ready | ready | （なし） | （なし） | はい |
| N484 | P1B1-484 | mean 50.0 over 2 runs bound; the same aggregate recorded with k=99 (independent) (A-119) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N485 | P1B1-485 | mean 50.0 over 2 runs; another group's mean 50.0 over 99 runs (independent) (A-119) | normal |  | ready | ready | （なし） | （なし） | はい |
| N486 | P1B1-486 | the same with the citation over 10000 items (independent) (A-113) | normal |  | ready | ready | （なし） | （なし） | はい |
| N487 | P1B1-487 | (1) 14.37 unspecified over 160 items (independent) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N488 | P1B1-488 | (2) the same record with counts 23/160 (independent) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N489 | P1B1-489 | (3) n_eval 160, and an exact 14.375 with counts 23/160 of the same observation (independent) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N490 | P1B1-490 | (4) no n_eval, and an exact 14.375 of the same observation (independent) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N491 | P1B1-491 | (5) a mean 14.37 unspecified of exact 12.50 and 16.25 over 160 items each (independent) (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N492 | P1B1-492 | 14.4 unspecified over 160 items: 23/160 is inside its interval (independent) (A-114) | normal |  | ready | ready | （なし） | （なし） | はい |
| N493 | P1B1-493 | a mean 14.4 unspecified of exact 12.50 and 16.25 over 160 items each (independent) (A-114) | normal |  | ready | ready | （なし） | （なし） | はい |
| N494 | P1B1-494 | E2 -> E3 v1 (at 200), E3 v1 -> E3 v2 (at 300), approvals at 500 (independent) (A-116) | normal |  | ready | ready | （なし） | （なし） | はい |
| N495 | P1B1-495 | E2 -> E3 v1, and the change of E3 is not recorded (independent) (A-116) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_correction_unresolved` | `evidence_change_unrecorded`, `evidence_correction_unresolved` | はい |
| N496 | P1B1-496 | E2 -> E3 v1 -> E3 v2, and E3 v2 is retired (independent) (A-116) | anomaly |  | draft_only | draft_only | `evidence_correction_unresolved` | `evidence_correction_unresolved` | はい |
| N497 | P1B1-497 | E2 -> E3 v2 directly, and E3 v1 -> E3 v2 (independent) (A-116) | normal |  | ready | ready | （なし） | （なし） | はい |
| N498 | P1B1-498 | the only run RUN-1 (seed unknown); RUN-2 seed 2 and RUN-3 seed 3 are two runs (independent) (A-117) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N499 | P1B1-499 | the only run RUN-1 (seed unknown); RUN-2 seed 2 may be the same run (independent) (A-117) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N500 | P1B1-500 | the only run RUN-1 (seed unknown), nothing else (independent) (A-117) | normal |  | ready | ready | （なし） | （なし） | はい |
| N501 | P1B1-501 | mean 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (independent, cited True) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N502 | P1B1-502 | mean 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (independent, cited False) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N503 | P1B1-503 | mean: the same, bound to the exact 50.04 (independent) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict`, `numeric_value_mismatch` | `numeric_selection_conflict`, `numeric_value_mismatch` | はい |
| N504 | P1B1-504 | mean 50.0 bound; the same aggregate recorded as exact 50.00 (independent) (A-112) | normal |  | ready | ready | （なし） | （なし） | はい |
| N505 | P1B1-505 | median 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (independent, cited True) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N506 | P1B1-506 | median 50.0 bound; the same aggregate recorded as exact 50.04; runs 20.0 and 80.0 over 10 (independent, cited False) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N507 | P1B1-507 | median: the same, bound to the exact 50.04 (independent) (A-112) | anomaly |  | blocked | blocked | `numeric_selection_conflict`, `numeric_value_mismatch` | `numeric_selection_conflict`, `numeric_value_mismatch` | はい |
| N508 | P1B1-508 | median 50.0 bound; the same aggregate recorded as exact 50.00 (independent) (A-112) | normal |  | ready | ready | （なし） | （なし） | はい |
| N509 | P1B1-509 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P1 (independent, swapped False) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N510 | P1B1-510 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P1 (independent, swapped True) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N511 | P1B1-511 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P2 (independent, swapped False) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N512 | P1B1-512 | the primary has 74.84 and 74.84 over 10000; the citation says 20000 items; cited P2 (independent, swapped True) (A-113) | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N513 | P1B1-513 | precision 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample (independent) (A-115) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N514 | P1B1-514 | precision 75.0 (30/40) and 50.0 (30/60), both over 100 items (independent) (A-115) | normal |  | ready | ready | （なし） | （なし） | はい |
| N515 | P1B1-515 | recall 75.0 (30/40, 100 items) and 50.0 (20/40, 200 items): another sample (independent) (A-115) | anomaly |  | draft_only | draft_only | `numeric_sample_size_differs` | `numeric_sample_size_differs` | はい |
| N516 | P1B1-516 | recall 75.0 (30/40) and 50.0 (30/60), both over 100 items (independent) (A-115) | normal |  | ready | ready | （なし） | （なし） | はい |
| N517 | P1B1-517 | 0.2 and 0.25 unspecified over 200 items: each possible value is an end of one of them (A-114) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N518 | P1B1-518 | the current version of a fact corrected to its own earlier content (A-116) | anomaly |  | blocked | blocked | `evidence_change_unrecorded`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_change_unrecorded`, `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N519 | P1B1-519 | literature best of 2 with one run of the source (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N520 | P1B1-520 | literature best of 2, another study with the same group_id (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N521 | P1B1-521 | literature only_result, the source alone (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N522 | P1B1-522 | literature only_result, another study: held, not refused (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N523 | P1B1-523 | literature preselected_run, the source alone (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N524 | P1B1-524 | literature preselected_run, another study: held, not refused (self_confirmed) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N525 | P1B1-525 | literature value quoted with no selection (self_confirmed) (A-120) | normal |  | ready | ready | （なし） | （なし） | はい |
| N526 | P1B1-526 | exact 74.00 and another run 74 over 159 items (117 or 118 successes) (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N527 | P1B1-527 | exact 74.00 and another run 74 over 200 items (148/200 possible) (self_confirmed) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N528 | P1B1-528 | primary 74.9 and citation 74.8, both unspecified: one measurement only at 74.85 (self_confirmed) (A-122) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N529 | P1B1-529 | primary 74.8 and citation 74.9, both unspecified (self_confirmed) (A-122) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N530 | P1B1-530 | primary 74.8 and citation 74.8, both unspecified (self_confirmed) (A-122) | normal |  | ready | ready | （なし） | （なし） | はい |
| N531 | P1B1-531 | primary 74.7 and citation 74.9, nearest_even: not one measurement (self_confirmed) (A-122) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N532 | P1B1-532 | primary 74.8 with counts 7484/10000, citation 74.84 (self_confirmed) (A-123) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N533 | P1B1-533 | primary 74.8 without counts, citation 74.84 (self_confirmed) (A-123) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N534 | P1B1-534 | primary 74.84 with counts, citation 74.8 (self_confirmed) (A-123) | normal |  | ready | ready | （なし） | （なし） | はい |
| N535 | P1B1-535 | E2 -> E3 v1 -> E3 v2 where v2 is RUN-9 seed 9 (self_confirmed) (A-124) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N536 | P1B1-536 | E2 -> E3 v1 -> E3 v2 where v2 is on the dev split (self_confirmed) (A-124) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N537 | P1B1-537 | E2 -> E3 v1 -> E3 v2, the same observation, the value corrected (self_confirmed) (A-124) | normal |  | ready | ready | （なし） | （なし） | はい |
| N538 | P1B1-538 | 100 shown, the same observation recorded as exact 99.9 (self_confirmed) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N539 | P1B1-539 | 100 nearest_even with n_eval 1000, no counts (self_confirmed) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N540 | P1B1-540 | a lineage at the current version with another fact digest: register is not a pass (self_confirmed) (A-128) | anomaly |  | blocked | blocked | `lineage_inconsistent` | `lineage_inconsistent` | はい |
| N541 | P1B1-541 | a literature mean of 2: the selection check is unknown and keeps its reason (approved False, self_confirmed) (A-129) | anomaly |  | draft_only | draft_only | `approval_missing`, `required_check_unknown` | `approval_missing`, `required_check_unknown` | はい |
| N542 | P1B1-542 | a literature mean of 2: the selection check is unknown and keeps its reason (approved True, self_confirmed) (A-129) | anomaly |  | draft_only | draft_only | `required_check_unknown` | `required_check_unknown` | はい |
| N543 | P1B1-543 | a cited primary on dev over 100 items (impossible) is reported as inconsistent (self_confirmed) (A-130) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent`, `numeric_source_record_mismatch` | `numeric_fact_inconsistent`, `numeric_source_record_mismatch` | はい |
| N544 | P1B1-544 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E1, none (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N545 | P1B1-545 | the same with E3 74.84; bound E1, none (self_confirmed) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N546 | P1B1-546 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E1, preselected_run (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N547 | P1B1-547 | the same with E3 74.84; bound E1, preselected_run (self_confirmed) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N548 | P1B1-548 | E3 74.76 in another setting; bound E1 (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N549 | P1B1-549 | best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound E1 (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N550 | P1B1-550 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E2, none (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N551 | P1B1-551 | the same with E3 74.84; bound E2, none (self_confirmed) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N552 | P1B1-552 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E2, preselected_run (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N553 | P1B1-553 | the same with E3 74.84; bound E2, preselected_run (self_confirmed) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N554 | P1B1-554 | E3 74.76 in another setting; bound E2 (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N555 | P1B1-555 | best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound E2 (self_confirmed) (A-121) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N556 | P1B1-556 | precision binary rounded 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N557 | P1B1-557 | precision binary rounded 74.84 with n_eval 154 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N558 | P1B1-558 | precision binary rounded 74.84 with n_eval 155 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N559 | P1B1-559 | precision binary exact 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N560 | P1B1-560 | precision binary exact 74.84 with n_eval 2499 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N561 | P1B1-561 | precision binary exact 74.84 with n_eval 2500 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N562 | P1B1-562 | precision per_class rounded 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N563 | P1B1-563 | precision per_class rounded 74.84 with n_eval 154 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N564 | P1B1-564 | precision per_class rounded 74.84 with n_eval 155 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N565 | P1B1-565 | precision per_class exact 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N566 | P1B1-566 | precision per_class exact 74.84 with n_eval 2499 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N567 | P1B1-567 | precision per_class exact 74.84 with n_eval 2500 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N568 | P1B1-568 | recall binary rounded 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N569 | P1B1-569 | recall binary rounded 74.84 with n_eval 154 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N570 | P1B1-570 | recall binary rounded 74.84 with n_eval 155 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N571 | P1B1-571 | recall binary exact 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N572 | P1B1-572 | recall binary exact 74.84 with n_eval 2499 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N573 | P1B1-573 | recall binary exact 74.84 with n_eval 2500 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N574 | P1B1-574 | recall per_class rounded 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N575 | P1B1-575 | recall per_class rounded 74.84 with n_eval 154 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N576 | P1B1-576 | recall per_class rounded 74.84 with n_eval 155 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N577 | P1B1-577 | recall per_class exact 74.84 with n_eval 10 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N578 | P1B1-578 | recall per_class exact 74.84 with n_eval 2499 (self_confirmed) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N579 | P1B1-579 | recall per_class exact 74.84 with n_eval 2500 (self_confirmed) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N580 | P1B1-580 | 0 shown, counts 1/1000, basis value (self_confirmed) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N581 | P1B1-581 | 100 shown, counts 999/1000, basis value (self_confirmed) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N582 | P1B1-582 | 0 shown, counts 0/1000, basis value (self_confirmed) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N583 | P1B1-583 | 100 shown, counts 1000/1000, basis value (self_confirmed) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N584 | P1B1-584 | 0 shown, counts 1/1000, basis observed_counts (self_confirmed) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N585 | P1B1-585 | 100 shown, counts 999/1000, basis observed_counts (self_confirmed) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N586 | P1B1-586 | 0 shown, counts 0/1000, basis observed_counts (self_confirmed) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N587 | P1B1-587 | 100 shown, counts 1000/1000, basis observed_counts (self_confirmed) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N588 | P1B1-588 | 0 nearest_even with n_eval 399, no counts (self_confirmed) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N589 | P1B1-589 | 0 nearest_even with n_eval 400, no counts (self_confirmed) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N590 | P1B1-590 | 0 nearest_even with n_eval 1000, no counts (self_confirmed) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N591 | P1B1-591 | literature best of 2 with one run of the source (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N592 | P1B1-592 | literature best of 2, another study with the same group_id (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N593 | P1B1-593 | literature only_result, the source alone (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N594 | P1B1-594 | literature only_result, another study: held, not refused (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N595 | P1B1-595 | literature preselected_run, the source alone (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N596 | P1B1-596 | literature preselected_run, another study: held, not refused (independent) (A-120) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N597 | P1B1-597 | literature value quoted with no selection (independent) (A-120) | normal |  | ready | ready | （なし） | （なし） | はい |
| N598 | P1B1-598 | exact 74.00 and another run 74 over 159 items (117 or 118 successes) (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N599 | P1B1-599 | exact 74.00 and another run 74 over 200 items (148/200 possible) (independent) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N600 | P1B1-600 | primary 74.9 and citation 74.8, both unspecified: one measurement only at 74.85 (independent) (A-122) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N601 | P1B1-601 | primary 74.8 and citation 74.9, both unspecified (independent) (A-122) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N602 | P1B1-602 | primary 74.8 and citation 74.8, both unspecified (independent) (A-122) | normal |  | ready | ready | （なし） | （なし） | はい |
| N603 | P1B1-603 | primary 74.7 and citation 74.9, nearest_even: not one measurement (independent) (A-122) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N604 | P1B1-604 | primary 74.8 with counts 7484/10000, citation 74.84 (independent) (A-123) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N605 | P1B1-605 | primary 74.8 without counts, citation 74.84 (independent) (A-123) | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N606 | P1B1-606 | primary 74.84 with counts, citation 74.8 (independent) (A-123) | normal |  | ready | ready | （なし） | （なし） | はい |
| N607 | P1B1-607 | E2 -> E3 v1 -> E3 v2 where v2 is RUN-9 seed 9 (independent) (A-124) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N608 | P1B1-608 | E2 -> E3 v1 -> E3 v2 where v2 is on the dev split (independent) (A-124) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N609 | P1B1-609 | E2 -> E3 v1 -> E3 v2, the same observation, the value corrected (independent) (A-124) | normal |  | ready | ready | （なし） | （なし） | はい |
| N610 | P1B1-610 | 100 shown, the same observation recorded as exact 99.9 (independent) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N611 | P1B1-611 | 100 nearest_even with n_eval 1000, no counts (independent) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N612 | P1B1-612 | a lineage at the current version with another fact digest: register is not a pass (independent) (A-128) | anomaly |  | blocked | blocked | `lineage_inconsistent` | `lineage_inconsistent` | はい |
| N613 | P1B1-613 | a literature mean of 2: the selection check is unknown and keeps its reason (approved False, independent) (A-129) | anomaly |  | draft_only | draft_only | `approval_missing`, `required_check_unknown` | `approval_missing`, `required_check_unknown` | はい |
| N614 | P1B1-614 | a literature mean of 2: the selection check is unknown and keeps its reason (approved True, independent) (A-129) | anomaly |  | draft_only | draft_only | `required_check_unknown` | `required_check_unknown` | はい |
| N615 | P1B1-615 | a cited primary on dev over 100 items (impossible) is reported as inconsistent (independent) (A-130) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent`, `numeric_source_record_mismatch` | `numeric_fact_inconsistent`, `numeric_source_record_mismatch` | はい |
| N616 | P1B1-616 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E1, none (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N617 | P1B1-617 | the same with E3 74.84; bound E1, none (independent) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N618 | P1B1-618 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E1, preselected_run (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N619 | P1B1-619 | the same with E3 74.84; bound E1, preselected_run (independent) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N620 | P1B1-620 | E3 74.76 in another setting; bound E1 (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N621 | P1B1-621 | best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound E1 (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N622 | P1B1-622 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E2, none (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N623 | P1B1-623 | the same with E3 74.84; bound E2, none (independent) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N624 | P1B1-624 | E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound E2, preselected_run (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N625 | P1B1-625 | the same with E3 74.84; bound E2, preselected_run (independent) (A-121) | normal |  | ready | ready | （なし） | （なし） | はい |
| N626 | P1B1-626 | E3 74.76 in another setting; bound E2 (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N627 | P1B1-627 | best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound E2 (independent) (A-121) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N628 | P1B1-628 | precision binary rounded 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N629 | P1B1-629 | precision binary rounded 74.84 with n_eval 154 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N630 | P1B1-630 | precision binary rounded 74.84 with n_eval 155 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N631 | P1B1-631 | precision binary exact 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N632 | P1B1-632 | precision binary exact 74.84 with n_eval 2499 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N633 | P1B1-633 | precision binary exact 74.84 with n_eval 2500 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N634 | P1B1-634 | precision per_class rounded 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N635 | P1B1-635 | precision per_class rounded 74.84 with n_eval 154 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N636 | P1B1-636 | precision per_class rounded 74.84 with n_eval 155 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N637 | P1B1-637 | precision per_class exact 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N638 | P1B1-638 | precision per_class exact 74.84 with n_eval 2499 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N639 | P1B1-639 | precision per_class exact 74.84 with n_eval 2500 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N640 | P1B1-640 | recall binary rounded 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N641 | P1B1-641 | recall binary rounded 74.84 with n_eval 154 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N642 | P1B1-642 | recall binary rounded 74.84 with n_eval 155 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N643 | P1B1-643 | recall binary exact 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N644 | P1B1-644 | recall binary exact 74.84 with n_eval 2499 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N645 | P1B1-645 | recall binary exact 74.84 with n_eval 2500 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N646 | P1B1-646 | recall per_class rounded 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N647 | P1B1-647 | recall per_class rounded 74.84 with n_eval 154 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N648 | P1B1-648 | recall per_class rounded 74.84 with n_eval 155 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N649 | P1B1-649 | recall per_class exact 74.84 with n_eval 10 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N650 | P1B1-650 | recall per_class exact 74.84 with n_eval 2499 (independent) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N651 | P1B1-651 | recall per_class exact 74.84 with n_eval 2500 (independent) (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N652 | P1B1-652 | 0 shown, counts 1/1000, basis value (independent) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N653 | P1B1-653 | 100 shown, counts 999/1000, basis value (independent) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N654 | P1B1-654 | 0 shown, counts 0/1000, basis value (independent) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N655 | P1B1-655 | 100 shown, counts 1000/1000, basis value (independent) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N656 | P1B1-656 | 0 shown, counts 1/1000, basis observed_counts (independent) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N657 | P1B1-657 | 100 shown, counts 999/1000, basis observed_counts (independent) (A-126) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N658 | P1B1-658 | 0 shown, counts 0/1000, basis observed_counts (independent) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N659 | P1B1-659 | 100 shown, counts 1000/1000, basis observed_counts (independent) (A-126) | normal |  | ready | ready | （なし） | （なし） | はい |
| N660 | P1B1-660 | 0 nearest_even with n_eval 399, no counts (independent) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N661 | P1B1-661 | 0 nearest_even with n_eval 400, no counts (independent) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N662 | P1B1-662 | 0 nearest_even with n_eval 1000, no counts (independent) (A-127) | normal |  | ready | ready | （なし） | （なし） | はい |
| N663 | P1B1-663 | a truncated precision 49 % with at most 50 positives: 1/2 is not in [49 %, 50 %) (A-125) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N664 | P1B1-664 | a truncated precision 49 % with at most 51 positives: 25/51 (A-125) | normal |  | ready | ready | （なし） | （なし） | はい |
| N665 | P1B1-665 | a correction to another observation, then on to the right one: the first step is invalid (DOTS, A-124) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N666 | P1B1-666 | a citation 74.9 (truncated) of one of two records of a primary 75, the other over 701 items (A-106, A-113) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch`, `numeric_source_unverified` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch`, `numeric_source_unverified` | はい |
| N667 | P1B1-667 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N668 | P1B1-668 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N669 | P1B1-669 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N670 | P1B1-670 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N671 | P1B1-671 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N672 | P1B1-672 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N673 | P1B1-673 | precision binary: one record exact 50.0001 with n_eval 200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N674 | P1B1-674 | precision binary: one record exact 50.0001 with n_eval 1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N675 | P1B1-675 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N676 | P1B1-676 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N677 | P1B1-677 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N678 | P1B1-678 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N679 | P1B1-679 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N680 | P1B1-680 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N681 | P1B1-681 | precision per_class: one record exact 50.0001 with n_eval 200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N682 | P1B1-682 | precision per_class: one record exact 50.0001 with n_eval 1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N683 | P1B1-683 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N684 | P1B1-684 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N685 | P1B1-685 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N686 | P1B1-686 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N687 | P1B1-687 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N688 | P1B1-688 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N689 | P1B1-689 | recall binary: one record exact 50.0001 with n_eval 200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N690 | P1B1-690 | recall binary: one record exact 50.0001 with n_eval 1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N691 | P1B1-691 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N692 | P1B1-692 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N693 | P1B1-693 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N694 | P1B1-694 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N695 | P1B1-695 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N696 | P1B1-696 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N697 | P1B1-697 | recall per_class: one record exact 50.0001 with n_eval 200001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N698 | P1B1-698 | recall per_class: one record exact 50.0001 with n_eval 1000000 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N699 | P1B1-699 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N700 | P1B1-700 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N701 | P1B1-701 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N702 | P1B1-702 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N703 | P1B1-703 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N704 | P1B1-704 | precision binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N705 | P1B1-705 | precision binary: one record exact 50.0001 with n_eval 200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N706 | P1B1-706 | precision binary: one record exact 50.0001 with n_eval 1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N707 | P1B1-707 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N708 | P1B1-708 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N709 | P1B1-709 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N710 | P1B1-710 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N711 | P1B1-711 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N712 | P1B1-712 | precision per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N713 | P1B1-713 | precision per_class: one record exact 50.0001 with n_eval 200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N714 | P1B1-714 | precision per_class: one record exact 50.0001 with n_eval 1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N715 | P1B1-715 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N716 | P1B1-716 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N717 | P1B1-717 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N718 | P1B1-718 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N719 | P1B1-719 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N720 | P1B1-720 | recall binary: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N721 | P1B1-721 | recall binary: one record exact 50.0001 with n_eval 200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N722 | P1B1-722 | recall binary: one record exact 50.0001 with n_eval 1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N723 | P1B1-723 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N724 | P1B1-724 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N725 | P1B1-725 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E1; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N726 | P1B1-726 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N727 | P1B1-727 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=200000 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N728 | P1B1-728 | recall per_class: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E2; N=1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N729 | P1B1-729 | recall per_class: one record exact 50.0001 with n_eval 200001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N730 | P1B1-730 | recall per_class: one record exact 50.0001 with n_eval 1000000 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N731 | P1B1-731 | precision binary: a citation 50 over 200001 items of an original exact 50.0001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N732 | P1B1-732 | precision binary: a citation 50 over 1000000 items of an original exact 50.0001 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N733 | P1B1-733 | precision per_class: a citation 50 over 200001 items of an original exact 50.0001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N734 | P1B1-734 | precision per_class: a citation 50 over 1000000 items of an original exact 50.0001 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N735 | P1B1-735 | recall binary: a citation 50 over 200001 items of an original exact 50.0001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N736 | P1B1-736 | recall binary: a citation 50 over 1000000 items of an original exact 50.0001 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N737 | P1B1-737 | recall per_class: a citation 50 over 200001 items of an original exact 50.0001 (self_confirmed) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N738 | P1B1-738 | recall per_class: a citation 50 over 1000000 items of an original exact 50.0001 (self_confirmed) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N739 | P1B1-739 | precision binary: a citation 50 over 200001 items of an original exact 50.0001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N740 | P1B1-740 | precision binary: a citation 50 over 1000000 items of an original exact 50.0001 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N741 | P1B1-741 | precision per_class: a citation 50 over 200001 items of an original exact 50.0001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N742 | P1B1-742 | precision per_class: a citation 50 over 1000000 items of an original exact 50.0001 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N743 | P1B1-743 | recall binary: a citation 50 over 200001 items of an original exact 50.0001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N744 | P1B1-744 | recall binary: a citation 50 over 1000000 items of an original exact 50.0001 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N745 | P1B1-745 | recall per_class: a citation 50 over 200001 items of an original exact 50.0001 (independent) (A-131) | anomaly |  | blocked | blocked | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | `numeric_selection_undisclosed`, `numeric_source_record_mismatch` | はい |
| N746 | P1B1-746 | recall per_class: a citation 50 over 1000000 items of an original exact 50.0001 (independent) (A-131) | normal |  | ready | ready | （なし） | （なし） | はい |
| N747 | P1B1-747 | precision binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N748 | P1B1-748 | precision binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N749 | P1B1-749 | precision binary: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N750 | P1B1-750 | precision binary: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N751 | P1B1-751 | precision binary: 14.37 unspecified over 160 items, no counts (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N752 | P1B1-752 | precision binary: 14.37 unspecified over 159 items, no counts (self_confirmed) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N753 | P1B1-753 | precision binary: 14.37 unspecified over 320 items, no counts (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N754 | P1B1-754 | precision binary: 14.37 unspecified over 160 and the same observation exact 14.375 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N755 | P1B1-755 | precision per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N756 | P1B1-756 | precision per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N757 | P1B1-757 | precision per_class: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N758 | P1B1-758 | precision per_class: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N759 | P1B1-759 | precision per_class: 14.37 unspecified over 160 items, no counts (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N760 | P1B1-760 | precision per_class: 14.37 unspecified over 159 items, no counts (self_confirmed) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N761 | P1B1-761 | precision per_class: 14.37 unspecified over 320 items, no counts (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N762 | P1B1-762 | precision per_class: 14.37 unspecified over 160 and the same observation exact 14.375 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N763 | P1B1-763 | recall binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N764 | P1B1-764 | recall binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N765 | P1B1-765 | recall binary: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N766 | P1B1-766 | recall binary: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N767 | P1B1-767 | recall binary: 14.37 unspecified over 160 items, no counts (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N768 | P1B1-768 | recall binary: 14.37 unspecified over 159 items, no counts (self_confirmed) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N769 | P1B1-769 | recall binary: 14.37 unspecified over 320 items, no counts (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N770 | P1B1-770 | recall binary: 14.37 unspecified over 160 and the same observation exact 14.375 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N771 | P1B1-771 | recall per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N772 | P1B1-772 | recall per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N773 | P1B1-773 | recall per_class: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N774 | P1B1-774 | recall per_class: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N775 | P1B1-775 | recall per_class: 14.37 unspecified over 160 items, no counts (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N776 | P1B1-776 | recall per_class: 14.37 unspecified over 159 items, no counts (self_confirmed) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N777 | P1B1-777 | recall per_class: 14.37 unspecified over 320 items, no counts (self_confirmed) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N778 | P1B1-778 | recall per_class: 14.37 unspecified over 160 and the same observation exact 14.375 (self_confirmed) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N779 | P1B1-779 | precision binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N780 | P1B1-780 | precision binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N781 | P1B1-781 | precision binary: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N782 | P1B1-782 | precision binary: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N783 | P1B1-783 | precision binary: 14.37 unspecified over 160 items, no counts (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N784 | P1B1-784 | precision binary: 14.37 unspecified over 159 items, no counts (independent) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N785 | P1B1-785 | precision binary: 14.37 unspecified over 320 items, no counts (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N786 | P1B1-786 | precision binary: 14.37 unspecified over 160 and the same observation exact 14.375 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N787 | P1B1-787 | precision per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N788 | P1B1-788 | precision per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N789 | P1B1-789 | precision per_class: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N790 | P1B1-790 | precision per_class: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N791 | P1B1-791 | precision per_class: 14.37 unspecified over 160 items, no counts (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N792 | P1B1-792 | precision per_class: 14.37 unspecified over 159 items, no counts (independent) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N793 | P1B1-793 | precision per_class: 14.37 unspecified over 320 items, no counts (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N794 | P1B1-794 | precision per_class: 14.37 unspecified over 160 and the same observation exact 14.375 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N795 | P1B1-795 | recall binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N796 | P1B1-796 | recall binary: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N797 | P1B1-797 | recall binary: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N798 | P1B1-798 | recall binary: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N799 | P1B1-799 | recall binary: 14.37 unspecified over 160 items, no counts (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N800 | P1B1-800 | recall binary: 14.37 unspecified over 159 items, no counts (independent) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N801 | P1B1-801 | recall binary: 14.37 unspecified over 320 items, no counts (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N802 | P1B1-802 | recall binary: 14.37 unspecified over 160 and the same observation exact 14.375 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N803 | P1B1-803 | recall per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E1 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N804 | P1B1-804 | recall per_class: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E2 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N805 | P1B1-805 | recall per_class: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N806 | P1B1-806 | recall per_class: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N807 | P1B1-807 | recall per_class: 14.37 unspecified over 160 items, no counts (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N808 | P1B1-808 | recall per_class: 14.37 unspecified over 159 items, no counts (independent) (A-132) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N809 | P1B1-809 | recall per_class: 14.37 unspecified over 320 items, no counts (independent) (A-132) | normal |  | ready | ready | （なし） | （なし） | はい |
| N810 | P1B1-810 | recall per_class: 14.37 unspecified over 160 and the same observation exact 14.375 (independent) (A-132) | anomaly |  | draft_only | draft_only | `numeric_rounding_boundary` | `numeric_rounding_boundary` | はい |
| N811 | P1B1-811 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed None); bound E1 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N812 | P1B1-812 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed 1); bound E1 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N813 | P1B1-813 | the same with E2 seed 2: the selection is undisclosed, as before; bound E1 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N814 | P1B1-814 | E2 over 10000 items (compatible): ready; bound E1, seed 1 (self_confirmed) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N815 | P1B1-815 | E2 over 10000 items, no seed (compatible): ready; bound E1 (self_confirmed) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N816 | P1B1-816 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed None); bound E2 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N817 | P1B1-817 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed 1); bound E2 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N818 | P1B1-818 | the same with E2 seed 2: the selection is undisclosed, as before; bound E2 (self_confirmed) (A-133) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N819 | P1B1-819 | E2 over 10000 items (compatible): ready; bound E2, seed 1 (self_confirmed) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N820 | P1B1-820 | E2 over 10000 items, no seed (compatible): ready; bound E2 (self_confirmed) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N821 | P1B1-821 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed None); bound E1 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N822 | P1B1-822 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed 1); bound E1 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N823 | P1B1-823 | the same with E2 seed 2: the selection is undisclosed, as before; bound E1 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N824 | P1B1-824 | E2 over 10000 items (compatible): ready; bound E1, seed 1 (independent) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N825 | P1B1-825 | E2 over 10000 items, no seed (compatible): ready; bound E1 (independent) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N826 | P1B1-826 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed None); bound E2 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N827 | P1B1-827 | E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed 1); bound E2 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N828 | P1B1-828 | the same with E2 seed 2: the selection is undisclosed, as before; bound E2 (independent) (A-133) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N829 | P1B1-829 | E2 over 10000 items (compatible): ready; bound E2, seed 1 (independent) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N830 | P1B1-830 | E2 over 10000 items, no seed (compatible): ready; bound E2 (independent) (A-133) | normal |  | ready | ready | （なし） | （なし） | はい |
| N831 | P1B1-831 | mean of rounded 0.1 and 0.3 over 1000 items shown as 0 (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N832 | P1B1-832 | mean of rounded 99.9 and 99.7 over 1000 items shown as 100 (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N833 | P1B1-833 | mean of rounded 0.0 and 0.0 shown as 0 (control) (self_confirmed) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N834 | P1B1-834 | mean of rounded 100.0 and 100.0 shown as 100 (control) (self_confirmed) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N835 | P1B1-835 | median of rounded 0.1 and 0.3 over 1000 items shown as 0 (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N836 | P1B1-836 | median of rounded 99.9 and 99.7 over 1000 items shown as 100 (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N837 | P1B1-837 | median of rounded 0.0 and 0.0 shown as 0 (control) (self_confirmed) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N838 | P1B1-838 | median of rounded 100.0 and 100.0 shown as 100 (control) (self_confirmed) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N839 | P1B1-839 | mean of rounded 0.1 and 0.3 over 1000 items shown as 0 (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N840 | P1B1-840 | mean of rounded 99.9 and 99.7 over 1000 items shown as 100 (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N841 | P1B1-841 | mean of rounded 0.0 and 0.0 shown as 0 (control) (independent) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N842 | P1B1-842 | mean of rounded 100.0 and 100.0 shown as 100 (control) (independent) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N843 | P1B1-843 | median of rounded 0.1 and 0.3 over 1000 items shown as 0 (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N844 | P1B1-844 | median of rounded 99.9 and 99.7 over 1000 items shown as 100 (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N845 | P1B1-845 | median of rounded 0.0 and 0.0 shown as 0 (control) (independent) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N846 | P1B1-846 | median of rounded 100.0 and 100.0 shown as 100 (control) (independent) (A-134) | normal |  | ready | ready | （なし） | （なし） | はい |
| N847 | P1B1-847 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered False (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N848 | P1B1-848 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered False (self_confirmed) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N849 | P1B1-849 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered False (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N850 | P1B1-850 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered True (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N851 | P1B1-851 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered True (self_confirmed) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N852 | P1B1-852 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered True (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N853 | P1B1-853 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered False (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N854 | P1B1-854 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered False (self_confirmed) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N855 | P1B1-855 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered False (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N856 | P1B1-856 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered True (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N857 | P1B1-857 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered True (self_confirmed) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N858 | P1B1-858 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered True (self_confirmed) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N859 | P1B1-859 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered False (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N860 | P1B1-860 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered False (independent) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N861 | P1B1-861 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered False (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N862 | P1B1-862 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered True (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N863 | P1B1-863 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered True (independent) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N864 | P1B1-864 | mean G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered True (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N865 | P1B1-865 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered False (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N866 | P1B1-866 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered False (independent) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N867 | P1B1-867 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered False (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N868 | P1B1-868 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.04; its runs registered True (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N869 | P1B1-869 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 50.00; its runs registered True (independent) (A-135) | normal |  | ready | ready | （なし） | （なし） | はい |
| N870 | P1B1-870 | median G = 50.0 (runs 20.0, 80.0); another group's aggregate exact 51.00; its runs registered True (independent) (A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N871 | P1B1-871 | E1 exact 50.0001 with no n_eval and 19 other runs over 10^6 items, none cited: never blocked by the omission line (self_confirmed) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N872 | P1B1-872 | the same, the records in the opposite order (self_confirmed, 19) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N873 | P1B1-873 | 19 other runs and one impossible record (first): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N874 | P1B1-874 | 19 other runs and one impossible record (last): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N875 | P1B1-875 | E1 exact 50.0001 with no n_eval and 20 other runs over 10^6 items, none cited: never blocked by the omission line (self_confirmed) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N876 | P1B1-876 | the same, the records in the opposite order (self_confirmed, 20) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N877 | P1B1-877 | 20 other runs and one impossible record (first): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N878 | P1B1-878 | 20 other runs and one impossible record (last): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N879 | P1B1-879 | E1 exact 50.0001 with no n_eval and 21 other runs over 10^6 items, none cited: never blocked by the omission line (self_confirmed) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N880 | P1B1-880 | the same, the records in the opposite order (self_confirmed, 21) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N881 | P1B1-881 | 21 other runs and one impossible record (first): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N882 | P1B1-882 | 21 other runs and one impossible record (last): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N883 | P1B1-883 | E1 exact 50.0001 with no n_eval and 22 other runs over 10^6 items, none cited: never blocked by the omission line (self_confirmed) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N884 | P1B1-884 | the same, the records in the opposite order (self_confirmed, 22) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N885 | P1B1-885 | 22 other runs and one impossible record (first): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N886 | P1B1-886 | 22 other runs and one impossible record (last): blocked by it (self_confirmed) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N887 | P1B1-887 | E1 exact 50.0001 with no n_eval and 19 other runs over 10^6 items, none cited: never blocked by the omission line (independent) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N888 | P1B1-888 | the same, the records in the opposite order (independent, 19) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N889 | P1B1-889 | 19 other runs and one impossible record (first): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N890 | P1B1-890 | 19 other runs and one impossible record (last): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N891 | P1B1-891 | E1 exact 50.0001 with no n_eval and 20 other runs over 10^6 items, none cited: never blocked by the omission line (independent) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N892 | P1B1-892 | the same, the records in the opposite order (independent, 20) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N893 | P1B1-893 | 20 other runs and one impossible record (first): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N894 | P1B1-894 | 20 other runs and one impossible record (last): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N895 | P1B1-895 | E1 exact 50.0001 with no n_eval and 21 other runs over 10^6 items, none cited: never blocked by the omission line (independent) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N896 | P1B1-896 | the same, the records in the opposite order (independent, 21) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N897 | P1B1-897 | 21 other runs and one impossible record (first): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N898 | P1B1-898 | 21 other runs and one impossible record (last): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N899 | P1B1-899 | E1 exact 50.0001 with no n_eval and 22 other runs over 10^6 items, none cited: never blocked by the omission line (independent) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N900 | P1B1-900 | the same, the records in the opposite order (independent, 22) (A-136) | normal |  | ready | ready | （なし） | （なし） | はい |
| N901 | P1B1-901 | 22 other runs and one impossible record (first): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N902 | P1B1-902 | 22 other runs and one impossible record (last): blocked by it (independent) (A-136) | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N903 | P1B1-903 | a literature mean of 2 without runs: the selection check keeps its reason (approved False, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `required_check_unknown` | `approval_missing`, `required_check_unknown` | はい |
| N904 | P1B1-904 | the same with setting.kind unknown (approved False, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `numeric_condition_unknown`, `required_check_unknown` | `approval_missing`, `numeric_condition_unknown`, `required_check_unknown` | はい |
| N905 | P1B1-905 | the same with the check of the source disagreeing (approved False, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `numeric_source_unverified`, `required_check_unknown` | `approval_missing`, `numeric_source_unverified`, `required_check_unknown` | はい |
| N906 | P1B1-906 | the same with a reported 35.00 and the text slot 74.84 (approved False, self_confirmed) (A-137) | anomaly |  | blocked | blocked | `approval_missing`, `numeric_value_mismatch`, `required_check_unknown` | `approval_missing`, `numeric_value_mismatch`, `required_check_unknown` | はい |
| N907 | P1B1-907 | a literature mean of 2 without runs: the selection check keeps its reason (approved True, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `required_check_unknown` | `required_check_unknown` | はい |
| N908 | P1B1-908 | the same with setting.kind unknown (approved True, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `numeric_condition_unknown`, `required_check_unknown` | `numeric_condition_unknown`, `required_check_unknown` | はい |
| N909 | P1B1-909 | the same with the check of the source disagreeing (approved True, self_confirmed) (A-137) | anomaly |  | draft_only | draft_only | `numeric_source_unverified`, `required_check_unknown` | `numeric_source_unverified`, `required_check_unknown` | はい |
| N910 | P1B1-910 | the same with a reported 35.00 and the text slot 74.84 (approved True, self_confirmed) (A-137) | anomaly |  | blocked | blocked | `numeric_value_mismatch`, `required_check_unknown` | `numeric_value_mismatch`, `required_check_unknown` | はい |
| N911 | P1B1-911 | a literature mean of 2 without runs: the selection check keeps its reason (approved False, independent) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `required_check_unknown` | `approval_missing`, `required_check_unknown` | はい |
| N912 | P1B1-912 | the same with setting.kind unknown (approved False, independent) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `numeric_condition_unknown`, `required_check_unknown` | `approval_missing`, `numeric_condition_unknown`, `required_check_unknown` | はい |
| N913 | P1B1-913 | the same with the check of the source disagreeing (approved False, independent) (A-137) | anomaly |  | draft_only | draft_only | `approval_missing`, `numeric_source_unverified`, `required_check_unknown` | `approval_missing`, `numeric_source_unverified`, `required_check_unknown` | はい |
| N914 | P1B1-914 | the same with a reported 35.00 and the text slot 74.84 (approved False, independent) (A-137) | anomaly |  | blocked | blocked | `approval_missing`, `numeric_value_mismatch`, `required_check_unknown` | `approval_missing`, `numeric_value_mismatch`, `required_check_unknown` | はい |
| N915 | P1B1-915 | a literature mean of 2 without runs: the selection check keeps its reason (approved True, independent) (A-137) | anomaly |  | draft_only | draft_only | `required_check_unknown` | `required_check_unknown` | はい |
| N916 | P1B1-916 | the same with setting.kind unknown (approved True, independent) (A-137) | anomaly |  | draft_only | draft_only | `numeric_condition_unknown`, `required_check_unknown` | `numeric_condition_unknown`, `required_check_unknown` | はい |
| N917 | P1B1-917 | the same with the check of the source disagreeing (approved True, independent) (A-137) | anomaly |  | draft_only | draft_only | `numeric_source_unverified`, `required_check_unknown` | `numeric_source_unverified`, `required_check_unknown` | はい |
| N918 | P1B1-918 | the same with a reported 35.00 and the text slot 74.84 (approved True, independent) (A-137) | anomaly |  | blocked | blocked | `numeric_value_mismatch`, `required_check_unknown` | `numeric_value_mismatch`, `required_check_unknown` | はい |
| N919 | P1B1-919 | mean of 2 shown as 0 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N920 | P1B1-920 | mean of 2 shown as 100 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N921 | P1B1-921 | mean of 2 shown as 0 with 3 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N922 | P1B1-922 | median of 2 shown as 0 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N923 | P1B1-923 | median of 2 shown as 100 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N924 | P1B1-924 | median of 2 shown as 0 with 3 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (self_confirmed) (A-134) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N925 | P1B1-925 | mean of 2 shown as 0 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N926 | P1B1-926 | mean of 2 shown as 100 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N927 | P1B1-927 | mean of 2 shown as 0 with 3 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N928 | P1B1-928 | median of 2 shown as 0 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N929 | P1B1-929 | median of 2 shown as 100 with 1 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N930 | P1B1-930 | median of 2 shown as 0 with 3 registered run(s) of 0.1 .. 99.9: the runs do not narrow it (independent) (A-134) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N931 | P1B1-931 | a mean of 48.8 from runs of 50 and 48 over 125 items (122/250 or 123/250), another aggregate observation 49.2 (self_confirmed) (A-134, A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N932 | P1B1-932 | the same, the other aggregate observation 48.8 (self_confirmed) (A-134, A-135) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N933 | P1B1-933 | a mean of 48.8 from runs of 50 and 48 over 125 items (122/250 or 123/250), another aggregate observation 49.2 (independent) (A-134, A-135) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N934 | P1B1-934 | the same, the other aggregate observation 48.8 (independent) (A-134, A-135) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N935 | P1B1-935 | RUN-1 seed 1 P1 and RUN-1 seed 1 P2: another protocol is distinct (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N936 | P1B1-936 | RUN-1 seed 1 P1 and RUN-1 seed 1 P2 (control: the run id differs, it was already blocked) (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N937 | P1B1-937 | same protocol, run id, seed and value: the same observation (self_confirmed) (A-141) | normal |  | ready | ready | （なし） | （なし） | はい |
| N938 | P1B1-938 | same protocol and run id, another seed: unknown (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N939 | P1B1-939 | same protocol, another run id, the same seed: unknown (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N940 | P1B1-940 | same protocol, another run id, both seeds known and different: distinct (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N941 | P1B1-941 | another protocol, the same run id, a seed unknown: distinct (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N942 | P1B1-942 | RUN-1 seed 1 P1 and RUN-1 seed 1 P2: another protocol is distinct (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N943 | P1B1-943 | RUN-1 seed 1 P1 and RUN-1 seed 1 P2 (control: the run id differs, it was already blocked) (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N944 | P1B1-944 | same protocol, run id, seed and value: the same observation (independent) (A-141) | normal |  | ready | ready | （なし） | （なし） | はい |
| N945 | P1B1-945 | same protocol and run id, another seed: unknown (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N946 | P1B1-946 | same protocol, another run id, the same seed: unknown (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N947 | P1B1-947 | same protocol, another run id, both seeds known and different: distinct (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N948 | P1B1-948 | another protocol, the same run id, a seed unknown: distinct (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N949 | P1B1-949 | grid: RUN-1 seed 1 P1 against RUN-1 seed 1 P1 (self_confirmed) (A-141) | normal |  | ready | ready | （なし） | （なし） | はい |
| N950 | P1B1-950 | grid: RUN-1 seed 1 P1 against RUN-1 seed 2 P1 (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N951 | P1B1-951 | grid: RUN-1 seed 1 P1 against RUN-1 seed None P1 (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N952 | P1B1-952 | grid: RUN-1 seed 1 P1 against RUN-2 seed 1 P1 (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N953 | P1B1-953 | grid: RUN-1 seed 1 P1 against RUN-2 seed 2 P1 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N954 | P1B1-954 | grid: RUN-1 seed 1 P1 against RUN-2 seed None P1 (self_confirmed) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N955 | P1B1-955 | grid: RUN-1 seed 1 P1 against RUN-1 seed 1 P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N956 | P1B1-956 | grid: RUN-1 seed 1 P1 against RUN-1 seed 2 P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N957 | P1B1-957 | grid: RUN-1 seed 1 P1 against RUN-1 seed None P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N958 | P1B1-958 | grid: RUN-1 seed 1 P1 against RUN-2 seed 1 P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N959 | P1B1-959 | grid: RUN-1 seed 1 P1 against RUN-2 seed 2 P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N960 | P1B1-960 | grid: RUN-1 seed 1 P1 against RUN-2 seed None P2 (self_confirmed) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N961 | P1B1-961 | grid: RUN-1 seed 1 P1 against RUN-1 seed 1 P1 (independent) (A-141) | normal |  | ready | ready | （なし） | （なし） | はい |
| N962 | P1B1-962 | grid: RUN-1 seed 1 P1 against RUN-1 seed 2 P1 (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N963 | P1B1-963 | grid: RUN-1 seed 1 P1 against RUN-1 seed None P1 (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N964 | P1B1-964 | grid: RUN-1 seed 1 P1 against RUN-2 seed 1 P1 (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N965 | P1B1-965 | grid: RUN-1 seed 1 P1 against RUN-2 seed 2 P1 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N966 | P1B1-966 | grid: RUN-1 seed 1 P1 against RUN-2 seed None P1 (independent) (A-141) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N967 | P1B1-967 | grid: RUN-1 seed 1 P1 against RUN-1 seed 1 P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N968 | P1B1-968 | grid: RUN-1 seed 1 P1 against RUN-1 seed 2 P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N969 | P1B1-969 | grid: RUN-1 seed 1 P1 against RUN-1 seed None P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N970 | P1B1-970 | grid: RUN-1 seed 1 P1 against RUN-2 seed 1 P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N971 | P1B1-971 | grid: RUN-1 seed 1 P1 against RUN-2 seed 2 P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N972 | P1B1-972 | grid: RUN-1 seed 1 P1 against RUN-2 seed None P2 (independent) (A-141) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N973 | P1B1-973 | mean of rounded 0.1 and 0.3 over 1000 items shown as 0 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N974 | P1B1-974 | mean of rounded 99.9 and 99.7 over 1000 items shown as 100 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N975 | P1B1-975 | mean of rounded 0.0 and 0.0 over 1000 items shown as 0 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N976 | P1B1-976 | mean of rounded 100.0 and 100.0 over 1000 items shown as 100 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N977 | P1B1-977 | mean of rounded 0.1 and 0.3 over 10000 items shown as 0 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N978 | P1B1-978 | mean of rounded 99.9 and 99.7 over 10000 items shown as 100 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N979 | P1B1-979 | mean of rounded 0.0 and 0.0 over 10000 items shown as 0 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N980 | P1B1-980 | mean of rounded 100.0 and 100.0 over 10000 items shown as 100 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N981 | P1B1-981 | mean of rounded 0.1 and 0.3 over 100000 items shown as 0 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N982 | P1B1-982 | mean of rounded 99.9 and 99.7 over 100000 items shown as 100 (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N983 | P1B1-983 | mean of rounded 0.0 and 0.0 over 100000 items shown as 0 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N984 | P1B1-984 | mean of rounded 100.0 and 100.0 over 100000 items shown as 100 (control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N985 | P1B1-985 | mean of rounded 0.1 and 0.3 over 1000 items shown as 0 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N986 | P1B1-986 | mean of rounded 99.9 and 99.7 over 1000 items shown as 100 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N987 | P1B1-987 | mean of rounded 0.0 and 0.0 over 1000 items shown as 0 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N988 | P1B1-988 | mean of rounded 100.0 and 100.0 over 1000 items shown as 100 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N989 | P1B1-989 | mean of rounded 0.1 and 0.3 over 10000 items shown as 0 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N990 | P1B1-990 | mean of rounded 99.9 and 99.7 over 10000 items shown as 100 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N991 | P1B1-991 | mean of rounded 0.0 and 0.0 over 10000 items shown as 0 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N992 | P1B1-992 | mean of rounded 100.0 and 100.0 over 10000 items shown as 100 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N993 | P1B1-993 | mean of rounded 0.1 and 0.3 over 100000 items shown as 0 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N994 | P1B1-994 | mean of rounded 99.9 and 99.7 over 100000 items shown as 100 (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N995 | P1B1-995 | mean of rounded 0.0 and 0.0 over 100000 items shown as 0 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N996 | P1B1-996 | mean of rounded 100.0 and 100.0 over 100000 items shown as 100 (control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N997 | P1B1-997 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.04 (self_confirmed) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N998 | P1B1-998 | the same, H with registered runs (self_confirmed), H = 50.04, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N999 | P1B1-999 | the same, H first and other run ids and seeds (self_confirmed), H = 50.04, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1000 | P1B1-1000 | swapped: the claim bound to H = 50.04 (runs registered), G is the other (self_confirmed), n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1001 | P1B1-1001 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.004 (self_confirmed) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1002 | P1B1-1002 | the same, H with registered runs (self_confirmed), H = 50.004, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1003 | P1B1-1003 | the same, H first and other run ids and seeds (self_confirmed), H = 50.004, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1004 | P1B1-1004 | swapped: the claim bound to H = 50.004 (runs registered), G is the other (self_confirmed), n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1005 | P1B1-1005 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.00 (self_confirmed) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1006 | P1B1-1006 | the same, H with registered runs (self_confirmed), H = 50.00, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1007 | P1B1-1007 | the same, H first and other run ids and seeds (self_confirmed), H = 50.00, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1008 | P1B1-1008 | swapped: the claim bound to H = 50.00 (runs registered), G is the other (self_confirmed), n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1009 | P1B1-1009 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 51.00 (self_confirmed) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1010 | P1B1-1010 | the same, H with registered runs (self_confirmed), H = 51.00, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1011 | P1B1-1011 | the same, H first and other run ids and seeds (self_confirmed), H = 51.00, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1012 | P1B1-1012 | swapped: the claim bound to H = 51.00 (runs registered), G is the other (self_confirmed), n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1013 | P1B1-1013 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.001 (self_confirmed) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1014 | P1B1-1014 | the same, H with registered runs (self_confirmed), H = 50.001, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1015 | P1B1-1015 | the same, H first and other run ids and seeds (self_confirmed), H = 50.001, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1016 | P1B1-1016 | swapped: the claim bound to H = 50.001 (runs registered), G is the other (self_confirmed), n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1017 | P1B1-1017 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.04 (self_confirmed) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1018 | P1B1-1018 | the same, H with registered runs (self_confirmed), H = 50.04, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1019 | P1B1-1019 | the same, H first and other run ids and seeds (self_confirmed), H = 50.04, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1020 | P1B1-1020 | swapped: the claim bound to H = 50.04 (runs registered), G is the other (self_confirmed), n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1021 | P1B1-1021 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.00 (self_confirmed) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1022 | P1B1-1022 | the same, H with registered runs (self_confirmed), H = 50.00, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1023 | P1B1-1023 | the same, H first and other run ids and seeds (self_confirmed), H = 50.00, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1024 | P1B1-1024 | swapped: the claim bound to H = 50.00 (runs registered), G is the other (self_confirmed), n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1025 | P1B1-1025 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 51.00 (self_confirmed) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1026 | P1B1-1026 | the same, H with registered runs (self_confirmed), H = 51.00, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1027 | P1B1-1027 | the same, H first and other run ids and seeds (self_confirmed), H = 51.00, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1028 | P1B1-1028 | swapped: the claim bound to H = 51.00 (runs registered), G is the other (self_confirmed), n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1029 | P1B1-1029 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.04 (independent) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1030 | P1B1-1030 | the same, H with registered runs (independent), H = 50.04, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1031 | P1B1-1031 | the same, H first and other run ids and seeds (independent), H = 50.04, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1032 | P1B1-1032 | swapped: the claim bound to H = 50.04 (runs registered), G is the other (independent), n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1033 | P1B1-1033 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.004 (independent) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1034 | P1B1-1034 | the same, H with registered runs (independent), H = 50.004, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1035 | P1B1-1035 | the same, H first and other run ids and seeds (independent), H = 50.004, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1036 | P1B1-1036 | swapped: the claim bound to H = 50.004 (runs registered), G is the other (independent), n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1037 | P1B1-1037 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 50.00 (independent) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1038 | P1B1-1038 | the same, H with registered runs (independent), H = 50.00, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1039 | P1B1-1039 | the same, H first and other run ids and seeds (independent), H = 50.00, n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1040 | P1B1-1040 | swapped: the claim bound to H = 50.00 (runs registered), G is the other (independent), n 100000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1041 | P1B1-1041 | mean G = 50.0 (runs 20.00, 80.00 over 100000); another aggregate H exact 51.00 (independent) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1042 | P1B1-1042 | the same, H with registered runs (independent), H = 51.00, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1043 | P1B1-1043 | the same, H first and other run ids and seeds (independent), H = 51.00, n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1044 | P1B1-1044 | swapped: the claim bound to H = 51.00 (runs registered), G is the other (independent), n 100000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1045 | P1B1-1045 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.001 (independent) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1046 | P1B1-1046 | the same, H with registered runs (independent), H = 50.001, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1047 | P1B1-1047 | the same, H first and other run ids and seeds (independent), H = 50.001, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1048 | P1B1-1048 | swapped: the claim bound to H = 50.001 (runs registered), G is the other (independent), n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1049 | P1B1-1049 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.04 (independent) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1050 | P1B1-1050 | the same, H with registered runs (independent), H = 50.04, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1051 | P1B1-1051 | the same, H first and other run ids and seeds (independent), H = 50.04, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1052 | P1B1-1052 | swapped: the claim bound to H = 50.04 (runs registered), G is the other (independent), n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1053 | P1B1-1053 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 50.00 (independent) (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1054 | P1B1-1054 | the same, H with registered runs (independent), H = 50.00, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1055 | P1B1-1055 | the same, H first and other run ids and seeds (independent), H = 50.00, n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1056 | P1B1-1056 | swapped: the claim bound to H = 50.00 (runs registered), G is the other (independent), n 10000 (A-139) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1057 | P1B1-1057 | mean G = 50 (runs 20.0, 80.0 over 10000); another aggregate H exact 51.00 (independent) (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1058 | P1B1-1058 | the same, H with registered runs (independent), H = 51.00, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1059 | P1B1-1059 | the same, H first and other run ids and seeds (independent), H = 51.00, n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1060 | P1B1-1060 | swapped: the claim bound to H = 51.00 (runs registered), G is the other (independent), n 10000 (A-139) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1061 | P1B1-1061 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1062 | P1B1-1062 | E2 50.1, E3 49.9 (swapped), bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1063 | P1B1-1063 | control E2 50.0, E3 50.0, bound to E1 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1064 | P1B1-1064 | control E2 49.9, E3 49.9, bound to E1 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1065 | P1B1-1065 | reversed registration, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1066 | P1B1-1066 | other run ids and seeds, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1067 | P1B1-1067 | the others not cited, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1068 | P1B1-1068 | preselected_run, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1069 | P1B1-1069 | control preselected_run, E2 50.0, E3 50.0, bound to E1 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1070 | P1B1-1070 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1071 | P1B1-1071 | E2 50.1, E3 49.9 (swapped), bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1072 | P1B1-1072 | control E2 50.0, E3 50.0, bound to E2 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1073 | P1B1-1073 | control E2 49.9, E3 49.9, bound to E2 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1074 | P1B1-1074 | reversed registration, bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1075 | P1B1-1075 | other run ids and seeds, bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1076 | P1B1-1076 | the others not cited, bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1077 | P1B1-1077 | preselected_run, bound to E2 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1078 | P1B1-1078 | control preselected_run, E2 50.0, E3 50.0, bound to E2 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1079 | P1B1-1079 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1080 | P1B1-1080 | E2 50.1, E3 49.9 (swapped), bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1081 | P1B1-1081 | control E2 50.0, E3 50.0, bound to E3 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1082 | P1B1-1082 | control E2 49.9, E3 49.9, bound to E3 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1083 | P1B1-1083 | reversed registration, bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1084 | P1B1-1084 | other run ids and seeds, bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1085 | P1B1-1085 | the others not cited, bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1086 | P1B1-1086 | preselected_run, bound to E3 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1087 | P1B1-1087 | control preselected_run, E2 50.0, E3 50.0, bound to E3 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1088 | P1B1-1088 | best_of_runs k=2, E2 and E3 in other groups 49.9 / 50.1, bound to E1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1089 | P1B1-1089 | control best_of_runs k=2, E2 and E3 in other groups 50.0 / 50.0, bound to E1 (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1090 | P1B1-1090 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1091 | P1B1-1091 | E2 50.1, E3 49.9 (swapped), bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1092 | P1B1-1092 | control E2 50.0, E3 50.0, bound to E1 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1093 | P1B1-1093 | control E2 49.9, E3 49.9, bound to E1 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1094 | P1B1-1094 | reversed registration, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1095 | P1B1-1095 | other run ids and seeds, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1096 | P1B1-1096 | the others not cited, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1097 | P1B1-1097 | preselected_run, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1098 | P1B1-1098 | control preselected_run, E2 50.0, E3 50.0, bound to E1 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1099 | P1B1-1099 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1100 | P1B1-1100 | E2 50.1, E3 49.9 (swapped), bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1101 | P1B1-1101 | control E2 50.0, E3 50.0, bound to E2 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1102 | P1B1-1102 | control E2 49.9, E3 49.9, bound to E2 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1103 | P1B1-1103 | reversed registration, bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1104 | P1B1-1104 | other run ids and seeds, bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1105 | P1B1-1105 | the others not cited, bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1106 | P1B1-1106 | preselected_run, bound to E2 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1107 | P1B1-1107 | control preselected_run, E2 50.0, E3 50.0, bound to E2 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1108 | P1B1-1108 | E1 50% nearest_even, E2 49.9, E3 50.1, bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1109 | P1B1-1109 | E2 50.1, E3 49.9 (swapped), bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1110 | P1B1-1110 | control E2 50.0, E3 50.0, bound to E3 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1111 | P1B1-1111 | control E2 49.9, E3 49.9, bound to E3 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1112 | P1B1-1112 | reversed registration, bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1113 | P1B1-1113 | other run ids and seeds, bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1114 | P1B1-1114 | the others not cited, bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1115 | P1B1-1115 | preselected_run, bound to E3 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1116 | P1B1-1116 | control preselected_run, E2 50.0, E3 50.0, bound to E3 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1117 | P1B1-1117 | best_of_runs k=2, E2 and E3 in other groups 49.9 / 50.1, bound to E1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1118 | P1B1-1118 | control best_of_runs k=2, E2 and E3 in other groups 50.0 / 50.0, bound to E1 (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1119 | P1B1-1119 | literature only_result, a rounded 50 and two other studies 49.9 and 50.1: each meets 50, not each other (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1120 | P1B1-1120 | literature only_result, a rounded 50 and two other studies 50.0 and 50.0: one common value (control) (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1121 | P1B1-1121 | literature preselected_run, a rounded 50 and two other studies 49.9 and 50.1: each meets 50, not each other (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1122 | P1B1-1122 | literature preselected_run, a rounded 50 and two other studies 50.0 and 50.0: one common value (control) (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1123 | P1B1-1123 | best_of_runs with no run group on the bound fact, a rounded 50 and two runs 49.9 and 50.1 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1124 | P1B1-1124 | best_of_runs with no run group on the bound fact, a rounded 50 and two runs 50.0 and 50.0: one common value (control) (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1125 | P1B1-1125 | group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 49.98 and 50.02 (self_confirmed) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1126 | P1B1-1126 | group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 50.00 and 50.00: one common value (control) (self_confirmed) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1127 | P1B1-1127 | literature only_result, a rounded 50 and two other studies 49.9 and 50.1: each meets 50, not each other (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1128 | P1B1-1128 | literature only_result, a rounded 50 and two other studies 50.0 and 50.0: one common value (control) (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1129 | P1B1-1129 | literature preselected_run, a rounded 50 and two other studies 49.9 and 50.1: each meets 50, not each other (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1130 | P1B1-1130 | literature preselected_run, a rounded 50 and two other studies 50.0 and 50.0: one common value (control) (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1131 | P1B1-1131 | best_of_runs with no run group on the bound fact, a rounded 50 and two runs 49.9 and 50.1 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N1132 | P1B1-1132 | best_of_runs with no run group on the bound fact, a rounded 50 and two runs 50.0 and 50.0: one common value (control) (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N1133 | P1B1-1133 | group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 49.98 and 50.02 (independent) (A-140) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N1134 | P1B1-1134 | group statistic mean G = 50 (runs 20.0, 80.0 over 10000) and two other aggregates 50.00 and 50.00: one common value (control) (independent) (A-140) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1135 | P1B1-1135 | mean of rounded 0.1, 0.2 and 0.3 over 10000 items shown as 0 (three runs) (self_confirmed) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N1136 | P1B1-1136 | mean of rounded 0.0, 0.0 and 0.0 over 10000 items shown as 0 (three runs, control) (self_confirmed) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |
| N1137 | P1B1-1137 | mean of rounded 0.1, 0.2 and 0.3 over 10000 items shown as 0 (three runs) (independent) (A-138) | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N1138 | P1B1-1138 | mean of rounded 0.0, 0.0 and 0.0 over 10000 items shown as 0 (three runs, control) (independent) (A-138) | normal |  | ready | ready | （なし） | （なし） | はい |

追加 1138 件（twin_b 38、normal 362、anomaly 738）。期待と実測の一致 1138 件。
