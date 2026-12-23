# 独立監査（Windows、3bf18af）の指摘 A-24〜A-35 への対応記録

- 監査対象: `3bf18af`。対応は `reference/` の中だけ（製品、`p0/`、依存関係、`main`、`r5-builder` は変更していない）。
- 反例の構築コード: `tests/audit_cases.py`（監査の記述どおりの手順）。3bf18af の木に置いて実行すると、3bf18af の挙動を再現できる。
- 修正後の期待結果は手作業で確定したもの（`tests/test_audit_regressions.py` の `EXPECTED`）。

## 1. 反例の、3bf18af での再現結果と、修正後の結果

| 反例 | 手順 | 3bf18af | 修正後 |
|---|---|---|---|
| A-24 | D1 changed | draft_only（`approval_impact_pending`, `signature_not_applicable`） | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-24 | no_impact judged for D1 | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-25 | inventory entry renamed | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-25 | supplement.txt -> S1 added | ready | draft_only（`approval_impact_pending`, `signature_not_applicable`） |
| A-26 | E1 changed, invalidates recorded | draft_only（`approval_invalidated`, `signature_not_applicable`） | draft_only（`approval_invalidated`, `signature_not_applicable`） |
| A-26 | E1 reverted, invalidates still recorded | ready | draft_only（`approval_invalidated`） |
| A-27 | E2 cited, approved | ready | ready |
| A-27 | cited E2 changed to 61.00 | ready | draft_only（`approval_impact_pending`） |
| A-27 | claims=[] but C1 present | ready | blocked（`structural_conflict`） |
| A-28 | dependency version 999 | ready | blocked（`dependency_version_unknown`） |
| A-29 | k=1, R1 changed | draft_only（`approval_impact_pending`） | draft_only（`approval_impact_pending`） |
| A-29 | k rewritten to 2 | ready | draft_only（`approval_impact_pending`） |
| A-29 | k rewritten to 99 | ready | blocked（`input_invalid`） |
| A-30 | authors=[] | ready | blocked（`input_invalid`） |
| A-30 | authors=['P-author'] | draft_only（`approval_not_independent`） | draft_only（`approval_not_independent`） |
| A-30 | author id with trailing newline | ready | blocked（`input_invalid`） |
| A-31 | bound has a wrong E1 row first | ready | blocked（`input_invalid`） |
| A-31 | bound reversed | draft_only（`approval_impact_pending`） | blocked（`input_invalid`） |
| A-32 | only Z (covers population) | ready | ready |
| A-32 | Z and A (A covers nothing) | draft_only（`human_judgment_required`） | ready |
| A-33 | group True vs 1 | ready | blocked（`joint_condition_violated`） |
| A-34 | flags inside content | ready | blocked（`input_invalid`） |
| P1b-1 | E1 value 61.00 before approval, text still says 74.8 | ready | ready |

A-35 は Windows 固有（`SystemRoot` のない子プロセス環境）で、この Linux 環境では再現できない。子プロセスの環境の作り方（`test_independence.py`、`test_mutants.py` の `env`）を読んで、`PATH` と `REFEVAL_STANDALONE_CHILD` だけを渡していたことを確認した。

## 2. 修正の要点

| 指摘 | 修正 | 追加した対照・試験 |
|---|---|---|
| A-24 | 承認の「自身」（文書要素、`inventory`、主張の要素と主張レコード、承認した要素、共同条件の定義）の変更は、`no_impact` でカバーできない。署名の真正性は別の値のまま、適用性は `stale_binding` | 対照 4 件、`SignatureAndApprovalStayApart` |
| A-25 | 正規化した成果物目録（`inventory:<文書>`）を文書承認に束縛。名前・参照先・ダイジェスト・構成の変更は影響判定待ち。順序だけの変更は同じ目録 | 対照 4 件、`InventoryIsBound` |
| A-26 | `invalidates` の影響判定を、その承認 ID を終了させる履歴にした（撤回・明示失効と同じ扱い、出力に `terminated`）。内容が戻っても復活しない。新しい承認 ID は有効 | 対照 5 件、`InvalidationIsFinal` |
| A-27 | 文書が立つ要素に、すべての主張の要素・引用・依存の閉包を含めた。依存の辺（`graph:`）を束縛し、同じ ID 集合での辺の変更も検出。文書の C 要素と主張レコードを 1 対 1 に | 対照 8 件、`DocumentStandsOnEverythingItCites` |
| A-28 | 依存と承認の束縛の版を、現在の版と系譜に照らして検査。存在しない版は `dependency_version_unknown`（新規理由）、系譜の矛盾は `lineage_inconsistent` | 対照 5 件、`VersionsOfDependencies` |
| A-29 | 共同条件の定義（ID、規則、引数、構成員、閾値、承認の要否、規則版）を `joint:<id>` として承認に束縛。閾値が構成員数を超える入力、構成員の重複は入力不正。k=2 の単独変更の許容は維持 | 対照 9 件、`JointDefinition` |
| A-30 | `authors` は 1 件以上が必須。ID・ダイジェストの検査を `fullmatch` に。著者との比較は大文字小文字を区別しない | 対照 10 件、`IdentifiersAreExact` |
| A-31 | `bound`、`includes`、`depends_on`、`cites`、`authors`、`claim_types`、`rules_required`、`judgment_for`、`members` の繰り返しを入力不正に | 対照 8 件 |
| A-32 | 主張の判断項目を、問題のない承認すべての和集合で判定（承認 ID の順序に依存しない）。合算の条件は SPEC §6.6 | 対照 6 件 |
| A-33 | 共同条件の値の比較を `same_json`（真偽値と整数を区別、入れ子も）に。`declared_in` も同様 | 対照 14 件、`SameJson` |
| A-34 | 判定済みフラグのキーを、自由形式の部分の任意の深さで入力不正に（SPEC §2 と実装を一致させた）。値の文字列は対象外 | 対照 5 件、`JudgementKeys` |
| A-35 | 子プロセスの環境を `tests/childenv.py` に集約（`PATH`、`SystemRoot` など必要なものだけ継承。`-X utf8`、出力は UTF-8 で読む）。変異試験は断言失敗だけを検出に数える | `ChildProcessEnvironment`、`test_mutants.py` |

## 3. 既存 122 対照の変更

- 期待値（状態と理由集合）の変更: **0 件**。`CONTROLS.md` の 1〜122 行は、3bf18af の同じ行と一致する。
- 対照の**構築手順**を変えたもの: 4 件。期待値は同じ。
  - `artifact digest differs`、`document missing from the inventory`、`inventory lists an element outside the document`: 承認が目録を束縛するようになったため、目録を先に決めてから承認する順序にした（`Case.set_inventory`）。
  - `new dependency covered by a judgement`: 新しい辺 C1→X1 は文書の依存グラフの変更でもあるため、文書承認にも `graph:D1` の影響判定を 1 件足した（期待は `ready` のまま）。
- 補助関数（`tests/fixtures.py`）は、承認の束縛を新しい仕様（§3、§6）で計算するように変えた。
- 新しい対照は 78 件（合計 200 件）。

## 4. 解釈を確認したい点

- A-25 の「実質的に同じ目録の順序変更は区別してください」は、**順序だけの変更は、実質的な変更（名前・構成・参照先・ダイジェスト）とは区別し、同じ目録として扱う**と読んで実装した（順序の入れ替えで承認は失効しない）。逆の意味（順序の変更も別の目録として扱う）なら、`canon.inventory_digest` の整列をやめる 1 行の変更で対応できる。
- A-26 の「`invalidates` の記録」は、現在の変更と一致しなくても、その承認 ID を終了させる（判断の記録を正本とする）。
- A-34 は、実装を SPEC に合わせた（キーは予約語として任意の深さで禁止）。内容のキーに `status`、`state`、`ok` などを使う正当なデータは、P1b の名前空間の導入まで拒否される。
