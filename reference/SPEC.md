# 独立参照評価器 P1a 仕様

- 基準コミット: `9b965d0a85b96201ec7f2cd30f54ed96ce927782`
- 実装: `refeval/`（Python 標準ライブラリだけ）、試験: `tests/`（標準ライブラリの `unittest`）
- 位置づけ: 製品本体から独立した**全再評価器**の骨格。製品には接続しない。P1b 以降の課題は §12。
- この文書にない挙動は仕様にない。**実装していないものを実装済みとは書かない**（§10、§11）。

## 1. 独立性

- 標準ライブラリだけを import する。製品のモジュールを import しない。製品の判定関数、解析器、正規化関数、描画関数をコピーしない。
- 共有するのは、この仕様が定義するデータ仕様、閉じた語彙、規則表だけ（`refeval/vocab.py`。判定の処理を含まない）。ダイジェストの形式（§3）は製品の D1 と同じ形を**仕様として**定めたもので、実装は別に書いてある。
- 検査（`tests/test_independence.py`）: import の静的検査（標準ライブラリと `refeval` だけ）、製品モジュール名の禁止、パッケージの時計・乱数・ネットワーク・ファイル・プロセスの各モジュールの禁止、動的コード・ファイルを開く呼び出しの禁止、製品の関数と AST が同一の関数がないこと（製品があるときだけ。最善の努力であり、改名したコピーは検出しない）、製品を含まない複製での全試験の通過、作業ディレクトリ・環境変数・タイムゾーンに依存しないこと。

## 2. 凍結入力（`refeval-input/1`）

評価は `evaluate(frozen)` だけ。`frozen` は JSON の値（辞書、リスト、文字列、整数、真偽、null）。**浮動小数点は入力に現れてはならない**（数は整数、または十進文字列）。閉じたスキーマで、**未知のキーはすべて不正**。`ready`、`valid`、`verified`、`approved`、`verdict`、`status`、`state`、`ok` など判定済みを表すキー名（`vocab.FORBIDDEN_FLAGS`）は、見つかった時点で入力不正とし、信用しない。

| 項目 | 内容 |
|---|---|
| `schema` | `"refeval-input/1"` |
| `case_id` | 案件 ID |
| `target` | 提出先 `venue`、提出版 `submission_version` |
| `authors` | 著者の人物 ID の一覧（独立性の判定に使う） |
| `mode` | 運用モード。`self_confirmed`（自己確認）または `independent`（独立確認） |
| `evaluation_time` | 評価時点（非負の整数。時計は読まない） |
| `rules` | `rules_version`（現在の規則版）、`min_spec_version`（最低許容仕様版） |
| `elements` | 要素の一覧。要素 `id`、種類 `kind`（E/S/C/R/X/T/D）、版 `version`、内容 `content`（JSON の辞書）、宣言ダイジェスト `content_digest`、依存 `depends_on`（依存先の `id`、`version`、`digest`）。任意: `requires_approval`、`draft_digest`（未確定の下書きの内容ダイジェスト）、`lineage`（過去の版 `version`・`digest` の系譜） |
| `document` | 文書要素 `element_id`（種類 D）と、含める要素 `includes` |
| `claims` | 主張の一覧（§7）。`claim_id`、`element_id`（種類 C）、`claim_types`、`attributes`（7 属性）、`rules_required`、`cites`、任意の `rendering` |
| `joint_conditions` | 共同条件（任意）。`id`、`members`、`rule`、`params`、`requires_approval`、`min_changed_members` |
| `approvals` | 承認の一覧（§6） |
| `signatures` | 署名の抽象入力（§4） |
| `impact_judgements` | 影響判定（任意）。`approval_id`、`element_id`、`from_digest`、`to_digest`、`outcome`（`no_impact`/`invalidates`）、`judged_by`、`level`、`at` |
| `revocation_history` | 失効履歴（任意）。`approval_id`、`kind`（`withdrawn`/`explicit_revocation`）、`by`、`at` |
| `warnings` | 警告（任意）。`severity`（`info`/`minor`/`critical`）、`raised_at`、`resolved_at`、`resolved_by` |
| `artifact_inventory` | 成果物目録。`name`、`element_id`、`digest` |

要素の要件: 内容ダイジェストは評価器が `element_digest(kind, content)` で**再計算**する。宣言値は照合に使うだけで、信用しない。以降の評価は再計算した値を使う。

時刻の整合は入力の不正として扱う: 承認の `granted_at` が評価時点より後、影響判定・失効の `at` が承認の `granted_at` より前または評価時点より後、警告の解決が発生より前、などは `input_invalid`。

## 3. 正規化とダイジェスト

`canonical(x)` は、キーを整列し、区切りを `,` と `:`、非 ASCII を保持、NaN を拒否して JSON にし、UTF-8 にしたもの。`digest(x)` はその SHA-256（小文字の 16 進）。

- 要素: `element_digest(kind, content) = digest({"kind": kind, "content": content})`。依存、版、系譜は含まない（依存の変化は、別に検出する）。
- 承認の核: `approval_core_digest(a) = digest(a から signature_id を除いたもの)`。署名が覆う対象。
- 主張レコードの束縛: 承認の `bound` では、`claim:<claim_id>` の擬似 ID が `digest(主張レコード)` を指す（属性の変更を、承認が見逃さないため）。

既知ベクトル（`tests/test_invariants.py`）: `digest({"a": 1}) = 015abd7f5cc57a2dd94b7590f04ad8084273905ee33ec5cebeae62276a97f862`。

## 4. 信頼境界と四つの状態

署名の暗号学的検証そのものは P1a の対象外。入力 `signatures` の各行 `verification`（`verified`/`failed`/`not_checked`）は、**外部の検証者が出した結果の抽象入力**であり、この評価器が信用してよい**唯一の**判定済みの入力である。本体接続時の実署名検証（Ed25519 など）と混同しない。評価器が署名について計算するのは、署名が**現在の版に適用できるか**だけ。

| 状態 | 値 | 決め方 |
|---|---|---|
| ① 署名の真正性 | `authentic` / `not_authentic` / `unverified` / `none` | `verification` の写し（`verified`、`failed`、`not_checked`）。署名の参照がなければ `none` |
| ② 署名の現版への適用性 | `applies`、または最初に当てはまる失敗: `below_min_spec`、`signer_mismatch`、`signed_digest_mismatch`、`wrong_case`、`wrong_target`、`stale_binding`、署名なしは `none` | 署名の形式の版、署名者と承認者、`signed_digest` と承認の核の再計算、案件、提出先、束縛した版が現在か（影響判定でカバーされた変更は現在とみなす） |
| ③ 承認の現在の有効性 | `valid`、`foreign_case`、`withdrawn`、`revoked`、`target_mismatch`、`below_min_spec`、`rules_version_changed`、`expired`、`invalidated`、`impact_pending`、`not_independent`（この順で最初のもの） | §6 |
| ④ 提出可否 | `ready` / `draft_only` / `blocked` | 停止理由の集合だけから決める（§5） |

状態①②は署名ごと（②は承認ごと）、③は承認ごと、④は全体の結果。互いに独立で、例えば「真正だが現版に適用できない」「署名は適用できるが承認は撤回済み」が結果に現れる。

## 5. 提出可否と停止理由

停止理由は**集合**。各理由は重大度 `block` または `hold` を持つ。提出可否は理由の集合だけの関数: `block` が 1 つでもあれば `blocked`、なければ `hold` が 1 つでもあれば `draft_only`、理由が空なら `ready`。ある理由の解消は、その理由だけを集合から除く。他の理由は残る。承認で解消できる理由は `human_judgment_required` だけ（その主張の承認が `judgment_for` で対象の属性を列挙している場合）。`missing_information` と `structural_conflict` は、どの承認があっても残る。

評価器の内部の例外は `evaluator_error`（`block`）になり、決して `ready` にならない。

出力（`refeval-result/1`）: `submission`、`reasons`（`code`、`subject`、`detail`、`severity`。整列済み）、`reason_codes`、`approvals`（承認ごとの `validity`、`binding`、`problems`、`signature`）、`signatures`、`requirements`（必須承認と、それを満たした承認）、`claims`（要する人の判断と、承認でカバーされた判断）、`input_digest`、`not_evaluated`（未評価の項目の一覧）。

## 6. 承認と失効

承認は、種類（`element`、`claim`、`document`、`joint`）と対象 `subject` を持ち、**束縛**（`bound`: 要素 ID、版、ダイジェスト）を記録する。評価器は、種類ごとに**現在あるべき束縛**を、全状態から再計算する。

| 種類 | あるべき束縛 |
|---|---|
| `element` | 対象要素とその依存の閉包 |
| `claim` | 主張の要素とその依存の閉包、引用する要素の閉包、`claim:<id>`（主張レコード） |
| `document` | 文書要素、含める要素のそれぞれの依存の閉包、すべての `claim:<id>` |
| `joint` | 共同条件の構成要素 |

束縛と現在の比較（ID ごと）: 同じダイジェストなら変化なし。違えば、その承認、その要素、旧ダイジェスト、新ダイジェスト（要素の削除は null、新規の依存は旧が null）に一致する影響判定を探す。`invalidates` があれば**失効**。`no_impact` が、承認以上の水準で、独立承認なら著者以外の人によるものであれば**カバー済み**。なければ**影響判定待ち**。

- **共同条件の承認**: `min_changed_members`（k）を持つ。カバーされていない変更が k 未満なら有効（許容）。k 以上で、k が 2 以上なら**失効**（複数変更で初めて生じる失効）、k が 1 なら影響判定待ち。共同条件の機械的な規則（`equal_field`、`declared_in`）は、承認の有効性とは別に、常に評価する。
- **無関係な変更**: 承認の束縛にも、要素の閉包にも入らない要素の変更は、どの承認にも影響しない。
- **戻し変更（X→Y→X）**: 評価は全状態からの再評価なので、現在の内容が承認時と同じダイジェストなら、版番号が変わっていても束縛は変化なし。ただし、失効履歴の撤回・明示失効は、内容が戻っても残る。
- **承認撤回・明示失効**: `revocation_history` の記録で決まる。
- **新規依存の追加**: あるべき束縛に新しい ID が入る。旧が null の影響判定がなければ影響判定待ち。
- **未確定の下書き編集**: `draft_digest` が確定版と異なれば、`uncommitted_draft_edit`（`hold`）。承認の有効性には触れない（承認は確定版に束縛される）。
- **規則版変更**: 承認の `rules_version` が現在の規則版と違えば `rules_version_changed`。
- **旧形式への降格**: 承認または署名の `spec_version` が `min_spec_version` より小さければ、承認は `below_min_spec`、署名は `below_min_spec`（適用できない）。評価器の最大版（2）より大きければ `unsupported_spec_version`（`block`）。
- **有効期限**: `expires_at` が評価時点以前なら `expired`。
- **別案件への流用**: `case_id` が違う承認は、数えず、常に `approval_foreign_case`（`block`）。提出先・提出版が違う承認は `target_mismatch`（`hold`）。

必須承認（`requirements`）:

- 文書の承認は常に必要。主張の承認は、運用モードが独立確認のとき、または人の判断が要る主張のときに必要。`requires_approval` を持つ要素と、共同条件の承認は、そう指定されたときに必要。
- 水準は `self` < `independent`。独立確認のモードでは `independent` が必要。独立水準の承認は、署名の参照が必要で、承認者が著者であってはならない。
- 必須承認は、問題のない承認が 1 件あれば満たされる。古い承認が残っていても、新しい承認が有効であれば、古い承認の問題は理由にならない。候補がすべて問題を持てば、その問題がすべて理由になる。候補がなければ `approval_missing`。

警告: 重大度 `critical` で `resolved_at` のないものは、承認の前後を問わず `critical_warning_open`（`hold`）。承認の後に出たものは `detail` に記す。

## 7. 科学的主張の外枠

**属性の名称は暫定**である。統合仕様 v1.2 の 7 属性の名称は、このリポジトリに記録がなかったため、P1a では次の表（`vocab.ATTRIBUTES`、`ATTRIBUTE_VALUES`、`APPLIES_TO`）を仮に置いた。名称と値の語彙は表の 1 か所で変更でき、判定のコードには埋め込んでいない。**統合仕様との突き合わせは、技術統括の確認事項**（§12）。

| 属性 | 値（閉じた語彙） | 適用される主張の種類 |
|---|---|---|
| `estimand`（推定対象） | proportion、mean、difference、ratio、correlation | descriptive_estimate、comparison、association、causal |
| `population`（対象集団） | sample、population、subgroup | すべて |
| `comparator`（比較対象） | baseline、control、prior_work | comparison、causal |
| `inference_mode`（推論の様式） | hypothesis_test、estimation_only、descriptive_only | descriptive_estimate、comparison、association、causal |
| `multiplicity`（多重性の扱い） | single_test、corrected、uncorrected_declared | 上と同じ。かつ `inference_mode` が `hypothesis_test` のとき |
| `design`（研究設計） | randomized、observational | causal |
| `evidence_basis`（根拠の種類） | own_experiment、literature、both | すべて |

- 主張の種類（`vocab.CLAIM_TYPES`）: `descriptive_estimate`、`comparison`、`association`、`causal`、`literature_report`、`procedural_report`。暫定の規則表（`vocab.RULES_NEEDED`）: comparison は R1・R2、association は R3、causal は R4・R5、他の種類は規則を要しない。
- 主張の種類 `claim_types` は複数を取れる。属性は、**いずれかの種類で適用されれば適用される**（複数が同時に成立する場合に、必要な検査が消えない）。
- 各属性の宣言 `declaration` は `declared`、`unknown`、`not_applicable` の 3 つ。区別は次の通り。
  - 適用される属性が `unknown`: `missing_information`（`hold`、承認で解消できない）。
  - 適用される属性が `not_applicable`、適用されない属性が `declared`、値が語彙の外、文献報告が自己の実験のみに依拠: `structural_conflict`（`block`、承認で解消できない）。
  - `needs_judgment` が真、または `rendering` がない自由記述の主張: `human_judgment_required`（`hold`）。その主張の承認の `judgment_for` が、対象の属性名（自由記述なら `rendering`）を列挙していれば解消する。
- `multiplicity` は、`inference_mode` が宣言されるまで適用性を決められないので、その属性の評価を待つ（`inference_mode` の欠落は別に報告される）。
- **規則 R1〜R14 は P1a では実装しない**。主張の種類が要する規則（`vocab.RULES_NEEDED`。暫定の表）と、主張が `rules_required` で挙げた規則が、`IMPLEMENTED_RULES`（空）にない場合は `unsupported_rule_required`（`block`）。R1〜R14 にない ID は `unknown_rule`、閉じた種類にない主張の種類は `unsupported_claim_type`。したがって、規則を要する主張（comparison、association、causal）は P1a では ready にならない。**過剰拒否は P1a の既知の限界**であり、誤通過を避けるための設計である。

## 8. テンプレートと数値

- テンプレートは閉じた表（`vocab.TEMPLATES`）: `value_statement`、`plan_statement`（完成）、`comparison_statement`（**未完成**。`complete` が偽で、描画しない）。スロットは種類（`choice`、`entity`、`dataset`、`number`）と閉じた語彙・正規表現で検査し、集合は過不足なく一致しなければならない。
- 再描画は、評価器がスロットから文面を作り、主張の `rendering.text` と、主張の要素の本文 `content.text` の両方と一致することを確認する。
- 数値スロットは `{"decimal": "74.84", "places": 1}` または `{"ratio": [60, 100], "places": 1, "percent": true}`。`places` は 0〜6。値は `fractions.Fraction`（厳密な有理数）、丸めは整数演算の**偶数丸め**（ties to even）。`float` は一切使わない。`percent` は 100 倍して `%` を付ける。負の値が 0 に丸まるとき、符号は付かない（`0.0`）。
- 現行仕様との照合: 丸めの規則は、`p0/FORMAT-CONVENTIONS.md` §6（builder の偶数丸め）と同じ規則を、別の実装で書いた。照合は P1a では `decimal.quantize(ROUND_HALF_EVEN)` との一致（試験の外部オラクル。12,824 件）までで、**製品の `round_fraction` との直接の照合は P1b 以降**。

## 9. 停止理由の語彙

重大度 `block` は提出可否を `blocked` にし、`hold` は `draft_only` にする。

<!-- reasons:start -->
| 理由コード | 重大度 | 系統 | 承認で解消可 | 意味 |
|---|---|---|---|---|
| `input_invalid` | block | input | いいえ | 入力が閉じたスキーマに合わない（未知のキー、型の違い、浮動小数点、判定済みフラグ、重複 ID、時刻の矛盾、存在しない参照）。以後の評価はしない |
| `unsupported_schema_version` | block | input | いいえ | 入力のスキーマ版がこの評価器の対象外 |
| `rules_version_unsupported` | block | input | いいえ | 規則版がこの評価器の対象外 |
| `unsupported_spec_version` | block | input | いいえ | 承認または署名の形式の版が、この評価器の最大版（2）より新しい |
| `unsupported_claim_type` | block | input | いいえ | 閉じた主張の種類にない値 |
| `unsupported_joint_rule` | block | input | いいえ | 閉じた共同条件の規則にない値、または引数の形が違う |
| `unknown_rule` | block | input | いいえ | R1〜R14 にない規則 ID が要求された |
| `unsupported_rule_required` | block | input | いいえ | 主張が R1〜R14 の規則を要するが、P1a は実装していない（P1b） |
| `evaluator_error` | block | input | いいえ | 評価器の内部の例外。決して ready にならない |
| `content_digest_mismatch` | block | integrity | いいえ | 宣言された内容ダイジェストが、再計算した値と違う |
| `dependency_missing` | block | integrity | いいえ | 依存先の要素が存在しない |
| `dependency_cycle` | block | integrity | いいえ | 依存の循環 |
| `dependency_stale` | block | integrity | いいえ | 要素が記録している依存先のダイジェストが、依存先の現在の内容と違う（派生物の作り直しが要る） |
| `lineage_inconsistent` | block | integrity | いいえ | 版の系譜が増加していない、または現在の版のダイジェストと矛盾する |
| `document_reference_invalid` | block | integrity | いいえ | 文書が存在しない要素を含む、または文書要素が種類 D でない |
| `artifact_digest_mismatch` | block | integrity | いいえ | 成果物目録のダイジェストが、要素の現在の内容と違う |
| `artifact_missing_from_inventory` | block | integrity | いいえ | 文書要素が成果物目録にない |
| `artifact_not_in_document` | block | integrity | いいえ | 成果物目録が、文書に含まれない（または存在しない）要素を挙げている |
| `joint_member_missing` | block | integrity | いいえ | 共同条件の構成要素が存在しない |
| `joint_condition_violated` | block | integrity | いいえ | 共同条件の機械的な規則（equal_field、declared_in）が成り立たない |
| `missing_information` | hold | science | いいえ | 適用される属性が unknown。承認では解消できない |
| `human_judgment_required` | hold | science | はい | 人の判断が要る属性（needs_judgment）または自由記述の主張。判断を含む主張の承認（judgment_for）で解消できる唯一の理由 |
| `structural_conflict` | block | science | いいえ | 属性の宣言が適用条件や閉じた語彙と矛盾する、主張の参照が壊れている。承認では解消できない |
| `unsupported_template` | block | template | いいえ | 閉じたテンプレート表にない ID |
| `template_incomplete` | block | template | いいえ | テンプレートの仕様が未完成（complete が偽） |
| `template_slot_invalid` | block | template | いいえ | スロットの集合、語彙、数値の形が仕様に合わない |
| `render_mismatch` | block | template | いいえ | 宣言された文面、または主張の要素の本文が、独立した再描画と一致しない |
| `approval_missing` | hold | approval | いいえ | 必須の承認が 1 件もない |
| `approval_withdrawn` | hold | approval | いいえ | 承認が撤回されている（失効履歴） |
| `approval_revoked` | hold | approval | いいえ | 承認が明示的に失効されている（失効履歴） |
| `approval_impact_pending` | hold | approval | いいえ | 束縛した要素が変わり、有効な影響判定がない（影響判定待ち） |
| `approval_invalidated` | hold | approval | いいえ | 影響判定が失効とした、または共同承認の許容を超える同時変更 |
| `approval_rules_version_changed` | hold | approval | いいえ | 承認時の規則版と現在の規則版が違う |
| `approval_expired` | hold | approval | いいえ | 承認の有効期限が評価時点以前 |
| `approval_below_min_spec` | hold | approval | いいえ | 承認の形式の版が最低許容版より古い（旧形式への降格） |
| `approval_target_mismatch` | hold | approval | いいえ | 承認の提出先または提出版が現在と違う |
| `approval_not_independent` | hold | approval | いいえ | 独立水準の承認を著者が行っている |
| `approval_level_insufficient` | hold | approval | いいえ | 運用モードが要求する水準より低い承認 |
| `approval_signature_missing` | hold | approval | いいえ | 独立水準の承認に署名の参照がない |
| `approval_foreign_case` | block | approval | いいえ | 別案件の承認が入っている。数えず、常にブロックする |
| `signature_not_authentic` | block | signature | いいえ | 外部の検証者が署名を不真正とした（信頼境界の入力） |
| `signature_unverified` | hold | signature | いいえ | 署名が未検証（not_checked） |
| `signature_not_applicable` | hold | signature | いいえ | 署名が現在の承認・版に適用できない（署名後の改変、署名者の不一致、古い束縛、旧形式、別案件・別提出先） |
| `critical_warning_open` | hold | process | いいえ | 重大警告が未解決（承認の後に出たものを含む） |
| `uncommitted_draft_edit` | hold | process | いいえ | 確定していない下書きの編集が、確定版と異なる |
<!-- reasons:end -->

## 10. 実装済みの不変条件

試験で確認している。

1. `ready` は理由が空のときだけ。`blocked` は `block` の理由があるときだけ（全合成対照で確認）。
2. 評価は決定的で純粋: 同じ入力は同じ結果、入力は変更されない、リストの順序に依存しない（`input_digest` を除く）。時計、ネットワーク、外部ファイルに依存しない。
3. 判定済みフラグは信用しない（閉じたスキーマ、内容ダイジェストの再計算、署名の核の再計算）。
4. 浮動小数点は入力に入れない。丸めに浮動小数点を使わない。
5. 停止理由は集合。1 つの解消で他の理由は消えない。
6. `missing_information` と `structural_conflict` は、どの承認でも解消しない。承認で解消できる理由は `human_judgment_required` だけ。
7. 別案件の承認は数えず、常にブロックする。
8. 失効履歴の撤回・明示失効は、内容が戻っても残る。内容が戻れば、履歴のない承認は有効に戻る（全状態からの再評価）。
9. 未対応のもの（未知のスキーマ版、規則版、主張の種類、規則、共同条件の規則、テンプレート、未完成のテンプレート、新しい形式の版）は ready にならない。
10. 評価器の内部の例外は ready にならない。
11. 署名の真正性、適用性、承認の有効性、提出可否は別の値として出力される。

## 11. 実装していないもの（未実装）と保証範囲

未実装（`not_evaluated` にも出力する）:

- 規則 R1〜R14 の内容（P1b）。
- 署名の暗号学的検証（外部の抽象入力）。実署名（Ed25519）との接続、鍵の固定・交換・失効履歴は対象外。
- 要素の項目単位の「無関係」判定（要素のどの変更も、束縛した承認にとっては変更）。
- T 要素の固有の意味（スキーマ、ダイジェスト、依存の検査だけ）。
- 部分再評価とキャッシュ（実装しない方針）。
- 有限モデルの全探索、Hypothesis による性質ベース試験（後続工程）。
- 製品との差分比較、製品の `round_fraction` などとの直接の照合。

保証範囲: このリポジトリの合成対照（`CONTROLS.md`）と試験が確認した挙動に限る。実データ、未使用評価集合、製品との一致は確認していない。

## 12. P1b 以降の課題

- 7 属性の名称、値、適用条件を統合仕様 v1.2 と突き合わせる（暫定表の置換）。
- R1〜R14 の詳細、比較可能性、結合方法、指標型の表。暫定の `RULES_NEEDED` の置換。
- 項目単位の関連性、T 要素の意味、承認の 3 水準の詳細。
- 有限モデルと性質ベース試験。製品との接続（読み取り専用の変換）と、実署名検証の接続。
- 丸めを製品の関数と直接照合する試験。
