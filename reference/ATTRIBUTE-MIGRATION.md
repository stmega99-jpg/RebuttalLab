# 科学的主張の属性: 暫定属性から正式 7 属性への移行

- 対象: `refeval/`（コミット `ee00188` の版。第 2 回の修正後も、属性に関する実装は変えていない）
- 今回（P1a 修正）は**文書化だけ**。正式 7 属性への実装変更と R1〜R14 は、承認・署名の修正と混ぜず、P1b まで保留する。
- 正式 7 属性は、統合仕様 v1.2 と A-11〜A-16 に基づく技術統括の連絡による。ここでの対応表は、**実装担当の読み取りによる提案**で、技術統括の確認が要る（§2 の「要確認」）。

## 1. 正式な 7 属性（連絡の通り）

| 記号 | 属性 | 値・構造 |
|---|---|---|
| F1 | form | `descriptive` / `comparison` / `association`。`comparison` には `basis` = `observed` / `inferential` |
| F2 | causal | `none` / `claimed`。`claimed` には `identification_ref` と人の判断 |
| F3 | scope | entity、dataset、split、setting、metric、population_id、time_id による**条件の組の集合**。各次元の集合から架空の直積を作らない |
| F4 | confidence | `none` / `suggestive` / `supportive` / `assertive` |
| F5 | magnitude | `direction`、`effect_size`、`wording`、`threshold_ref`。測定値の大小を主張の強さの順序に使わない |
| F6 | purpose | `none` / `detect_difference` / `equivalence` / `non_inferiority` / `estimation_only`。目的間の自動変換は禁止 |
| F7 | source_mode | `own` / `literature`。`literature` には `attribution` |

`design`、`multiplicity`、`comparator` などは、属性ではなく**科学的根拠側の情報**として保持する。

## 2. 暫定属性（P1a）と正式属性の対応

P1a の暫定の表（`vocab.ATTRIBUTES` など）は、7 つの属性 `estimand`、`population`、`comparator`、`inference_mode`、`multiplicity`、`design`、`evidence_basis` と、主張の種類 `claim_types`（`descriptive_estimate`、`comparison`、`association`、`causal`、`literature_report`、`procedural_report`）である。

| 暫定 | 正式 | 対応の種類 | 注意（要確認を含む） |
|---|---|---|---|
| `claim_types` の `descriptive_estimate` / `comparison` / `association` | F1 form | 値の名前が対応 | `comparison` の `basis`（observed / inferential）に対応する暫定の値はない。暫定の `inference_mode` から**自動では推定しない**（§3.5 の確定方針） |
| `claim_types` の `causal` | F2 causal | `claimed` に相当 | `identification_ref` と人の判断は暫定にない。`design` は F2 の代わりにならない（根拠側の情報） |
| `claim_types` の `literature_report`、`evidence_basis` | F7 source_mode | `literature` / `own` に相当 | `evidence_basis` の `both` に対応する正式な値はない。原則として主張を分割する（§3.5 の確定方針）。`attribution` は暫定にない |
| `claim_types` の `procedural_report` | （対応なし） | 正式 7 属性に含まれない | `commitment` / `pointer` / `reference_candidate` に分類（§3.5 の確定方針） |
| `population` | F3 scope（一部） | 次元 `population_id` の一部 | F3 は条件の組の集合で、暫定の単一の値とは構造が違う。dataset、split、metric、entity は暫定では要素の内容・テンプレートのスロットにある |
| `inference_mode` | F6 purpose（一部） | `estimation_only` が名前で一致 | `hypothesis_test` を `detect_difference` などへ**自動変換しない**（F6 の規則）。目的の宣言は人または構造化入力 |
| `estimand`、`comparator`、`multiplicity`、`design` | （属性ではない） | 科学的根拠側の情報として保持 | 暫定では属性として必須・適用条件を持つ。根拠側へ移すと、適用条件の扱い（`missing_information`）の再設計が要る |
| （暫定になし） | F4 confidence | 新規 | 主張の強さの語。テンプレートと文面の語の対応が要る |
| （暫定になし） | F5 magnitude | 新規 | 測定値の大小を強さの順序に使わない |

## 3. `refeval/` に直接埋め込まれている属性名（`science.py` を中心に）

置き換えのときに、コードの変更が要る箇所（`3bf18af` の修正後の行番号）。

`refeval/science.py`:

| 行 | 埋め込まれた名前 | 用途 |
|---|---|---|
| 44 | `"inference_mode"` | 多重性の適用性を決めるために、推論の様式を読む |
| 45 | `"declared"`、`"value"`、`"declaration"` | 宣言の読み取り（属性の構造のキー） |
| 49 | `"multiplicity"` | 多重性は、推論の様式が宣言されるまで適用性を決めない |
| 52 | `"hypothesis_test"` | 多重性が適用される条件 |
| 53〜64 | `"declaration"`、`"not_applicable"`、`"unknown"`、`"declared"`、`"value"`、`"needs_judgment"` | 3 つの宣言の区別、人の判断の要否 |
| 66 | `"evidence_basis"` | 根拠の種類の読み取り |
| 67 | `"literature_report"`、`"own_experiment"` | 文献報告が自己の実験のみに依拠することの矛盾 |
| 70〜72 | `"rendering"` | 自由記述の主張に人の判断を要すること |

そのほか:

| ファイル | 内容 |
|---|---|
| `refeval/vocab.py` | `ATTRIBUTES`、`ATTRIBUTE_VALUES`、`APPLIES_TO`、`CLAIM_TYPES`、`RULES_NEEDED`（暫定の表。置き換えの中心） |
| `refeval/schema.py` | `ATTRIBUTE`（`declaration`、`value`、`basis`、`needs_judgment`）、`CLAIM`（`claim_types`、`attributes`、`rendering`）。属性名は `vocab.ATTRIBUTES` から作る |
| `refeval/evaluate.py` | 判断項目 `judgment_for` に属性名と `rendering` を使う（`judgments_needed`） |
| `SPEC.md` §7 | 暫定の表の記述 |
| `tests/fixtures.py`、`tests/controls.py`、`tests/test_states.py` | `descriptive_attributes()` と、属性の宣言を使う対照 |

## 3.5 確定した方針（技術統括の確認済み）

次の方針は確定した。P1b の実装は、これに従う。

1. `comparison.basis`（observed / inferential）は、暫定の属性から**自動推定しない**。暫定の `inference_mode` や `multiplicity` から値を作らない。宣言がなければ `missing_information`。
2. `evidence_basis = both` は、**原則として主張を分割**する（own の主張と literature の主張）。分割できない場合の扱いは P1b で決める。
3. `procedural_report` は、`commitment`、`pointer`、`reference_candidate` のいずれかに**分類**する。分類できないものは、分類待ち（人の判断）として扱い、暗黙に受理しない。
4. 旧形式（暫定属性）と新形式（F1〜F7）の**並置期間**にも、旧形式への自動フォールバックで、現行の提出条件を**緩めない**。新形式の入力が不完全なとき、旧形式の宣言で代わりに通すことはしない。
5. **旧承認と旧署名を、新しい科学的規則への適合として自動昇格させない**。旧形式で行われた承認・署名は、旧形式の範囲の承認のままで、新しい規則（R1〜R14、F1〜F7）に対する承認ではない。新しい規則に対する承認は、新しい承認 ID で行う（`approval_rules_version_changed`、`approval_below_min_spec` の扱いと整合させる）。

今回（第 2 回の修正）は、正式 7 属性の実装にも R1〜R14 にも進んでいない。

## 4. 移行計画（P1b 以降。今回は実施しない）

1. **並置**: 正式 7 属性の閉じた語彙とスキーマを `vocab.py` に追加する。暫定の表は消さず、入力で両方を受ける。承認・署名の評価には触れない。
2. **対応の関数**: 暫定の宣言から正式な宣言への変換は、対応が一意に決まるものだけ（F1 の descriptive / comparison / association、F7 の own / literature）。決まらないもの（F1 の `basis`、F6 の purpose、F7 の `both`、F3 の条件の組）は**変換せず**、`missing_information` にする。目的間・値間の自動変換はしない。
3. **適用条件の再設計**: F2 `claimed` に `identification_ref` と人の判断（`human_judgment_required`）、F7 `literature` に `attribution`、F1 `comparison` に `basis`、F3 は条件の組の集合（直積を作らない）。
4. **根拠側の情報の分離**: `design`、`multiplicity`、`comparator`、`estimand` を属性から根拠側の構造へ移す。必須性の扱いを決める。
5. **規則 R1〜R14** を、正式属性に基づいて実装する（暫定の `RULES_NEEDED` を置き換える）。
6. **試験**: 正式属性ごとに、正常・異常の合成対照を追加する。暫定の表に基づく対照は、移行の完了まで残す。完了後に、対照の削除は個別の許可を得る。
7. **削除**: 暫定の表と `science.py` の埋め込みを取り除く。

## 5. P1b の必須反例（記録）

**E1 の `value` を承認前に 61.00 に変更し、生成文のスロットと文面の 74.8（74.84）を維持したまま、依存を更新して独立承認すると、P1a は `ready` になる。**

- 再現: `tests/test_known_limitations.py`（`Case("independent")`、`set_content("E1", value="61.00")`、`refresh_deps()`、`standard_approvals()`）。`tests/audit_cases.py` の `P1b-1` も同じ。
- 原因: 主張の生成文のスロットと、引用する根拠要素の内容を結び付ける検査がない（P1a は文面とスロットの再描画の一致までを検査する）。承認は、承認時の状態（すでに食い違っている状態）を固定するだけである。
- 扱い: P1a では未対応。`expectedFailure` の試験として、望ましい挙動（`ready` にならない）を記録した。P1b で対処されると「予期しない成功」になり、印を外す合図になる。
