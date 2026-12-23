# P1b-1: 数値と根拠の結び付き（`ref-numeric-1`）

- 評価器 `p1b-1`、入力 `refeval-input/2`、結果 `refeval-result/2`、規則 `ref-rules-2`、数値規則 `ref-numeric-1`。基準コミット `ba88e28`（P1a）。
- 実装: `refeval/numeric.py`（厳密な数）、`facts.py`（事実の形・識別・分類）、`evidence.py`（束縛の検査、登録簿、訂正、競合、選択、文献の確認記録）、`document.py`（本文範囲）、`legacy.py`（旧形式の閲覧・移行）、`p1a/`（`ba88e28` の凍結複製）。
- 範囲外（実装していない）: 正式 7 属性の全面実装、R1〜R14、製品接続、実署名、Hypothesis、有限モデル、Lean、外部通信、複数数値スロットの実テンプレート（P1b-2）、原典との照合そのもの。**仕様の正本は `SPEC.md` §13**、この文書はその索引と、監査の指摘（A-49〜A-70）・裁定（D-1〜D-16）への対応表。

## 1. A-49〜A-70 の対応

| 指摘 | 実装 | 主な試験（変異） |
|---|---|---|
| A-49 母集団 A を引用 C から分離 | `evidence.check_competition`: A は登録済みの事実を核キーで選ぶ。B は C から到達できること | `test_evidence.ContradictionCannotBeHidden`、対照「引用を外しても残る」（変異: A を引用から作る） |
| A-50 SAME/COMPATIBLE/DISTINCT/CONFLICT/UNKNOWN | `facts.classify`。丸めた桁での補強扱いはしない | `controls_p1b1` の A-50 群（変異: 同一観測を ID だけで区別、正確な値の対の互換化） |
| A-51 鍵 K | `Fact.measure`（指標・変種・クラス・集約・データ・データ版・分割・設定・母集団・時点） | 母集団の対照（変異: 条件を鍵から外す） |
| A-52 原値・件数 | `value`（`original_string`、`exactness`、`resolution_places`）、`observed_counts`、`n_eval`、`evidence.fact_consistency` | `test_numeric`、`n_eval`・件数の対照（変異 2 件） |
| A-53 二重丸め・境界 | 厳密な値から一度だけ偶数丸め。`4/10000→0.0%` 不可、`0.04%` 可、`9999/10000→100.0%` 不可 | `test_numeric.Rounding`（外部オラクル `decimal`）（変異: 二重丸め、境界 2 件） |
| A-54 `document_claim_text_missing` | `document.check_document`: 範囲の本文が再描画した文と一致。部分文字列では足りない | 対照 21 件、反例 4 段階の第 3 段（変異: 含有判定、範囲外の本文、ダイジェスト、重なり） |
| A-55 自由記述 | 科学的な型は `unsupported_free_text`。数値を本文から探さない | 自由記述の対照（変異 2 件） |
| A-56 `display_unit` | 列挙 `percent`/`proportion`。旧 `percent` は v2 で入力不正 | `test_render`、`test_numeric`（変異: 旧フラグの受理） |
| A-57 文献の `source_kind` 4 種 | `facts._source_problems`、`evidence.check_literature` | 文献の対照 13 件（変異 7 件） |
| A-58 過去版・`spec_version` | 系譜の `facts` 行、`numeric_source_version_unverified`、`rules:` 束縛、`rules_version_below_trusted` | `test_legacy_migration.Downgrade`（7 条件）（変異 3 件） |
| A-59 287 対照の主分類 | 本文 §4 | `CONTROLS.md` 1〜287 行は変更なし |
| A-60 No.16 | 元の構築（60/100 と 74.84）を双子 B に保存: `numeric_value_mismatch` | `controls_p1b1` No.16 |
| A-61 不変条件 | 本文 §6 | `test_p1b1_invariants` |
| A-62 判定名 | 科学的正しさ・原典との一致・再現性を主張する名称を作らない（`numeric_*` は「表示と記録の関係」だけ）。語句表に強さ・優越・因果・再現性の語がないことを試験 | `test_render.test_no_phrase_claims...` |
| A-63 矛盾を再束縛で隠せない | A の内部で観測の同一性ごとに矛盾を検査。E と S の両方。群ごとの二乗の和 | `test_evidence`（54 通り）、`test_independent_checks.LiteratureContradiction` |
| A-64 変更・廃止・訂正による隠蔽 | 信頼済み登録簿（版・ダイジェスト・識別）、訂正記録 3 種、`evidence_set:` が記録を覆う | 対照 20 件超（変異 9 件） |
| A-65 同一観測と独立補強 | 同一観測は `k`・補強数を増やさない。COMPATIBLE は区間で判断 | `test_evidence.DuplicatesAreNotCorroboration`（変異: 重複を実行に数える） |
| A-66 選択開示 | `only_result`、`best_of_runs`、`preselected_run`（機械確認しない）、`group_statistic`（再計算しない） | 選択の対照 10 件（変異 7 件） |
| A-67 自由記述・条件の表示 | `unsupported_free_text` と `claim_template_mismatch`、`numeric_condition_unreviewed`（限定句 `qualifiers`）。文の解析は追加しない | 対照（変異 3 件） |
| A-68 検査の非短絡 | 検査ごとの前提。`claims.<id>.checks`、`checks.document` に実行済み・未評価と理由 | `test_independent_checks`（複合異常 6 件）（変異 3 件） |
| A-69 分解能 | `exactness × resolution × rounding` の表（§3）。0.7 の文字列だけで 70% を拒否しない。件数は ratio がそのまま一致 | `test_numeric.Resolution`（変異 3 件） |
| A-70 既存対照と移行 | 本文 §4、§5。35 件の双子に加えて 81、82、86 の 3 件（`claim_template_mismatch`） | `test_p1b1_controls`、`tests/legacy/` |

## 2. D-1〜D-16 の実装結果

| 裁定 | 結果 |
|---|---|
| D-1 | `display_unit` 列挙。v2 の旧 `percent` は `template_slot_invalid`（`numeric.number_problems`） |
| D-2 | 閉じた語句の表を `render.py` に実装し、`SPEC.md` §13.10 と `tests/test_render.py` に例文を残した。強さ・優越・因果・再現性の語を含まない（試験） |
| D-3 | `dataset_version` 必須。`not_applicable` は許容、`unknown` は `numeric_condition_unknown`（hold） |
| D-4 | 値が等しく同一性が未確認 → 理由なし、`checks.notes` に `same_value_identity_unconfirmed`。独立した補強として数えない |
| D-5 | E: `run_id`、`seed`、`protocol_id`、役割、集約、実行群。S: `study_id`、`source_version`、`locator`、役割。ID だけで同一とも独立とも判定しない。不足は `UNKNOWN` |
| D-6 | `trusted_evidence_register` は v2 の必須入力。A-64 の追加要件（版・ダイジェスト・識別・核キー）を満たす |
| D-7 | 訂正記録は閉じた理由・対象事実と版・記録者・日時・訂正先。`evidence_set:` が覆うので記録だけでは旧承認は有効にならない |
| D-8 | 4 種類の選択（`only_result`、`best_of_runs`、`preselected_run`、`group_statistic`）。A-66 の要件を満たす |
| D-9 | 範囲外の空白以外の本文は hold（`document_unclaimed_text`）。下書きの保存は妨げない |
| D-10 | 桁数（小数 6 桁）・文字列長（16）・リスト長・入れ子（16）・値の数（20 万）・要素 500・事実 400（1 要素 50）の上限。重い演算の前に拒否（`schema.size_problems`）。入れ子 5000 でも例外にならない |
| D-11 | `spec_version=2` 据え置き。7 条件は `SPEC.md` §13.12 と `Downgrade` 試験。旧承認・旧署名へのフォールバックなし |
| D-12 | 独立モードの文献確認者は著者以外。確認記録が人物 ID・事実のダイジェスト・記録自身の版に束縛される |
| D-13 | 同じ事実を使う 2 主張の試験と、スロットの対応が一意である試験を実施。**複数数値スロットの実テンプレートは検証していない（P1b-2）** |
| D-14 | 丸め方法が不明（`truncate`/`unknown`）な値: 印刷どおりの引用は許容、桁を減らした新しい表示は hold |
| D-15 | `tests/legacy/`（`MANIFEST.json` に由来コミット `ba88e28` とファイルのダイジェストを記録）。読み込みの import 経路だけが違い、構築と期待値は無変更。製品コード・製品試験は複製していない |
| D-16 | 利用者向けの文言に、科学的正しさ・原典との一致・再現性を保証する表現はない（`SPEC.md` §13.4、§13.10） |

## 3. 数値の判定表（A-69）

比較は割合の単位で、表示の丸めの前に行う（V1 と V2 の厳密比較）。`step = 10^-解像度`（割合の桁）。表示桁 `pd` は割合の桁に直した値（百分率は桁 + 2）。

| 事実の `exactness` | 条件 | 結果 |
|---|---|---|
| `exact_decimal`、`exact_ratio` | スロットの厳密な値 = 事実の値 | 表示桁は 6 まで（`display_places_max` で下げられる）。0 でない値が 0、1 でない値が最大に見える表示は `numeric_boundary_misrepresented`。厳密な値から一度だけ丸める |
| `rounded` + `nearest_*` | `pd > 解像度` | `numeric_precision_overstated` |
| 同上 | `pd = 解像度` | そのまま引用してよい |
| 同上 | `pd < 解像度` | 区間 `[v−step/2, v+step/2]`（閉）の両端が同じ文字列なら可、そうでなければ `numeric_display_ambiguous`（閉区間は保守的で、同点では過剰に保留しうる） |
| `rounded` + `truncate`/`unknown` | `pd = 解像度` | 印刷どおりの引用は可 |
| 同上 | `pd < 解像度` | `numeric_display_ambiguous`（半刻みの区間は仮定しない） |
| 観測件数の束縛 | 比率スロットが `[分子, 分母]` とそのまま一致 | 約分した比（3/5 は 60/100 ではない）は `numeric_value_mismatch`。件数は割合で、百分率表示は 100 倍を `display_unit` で示す |

0.7（割合）は、`resolution_places` を宣言しなければ解像度 1 桁（百分率の 10 刻み）なので 70% の表示は `numeric_precision_overstated`。`resolution_places: 2` を事実に書いた場合（その宣言は事実のダイジェストに入る）だけ 70% を許す。**宣言の真偽は評価器が確認しない。**

## 4. 既存 287 対照の移行

- 主分類（相互に排他、合計 287）: 入力不正 59、早期停止 2、描画が支配 10、双子 35、構築のみ 181。補助タグ（reverted value edit、multi claim type、joint）は主分類と別。番号の一覧は P1b-1 設計 v1.2 §7 の測定（メモリ内）による。
- **期待値の変更: 0 件。** 名前・期待状態・期待理由集合は `ba88e28` と同一（`CONTROLS.md` の 1〜287 行を `ba88e28` の同じ行と比較して差異 0）。
- 構築だけ変えた対照（双子 A）: 本文のフラット形式の根拠要素（`metric`、`dataset`、`split`、`value`）は v2 で予約語なので事実に置き換えた。`value` の編集は、数値が依存しない要素の別のキー（`recorded_value`）の編集にし、束縛を更新する。`controls.py` の本体が変わったのは 23 件（11、14、15、16、33、34、59、70、77、81、82、83、86、88、97、123、124、140、141、150、238、245、287）。ほかに共通の補助（`cited_e2`、`evidence_changed`、`two_contents`、`Case.set_content`）の構築が変わった。
- 双子 B（元の構築を異常側に保存）: 38 件。内訳: 19（根拠の値の編集: 6、27〜32、62〜65、145、146、153、154、165、242、282、283。理由 = 元の理由 + `numeric_source_changed`）、本文 5（33、34、123、124、287）、自由記述 2（11、59）、文献 2（77、83）、競合 2（137、138）、型 1（15）、百分率 1（16）、旧キー 1（70）、本文なし 1（140）、本文範囲 1（141）、**追加 3（81、82、86: `claim_template_mismatch`）**。
- 設計 v1.2 と違った双子 B の期待: No.6 は `approval_impact_pending` と `signature_not_applicable` も出る（根拠の集合 `evidence_set:` は自分の対象で、`no_impact` で免除できない）。No.70 は `evidence_change_unrecorded` も出る（識別の変更に訂正記録がない）。No.137、138 は `numeric_selection_undisclosed`（別実行の値が異なる）。No.153 は ready ではなく `numeric_source_changed`（blocked）。
- 追加した対照（`controls_p1b1.py`、`CONTROLS.md` の後半の表）: 双子 B 38、正常 27、異常 88、計 153。`tests/legacy/`: P1a の 287 対照（ready 58、draft_only 107、blocked 122）。

## 5. 保証できること・できないこと

保証する（この文書の試験が確認した範囲）:

- 表示した数の厳密な値が、束縛した事実の値と、決めた尺度・解像度・丸めの規則のもとで一致している。
- 同じ核キーの関連事実の内部に、同一観測の明示的な矛盾がないこと。束縛・引用・並び順・承認・選択の開示で隠せない。
- 事実の識別が変わる、または事実が消えるときに、記録があること（信頼済み登録簿が外部から与えられる前提）。
- 最終本文が、評価器が独立に作った主張の文を、記録された範囲に含み、範囲外に空白以外がないこと。
- v1 の入力・旧承認・旧署名が提出に使われないこと。

保証しない:

- 数値や主張の科学的な正しさ、原典そのものとの一致、再現性、強さ、因果。文献の確認記録は存在と整合を見るだけで、**原典を読まない**。
- 登録簿・入力ごと過去へ戻すこと（P1a と同じ）。値だけの変更で矛盾が消えること（同じ識別の新しい版は記録を要さず、承認の失効で見える）。
- 登録された実行から平均などを再計算すること、事前選択の内容、外部の時刻証明、`resolution_places` や `source_check` の宣言の真偽。
- 自由記述の中の数値。複数数値スロットの実テンプレート（P1b-2）。R1〜R14。
- 試験の外の入力、実データ。

## 6. 不変条件と試験・変異

P0-1〜P1-15 という番号の一覧はこのリポジトリにない（設計の議論で使われた番号）。そのため**その番号との対応は作っていない（未実施）**。代わりに、P1b-1 の不変条件を次の番号で試験と対応させた。

| 不変条件 | 試験 |
|---|---|
| I-1 評価は入力を変えない | `test_p1b1_invariants.Purity` |
| I-2 評価は入力の関数で、ハッシュ種・並び順に依存しない | `test_determinism`（12 シード、P1b-1 の対照と旧形式を含む）、`OrderDoesNotMatter` |
| I-3 block の理由があれば ready にならない（状態は理由から導く） | `StateFollowsReasons` |
| I-4 数値・根拠・本文の理由は承認で消えない | `StateFollowsReasons.test_more_approvals...`、`test_every_numeric_reason...` |
| I-5 壊れた入力は評価器の例外にならず ready にならない | `NoCrash`、`SizeLimits` |
| I-6 同じ事実を使う 2 主張、スロットの対応は一意 | `MechanismsThatNeededATest` |
| I-7 予約キーと事実のダイジェスト | `MechanismsThatNeededATest` |
| I-8 v1 は常に blocked、移行は何も推定しない | `tests/legacy/`、`test_legacy_migration` |
| I-9 未完成の v2 検査は ready にならない（実装完了前のコミットの門） | `test_gate` |

変異: P1a の 73 件（保証目的は維持）と P1b-1 の新規 60 件、計 133 件を `tests/test_mutants.py` に置く。新規の変異は、同値な（観測できる違いのない）ものを除いてある。検出は、無変更の複製が完全に正常で、新しい断言失敗が出たものだけを数える。

## 7. 性能と入力の上限

- 上限（`schema.py`、`facts.py`）: JSON の値 20 万、入れ子 16、要素 500、主張 200、承認 1000、登録簿 2000、訂正 500、事実 400（1 要素 50）、小数の文字列 16 文字・小数 6 桁、整数 10^12。上限を超える入力は、有理数の演算や対の比較の前に `input_invalid` で拒否する。
- 計算量: 矛盾と競合は、主張ごとに核キーが一致する事実の群の中で、指標が同じ事実の対を調べる。群の大きさ m に対し O(m²)、全事実 400 件の上限で最大でも約 16 万対。核キーごとの結果は主張ごとに再計算する（キャッシュなし。主張 200 件でも事実の総数が上限）。最大の許容入力（351 事実が 1 つの核キー、値はすべて同じ）の評価は、このサンドボックス（Python 3.11）で約 0.2 秒、試験の上限は 30 秒。値が互いに異なる最悪の群は測っていない（未測定）。
