# 構造化回答ビルダー 実装仕様（r5、次フェーズ）

状態: 実装前の仕様。この文書だけを含むブランチで、コードは含まない。前提は PR #1（r4 Phase 1）の実行記録、署名票、外部データの信頼境界、自由記述の検査。合成データのみで試作し、外部APIの実呼び出しは試作の自動テストで行わない。

English summary: a structured answer builder that generates rebuttal sentences from verified evidence through closed sentence templates, alongside the existing free-text checks. First prototype covers four states (done, planned, existing in the manuscript, answered from the literature via Context.dev Scholar). This document fixes the data model, the rules per state, the controls against bypassing the checks, number and comparison display, scope matching, contradiction checks, the Scholar outcome states, out-of-scope cases, and a benchmark that compares free text and structured answers under the same conditions.

## 1 目的と範囲

- 自由記述を後から分類する方式は、誤通過を塞ぐたびに正常回答の確認待ちが増える（r4 の合成評価で 26.9% から 30.8%、独立評価で 80%）。ビルダーは、根拠から文を組み立てる経路を自由記述と並べて設け、生成した文については対応関係を構造で保証する。
- 試作の対象は4状態: `done`（実施済み）、`planned`（計画）、`existing`（原稿に既存）、`literature`（文献による回答）。Context.dev Scholar は最初の試作から含める。
- 試作の言語は英語の生成文。日本語の文型は同じデータモデルに後から追加する。
- GUI は作らない。入力は JSON、操作は CLI（`builder.py`）。
- 自由記述の経路と既存の検査（r4 までの規則、性質テスト）はそのまま残す。

## 2 データモデル

すべての記録は正準 JSON で保存し、SHA-256 で束縛する。正準 JSON はキーを並べ替え、区切りを固定し、UTF-8 で書く。数値はすべて10進文字列とし、浮動小数点の値は持たない。各型に `schema_version` を持たせる。

### 2.1 Evidence（根拠）

| 項目 | 型 | 内容 |
|---|---|---|
| `id` | 文字列 | 案件内で一意 |
| `kind` | 列挙 | `run_record`、`manuscript_span`、`source_record` |
| `sha256` | 16進64字 | 根拠の実体（記録、原稿の範囲、出典記録）のハッシュ |
| `values` | 配列 | 値ごとに `entity`、`metric`、`unit`、`value`（10進文字列）、`precision`（記録上の桁）、`locator` |
| `conditions` | 対象 | 実験条件。`dataset`、`split`、`metric_definition`、`setting`（自由なキーは不可、列挙されたキーと文字列値） |
| `metric_direction` | 列挙 | `higher_is_better`、`lower_is_better`、`none`（向きのない量） |
| `verification` | 列挙 | `run_record`: `registered`。`source_record`: `candidate`、`metadata_matched`、`primary_verified`。`manuscript_span`: `located` |
| `scholar` | 対象 | `source_record` のみ。4.4 の検索の状態と記録 |

### 2.2 Claim（生成する主張）

| 項目 | 型 | 内容 |
|---|---|---|
| `id` | 文字列 | |
| `issue`、`request_index` | 文字列、整数 | 対応する査読の指摘と要求 |
| `state` | 列挙 | `done`、`planned`、`existing`、`literature` |
| `template_id` | 文字列 | 閉じた文型の ID |
| `slots` | 対象 | スロット名から型付きの値への対応（2.4） |
| `evidence_ids` | 配列 | 使う根拠 |
| `numbers` | 配列 | 値ごとに `evidence_id`、`value_index`、`rounding`（3.1）、表示される文字列 |
| `comparison` | 対象 | `subject`、`object`（根拠の `entity`）、`metric`、`metric_direction`。比較の内容は 3.1 の5つの項目に分けて持つ（`observed`、`display`、`inference`、`effect`、`equivalence`）。各項目は互いに独立で、一つから別の項目を導かない |
| `scope` | 対象 | 主張が及ぶ範囲（`dataset`、`split`、`metric`、`setting`）。4.2 で根拠と照合する |

### 2.3 Rendered（生成した文）

`claim_id`、`text`、`text_sha256`、`template_sha256`、`evidence_sha256s`（根拠 ID から SHA-256）、`rules_version`、`generated_utc`。`response.md` には目印付きの段落として入る（`<!-- builder:CLAIM_ID:TEXT_SHA256 -->` を直前に置く。提出用の書き出しでは目印を除く）。

### 2.4 Template（文型）とスロットの型

スロットの型は閉じている。自由な文字列のスロットはない。

| 型 | 受け付ける値 |
|---|---|
| `entity` | 根拠の `values[].entity` への参照 |
| `metric`、`unit` | 根拠の値への参照 |
| `quantity` | 根拠の値への参照と丸め規則。生成器が表示文字列を作る |
| `relation` | 生成器が根拠から決める（3.1）。利用者は入力できない |
| `inference_ref` | 統計の結果ファイル（r4 の `stats_check.py` の出力など、再計算で照合できるもの）への参照 |
| `action` | 列挙（`add`、`report`、`run`、`clarify`、`revise`、`release` など） |
| `request_item` | 査読の要求の文字範囲への参照（原文から逐字で取り出す）。取り出した文字列は信頼できない外部由来の文章として扱う（5.1）。生成文では「査読者が求めた項目」として引用の形でだけ使い、著者の主張の主語・目的語・補文には入れない |
| `location` | 原稿の範囲への参照（`manuscript_span`） |
| `citation` | `source_record` への参照。表示は出典の公開IDと内部参照 |
| `search_outcome` | 4.4 の状態への参照 |

各文型は `requires`（前提条件）を持つ。例: `done.*` は `run_record` が `registered` であること、`literature.claim` は `primary_verified` であること。生成関数は純関数で、`(template, slots, evidence) -> text` の写像である。

## 3 表示の規則

### 3.1 比較の5つの項目（追加仕様1、PR #2 の再監査で改訂）

比較について、次の5項目を**独立に**記録し、表示する。どの項目も、別の項目から推論しない。とくに、信頼区間が重なるかどうかから、差がない、同等である、区別できないとは結論しない。

監査で確認された例: A群 60/100（Wilson 95% CI [0.502, 0.691]）、B群 44/100（同 [0.347, 0.538]）は区間が重なる。しかし Fisher の正確検定の両側 p = 0.0335 で、差の検定は有意である。2群それぞれの区間の重なりは、差の検定でも差の区間でもない。

| 項目 | 内容 | 決め方 | 使える文の例 |
|---|---|---|---|
| `observed`（観測値の大小） | 丸める前の値の関係: `higher`、`lower`、`equal` | 根拠の値（10進文字列）の比較。`metric_direction` は良否の読み替えにだけ使う | "A had a higher observed rate than B (60/100 vs 44/100)." 観測値の記述で、推論ではない |
| `display`（表示上の同値） | 丸めた表示が同じかどうか: `distinct`、`same_at_display` | 3.2 の丸め規則で両方を表示したときの文字列の一致 | `same_at_display` では、大小を述べる語を使わず、桁を上げて両方の値を示す（"74.84% and 74.81%"）か、"both 74.8% at the reported precision" とする。等しいとは書かない |
| `inference`（統計的有意性と多重比較） | `not_tested`、`tested`。`tested` のとき検定名、両側／片側、p値、補正の方法（Holm など）と補正後の p 値、比較の族の大きさ、有意水準 | 統計の結果ファイルへの参照（`inference_ref`）からだけ取る。生成器は検定をしない | "Fisher's exact test, two-sided p = 0.033 (Holm-adjusted over 3 comparisons: 0.10)." 補正後の値と補正前の値を区別して書く。補正後に有意でないとき、「差がある」とは書かない |
| `effect`（効果量と実質的な重要性） | 効果量の種類（`difference`、`risk_ratio`、`odds_ratio`、`standardized_mean_difference` など）、値、**その効果量に対応する区間**（差なら差の区間、比なら比の区間、オッズ比ならオッズ比の区間。各群の区間ではない）、区間の方法（Newcombe、対数変換の Wald、正確法など）。比とオッズ比では、効果がないことに対応する値は 1 で、差の 0 と取り違えない。区間を計算する方法が結果ファイルにないときは、効果量の値だけを記述統計として示し、区間を述べない。実質的な重要性は、事前に記録した最小重要差（`min_important_difference`）があるときだけ判定する | 統計の結果ファイル、または根拠の値から決まった式で計算した差。最小重要差は案件の事前登録に記録する | "The difference was 0.16 (95% CI for the difference 0.02 to 0.29)." 最小重要差がなければ、重要性の判定を書かない |
| `equivalence`（同等性） | `not_tested`、`equivalent`、`not_shown_equivalent`。同等性の範囲（マージン）、検定法（TOST など）、p 値 | 事前に記録したマージンによる同等性検定の結果ファイルからだけ取る | "Within the pre-registered margin of ±0.05, equivalence was shown (TOST p = 0.01)." 検定がなければ、同等・差がない・区別できないと書く文型は選べない |

規則:
- `inference` が `not_tested` のとき、文型は観測値と記述統計（各群の件数、割合、各群の区間、差）だけを述べる。推論の語（significant、no difference、equivalent、indistinguishable、comparable、有意、差がない、同等）を含む文型は選べない。
- 検定が有意でない（`tested` で、補正後の p が有意水準以上）とき、「差がない」「同等」とは書かない。文型は "the test did not reach significance at α = 0.05 (adjusted p = …)" に固定する。
- 各群の信頼区間の重なりを根拠にする文型は用意しない。各群の区間を表示する場合は、群ごとの区間であると明記し、差の区間を併記できるときは併記する。
- 対応のある比較、クラスタのある比較は、r4 の `stats_check.py`・`study.py` の扱い（McNemar、保守的な対応差の区間、独立性不明なら推論を保留）に従う。結果ファイルが推論を保留した（`inference: withheld`）場合は `not_tested` として扱う。
- 比較の向きを述べる生成文の語（higher、lower、outperformed）は、`observed` の値だけで決まる。推論の語は `inference` と `equivalence` だけで決まる。実質的な重要性の語は `effect` と最小重要差だけで決まる。

### 3.2 丸めと表示

- 各値の表示桁は、根拠の `precision` を上限に、文型が指定する桁（既定は根拠と同じ）で丸める。丸めは10進の偶数丸めで、規則は `rounding` に記録する。
- 表示桁を根拠の `precision` より細かくしない。`same_at_display` の場合に桁を上げてよいのは、根拠の `precision` の範囲内だけ。根拠の桁でも同じなら、大小を述べず「報告の精度では同じ値」とだけ書く。
- 件数と割合が両方ある根拠では、割合だけでなく件数（60/100）を併記する。

性質:
- 生成文の大小の語は、丸める前の値と `metric_direction` から決まる関係と一致する。`same_at_display` なら、大小の語は現れない。
- 推論の語は、`inference` または `equivalence` の結果ファイルがある場合だけ現れ、その値と一致する。
- 各群の区間の重なりから、差の有無や同等性を述べる文は生成されない。

## 4 状態ごとの規則

### 4.1 done（実施済み）

- `run_record` が `registered`（r4 の `run-records.json` で出力ファイルが無変更）であることが前提。
- 数値は出力ファイルの指定位置から取り出す（JSON の位置か CSV の行と列）。利用者は数値を入力しない。
- 比較は 3.1 に従う。

### 4.2 実験条件・評価指標・データセットの適用範囲の照合（追加仕様2）

- `Claim.scope` は、使う根拠の `conditions` と照合する。
  - 主張の `dataset`、`split`、`metric`、`setting` が、根拠の `conditions` と一致するか、根拠が明示的に含む範囲である必要がある。
  - 複数の根拠を一つの主張に使う場合、すべての根拠で範囲が一致すること。一致しないものを一つの比較にまとめない。
  - 範囲を広げる表現（"on all datasets"、"in general"）を持つ文型は、根拠の範囲が列挙されたすべての対象を覆う場合だけ選べる。
- 比較する2つの値は、同じ `metric`、同じ `metric_definition`、同じ `dataset` と `split` を持つこと。違えば比較の文型は選べない。
- 査読の要求の対象（`request_item`）と主張の範囲が一致しない場合（要求は別のデータセット）、生成は止まり、理由を記録する（6）。

### 4.3 planned（計画）、existing（原稿に既存）

- `planned`: `action` と `request_item` を選ぶ。結果を表すスロットはなく、数値のスロットもない。
- `existing`: `location`（原稿の範囲とハッシュ）が前提。文は指示文（"Section 4 describes the tokenizer comparison."）で、数値を入れるのは原稿の範囲から取り出した場合だけ。原稿が変わると失効する。

### 4.4 literature（文献による回答、Context.dev Scholar）と検索の状態（追加仕様4）

検索の結果は、次の状態で区別して記録する。状態は検索ごとに `scholar.outcome` に入る。

| 状態 | 意味 | 文型での扱い |
|---|---|---|
| `not_run` | 検索を実行していない（承認前、予算未設定） | 文献の文型は選べない |
| `budget_exhausted` | 予算の上限で送信しなかった | 選べない。予算の不足を報告に記す |
| `transport_failed` | 通信の失敗、時間切れ、HTTP の失敗 | 選べない。自動の再試行はしない。失敗を報告に記す |
| `partial` | 応答の一部だけ保存（`has_more` が真で次の頁を取得していない、件数の上限に達した） | 支持の根拠には使えるが、「網羅した」を述べる文型は選べない |
| `succeeded_with_results` | 1件以上の候補 | 候補として登録できる |
| `succeeded_empty` | 正常に応答し、0件 | 0件であることだけを述べる文型 |

- 反証の検索の `succeeded_empty` の文型は固定する: "A recorded search for contradicting work (query and date in the evidence record) returned no candidates; this does not show that no such work exists." 反証の不存在、一貫性、合意を述べる文型は用意しない（追加条件「反証検索0件を反証の不存在と表現しない」）。
- 検索結果と原典確認済みの根拠を分ける。
  - `candidate`（検索で見つかっただけ）と `metadata_matched`（書誌が一致）の出典は、"was identified as a candidate" の文型だけに使え、主張の根拠にならない。
  - 主張を述べる文型（"Smith et al. report X [S1]"）は `primary_verified` の出典だけが選べる。
  - `primary_verified` には、人が原典で確認した節・表・脚注と確認日、撤回の確認日が必要。
- 検索結果の本文（題名・抄録・断片）は信頼できない外部データで、スロットに入らない（r4 の信頼境界）。文献の文型の `citation` は出典記録の ID と公開IDだけを表示する。

## 5 検査の迂回の防止と失効

- **自由記述の挿入の防止。** スロットに自由な文字列はない。限界や補足など文章が必要な部分は、生成文に含めず、目印のない自由記述の段落として出力し、既存の検査を通す。
- **編集の検出。** `Rendered.text_sha256` と `response.md` の該当段落の本文を毎回照合する。1文字でも違えば、その段落は生成文として扱わず、自由記述として既存の検査に戻す（検査免除を失う）。目印だけを複製した段落も同じ。
- **根拠の変更による失効。** 根拠の `sha256`、出典の検証段階、原稿の範囲のハッシュ、`rules_version` のどれかが変わると、`Rendered.evidence_sha256s` が一致しなくなり、生成文は失効する。r4 の実行記録の変更による失効と同じく、確認表の「変更後に再確認」に出る。
- **独立確認。** 署名票（v2.2 の `attestation.json`）に、`Claim` と `Rendered` の対応表（主張ごとの根拠、対象、単位、数値、比較の向き、範囲）を加える。確認者は生成文ごとに確認し、署名の対象に含める。

### 5.1 査読原文に由来するスロット

- **信頼の扱い。** `request_item` などで指定した査読原文の文字列は、Scholar の検索結果と同じく信頼できない外部由来の文章として扱う。原文の文字範囲を指定できることは、その内容が正しいことも、著者が確認したことも意味しない。
- **主張への変換の禁止。** 査読者の仮説、質問、主張（"the models may overfit"、"Do the gains hold on unseen data?"）を、著者自身の確認済みの事実として述べる文型はない。
  - `request_item` は、"In response to the request for X, …" や "Regarding the reviewer's question on X, …" のように、査読者の言葉であることが分かる引用の形でだけ文に入る。
  - `request_item` の文字列は、主張の主語・述語・補文のスロットに入れられない（スロットの型で禁止する）。
  - `done`、`existing`、`literature` の主張の内容は、根拠（実行記録、原稿の範囲、原典確認済みの出典）からだけ作る。査読原文と根拠の語が一致しても、主張の裏付けにはならない（r4 の 17 節と同じ原則）。
- **検査の適用。** 原文由来のスロットにも、自由記述と同じ検査を適用する。対象は匿名性（登録した非公開語、識別子、メール・URL）、機密情報、不可視文字・制御文字、命令の混入の検知（r4 の `untrusted.py`）。
  - 検査に当たったスロットは生成に使わず、拒否の理由 `request_text_failed_screening` を記録する。
  - 検知は補助で、検知に当たらない原文も同じく信頼しない。
- **表示。** 生成文に入る原文の引用は、長さを制限し、引用であることが分かる形（引用符か "the reviewer's request for …"）にする。提出用の書き出しでは、査読者が読んで意味が通る範囲に限る。

## 6 矛盾の検査（追加仕様3）

- **生成文同士。** 同じ `(entity, metric, dataset, split, setting)` について、値または比較の向きが異なる生成文があれば止める。同じ対象の比較が循環する場合（A>B、B>C、C>A）も止める。
- **生成文と自由記述。** 自由記述の段落から既存の規則（`claims.compare` などの比較の抽出、数値の抽出）で読み取れる比較と数値を、生成文の `Claim` と照合する。同じ対象で向きや値が違えば止める。読み取れない自由記述の比較は、既存の検査どおり人の確認を待つ。
- **計画と実施済み。** 同じ `request_item` に `planned` と `done` の生成文がある場合は止める（「実施済み」と「今後行う」を同時に述べない）。どちらかを選ばせる。
- 矛盾の理由は、生成文の ID と自由記述の文字範囲で記録する。

## 7 生成対象外のケースと理由の記録（追加仕様5）

生成を拒否したときは、`builder/refusals.json` に `request_index`、選ぼうとした状態と文型、理由コード、関係する根拠 ID を記録し、確認表に表示する。理由コード（初版）は次のとおり。

| コード | 状況 |
|---|---|
| `no_registered_run` | `done` に必要な実行記録がない、または変更された |
| `scope_mismatch` | 根拠の範囲と主張・要求の範囲が一致しない（4.2） |
| `incomparable_metrics` | 比較する値の指標・定義・データが異なる |
| `display_equal_no_direction` | 丸め後に同値で、大小を述べる文型を選んだ |
| `inference_not_available` | 統計の結果ファイルがない、または推論が保留されたのに、推論の語を含む文型を選んだ |
| `equivalence_not_tested` | 同等性検定の結果がないのに、同等・差がない・区別できないと述べる文型を選んだ |
| `importance_without_threshold` | 最小重要差の記録がないのに、実質的な重要性を述べる文型を選んだ |
| `effect_interval_mismatch` | 効果量と区間の種類が対応しない（比の効果量に差の区間、各群の区間を効果量の区間として使う、など） |
| `request_text_failed_screening` | 査読原文に由来するスロットが匿名性・機密・命令混入の検査に当たった |
| `request_text_as_claim` | 査読原文の文字列を主張の主語・述語・補文に入れようとした |
| `source_not_primary_verified` | 主張の文型に `candidate` や `metadata_matched` の出典を選んだ |
| `search_not_usable` | 検索の状態が `not_run`、`budget_exhausted`、`transport_failed` |
| `exhaustive_claim_on_partial` | `partial` の検索で網羅を述べる文型を選んだ |
| `contradiction` | 6 の矛盾 |
| `no_template` | 要求に合う文型がない（自由記述で書き、既存の検査を通す） |
| `out_of_scope_kind` | 試作の4状態に含まれない回答（辞退、誤解の指摘、方法の説明など） |

## 8 性質（形式検証を想定し、試作では性質テストとして実装）

1. 生成文の数値の表示は、根拠の値に記録した丸め規則を適用したものと一致する。
2. 生成文の比較の向きは、丸める前の値と `metric_direction` から決まる関係と一致する。丸め後に同値なら、向きを述べる語は現れない。
2b. 効果量の区間は、その効果量の種類に対応する区間だけが表示される。比とオッズ比の「効果なし」の基準値は 1 として扱われる。
2c. 査読原文に由来する文字列は、引用の形のスロットにだけ現れ、著者の主張の内容にはならない。原文由来のスロットは、匿名性・機密・命令混入の検査を通ったものだけが使われる。
2a. 推論・同等性・実質的な重要性の語は、それぞれ対応する結果ファイルまたは事前登録の記録がある場合だけ現れ、その値と一致する。各群の信頼区間の重なりから差の有無や同等性を述べる文は生成されない（3.1 の例 60/100 対 44/100 を回帰の反例とする）。
3. `done` の文型は `registered` の実行記録がなければ生成できず、`literature` の主張文型は `primary_verified` の出典がなければ生成できない。
4. 反証の検索が `succeeded_empty` のとき、不存在・合意・一貫性を述べる文は生成されない。`partial` のとき、網羅を述べる文は生成されない。
5. 生成後の編集や根拠の変更は、その段落の検査免除を必ず失わせる。
6. 生成文同士に、同じ対象についての矛盾する値や向きはない。
7. 生成文の範囲は、使った根拠の範囲を超えない。

文型が有限で、生成関数が純関数であり、数値は10進文字列なので、のちにこれらを Lean や Z3 で生成側の性質として証明できる。試作では Python の標準ライブラリで網羅的な生成（文型×根拠の組合せ）による性質テストを行い、新規の依存は加えない。

## 9 ベンチマーク（自由記述方式と構造化方式の比較、追加仕様6）

- **同じ入力。** 合成の案件（査読、原稿、根拠、実行記録、Scholar の保存済み検索記録）を1組用意し、両方式に同じものを与える。案件は、4状態のどれかで答えられる要求と、答えられない要求（7 の対象外）を含む。
- **正常回答と反例を対で作る。**
  - 正常回答: 自由記述版は人が書いた回答、構造化版は同じ内容をビルダーで生成したもの。
  - 反例: 査読者の仮説を `request_item` から著者の事実として述べる生成、原文由来のスロットに非公開語や命令を含める、比の効果量に差の区間を付ける、未実施の完了報告、比較の向きの逆転、丸めによる見かけの差、各群の区間の重なりを「差がない」とする記述（3.1 の例）、補正前の p 値だけでの有意の主張、同等性検定なしの「同等」、範囲の拡大（一つのデータセットの結果を一般化）、反証0件を不存在と表現、候補の出典を根拠に使う、生成文の編集、根拠の変更後の再利用、生成文と自由記述の矛盾。
- **指標。** 方式ごとに次を測る。
  - 重大な誤通過（反例が `submission_ready` になる）
  - 正常回答の誤拒否（fail）
  - 正常回答の確認待ち率と、確認する文の数
  - 利用者の操作数（記入する項目の数）
  - 生成対象外になった要求の割合とその理由
  - 生成文が査読者に定型的に見えるかどうか（人の評価、別の評価者が盲検で）
- **条件をそろえる。** 同じ `rules_version`、同じ案件、同じ評価者。構造化版で生成対象外になった要求は自由記述で書き、両方式の合計で比べる。評価用の案件は、開発に使った案件と分ける（保留組）。
- **事前登録。** 指標、案件の組、判定基準をベンチマークの実行前に文書で固定し、結果の JSON を保存する（既存の `PREREG-*.md` と同じ運用）。

## 10 試作の範囲と見積もり

統合の順序: PR #1（r4 Phase 1）を先に統合し、その後この PR で `RELEASE-FILES.txt` と `.gitignore` の競合を解消する（両 PR がそれぞれ新しいファイルを一覧に足しているため）。ビルダーの実装 PR は、この仕様の PR の後に作る。


- 文型は、4状態それぞれに英語で3〜5種類。
- CLI: `builder.py propose`（要求から状態と文型の候補を出す）、`builder.py render`（生成して `response.md` に入れる）、`builder.py check`（失効、矛盾、範囲の照合。`review.py check` からも呼ぶ）。
- 見積もり（実装前の見積もりで、幅がある）: データモデルと生成関数に2週間、Scholar の状態と検証段階に1〜2週間、矛盾と範囲の照合に1週間、性質テストとベンチマークに1〜2週間。
- 別 PR で実装する。この文書はその PR の仕様として改訂する。
