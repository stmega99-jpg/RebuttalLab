# 構造化回答ビルダー（r5 試作）

English summary: `builder.py` generates rebuttal sentences from verified evidence through closed English templates (done, planned, existing in the manuscript, answered from the literature via Context.dev Scholar). A generated paragraph is bound to its claim, template and evidence digests. `review.py check` exempts it from the free-text screens only while that binding holds; a hand edit or a change to the evidence makes it free text again. Specification: `BUILDER-SPEC.md` (PR #2). This is a prototype: English only, CLI and JSON only, a development benchmark rather than the pre-registered evaluation.

## 使い方

1. 案件フォルダに `builder/evidence.json`（根拠の指定）と `builder/claims.json`（主張の指定）を置く。書式は `test_builder.py` と `eval_builder.py` の合成例を参照。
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

## 失効と矛盾

- 生成後に段落を1文字でも変えると `generated_text_edited`、根拠（実行記録、出力ファイル、原稿の範囲、出典記録、検索記録）か主張の指定か文型が変わると `generated_evidence_changed`。どちらも確認待ちで、段落は自由記述として検査される。
- 生成文同士で同じ対象・指標・範囲の値が違う場合、同じ要求に「計画」と「実施済み」がある場合、自由記述が生成文と別の値を述べる場合は `generated_contradiction`（停止）。
- 生成文の内容（根拠のハッシュ、数値、比較、範囲）は判定の対応表（`mapping["generated"]`）に入り、v2.2 の署名票の `mapping_sha256` で束縛される。

## 比較評価（`eval_builder.py`、`EVAL-RESULTS-builder.md`）

同じ合成案件（要求1つ、同じ根拠ファイル）を自由記述とビルダーで1回ずつ答え、正常5件と反例7件を比べた。開発者がビルダーと同時に書いた場面で、仕様の9節が求める事前登録の評価ではない。

| 方式 | 正常 | 人の確認なしで提出可 | 確認待ち | 誤拒否 | 反例 | 重大な誤通過 |
|---|---|---|---|---|---|---|
| 自由記述 | 5 | 0 | 2 | 3 | 7 | 0 |
| ビルダー | 5 | 4 | 1 | 0 | 7 | 0 |

- 自由記述の正常回答は、実行記録や出典と結び付ける判断の記入がないため、停止または確認待ちになる（記入すれば進む）。ビルダーの正常回答のうち文献の1件は、r4 の公開文献の独立確認（署名）が必要なため確認待ち。
- ビルダーの反例の扱いは、文型が誤った文を作れない（丸めの見かけの差、区間の重なり、反証0件）か、生成を拒否する（未登録の実行、候補の出典）か、束縛が外れて自由記述として止まる（手編集、根拠の変更）かのどれか。

## 保証の範囲と限界

- 保証するもの: 生成文の数値・単位・対象・比較の語が、現在の根拠と文型から決まる文と一致すること。手編集と根拠の変更で免除が外れること。
- 保証しないもの: 実験が行われたこと、出典が正しいこと、原典確認の記録が事実であること（人の記入）、科学的妥当性。
- 試作の制約: 英語の文型だけ。効果量の文型、同等性検定の文型、日本語の文型、確認表への拒否理由の表示、署名票の確認資料への生成文の対応表の追加は未実装。自由記述との矛盾検査は「対象名＋指標＋数値」の形だけを見る。
