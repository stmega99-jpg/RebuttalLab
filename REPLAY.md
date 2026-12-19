# 集計結果を原データから再確認する

ローカル出典の S1.json は [README](README.ja.md) のとおり案件に置く。計画・元データ・台帳は非公開の作業領域に保管し、照合に使うものだけを manifest.json で指定する。案件内の指示から自動的にファイルを開くことはない。ファイル名は manifest.json のあるフォルダを基準にし、区切りは / に統一する。親への移動、絶対パス、リンク、重複キーは使えない。

~~~powershell
python review.py check CASE --strict --replay PRIVATE/manifest.json
python review.py export CASE --strict --replay PRIVATE/manifest.json
~~~

独立確認用の packet にも同じ --replay を指定する。出典が複数あるときは S1、S2 のように一つの JSON オブジェクトにまとめる。照合結果が変わると以前の判定票は無効になる。照合のない出典は草稿に限り Unverified input と明記する。指定した照合に失敗したときは草稿でも停止する。

## 分割した会話の集計

~~~json
{"S1":{"plan":"plan.json","files":["sample.jsonl"],"ledgers":["trial/history.sqlite3","other/history.sqlite3"]}}
~~~

[study.py](STUDY.md) で用いた計画と入力ファイルを当時の順序で指定する。先頭の台帳は当該実行のもの。台帳は読み取り専用で開き、実行番号、登録と確認の順序、入力・計画・コード・結果のハッシュを照合する。指定したデータを再走査し、再計算した結果全体と保存値を比較する。再登録や台帳への追記は行わない。

追加の台帳は任意。同一内容のファイル一式について、順序が違っても探索・登録・確認の回数を数える。登録または確認が複数回なら multiple_study_runs を警告する。同じ計画の再計算も含む。別のシード・割当率・コードでの探索があれば、検証標本と重なる可能性を警告する。照合済みの確認側は Registered split と表記する。事前に未閲覧だったこと、時刻の真正性、指定外・削除済み台帳、別形式に変換されたデータの再利用は確認できない。

## 会話の単純集計

~~~json
{"S1":{"plan":"plan.json","files":["sample.jsonl"]}}
~~~

plan.json には wildchat.analyze の引数を記録する。最小例は次のとおり。語句、版、フィルタ、乱数シードなど実行時の条件を合わせる。会話データには JSONL または Parquet を使う。

~~~json
{"terms":["Example"],"dataset_version":"sample-v1"}
~~~

## 二値の比較

manifest.json は単純集計と同じ形式。計画には [stats_check.py](STATS.md) へ渡した比較の ID と設計を指定し、件数は含めない。

~~~json
{"family":"Example","planned_count":2,"comparisons":[{"id":"A","basis":"independent_samples"},{"id":"P","basis":"paired"}]}
~~~

JSONL は比較ごとに観測単位を一意にする。独立群などでは group と hit、対応ありでは同じ単位の a と b を真偽値で指定する。

~~~jsonl
{"id":"A","unit":"u1","group":"a","hit":true}
{"id":"A","unit":"u2","group":"b","hit":false}
{"id":"P","unit":"u1","a":true,"b":false}
{"id":"P","unit":"u2","a":false,"b":true}
~~~

観測行から件数と検定を再計算する。設計の独立性、観測の実在、比較の族の完全性は別に確認する。全方式で原データと記録の両方が整合するよう作られた場合は検出できない。外部の登録証明や第三者による追試とは区別する。

## 観測記録の表から作る（v2.2）

実験の観測記録（1行1観測単位）を CSV か TSV で保存すると、件数と照合用ファイルを同じ表から作れる。件数を別に転記しないため、転記の食い違いが起きない。

~~~powershell
python import_table.py observations log.csv --family Example --out replay-in
python stats_check.py replay-in/plan.json > S1.json
python review.py check CASE --strict --replay replay-in/manifest.json
~~~

列は `id`、`basis`、`unit` と、独立群なら `group`（a か b）と `hit`、対応ありなら `a` と `b`。真偽は true/false、yes/no、1/0。`observations.jsonl`、件数入りの `plan.json`、件数なしの `family.json`、`manifest.json`（既定の出典IDは S1、`--source` で変更）ができる。同じ比較で単位の重複、設計の混在、片方の群が空の比較は停止する。観測の実在や設計の独立性は確かめない。

## 登録時の記録を外部で照合する（v2.2）

台帳（history.sqlite3）は各行が前の行のハッシュを持つ連鎖で、作業領域の ID と研究 ID を全行に持つ。連鎖だけでは全行の作り直しを防げないため、次のどちらか（または両方）を信頼点として manifest.json に書く。

- `"registry"`：作業領域の外に置いた登録簿のフォルダ（`study.py` の既定は `~/.rebuttallab/registry`）。登録簿に残る行と台帳が一致しなければ `ledger_anchor_mismatch`（停止）。ここだけは作業領域の外を指すため絶対パスも使える。
- `"registration_sha256"`：登録時に表示される値を別の場所（メールの下書き、共同研究者、OSF など）に控えたもの。一致しなければ停止。

どちらもないときは `preregistration_local_only`（注記）で、台帳の内部整合しか示さない。署名や連鎖は時刻や閲覧歴を保証しない。v2.1 の台帳（連鎖なし）は受け付けないため、新しい作業領域で探索からやり直す。登録簿があれば、別の分割での探索がどれだけ検証単位と重なったかを件数で示す（`exploration_overlap`、要確認）。登録簿がないと重なりは分からないため `exploration_overlap_possible`（要確認）になる。
