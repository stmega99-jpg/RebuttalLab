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

種別: `twin_b` は P1a の対照の**元の構築**（根拠の値を本当に変える）、`normal` は正常入力、`anomaly` は新しい検査が止める入力。

| # | 対照 | 種別 | P1a の元 | 期待の状態 | 実測の状態 | 期待の理由集合 | 実測の理由集合 | 一致 |
|---|---|---|---|---|---|---|---|---|
| N1 | evidence change judged no_impact by an independent person (original construction: the fact value really changes) [P1a No.6] | twin_b | 6 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N2 | evidence changed (self) (original construction: the fact value really changes) [P1a No.27] | twin_b | 27 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed` | `approval_impact_pending`, `numeric_source_changed` | はい |
| N3 | evidence changed (independent) (original construction: the fact value really changes) [P1a No.28] | twin_b | 28 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N4 | evidence change judged by an author (original construction: the fact value really changes) [P1a No.29] | twin_b | 29 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N5 | evidence change judged at a lower level (original construction: the fact value really changes) [P1a No.30] | twin_b | 30 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N6 | evidence change judged as invalidating (original construction: the fact value really changes) [P1a No.31] | twin_b | 31 | blocked | blocked | `approval_invalidated`, `numeric_source_changed`, `signature_not_applicable` | `approval_invalidated`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N7 | judgement about another element does not cover (original construction: the fact value really changes) [P1a No.32] | twin_b | 32 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N8 | joint approval, one of two members changed, tolerance 2 (original construction: the fact value really changes) [P1a No.62] | twin_b | 62 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed` | `approval_impact_pending`, `numeric_source_changed` | はい |
| N9 | joint approval, both members changed, tolerance 2 (original construction: the fact value really changes) [P1a No.63] | twin_b | 63 | blocked | blocked | `approval_impact_pending`, `approval_invalidated`, `numeric_source_changed` | `approval_impact_pending`, `approval_invalidated`, `numeric_source_changed` | はい |
| N10 | joint approval, one member changed, tolerance 1 (original construction: the fact value really changes) [P1a No.64] | twin_b | 64 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed` | `approval_impact_pending`, `numeric_source_changed` | はい |
| N11 | evidence changed, derived claim not regenerated (original construction: the fact value really changes) [P1a No.65] | twin_b | 65 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed` | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed` | はい |
| N12 | dependency recorded against a past version (original construction: the fact value really changes) [P1a No.145] | twin_b | 145 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed` | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed` | はい |
| N13 | dependency digest contradicts the lineage of its version (original construction: the fact value really changes) [P1a No.146] | twin_b | 146 | blocked | blocked | `dependency_stale`, `lineage_inconsistent`, `numeric_source_changed` | `dependency_stale`, `lineage_inconsistent`, `numeric_source_changed` | はい |
| N14 | tolerated single-member change, document approved afterwards (original construction: the fact value really changes) [P1a No.153] | twin_b | 153 | blocked | blocked | `numeric_source_changed` | `numeric_source_changed` | はい |
| N15 | two members changed beyond the tolerance (original construction: the fact value really changes) [P1a No.154] | twin_b | 154 | blocked | blocked | `approval_invalidated`, `numeric_source_changed` | `approval_invalidated`, `numeric_source_changed` | はい |
| N16 | an author (case differs) judges the impact of a change (original construction: the fact value really changes) [P1a No.165] | twin_b | 165 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N17 | a normal version increase (original construction: the fact value really changes) [P1a No.242] | twin_b | 242 | blocked | blocked | `approval_impact_pending`, `numeric_source_changed` | `approval_impact_pending`, `numeric_source_changed` | はい |
| N18 | the lineage contradicts what an approval recorded for a version (original construction: the fact value really changes) [P1a No.282] | twin_b | 282 | blocked | blocked | `approval_invalidated`, `lineage_inconsistent`, `numeric_source_changed`, `signature_not_applicable` | `approval_invalidated`, `lineage_inconsistent`, `numeric_source_changed`, `signature_not_applicable` | はい |
| N19 | a dependency record contradicts what an approval recorded for a version (original construction: the fact value really changes) [P1a No.283] | twin_b | 283 | blocked | blocked | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed`, `signature_not_applicable`, `version_content_conflict` | `approval_impact_pending`, `dependency_stale`, `numeric_source_changed`, `signature_not_applicable`, `version_content_conflict` | はい |
| N20 | exact ratio 7/10 shown as 70% | normal |  | ready | ready | （なし） | （なし） | はい |
| N21 | observed counts 70/100 shown as 70% | normal |  | ready | ready | （なし） | （なし） | はい |
| N22 | rounded 0.7 with a declared hundredths resolution shown as 70% | normal |  | ready | ready | （なし） | （なし） | はい |
| N23 | exact ratio 2/3 rounded once from the exact value | normal |  | ready | ready | （なし） | （なし） | はい |
| N24 | a printed 74.84% quoted with its two printed places | normal |  | ready | ready | （なし） | （なし） | はい |
| N25 | a proportion fact shown as a proportion | normal |  | ready | ready | （なし） | （なし） | はい |
| N26 | a very small exact ratio shown with enough places | normal |  | ready | ready | （なし） | （なし） | はい |
| N27 | a per-class macro-free recall with its class named (independent) | normal |  | ready | ready | （なし） | （なし） | はい |
| N28 | binding updated to a changed fact, the sentence is stale | anomaly |  | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N29 | the fact is in percent, the claim says identity but the sentence is a proportion | anomaly |  | blocked | blocked | `numeric_scale_mismatch` | `numeric_scale_mismatch` | はい |
| N30 | the sentence is about another metric than the bound fact | anomaly |  | blocked | blocked | `numeric_context_mismatch` | `numeric_context_mismatch` | はい |
| N31 | more places than the printed value has | anomaly |  | blocked | blocked | `numeric_precision_overstated` | `numeric_precision_overstated` | はい |
| N32 | a reduced display that is not the same over the reported interval | anomaly |  | draft_only | draft_only | `numeric_display_ambiguous` | `numeric_display_ambiguous` | はい |
| N33 | an unknown rounding method with fewer digits than printed | anomaly |  | draft_only | draft_only | `numeric_display_ambiguous` | `numeric_display_ambiguous` | はい |
| N34 | an unknown rounding method quoted verbatim | normal |  | ready | ready | （なし） | （なし） | はい |
| N35 | 0.04 percent shown as 0.0 percent | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N36 | 9999/10000 shown as 100.0 percent | anomaly |  | blocked | blocked | `numeric_boundary_misrepresented` | `numeric_boundary_misrepresented` | はい |
| N37 | observed counts that disagree with the value | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N38 | n_eval that disagrees with the counts | anomaly |  | blocked | blocked | `numeric_fact_inconsistent` | `numeric_fact_inconsistent` | はい |
| N39 | counts on a mean over runs | anomaly |  | blocked | blocked | `numeric_context_mismatch`, `numeric_fact_inconsistent` | `numeric_context_mismatch`, `numeric_fact_inconsistent` | はい |
| N40 | a ratio slot bound to the counts that is not the counts | anomaly |  | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N41 | a binding to a fact that is not there | anomaly |  | blocked | blocked | `numeric_source_not_found` | `numeric_source_not_found` | はい |
| N42 | a binding to a fact the claim does not cite | anomaly |  | blocked | blocked | `numeric_source_not_cited` | `numeric_source_not_cited` | はい |
| N43 | a displayed number with no binding | anomaly |  | draft_only | draft_only | `numeric_binding_missing` | `numeric_binding_missing` | はい |
| N44 | a binding to a slot that does not exist | anomaly |  | blocked | blocked | `numeric_binding_unknown_slot` | `numeric_binding_unknown_slot` | はい |
| N45 | a condition of the fact that is not known | anomaly |  | draft_only | draft_only | `numeric_condition_unknown` | `numeric_condition_unknown` | はい |
| N46 | a condition that is legitimately not applicable | normal |  | ready | ready | （なし） | （なし） | はい |
| N47 | an own experiment said to be an original report | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N48 | a scale conversion that is not in the closed list | anomaly |  | blocked | blocked | `unsupported_numeric_rule` | `unsupported_numeric_rule` | はい |
| N49 | the binding names an older version without a recorded history | anomaly |  | draft_only | draft_only | `numeric_source_version_unverified` | `numeric_source_version_unverified` | はい |
| N50 | the binding names an older version and the lineage records that fact | normal |  | ready | ready | （なし） | （なし） | はい |
| N51 | the displayed number cannot be rendered: no number mismatch is invented | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N52 | an old flag instead of display_unit is not accepted | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N53 | the binding names observed counts that the fact does not have | anomaly |  | draft_only | draft_only | `numeric_fact_incomplete` | `numeric_fact_incomplete` | はい |
| N54 | one observation reported twice with different values (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N55 | the contradiction stays when the citation is removed (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N56 | the contradiction stays when a third fact is bound instead (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | はい |
| N57 | the contradiction stays when the elements are listed in another order (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N58 | the contradiction stays under independent approvals (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N59 | the contradiction stays when a best_of_runs selection is declared (A-63) | anomaly |  | blocked | blocked | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | `numeric_fact_contradiction`, `numeric_selection_undisclosed` | はい |
| N60 | a contradiction about another estimand does not stop an unrelated claim (A-63) | normal |  | ready | ready | （なし） | （なし） | はい |
| N61 | a fact is moved to another split under the same id without a record (A-64) | anomaly |  | blocked | blocked | `evidence_change_unrecorded` | `evidence_change_unrecorded` | はい |
| N62 | the same move with a recorded relevance change (A-64) | normal |  | ready | ready | （なし） | （なし） | はい |
| N63 | a duplicate registration retired with a record (A-64) | normal |  | ready | ready | （なし） | （なし） | はい |
| N64 | a retired fact is bound (A-64) | anomaly |  | blocked | blocked | `numeric_source_retired` | `numeric_source_retired` | はい |
| N65 | a resolution after the approval leaves the approval pending (A-64) | anomaly |  | draft_only | draft_only | `approval_impact_pending` | `approval_impact_pending` | はい |
| N66 | a resolution after an independent approval cannot be judged away (A-64) | anomaly |  | draft_only | draft_only | `approval_impact_pending`, `signature_not_applicable` | `approval_impact_pending`, `signature_not_applicable` | はい |
| N67 | a resolution of a row that is not in the register (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N68 | a resolution that corrects a fact to itself (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N69 | a correction without a correction target (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N70 | a correction to a row that does not exist (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N71 | two resolutions of one row (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N72 | corrections that form a cycle (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid`, `numeric_fact_contradiction` | `evidence_resolution_invalid`, `numeric_fact_contradiction` | はい |
| N73 | a retired fact id is used again in a later version (A-64) | anomaly |  | blocked | blocked | `evidence_resolution_invalid` | `evidence_resolution_invalid` | はい |
| N74 | a fact that is not in the trusted register (A-64) | anomaly |  | blocked | blocked | `evidence_register_entry_missing` | `evidence_register_entry_missing` | はい |
| N75 | a register row with another digest for the same version (A-64) | anomaly |  | blocked | blocked | `evidence_register_conflict` | `evidence_register_conflict` | はい |
| N76 | the same observation registered twice under two ids (A-65) | normal |  | ready | ready | （なし） | （なし） | はい |
| N77 | equal values of two runs that might be one observation are only recorded (A-65, D-4) | normal |  | ready | ready | （なし） | （なし） | はい |
| N78 | other values of two runs that might be one observation hold the claim (A-65) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |
| N79 | an exact value and a rounded value of one observation are compatible (A-65) | normal |  | ready | ready | （なし） | （なし） | はい |
| N80 | an exact value outside the interval of the rounded value of one observation (A-65) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N81 | the same observation with different counts (A-65) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N82 | two runs with different values and no selection disclosed (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N83 | an uncited run with another value still needs a disclosure (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N84 | declared the only result while another run exists (A-66) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N85 | best of two runs with both runs registered and the maximum reported (A-66) | normal |  | ready | ready | （なし） | （なし） | はい |
| N86 | best of three runs when two are registered (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N87 | best of one run when two are registered (A-66) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N88 | best of two runs but the reported value is not the maximum (A-66) | anomaly |  | blocked | blocked | `numeric_selection_conflict` | `numeric_selection_conflict` | はい |
| N89 | best of runs with no run group (A-66) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate`, `numeric_selection_undisclosed` | `numeric_competing_candidate`, `numeric_selection_undisclosed` | はい |
| N90 | a preselection declared by name does not lift the hold (A-66) | anomaly |  | draft_only | draft_only | `numeric_selection_undisclosed` | `numeric_selection_undisclosed` | はい |
| N91 | a mean over registered runs of one group (A-66) | normal |  | ready | ready | （なし） | （なし） | はい |
| N92 | two populations, the sentence does not say which (A-67) | anomaly |  | draft_only | draft_only | `numeric_condition_unreviewed` | `numeric_condition_unreviewed` | はい |
| N93 | two populations, the sentence names the one it is about (A-67) | normal |  | ready | ready | （なし） | （なし） | はい |
| N94 | the sentence names a population the fact is not about (A-67) | anomaly |  | blocked | blocked | `numeric_context_mismatch` | `numeric_context_mismatch` | はい |
| N95 | free-text claim judged by a person (original construction) [P1a No.11] | twin_b | 11 | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N96 | plan template (original construction) [P1a No.15] | twin_b | 15 | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N97 | document changed (independent) (original construction) [P1a No.33] | twin_b | 33 | draft_only | draft_only | `approval_impact_pending`, `document_unclaimed_text`, `signature_not_applicable` | `approval_impact_pending`, `document_unclaimed_text`, `signature_not_applicable` | はい |
| N98 | document changed (self) (original construction) [P1a No.34] | twin_b | 34 | draft_only | draft_only | `approval_impact_pending`, `document_unclaimed_text` | `approval_impact_pending`, `document_unclaimed_text` | はい |
| N99 | free-text claim without approval (original construction) [P1a No.59] | twin_b | 59 | draft_only | draft_only | `approval_missing`, `human_judgment_required`, `unsupported_free_text` | `approval_missing`, `human_judgment_required`, `unsupported_free_text` | はい |
| N100 | causal claim needs rules that are not implemented (original construction) [P1a No.81] | twin_b | 81 | blocked | blocked | `claim_template_mismatch`, `unsupported_rule_required` | `claim_template_mismatch`, `unsupported_rule_required` | はい |
| N101 | comparison claim needs rules that are not implemented (original construction) [P1a No.82] | twin_b | 82 | blocked | blocked | `claim_template_mismatch`, `unsupported_rule_required` | `claim_template_mismatch`, `unsupported_rule_required` | はい |
| N102 | unknown claim type (original construction) [P1a No.86] | twin_b | 86 | blocked | blocked | `claim_template_mismatch`, `unsupported_claim_type` | `claim_template_mismatch`, `unsupported_claim_type` | はい |
| N103 | document change judged no_impact is not enough (independent) (original construction) [P1a No.123] | twin_b | 123 | blocked | blocked | `approval_impact_pending`, `document_span_invalid`, `signature_not_applicable` | `approval_impact_pending`, `document_span_invalid`, `signature_not_applicable` | はい |
| N104 | document change judged no_impact is not enough (self) (original construction) [P1a No.124] | twin_b | 124 | blocked | blocked | `approval_impact_pending`, `document_span_invalid` | `approval_impact_pending`, `document_span_invalid` | はい |
| N105 | C element present, no claim record (original construction) [P1a No.140] | twin_b | 140 | blocked | blocked | `document_unclaimed_text`, `structural_conflict` | `document_unclaimed_text`, `structural_conflict` | はい |
| N106 | two claim records for one C element (original construction) [P1a No.141] | twin_b | 141 | blocked | blocked | `document_claim_text_missing`, `structural_conflict` | `document_claim_text_missing`, `structural_conflict` | はい |
| N107 | pseudo items with other digests in an old and a new approval are history (original construction) [P1a No.287] | twin_b | 287 | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N108 | a document that states the claim sentence and a bibliography number outside the claim spans | anomaly |  | draft_only | draft_only | `document_unclaimed_text` | `document_unclaimed_text` | はい |
| N109 | a document with whitespace and line breaks around the claim sentence | normal |  | ready | ready | （なし） | （なし） | はい |
| N110 | the claim sentence is contained in the document but its span covers more | anomaly |  | blocked | blocked | `document_claim_text_missing` | `document_claim_text_missing` | はい |
| N111 | a document whose claim sentence says 61.0% while the claim says 74.8% | anomaly |  | blocked | blocked | `document_claim_text_missing` | `document_claim_text_missing` | はい |
| N112 | a span with a wrong digest | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N113 | a span outside the text | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N114 | two spans that overlap | anomaly |  | blocked | blocked | `document_claim_text_missing`, `document_span_invalid`, `structural_conflict` | `document_claim_text_missing`, `document_span_invalid`, `structural_conflict` | はい |
| N115 | a claim with no span in the document | anomaly |  | blocked | blocked | `document_claim_text_missing`, `document_unclaimed_text` | `document_claim_text_missing`, `document_unclaimed_text` | はい |
| N116 | a span for a claim that does not exist | anomaly |  | blocked | blocked | `document_span_invalid` | `document_span_invalid` | はい |
| N117 | full-width spaces before the claim sentence: positions are code points, not bytes | normal |  | ready | ready | （なし） | （なし） | はい |
| N118 | a claim sentence that cannot be rendered: the document structure is not evaluated | anomaly |  | blocked | blocked | `template_slot_invalid` | `template_slot_invalid` | はい |
| N119 | a procedural free text classified as a pointer and judged | normal |  | ready | ready | （なし） | （なし） | はい |
| N120 | a procedural free text classified and judged by an independent person | normal |  | ready | ready | （なし） | （なし） | はい |
| N121 | a procedural free text without a class | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N122 | a procedural free text whose class nobody judged | anomaly |  | draft_only | draft_only | `human_judgment_required` | `human_judgment_required` | はい |
| N123 | a procedural free text with a class outside the closed list | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N124 | a scientific free text is never machine-confirmed by an approval | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N125 | a scientific free text classified as a pointer is still held | anomaly |  | draft_only | draft_only | `unsupported_free_text` | `unsupported_free_text` | はい |
| N126 | a free-text class on a claim that has a template | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N127 | a plan statement for a descriptive estimate | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N128 | a value statement for a procedural report | anomaly |  | blocked | blocked | `claim_template_mismatch` | `claim_template_mismatch` | はい |
| N129 | percent rendering of a ratio (original construction) [P1a No.16] | twin_b | 16 | blocked | blocked | `numeric_value_mismatch` | `numeric_value_mismatch` | はい |
| N130 | joint condition violated (self) (original construction) [P1a No.70] | twin_b | 70 | blocked | blocked | `evidence_change_unrecorded`, `joint_condition_violated`, `numeric_context_mismatch` | `evidence_change_unrecorded`, `joint_condition_violated`, `numeric_context_mismatch` | はい |
| N131 | literature report resting on own experiment only (original construction) [P1a No.77] | twin_b | 77 | blocked | blocked | `numeric_source_mode_mismatch`, `structural_conflict` | `numeric_source_mode_mismatch`, `structural_conflict` | はい |
| N132 | literature report and causal claim together keep both frames (original construction) [P1a No.83] | twin_b | 83 | blocked | blocked | `numeric_source_mode_mismatch`, `structural_conflict`, `unsupported_rule_required` | `numeric_source_mode_mismatch`, `structural_conflict`, `unsupported_rule_required` | はい |
| N133 | a cited element changed after the document approval (original construction) [P1a No.137] | twin_b | 137 | draft_only | draft_only | `approval_impact_pending`, `numeric_selection_undisclosed` | `approval_impact_pending`, `numeric_selection_undisclosed` | はい |
| N134 | a cited element changed (independent) (original construction) [P1a No.138] | twin_b | 138 | draft_only | draft_only | `approval_impact_pending`, `numeric_selection_undisclosed`, `signature_not_applicable` | `approval_impact_pending`, `numeric_selection_undisclosed`, `signature_not_applicable` | はい |
| N135 | a published value with a recorded check that agrees | normal |  | ready | ready | （なし） | （なし） | はい |
| N136 | a published value checked by a non-author in an independent case | normal |  | ready | ready | （なし） | （なし） | はい |
| N137 | a secondary citation with a recorded check that agrees | normal |  | ready | ready | （なし） | （なし） | はい |
| N138 | a published value declared but never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N139 | a secondary citation never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N140 | an author summary never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N141 | a figure reading never checked | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N142 | a check recorded as withdrawn | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N143 | a check recorded as disagreeing | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N144 | a check made by an author in an independent case | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N145 | a check record that is not among the citations | anomaly |  | draft_only | draft_only | `numeric_source_unverified` | `numeric_source_unverified` | はい |
| N146 | a check record that names another content of the fact | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N147 | a check record for another locator than the fact's | anomaly |  | blocked | blocked | `numeric_source_record_mismatch` | `numeric_source_record_mismatch` | はい |
| N148 | a published value bound to a sentence that says own experiment | anomaly |  | blocked | blocked | `numeric_source_mode_mismatch` | `numeric_source_mode_mismatch` | はい |
| N149 | the trusted minimum rules version is above the input's | anomaly |  | blocked | blocked | `rules_version_below_trusted` | `rules_version_below_trusted` | はい |
| N150 | a ready P1a input is not submittable | anomaly |  | blocked | blocked | `legacy_input_not_submittable` | `legacy_input_not_submittable` | はい |
| N151 | an approval of the old rules version | anomaly |  | draft_only | draft_only | `approval_rules_version_changed` | `approval_rules_version_changed` | はい |
| N152 | two exact values of one observation that differ (A-50) | anomaly |  | blocked | blocked | `numeric_fact_contradiction` | `numeric_fact_contradiction` | はい |
| N153 | one run id with another seed: it is not known whether it is one observation (A-50) | anomaly |  | draft_only | draft_only | `numeric_competing_candidate` | `numeric_competing_candidate` | はい |

追加 153 件（twin_b 38、normal 27、anomaly 88）。期待と実測の一致 153 件。
