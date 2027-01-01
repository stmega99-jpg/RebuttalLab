# 独立参照評価器 仕様（P1a、P1b-1）

> P1b-1（`p1b-1.12`、`ref-numeric-11`、入力 `refeval-input/3`、結果 `refeval-result/3`、規則 `ref-rules-2`）の追加は §13 と `P1B1-NUMERIC.md`。P1a の入力（`refeval-input/1`）は閲覧と移行だけで、提出できない（§13.1）。以下 §2〜§12 は P1a の記述で、v2 で変わった点は §13 に書く。

- 基準コミット: `9b965d0a85b96201ec7f2cd30f54ed96ce927782`
- 実装: `refeval/`（Python 標準ライブラリだけ）、試験: `tests/`（標準ライブラリの `unittest`）
- 位置づけ: 製品本体から独立した**全再評価器**の骨格。製品には接続しない。P1b 以降の課題は §12。
- この文書にない挙動は仕様にない。**実装していないものを実装済みとは書かない**（§10、§11）。

## 1. 独立性

- 標準ライブラリだけを import する。製品のモジュールを import しない。製品の判定関数、解析器、正規化関数、描画関数をコピーしない。
- 共有するのは、この仕様が定義するデータ仕様、閉じた語彙、規則表だけ（`refeval/vocab.py`。判定の処理を含まない）。ダイジェストの形式（§3）は製品の D1 と同じ形を**仕様として**定めたもので、実装は別に書いてある。
- 検査（`tests/test_independence.py`）: import の静的検査（標準ライブラリと `refeval` だけ）、製品モジュール名の禁止、パッケージの時計・乱数・ネットワーク・ファイル・プロセスの各モジュールの禁止、動的コード・ファイルを開く呼び出しの禁止、製品の関数と AST が同一の関数がないこと（製品があるときだけ。最善の努力であり、改名したコピーは検出しない）、製品を含まない複製での全試験の通過、作業ディレクトリ・環境変数・タイムゾーンに依存しないこと。

## 2. 凍結入力（P1a は `refeval-input/1`、P1b-1 は `refeval-input/3`。違いは §13）

評価は `evaluate(frozen)` だけ。`frozen` は JSON の値（辞書、リスト、文字列、整数、真偽、null）。**浮動小数点は入力に現れてはならない**（数は整数、または十進文字列）。閉じたスキーマで、**未知のキーはすべて不正**。

- **判定済みフラグ**: `ready`、`valid`、`verified`、`approved`、`verdict`、`status`、`state`、`ok` など判定済みを表すキー名（`vocab.FORBIDDEN_FLAGS`）は、**構造のキーだけでなく、`content`、`slots`、`params` など自由形式の部分の、任意の深さのキー**にあっても入力不正とする（信用しないだけでなく、持ち込ませない）。自由記述の**値**（文字列）に `ready` などの語があっても、それはキーではないので許される。これらのキー名は予約語で、要素の内容のキーには使えない（P1b で名前空間の導入を検討する）。
- **識別子**: 案件・要素・承認・人物などの ID は ASCII の `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`、ダイジェストは小文字の 16 進 64 桁。**すべて全体一致**（`fullmatch`）で検査する（末尾の改行や、前置一致を許さない）。束縛の ID は、それに加えて擬似 ID（`claim:<主張>`、`inventory:<文書>`、`policy:<文書>`、`joint:<共同条件>`、`edge:<依存元>><依存先>`）を取れる。どの擬似 ID をどの承認が持てるかは §3.1 の表で決まり、未知の接頭辞、余分、対象の不一致、版が 1 でないものは入力不正。
- **繰り返しの禁止**: 同じ種類の ID の重複、`authors`、`document.includes`、`depends_on`、`cites`、`claim_types`、`rules_required`、`bound`、`judgment_for`、`members` の中の同じ値の繰り返しは、入力不正とする（辞書や集合にしたときに、後の値が前の値を黙って上書きするのを防ぐ）。
- **著者**: `authors` は 1 件以上が必須。独立性の確認に必要な著者情報の欠落を許さない。

| 項目 | 内容 |
|---|---|
| `schema` | `"refeval-input/1"` |
| `case_id` | 案件 ID |
| `target` | 提出先 `venue`、提出版 `submission_version` |
| `authors` | 著者の人物 ID の一覧（1 件以上。独立性の判定に使う） |
| `mode` | 運用モード。`self_confirmed`（自己確認）または `independent`（独立確認） |
| `evaluation_time` | 評価時点（非負の整数。時計は読まない） |
| `rules` | `rules_version`（現在の規則版）、`min_spec_version`（最低許容仕様版）、`trusted_min_spec_version`（信頼済みの最低版。評価器の外で維持される単調な下限。§6.5） |
| `elements` | 要素の一覧。要素 `id`、種類 `kind`（E/S/C/R/X/T/D）、版 `version`、内容 `content`（JSON の辞書）、宣言ダイジェスト `content_digest`、依存 `depends_on`（依存先の `id`、`version`、`digest`）。任意: `requires_approval`、`draft_digest`（未確定の下書きの内容ダイジェスト）、`lineage`（過去の版 `version`・`digest` の系譜） |
| `document` | 文書要素 `element_id`（種類 D）と、含める要素 `includes` |
| `claims` | 主張の一覧（§7）。`claim_id`、`element_id`（種類 C）、`claim_types`、`attributes`（7 属性）、`rules_required`、`cites`、任意の `rendering` |
| `joint_conditions` | 共同条件（任意）。`id`、`members`、`rule`、`params`、`requires_approval`、`min_changed_members` |
| `approvals` | 承認の一覧（§6） |
| `signatures` | 署名の抽象入力（§4） |
| `impact_judgements` | 影響判定（任意）。`approval_id`、`element_id`、`from_digest`、`to_digest`、`outcome`（`no_impact`/`invalidates`）、`judged_by`、`level`、`at` |
| `revocation_history` | 失効履歴（任意）。`approval_id`、`kind`（`withdrawn`/`explicit_revocation`/`invalidated_by_combined_change`。最後のものは共同承認だけ）、`by`、`at`。§6.2 |
| `warnings` | 警告（任意）。`severity`（`info`/`minor`/`critical`）、`raised_at`、`resolved_at`、`resolved_by` |
| `artifact_inventory` | 成果物目録。`name`、`element_id`、`digest` |

要素の要件: 内容ダイジェストは評価器が `element_digest(kind, content)` で**再計算**する。宣言値は照合に使うだけで、信用しない。以降の評価は再計算した値を使う。

時刻の整合は入力の不正として扱う: 承認の `granted_at` が評価時点より後、影響判定・失効の `at` が承認の `granted_at` より前または評価時点より後、警告の解決が発生より前、などは `input_invalid`。

## 3. 正規化とダイジェスト

`canonical(x)` は、キーを整列し、区切りを `,` と `:`、非 ASCII を保持、NaN を拒否して JSON にし、UTF-8 にしたもの。`digest(x)` はその SHA-256（小文字の 16 進）。

- 要素: `element_digest(kind, content) = digest({"kind": kind, "content": content})`。依存、版、系譜は含まない（依存の変化は、別に検出する）。
- 承認の核: `approval_core_digest(a) = digest(a から signature_id を除いたもの)`。署名が覆う対象。
- 擬似 ID（承認の `bound` が束縛する、要素でないもの。§3.1）:
  - `claim:<claim_id>`: `digest(主張レコード)`。属性の変更を、承認が見逃さないため。
  - `inventory:<文書要素 ID>`: **正規化した成果物目録**の `inventory_digest`。目録の各行 `{name, element_id, digest}` を `(name, element_id, digest)` で整列して `digest({"inventory": 行})`。名前、参照先、ダイジェスト、構成（行の増減）の変更は別のダイジェストになり、**順序の入れ替えだけ**は同じダイジェストになる。
  - `policy:<文書要素 ID>`: **承認の方針**の `policy_digest`。運用モード、**最低許容仕様版**（`min_spec_version`）、承認が必要な要素（`requires_approval`）の ID の整列、すべての共同条件（ID と定義のダイジェスト）、**主張ごとの必要性**（その主張が自身の承認を要するか、必要な人の判断項目の集合）。必要な承認や判断を消す・弱める・置き換える変更、最低版の変更を、文書の承認が検出するため。主張の必要性は、評価器が主張レコードから**導出**する（入力の判定済みの値を使わない）。
  - `authors:<案件 ID>`: **独立水準の承認だけ**が持つ。承認時の著者集合の `authors_digest`（人物 ID の大文字小文字を畳み、重複を除き、整列した集合）。順序の入れ替えや大文字小文字の違いは同じ集合で、著者の追加・削除は別の集合。
  - `joint:<共同条件 ID>`: 共同条件の定義の `joint_digest`。ID、規則、引数、構成員（順序つき）、承認の要否、閾値、規則版を `digest` したもの。
  - `edge:<依存元>><依存先>`: 1 本の依存の辺。`edge_digest(a, b) = digest({"edge": [a, b]})`（ID の組だけ。版とダイジェストは含まない）。辺は 1 本ずつ束縛する（以前の、グラフ全体の `graph:` は廃止した）。
- JSON 値の比較（共同条件）は `same_json`: 真偽値と整数、`null` と 0 などを区別し、入れ子の配列・辞書も型を保って比べる。

### 3.1 擬似 ID と版

| 接頭辞 | 持てる承認 | 版 |
|---|---|---|
| `edge:` | element、claim、document（joint は不可） | 1 |
| `claim:<id>` | claim（自分の主張だけ）、document（任意の主張。消えた主張の履歴を含む） | 1 |
| `inventory:<文書>`、`policy:<文書>` | document（その文書だけ） | 1 |
| `joint:<id>` | joint（自分の共同条件だけ） | 1 |
| `authors:<案件 ID>` | 独立水準の承認（その承認の案件の ID だけ。自己水準の承認は持てない） | 1 |
| `numeric:<claim>`、`evidence_set:<claim>`（v2） | claim（自分の主張だけ）、document（任意の主張） | 1 |
| `rules:<案件 ID>`（v2） | すべての承認 | 1 |

- 擬似 ID は版の履歴を持たない。版は常に 1 で、それ以外は入力不正。
- 判定に使う `element_id` に擬似 ID を書く場合も、その承認が持てるものに限る。
- 要素の ID（接頭辞なし）は、どの承認にも書ける（消えた要素は正当な履歴）。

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

出力（`refeval-result/1`）: `submission`、`reasons`（`code`、`subject`、`detail`、`severity`。整列済み）、`reason_codes`、`approvals`（承認ごとの `validity`、`binding`、`problems`、`signature`）、`signatures`、`requirements`（必須承認と、それを満たした承認）、`claims`（要する人の判断、カバーされた判断、判断の提供者 `judgment_providers`、除外された承認 `judgment_excluded`、問題のない承認 `sound_approvals`）、`history_to_record`（呼び出し側が `revocation_history` に追記すべき記録。§6.2）、`input_digest`、`not_evaluated`（未評価の項目の一覧）。承認ごとの記録には `terminated`、`invalidation_basis`（`recorded`、`current_state`、`record_defect`）、`binding_defect` も含む。

## 6. 承認と失効

承認は、種類（`element`、`claim`、`document`、`joint`）と対象 `subject` を持ち、**束縛**（`bound`: 要素 ID または擬似 ID、版、ダイジェスト）を記録する。評価器は、種類ごとに**現在あるべき束縛**を、全状態から再計算する。

| 種類 | あるべき束縛（要素の ID は存在するものだけ） | 承認の「自身」（own） |
|---|---|---|
| `element` | 対象要素とその依存の閉包、閉包の辺 | 対象要素 |
| `claim` | 主張の要素とその依存の閉包、引用する要素の閉包、閉包の辺、`claim:<id>` | 主張の要素、`claim:<id>` |
| `document` | 文書要素、含める要素、**すべての主張**の要素と引用とそれぞれの依存の閉包、その辺、すべての `claim:<id>`、`inventory:<文書>`、`policy:<文書>` | 文書要素、`inventory:<文書>`、`policy:<文書>` |

どの種類でも、**独立水準の承認**は、上に加えて `authors:<案件 ID>` を束縛し、それも承認の自身（影響判定でカバーできない）である。
| `joint` | 構成要素（存在するもの）、`joint:<id>` | `joint:<id>` |

### 6.1 束縛と現在の比較

ID ごとに比べる。同じダイジェストなら変化なし。違えば、その承認、その ID、旧ダイジェスト、新ダイジェスト（削除は null、新規の依存は旧が null）に一致する影響判定を探す。

- `invalidates` があれば**失効**。
- `no_impact` が、承認以上の水準で、独立承認なら著者以外（大文字小文字を区別せず）の人によるものであれば**カバー済み**。ただし、承認の**自身**（上の表）の変更は、影響判定でカバーできない。署名した文書、文書の目録、主張の要素と主張レコード、承認した要素、共同条件の定義は、変えたら承認し直す。依存、引用、含める要素の変更は、適切な影響判定でカバーできる。
- なければ**影響判定待ち**。
- 束縛した版が、要素の現在の版より大きい、または系譜が矛盾する場合は、その承認を失効とみなす。
- **辺**（`edge:`）の追加・削除は、1 本ずつ変更として扱う。要素が新しく評価に入った、または出た場合に、その要素に触れる辺は、**その要素の（カバー済みの）影響判定が説明する**。それ以外の辺（もとから評価に入っている要素どうしの辺）は、その辺自身の影響判定が要る。新しい要素への判定は、同時に起きた別の辺の変更を免除しない。辺の追加と削除が相殺して、現在が承認時と同じなら、判定は要らない。

### 6.2 失効は最終（履歴入力が必要な範囲）

純粋な全再評価器は、記憶を持たない。過去の状態は、**入力に履歴として記録されている範囲でだけ**、評価に使える。現在の状態から過去の失効を推測することはしない。

| 履歴入力 | 場所 | 効果 |
|---|---|---|
| 撤回 | `revocation_history`、`kind = withdrawn` | その承認 ID は終了（最終） |
| 明示失効 | `revocation_history`、`kind = explicit_revocation` | 同上 |
| `invalidates` の影響判定 | `impact_judgements`、`outcome = invalidates` | 同上。現在の変更と一致していなくても、判断の記録が正本 |
| 共同承認の複合変更による失効 | `revocation_history`、`kind = invalidated_by_combined_change`（共同承認だけ） | 同上 |

- 上のどれかが記録された承認 ID は、**内容が承認時に戻っても復活しない**（出力の `terminated`、`invalidation_basis = recorded`）。新しい承認は、新しい承認 ID で行う。
- **保証できない範囲**: 複合変更による失効（共同承認の許容を超える同時変更）は、**現在の状態の性質**として評価する。評価の時点で成立していなければ（片方を戻せば許容の範囲に戻る）、履歴に `invalidated_by_combined_change` が記録されていない限り、過去にその状態があったことを、評価器は知らない。この範囲では、承認の復活を防げない（`tests/test_audit_round2.py` の `test_documented_range_...`）。
- **復活を防ぐ手順（機械処理の形式）**: 評価器は、複合変更で失効している承認（`invalidation_basis = current_state`）を、出力の `history_to_record` に挙げる。各要素は、`revocation_history` の記録の**機械の部分だけ**（`approval_id`、`kind`）を持ち、説明文などの他のキーを持たない。正規の変換は `refeval.history_record(entry, record_id, by, at)` で、`{record_id, approval_id, kind, by, at}` を返す。呼び出し側は、`record_id`（一意）、`by`（記録する人）、`at`（承認の付与以後で、評価時点以前の時刻）を決めて `revocation_history` に追記し、評価をやり直す。追記後の評価では、承認は `invalidation_basis = recorded`、`terminated = true` になり、`history_to_record` は空になる（同じ追記要求は繰り返されない）。評価器は履歴を作らない。
- 履歴が欠けた（記録が削除された、評価の間に起きた失効が記録されなかった）場合は、評価器は検出できない。履歴の完全性（追記のみ、順序、改ざんの検出）は、評価器の外の仕組みの責任であり、P1a の範囲外である。
- 記録を、より強く（鎖状のダイジェスト、過去の評価結果の検査点）する案は P1b 以降で検討する。
- 区別: **未判定の変更**（`impact_pending`。内容が戻れば解消する。意図的に可逆）、**未確定の下書き**（`uncommitted_draft_edit`。承認に触れない）、**無関係と確定した変更**（`no_impact` でカバー済み。承認は有効）、**記録された終了**（`terminated`。復活しない）、**現在の状態だけの失効**（`invalidation_basis = current_state`。記録がなければ復活しうる）、**記録の欠陥**（`record_defect`。§6.4）。

### 6.3 版の規則

- 要素の版は、現在の版と、系譜（`lineage`）に挙げた過去の版が存在する版。`depends_on` の依存は、版とダイジェストを記録する。
  - 版が現在の版より大きい: `dependency_version_unknown`（`block`）。
  - 版が系譜にあり、系譜のダイジェストと違う: `lineage_inconsistent`。
  - ダイジェストが依存先の現在のダイジェストと違う: `dependency_stale`。ダイジェストが同じなら、版が過去でも新しい（戻し変更）。
  - 系譜は、与えられた過去の版だけを主張する（完全性は求めない）。系譜にない過去の版は、ダイジェストだけで判断する。
- 承認の `bound` の要素の版も同様（現在の版より大きい、系譜と矛盾する場合は失効）。
- **同じ要素 ID の同じ版に、異なる内容があってはならない**（版の登録簿）: この案件の検証対象について、次の**明示された内容**を（要素 ID、版）ごとに集める。要素本体（現在の版）、`lineage` の各行、`depends_on` の各記録、この案件の承認の `bound` の要素の行（擬似 ID は含めない。別の案件の承認も含めない）。1 つの（要素 ID、版）に異なる内容が 2 つ以上あれば、**現在の版がいくつであっても**矛盾とする。
  - `lineage` が関わる矛盾は `lineage_inconsistent`、それ以外（承認どうし、承認と依存の記録、依存の記録どうし、要素本体と承認など）は `version_content_conflict`（どちらも `block`）。影響判定では解消できない。現在の版と同じ版を指して内容が違う承認の束縛は、その承認を失効とみなす。
  - **履歴の欠落と明示的な矛盾は区別する**: ある版が、どこにも書かれていない、または 1 か所にだけ書かれているのは矛盾ではない。同じ内容を持つ異なる版（戻し変更）も矛盾ではない。正常な版の増加も矛盾ではない。
- 擬似 ID の版の意味は §3.1: 常に 1。

### 6.4 共同条件

- 共同条件は `min_changed_members`（k）を持ち、構成員の数以下で、構成員は重複しない（違反は入力不正）。
- 共同条件の承認は、定義（`joint:<id>`）を固定する。定義が変わると、許容にかかわらず影響判定待ち。
- **束縛の完全性**: 承認した定義が現在と同じ（`joint:<id>` が一致）なのに、構成員（存在するもの）の行が束縛に欠けている承認は、記録の欠陥であり、許容の対象にしない。承認は `invalidated`（`binding_defect = incomplete_joint_binding`、`terminated` は偽）になる。許容の閾値は、完全な束縛に対する構成員の変更にだけ適用する。承認後に構成員が変わった（定義が変わった）場合は、定義の変更として影響判定待ち。
- 構成員の変更: カバーされていない変更が k 未満なら有効（許容）。k 以上で、k が 2 以上なら**失効**（複数変更で初めて生じる失効。履歴に記録されなければ、現在の状態の性質。§6.2）、k が 1 なら影響判定待ち。
- 機械的な規則（`equal_field`、`declared_in`）は、承認の有効性とは別に、常に評価する。値の比較は `same_json`（真偽値と整数を区別する）。

### 6.5 そのほかの失効と降格

- **無関係な変更**: 承認の束縛にも、要素の閉包にも入らない要素の変更は、どの承認にも影響しない。
- **戻し変更（X→Y→X）**: 全状態からの再評価なので、現在の内容が承認時と同じダイジェストなら、版番号が変わっていても束縛は変化なし。ただし、6.2 の終了した承認は戻らない。
- **未確定の下書き編集**: `draft_digest` が確定版と異なれば `uncommitted_draft_edit`（`hold`）。承認の有効性には触れない。
- **規則版変更**: 承認の `rules_version` が現在の規則版と違えば `rules_version_changed`。
- **旧形式への降格**: 承認または署名の `spec_version` が `min_spec_version` より小さければ、承認は `below_min_spec`、署名は `below_min_spec`（適用できない）。評価器の最大版（2）より大きければ `unsupported_spec_version`（`block`）。
- **最低許容仕様版は承認の方針の一部**: `min_spec_version` は `policy:<文書>` に含まれ、文書承認の自身である。変更は影響判定で免除できず、新しい文書承認が要る。
- **信頼済みの最低版と、評価器の外の履歴**: `rules.trusted_min_spec_version` は、案件の最低許容版の**単調な下限**で、**評価器の外**の仕組み（案件の履歴を保持する側）が維持し、評価に渡す**信頼済みの入力**である。`min_spec_version` がそれより小さければ `min_spec_below_trusted`（`block`）。評価器は、現在の承認や署名の版から、過去の最低版を推測しない。必要な入力と、外で維持するものの区別:
  - 評価器に必要な入力（信頼済み）: `trusted_min_spec_version`（案件で一度でも許容した最低版の最大値）。
  - 評価器の外で維持する履歴: その値が下がらないこと（単調性）、いつ・誰が引き上げたか、入力ファイルの版の履歴。
  - **保証対象外**: すべての入力（信頼済みの最低版、最低版、承認、署名、履歴）が**同時に古いものへ戻された**場合（完全なロールバック）は、評価器は検出できない。これは、入力を保存する仕組みの責任である（`tests/test_audit_round3.py` の `test_documented_range_...`）。
- **有効期限**: `expires_at` が評価時点以前なら `expired`。
- **別案件への流用**: `case_id` が違う承認は、数えず、常に `approval_foreign_case`（`block`）。提出先・提出版が違う承認は `target_mismatch`（`hold`）。

### 6.6 必須承認と独立性

- 文書の承認は常に必要。主張の承認は、運用モードが独立確認のとき、または人の判断が要る主張のときに必要。`requires_approval` を持つ要素と、共同条件の承認は、そう指定されたときに必要。
- 水準は `self` < `independent`。独立確認のモードでは `independent` が必要。独立水準の承認は、署名の参照が必要で、承認者が著者であってはならない（著者との比較は大文字小文字を区別しない）。`authors` は必須。
- **独立性は、承認時の著者集合に束縛される**: 独立水準の承認は `authors:<案件 ID>` を束縛する（§3）。著者一覧が変わる（人が増える、減る）と、独立承認は影響判定待ちになり、影響判定ではカバーできない。著者だった人の承認を、著者一覧から削除するだけで有効な独立承認に変えることはできない。正当な著者変更の後は、新しい独立確認者（または、もう著者でない同じ人物）が、新しい承認 ID で再承認する。順序の入れ替え、大文字小文字の違いは同じ集合で、変更ではない。大文字小文字だけが違う重複は入力不正。
- **保証範囲**: 評価器が保証するのは、**記録された人物 ID と、記録された著者集合の関係**だけである。人物 ID が実際に誰かという、独立性の実態は、外部の本人確認に依存し、評価器の範囲外。
- 必須承認は、問題のない承認が 1 件あれば満たされる。古い承認や不完全な承認が残っていても、問題のない承認があれば、それらの問題は理由にならない。候補がすべて問題を持てば、その問題がすべて理由になる。候補がなければ `approval_missing`。
- **判断の提供者の出力**: 主張ごとに `judgment_providers`（判断項目 → 判断を提供した、問題のない承認 ID の整列）、`judgment_excluded`（判断項目 → 判断項目を挙げたが数えられない承認 ID と、その理由コード）、`sound_approvals`（問題のない承認の一覧）を出力する。必須承認の `satisfied_by` は、問題のない承認のうち最初の 1 件で、判断の提供者を表さない。
- **人の判断の合算**: 主張の判断項目（`judgment_for`）は、その主張の、**問題がなく水準を満たすすべての承認の和集合**で満たされる（それぞれが別の人の判断であり、承認 ID の順序や、判断項目のない承認は、他の承認を無効にしない）。問題のある承認（撤回、失効、水準不足など）の判断項目は数えない。

### 6.7 文書と主張

- 文書が立つ要素（`document_nodes`）は、文書要素、含める要素、**すべての主張の要素・引用・それぞれの依存の閉包**。
- 文書が立つ種類 C の要素には、ちょうど 1 つの主張レコードがなければならない。ない、または 2 つの主張が同じ C を指す場合は `structural_conflict`。

警告: 重大度 `critical` で `resolved_at` のないものは、承認の前後を問わず `critical_warning_open`（`hold`）。承認の後に出たものは `detail` に記す。

## 7. 科学的主張の外枠

**属性の名称は暫定**である。統合仕様 v1.2 の 7 属性の名称は、このリポジトリに記録がなかったため、P1a では次の表（`vocab.ATTRIBUTES`、`ATTRIBUTE_VALUES`、`APPLIES_TO`）を仮に置いた。名称と値の語彙は `vocab.py` の表にあるが、`science.py` には一部の名前が直接埋め込まれている（一覧は `ATTRIBUTE-MIGRATION.md` §3）。**統合仕様との突き合わせは、技術統括の確認事項**（§12）。正式な 7 属性（F1〜F7）との対応と移行計画は `ATTRIBUTE-MIGRATION.md` にある。正式属性への実装変更は P1b まで保留している。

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
- 数値スロット（v2）は `{"decimal": "74.84", "places": 1, "display_unit": "percent"}` または `{"ratio": [60, 100], "places": 1, "display_unit": "percent"}`。`display_unit` は `percent`（常に `%` を付ける）か `proportion`。`decimal` は表示単位の数、`ratio` は常に割合（60/100 は `percent` で 60%）。旧 `percent` 真偽値は v2 では入力不正。`places` は 0〜6。値は `fractions.Fraction`（厳密な有理数）、丸めは整数演算の**偶数丸め**で、**厳密な値から一度だけ**行う。`float` は一切使わない。P1a の形式（`percent` 真偽値）は `refeval/p1a/` に凍結してある。
- 現行仕様との照合: 丸めの規則は、`p0/FORMAT-CONVENTIONS.md` §6（builder の偶数丸め）と同じ規則を、別の実装で書いた。照合は P1a では `decimal.quantize(ROUND_HALF_EVEN)` との一致（試験の外部オラクル。12,824 件）までで、**製品の `round_fraction` との直接の照合は P1b 以降**。

## 9. 停止理由の語彙

重大度 `block` は提出可否を `blocked` にし、`hold` は `draft_only` にする。

<!-- reasons:start -->
| 理由コード | 重大度 | 系統 | 承認で解消可 | 意味 |
|---|---|---|---|---|
| `input_invalid` | block | input | いいえ | 入力が閉じたスキーマに合わない（未知のキー、型の違い、浮動小数点、判定済みフラグのキー、全体一致しない ID、重複 ID・値の繰り返し、著者の欠落、閾値の超過、時刻の矛盾、存在しない参照、承認が持てない擬似 ID、擬似 ID の版が 1 でない）。以後の評価はしない |
| `unsupported_schema_version` | block | input | いいえ | 入力のスキーマ版がこの評価器の対象外 |
| `rules_version_unsupported` | block | input | いいえ | 規則版がこの評価器の対象外 |
| `unsupported_spec_version` | block | input | いいえ | 承認または署名の形式の版が、この評価器の最大版（2）より新しい |
| `unsupported_claim_type` | block | input | いいえ | 閉じた主張の種類にない値 |
| `unsupported_joint_rule` | block | input | いいえ | 閉じた共同条件の規則にない値、または引数の形が違う |
| `unknown_rule` | block | input | いいえ | R1〜R14 にない規則 ID が要求された |
| `unsupported_rule_required` | block | input | いいえ | 主張が R1〜R14 の規則を要するが、P1a は実装していない（P1b） |
| `evaluator_error` | block | input | いいえ | 評価器の内部の例外。決して ready にならない |
| `numeric_value_mismatch` | block | numeric | いいえ | 表示した数の厳密な値が、束縛した事実の厳密な値と違う（丸める前に比べる）。観測件数の束縛では分子・分母が一致しない |
| `numeric_source_changed` | block | numeric | いいえ | 束縛が指す事実の内容（ダイジェスト）が、束縛した後に変わった。更新されていない束縛と事実の数値を比べない |
| `numeric_scale_mismatch` | block | numeric | いいえ | 尺度の変換が事実と表示単位に合わない（`identity` と明示的な変換だけを許す） |
| `numeric_context_mismatch` | block | numeric | いいえ | 文が述べる指標・変種・集約・データ・分割・条件が、束縛した事実と違う |
| `numeric_precision_overstated` | block | numeric | いいえ | 丸められた値の分解能より細かい桁で表示した。または事実の `display_places_max` を超えた |
| `numeric_boundary_misrepresented` | block | numeric | いいえ | 0 でない値を 0 と、1 でない値を 100%（または 1）と表示した |
| `numeric_fact_inconsistent` | block | numeric | いいえ | 事実の内部が食い違う（観測件数と値、`n_eval` と件数、単一の二値割合以外の件数） |
| `numeric_source_not_found` | block | numeric | いいえ | 束縛の根拠要素または事実がない、または存在しない版を指す |
| `numeric_source_not_cited` | block | numeric | いいえ | 束縛した根拠要素が、主張の引用から到達できない |
| `numeric_binding_unknown_slot` | block | numeric | いいえ | 束縛が、数値でないスロットまたは存在しないスロットを指す |
| `numeric_source_mode_mismatch` | block | numeric | いいえ | 文の出所の種別（自己実験・原典報告）と根拠要素の種類が合わない |
| `unsupported_numeric_rule` | block | numeric | いいえ | P1b-1 が実装していない数値の規則（原典からの再計算、閉じた表にない尺度変換・基準） |
| `numeric_binding_missing` | hold | numeric | いいえ | 数値スロットに束縛がない |
| `numeric_fact_incomplete` | hold | numeric | いいえ | 束縛が要求する情報（観測件数など）が事実にない、または二つの観測が同じ真の値になれるかを決められない（未確定は成立として扱わず保留。§13.18） |
| `numeric_condition_unknown` | hold | numeric | いいえ | 事実の条件（データ版、設定、母集団、時点）が `unknown`。`not_applicable` とは区別する |
| `numeric_display_ambiguous` | hold | numeric | いいえ | 桁を減らした表示が、報告値の許容区間の全体で同じにならない。または丸め方法が不明で桁を減らした |
| `numeric_source_version_unverified` | hold | numeric | いいえ | 過去の版への束縛を、系譜の記録で確認できない |
| `numeric_fact_contradiction` | block | numeric | いいえ | 同じ核キー（対象・指標・データ・分割）の関連事実の集合 A の内部で、同一観測・同一統計量の事実が明示的に矛盾している。どの事実を束縛しても、引用を外しても、選択を開示しても残る |
| `numeric_source_retired` | block | numeric | いいえ | 束縛した事実が、廃止または訂正の記録で除かれている |
| `run_identity_contradiction` | block | numeric | いいえ | `same` の閉包の中に、互いに別の実行と分かる記録がある（識別情報の構造矛盾）。現在の識別規則では入力から作れない（§13.14） |
| `numeric_rounding_boundary` | hold | numeric | いいえ | 丸めの実装が不明（`nearest_unspecified`）な値で、成立する真の値が丸め区間の端点だけ（計算経路の確認待ち） |
| `numeric_sample_size_differs` | hold | numeric | いいえ | 同じデータ・分割・版を主張する実行群の評価件数が違う（標本の違いの説明が要る）。順位・集計の判定は別に行い、その理由も残す |
| `required_check_unknown` | hold | numeric | いいえ | 主張に必要な検査が成立を確認できない（`check_status` が unknown）のに、その検査自身の理由も、実行できない直接の原因（束縛した事実がない・退役、文が描画できない、数値を比べられない。`vocab.DIRECT_CAUSES`）も記録されていない。同じ主張の独立した別の内容の理由があっても、この理由は検査名つきで残る（§13.18） |
| `numeric_selection_conflict` | block | numeric | いいえ | 選択の開示（唯一の結果、k 回中の最大）が、登録された実行と食い違う |
| `evidence_register_entry_missing` | block | evidence | いいえ | 現在の事実に対応する信頼済み登録簿の行（要素、事実、版、ダイジェスト）がない |
| `evidence_register_conflict` | block | evidence | いいえ | 登録簿の行が、同じ版の事実のダイジェスト・識別・核キーと食い違う、または同じ版に二つの行がある |
| `evidence_version_rollback` | block | evidence | いいえ | 要素の版が、信頼済み登録簿にある最新の行の版より古い（保存した旧版へ戻した） |
| `evidence_change_unrecorded` | block | evidence | いいえ | 過去の登録行の識別が変わった、または事実が消えたのに、廃止・訂正・関連性変更の記録がない |
| `evidence_correction_unresolved` | hold | evidence | いいえ | 訂正の経路の終端が廃止された事実、または記録なく変わった・消えた内容（unresolved）。訂正の対象は復活させず、訂正の効力が未解決として保留 |
| `evidence_resolution_invalid` | block | evidence | いいえ | 訂正記録が不正（対象が登録簿にない、自己参照、循環、訂正先がない・存在しない、同じ行への複数の記録、廃止した事実の再利用、別観測と証明される記録の `duplicate_registration` 廃止） |
| `numeric_competing_candidate` | hold | numeric | いいえ | 値が異なり、同一観測かどうかを決められない別の事実がある（観測の同一性が不明） |
| `numeric_selection_undisclosed` | hold | numeric | いいえ | 同じ指標に値の異なる別の観測があるのに、選択の開示がない、または開示を確認できない（事前選択の申告は確認できないので解除しない）。現行から消えた廃止の記録では、種類（文献か実験）を推定できないので、種類に依らず元の記録を同じ ID で後続版に戻して新しく承認する（文献の記録は文献の要素に残す案内も維持。原記録がなければ内容を推定しない。§13.23、A-168） |
| `numeric_condition_unreviewed` | hold | numeric | いいえ | 文に出ないデータ版・設定・母集団・時点の差で、値が異なる別の事実があり、文がそれを区別していない。詳細文は、本文に出ない条件（`which the sentence does not show`）と、本文が述べた条件を相手の記録が確認できない場合（`which the sentence states but this record does not confirm`、相手が `unknown`・`not_applicable`）を区別する（A-168） |
| `claim_template_mismatch` | block | template | いいえ | テンプレートが主張の型に合わない（`value_statement` は `descriptive_estimate` または `literature_report` を含む主張、`plan_statement` は `procedural_report` だけの主張）。自由記述の分類を持つ描画付きの主張 |
| `document_claim_text_missing` | block | document | いいえ | 主張の文が文書の本文の範囲にない、または範囲の本文が独立に再描画した主張の文と違う（部分文字列の含有では足りない） |
| `document_span_invalid` | block | document | いいえ | 本文範囲が不正（範囲外、重複、ダイジェスト不一致、存在しない主張、同じ主張に複数） |
| `unsupported_free_text` | hold | template | いいえ | 科学的な主張の自由記述、または分類のない手続き的な自由記述。承認だけでは機械確認済みの数値結果にならない |
| `document_unclaimed_text` | hold | document | いいえ | 本文範囲の外に空白以外の本文がある（下書きの保存は妨げない） |
| `numeric_source_record_mismatch` | block | numeric | いいえ | 文献の確認記録が、事実の内容（ダイジェスト）、出所（研究・版・位置）、確認者、または記録自身の版と食い違う |
| `numeric_source_unverified` | hold | numeric | いいえ | 文献の事実（`source_kind` を問わない）に、原典との正当な確認記録がない（`check_state` が `checked` でない、記録の欠落・形の不備）、または記録が不一致（`disagrees`）・撤回、独立案件で確認者が著者、確認記録が引用から到達できない、孫引きの検査（A-96、A-121）。確認記録が `agrees` なら `secondary_citation`・`author_summary`・`figure_reading` もその役割（`source_role`）のまま ready になる。確認記録があることと原典の報告として扱えることは別で、後者は `primary_text` の事実だけ（`numeric_source_mode_mismatch`、A-74） |
| `p1b1_checks_incomplete` | block | input | いいえ | 必須の v2 検査がすべて実装される前の評価器。未完成の v2 入力を ready にしないための門（実装完了後は出ない） |
| `input_schema_superseded` | block | input | いいえ | `refeval-input/2`（P1b-1 の以前の版の入力）。識別だけで評価しない。意味が変わったため旧承認・旧署名を持ち越さない。`legacy.migrate_v2_to_v3` で移行する（§13.13） |
| `legacy_input_not_submittable` | block | input | いいえ | `refeval-input/1` の入力。閲覧と移行だけで提出できない |
| `rules_version_below_trusted` | block | input | いいえ | 規則版が信頼済みの最低版より古い（降格の防止） |
| `content_digest_mismatch` | block | integrity | いいえ | 宣言された内容ダイジェストが、再計算した値と違う |
| `dependency_missing` | block | integrity | いいえ | 依存先の要素が存在しない |
| `dependency_cycle` | block | integrity | いいえ | 依存の循環 |
| `dependency_stale` | block | integrity | いいえ | 要素が記録している依存先のダイジェストが、依存先の現在の内容と違う（過去の版を指している場合を含む。派生物の作り直しが要る） |
| `dependency_version_unknown` | block | integrity | いいえ | 依存または承認が、要素の現在の版より大きい版を指している（存在しない版） |
| `version_content_conflict` | block | integrity | いいえ | 同じ要素 ID の同じ版に、異なる内容が明示されている（要素本体、依存の記録、承認の束縛の間。現在の版がいくつでも）。影響判定では解消できない |
| `min_spec_below_trusted` | block | integrity | いいえ | `min_spec_version` が信頼済みの最低版（`trusted_min_spec_version`）より小さい（最低版の引き下げ） |
| `lineage_inconsistent` | block | integrity | いいえ | 版の系譜が増加していない、現在の版のダイジェストと矛盾する、または系譜の行が、依存・承認の記録と同じ版で別の内容を示す |
| `document_reference_invalid` | block | integrity | いいえ | 文書が存在しない要素を含む、または文書要素が種類 D でない |
| `artifact_digest_mismatch` | block | integrity | いいえ | 成果物目録のダイジェストが、要素の現在の内容と違う |
| `artifact_missing_from_inventory` | block | integrity | いいえ | 文書要素が成果物目録にない |
| `artifact_not_in_document` | block | integrity | いいえ | 成果物目録が、文書に含まれない（または存在しない）要素を挙げている |
| `joint_member_missing` | block | integrity | いいえ | 共同条件の構成要素が存在しない |
| `joint_condition_violated` | block | integrity | いいえ | 共同条件の機械的な規則（equal_field、declared_in）が成り立たない |
| `missing_information` | hold | science | いいえ | 適用される属性が unknown。承認では解消できない |
| `human_judgment_required` | hold | science | はい | 人の判断が要る属性（needs_judgment）または自由記述の主張。判断を含む主張の承認（judgment_for）で解消できる唯一の理由 |
| `structural_conflict` | block | science | いいえ | 属性の宣言が適用条件や閉じた語彙と矛盾する、主張の参照が壊れている、文書の C 要素に主張レコードがない（または重複）。承認では解消できない |
| `unsupported_template` | block | template | いいえ | 閉じたテンプレート表にない ID |
| `template_incomplete` | block | template | いいえ | テンプレートの仕様が未完成（complete が偽） |
| `template_slot_invalid` | block | template | いいえ | スロットの集合、語彙、数値の形が仕様に合わない |
| `render_mismatch` | block | template | いいえ | 宣言された文面、または主張の要素の本文が、独立した再描画と一致しない |
| `approval_missing` | hold | approval | いいえ | 必須の承認が 1 件もない |
| `approval_withdrawn` | hold | approval | いいえ | 承認が撤回されている（失効履歴） |
| `approval_revoked` | hold | approval | いいえ | 承認が明示的に失効されている（失効履歴） |
| `approval_impact_pending` | hold | approval | いいえ | 束縛した要素、辺、擬似項目（目録、方針、共同条件の定義、主張レコード）が変わり、有効な影響判定がない。承認の自身の変更は、影響判定でカバーできない |
| `approval_invalidated` | hold | approval | いいえ | 影響判定が失効とした（最終）、共同承認の複合変更（記録がなければ現在の状態の性質）、記録された複合変更の失効（最終）、存在しない版・同じ版の別内容への束縛、共同承認の束縛の欠落（記録の欠陥） |
| `approval_predates_record` | hold | approval | いいえ | 承認の `granted_at` が、承認の範囲にある確認記録の `checked_at` または訂正記録の `at` より前（承認はまだなかった記録を覆えない。同時刻は許す）。主張の承認はその主張の記録、文書の承認はすべての主張の記録だけを見る |
| `approval_record_order_unknown` | hold | approval | いいえ | 範囲内の記録が承認と同時刻で、承認がその記録を持つ項目（確認の T 要素、`evidence_set:<主張>`）を現在のダイジェストで束縛していない（順序を確認できない）。配列順や ID の順は時間の証拠にしない |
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
8. 撤回、明示失効、`invalidates` の影響判定は、その承認 ID を終了させ、内容が戻っても復活しない。履歴のない承認は、内容が戻れば有効に戻る（全状態からの再評価）。
9. 未対応のもの（未知のスキーマ版、規則版、主張の種類、規則、共同条件の規則、テンプレート、未完成のテンプレート、新しい形式の版）は ready にならない。
10. 評価器の内部の例外は ready にならない。
11. 署名の真正性、適用性、承認の有効性、提出可否は別の値として出力される。
12. 承認の自身（署名した文書、目録、主張の要素と主張レコード、承認した要素、共同条件の定義）の変更は、影響判定で現版適用に戻せない。
13. 成果物目録は文書の承認に束縛される（名前、構成、参照先、ダイジェスト。順序だけは区別しない）。
14. 文書が立つ要素は、すべての主張の引用と依存の閉包を含み、依存の辺の変更（同じ ID 集合でも）が検出される。
15. 文書が立つ C 要素と主張レコードは 1 対 1。
16. 存在しない版への依存・束縛は受理しない。
17. 共同条件の定義（ID、規則、引数、構成員、閾値、規則版）は承認時に固定され、閾値が構成員の数を超える入力や、構成員の重複は入力不正。
18. 独立性の判定に著者情報は必須で、ID は全体一致、著者との比較は大文字小文字を区別しない。
19. 同じ ID・値の繰り返しは入力不正（黙って上書きしない）。
20. 主張の判断項目は、問題のない承認すべての和集合で満たされ、承認 ID の順序に依存しない。
21. 共同条件の値の比較は、真偽値と整数を区別する。
22. 判定済みフラグのキーは、自由形式の部分の任意の深さでも入力不正。
23. 結果はハッシュシードに依存しない（集合・辞書の反復順から選ばない。12 のシードで同一の結果）。承認が持てる擬似 ID は種類と対象で決まり、未知・余分・対象不一致・版が 1 でないものは入力不正。
24. 辺は 1 本ずつ束縛する。新しい要素への判定は、同時に起きた別の辺の変更を免除しない。
25. 承認の方針（運用モード、承認が必要な要素、共同条件の定義）は文書の承認に束縛され、必要な承認を消すだけでは旧承認は通らない。方針は文書承認の自身で、影響判定では戻せない。
26. 同じ要素 ID の同じ版に、要素本体・系譜・依存の記録・承認の束縛のどこかで異なる内容が明示されていれば、現在の版に関係なく拒否する（`version_content_conflict`、`lineage_inconsistent`。影響判定では解消できない）。履歴の欠落は矛盾ではない。
27. 共同承認の許容は、完全な束縛に対する構成員の変更にだけ適用する。
28. 判断項目ごとに、判断を提供した問題のない承認が出力される。除外された承認は理由つきで出力される。
29. 主張ごとの承認の要否と必要な判断項目は、評価器が主張レコードから導出し、承認の方針に束縛される。要件の追加・削除・置換は、旧い文書承認の影響判定では承認済みにならない。
30. 最低許容仕様版は承認の方針に含まれ、信頼済みの最低版より小さい `min_spec_version` は拒否される。
31. 独立水準の承認は、承認時の著者集合に束縛される。
32. `history_to_record` の要素は `revocation_history` の機械の部分だけで、`history_record` で変換して登録すると、同じ追記要求は繰り返されない。

## 11. 実装していないもの（未実装）と保証範囲

未実装（`not_evaluated` にも出力する）:

- 規則 R1〜R14 の内容（P1b）。
- 署名の暗号学的検証（外部の抽象入力）。実署名（Ed25519）との接続、鍵の固定・交換・失効履歴は対象外。
- 信頼済みの最低版の単調性の維持、すべての入力が同時に古いものへ戻される完全なロールバックの検出（§6.5）、人物 ID の実体の確認（§6.6）。
- 失効の履歴の完全性と、評価と評価の間に起きた状態の記憶（§6.2。履歴に記録されなかった複合変更による失効は、内容が戻ると復活しうる）。
- 要素の項目単位の「無関係」判定（要素のどの変更も、束縛した承認にとっては変更）。
- T 要素の固有の意味（スキーマ、ダイジェスト、依存の検査だけ）。
- 部分再評価とキャッシュ（実装しない方針）。
- 有限モデルの全探索、Hypothesis による性質ベース試験（後続工程）。
- 製品との差分比較、製品の `round_fraction` などとの直接の照合（監査側の独立照合は実施済みだが、このリポジトリの試験には含まれない）。
- （P1b-1 で実装済み）主張の数値と根拠の内容の結び付き（§13）。P1a の必須反例は `tests/test_p1b1_counterexample.py` の 4 段階の通常の回帰試験になった。残る限界は `P1B1-NUMERIC.md` §5。
- 正式な 7 属性（F1〜F7）への置き換え（`ATTRIBUTE-MIGRATION.md`）。

保証範囲: このリポジトリの合成対照（`CONTROLS.md`）と試験が確認した挙動に限る。実データ、未使用評価集合、製品との一致は確認していない。

## 12. P1b 以降の課題

- 正式な 7 属性（F1〜F7）への置き換えと移行（`ATTRIBUTE-MIGRATION.md`）。
- （済）主張の数値と根拠の内容の結び付き（§13、P1b-1）。複数数値スロットの実テンプレートは P1b-2。
- R1〜R14 の詳細、比較可能性、結合方法、指標型の表。暫定の `RULES_NEEDED` の置換。
- 項目単位の関連性、T 要素の意味、承認の 3 水準の詳細。
- 有限モデルと性質ベース試験。製品との接続（読み取り専用の変換）と、実署名検証の接続。
- 丸めを製品の関数と直接照合する試験。

## 13. P1b-1 の追加（数値と根拠の結び付き）

最終版は `P1B1-NUMERIC.md`。ここには、評価器の骨格に入った変更だけを書く。

### 13.1 入力の版と旧形式

- 入力は `refeval-input/3`、結果は `refeval-result/3`（`refeval-input/2` は旧形式。§13.13）。規則版は `ref-rules-2`（`rules.trusted_min_rules_version` を信頼済みの最低版として必須とし、下回れば `rules_version_below_trusted`）。数値規則の版は `ref-numeric-8`、評価器の版は `p1b-1.9`（第 9 回監査で更新。§13.21、第 8 回は §13.20）。
- `refeval-input/1` は `refeval/p1a/`（基準コミット `ba88e28` の凍結複製）で評価した P1a の結果を `legacy_view` に付け、**必ず `blocked`（`legacy_input_not_submittable`）**とする。フォールバックはない。旧承認・旧署名は新しい形式の承認に自動では昇格しない。
- 未完成の v2 検査がある間は `p1b1_checks_incomplete`（`block`）が付き、v2 入力は ready にならない（実装完了時に消える）。

### 13.2 追加の擬似 ID

- `numeric:<claim>`: 主張の描画、数値束縛、自由記述の分類、束縛した事実のダイジェスト（版番号は含まない）。
- `evidence_set:<claim>`: 主張の核キーに関連する事実、登録簿の行、訂正記録。
- `rules:<案件>`: 規則版、数値規則の版、評価器の版。すべての承認が持つ。
- いずれも承認の**自分の対象**で、影響判断の `no_impact` で免除できない。`claim:<id>` は描画・束縛・自由記述の分類を除いた主張記録のダイジェストになった。

### 13.3 事実（`content.facts`）と束縛

- **登録簿が覆うもの（棚卸し）**: `identity_digest` = 測るもの（指標、変種、クラス、陽性クラス、集約、データ、分割、条件）と**観測の記録の全体**（E は `run`、S は `source`: `source_kind`、`cited_primary`、`k`、実行群、プロトコル、種を含む）。`value_digest` = 値、観測件数、`n_eval`。これらが変わると旧い行への訂正記録が要る。覆わないもの: 任意の注記（`verification` キーは `fact_digest` から除く）、`source_check`（確認の記録。人が確認するたびに変わり、確認記録（T）とダイジェストで結ばれる。`fact_digest` には入る）、要素の注記。確認記録だけの更新は記録を要さず、科学的な識別・値の変更は要る。
- 事実の識別: `metric` と `metric_variant` の表（accuracy は standard か balanced、precision・recall・f1 は binary、micro、macro、weighted、per_class。**standard は precision・recall・f1 に使えない**）。`binary` は `positive_class` を必須とし（本文・事実・比較用の鍵・束縛の照合に入る）、`per_class` は `class_name` を必須とする（別のキー。混用しない）。`dataset_version`、`setting`、`population_id`、`time_id` は `{kind: value|unknown|not_applicable, id}` で状態を構造として書く（`value` の `id` は具体的な識別子。`unspecified` などの状態語は具体値の識別子にできず入力不正）。
- E と S の `content` は `facts`（最大 50 件、全体で 400 件）だけに測定値を置く。`metric`、`dataset`、`split`、`value`、`entity`、`scale`、`unit`、`setting`、`population_id`、`time_id` を `content` の直下に書くと入力不正。事実は閉じた形で、識別（指標、変種、クラス、集約、データ、データ版、分割、設定、母集団、時点）と観測の同一性（E は `run`、S は `source`）と値（`value`、`observed_counts`、`n_eval`）を別に持つ。
- `value` は `original_string`（正式な原表記）、`scale`（`percent`/`proportion`）、`exactness`（`exact_decimal`/`exact_ratio`/`rounded`）、丸めた値の `rounding`（`nearest_even`/`nearest_away`/`nearest_unspecified`/`truncate`/`unknown`）、`resolution_places`（**印刷された小数の桁数と等しいときだけ書ける**。それより細かい分解能は宣言できない。細かい値が要るときは正確な値か観測件数を登録する）、`display_places_max`（**すべての種類の値**に適用する表示の上限）。`fact_digest` は原表記・分解能・件数・識別をすべて含み、`verification` だけを含めない（74.84 と 74.840 は別のダイジェスト、値は同じ）。
- 主張の `numeric_bindings` は `{slot: "value", source: {element_id, fact_id, version, fact_digest}, scale_conversion, basis}`。`basis` は `value` か `observed_counts`。

### 13.4 数値の検査（`ref-numeric-11`）

- 厳密な有理数（比率の単位は割合）で、丸める前に比べる（V1 と V2）。表示は厳密な値から**一度だけ**偶数丸め。
- 丸めた報告値の許容区間（`Interval`）は丸め規則ごとに端点を決める: `nearest_even` は両端を、報告値の最後の桁が偶数のときだけ含む。`nearest_away` は下端を含み上端を含まない。`nearest_unspecified`（同点の規則が不明）は両端を含む（保守的で、同点では過剰に保留しうる）。`truncate` は `[v, v+step)`。`unknown`（丸め規則が不明）は `[v−step, v+step]`（半刻み幅を仮定しない）。桁を減らした表示は、`nearest_*` で区間の両端が同じ文字列になるときだけ機械確認、そうでなければ `numeric_display_ambiguous`。丸め方法が不明（`truncate`、`unknown`）な値の印刷どおりの引用は許し、新しく桁を減らす表示は保留。
- 表示桁が分解能より細かければ `numeric_precision_overstated`。分解能は印刷された桁で決まる（`0.7` は 1 桁、`0.70` は 2 桁）。0.7 の文字列だけで 70% を拒否するのではなく、`0.7`（印刷の 1 桁）を 70%（百分率の 0 桁 = 割合の 2 桁）と表示することを拒否する。正確な 7/10 や観測件数 70/100 は 70% でよい。
- 観測件数は、正確な件数の比を**その原典の丸め規則に一度だけ**通した結果が報告値と一致するときだけ整合する（7485/10000 は `nearest_even` で 74.8、74.9 とは不整合。7495/10000 は 75.0）。件数と `n_eval` の関係は指標ごとに違う: accuracy（standard）は分母 = `n_eval`、件数がないときも `n_eval` で整数の成功数が成り立つこと（正確な 74.84% は 100 件では成立しない）。precision と recall は分母（予測または実際の陽性数）が `n_eval` 以下（1〜`n_eval` のどの分母でもよく、報告値を与える p/q があるかは既約分母で厳密に決める。§13.18）。集約値・macro・weighted・f1 には件数を付けられない。
- 観測件数の束縛では、比率スロットが分子・分母とそのまま（約分しない）一致する。
- 文が描画できない（スロットが閉じた語彙の外）ときは、文脈・尺度・値の比較は**実施しない**（`checks` に未評価と理由を残し、不一致を作り出さない）。出所・版・事実の内部の整合は、描画の成否にかかわらず実施する。
- 束縛した事実の内容が束縛の後に変わったとき（`numeric_source_changed`）は、更新されていない束縛と現在の事実の値を比較しない。
- 結果の `claims.<id>.checks` に、検査ごとの `evaluated` または `not_evaluated: <理由>` を残す。

### 13.5 三つの集合（A、B、C）と観測の同一性

- **A**: 案件に登録された E・S の事実のうち、主張の核キー（対象、指標、データ、分割）が一致するすべて。**引用とは無関係**に作る（引用を外しても A から消えない）。**B**: 主張が束縛した事実。**C**: 主張の引用（`cites`）。B は C から到達できなければならない（`numeric_source_not_cited`）。
- **観測件数は観測の制約**: 事実の真の値は、観測件数があれば件数の比そのもの（点）、なければ報告値の `Interval`。同一観測の対の両立（COMPATIBLE か CONFLICT）はこの制約で判定する（印刷値の区間だけでは判定しない）。同じ観測の `n_eval` は、もう一方の記録の値が整数の成功数で成り立つことも要する。印刷値の忠実な引用は別の制約として維持する。
- 区間の順序は端点の包含まで含めて共通の関数で決める（`certainly_less`: すべての値が小さい、`certainly_at_most`: 接してよい）。`best_of_runs`、max、min、範囲の検査はこれだけを使い、`lo`/`hi` の単純な比較はしない。同じ値の最良が複数あるときは同点で、丸めで順位が決まらないときは hold。
- 分類（2 事実の対）: `SAME`（同一の記録）、`COMPATIBLE`（**同一観測と確認できる**対の互換表現。値が同じ表記違い、正確な値が丸めた値の `Interval` に入る、丸めた値の `Interval` が（端点の包含まで考えて）交わる）、`DISTINCT`（別の観測や条件。独立性そのものは未評価）、`CONFLICT`（同一観測の矛盾）、`UNKNOWN`（同一性を決められない）。同一観測を別の ID・別の要素として登録しても補強・実行数・k は増えない。
- 観測の同一性: E は `run_id`、`seed`、`protocol_id`、統計量の役割、集約、実行群。S は `study_id`、`source_version`、`locator`、統計量の役割。E の単一実行の関係は次の順に決める（A-141）: (1) 識別情報の全体が一致すれば `same`、(2) `protocol_id` が違えば `run_id` や種によらず `DISTINCT`、(3) 同じ `protocol_id` で `run_id` が違い、両方の種が既知で違えば `DISTINCT`、(4) それ以外は `UNKNOWN`（同じ `protocol_id` で `run_id` が同じ、または種が不明・同じ）。`run_id` の一致は別プロトコルの `DISTINCT` を妨げない。ここでの `DISTINCT` は登録上の別観測であり、統計的独立性、実験の実施、標本の独立性は保証しない。集約観測の識別（上の識別情報）と構成実行の所属条件（同じ群・プロトコル・測るもの・単回、§13.7）は別で、この関係は前者だけを決める。E と S は別の族で `DISTINCT`。
- 矛盾は、核キーごとの A の内部で、同じ指標（変種・集約・条件まで同じ）の事実の対を調べる。計算量は、指標ごとの群の大きさ m の二乗の和（全事実 400 件の上限で最大 16 万対）で、群が小さい入力では線形に近い。関連しない核キーの矛盾は、他の主張を止めない。
- `UNKNOWN` で**正確な値が異なる**とき（区間が重なっても）`numeric_competing_candidate`（hold）。区間の重なりは値の一致ではない。印刷値が等しいときも、観測ごとの実現可能集合（件数、整数格子、1〜`n_eval` の分母、同一観測の全記録）が一つの真の値になれると決められなければ（なれない、または未確定）`numeric_competing_candidate`（hold。同一観測とは断定せず統合もしない）。なれるときだけ理由を出さず、`claims.<id>.checks.notes` に `same_value_identity_unconfirmed` を記録する（独立した補強としては数えない。§13.18）。

### 13.6 信頼済み登録簿と訂正記録

- `trusted_evidence_register`（必須）: `{element_id, fact_id, version, fact_digest, identity_digest, value_digest, core}`（`value_digest` は値・観測件数・`n_eval` のダイジェスト。P1b-1 の初版から後で足したので、旧い登録簿の行は `legacy.migrate_v1_to_v2` の `supplied` で与える）。要素の版が登録簿の最新の行の版より古ければ `evidence_version_rollback`。同じ (要素, 事実, 版) の行は一つ。現在のすべての事実に、その版の行がなければ `evidence_register_entry_missing`。行は増える一方（単調）で、過去の行が残る。**登録簿が信頼済みで外部から与えられること、入力ごと過去に戻ることは保証対象外**（P1a と同じ）。
- 連続する行の間で、識別（測るもの、条件、観測の記録の全体）**または数値の内容（値、観測件数、`n_eval`）**が変わった、または事実が消えたとき、旧い行を対象とする `evidence_resolutions` の記録が必要（`evidence_change_unrecorded`）。数値以外の注記だけの変更は記録を要さない。記録は集合として全体を検査してから適用する: 同じ対象への複数の記録はすべて無効、同じ `resolution_id` は入力不正、訂正が何に対するものかを束縛する（現行の規則。経緯は §13.13〜§13.17）: 事実が同じ ID の後の版として続くときは、**その次の内容の節点**（同じ事実）を訂正先にしなければならず、飛ばすと無効。事実が続かないときは、**同じ識別（観測と測るもの）の別の事実**を訂正先にでき、その版は現在の版でなくてよい（経路をその後の訂正記録でたどる）。経路の終端は active・retired・unresolved で判定し、active だけが解消する。別 ID への訂正の経路は、途中でその事実の識別が変わっても、**到達した終端の識別が訂正された記録の識別と同じ**でなければ無効（別観測へのすり替え、A-124）。自分の以前の内容への訂正、循環（全員無効）、同じ節点への複数の記録は無効。登録簿の同じ (要素, 事実, 版) の行が複数あれば、そのキーの行はどれも信頼せず（`evidence_register_conflict`）、順序で結果は変わらない。無効な記録は適用されず、記録の順序で結果は変わらない。系譜の行は事実を一度だけ挙げ、登録簿と一致する。
- 記録は `{resolution_id, kind: retired|corrected|relevance_changed, reason（閉じた語彙）, target（要素・事実・版・ダイジェスト）, corrected_to（訂正先または null）, recorded_by, at}`。`retired` と `corrected` は対象の事実を A から除く（唯一の除去の経路）。不正な記録は適用されない。**ただし `retired` が別の実行を除いて競合・選択の件数・順位を変えることは許さない（A-146、§13.14）**: 廃止した記録が A から除かれるのは、(a) A に残る（廃止・訂正されていない）同じ核と測るものの記録と**同一観測（`same`）と証明され、かつ値・件数がその記録と両立する（`classify` が `SAME` か `COMPATIBLE`）**重複のとき（理由の語彙は問わない。記録者が著者かどうか、独立承認の有無は判断に使わない。同一観測でも値や件数が両立しない記録は重複ではなく、A に残って `numeric_fact_contradiction`）、または (b) 文献 S の記録が `withdrawn_by_source` で廃止され、その事実が現行の文献要素に残っているときだけ（第 10 回、A-156、§13.22: 事実が現行から消えた廃止の記録は、登録簿が種類を一方向のダイジェストにしか持たないので文献と確認できず、`numeric_selection_undisclosed` で保留する）。それ以外（別の実行、同一性が不明（UNKNOWN だけでは重複を確定しない）、互いに廃止した記録・循環・連鎖の末端に生きた記録がない場合、自己実験 E の `withdrawn_by_source`、`data_entry_error`・`protocol_change`・`relevance_changed` の申告だけ）は、記録を A に残したまま扱い（競合・選択の判定に加わる）、`duplicate_registration` で廃止した記録が残る全記録と別観測と証明されれば `evidence_resolution_invalid`（block）。束縛した事実そのものの廃止は従来どおり `numeric_source_retired`。第 11 回で、廃止の候補の検査を三点改めた（A-160 廃止した ID の再使用は履歴の節点の順序で判定し、現行の事実の有無に依らない。A-161 `n_eval` の比較は廃止した記録を含む他のすべての観測と統合した評価件数で行う。A-162 廃止の候補が丸めの境界を生む合計は除外しない。§13.23）。
- `evidence_set:<claim>` が登録簿の行と記録を含むので、記録を足しても旧承認は有効なままにならない（独立モードでは、その後の独立承認が必要）。

### 13.7 選択の開示

- `selection` は `none`、`only_result`、`best_of_runs`、`preselected_run`、`group_statistic`。`best_of_runs` と集約の `k` は 2 以上。実行数は `same` の同値類から下限 L と上限 U で数える（§13.14、§13.16。同じ観測を何回登録しても実行は増えず、同一性が不明な記録は統合の根拠にならない）。値の比較（違う値か、選択の開示が要るか、条件が違うか）は、比べる双方について**観測の全記録の統合結果**（`facts.feasible`）で行い、区間の包でなく一点・格子の公約数まで含めて決める（§13.17）。同じ指標に値の異なる別の観測があるのに `none` なら `numeric_selection_undisclosed`（hold）。別の観測の値が報告値と一組ずつは同じになれても、報告値と他のすべての観測が**一つの共通の真の値**を持てると示せなければ（なれない、または未確定）、同じ理由（hold）を出す（A-140。§13.19）。
- `only_result`（自己実験）: 群と同じ下限で、少なくとも 2 実行が証明されれば `numeric_selection_conflict`、決められなければ hold。文献の `only_result` と `preselected_run` は、原典がそう述べたことを確認する記録がないので hold（§13.17）。`best_of_runs`: 同じ実行群の重複しない実行を数え、`k` と食い違えば（多い: block、少ない: hold）、報告値が最大でなければ block、丸めで最大を決められなければ hold。実行群のない事実は hold。`preselected_run`: 選択規則の内容を機械確認しないので、必要な選択の停止を**解除しない**。本文は「著者が事前選択したと述べる」と書き、証明済みと読めない（自己記録の限界。外部の時刻証明は要求しない）。`group_statistic`: 自分の実験の集約値は、同じ群・同じプロトコル・集約を除く同じ指標の**単回実行**が登録されていなければならない（観測の同一性で数える）。`best_of_runs` と同じ構成員の選び方（別プロトコル・別群の実行は構成員でなく、黙って除外もしない）で、**構成員それぞれの数値の整合**（件数、`n_eval`、成功数）も検査する。同一観測の複数の記録は、記録の順序や ID に依存せず、共通部分（`Interval` の交わり）で値を決める。同一性が不明な記録は交わらず、別々の部分の外包で扱い、同一観測が証明されたものとしない。`k` に足りなければ hold、超えれば block。集約値は同じ集約観測の全記録と照合する（§13.16）。`max`/`min` は構成実行の最大・最小と照合し（正確な値が揃うときだけ機械確認、丸めで決まらなければ hold）。`mean`/`median` は構成実行の値がすべて一点なら厳密に再計算し、同じ評価件数 n の格子なら、観測の実現可能集合を分母 k·n、成功数の合計 S が各実行の最小の合計から最大の合計までのすべての整数となる格子として保ち、報告値の制約との共通部分にする（実行の候補の数によらず。A-138、A-139、§13.19）。判定は S/(k·n) による（§13.14）。それ以外（異なる n、未確定の値の中央値）は再計算せず hold。文献の集約値は登録された構成実行を持たないので検査せず、`checks` に未評価と書き、`required_check_unknown`（hold。同じ主張に別の内容の理由があっても残る。§13.18）を残す。自分の実験の集約値（mean・median）は、構成実行がちょうど `k` 個登録され再計算できるとき、再計算した値が観測の実現可能集合を狭め、後の競合・選択・条件・0 %／100 % の検査がそれを使う（§13.18）。文献の `group_id` は出典ローカルの名前で、別の study・版の記録は構成実行にならない（§13.17）。
- 文に出ない条件（データ版、設定、母集団、時点）が違う事実で値が異なるとき、文が `qualifiers` で区別していなければ `numeric_condition_unreviewed`（hold）。一般の文の解析は追加しない。文が示す条件（`qualifiers` で束縛先の値と同じに述べられた条件）で、記録が既知の別の値を持つなら（`unknown`・`not_applicable` は違いとしない）、その記録は別の示されない条件を理由に競合の対象にしない（A-159、§13.22）。ただし示す条件で別の記録が `unknown`・`not_applicable` のときは違いと認めず、示されない条件と同じく未確認として扱う（A-163、§13.23）。
- **廃止と選択（A-146）**: 選択の件数・順位・競合は、別の実行を廃止の記録だけで除いて数えない（除去できるのは、生きた記録と合わせた制約全体が成立し、その制約を狭めない同一観測の重複と、文献 S の撤回だけ。現行の事実にない廃止の記録は登録簿のダイジェストで本当の重複と確認できなければ保留。§13.6、§13.14、§13.21）。

### 13.8 検査の独立性と総合状態

- 検査ごとに前提条件を持つ。実行できる検査は常に実行する。描画が不正でも、出所（文献の確認記録、出所の種別と文の役割）、版、登録簿、競合、事実の内部の整合、本文範囲の構造は実行する。比較に必要な入力が使えない検査（描画できない文と事実の比較など）は実行せず、`claims.<id>.checks` に `not_evaluated: <理由>` を残す。不一致を作り出さない。
- 総合状態の優先順位: `blocked`（block の理由が一つでもある）＞ `draft_only`（hold の理由が一つ以上）＞ `ready`。理由の集合は、承認の理由の有無や他の理由で変わらない。

### 13.9 最終本文（`D.content.claim_spans`）

- 本文の構造は主張の件数に関わらず検査する。`claim_spans` が欠落・`null`・リストでない場合は、本文が空白だけでない、または主張があるとき `document_span_invalid`（空の本文や空白だけの本文は構造を要さない。下書きの注記は `note` など別のキーに置く）。`claim_spans` が空のリストで本文が空白でなければ `document_unclaimed_text`。本文が文字列でなければ `document_span_invalid`。
- `claim_spans` は `[{claim_id, start, end, text_digest}]`（Unicode のコードポイント位置、`text_digest = digest({"text": 範囲の本文})`）。評価器がすべての主張を独立に再描画（自由記述は C 要素の本文）し、範囲の本文が一致しなければ `document_claim_text_missing`。範囲外の空白以外の本文は `document_unclaimed_text`（hold）。範囲が壊れていれば `document_span_invalid` で、そのとき範囲外の本文は判定しない。
- 主張の文が決められない（描画できない）主張があっても、本文の構造（範囲、重複、ダイジェスト、範囲外の本文）は検査する。その主張の文と範囲の本文の比較だけを実施せず、`checks.document` にその主張を挙げて未評価と書く。
- 文書本文の文字列から数値を探さない。注記は `D.content.note` などの別のキーに置く（本文の変更は文書要素の変更で、承認を失効させる）。

### 13.10 テンプレートと自由記述

- `value_statement` は閉じた語句の表（`refeval/render.py`、`tests/test_render.py`）で、指標の変種（standard、balanced、binary、micro、macro、weighted、per_class）、クラス名、集約（single、mean、median、max、min）、実行回数 k、選択の開示、出所（自己実験、原典報告。原典からの再計算は語句だけあり、検査は `unsupported_numeric_rule`）、条件の限定句（データ版、設定、母集団、時点）を述べる。**強さ、優越性、因果、再現性は述べない**（試験で禁止語を検査）。
- 科学的な型の自由記述は `unsupported_free_text`（hold）。`procedural_report` だけの自由記述は `free_text_class`（commitment、pointer、reference_candidate）と、主張の承認の `judgment_for` に `rendering` と `free_text_class` が必要。承認があっても、自由記述が数値の機械確認済みの結果になることはない。

### 13.11 文献の事実と確認記録

- S の事実は `source`（`study_id`、`source_version`、`locator`、`statistic_role`、`source_kind`、`group_id`、`k`）と `source_check`（`check_state`: `not_checked`/`checked`、`check_element`、`checked_by`、`checked_version`）を持つ。`source_kind` は `primary_text`、`secondary_citation`、`author_summary`、`figure_reading`。E の事実には出所の確認がない（`not_evaluated`）。
- 文献の事実を束縛した主張は、`source_check` が `checked` で、`check_element`（T 要素、主張の引用から到達できる）の `content.check = {fact: {element_id, fact_id, fact_digest}, source: {study_id, source_version, locator}, checked_by, checked_at, outcome}`（`checked_at` は評価時点以前の整数。未来の確認は `numeric_source_record_mismatch`、欠落は閉じた形でないので `numeric_source_unverified`。確認の後に事実が変わると記録の `fact_digest` が合わなくなる） が事実の内容と出所に一致し、`outcome` が `agrees` のときだけ確認済み。独立案件では `checked_by` が著者でないこと。**評価器は原典を読まない**。記録の存在と整合だけを見る。記録の撤回・不一致は `numeric_source_unverified`（hold）、内容の食い違いは `numeric_source_record_mismatch`（block）。
- `literature_report` を含む主張（`descriptive_estimate` を含まないもの）は S の事実、`descriptive_estimate` を含む主張は E の事実に束縛する。合わなければ `numeric_source_mode_mismatch`。複数の型を持つ主張はどちらでもよい。`evidence_basis` も同じ（`own_experiment` は E、`literature` は S。`literature_report` と `own_experiment` の組は構造の矛盾として既に報告される）。
- 文の `source_role` は事実の種類に一致する: `own_experiment`=E、`original_report`=S の `primary_text`、`secondary_report`=`secondary_citation`、`author_summary`=`author_summary`、`figure_reading`=`figure_reading`。**孫引き・著者要約・図の読み取りに確認記録が付いても原典報告には昇格しない**。原典を報告するときは原典の事実（`primary_text`）を別に登録して束縛する。孫引きは `source.cited_primary`（`{element_id, fact_id, version, fact_digest}` または null）で原典を指せる。参照先は、現在の版とダイジェストに一致し、廃止・訂正されておらず、主張の引用から到達でき、同じ指標・変種・クラス・データ・分割・条件の `primary_text` の事実で、値が両立しなければならない（満たさなければ `numeric_source_record_mismatch`）。**孫引きが原典を指すことは、原典が確認済みであることを意味しない**: 主張は孫引きの報告のままで、原典の事実を束縛して初めて原典報告になる。`original_report` の本文は「as reported in the original study」、`secondary_report` は「as cited from a secondary source」、`author_summary` は「as summarized by the authors of a source」、`figure_reading` は「as read from a figure of a source」。`recomputed` は語句だけで検査は `unsupported_numeric_rule`。**文献の事実に対して `basis: observed_counts`（件数からの再計算値）で数を作ることも `unsupported_numeric_rule`**: 原典が印刷した値と、件数から計算した値は別の導出で、後者を原典の直接報告と書くことはできない。

### 13.12 旧形式からの移行と降格の防止

- `legacy.migrate_v1_to_v2(frozen_v1, supplied)` は **何も推定しない**。事実、`display_unit`、束縛、自由記述の分類、本文範囲、信頼済み登録簿、信頼済みの最低規則版は `supplied` から使うか、名前付きの欠落（`migration_gaps`）として返す。旧 `percent` の真偽値、`value` などの平坦なキー、旧承認・旧署名・旧影響判断・旧取り消しは**読まない・持ち越さない**（`dropped` に件数を残す）。結果は人が完成させる下書きで、評価器はそれだけで ready にしない。`comparison.basis` は自動推定しない（`ATTRIBUTE-MIGRATION.md`）。
- `spec_version` は 2 のまま据え置く。条件（すべて `tests/test_legacy_migration.py::Downgrade` で検査）: (1) v1 入力は常に blocked、(2) 承認が `rules:<案件>` を束縛していなければ有効でない、(3) 承認の規則版が `ref-rules-2` でなければ `approval_rules_version_changed`、(4) v2 入力で旧規則版は `rules_version_unsupported`、(5) `rules.trusted_min_rules_version` を下回れば `rules_version_below_trusted`（書式が違えば入力不正）、(6) 信頼済みの最低 `spec_version` の検査は変わらない、(7) 署名は `bound`（擬似 ID を含む）を覆い、ダイジェストは領域ごとに分離する（`claim:`、`numeric:`、`evidence_set:`、`rules:` は別のキーで包む）。旧承認・旧署名へのフォールバックはない。

### 13.13 第 3 回独立監査の変更（A-93〜A-99）

詳細と反例の前後は `P1B1-NUMERIC.md` §10。

- **A-93 真の値と同点**: `Fact.interval(n)` が真の値の制約。件数があれば件数の比（点）、なければ報告値の `Interval` を、記録の評価件数（件数の分母、なければ `n_eval`。accuracy の standard・単独のみ）で**整数の成功数に絞る**（`numeric.refine_successes`。両端の近傍 2 候補から算術で求め、列挙しない）。一意の成功数なら点。同点は両方の真の値が**同じ一点**のときだけ（印刷値が同じでも同点ではなく、順位を決められないので `numeric_selection_undisclosed`）。順位が決まらなければ hold。
- **A-94 同一性**: §13.14 の定義に従う。実行数は `same` だけで作る同値類で数え、`unknown` は何も結ばない。下限 L と上限 U で判定する（L > k は block、U < k は hold、L = U = k だけが件数の条件を満たす、それ以外は hold）。`only_result` は同一性が不明な他の記録があれば hold。同じプロトコルで `run_id` が同じで種が違う、同じプロトコルで種が同じ（または不明）で `run_id` が違う記録は `unknown`（別プロトコルなら `run_id` と種によらず `distinct`。A-141）。同じ観測の正当な重複登録（A-85）は 1 実行のまま。
- **A-95 評価件数**: 同一観測の記録は評価件数（件数の分母と `n_eval`）が一致しなければならない（accuracy の standard・単独のみ。他の観測、precision と recall の分母には課さない）。食い違えば `numeric_fact_contradiction`。
- **A-96 孫引きの原典**: `cited_primary` の参照先は単独で整合し（`numeric_fact_inconsistent`）、評価件数が一致し、集約なら k が一致する。k が同じでも `group_id` は出所ごとの局所名で同一群の証拠にならず hold（`numeric_source_unverified`）。引用と原典が同じ study・版・locator（自己参照）も hold。原典自身の確認記録は要求しない（主張は孫引きの報告のまま）。
- **A-97 訂正の連鎖**: 訂正記録は**内容の節点**（要素、事実、識別、値、核）を対象とし、注記だけの版は同じ節点。事実が続くなら訂正先はその次の節点で、飛ばすと無効。事実が続かないなら同じ識別の別の事実（現在の版でなくてよい: §13.16）。連鎖の終点は現在で廃止されていない事実、循環は全員無効、同じ節点への複数の記録は全部無効。廃止は注記だけの版を通しても続く（`numeric_source_retired`）。廃止した ID を別の内容で使うと `evidence_resolution_invalid`。記録の順序で結果は変わらない。
- **A-98 承認と記録の時刻**: `approval_predates_record`（§9）。確認記録と訂正記録の時刻の最大が承認の `granted_at` を超えると hold。同時刻の扱いは §13.14。範囲は主張の承認ならその主張、文書の承認ならすべて。旧承認と新承認が併存するとき、旧承認だけが保留になる。
- **A-99 版の役割**: `refeval-input/3`、結果 `refeval-result/3`、`ref-numeric-2`、評価器 `p1b-1.3`。`spec_version` は 2、規則版は `ref-rules-2` のまま。`refeval-input/2` は**識別するだけで評価しない**（`input_schema_superseded`、`checks.format` は `superseded:refeval-input/2`）。`legacy.migrate_v2_to_v3(frozen, supplied)` は `supplied["origin_commit"]`（`c8bd0da` が現在の形、`5a23fb0`、`110b371` は旧い形）を要し、無い・未知の起源は移行しない（推定しない）。旧承認・旧署名・影響判断・取り消しは持ち越さず `dropped` に件数を残す。旧い形は登録簿、`cited_primary` の版とダイジェスト、`checked_at` の欠落を `migration_gaps` に挙げる。

### 13.14 第 3 回監査の補足指示（DOTS、A-101〜A-106）

**実行と観測の同一性（A-94 補強）**

- 区別する概念: 事実の記録 ID（`element_id`/`fact_id`。同一性ではない）、実行の同一性（E は `run_id`、`seed`、`protocol_id`、統計量の役割、集約、実行群）、観測の同一性（一つの実行の一つの測定 = 実行の同一性と測るもの）、報告された数値（観測の同一性に関係しない。同じ値を報告した別実行は同一実行にならない）。同じ実行の別の指標は別の測るもので、実行群の構成員に入らず実行数を増やさない（構成員は同じ測るものの単回実行だけ）。別実行であることから統計的独立性は推定しない（未評価）。
- 関係: `same`（観測の記録全体が等しい）は同値関係で、推移的に閉じる。`distinct`（別プロトコル（`run_id`・種によらない）、または同じプロトコルで `run_id` が違い両方の種が既知で違う。文献は別の `study_id`。A-141）は対称だが推移させない。`unknown` は推移させず統合の根拠にしない。`same` の閉包の中に `distinct` があれば `run_identity_contradiction`（block）。現在の規則では `same` は記録全体の等しさ（`protocol_id` と `run_id` を含む）で `distinct` は `protocol_id` か `run_id` の違いを要するので、入力からは作れない（関数の単位で試験: `tests/test_identity_oracle.py`）。同じプロトコルで `run_id` が同じで種が違う、同じプロトコルで種が同じ（または不明）で `run_id` が違う記録は `unknown`（別プロトコルなら `run_id` と種によらず `distinct`。A-141）（一律に同一とも矛盾ともしない）。識別の三段階（A-141）: (1) 識別情報の全体が一致すれば `same`、(2) `protocol_id` が違えば、`run_id` と種によらず `distinct`、(3) 同じ `protocol_id` で `run_id` が違い、両方の種が既知で違えば `distinct`、それ以外は `unknown`。`distinct` は登録上の別の観測を意味し、統計的独立性、実験の実施、標本の独立性の保証ではない。
- 実行数: 構成員の資格（同じ群・プロトコル・測るもの・単回）と同一性を分ける。L = 互いに `distinct` と確認できる同値類の最大数。プロトコルが違う類はすべて互いに distinct なので、全体の L はプロトコルごとの L の**和**（厳密。一般グラフの近似は使わない。A-141）。同じプロトコルの自己実験では、互いに distinct な類の集合は「種が既知で `run_id` も種も互いに違う類」の集合と一致するので、`run_id`×種の二部グラフ（類が辺）の**最大マッチング**の大きさが L（厳密）。文献では異なる `study_id` の数。U = 同値類の数（登録された実行の上限）。L > k は block、U < k は hold、L = U = k だけが件数の必要条件を満たす、それ以外は hold。値・集約・丸め・順位は別に検査する。非空の集合では L は 1 以上（種が不明な類も一つの実行: A-117、§13.16）。L が最小の実行数に等しい根拠は §13.16（König の定理。distinct のグラフは完全グラフではない: 第 3 回の記述を訂正）。`tests/test_identity_oracle.py` が 5 記録までの全集合分割で L と U そのものも照合する。貪欲彩色の色数は使わない。自己実験の L は類の数によらず、プロトコルで分けて最大マッチングの和で求める（24 類の上限に依存しない）。保証範囲: 厳密なのは実際の規則（上の関係）の下だけで、注入した一般の関係（試験用）は 24 類まで厳密な最大クリーク、それ以上は全始点の貪欲クリーク（妥当な下限、厳密ではない）。
- 既知の矛盾の保存: 事実を加えても L は下がらない（互いに distinct な集合は加えた後も互いに distinct）。確定した超過（block）は事実の追加で弱まらない（`tests/test_identity_oracle.py` で検査）。
- **網羅性（採用方針: 登録済みの対象群に限定）**: 評価器は、登録された実行が実際の全実行であることを確認できない（著者の未申告の実行を機械は検出できない）。網羅性を構造化した入力（版付きの対象群、参加・除外条件、網羅性の根拠）は今回入れない。理由: 根拠の真正性を入力だけで確認できず、`complete=True` のような申告を信用すると未確認の事項を確認済みに昇格させるため。そのため `the only run`、`best of k runs`、`over k runs` の ready は**登録された対象群（同じ群・プロトコル・測るもの）について**件数・値・順位が整合することだけを意味し、未登録の実行が無いことは保証しない。U < k は網羅性が確定しないので block でなく hold（既存の構成員不足の保留と同じ）。主張自身の引用だけで対象群を閉じることはしない（A は引用と無関係に作る）。英文テンプレートの語句は変えていない（全対照の文面が変わり、旧入力との対応が崩れるため）。語句を「registered runs」に限定するかは後続工程の判断として残す。
- 数値区間の交差は `same` の類の中だけで行い、`unknown` の外包で集約や最大値を正当化しない。

**訂正の経路（A-97 補強）**

- 関係の区別: CONTINUE（同じ事実の次の版で、識別と数値の内容が同じ = 同じ節点。注記だけの版）、CORRECT（`corrected` の記録）、RETIRE（`retired` の記録。後継なし）。内容のダイジェストの一致だけでは継続を推定しない: 節点は**同じ事実の連続する版**のうち内容が同じものの区間で、後で前と同じ内容に戻った版（X→Y→X）は**別の節点**。
- 経路は登録簿の版の順、直前の行、記録の対象と訂正先で作る。事実が続くなら訂正先はその次の節点（飛ばすと `evidence_resolution_invalid`）。事実が続かないなら同じ識別（観測と測るもの）の別の事実で、その版は現在の版でなくてよい（§13.16 A-116）。経路の終端の識別も同じでなければならない（§13.17 A-124）（別観測への置き換えで元の観測を消さない）。異なる元の記録から同じ訂正先への合流は許す。循環・分岐（同じ節点への複数の記録）・存在しない参照先・重複 ID は無効。
- 終端: active（現在の事実で廃止されていない）、retired（廃止の記録で終わる）、unresolved（現在でも記録済みでもない内容: 記録なく変わった・消えた）、invalid（上の無効な経路。適用しない）。active だけが訂正の対象を解消する。retired・unresolved では旧記録を真として復活させない（A から除いたまま）が、`evidence_correction_unresolved`（hold）を残す。旧記録そのものの撤回は `retired` の記録で、これとは別。注記だけの更新を経ても廃止は失われない（同じ節点）。
- X で承認し、Y へ訂正し、X に戻した場合、旧承認は復活しない（登録簿の行と記録が `evidence_set` に入り、事実の版が変わるので束縛が合わない。記録済みの失効も最終）。
- 有限状態の網羅的な探索は後続工程。今回の不変条件: 記録の順序で結果が変わらない、注記の数で正当な履歴が壊れない、飛ばしは順序によらず拒否、循環の全員が無効（`tests/test_audit3.py`、`tests/repro_audit4.py`）。

**承認の時点（A-98 補強）**

- 承認の範囲（主張の承認はその主張、文書の承認はすべての主張）の確認記録と訂正記録について: (1) 記録の時刻が承認より後なら `approval_predates_record`（承認はその記録を見ていない）、(2) 同時刻なら、承認がその記録を持つ項目（確認の T 要素、訂正記録の `evidence_set:<主張>`）を**現在のダイジェストで束縛している**ときだけ順序を確認済みとし、そうでなければ `approval_record_order_unknown`（hold）。配列の順や ID の辞書順は使わない。(3) 承認が覆う版と内容、承認の後の実質的な変更・失効、現在の依存条件は従来の束縛（§6）で検査する。現在の入力形式では、承認の効力がある（束縛が有効）とき同時刻の記録は必ず束縛に含まれるので、順序不明は評価の経路では起きない（関数の単位で試験）。
- 承認 500、必須の確認 999、評価 1000 は旧承認で ready にならない。承認 500、矛盾を解消する廃止 900 も同じ。矛盾が解消し履歴が正常なら再承認待ちの draft_only、履歴の構造矛盾は blocked。無関係な後の変更（別の核キーの証拠の追加、無関係な事実の廃止）は承認を失効させない（正常対照）。
- 署名の真正性、現版への適用性、承認の効力、提出可否の 4 状態は分離したまま。外部の時刻証明、履歴の永続化、履歴全体の真正性は対象外で、入力だけで確認できない事項を確認済みにしない。

**同一観測の制約の統合（A-101、A-102）**

- `facts.feasible(records)` が同一観測と確定した記録のすべてを同時に満たす値を求める: (1) 測るもの（指標、変種、集約、観測単位）は呼び出し側が揃える、(2) percent と proportion を厳密な有理数（割合）に正規化、(3) 正確な値・印刷値（丸め規則ごとの端点）・観測件数の連続制約をすべて交差、(4) 評価件数を統合: accuracy（standard、単独）は件数の分母とすべての `n_eval` が一つの数、precision と recall（binary、per_class）は件数の分母が一つ、`n_eval` が一つ、分母は正で `n_eval` 以下、分子は分母以下（`n_eval` 自体を分母にしない）、(5) 確定した分母で整数の成功数（下限・上限を算術で求め列挙しない）。空なら `numeric_fact_contradiction`（block）。結果（可能な値の包と、成功数の範囲）をその後の順位・集約・比較に渡す。
- 成功数が一意なら値はその有理数に絞れるが、原典がその精度で報告したことにはならない（表示の精度の検査は別に維持）。
- 整数格子の上下限だけで足りる判定: 順位（包の端点は実際に成り立つ値なので、全組合せの大小は端点で決まる）、成立の有無。格子の離散性を保たなければならない判定: 平均の成功数の和（A-104）、同点（一点同士の一致）。
- ペアごとの診断は残し、類全体の同時成立を別の必須検査にした（`core_findings`）。観測単位が比べられないときは推測で一致させない（同一性が `same` でなければ統合しない）。
- `zero_division`（分母 0 の precision・recall）は未対応: 分母は正でなければならず、0 の分母は不整合として扱う。

**順位と同点（A-103）**

- 区別: 印刷上の同値（同点ではない）、最高の報告値、最高の実測値、単独最高の実測値、厳密な同点（両方の真の値が同じ一点）、統計的優越（未対応。テンプレートもない）。`best_of_runs` は同率首位を許す最大値の主張で、単独首位を意味しない。対応しない意味は既存テンプレートの ready に入れない。
- 判定は可能な値の全組合せ: 全組合せで成り立てば数値条件を満たす、全組合せで成り立たなければ block、混在すれば draft_only。同じ印刷値・同じ桁・同じ `value_key` だけで同点としない。共通の値が存在する（gcd による共通格子）だけでは同点は確定しない（一点同士の一致だけ）。
- 同じデータ・分割・版を主張する実行群の評価件数が違えば `numeric_sample_size_differs`（hold、標本の違いの説明が要る）。順位の判定とは別の理由で、順位の矛盾（block）は消さない。

**平均と中央値（A-104）**

- 構成実行がすべて一点なら厳密な有理数で再計算する（平均は単純算術平均、中央値は中央の値、偶数個なら中央二つの平均）。報告値の区間に入らなければ `numeric_selection_conflict`。
- 一点でなくても、全実行が同じ評価件数 n で成功数が連続範囲なら、平均は S/(k·n)（S は成功数の和の下限から上限までの整数）。どの S も報告値に合わなければ block、すべての S が合えば確認、混在すれば hold。単一実行の 1/n 格子を平均に使わない。
- それ以外（異なる n、未確定の値の中央値、格子のない実行）は再計算せず hold（P1b-2）。構成員の同一性が不明・不足のときも確認済みにしない。

**丸めの端点と計算経路（A-105）**

- 丸め規則が確定している値（`nearest_even`、`nearest_away`、`truncate`）は規則どおりの端点の包含を維持する（全閉区間にはしない）。23/160 = 14.375% は 10 進の `nearest_even` で 14.38%、`14.37`・`n_eval=160` は不整合（block）。
- 計算経路・丸めの実装が不明な外部報告は `nearest_unspecified`（両端を含む）で表す。成立する真の値が区間の端点だけのとき `numeric_rounding_boundary`（hold）。0%、100%、正確な値は端点の扱いで保留にしない（範囲の切り詰めは端点ではない、正確な値は区間でない）。制限: 「規則は分かるが実装（浮動小数点など）が不明」を別に宣言する入力はなく、その場合は `nearest_unspecified` を使う。

**孫引きの精度と原典の不整合（A-106）**

- `cited_primary` で結んだ孫引きと原典は、一つの測定として `facts.feasible` で同時に成立しなければならない（不成立は `numeric_source_record_mismatch`）。原典の内部の整合（不整合なら block を維持）、測るもの・条件、評価件数、集約と k、版・訂正・廃止・確認記録は従来どおり。
- 孫引きの解像度（割合の尺度に直した 1 桁の幅。正確な値は無限に細かい）が原典より細かければ `numeric_source_unverified`（hold）: 原典にない桁は原典から導けない。逆（原典 74.84、孫引き 74.8）は正常。
- 原典の不整合を指摘する帰属専用の主張は実装しない（不整合の明示と数量的利用の禁止を構造で保証できないため）。`original_report`・`secondary_report` の指定で数値矛盾は免除されない。文献の件数からの再計算を原典報告に昇格させない（A-86）。

**対象外（記録のみ）**: precision・recall・accuracy・F1 の連立整数制約、多クラスの指標間の恒等式、異なるモデル間の recall の分母の同一性、macro と balanced accuracy の完全な格子判定、一般の加重平均と未確定値を含む中央値の完全解、統計的有意差・優越性・信頼区間、図の読み取り誤差、原典不整合専用のテンプレート、訂正履歴と承認時刻の有限状態探索、製品接続、実署名、正式 7 属性、R1〜R14。

**A-146 廃止による競合実行の除外（第 8 回、工程 1）**

- 保証する範囲: 廃止の記録が A から除いてよいのは、同一観測の重複（run_id・seed・protocol・条件が同じで `same`、かつ生きた同一観測の記録と合わせた制約全体が成立し、その制約を狭めない。A-151、A-152、§13.21）と、現行の文献要素に残る文献 S の撤回だけ（第 10 回、A-156）。同一観測でも値や件数が両立しない記録は、廃止の理由によらず A に残り、`numeric_fact_contradiction`（block）として報告される。別の実行の廃止は理由・記録者・独立承認によらず除去に使えず、選択の件数（`only_result`、`best_of_runs` の `k`、`group_statistic` の `k`）と順位、競合の有無は、廃止がないときと同じに判定される（`none`・`preselected_run` も同じ）。
- 保証しない範囲: 廃止された全データの現在の真実性、同一性が不明な記録が本当の重複かどうかの復元。これらは確認できないものとして記録を残し、競合・未開示（hold または block）として現れる。
- `evaluate` の内部では `check_registry` が (除去する集合 `excluded`、廃止された全集合 `retired`、現行の事実にない廃止の未確認の一覧 `unverified`) を返し、`check_competition` は除去する集合だけを A から除き、束縛した事実が廃止された集合にあれば `numeric_source_retired`。根拠・引用先として使える原典の集合（`ctx.retired` を除いたもの。A-153）と、競合の検査のために A に残す集合（`excluded` を除いたもの）は別で、取り違えない（第 9 回、§13.21）。理由コードの追加はない（`evidence_resolution_invalid` を使う）。

**A-142 束縛先以外の観測どうしの競合（第 8 回、工程 2）**

- 競合の検査は束縛した観測を中心にするが、束縛した観測と同一性が不明（`unknown`）な記録は統合の根拠にならない一方で、他の二つの観測（互いに `distinct` と証明され、真の値が一つになれると示せないもの）の確定した競合を消さない。束縛した観測と `unknown` な記録が、そのような競合を持つ別の記録と組になっていれば、選択なし・`preselected_run`・`group_statistic`・文献の `only_result`/`preselected_run`・`best_of_runs`（群の外の記録だけ。群の中の実行は開示された選択）で保留（`numeric_selection_undisclosed` または `numeric_competing_candidate`）。競合の組は集合 A ごとに一度だけ計算し、主張で共有する（`evidence.conflict_edges`、`evidence.entangled`）。`only_result` は実行数の下限 L が既に 2 以上を示す。
- 保証する範囲: 対の競合（二つの `distinct` な観測の値が一つになれると示せない）。三つ以上が一組ずつは同じになれるが共通の値がない場合は、`distinct` なものについてのみ A-140 の全体検査が扱い、`unknown` を含む集合の全体検査までは広げない。

**A-145 条件をまたぐ競合（第 8 回、工程 2）**

- 本文に示されない条件が違う記録（`numeric_condition_unreviewed`）は、束縛した記録との一組ずつの比較だけでなく、選択が共通の値を要求する観測の集合（束縛した観測と、`distinct` な他の観測。`best_of_runs` では群の外のもの）が一つの共通の真の値を持てるときに、その集合と条件の違う記録が一つの共通の値を持てなければ（なれない、または未確定）保留にする（`evidence.joint_with`）。粗い丸めの束縛値が、他の観測と食い違う条件違いの値を免除しない。集合自体に共通の値がないとき（A-140）は別の理由で既に保留になるので重ねない。本文が条件を明示していれば（`qualifiers`）従来どおり。ただし文が示す条件で束縛先と明らかに違う値を持つ記録は、示されない別の条件の差を理由にこの集合へ入れない（第 10 回、A-159）。

**A-143 採用しなかった集約観測の算術的矛盾（第 8 回、工程 3）**

- 関連集合 A の中にある自分の実験の集約観測（`mean`・`median`・`max`・`min`）は、束縛していなくても、構成実行がすべて登録済み（その群のちょうど k 個の別の実行、`run_count` が ok）で値が確定しており（平均は同じ項目数の格子も含む）、再計算でどの値の組合せも報告値にならないと証明できるとき、`numeric_selection_conflict` で停止する（`evidence.related_aggregates`、`aggregate_state`）。`group_statistic` で束縛した観測自身は従来の検査が同じ理由を出す。
- 保証しない範囲: 構成実行の不足、確定していない値の最大・最小、確定しない中央値、未対応の集約は算術的矛盾にしない（未判定のまま、他の検査に任せる）。集約を直接束縛するときの `max`/`min` の厳密性要件は従来どおり。再計算は核キーごとに一度で、主張で共有する。

**A-144 別群の最大・最小の厳密値（第 8 回、工程 3）**

- 構成実行がすべて登録済みで一つの数に確定する `max`・`min` は、集約観測の真の値をその厳密な極値に狭める（`aggregate_feasible`。平均・中央値の A-135 と同じ）。報告値（丸めた 50 %）が算術的に成立するならブロックせず、束縛した観測の厳密値と一つになれなければ `numeric_competing_candidate` で保留にする。一つになれる場合（max が 49.9・50.0、min が 50.0・50.1）は ready を保つ。未確定の最大・最小の一般解までは広げない。

**A-147 役割と選択方法が合わない組合せ（第 8 回、工程 4）**

- 束縛した事実の役割と選択方法が合わないとき（`best_of_runs` で束縛した事実が集約、`group_statistic` で束縛した事実が単回実行または k のない記録）、選択の検査は実行できない。文と事実の集約の不一致は `numeric_context_mismatch`（block）で既に報告される。選択の検査は `not_evaluated: <理由>` と記録し（`required_check_unknown` が検査名を示す）、同じ主張の他の検査（出所、版、値、競合、条件）の結果と理由は保つ。`evaluator_error` にしない。広い例外処理で合格にすることはなく、未知の内部障害は従来どおり `evaluator_error`（block）。

**A-148 矛盾した観測の記録順（第 8 回、工程 4）**

- 内部で矛盾した観測（同一観測の記録の値が両立しない類）は、順位に使える値を持たない（`evidence.component_interval` は (None, None)）。先頭の記録を代理にしない。`best_of_runs` は、矛盾した実行を含む順位を `numeric_selection_undisclosed`（順位は評価しない。矛盾は `numeric_fact_contradiction` で別に報告される）とし、`group_statistic` は構成実行に矛盾があれば統計と構成実行の比較を同じ理由で評価しない（一つの記録だけで内部矛盾する実行はその記録の値を使う。集約自身の矛盾は束縛した記録の値で比べる従来どおり）。理由の集合・詳細・構造化診断は、要素内の事実の順序、要素への分割、ID だけの変更、同一観測の別の記録への束縛で変わらない（ID を ID 順に固定して症状を隠すのではない）。参照先の一覧は整列して出す。

**A-149 文献の確認状態（第 8 回、工程 4）**

- §9 の `numeric_source_unverified` の記述を実際の規則に合わせた。確認記録の有無（`source_check`）は `source_kind` を問わず全ての文献の事実に要求する。`agrees` の記録があれば `secondary_citation`・`author_summary`・`figure_reading` は自分の役割（`secondary_report`・`author_summary`・`figure_reading`）で ready になり、原典の報告（`original_report`）には昇格しない（`numeric_source_mode_mismatch`）。使われていない定数 `facts.UNVERIFIED_KINDS` は削除した（判定には使われていなかった）。

### 13.15 ready の意味、検査の状態、入力境界、試験の分類（A-107〜A-110）

- **ready の意味**: この評価器版が扱う範囲で、与えられた入力のスナップショット、規則版、明示した前提の下で、必要な機械検査と記録上の承認条件が成立し、停止理由が残っていない。科学的真理、実験の実施、全結果の登録、原典の内容、人物の本人性、統計的独立性、外部時刻、暗号署名、最終ファイルとのバイト一致、製品での提出許可、再現性は含まない。参照評価器の判定は製品の提出ゲートではない。3 状態の名前は変えない。
- **結果の欄（`refeval-result/3`）**: `evaluation_scope`（`evaluator_version`、`input_schema`、`result_schema`、`rules_version`、`numeric_rules_version`、`ready_means`、`product_gate`、`assumptions`、`guarantees`、`out_of_scope`）は評価器の定数（`vocab.EVALUATION_SCOPE`）で、入力から緩めも狭めもできない（入力の閉じた形に同名の欄はなく、置けば入力不正）。`not_evaluated` は従来の固定一覧（互換のため残す）。`claims.<id>.checks` は検査を実行したかどうかの記録、`claims.<id>.check_status` は各検査の `pass`・`fail`・`unknown`・`not_applicable`（`vocab.CHECK_REASONS` の理由で決める: block の理由は fail、hold の理由は unknown、実行できなかった検査は unknown、適用されない検査は not_applicable）。
- **判定規則**: 必須検査の fail は重大度に従って止める。unknown は ready にしない（他の停止理由がなければ `required_check_unknown`）。not_applicable だけでは止めない。out_of_scope は合格と扱わない。入力から対象外を宣言して検査を回避する道はない。承認・署名・`no_impact` は `check_status` を変えない。
- **入力境界の契約**: `evaluate(frozen)` は Python の値を受け取る。信頼できる境界が、重複キーを拒否し、NaN・無限大などの非有限数と JSON にない値を拒否し、UTF-8 の文字列を渡し、`refeval.canon` の正準 JSON（キーの整列、区切り、`ensure_ascii` の規約）を評価器・表示・署名で同じに使うことを前提とする。変換済みの辞書から重複キーは復元できない。評価器は非有限数・浮動小数を入力不正とする。`reference/` に生 JSON を受け取る公開 API はない。
- **信頼境界の 8 事例**（自己申告の実験、登録前の除外、同じ `protocol_id` での前処理の変更、test への訓練データの混入、未確認の `primary_text`、別 ID の同一人物、評価後の別ファイルの提出、生 JSON の重複キー）は入力から区別できず、保証範囲に含まない。拒否条件は足さない（表は `P1B1-NUMERIC.md` §10.6）。
- **正式な訂正の信頼境界（第 10 回の裁定）**: 別の実行の 90% の事実を、同じ観測の 74.84% の記録へ `corrected` の記録（正式な訂正）で訂正すると、選択の開示が `none` なら ready、`only_result` なら blocked になる。`split` を test から dev へ訂正すると `only_result` も ready になる。著者が訂正を記録しても、`self_confirmed` と `independent` の両モードで同じに再現する。訂正の記録の内容が本当かどうかは入力から確認できず、評価器は訂正の記録を信頼する。これは現行仕様の信頼境界であり、保証範囲に含まない。第 10 回は訂正の制度そのものを再設計しない（重複の廃止による除外や、廃止の再利用とは別の経路）。
- **試験の分類**: 手書きの期待の回帰試験、凍結回帰試験（退行の検出で、旧い判定の正しさは示さない）、変異試験、独立の意味論照合（`tests/test_numeric_oracle.py`、`tests/test_identity_oracle.py`。評価器の丸め・成功数・同一性の関数を使わない）を分ける。共有する関数と前提は `P1B1-NUMERIC.md` §10.7。

### 13.16 第 4 回独立監査の変更（A-111〜A-119）

**同一観測の全記録（共通の方針）**: 同一観測と確認できた記録の集合（`same` の類）について、報告値と丸め、正確な値、観測件数、`n_eval`、指標の分母、集約、k、成立しうる値、境界依存、内部矛盾を一つの `facts.feasible` で評価し、順位、選択、集約、引用の照合が同じ結果を使う。記録ごとの引用の精度・出所・表示の精度は統合で昇格させない（A-106 の検査は束縛した記録と名指しの原典の記録で行う）。承認、署名、`no_impact`、引用、束縛先、記録の順序、記録の分割で数値の停止理由は消えない（`tests/test_audit4.py`、`tests.test_p1b1_invariants`）。

- **A-111 関連記録の内部整合**: `feasible` は観測件数の一点と報告値の丸め区間を**両方**保つ（件数が報告値を置き換えない）。関連集合 A（主張の核キーが同じ事実。廃止・訂正された記録は除く）の**すべての記録**を束縛・引用の有無によらず `fact_consistency` で検査する（`numeric_fact_inconsistent`、詳細は「related」）。A は核キーで決まり、他の核キーの事実には広げない。
- **A-112 集約の観測**: 集約の統計量は、束縛した記録だけでなく、同じ集約観測（同じ群・役割・プロトコル・集約の `same`）の全記録を同時に満たす値と照合する（mean、median、max、min）。集約記録の同一性と構成実行の同一性は別（構成員は `members_of`）。別の群・別の集約は統合しない。
- **A-113 引用した原典の全記録**: 名指しの原典の記録と `same` の記録すべて、孫引き側の `same` の記録すべてを一つの測定として `feasible` で照合する（件数、分母、丸め、値、k、集約。不成立は `numeric_source_record_mismatch`）。評価件数の比較もこの統合で行う。同じ原典の別の記録へ参照を切り替えても結果は同じ。同一性が未確認の記録は統合しない。
- **A-114 丸め境界**: 成立しうる値が高々二つに決まり、そのどれもが丸め実装の不明な（`nearest_unspecified`）いずれかの記録の区間の端点なら `numeric_rounding_boundary`（hold）。値の決まり方（`n_eval`、同じ記録の件数、別記録の正確な値、再計算した集約）によらない。件数を知ることと外部の丸め方を知ることは別で、件数があっても報告値の丸め制約は残す。0 %、100 %、正確な値、端点でない値は保留しない。明示した丸め規則（`nearest_even` など）の動作は変えない。
- **A-115 評価件数と指標の分母**: `feasible` は指標の分母（`den`）と評価件数（`items`）を分ける。accuracy では件数の分母は評価件数でもある。precision・recall では評価件数は `n_eval` だけで、分母から推定しない。欠落は補完しない。`numeric_sample_size_differs` は `items` で比べる。モデル横断の recall の実陽性数の制約は後続。
- **A-116 別 ID への訂正の続き**: 事実が続かないとき、別の事実への訂正は、その事実の**現在の版でなくてよい**（同じ識別であることは維持）。経路を後の訂正記録でたどり、終端（active、retired、unresolved）で判定する。自分の以前の内容への訂正は無効。中間の訂正の欠落、循環、飛び越し、終端の廃止、複数の訂正の扱いは変えない。
- **A-117 実行数の下限**: 非空の集合の下限 L は 1 以上（種が不明な類も一つの実行）。`only_result` も群と同じ下限を使う。範囲は A のうち束縛した事実と同じ族・同じ測るもの（集約を含む）の記録すべて。L > 1 は `numeric_selection_conflict`、上限 U > 1 で L = 1 なら hold。
  - L が最小の実行数に等しい根拠（同じプロトコルの自己実験、現在の識別規則。複数のプロトコルでは、別プロトコルの類は一つの実行にまとめられないので、最小の実行数も互いに distinct な類の最大数もプロトコルごとの値の和で、両者は等しいまま。A-141）: 種が既知の類は二部グラフ B（`run_id`×種）の辺で、二つの類が distinct でないのは `run_id` か種を共有するとき、つまり B の線グラフ L(B) で隣接するとき。一つの実行にまとめられる類の集合は互いに distinct でない集合、つまり L(B) のクリーク（B に三角形はないので同じ頂点を持つ辺の集合）で、種が不明な類はどのまとまりにも入れる。よって最小の実行数は B の辺を覆う最小の星の数 = 最小頂点被覆の大きさ、互いに distinct な類の最大数は B の最大マッチングの大きさで、König の定理により両者は等しい。種の既知の類がなければ（非空なら）最小は 1。distinct のグラフは一般に完全グラフではない（unknown の対がある）。L(B) は perfect graph で、その補グラフ（distinct のグラフ）も perfect なのでクリーク数と彩色数が一致する、と言い換えられる。
- **A-118 検査の状態**: `check_status` は実際の記録から決める。主張ごとの検査は `claims.<id>.checks`、案件全体の検査（register、document）は結果の `checks`（`register` を追加）。記録のない検査、実行できなかった検査は unknown（pass にしない）。その検査の block の理由（構造矛盾。`document_reference_invalid` を document に含めた）は fail。本文の比較が実施できなかった主張の document は unknown。
- **A-119 登録済みの実行**: 自己実験の文は「the only registered run」「best of k registered runs in the specified group」「mean (median、maximum、minimum) over k registered runs in the specified group」。文献の値は「... runs reported by the source」（登録された実行ではない）。外部の網羅性の証明はなく、ready は登録済みの対象群についてだけ。旧い文の入力は `render_mismatch` で ready にならず、規則版（`p1b-1.4`、`ref-numeric-3`）が `rules:` 擬似項目に入るので旧承認も引き継がれない（`tests/legacy3/`）。同じ集約観測で k が食い違う記録は `numeric_fact_contradiction`（`feasible` の (1)）。

### 13.17 第 5 回独立監査の変更（A-120〜A-130）

**三つの層**: (1) 個別の記録（原表記、印刷の精度、出所、引用、確認記録、表示の許容範囲）、(2) 同一観測の統合結果（`facts.feasible`: 同時に成立する真の値、整数格子、件数、境界依存、矛盾）、(3) 主張の評価（選択の開示、比較、順位、集約、引用、文に出ない条件）。(3) の真の値の判断はすべて (2) を使い、束縛した記録に戻らない。(1) の精度と出所は (2) から昇格させない（A-106、A-123）。

- **A-120 文献の実行群**: 文献の `group_id` は出典（`study_id` と `source_version`）ローカルの名前で、別の study・版の記録は構成実行にならない（`same_source`）。文献の `only_result`・`preselected_run` は、原典が唯一の実行・事前選択を述べたことを確認する記録がないので hold（`numeric_selection_undisclosed`）。別の論文は引用元の実行数を証明も反証もせず、値が違えば `numeric_competing_candidate`（hold）として残す。値だけの引用（selection なし）は正常のまま。
- **A-121 比較の双方を観測として**: `observation_values` が A の各事実にその観測の `feasible` を与え、違う値か（`_differs`）を `facts.can_be_equal` で決める。一点と格子は一点が 1/n の倍数か、二つの格子は 1/gcd(n1, n2) の倍数が両方の範囲にあるか（共通の値が存在することは同点の確定ではない）、それ以外は包の交わり。選択の開示（none、preselected_run）、群外の候補（best_of_runs）、他の集約候補、文に出ない条件がすべてこれを使い、同じ観測のどの記録を束縛しても同じ理由になる（`tests/test_audit5.py` の性質試験）。矛盾した観測（空）は記録どうしで比べる。
- **A-122 孫引きと原典の境界**: 孫引きと原典を一つの測定とした `feasible` が境界依存なら `numeric_rounding_boundary`（hold）。
- **A-123 原典の印刷精度**: 引用の表示精度は、原典の記録が**印刷した値**の桁で決める。原典の記録に件数があっても印刷の精度は細かくならない（`resolution_step`）。件数からの再計算は従来どおり `unsupported_numeric_rule`。
- **A-124 訂正経路の終端の識別**: 別 ID への訂正（代理）の経路は、到達した終端の識別が訂正された記録の識別と同じでなければ適用しない（`evidence_resolution_invalid`、元の記録と矛盾が残る）。同じ ID の中の識別の訂正、値だけの訂正、注記、正当な合流は変えない。判定は全経路について同じ集合で先に決め、記録の順序に依存しない。
- **A-125 precision・recall の単一の成立条件**: 件数がなく `n_eval` があるとき、分母（予測または実際の陽性数）q は 1 ≤ q ≤ `n_eval`（`n_eval` を分母と仮定しない）。この範囲に報告値（丸め区間と端点の包含、正確な値なら一点）を与える p/q がなければ `numeric_fact_inconsistent`。（第 6 回で置換: 現行の判定は §13.18。最小の分母を連分数で厳密に求め、上限と比べる。探索はしない。）
- **A-126 0 % と 100 % の表示**: 自己実験の文は測定値を述べるので、観測の全記録の統合結果で真の値が 0 でない（1 でない）と決まるなら、0 %（100 %）の表示は束縛の `basis` や記録の分割によらず `numeric_boundary_misrepresented`。文献の値は原典の印刷値の忠実な引用で、0 %・100 % の印刷値だけでは拒否しない（評価器は原典が印刷した値を述べることを保証し、測定値が 0 や 1 であることは保証しない）。
- **A-127 整数の成功数**: `numeric.success_range` が唯一の実装。区間の端点を包含つきで k の範囲にしてから 0..n に切り詰める（負の下限から候補を二つだけ見る旧い実装を廃止）。`successes_in`、`refine_successes`、`facts.feasible` はすべてこれを使う。
- **A-128 登録簿の状態**: 系譜と登録簿の直接の矛盾（同じ版の事実のダイジェストが違う）の `lineage_inconsistent` は `register` の fail。事実の重複など一般の系譜の欠陥は `register` に含めない。
- **A-129 必須の未評価**: 主張の必須検査が unknown で、その検査自身の理由がなければ、他の理由（承認など）の有無によらず `required_check_unknown` を主張と検査の名前つきで残す。主張ごと、検査ごと。（第 6 回で、同じ主張の別の内容の理由による免除をやめた: §13.18 A-137。）
- **A-130**: 引用した原典が別の分割（A の外）なら、原典の単独の整合は `check_literature` だけが検査する（`numeric_fact_inconsistent` と `numeric_source_record_mismatch` の両方を要求する回帰試験）。

**診断の上限**: 主張ごと・コードごとに 20 件と残りの数（`numeric_fact_contradiction`、`numeric_competing_candidate`、`numeric_rounding_boundary`、関連記録の各コード）。構成員と原典の検査は事実ごとに一度（`cache`）。上限は状態とコードを変えない（関連記録の省略行は第 6 回で、省略した理由自身のコードにした: §13.18 A-136）。

**版**: 評価器 `p1b-1.5`、数値規則 `ref-numeric-4`（入力・結果の形は変わらない。第 6 回で `p1b-1.6`、`ref-numeric-5`）。規則版の擬似項目が変わるので、ca70869 の承認は新しい保証を自動では満たさない（`tests/test_schema_versions.py`）。

### 13.18 第 6 回独立監査の変更（A-131〜A-137）

**共通の設計**: 観測の**実現可能集合**（`facts.Feasible`）を一つにして、存在の判定に使った制約を、値の一致可能性、境界、選択、競合、順位、表示の検査が同じ形で使う。集合が持つもの: 区間と端点の包含、厳密な一点、固定された分母の整数格子（件数、accuracy の `n_eval`）、件数がないときの「1〜`n_eval` のどの分母でもよい比率」（`ratio_n`）、同一観測の全記録から得た制約、構成実行から再計算した値（`given_values`）。答えは**成立・不成立・未確定**の三つで、空集合（矛盾）と未確定は別。

- **保証の範囲**: 実現可能集合は、登録された記録と明示された制約（印刷値の丸め規則、件数、`n_eval`、構成実行）が許す真の値の集合について保証する。観測の全体、原典の内容、登録されていない実行は保証しない。原典が印刷した桁と出所の役割は個別の記録に属し、統合結果で昇格させない（A-106、A-123）。
- **未確定の伝播**: 未確定（`facts.can_be_equal` が `None`）は成立として扱わない。利用側（`evidence._equal` / `_differs`）は、「同じ真の値になれると示せない」を保留として扱う: 同一性が不明で印刷値が同じ記録の対（`numeric_competing_candidate`）、引用と原典（`numeric_fact_incomplete`。不成立と決まったときだけ `numeric_source_record_mismatch`）、選択の開示、群外の候補、文に出ない条件。未確定を空集合（矛盾、block）にも成立（ready）にもしない。現在の実装で未確定になるのは、二つの整数格子の公約数が大きく、かつ 1〜`n_eval` の比率の上限も 200,000 を超えて、列挙せずには決められない組だけ（`numeric.RATIO_SEARCH_LIMIT`）。
- **A-131 一点の比率**: 一点（正確な値、または一点に確定した統合結果）は、既約分母と上限 `n_eval` の比較で直接決める。区間なら、最小の分母の分数を連分数で求める（`numeric.min_denominator`、`ratio_values`）。上限までの総当たりはしない。500001/1000000（50.0001 %）は既約分母が 1,000,000 なので、`n_eval` が 200,001 の記録と統合すると不成立（block）、`n_eval` 1,000,000 なら成立する。記録の分割、束縛先、引用の有無、順序で結論は変わらない。単独の記録の「探索の上限を超えて決められない」保留（`numeric_fact_incomplete`）はなくなった。
- **A-132 可変な分母の保持**: 件数がない precision・recall の観測は、1〜`n_eval` の分母の比率（`ratio_n`）として扱う。区間に入る比率が二つ以下なら、集合はその値そのもの（`values`）で、区間の包に戻さない。二つの観測が同じ真の値になれるかは、格子どうしの公約数、比率の上限、値そのものから決める（`can_be_equal`）。丸め規則が `nearest_unspecified` のとき、可能な値が丸め区間の端だけなら `numeric_rounding_boundary`（同じ観測の別の記録を足しても変わらない）。
- **A-133 同一性が不明な同じ印刷値**: 印刷値が同じだけでは同一観測と断定しない。観測ごとの実現可能集合が一つの真の値になれると言えなければ `numeric_competing_candidate`（hold）。同一性が不明な記録を統合して矛盾にもしない。
- **A-134、A-135 集約値の再計算の使い方**: 自分の実験の mean・median の観測が、ちょうど `k` 個の構成実行（`run_count` が ok）を持ち、再計算できるとき、再計算した値（報告値の区間に入るもの）が集合を狭める（`evidence.aggregate_feasible`）。この集合を、(1) 0 %／100 % の表示の検査（`numeric_boundary_misrepresented`。文献の忠実な引用の例外 A-126 は変えない）、(2) 他の集約観測との競合、選択、文に出ない条件の検査（`observation_values`）が使う。別の群であることだけでは矛盾としない。構成実行が `k` 個でなければ狭めない（件数の不足・超過は選択の検査が報告する）。
- **A-136 診断の上限**: 関連記録の所見は、コードと重大度を確定してから、コードごとに 20 件まで本文を残す（`evidence.capped_findings`）。残りは**同じコード**で一行にし、件数（`more`）と対象の事実の数（`targets`）を持つ。固定のコードは使わない。したがって上限は状態を変えない。診断の上限を持つ他の経路（矛盾、境界、候補）はもともと実際のコードで報告する。`pairs`、`items` の一覧は件数を切った付属情報で、理由を作らない。
- **A-137 必須の未評価理由**: 検査が unknown のとき、その検査自身の理由、または実行できない直接の原因（`vocab.DIRECT_CAUSES`: 束縛した事実がない・退役、文が描画できない、数値の尺度や形が比べられない）が同じ主張にあれば重複を足さない。それ以外の内容の理由（設定が unknown、出所の確認が disagrees、値の不一致）は独立した別の検査の所見で、未評価の検査は検査名つきの `required_check_unknown` を残す。承認の有無、別の主張の状態には影響されない。期待値の変更は既存の 2 対照（P1B1-432、P1B1-433。文献の集約値の選択が未評価）だけで、`P1B1-NUMERIC.md` §13 に旧い期待と理由を記録した。

**版**: 評価器 `p1b-1.6`、数値規則 `ref-numeric-5`（入力・結果の形は変わらない）。規則版の擬似項目が変わるので、94bc1aa の承認は新しい保証を自動では満たさない（`tests/legacy5/`、`tests/test_audit6.py`）。理由コードの追加はない。

### 13.19 第 7 回独立監査の変更（A-138〜A-141）

基準コミット `e2859f0`。理由コードの追加・削除・重大度の変更はない（理由表は変わらない）。

- **A-138 同じ n の平均の格子**: 自分の実験の mean の観測が、ちょうど `k` 個の構成実行を持ち（`run_count` が ok）、どの実行も同じ評価件数 n の格子（件数、または accuracy の `n_eval`）のとき、観測の実現可能集合は分母 `k·n` の格子で、成功数の合計 S は各実行の最小の合計 `lo_sum` から最大の合計 `hi_sum` までのすべての整数（`evidence.mean_lattice`）。これを報告値の制約（`facts._k_range` による S の範囲）と交わらせる（`evidence.aggregate_feasible`）。報告値の制約が `lo_sum..hi_sum` と交わらないときは狭めず、元の集合のまま。候補の値の数によらず、列挙もしない（旧い実装は候補が二つ以下のときだけ値の集合として保ち、三つ以上は捨てていた）。n が実行ごとに違う平均、median、単一の厳密な値、格子を持たない実行は、この格子にしない（従来の再計算。P1b-2）。0 %／100 % の表示の検査はこの集合を使う: 平均が 0 または 100 と表示されるのに、可能な S がすべて 0（または 100 %）でないなら `numeric_boundary_misrepresented`（`n_eval` 10000、100000 を含む）。
- **A-139 再計算した範囲と格子の保持**: 再計算した集合（`lo_sum/(k·n)` から `hi_sum/(k·n)` の閉区間、`den`、`ks`）は、同じ指標の他の集約観測との比較（`observation_values` が全記録に使う）で、双方の側、双方に登録された構成実行、記録の順序、ID、束縛先の入れ替えによらず同じ判定になる。二つの観測が同じ真の値になれるかは `facts.can_be_equal` が格子の公約数と区間から決める。範囲を報告値の区間に戻さず、格子を捨てない。
- **A-140 比較可能な集合全体の共通部分**: 競合の検査（`evidence.check_competition`）は、束縛した観測と他の各観測の対だけでなく、**比較可能な観測の集合全体**に一つの共通の真の値があるかを検査する（`facts.can_all_equal`、`evidence.jointly_differ`）。答えは成立・不成立・未確定で、不成立と未確定は保留（`numeric_selection_undisclosed`、または `numeric_competing_candidate`）。共通の値は、すべての区間の交わりの中にあり、すべての格子の分母の最大公約数の倍数で、比率なら最小の `ratio_n` 以下の既約分母を持ち、値の集合を持つ観測のその値のどれかに等しい。算術だけで、候補の列挙はしない。空の観測（矛盾は別に報告する）は参加しない。適用範囲: 選択なし、自分の実験の `preselected_run`、文献（`kind` が S）の `only_result` と `preselected_run`、`best_of_runs`（群の外の観測と、群の外の候補どうし。群の中の実行は開示された選択なので共通の値を要しない。実行群のない事実では全体）、`group_statistic`（他の統計）。文献の `only_result` と `preselected_run` では、原典がそう述べたことを確認する記録がないので、共通の値の検査の前に `numeric_selection_undisclosed`（hold）が常に出る。そのうえで、報告値と値が違うと示せる別の観測があれば観測ごとに `numeric_competing_candidate`（hold）を出し、一組ずつ違うと示せるものがないときだけ、比較可能な別の観測（束縛した観測と `distinct` と証明されたもの）の全体と報告値が一つの共通の真の値を持てるかを検査して、持てると示せなければ（なれない、または未確定）全体について 1 件の `numeric_competing_candidate`（hold）を出す。この検査は理由の追加だけで、常にある `numeric_selection_undisclosed` を解除しない。自分の実験の `only_result` は共通の値の検査を使わず、実行数の下限 L だけで決める（§13.14）: 束縛した観測と `distinct` と証明された別の観測が一つでもあれば L が 2 以上になり、値が同じでも `numeric_selection_conflict`（block）、同一性が不明な記録だけなら `numeric_selection_undisclosed`（hold）。別の実行の存在そのものが「唯一の結果」と矛盾するので、値が共通になれるかどうかで結論は変わらず、共通の値の検査は block を hold に弱めるだけで何も加えない。報告値と一組ずつは同じになれるが全体では共通の値がない集合（50 % の丸め値と 49.9 %、50.1 % の正確な値）は保留。
- **A-141 観測の同一性の三段階と複数プロトコルの下限**: §13.5 と §13.14 の定義に統一した。`observation_relation`（`facts.py`）: 識別情報の全体が等しければ `same`、`protocol_id` が違えば `distinct`（`run_id` が同じでも、種が不明でも）、同じ `protocol_id` で `run_id` が同じなら `unknown`、`run_id` が違い両方の種が既知で違えば `distinct`、それ以外は `unknown`。実行数の下限 L は、プロトコルごとの最大マッチングの**和**（`evidence.distinct_lower_bound`）。24 類を超えても厳密で、近似を使わない。同じ群の名前が二つのプロトコルにあれば、プロトコルごとに数える（構成員の資格は同じプロトコルの単回実行だけ）。`distinct` は登録上の別の観測で、統計的独立性を保証しない。

**保証範囲**: 実現可能集合と共通の値の判定は、登録された記録と明示された制約が許す真の値の集合について。観測の網羅性、原典の内容、登録されていない実行、統計的独立性は保証しない。未確定は成立にも矛盾にもせず保留。入力・結果の形と理由コードは変わらない。

**版（第 7 回）**: 評価器 `p1b-1.7`、数値規則 `ref-numeric-6`（入力・結果の形は変わらない）。規則版の擬似項目が変わるので、e2859f0 の承認は新しい保証を自動では満たさない（`tests/legacy6/`、`tests/test_audit7.py`）。第 7 回の対照は 204 件（P1B1-935 〜 P1B1-1138、A-138 28、A-139 64、A-140 74、A-141 38。うち 20 件は変異試験で見つかった未検出箇所（文献、束縛先に run group がない best_of_runs、二つの他の統計をもつ group statistic、三つの run の平均）を守る対照）。既存の対照（P1a 287、P1b-1 934）の期待値は変わらない。

### 13.20 第 8 回独立監査の変更（A-142〜A-149）

基準コミット `032f9f0`。理由コードの追加・削除・重大度の変更はない（理由表は変わらない。`evidence_resolution_invalid` の説明に「別観測と証明される記録の `duplicate_registration` 廃止」を足しただけ）。各項目の詳細は §13.6、§13.7、§13.14 の「A-142」〜「A-149」の項に置いた。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-146 | 廃止の記録は、別の実行を A から除かない。除けるのは、A に残る記録と同一観測（`same`）と証明され値・件数が両立する重複（第 9 回で、生きた記録と合わせた制約全体の成立と非狭窄を加えた。§13.21）と、現行の文献要素に残る文献 S の `withdrawn_by_source` だけ（理由の語彙・記録者・独立承認の有無で変わらない。第 10 回、A-156）。`duplicate_registration` で廃止した記録が残る全記録と別観測と証明されれば `evidence_resolution_invalid` | 選択の件数・順位・競合は、別の実行の廃止で変わらない。`only_result`・`none`・`preselected_run`・`best_of_runs`・`group_statistic` で同じ | 廃止された全データの現在の真実性。同一性が不明な記録が本当の重複かの復元。同一観測の重複の値の両立は `classify` の範囲（下記）。丸めと厳密値など、`classify` が両立とする組は重複として除く |
| A-142 | 束縛した観測と同一性が不明な記録は統合の根拠にならず、他の二つの観測の確定した競合を消さない | どの記録を束縛しても、`distinct` と証明され値が一つになれない対を保留にする（3〜5 観測、seed 不明の位置、run_id の再使用、別 protocol、束縛先・引用・登録順、`best_of_runs` の群外候補） | 三つ以上が一組ずつ両立する集合の共通値は、`unknown` を含む集合には広げない |
| A-145 | 本文に示されない条件をまたぐ競合を、粗い丸めの束縛値が免除しない | 束縛先によらず `numeric_condition_unreviewed`。共通の値があるとき、本文が条件を明示するときは ready | 条件の同一性が `unknown` の記録は条件違いとして扱い保留。本文が示す条件で束縛先と明らかに違う値を持つ記録は、別の示されない条件の競合から外す（第 10 回、A-159） |
| A-143 | 束縛していない集約観測（mean・median・max・min）の算術的矛盾 | 構成実行がすべて登録済みで確定値のとき、再計算で成立しないと証明できれば `numeric_selection_conflict` | 構成実行の不足、確定しない最大・最小・中央値、未対応の集約は矛盾にしない |
| A-144 | 別群の max・min の厳密値の再計算 | 全構成実行が厳密な一点のとき、極値を厳密値に狭め、束縛した観測と一つになれなければ `numeric_competing_candidate` | 未確定の最大・最小の一般解 |
| A-147 | 役割と選択方法が合わない組合せは `evaluator_error` ではなく `numeric_context_mismatch` と、選択の検査の未評価 | 他の独立した検査の結果と理由を保つ。未知の内部障害は従来どおり `evaluator_error` | 広い例外処理で合格にはしない |
| A-148 | 矛盾した観測の記録順で理由が変わらない | 理由集合・詳細・構造化診断が、事実の順序・要素の分割・ID だけの変更で変わらない。矛盾した実行の順位は未評価（`numeric_selection_undisclosed`）で、矛盾は別に報告 | 矛盾した実行の順位を区間で近似することはしない |
| A-149 | §9 の `numeric_source_unverified` の記述を実際の役割別の確認に合わせた | `agrees` の確認記録があれば `secondary_citation`・`author_summary`・`figure_reading` は自分の役割で ready。原典報告へは昇格しない | 規則の変更なし（仕様と定数の整理）。`UNVERIFIED_KINDS` は未使用なので削除 |

**第 2 の裁定（A-146、同一観測の重複の値）**: 重複として除く記録は、同一観測（`same`）で、かつ値・件数が生きた記録と両立するもの（`facts.classify` が `SAME` か `COMPATIBLE`）に限る。同一観測で値や件数が両立しない記録（`CONFLICT`）は、廃止の理由が何であっても A に残り、`numeric_fact_contradiction`（block）が報告される。初版は `same` だけで除き、値の食い違いを隠していた（対照 11 件の期待を保つための逸脱で、技術統括の裁定に反した）ため、この版で改めた。`evidence.check_registry` が `same` の相手との `classify` を使う（変更はこの 1 か所）。文献 S の `withdrawn_by_source` の除外は、その事実が現行の文献要素に残るときだけ（第 10 回、A-156 で、事実が消えた場合は保留に改めた）。別の実行（`distinct`・`unknown`）の廃止は、値によらず除外されない。第 9 回（§13.21、A-151、A-152）で、この検査は「生きた記録の 1 件と両立する」から「生きた同一観測の記録すべてと除外候補を合わせた制約全体が成立し、除外候補がその制約を狭めない」に改めた。`evidence.check_registry` の `compatible = any(...)` は廃止した。

変更した既存の対照（P1a の 287 件は変えない。P1b-1 の対照は ID、旧、新、理由。構成は変えず、どれも run RUN-1 seed 1 を 74.84 と 61.00 の二つの値で登録し、E2 の 61.00 を廃止する。新しい期待は、廃止した記録が A に残るので `numeric_fact_contradiction`（block）が出る、という手書きの推論による。種別 kind は状態に従う）:

| ID | 旧 | 新 | 理由 |
|---|---|---|---|
| P1B1-065 | normal / ready | anomaly / blocked `numeric_fact_contradiction` | 61.00 の記録は 74.84 と同じ観測で値が両立しない。廃止（`duplicate_registration`）しても矛盾は消えない |
| P1B1-067 | anomaly / draft_only `approval_impact_pending` | anomaly / blocked `approval_impact_pending`, `numeric_fact_contradiction` | 承認後の廃止で承認は保留のまま（従来）、矛盾が残るので block が加わる |
| P1B1-068 | anomaly / draft_only `approval_impact_pending`, `signature_not_applicable` | anomaly / blocked 同 2 件 + `numeric_fact_contradiction` | 同上（独立承認の版） |
| P1B1-338 | anomaly / draft_only `approval_predates_record` | anomaly / blocked `approval_predates_record`, `numeric_fact_contradiction` | 廃止の記録（900）が承認（500）より後で `approval_predates_record` は従来どおり。矛盾が加わる |
| P1B1-342 | 338 と同じ（independent） | 338 と同じ（independent） | 同上 |
| P1B1-339、340、341 | normal / ready | anomaly / blocked `numeric_fact_contradiction` | 承認の時刻に関する検査は従来どおり問題がない（`approval_predates_record` は出ない）が、E2 の矛盾が残る |
| P1B1-343、344、345 | 339〜341 と同じ（independent） | 同上 | 同上 |
| P1B1-1196、1256（第 8 回の新しい対照。名前を変えた） | ready | blocked `numeric_fact_contradiction` | 「同一観測で値が二つ、一方を `duplicate_registration` で廃止」は誤 ready の反例。名前は「…is blocked as a contradiction」 |

注意: P1B1-339〜341、343〜345 は元は承認の時刻の検査を示す正常対照だった。構成は値が食い違うため、新しい期待は「矛盾が出る」ことだけを示し、承認の時刻の検査は `tests/controls_p1b1.py` の `check_dated`（A-98）の対照が引き続き示す。

**版（第 8 回）**: 評価器 `p1b-1.8`、数値規則 `ref-numeric-7`（入力・結果の形は変わらない）。規則版の擬似項目が変わるので、032f9f0 の承認は新しい保証を自動では満たさない（`tests/legacy7/`、`tests/test_audit8.py`）。

**再現と対照**: `tests/repro_audit9.py` は 566 条件（両モード）。032f9f0 で 284 成立、修正後 0（拒否 0、構築失敗 0）。内訳は A-142 50 中 24、A-143 72 中 40、A-144 20 中 8、A-145 52 中 20、A-146 120 中 110（同一観測で値が食い違う記録の廃止 2 件を含む）、A-146 文献 10 中 6、A-147 110 中 30（理由の誤り）、A-148 102 中 46（診断の差）、A-149 30 中 0。新しい対照は 530 件（P1B1-1139 〜 P1B1-1668）。既存の対照のうち P1a の 287 件は期待値・構築とも変わらない。P1b-1 の 1138 件のうち 11 件（上の表）の期待値を変えた（構築は変えない）。第 8 回の新しい対照 2 件（P1B1-1196、1256）は期待を ready から blocked に変えて名前を改めた。

### 13.21 第 9 回独立監査の変更（A-150〜A-154）

基準コミット `0050a6f`。理由コードの追加・削除・重大度の変更はない。版は評価器 `p1b-1.9`、数値規則 `ref-numeric-8`（入力・結果の形は変わらない）。規則版の擬似項目が変わるので、0050a6f の承認は新しい保証を自動では満たさない（`tests/legacy8/`、`tests/test_audit9.py` の `EarlierApprovals`）。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-150 | 廃止された記録が現行の事実から消えた（要素から除かれた、または要素ごとなくなった）場合も、登録簿と廃止の記録の検査を省略しない。登録簿が持つのはダイジェスト（`identity_digest`、`value_digest`、核）だけなので、元の値や観測の関係は復元しない | 除外できるのは、(1) 生きた記録と同じ識別ダイジェスト・値ダイジェスト・核キーを持つ真の重複と、(2) 事実が現行の文献要素に残る文献 S の `withdrawn_by_source` だけ（第 10 回、A-156 で、現行から消えた記録は文献でも除外せず保留に改めた。§13.22）。それ以外は、その核キーのすべての主張に `numeric_selection_undisclosed`（hold。`refs.fact`、`refs.resolution`、`retired_absent`）を出す。別の実行とも重複とも断定しない。5 選択方法（`only_result`、`none`、`preselected_run`、`best_of_runs`、`group_statistic`）、廃止理由 5 種類、記録者 2 種類、両モード、要素の除去と後の版での除去で同じ。廃止の記録がない除去は従来どおり `evidence_change_unrecorded`。承認後の記録は `approval_predates_record` を維持 | ダイジェストだけからの値・観測関係の復元。除去された要素に何が書かれていたかの確認。要素から除かれた、または要素ごと消えた文献の `withdrawn_by_source` は、種類を確認できないので保留する（第 10 回、A-156） |
| A-151 | 同一観測の重複の除外は、生きた同一観測の記録すべてと除外候補を合わせた制約全体で検査する。1 件の生きた記録と両立するだけで除かない | 合わせた制約が成立しなければ（`feasible(live + [f])` が空）除外せず `numeric_fact_contradiction`（block）。第 10 回で、同じ観測の複数の除外候補は生きた記録と併せた制約全体でも検査し（A-157）、除外候補が丸めの端（`nearest_unspecified` の区間の端）に値を置くときは境界の検査を省かない（A-158）。廃止の順序、廃止する記録の組合せ、ID、登録順、両モードで同じ。49.9% 同士や 499/1000 同士の正常な重複は ready | 値の食い違う記録の誤記訂正は正式な訂正経路（`corrected`）で、ここではない |
| A-152 | 重複の除外が、生きた記録が許す値を狭めて証明済みの数値制約を失わせてはならない（件数・実行数の重複排除と、観測の値の制約を分ける） | 除外候補が生きた記録の許す値を狭める（制約の形が変わる）なら除外せず A に残す。別の実行との競合は廃止がないときと同じに判定される（`numeric_selection_undisclosed`）。除外候補が狭めない正常な重複と、開示された `best_of_runs` や集約の構成実行は影響を受けない | 以前の精密な値を誤記として訂正する場合は正式な訂正経路で、重複の廃止とは区別する |
| A-153 | 競合の検査のために A に残す廃止の記録（`excluded` に入らないもの）と、根拠・引用先として使える原典の集合は別 | 廃止・訂正された原典を孫引きが参照すれば `numeric_source_record_mismatch` を維持する（`ctx.retired`）。引用先の探索も廃止された記録を使えない。ほかの独立した理由（`approval_predates_record` など）は維持 | `withdrawn_by_source` の文献の扱いは変更なし |
| A-154 | 本文に示されない条件が 3 種類ある場合、束縛した記録以外の二つの記録（同じ測定対象、同じ核キー、示されない条件で束縛先と異なる）の確定した競合を、粗い束縛値が免除しない | `check_competition` の他条件の検査は、束縛記録との差と共同条件に加え、束縛先と示されない条件で異なる別の二記録が `distinct` で値が一つになれないときも `numeric_condition_unreviewed`。共通の値があるとき、`qualifiers` で条件を明示するときは ready | 異なる指標や無関係な条件、束縛先と示されない条件で異ならない記録には広げない。本文が示す条件で束縛先と明らかに違う値を持つ記録は、別の示されない条件の競合の対象にしない（第 10 回、A-159、§13.22）。示す条件が `unknown`・`not_applicable` の記録は明らかな違いではない（第 11 回、A-163、§13.23） |

**関連集合の区別**: `check_registry` は `excluded`（重複としてAから除く集合。競合の検査用）、`retired`（廃止・訂正された全記録。根拠・引用先として使えない集合。`ctx.retired`）、`unverified`（現行の事実にない廃止の未確認の一覧）を返す。競合の検査のために残す集合と、使える原典の集合を取り違えない。`check_claim_numbers` の境界の判定は `excluded` を意図して使う（競合で A に残した記録は、束縛した事実の廃止判定と別に扱う）。

**best_of_runs の群内の除外（A-142 の変異の追加）**: 群内の下位の実行は、群外の候補が束縛先と同一性不明でも、開示された群内下位実行との競合を要求しない（`entangled_of(in_group)`）。`entangled_of()` へ変える変異を既存対照 P1B1-1282、1307 が検出する。

**既知の保証範囲の限界**: (1) 現行にない廃止は、真の重複と確認できなければ `numeric_selection_undisclosed` で保留する。`withdrawn_by_source` でも事実が現行から消えれば（要素が文献に変わった、要素ごと消えた、を含む）文献 S と確認できないので保留する（第 10 回、A-156）。(2) `check_claim_numbers` の境界は `excluded` を意図して使う。(3) A-150 は登録簿のダイジェストだけを使い、値は復元しない。

**対照と再現**: `tests/repro_audit10.py` は 514 条件（両モード）。0050a6f で 362 成立（誤 ready 340、診断・過剰拒否 22）、修正後 0（拒否 0、構築失敗 0）。新しい対照は 298 件（P1B1-1669〜1966。A-151 100、A-152 58、A-153 42、A-154 98。A-150 の分は再現のみ）。既存の対照は P1a の 287 件、P1b-1 の 1668 件とも期待値・構築を変えない（変更 0 件。前回承認した 11 件の期待値を含め、今回さらに変更する必要はなかった）。

### 13.22 第 10 回独立監査の変更（A-155〜A-159）

基準コミット `b401a1f`。理由コードの追加・削除・重大度の変更はない。版は評価器 `p1b-1.10`、数値規則 `ref-numeric-9`（入力・結果の形は変わらない）。規則版の擬似項目が変わるので、b401a1f の承認は新しい保証を自動では満たさない（`tests/legacy9/`、`tests/test_audit10.py` の `EarlierApprovals`）。仕様の誤りの訂正として、§13.6、§13.14（A-145、A-146）、§13.21（A-150、A-154、第 2 の裁定）の廃止・条件の記述を現行の規則に合わせた（`withdrawn_by_source` の廃止は、その事実が現行の文献要素に残るときだけ除外する。示されない条件の競合は、文が示す条件で明らかに違う記録を対象にしない）。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-155 | 廃止された事実 ID を後の版で再使用する検査（`evidence_resolution_invalid`）は、現行の節点と異なる廃止済みの履歴の節点すべてに対して行う。再使用した ID をもう一度廃止しても、最初の廃止の理由は消えない | 廃止した事実の ID を別内容で再使用すれば、再使用した版をさらに廃止しても `evidence_resolution_invalid`。現行の記録が廃止されている（遮蔽されている）とき、その ID の以前の廃止の節点は、A-150 のダイジェストだけの確認（`numeric_selection_undisclosed`）の対象にもなる。5 選択方法、廃止理由 2 種類、記録者 2 種類、解決記録の順序 2 通り、両モード。注記だけの変更（同じ内容）、後の版が元の内容へ戻る（X、Y、X）の扱いは区別する: 注記だけは ready のまま、X、Y、X の 2 回目の X は新しい節点で報告する | 現行の記録が生きていて ID を再使用しただけの場合は従来どおり（再使用の報告だけで追加の保留は付けない。既存対照 A-64、A-97）。**第 11 回（A-160）の訂正**: 再使用の判定を、事実や要素が現行から消えた場合にも行う。「現行の事実がある場合に限る」という前提は誤りだった（§13.23） |
| A-156 | 廃止の記録が現行の事実から消えたとき、その要素の現在の種類（E または S）は、消えた記録が文献だった証拠にならない。登録簿は種類を `identity_digest` の中にだけ一方向に持つので、元の種類は復元できない | 消えた廃止の記録は、`withdrawn_by_source` でも、要素が現在 S でも、真の重複でなければ `numeric_selection_undisclosed`（draft_only、`refs.resolution`）で保留する。事実が現行の文献要素に残る `withdrawn_by_source` は従来どおり（その節点が現行の事実で種類が分かる）。5 選択方法、記録者 2 種類、両モード | 消えた文献記録の正当な撤回を ready にする経路は、現行の入力形式にはない（下の設計上の限界） |
| A-157 | 同じ観測の廃止の候補（記録の種類が廃止の記録）は、生きた記録と合わせた制約全体で検査する（`factlib.feasible`）。候補が 1 件ずつ生きた記録と両立しても、候補どうしと合わせて不成立なら除かない。廃止の記録だけが持つ `n_eval` は、他の観測が既知の別の `n_eval` を持つときに限り、失うことで `numeric_sample_size_differs` を隠すので保留にする | 全候補を除くと不成立になるとき、候補はすべて A に残り `numeric_fact_contradiction`。`n_eval` が同じ、または他の観測に既知の `n_eval` がなければ従来どおり ready。`best_of_runs` の群の `n_eval` の相違は廃止で隠さない。4 指標（accuracy、precision、recall、f1）、両モード | `n_eval` の補完（生きた記録に `n_eval` がなく廃止の記録だけが持つ）そのものは保留にしない（過剰な保留を避ける。既存の A-152 の挙動）。**第 11 回（A-161）の訂正**: 比較の相手は「廃止されていない他の観測の記録」だけでも「統合した全体（`whole.items`）」でもなく、廃止した記録を含む測る対象の他のすべての観測の記録と、統合した評価件数（`joint.items`）に改めた。廃止を複数重ねると件数の相違が消える誤りがあった（§13.23） |
| A-158 | `nearest_unspecified` の重複を廃止しても、丸めの境界の検査（`numeric_rounding_boundary`）を消さない | 生きた記録だけでは丸めの端に値がなく、生きた記録と廃止の候補（単独または全候補の合計）を合わせると丸めの区間の端にしか値がなくなるとき、その候補は A から除かず境界の検査を維持する（`duplicate_registration` と `data_entry_error`、50.5 と 49.5、3 選択、両モード）。`nearest_even` で両端が有効、区間の内側（50.0）、`corrected` による正式な訂正は従来どおり ready | 正式な訂正の経路は変えない。一般の境界の検査の強化はしない。**第 11 回（A-162）の訂正**: 「単独または全候補の合計」に加え、候補を生きた記録と集約し直した合計（登録された実行を含む）が境界を持ち、生きた記録だけの集約が持たないときも除外しない（平均・中央値の集約。§13.23） |
| A-159 | 文が示す条件で束縛先と明らかに違う値を持つ記録は、示されない別の条件の競合の対象にしない | 示す条件（4 項目のうち文が `qualifiers` で述べるもの）に既知の別の値がある記録は、`numeric_condition_unreviewed` の対象と、他条件の記録の競合の集合から外す。`unknown`、`not_applicable` は違いとしない。示す条件が一致する記録の A-145、A-154 の検査、示されない条件が一つも述べられていない文の保留、同一観測の矛盾（`numeric_fact_contradiction`）は変わらない。4 項目から示す 1 つと示されない 1 つの 12 の組合せ、両モード | 条件の同一性が不明な記録は従来どおり保留。**第 11 回（A-163）の訂正**: 文が示す条件で、別の記録が `unknown` または `not_applicable` のときは「明らかな違い」ではなく、示されない条件と同じく未確認の条件として扱う（保留）。除外するのは既知の別の値だけ（§13.23） |

**裁定（第 10 回）**
1. **A-150 の解除の経路**: 丸めた重複（74.8%）を要素から除いて廃止した入力は保留（`numeric_selection_undisclosed`）。同じ ID で元の内容に戻す、同じ内容を別の ID（F9）で登録する、新しい要素（E9）に同じ内容を置く場合は、新しい承認で ready。元の内容を失い同じ ID に別の内容（74.9%）を置くと、復元ではなく `evidence_resolution_invalid` と `numeric_fact_contradiction` で blocked（単なる保留ではない）。登録簿と廃止の記録は残す。両モード、記録者 2 種類で同じ。コードの変更はない（`tests/repro_audit11.py` の R-1）。
2. **観測件数の補完**: 件数のない 74.8% と、廃止した、または生きている 748/1000 の同一観測の重複は ready（両モード、`n_eval` なしと 1000）。コードの変更はない（R-2）。
3. **`classify` の条件の再確認**: A-157、A-158 の後、`factlib.classify(f, g)[0] in ("SAME", "COMPATIBLE")` を常に真にした複製で `repro_audit10`、`repro_audit11` と関連試験を実行して差がなく、同一観測の 33,302 組の無作為な差分でも、`classify` が `CONFLICT` なのに `feasible` が非空となる例はなかった。同値の証明ではないので、条件は残し、変異は追加していない。
4. **変異**: A-145 の既存の 3 変異は検出を再確認し、A-154 の 4 項目の組合せ（束縛先、示されない 3 条件）の変異を足した（設定、時点を集めない 2 変異）。
5. **正式な訂正の信頼境界**: §13.15 の「正式な訂正の信頼境界（第 10 回の裁定）」の項。`tests/repro_audit11.py` の R-5（12 条件）と対照 8 件が b401a1f と修正後で同じ判定を固定する。訂正の制度は再設計しない。
6. **§13.21 の文**: 「前回承認した 11 件の期待値を含め、今回さらに変更する必要はなかった」に置き換え済み。

**A-156 の設計上の限界と最小の設計変更案（第 11 回の裁定で、今回は追加せず将来課題。§13.23 が正本）**: 消えた文献記録の正当な撤回を ready にするには、登録簿の行に種類（E または S）を平文で持たせる必要がある。例: `trusted_evidence_register` の行に必須の項目 `kind` を足し、`check_registry` が現行のすべての版で `行.kind == 事実.kind` を検査し（違えば `evidence_register_conflict`）、消えた廃止の節点は自分の行が S のときに受け入れる。登録簿は信頼の起点なので、既存のデータから導けない履歴の項目を評価器が作ることはしない。新しいスキーマ版も要る。スキーマを変えない代替は、撤回した文献の記録を要素に残すこと（現行でも ready）。今回の実装は保留を選んだ（`numeric_selection_undisclosed`）。

**変異試験の基盤（段階 6a）**: 子プロセスの時間切れは環境変数 `REFEVAL_MUTANT_TIMEOUT`（既定 900 秒）、進捗・再開の記録は `REFEVAL_MUTANT_LOG`（既定は記録しない）。時間切れは検出に数えない。基準の試験数・合格数・新しい `AssertionError` の条件は変えない。同じ識別（git の SHA、`refeval/` と `tests/` の全ファイル（`__pycache__` と `*.pyc` を除く。`*.json` の基準や凍結入力などの試験データを含む）のダイジェスト、変異表のダイジェスト、基準の試験数）で検出と記録された変異だけを再実行で飛ばし、版を混ぜない（`tests/mutantlog.py`、試験 `tests/test_mutant_infra.py` 21 メソッド。全変異は実行しない）。

**再現と同一性（三段階）**: `tests/repro_audit11.py` は 630 条件（両モード、正常対照を含む）。b401a1f で成立 192（誤 ready 138: A-155 80、A-156 20、A-157 14、A-158 24。過剰な保留 48: A-159。停止理由の欠落 6: A-158）、修正後 0（拒否 0、構築失敗 0。拒否・構築失敗は修正に数えない）。同じ生成手順 630/630、同じ科学的入力と登録簿 630/630、承認まで含めた完全な同一入力 0/630（承認が束縛する規則版が違う）。対照は、既存の 2,253 件（P1a 287 + P1b-1 1,966）で名前・順序・構築（科学的入力と登録簿）が 2,253/2,253、期待値の変更 0 件。承認まで含めて同一なのは 14 件だけ（承認を持たない 12 件と、承認を持つが入力が同一の旧形式 `refeval-input/1`、`refeval-input/2` の 2 件）。追加の対照は 76 件（P1B1-1967〜2042。A-155 10、A-156 10、A-157 12、A-158 12、A-159 12、裁定 1 が 8、裁定 2 が 4、裁定 5 が 8。期待値は各項目の要求から手で書いた）。旧入力の再生: b401a1f で ready の 238 件（誤 ready 138、正常 100）は新しい評価器ですべて ready ではない（draft_only 150、blocked 88、すべて `approval_impact_pending`）。

### 13.23 第 11 回独立監査の変更（A-160〜A-164）と A-156 の裁定

基準コミット `35a56f7`。理由コードの追加・削除・重大度の変更はない。版は評価器 `p1b-1.11`、数値規則 `ref-numeric-10`（入力 `refeval-input/3`、結果 `refeval-result/3` の形と版は変わらない）。規則版の擬似項目が変わるので、35a56f7 の承認は新しい保証を自動では満たさない（`tests/legacy10/`、`tests/test_audit11.py` の `EarlierApprovals`）。変更はすべて `refeval/evidence.py` の `check_registry` と `check_competition`。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-160 | 廃止した事実 ID の再使用（`evidence_resolution_invalid`）を、履歴の節点の順序で判定する。廃止の記録が付いた節点の後に別の節点（登録された節点、または登録された最後の節点でないときの現行の事実）が続けば再使用。現行の事実や要素が消えていても判定する（§13.22 の A-155 は現行の事実がある場合だけだった） | 選択方法 `best_of_runs`・`group_statistic`・`none`・`preselected_run`、事実の削除と要素の削除、記録者 2 種類、廃止理由 2 種類、解決記録の順序 2 通り、両モード。元の内容へ戻す入力（X、Y、X）も再使用として報告する。注記だけの変更、同一内容が続く場合は ready のまま | 現行の未登録の版は、内容が登録された最後の節点と異なるとき、後続の節点として足す（登録された最後の節点の内容が続くだけの版は足さない）。別 ID への訂正は正式な訂正の経路 |
| A-161 | 廃止の候補の `n_eval` の比較（`numeric_sample_size_differs`）は、廃止した記録を含む、測る対象の他のすべての観測の記録を相手にし、統合した評価件数（`joint.items`）と比べる。廃止を複数重ねても件数の相違は消えない | precision・recall・f1 と `best_of_runs`・`group_statistic`（mean、median、max、min）。構成 A（RUN-1 の重複と RUN-3 の廃止）と構成 B（RUN-3 の 2 記録）、廃止の順序 2 通り、記録者 2 種類、廃止理由 3 種類、両モード | accuracy の構成 B は分母の検査で従来から保留（再現しない）。`n_eval` の補完そのもの（生きた記録に `n_eval` がなく廃止の記録だけが持つ）は保留にしない（A-157 から不変） |
| A-162 | 廃止の候補は、生きた記録・候補・同じ観測の記録・登録された実行を合わせた集約（`aggregate_feasible`）が丸めの境界を持ち、生きた記録だけの集約が持たないとき、両立する重複と認めず A に残す | `nearest_unspecified` の記録、mean と median、50.5 と 49.5、廃止理由 4 種類（`duplicate_registration`、`data_entry_error`、`protocol_change`、`relevance_changed`）、記録者 2 種類、両モード。結果は `numeric_rounding_boundary`（保留） | 一般の境界の検査の強化はしない。`nearest_even` で両端が有効、区間の内側、正式な訂正は従来どおり ready |
| A-163 | 文が示す条件（`qualifiers` で束縛先の値と同じに述べられた条件）で、別の記録が `unknown` または `not_applicable` のときは、明らかな違いではなく、示されない条件と同じ未確認の条件として扱う（値が両立しなければ `numeric_condition_unreviewed` または `numeric_selection_undisclosed`） | 4 項目（`dataset_version`、`setting`、`population_id`、`time_id`）から文が示す 1 つ（または 2 つ）と示されない 1 つの 12 の組合せ、別の記録の状態 4 種類（unknown、not_applicable、known、same）、示されない条件の値 3 種類、両モード。2 つの記録の対（E2 49.9、E3 50.1）も同じ。値が両立する記録（50.0 と丸め 50）、既知の別の値を持つ記録、示す条件が 2 つあり 1 つに明らかな違いがある記録は従来どおり除外または ready | 保証するのは、文が `qualifiers` で述べた条件の状態だけ。文の一般の解析、述べていない条件の推定、条件の同一性そのものの確認は含まない。`unknown`・`not_applicable` を既知の値と同一視しない（同一性が不明な記録は保留）。示されない条件が一つも述べられていない文の保留は変わらない |
| A-164 | 変異試験の再開記録（`tests/mutantlog.py`）。取得できる SHA がない（`None` や欠落）とき、記録を再利用しない。検査できない形の記録は読み飛ばす。同じ変異に新しい失敗があれば古い検出に優先する | `tests/test_mutant_infra.py` の 6 試験の追加（21 から 27 メソッド）。変異は `refeval/` だけを変えるので、A-164 の変異はない | 全変異の実行は行わない。同じ記録ファイルへの複数プロセスの同時の追記は想定しない |

**裁定（A-156、第 11 回）**
1. **登録簿への `kind` の追加は見送る**。入力スキーマの版（`refeval-input/3`）は維持する。`schema.py` は変更しない。
2. **撤回した文献の事実を残した場合**: `selection=none` は両モード ready。要素から消すと draft_only（`numeric_selection_undisclosed`）。元の内容を同じ ID で後続版に戻して新しく承認すると ready。Windows と Claude の Linux で一致。`only_result` と `preselected_run` は、文献の選択を確認できない独立した理由（§13.17、A-120）で保留。
3. **現行の動作を承認する**。削除済みの文献の旧正常対照を ready から hold（draft_only）へ変更した件も承認する。変更の履歴と理由は `CONTROLS.md` の「変更履歴」に残す。
4. **理由の詳細文と手引き**: `numeric_selection_undisclosed`（`retired_absent`）の詳細文に、元の記録を種類に依らず同じ ID で後続版に戻して再度承認する方法を書き、文献の記録は文献の要素に残す案内（`keep the original literature record`）も維持する（第 12 回、A-168 で種類中立に改めた。消えた記録の種類は推定できない）。原記録がない場合に内容を推定しない。
5. **A-150 の削除した変異 2 件**の削除理由を承認する（`CONTROLS.md` に記録。P1B1-NUMERIC §17.4）。

**将来課題: 登録簿の `kind` 項目（未実装。入力スキーマの版は変えない）**
- 登録簿の行（`schema.REGISTER_ENTRY`）が持つのは `element_id`、`fact_id`、`version`、`fact_digest`、`identity_digest`、`value_digest`、`core`（entity、metric、dataset、split）。`identity_digest` は `digest({"kind", "measure", "observation"})` なので種類（E または S）は含まれるが、一方向で、消えた記録の測るもの・観測は入力に残らず、候補の種類で再計算もできない。登録簿、系譜、解決の記録のどこにも種類は平文で書かれていない。現行の要素の種類（`elements[eid]["kind"]`）は証拠にならない（要素は版 1 で E、版 2 で S になりうる）。
- 案: 行に必須の項目 `kind`（E または S）を足し、`check_registry` が現行のすべての版で `行.kind == 事実.kind` を検査し（違えば `evidence_register_conflict`）、消えた廃止の節点は自分の行が S のときに受け入れる。新しい `trusted_evidence_register` の版が要る。
- **前提**: 登録時に信頼できる情報（種類）を確保できること。登録簿は信頼の起点で、評価器が履歴の項目を作ることはしない。**旧い入力には推測で `kind` を補わない**（欠けた `kind` は「不明」のままで、文献とも自己実験とも推定しない）。
- スキーマを変えない代替: 撤回した文献の記録を要素に残す（現行でも ready）。
- 設計の記録（`A156-DESIGN-NOTE.md`）は作業用の外部ファイルで、対象ツリーにもコミット履歴にも入れていない。第 10 回の報告に「ツリーにある」と書いたのは誤りで、訂正する。この節と §13.22 が正本。

**再現と同一性（三段階）**: `tests/repro_audit12.py` は 1,350 条件（A-161 566、A-162 100、A-160 192、A-163 492、両モード、正常対照を含む）。35a56f7 で成立 724（すべて誤 ready: A-161 408、A-162 64、A-160 144、A-163 108。過剰な保留 0、停止理由の欠落 0）、修正後 0（拒否 0、構築失敗 0。拒否・構築失敗は修正に数えない）。同じ生成手順 1,350/1,350、同じ科学的入力と登録簿 1,350/1,350、承認まで含めた完全な同一入力 0/1,350（承認が束縛する規則版が違う）。対照は既存の 2,329 件（P1a 287 + P1b-1 2,042）で名前・順序・構築（科学的入力と登録簿）が 2,329/2,329、期待値の変更 0 件、完全な同一入力は 14 件（承認を持たない 12 件と旧形式の 2 件）。追加の対照は 106 件（P1B1-2043〜2148。A-161 28、A-162 22、A-160 28、A-163 28。期待値は各項目の要求から手で書いた）で、既存と合わせて 2,435 件（P1a 287 + P1b-1 2,148）。旧入力の再生: 35a56f7 で ready の 1,026 件（誤 ready 724、正常 302）は新しい評価器ですべて ready ではない（`approval_impact_pending`）。

### 13.24 第 12 回独立監査の変更（A-165〜A-169）

基準コミット `6962e0e`。理由コードの追加・削除・重大度の変更はない。版は評価器 `p1b-1.12`、数値規則 `ref-numeric-11`（入力 `refeval-input/3`、結果 `refeval-result/3` の形と版は変わらない）。規則版の擬似項目が変わるので、6962e0e の承認は新しい保証を自動では満たさない（`tests/legacy11/`、`tests/test_audit12.py` の `EarlierApprovals`）。変更は `refeval/evidence.py`（`check_registry`、`check_competition`、`check_literature` の引用先の検査）。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-165 | 集約の重複の退役（A-158、A-162）を、構成実行の有効な制約を確定してから判定する。退役した実行で重複と確認されないものは A に残り、生きた実行と同じく集約の構成要素に数える。判定は 1 回で、退役の順序・記録の順序・記録者に依らない | accuracy、k=2、mean と median、50.5 と 49.5、`nearest_unspecified` の複製、構成実行の廃止理由（`duplicate_registration`、`protocol_change`）、E3 と E4 の両方の退役、E3 と同一実行の丸め記録（構成 B）、記録者 2 種類、順序 2 通り、両モード。`numeric_rounding_boundary` を維持。両記録 `nearest_even`・内部値 50.1%・正式訂正は ready のまま | 一般の境界の検査の強化はしない |
| A-166 | 廃止した記録が、同じ観測について言う値・丸め・評価件数の制約を、孫引き（`secondary_citation`）と引用先の原典の統合制約から外さない（構成 A: 件数、構成 B: 丸めの境界）。引用先の資格の検査（A-153。退役した原典そのものへの参照の禁止）と、同一観測の数値制約の検査を分ける。`withdrawn_by_source` の文献記録と正式訂正された記録は制約に数えない | 構成 A（件数 2500、5000、10000）と構成 B（74.845%、74.835%）、S3 を孫引き側・原典側に置く場合、廃止理由、記録者 2 種類、両モード。A-113・A-122 の保証を維持。正当な `withdrawn_by_source`、正式な訂正、同じ件数、内部値 74.840% は ready のまま | 原典の内容そのものの確認は含まない |
| A-167 | 同一性が不明な記録（束縛先と同一の観測かどうか不明）は、束縛先の観測でも別の観測でもなく、競合の相手にならない。ただし、その記録と別の条件の記録との確定した矛盾（同じ観測なら束縛値を狭め、別の観測なら競合）は消さない。開示した群の実行は選択そのものとして数える | accuracy、n_eval=1000、setting の `unknown` と `not_applicable`、他の 3 条件項目、49.9%、`preselected_run`、記録順の逆転、本文が条件を示す形と示さない形。`numeric_condition_unreviewed` を維持。E3 も 50.0%、本文に明示した条件と既知の別条件、開示済み群内の除外は ready のまま | 同一性の確認そのものは含まない（同一性が不明な記録は従来どおり保留） |
| A-168 | 診断文。(1) `numeric_condition_unreviewed` の詳細文は、文が示さない条件（`which the sentence does not show`）と、文は示すが相手の記録が確認できない条件（値が `unknown` または `not_applicable` で、記録が文の条件のものだと示されない）を区別する。(2) 消えた廃止記録（`retired_absent`）の手引きは、種類（E または S）を推定できないので種類に依らない復元案内（同じ ID で後続版に戻して再承認）にし、文献の記録は文献の要素に残す案内も維持する | 4 項目 × 2 状態 × 両モードの 16 件、文献と実験記録の消えた記録 | 判定と理由コードは変えない（詳細文だけ） |
| A-169 | (a) A-162 の追加検査は、集約（E で `aggregation` が mean、median、min、max）にだけ働く。非集約の記録の境界は A-158 の検査だけが判定する（責務の分離）。(b) `joint.items` の変異を通常の変異に加えた。(c) 変異の試験基盤（`tests/test_mutants.py` の `MODULES`）に `test_audit11`、`test_audit12`、`test_wording168`、`test_a169` を含める。(d) 変異の再開記録（`tests/mutantlog.py`）: 末尾の改行がない既存ログに追記するとき行を連結しない、深く壊れた JSON 行で `RecursionError` にならない、`elapsed` と `timestamp` の欠落した記録を再利用しない。(e) (a) の対象を S の集約などへ広げても判定は変わらない（対象外の記録では `aggregate_feasible` が恒等で、残る条件は A-158 の検査がすでに保留にしている）。後回しの候補は E の集約だけで、`members_of` は single の記録だけを取るので、候補が A に戻る順序は判定を変えない（P1B1-NUMERIC §19.4） | A-158 の 2 変異と A-162 の 2 変異、`joint.items` の変異（A-169）をすべて維持（削除・期待値の緩和なし）。正常対照 E3 の `n_eval=1000`、E5 の seed=5、E2 も厳密な 50.1 | 全変異の実行は Windows 側の公式実行 |

**再現と同一性（三段階）**: `tests/repro_audit13.py` は 1,348 条件（A-165 288、A-166 292、A-167 608、A-168 88、A-169 72、両モード、正常対照を含む）。6962e0e で成立 960（誤 ready 896: A-165 224、A-166 208、A-167 464。停止理由の欠落 64: A-168。過剰な保留 0、拒否 0、構築失敗 0。A-169 は変異だけで成立 0）、修正後 0。同じ生成手順、同じ科学的入力と登録簿は 1,348/1,348、承認まで含めた完全な同一入力は 0（承認が束縛する規則版が違う）。既存の対照 2,436 件（P1a 287 + P1b-1 2,149）は期待値・構築・名前の変更 0 件。追加の対照は 170 件（P1B1-2150〜2319。A-165 30、A-166 42、A-167 46、A-168 40、A-169 12。期待値は各項目の要求から手で書いた）で、既存と合わせて 2,606 件（P1a 287 + P1b-1 2,319）。旧入力の再生: 6962e0e で ready の 1,116 件（誤 ready 896、正常 220）は新しい評価器ですべて ready ではない（`approval_impact_pending`）。


### 13.25 第 13 回独立監査の変更（A-170〜A-175）

基準コミット `8391b8b`。理由コードの追加・削除・重大度の変更はない。版は評価器 `p1b-1.13`、数値規則 `ref-numeric-12`（入力 `refeval-input/3`、結果 `refeval-result/3` の形と版は変わらない）。規則版の擬似項目が変わるので、8391b8b の承認は新しい保証を自動では満たさない（`tests/legacy12/`、`tests/test_audit13.py` の `EarlierApprovals`）。変更は `refeval/evidence.py`（`related_aggregates`、`check_competition`、`check_literature` と `_mate_primaries`、`joint_with_set`、`check_registry`）と `tests/mutantlog.py`。

| 項目 | 内容 | 保証する範囲 | 保証しない範囲 |
|---|---|---|---|
| A-170 | 非束縛集約の丸め境界。A-114、A-135、A-143 の検査を統合し、関連集合 A の再計算可能な集約（mean、median。max、min は正確な点）について、束縛先と無関係に確定した丸め境界を報告する。`related_aggregates` は算術的不成立に加え確定した境界も返し、`aggregate_boundary` が構成実行の件数と再計算を確かめる。束縛先の集約の境界は `group_statistic` の検査が従来どおり報告する | accuracy、n_eval=1000、2 群 k=2、mean と median と max と min、50.5% と 49.5%、G1 が `nearest_even`・G2 が `nearest_unspecified` とその逆、G2・G1・単一実行のどれを束縛しても `numeric_rounding_boundary`、構成実行の退役、記録順、両モード。正常対照（両群 `nearest_even`、内部値 50.1%）は ready のまま | 束縛した max・min の集約が `group_statistic` で持つ `numeric_selection_undisclosed`（既存）は変えない |
| A-171 | 同一観測の孫引きに残る原典参照。同じ study、version、locator、statistic_role の `secondary_citation`（同一観測）の別の記録が `cited_primary` で名指しする原典を、束縛先が別の記録でも数値検査（原典との矛盾、件数、丸め境界）から失わない（`_mate_primaries`）。原典は生きていて現行の版・ダイジェストで、`primary_text`、到達可能で、同じ測るもの・条件であること。引用先の資格、印刷精度（A-106）、確認記録、k、同一 locator の規則は別の記録から昇格させない。原典参照がどの記録にも無い場合は要求しない。A-153、A-166 の正式訂正と `withdrawn_by_source` の除外は維持 | 構成 A（S1・S3 の n_eval=5000、10000、S2 の 2500、原典 S4 を置く場合）と構成 B（74.84% `nearest_unspecified`、原典 74.845% exact）、S3 を束縛する・S1 を束縛する・S3 を退役する、記録者 2 種類、両モード。件数の一致、正式撤回、矛盾のない原典参照は ready のまま | 原典の内容の確認と、原典参照のない孫引きの一般的な強制は含まない |
| A-172 | 条件間の集合全体の共通値。本文が区別していない別観測の条件を持つ記録について、対ごとの一致だけで全体の一致を認めない。`joint_with_set` は、束縛先と必須の記録が一つの値になれても、未確認の条件の別観測すべてと同時には一つの値になれない場合、その記録を `numeric_condition_unreviewed` にする（`facts.can_all_equal`。算術だけで、分母の列挙はしない）。A-140、A-145、A-154 の共通値検査と整合する | accuracy、異なる RUN と seed の 3 実行、表示 50% `nearest_even`、n_eval 202、206、10403、条件 A、B、B の束縛先 A と B、条件 A、B、C、条件がすべて A（A-140）、4 条件項目、順序、`none` と `preselected_run`、退役した記録、両モード。10403 を 10404 にした場合、本文が条件を示して競合から外す場合、開示済み実行群（A-159 と A-167 の除外）は ready のまま | 同一性が不明な記録（seed が同じなど）は既知の別観測ではないので、集合の競合に数えない（下の残課題） |
| A-173 | 正式訂正・撤回による過剰保留。`check_registry` の mates と A-161 の n_eval の比較対象から、正式訂正で置換された旧記録（終端が active）と、`withdrawn_by_source` で正当に撤回された文献記録を除く。通常の退役（`duplicate_registration` など）と、実験記録を `withdrawn_by_source` で退役する場合は従来どおり保持し、撤回を自己実験に適用しない | 構成 A（F1 の per_class、E3 を E6 へ正式訂正、E2 と E4 の重複退役。f1、precision、recall、`none` と `preselected_run`）と構成 B（S4 の `withdrawn_by_source`、S3 の重複退役、S4 の n_eval 2500 と値 60.00% exact）、記録者、順序、両モード。S4 のない入力と最初から訂正後だけの入力は ready。件数が変わらない訂正、通常の退役、実験記録の撤回は保留のまま | 撤回の正当性（文献の出所）の確認は含まない |
| A-174 | `observation_relation` は 1 つの測定条件の中でだけ問う。`another(g, h) = g.measure != h.measure or observation_relation(g, h) == "distinct"` を `unknown_conflict` と A-154 の対の検査の 2 箇所に使い、別の条件の記録を `unknown`・同じ run_id・seed・protocol を理由に競合から免除しない。A-159（明示された別条件の除外）が先 | accuracy、n_eval=1000、E3 の setting が B、`unknown`、`not_applicable`、本文が条件を示さない形と示す形、E3 を RUN-3 にする形と E2 と同じ RUN-2・seed にする形、E2 を setting C にする形、選択 `none` と `preselected_run`、順序、退役した記録が A に残る場合、両モード。値が両立する場合、本文が A を示し E3 が B の場合、同じ条件の記録は従来どおり | 両立する値の一致を要求しない。同じ測定条件の中の `unknown`・`same` は従来どおり（A-142、A-167）。A-172 の `joint_with_set` は既知の別観測に限る（下の残課題）。同一性は推定しない（`A174-DESIGN-NOTE.md`） |
| A-175 | 変異の再開記録（`tests/mutantlog.py`）の `_usable_extras` は、`elapsed` が `10**400` の整数のとき `math.isfinite` の `OverflowError` で再開が止まる。利用できない記録として扱い、次の正常な記録を読み進める。A-169 の末尾改行、深い JSON、timestamp・elapsed の欠落の修正は維持。既定 900 秒は変えず、時間切れは検出に数えない規則と環境変数 `REFEVAL_MUTANT_TIMEOUT` は維持 | `10**400`、負、真偽値、文字列の `elapsed` を持つ行の後の正常な記録の再利用（`tests/test_mutant_infra.py`） | 全変異の実行は Windows 側の公式実行 |

**A-174 の保証範囲の判断**: 監査人の限定実験（該当 2 箇所で `g.measure != h.measure` または同一測定内で distinct）を無条件には採用せず、範囲を次のように決めた。`unknown_conflict` では g が束縛先の条件と異なり h が束縛先の測定を持つので条件は常に真（関係を問わない）。A-154 の対の検査では、g、h がどちらも別の条件のとき、条件が違えば別観測、同じ条件なら従来の関係を使う。Claude の案（`!= "same"`）は `unknown` の 40 件だけを解消し、E3 が E2 と同じ run_id・seed を持つ追加の 64 件が残る。`g.measure != h.measure` だけでは、同じ別条件の別実行の対が集合で共通値を持たない形（束縛先の条件の E4 80、別条件の E2 49.9 と E3 50.1）を落とす。いずれも変異として固定した。明示された別条件は A-159 が先に除く。本文が条件を示し記録が確認できない形（A-163）は従来どおり。

**A-172 の残課題（未対応のまま記録する）**: 3 記録の集合で、2 記録が束縛先と同じ測定で seed が同じ（同一性が不明）、1 記録が別の条件という形は、`joint_with_set` が「既知の別観測」だけを数えるので ready のままになる（`tests/test_audit13.py` の `test_the_set_of_a172_keeps_its_scope_of_known_other_observations`、seeds (1, 1, 3)）。`cross` を `another` にしても既存の対照は不変だが、A-172 の裁定（同一性が不明な記録を別観測としない）を逆にするので採用していない。この 3 記録・同一性が不明の条件間の形は、第 14 回監査の判断を待つ。

**前の節の訂正**:
1. §13.24 A-167「同一性が不明な記録は競合の相手にならない」は、**同じ測定条件の中**の規則である。別の条件の記録には適用しない（A-174）。
2. §13.23 の A-161（n_eval の比較）と A-166（退役した記録の制約）は、正式訂正で置換された旧記録と `withdrawn_by_source` で撤回された文献記録を比較対象に入れない（A-173）。通常の退役の制約は変わらない。
3. §13.24 A-166・A-153 の「原典参照の検査」は、同一観測の別の記録が持つ原典参照にも及ぶ（A-171）。引用先の資格と精度は束縛した記録自身のものだけを使う。
4. §13.24 A-114・A-135・A-143 の「関連する集約の算術的不成立の報告」に、確定した丸め境界を加えた（A-170）。
5. 数の訂正（P1B1-NUMERIC §20.5）: 第 12 回の最終状態の v2 は Windows の実測で 610/610（§19.5 の「見込み」を実測に置き換える）。変異の基準は 533 試験（実測）。

**再現と同一性（三段階）**: `tests/repro_audit14.py` は 1,026 条件（A-170 188、A-171 186、A-172 400、A-173 102、A-174 150、両モード、正常対照を含む）。8391b8b で成立 528（誤 ready 464: A-170 104、A-171 110、A-172 136、A-174 114。停止理由の欠落 2: A-171。過剰な保留 62: A-173）、修正後 0（入力の拒否 0、構築失敗 0。両版とも）。同じ生成手順 1,026/1,026、同じ科学的入力と登録簿 1,026/1,026、承認まで含めた完全な同一入力 0/1,026（承認が束縛する規則版が違う）。別々の入力は 818（1,026 条件のうち）。既存の対照 2,606 件（P1a 287 + P1b-1 2,319）は期待値・構築・名前の変更 0 件。追加の対照は 162 件（P1B1-2320〜2481。A-170 26、A-171 42、A-172 30、A-173 30、A-174 34。期待値は各項目の要求から手で書いた）で、既存と合わせて 2,768 件（P1a 287 + P1b-1 2,481）。旧入力の再生: 8391b8b で ready の 670 件（誤 ready 464、正常 206）は新しい評価器ですべて ready ではない（`approval_impact_pending`）。
