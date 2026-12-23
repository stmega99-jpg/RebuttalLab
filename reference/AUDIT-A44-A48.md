# 独立再監査（Windows、7b380e6）の指摘 A-44〜A-48 への対応記録

- 監査対象: `7b380e6`。対応は `reference/` の中だけ（製品、`p0/`、既存の製品テスト、依存関係、`main`、`r5-builder` は変更していない）。
- 反例の構築コード: `tests/audit_cases.py`（A-44〜A-48 を追加。報告どおりの手順）。修正前の結果は、7b380e6 の木と補助関数で構築して得た。
- 修正後の期待結果は手作業で確定したもの（`tests/test_audit_round3.py` の `EXPECTED`）。
- 正式 7 属性、R1〜R14、製品接続には進んでいない。検査点の鎖や永続化機構の実装にも進んでいない。

## 1. 反例の、7b380e6 での再現結果と、修正後の結果

| 反例 | 手順 | 7b380e6 | 修正後 |
|---|---|---|---|
| A-44 | Z covers the judgement | ready | ready |
| A-44 | Z withdrawn | draft_only（`approval_withdrawn`, `human_judgment_required`） | draft_only（`approval_withdrawn`, `human_judgment_required`） |
| A-44 | needs_judgment removed (flag_false), no_impact on claim:CL1 | ready | draft_only（`approval_impact_pending`） |
| A-44 | needs_judgment removed (key_removed), no_impact on claim:CL1 | ready | draft_only（`approval_impact_pending`） |
| A-44 | free text turned into a template claim, no_impact | ready | draft_only（`approval_impact_pending`） |
| A-45 | min_spec_version=2 | draft_only（`approval_below_min_spec`, `signature_not_applicable`） | draft_only（`approval_below_min_spec`, `signature_not_applicable`） |
| A-45 | min_spec_version lowered to 1 | ready | blocked（`approval_impact_pending`, `min_spec_below_trusted`, `signature_not_applicable`） |
| A-46 | authors = P-author, P-rev | draft_only（`approval_not_independent`） | draft_only（`approval_not_independent`） |
| A-46 | P-rev removed from authors | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-47 | two contents for E1 version 1 | blocked（`approval_invalidated`, `signature_not_applicable`, `version_content_conflict`） | blocked（`approval_invalidated`, `signature_not_applicable`, `version_content_conflict`） |
| A-47 | E1 version 2, both approvals judged no_impact | ready | blocked（`version_content_conflict`） |
| A-48 | `history_to_record[0]` のキー | approval_id, kind, note | approval_id, kind（説明文を分離） |
| A-48 | 手順どおり `record_id`、`by`、`at` を足して登録 | blocked（`input_invalid`）（`$.revocation_history[0].note: unknown_key`） | draft_only（`approval_invalidated`）（`history_record` で変換） |
| A-48 | 登録後の再評価での追記要求 | （登録できなかった） | 0 件 |

A-45 の修正前の入力には `trusted_min_spec_version` がない（このキーは今回の追加）。修正後の入力には `2` を与えた。

## 2. 修正の要点

| 指摘 | 修正 | 追加した対照・試験 |
|---|---|---|
| A-44 | 主張ごとの承認の要否と必要な判断項目を、評価器が主張レコードから**導出**し、承認の方針（`policy:<文書>`）に含めた。方針は文書承認の自身で、影響判定でも免除できない。要件の追加・削除・置換は、新しい文書承認が要る | 対照 10 件、`ClaimNeedsAreDerivedAndBound` |
| A-45 | `min_spec_version` を承認の方針に含めた。信頼済みの最低版 `rules.trusted_min_spec_version`（評価器の外で維持される単調な下限、必須の入力）を追加し、それより小さい最低版は `min_spec_below_trusted`（新規理由、`block`）。完全なロールバックは保証対象外と明記（SPEC §6.5） | 対照 7 件、`TrustedMinimumFormat` |
| A-46 | 独立水準の承認は、承認時の著者集合（`authors:<案件 ID>`、大文字小文字を畳み、重複を除き、整列）を束縛する。承認の自身で、影響判定でカバーできない。大文字小文字だけが違う重複は入力不正。保証範囲は記録された人物 ID と著者集合に限定（SPEC §6.6） | 対照 12 件、`AuthorSetBinding` |
| A-47 | 版の登録簿を追加。要素本体、`lineage`、`depends_on`、この案件の承認の `bound` から（要素 ID、版）ごとの内容ダイジェストを集め、2 つ以上あれば現在の版に関係なく拒否（`version_content_conflict`、`lineage` が関わるときは `lineage_inconsistent`）。擬似 ID と別案件の承認は含めない。履歴の欠落は矛盾としない | 対照 8 件、`VersionRegistry` |
| A-48 | `history_to_record` の要素を `revocation_history` の機械の部分（`approval_id`、`kind`）だけにし、説明文を取り除いた。正規の変換 `refeval.history_record(entry, record_id, by, at)` を定義（SPEC §6.2）。往復の試験を追加 | `HistoryRoundTrip` |

## 3. A-41 の方針（条件付き採用）の維持

- k=2 の正当な単独変更の許容、純粋な全再評価器、記録済み失効の不可逆性は維持した。
- 履歴の完全性は別の設計課題（SPEC §6.2、§11）。未記録の過去の失効を、現在の内容から推測しない。
- 検査点の鎖や永続化機構の実装には進んでいない。

## 4. 既存 250 対照への影響

- 期待値（状態と理由集合）の変更: **0 件**。`CONTROLS.md` の 1〜250 行は、7b380e6 の同じ行と一致する（新しい対照は 251〜287）。
- 構築手順だけを変えたもの: 2 件の対照と、監査ケース 1 件（期待値は同じ）。
  - `minimum spec version equals the approval's`: 信頼済みの最低版が最低版を超えないよう、`trusted_min_spec_version` も 1 にした。
  - `approval of another case alongside a valid one`: 別案件の承認は、その案件の著者集合（`authors:CASE-B`）に束縛された形にした。
  - 監査ケース A-30 の 2 つ目の手順（`tests/audit_cases.py`）: 承認は著者集合を決めてから行う形にした（承認の後で著者を変えると、A-46 の修正により影響判定待ちになるため）。
- 補助関数（`tests/fixtures.py`）は、承認の束縛を新しい仕様（著者集合、方針の中身）で計算し、`trusted_min_spec_version` を入力に含める。
- 新しい対照は 37 件（合計 287 件）。

## 5. 解釈を確認したい点

- A-45: 最低版の引き上げ（正当な変更）は、`trusted_min_spec_version` も引き上げられる前提で、文書承認の再発行を要する（方針が変わるため）。
- A-46: 著者集合の**どんな変更**（追加も削除も）も、独立承認を影響判定待ちにする（保守的）。著者を追加しただけでも、独立承認のやり直しが要る。
- A-47: `lineage` の行と他の記録が矛盾する場合は、従来どおり `lineage_inconsistent` で報告する（同じ `block` で、既存対照の理由集合を保つため）。
