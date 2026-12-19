# 構造化回答ビルダー（r5 試作）

English summary: `builder.py` generates rebuttal sentences from verified evidence through closed English templates (done, planned, existing in the manuscript, answered from the literature via Context.dev Scholar). A generated paragraph is bound to its claim, template and evidence digests. `review.py check` exempts it from the free-text screens only while that binding holds; a hand edit or a change to the evidence makes it free text again. Specification: `BUILDER-SPEC.md` (PR #2). This is a prototype: English only, CLI and JSON only, a development benchmark rather than the pre-registered evaluation.

## 使い方

1. 実験のスクリプトが結果表（`"format": "rebuttallab-results-1"`、行ごとに `entity`、`metric`、`unit`、`value`、任意の `count`、`dataset`、`split`、`setting`）を出力し、そのファイルを `execution_record.py register` で実行記録に登録する。案件フォルダに `builder/evidence.json`（根拠の指定。結果表の行を `entity` と `metric` で選ぶ）と `builder/claims.json`（主張の指定）を置く。書式は `test_builder.py` と `eval_builder.py` の合成例を参照。
2. `python builder.py render RUN --insert` で文を生成し、`builder/rendered.json` に束縛を、`builder/refusals.json` に生成しなかった理由を書く。`--insert` を付けると、生成した段落を該当する指摘の回答の末尾に加える。
3. `python review.py check RUN` が束縛を検証する。束縛が成り立つ段落は自由記述の検査（完了報告、数値、主張の分類）から外れ、成り立たない段落は自由記述として検査される。`python builder.py check RUN` で束縛の状態だけを見られる。

## 試作の範囲

| 状態 | 文型 | 前提 |
|---|---|---|
| 実施済み | `done.value`、`done.comparison` | 登録済みの実行記録（r4 の `run-records.json`）。数値は出力ファイルの指定位置から取り出す |
| 計画 | `planned.action` | 行為は列挙値（add、report、run、clarify、revise、release、discuss） |
| 原稿に既存 | `existing.pointer` | 原稿の範囲とそのハッシュ。位置の表記は "Section 4" などの形だけ |
| 文献 | `literature.value`、`literature.candidate` | 出典記録、支持と反証の検索記録。主張は原典確認済み（`primary_verified`）の出典だけ |

- 査読原文は引用（`the request for "…"`）としてだけ入る。匿名性・命令混入の検査に当たる原文と、数字を含む原文は使わない。
- 比較は、観測値の大小と表示上の同値を分けて述べる。推論の語は、統計の結果ファイル（r4 の `stats_check.py` の出力で、根拠表にハッシュ付きで登録したもの）がある場合だけで、補正後の p 値が 0.05 以上なら "did not reach significance" と書く。区間の重なりから「差がない」とは書かない。
- 反証検索が0件なら、"this does not show that no such work exists" を必ず付ける。部分取得なら網羅でない旨を付ける。検索の状態（未実行、予算不足、通信失敗、部分取得、結果あり、0件）を区別し、未実行・予算不足・通信失敗では文献の文型を生成しない。

## 閉じた型と対応関係（PR #3 の独立監査 B-1〜B-4 への対応）

- **B-1 値と対象の対応。** どの値がどの対象・指標・単位・条件のものかは、登録済みの結果表の行が決める。ビルダーの指定は行を `entity` と `metric` で選ぶだけで、JSON の位置（pointer）は使わない。選ぶ順序を入れ替えても、文は結果表どおりの値を述べる。`count` がある行は、値が件数の割合と一致しなければ結果表ごと拒否する。文献の値も、出典記録（`S1.source.json`、根拠表でハッシュ付き、公開文献の署名の対象）の `values` 表から取り、その値が要旨か照合済みの段落に現れることを確かめる。
- **B-2 自由記述スロットの排除。** 対象は識別子（小文字・数字・`_`・`-`、32字以内）、指標と単位は `METRICS`・`UNITS` の表の鍵、位置は "Section 4"・"Table 2" の形、条件は識別子だけ。生成文の語は、文型の固定語、表の表示語、識別子、数値、査読原文の引用に限られる。表にない指標名や単位、空白を含む対象名は、結果表ごと拒否する（`invalid_results_file`）。
- **B-3 統計結果の照合。** 検定結果は、実行記録に登録した `stats_check.py` の出力だけを使う。引用できるのは次をすべて満たすときだけ（満たさなければ `inference_mismatch`）。
  - 比較する2行が割合の指標で件数を持つ。
  - 検定の a・b の件数が、主語・目的語の件数と同じ順序で一致する。
  - 比較IDが比較計画（`scope`）に含まれる。
  - 両方の値が同じ結果表から来る。
  - 検定の実行記録が同じ実行か、現在の内容（同じハッシュ）の結果表を入力として登録している。
- **B-5 統計結果の内容検証（再監査 afc0752）。** 登録済みの結果ファイルのハッシュは、登録後に変わっていないことを示すだけで、登録時点の内容が正しいことは示さない。ビルダーは、比較の族のすべての比較を件数から整数の正確計算で再計算する（独立2群は Fisher の正確検定、対応ありは正確 McNemar 検定）。Holm 補正も族全体から再計算する。
  - ファイルに書かれた p 値（p_holm、p_fisher_two_sided）は、有限で 0〜1 の範囲にあり、再計算値をその記載の桁で丸めた値と一致する場合だけ受け入れる。0.05 に対して同じ側にあることも条件。
  - 生成文には再計算値を示す。表示は、0.05 の前後が逆転しない桁数まで延ばす（0.04996 を 0.05 と書かない）。
  - 比較計画（scope）がない、族の比較が planned_count に満たない、または設計が再計算できない場合（独立性不明、クラスタ）は `inference_not_recomputable` を返し、推論を引用しない。記述統計の文型は使える。
- **B-6 検定と対象の意味的な対応。** 検定の実行記録は、結果表に加えて、登録済みの比較計画（`rebuttallab-comparison-plan-1`）を入力として読んでいる必要がある。比較計画には、比較IDごとに主語と目的語の対象ID、指標、単位、dataset、split、setting を記録する。計画の対象・指標・単位・条件が比較する2行と一致し、計画の比較IDの集合が検定ファイルの族と一致しなければ `inference_mismatch`。計画がなければ推論を引用しない。
- **B-7 文献の数値照合。** 出典の値は、人が値ごとに記録した確認（`primary_check.values`: entity、metric、value、locator、原典からの引用 quote）がある場合だけ、検証済みの主張になる。
  - quote は要旨か照合済みの段落の部分文字列であること。
  - quote には、その値が数値全体（符号、桁区切り、小数、% を含めて一致）として、その指標の語の直後（40字以内、間に別の指標の語や数値がない）に現れること。
  - 確認がない、または照合できない値は候補のままで、`literature.value` は生成されない（`source_not_primary_verified`）。値が原典に数値全体として現れない場合は `value_not_in_source`。
  - 部分一致（74.8 の中の 4.8、174.8 の中の 74.8）は数えない。複数の指標・数値を含む原典でも、指標と数値の取り違えを照合で止める。
- **B-4 特殊文字を含むパス。** Scholar の予算台帳は `Path.resolve().as_uri()` で読み取り専用に開く。"#"・"%"・空白を含む案件フォルダの回帰テストを加えた。
- **免除の条件の再点検。** 次の場合は免除されず、自由記述として扱う。いずれも回帰テストで確かめた。
  - 束縛が成り立つ段落を別の指摘に写した場合。
  - 同じ指摘に2回置いた場合。
  - `rendered.json` を書き換えて偽の記録を作った場合（再生成した結果と一致しないため）。
  - 免除された段落の隣の文（免除は段落単位で、隣の文は検査される）。
- **署名。** `generated_contradiction` は停止（fail）で、v2.2 の署名票（資料なしに作った偽の票を含む）では解けない。

## 失効と矛盾

- 生成後に段落を1文字でも変えると `generated_text_edited`、根拠（実行記録、出力ファイル、原稿の範囲、出典記録、検索記録）か主張の指定か文型が変わると `generated_evidence_changed`。どちらも確認待ちで、段落は自由記述として検査される。
- 生成文同士で同じ対象・指標・範囲の値が違う場合、同じ要求に「計画」と「実施済み」がある場合、自由記述が生成文と別の値を述べる場合は `generated_contradiction`（停止）。
- 生成文の内容（根拠のハッシュ、数値、比較、範囲）は判定の対応表（`mapping["generated"]`）に入り、v2.2 の署名票の `mapping_sha256` で束縛される。

## 比較評価（`eval_builder.py`、`EVAL-RESULTS-builder.md`）

同じ合成案件（要求1つ、同じ根拠ファイル）を自由記述とビルダーで1回ずつ答え、正常5件と反例12件（監査の B-1〜B-3、B-5、B-7 を含む）を比べた。開発者がビルダーと同時に書いた場面で、仕様の9節が求める事前登録の評価ではない。

| 方式 | 正常 | 人の確認なしで提出可 | 確認待ち | 誤拒否 | 反例 | 重大な誤通過 |
|---|---|---|---|---|---|---|
| 自由記述 | 5 | 0 | 2 | 3 | 12 | 0 |
| ビルダー | 5 | 4 | 1 | 0 | 12 | 0 |

- 自由記述の正常回答は、実行記録や出典と結び付ける判断の記入がないため、停止または確認待ちになる（記入すれば進む）。ビルダーの正常回答のうち文献の1件は、r4 の公開文献の独立確認（署名）が必要なため確認待ち。
- ビルダーの反例の扱いは、文型が誤った文を作れない（丸めの見かけの差、区間の重なり、反証0件）か、生成を拒否する（未登録の実行、候補の出典）か、束縛が外れて自由記述として止まる（手編集、根拠の変更）かのどれか。

## 保証の範囲と限界

- 保証するもの: 生成文の数値・単位・対象・比較の語が、現在の根拠と文型から決まる文と一致すること。手編集と根拠の変更で免除が外れること。
- 保証しないもの: 実験が行われたこと、出典が正しいこと、原典確認の記録が事実であること（人の記入）、科学的妥当性。
- 試作の制約: 英語の文型だけ。効果量の文型、同等性検定の文型、日本語の文型、確認表への拒否理由の表示、署名票の確認資料への生成文の対応表の追加は未実装。自由記述との矛盾検査は「対象名＋指標＋数値」の形だけを見る。
