# 独立再監査（Windows、ee00188）の指摘 A-36〜A-43 への対応記録

- 監査対象: `ee00188`。対応は `reference/` の中だけ（製品、`p0/`、製品テスト、依存関係、`main`、`r5-builder` は変更していない）。
- 反例の構築コード: `tests/audit_cases.py`（A-36〜A-42 を追加。報告どおりの手順）。ee00188 の補助関数だけで書いてあり、ee00188 の木で実行すると当時の結果を再現できる。
- 修正後の期待結果は手作業で確定したもの（`tests/test_audit_round2.py` の `EXPECTED`）。

## 1. 反例の、ee00188 での再現結果と、修正後の結果

| 反例 | 手順 | ee00188 | 修正後 |
|---|---|---|---|
| A-36 | graph:X9 in bound + judgement, seeds 0..11 | ready x7; draft_only approval_impact_pending x5 | blocked（`input_invalid`） |
| A-37 | D1->R1 only | draft_only（`approval_impact_pending`, `signature_not_applicable`） | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-37 | D1->U1 judged for U1 | ready | ready |
| A-37 | ... and D1->R1 added | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-37 | D1->C1 edge removed after judged D1->U1 | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-38 | requires_approval on J1, all approved | ready | ready |
| A-38 | AP-joint withdrawn | draft_only（`approval_withdrawn`） | draft_only（`approval_withdrawn`） |
| A-38 | J1.requires_approval -> False | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-38 | J1 deleted altogether | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-38 | E1 requires approval, AP-e1 withdrawn | draft_only（`approval_withdrawn`） | draft_only（`approval_withdrawn`） |
| A-38 | E1.requires_approval -> False | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-39 | E1 changed, version kept at 1, no_impact | ready | blocked（`approval_invalidated`, `signature_not_applicable`, `version_content_conflict`） |
| A-39 | `inventory:D1` に version=999（署名を作り直す） | ready（署名を作り直さない場合は署名の不一致で draft_only） | blocked（`input_invalid`） |
| A-40 | AP-joint without the E1 row (re-signed) | ready | draft_only（`approval_invalidated`, `signature_not_applicable`） |
| A-41 | E1 and R1 both changed, doc1 | draft_only（`approval_invalidated`） | draft_only（`approval_invalidated`） |
| A-41 | R1 restored, doc2, AP-joint not re-approved | ready | ready |
| A-42 | Z covers population, A covers nothing | ready | ready |

- A-36 は 12 のハッシュシード（0〜11）で、同一の凍結入力を別プロセスで評価した結果。ee00188 では ready が 7 件、draft_only が 5 件だった。
- A-41 の 2 つ目の手順は、**記録された履歴がない場合の、保証できない範囲**（§3、`SPEC.md` §6.2）。履歴に `invalidated_by_combined_change` を記録すれば、`draft_only`（`approval_invalidated`）のままになる（`tests/controls.py` の対照）。
- A-42 は ready のままで正しい。変わったのは出力で、判断を提供した承認 ID（`judgment_providers`）が記録される。
- A-43 は Windows 固有。この Linux 環境では次のように再現した。
  - ee00188 の `child_env()` を、名前を大文字で扱う環境（Windows 相当）で呼ぶと、`SystemRoot` と `SYSTEMROOT` の両方が辞書に入る（大文字小文字を無視すると重複 1 件）。
  - ee00188 の `outcome()` に、無変更版で試験が 1 件失敗する出力（73 件中 1 件の失敗）を与えると、`detected` と判定する。

## 2. 修正の要点

| 指摘 | 修正 | 追加した対照・試験 |
|---|---|---|
| A-36 | 承認ごとに持てる擬似 ID を、種類と対象で決めた（SPEC §3.1）。未知の接頭辞、余分、対象の不一致、版が 1 でないもの、判定の対象の擬似 ID も入力不正。集合から `next` で選ぶ処理は、辺を 1 本ずつ束縛する設計にして廃止した。`graph:` は廃止 | 対照 16 件、12 シードの決定性試験（全対照も含む） |
| A-37 | 依存の辺を 1 本ずつ束縛（`edge:`）。新しい要素に触れる辺は、その要素の判定が説明する。要素どうしがもとからある辺は、辺自身の判定が要る。辺の追加と削除が相殺すれば判定は要らない | 対照 12 件 |
| A-38 | 文書の承認が**承認の方針**（運用モード、承認が必要な要素、すべての共同条件の定義）を `policy:<文書>` として束縛。方針は文書承認の自身で、影響判定でも戻せない。方針の正当な変更は、新しい文書承認（新しい承認 ID）で行う | 対照 11 件 |
| A-39 | 同じ要素 ID の同じ版に別の内容があれば `version_content_conflict`（新規理由、`block`）。影響判定では解消できない。擬似 ID の版は 1 に固定（SPEC §3.1） | 対照 3 件、擬似 ID の版の入力不正 |
| A-40 | 共同承認の定義が現在と同じなのに構成員の行が欠ける承認は、記録の欠陥（`binding_defect`）で `invalidated`。許容の閾値は、完全な束縛に対する構成員の変更にだけ適用 | 対照 3 件 |
| A-41 | 履歴スキーマに `invalidated_by_combined_change` を追加（共同承認だけ）。記録があれば最終。評価器は、現在の状態だけの失効を `invalidation_basis = current_state` と出力し、記録すべき内容を `history_to_record` で返す | 対照 5 件、`HistoryOfInvalidation` |
| A-42 | 判断項目ごとの提供者 `judgment_providers`、除外された承認と理由 `judgment_excluded`、問題のない承認 `sound_approvals` を出力 | `JudgementProviders` |
| A-43 | 子プロセスの環境を、Windows では大文字小文字を無視して重複なく、他では完全一致で渡す。変異試験は、無変更版が完全に正常でなければ結果を公式にしない。基準との差分で、新しい断言失敗がある変異だけを検出に数える | `ChildEnvironment`、`test_mutants.py` |

## 3. A-41: 純粋な全再評価器が不可逆な失効を保証するために必要な履歴入力

評価器は、入力だけから結果を決める関数で、過去の評価の状態を持たない。したがって、不可逆な失効の保証は、**失効が履歴として入力に記録されている範囲**に限る。

必要な履歴入力（追加した、または既存のスキーマ）:

| 事象 | 履歴入力 | 状態 |
|---|---|---|
| 撤回 | `revocation_history`、`withdrawn` | 既存 |
| 明示失効 | `revocation_history`、`explicit_revocation` | 既存 |
| 失効とした影響判定 | `impact_judgements`、`outcome = invalidates` | 既存 |
| 共同承認の複合変更による失効 | `revocation_history`、`invalidated_by_combined_change`（共同承認だけ） | **今回追加** |

保証できない範囲:

- 複合変更が起きたが、履歴に記録されなかった場合。現在の状態が許容の範囲に戻ると、承認が復活する（現在の状態だけから過去の失効は推測しない）。
- 記録が削除・改ざんされた場合、記録の順序や完全性（追記のみ）。履歴の完全性は評価器の外の仕組みの責任。
- 評価と評価の間に一時的に起きた状態で、どの履歴にも記録されなかったもの。

軽減策: 評価器は、現在の状態だけで失効している承認を `history_to_record` に挙げる。呼び出し側が、それを `revocation_history` に追記すれば、以後は最終になる。

今後の案（P1b 以降）: 評価結果のダイジェストを鎖状につなぐ「検査点」（過去の評価で失効と判定された承認 ID の一覧とその直前の検査点のダイジェスト）を入力に加える。評価器は、検査点を、失効を増やす方向にだけ使う（入力に含まれる判定済みの値を信用して緩めることはしない）。完全性の検証（鎖の検査）は、署名と同じく外部の信頼境界になる。

## 4. 既存 200 対照への影響

- 期待値（状態と理由集合）の変更: **0 件**。`CONTROLS.md` の 1〜200 行は、ee00188 の同じ行と一致する（新しい対照は 201〜250）。
- 構築手順だけを変えたもの: 4 件（期待値は同じ）。
  - `joint member missing`、`unknown joint rule`: 承認が方針（共同条件を含む）を束縛するようになったため、共同条件を先に決めてから承認する順序にした。
  - `new dependency covered by a judgement`、`the same change of relations, judged`: グラフ全体の判定（`graph:`）をやめ、辺の判定（`edge:<依存元>><依存先>`）に置き換えた。
- 補助関数（`tests/fixtures.py`）は、承認の束縛を新しい仕様（辺、方針）で計算する。
- 新しい対照は 50 件（合計 250 件）。

## 5. 解釈を確認したい点

- A-41: 「確定した失効と現在の共同条件が成立していないだけの状態を区別する」を、`terminated`（記録された最終の失効）と `invalidation_basis = current_state`（現在の状態の性質）の区別、および `history_to_record` として実装した。履歴に記録されない複合変更は、内容が戻ると復活する範囲として明記した（試験で記述）。復活も禁止したい場合は、複合変更の許容そのものを廃止する（k=2 の正常例を維持できなくなる）か、検査点の履歴入力が要る。
- A-38: 承認の方針には、運用モード、承認が必要な要素、共同条件の全定義を含めた。主張の承認の要否（独立確認のモードでは全主張）は、モードから決まる。
