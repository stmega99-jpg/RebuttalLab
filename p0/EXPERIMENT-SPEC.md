# P0b 実験仕様（Windows 等での再現用）

P0b と補足測定（A-17〜A-20）の実験を、別の環境で再現するための記録である。実験用の製品コードそのものはコミットしない。差分と観測コードは `experiment-spec/` にある。

## 1. 構成

| 名前 | 内容 |
|---|---|
| E0 | `3336bbc40e1c17a8311598ad22426a64219aa220` の作業ツリーの使い捨てのコピー（変更なし） |
| E1 | E0 の `builder.py`、`verdict.py` に `E1.*.diff` を適用。出典の英文由来の拒否・降格を助言にする |
| E2 | E0 に `E2.*.diff` を適用。査読要求の英文由来の `scope_mismatch` を助言にする |
| E3 | E0 に `E3.*.diff` を適用（E1 と E2 の両方） |

E1〜E3 で E0 と異なるファイルは `builder.py` と `verdict.py` だけ。`claims.py`、`assertion.py`、`review.py` は E0 と同一。

作り方（各コピーで）: 基準のコミットを取り出し、`patch -p1`（または `git apply`）で `experiment-spec/E<n>.builder.diff` と `E<n>.verdict.diff` を適用する。差分は `--label a/<file> --label b/<file>`、改行は LF。適用後の sha256 が §6 と一致することを確認する。

## 2. 差分の内容（意味）

- E1（`builder.resolve` の `source_record` 分岐と `t_literature_value`）
  - `quote_confirms` の失敗、`quote_verdict` の矛盾・曖昧・位置不明、`source_conflict_detail` の競合を、拒否・降格にせず助言の種類にする（`quote_not_a_plain_measurement`、`split_contradictory`、`split_ambiguous`、`split_unlocated`、`source_conflict_<種類>`）。
  - 助言は、一致する確認が 1 つもないときだけ数える。降格（`metadata_matched`）は、構造の確認（`structural`）が空のときだけ。助言があれば `confirmed.machine` を空にし、`confirmed.advisory` に記録する。
  - ノート `source_text_advisory` を足す。`verdict.TABLE` に `generated_source_text_advisory`（provenance、REVIEW）を足す。
- E2（`builder.request_fit`）
  - 不一致で `scope_mismatch` を出さず、`request_fit["conflict"]` とノート `request_fit_conflict` に記録する。`verdict.TABLE` に `generated_request_fit_conflict`（completion、REVIEW）を足す。
- 変えないもの: `_scope_check`、`quantity_not_in_finding`、`value_not_in_source`、登録・統計・検索記録の検査、`review.py`、署名。

## 3. 観測の対象と時点

`experiment-spec/probe_run.py.txt`（実行の観測）。テストも期待値も変更せず、次の関数を包む（元の関数を呼んだ結果を使う）。

- `builder.render`: 呼び出しの後、元の `review.check` を同じ作業ディレクトリに呼び、次を記録する: 生成数、拒否の理由の集合、判定、旧定義の署名のみ残り（`signature_only`。分類は集計で `fail` と `review_required` から付け直す）、`fail` の理由、`review_required` の理由、呼び出しキー、助言の種類。
- `review.check`、`confirmation_gates.outcome`: 呼び出しごとの判定と提出可否。
- `unittest.TestCase.subTest`: ラベルの記録だけ。

助言の種類は、呼び出し直後の `builder/rendered.json` から読む: `L:`（`numbers[].confirmed.advisory`）、`R:`（`request_fit.conflict`）。

- 判定の分類（相互排他。`supplement_analyze.py` の `klass`）:
  - `ready`: `review.check` の判定が `submission_ready`。
  - `signature_pending_only`: 判定が `draft_only` または `blocked` で、`fail` が空、かつ `review_required` に、`independent_signature_required`、`reviewer_key_pin_required`、`legacy_attestation_ignored`、`*:primary_source_review_required`、`*:completion_manual_basis` 以外の理由がない。
  - `other_stop`: 上記以外の測定できた判定。
  - `undetermined`: 観測エラー、`check_error`、未知の判定。他とは別に記録し、成功に数えない。
- 旧定義の `signature_only`（`fail` が空で、上の 5 種類以外の理由がない）は、`submission_ready` でも真になる。P0b の既存の集計との比較のため、`supplement-p0b-results.json` に `old_signature_only` として残した。`old_signature_only_and_ready` は、旧定義が真で判定が `submission_ready` の件数。

## 4. 呼び出しの対応の規則

- キー = `<subTest のラベル>#<そのテスト内の同じラベルの何回目か（0 始まり）>`。ラベルは `repr((msg, sorted(params)))` で、`0x...` のアドレスは `0x` に置換し、subTest が入れ子なら ` / ` で連結する。subTest がなければラベルは空文字列（キーは `#0`、`#1` …）。
- 対応する呼び出し = 同じテスト ID と同じキー。
- 拒否→生成 = E0 で生成数 0、実験で生成数 > 0。
- 未到達 = E0 にあって実験にないキー。実験のみのキー（E0 になし）も数える（結果は 0 件）。

## 5. subTest の中断の扱い

- subTest の中で例外（`AssertionError`、`IndexError` など）が出ると、そのブロックの残りは実行されず、次の `for` の値へ進む。そのブロックで後に呼ぶはずだった `render` は「未到達」になる。
- subTest の外で出た例外は、そのテストの残りを止める。
- テストの結果は、subTest を含む最も重い結果（pass < skip < fail < error）。メッセージは最初のもの。
- 未到達の呼び出しは、A-19 のスナップショットと再生で別に観測した（実際のテスト結果とは別に記録）。

## 6. 実行環境

- OS: Linux、Python 3.11.15。不足した依存: `cryptography`、`regex`、`scipy`、`fitz`（PyMuPDF）、`reportlab`、`pyarrow`、`defusedxml`。このため E0 で error が 81、skip が 3、未測定（import 失敗）が 57 になった。Windows（実署名）では E0 の結果が異なる（利用者の確認: 939 ID、936 pass、3 skip）。差は `demotion-results.json` で、環境起因の暫定分類（A provisional）として扱った。
- 環境変数: `PYTHONDONTWRITEBYTECODE=1`、`PYTHONPATH=<コピー>/netguard`（ネットワーク遮断）、`HTTPS_PROXY`、`HTTP_PROXY` に使われないポート。`python -B`。
- 4 つの実験は並列に実行した（各約 115 秒、`test_builder` のみは約 150 秒）。

## 7. 実行の手順

`<P>` は観測コードのあるディレクトリ。コードの拡張子 `.txt` を外して保存する。

1. 実行の観測: 各コピー E0〜E3 で `python -B <P>/probe_run.py <コピー> <名前> <P>/results_<名前>.json`。
2. スナップショットの取得（A-19）: E0 で
   `PROBE_PATTERN=test_builder.py PROBE_SNAPSHOT_DIR=<P>/snaps PROBE_SNAPSHOT_TESTS=<ID 一覧ファイルのパス> python -B <P>/probe_run_snap.py <E0> E0 <P>/results_E0_snap.json`。
   `<P>/snaps` は存在する空のディレクトリ。実行後に `<P>/snaps/index.json` と、スナップショットごとのディレクトリ（`0000`、`0001` …）ができる。ID 一覧ファイルは `experiment-spec/test-ids-a19-13.txt`（§7.1）。
3. 再生: 各コピーで `python -B <P>/replay_run.py <コピー> <名前> <P>/snaps <P>/replay_<名前>.json`。E0 の再生が、1 の E0 の結果と全項目で一致することを確認する（一致しなければ `replay_mismatch`）。
4. A-17 のトレース: 1 件のテストだけのスナップショットを取る。E0 で
   `PROBE_PATTERN=test_builder.py PROBE_ONLY=<a17 の ID 一覧ファイルのパス> PROBE_SNAPSHOT_DIR=<P>/snaps_a17 PROBE_SNAPSHOT_TESTS=<同じファイルのパス> python -B <P>/probe_run_snap.py <E0> E0 <出力>.json`。
   `PROBE_SNAPSHOT_DIR` を指定したときは `PROBE_SNAPSHOT_TESTS` も必須（未指定だと `KeyError`）。ID 一覧ファイルは `experiment-spec/test-ids-a17.txt`。
   スナップショットは 4 つ（`0000`〜`0003`）できる。トレースの対象は 2 つ目の `0001`（キー `(None, [('metric', 'recall'), ('value', '74.8')])#0`）。各コピーで `python -B <P>/trace_run.py <コピー> <名前> <P>/snaps_a17 0001 <P>/trace_a17_<名前>.json`。
5. A-18 の対照: 各コピーで `python -B <P>/control_run.py <コピー> <名前> <P>/control_<名前>.json`。
6. 集計: `python -B <P>/supplement_analyze.py <P> <出力>.json`（入力は `results_E*.json`、`replay_E*.json`、`control_E*.json`、`trace_a17_E*.json`、`snaps/index.json`、`<P>` 直下の名前）。出力に A-21（入力ダイジェストの照合）と A-22（相互排他の分類）が含まれる。出力は `supplement-p0b-results.json` の本体になる。

### 7.1 ID 一覧ファイル（A-23）

`PROBE_ONLY` と `PROBE_SNAPSHOT_TESTS` が受け取るのは、**テスト ID の文字列そのものではなく、ID 一覧ファイルのパス**である。

- 形式: テキストファイル。1 行に 1 つのテスト ID（`<モジュール>.<クラス>.<メソッド>`）。
- 文字コード: UTF-8（BOM なし）、改行は LF。ASCII のみ。
- 読み方: `open(path, encoding="utf-8").read().split()`。空白（空行を含む）で区切るので、ID に空白を含めない。一覧にない ID は無視される。
- `PROBE_ONLY` は実行するテストを一覧のものだけに絞る。`PROBE_SNAPSHOT_TESTS` はスナップショットを取るテストを一覧のものに絞る。
- `PROBE_PATTERN` は発見するファイルのパターンで、`test_builder.py` を指定する（既定は `test_*.py`）。

13 テスト（A-19、`experiment-spec/test-ids-a19-13.txt`。この順序）:

```
test_builder.AuditB104to107.test_b104_a_condition_in_the_next_sentence_belongs_to_the_request
test_builder.AuditB104to107.test_b104_the_metric_words_in_every_spelling
test_builder.AuditB104to107.test_b106_a_dataset_in_every_notation_is_requested
test_builder.AuditB108to113.test_b113_a_measured_value_in_front_of_an_interval_or_a_comma_is_a_value
test_builder.AuditB12to16.test_b14_a_quotation_over_two_sentences_is_judged_by_the_sentence_with_the_value
test_builder.AuditB57to62.test_b58_the_attached_split_does_not_depend_on_spacing_notes_or_word_order
test_builder.AuditB5to7.test_b7_several_metrics_and_numbers_in_one_source
test_builder.AuditB73to78.test_b73_competing_values_through_the_pipeline
test_builder.AuditB73to78.test_b78_the_reason_of_a_refusal_is_kept_in_refusals_json
test_builder.AuditB79to84.test_b80_the_split_of_a_procedure_is_not_the_values
test_builder.AuditB79to84.test_b82_an_identifier_note_does_not_take_other_text_with_it
test_builder.AuditB96.test_b96_an_omitted_scope_or_a_short_quotation_does_not_drop_a_condition
test_builder.AuditB97to103.test_b103_a_value_in_front_of_ci_is_a_value
```

A-17 の対象（`experiment-spec/test-ids-a17.txt`）:

```
test_builder.AuditB5to7.test_b7_a_partial_number_or_another_metric_is_not_confirmed
```

必要な環境変数の一覧:

| 変数 | 使う場面 | 内容 |
|---|---|---|
| `PROBE_PATTERN` | 実行の観測、スナップショット | 発見するテストファイル。ここでは `test_builder.py`（観測の全体実行では未指定で `test_*.py`） |
| `PROBE_SNAPSHOT_DIR` | スナップショット | 出力先の空のディレクトリ |
| `PROBE_SNAPSHOT_TESTS` | スナップショット | ID 一覧ファイルのパス（`PROBE_SNAPSHOT_DIR` を指定したら必須） |
| `PROBE_ONLY` | A-17 のスナップショット | ID 一覧ファイルのパス（実行を絞る） |
| `PYTHONDONTWRITEBYTECODE`、`PYTHONPATH`、`HTTPS_PROXY`、`HTTP_PROXY` | すべて | §6 |

## 8. 集計の条件

- 結果の数え方は §3〜§5 の通り。拒否→生成の判定（`ready`、`signature_pending_only`）は、E0 と比べた変化で数える。
- 新たに提出可能: 実験（または再生）の分類が `ready` または `signature_pending_only` で、同じ呼び出しの E0 の分類と異なるもの。
- 入力ダイジェストの照合（A-21）: 各実験の再生の全行で、`input_digest`（取得時）と `input_digest_replay`（復元後に再計算）が一致すること。同じ（テスト、キー）について、4 つの実験の `input_digest_replay` が互いに一致すること。不一致、欠落、キーの重複、再生のエラーは、測定成功に数えず、個別に報告する。
- 再生の成立: 復元した作業ディレクトリのファイル名と内容の sha256 がスナップショット時と一致し、E0 のコードでの再生結果が E0 の実行結果と一致すること。

## 9. 実験ファイルのダイジェスト（sha256、LF の内容）

`3336bbc` のファイル（E0）:

| ファイル | sha256 |
|---|---|
| `builder.py` | `d822ba667ed105259bc855deccc3b471504190a46bc9dacb31c7065f70a42b5d` |
| `verdict.py` | `71b0cceee29b06e130bc4fa5b690b4ce4141eb6b103cce1c8f68a48397ac19b8` |

適用後のファイル:

| ファイル | sha256 |
|---|---|
| E1 `builder.py` | `090edbd5b2ed47ed054949f28bc670d6d12d4cf9c1b42d704374932e4f8d96d4` |
| E1 `verdict.py` | `7b5a9704a5c38d9d2255612721640b226f3003953a39749be252130d3dd6bb6d` |
| E2 `builder.py` | `d8ec566d7f31e4a78be507d5731ba7c3ed65d8068f857c905e4c92516c5da154` |
| E2 `verdict.py` | `d0f7afa40ad16ef06d70e0b50b4b7635b61e6c4a962fd5639dcf3f808d525947` |
| E3 `builder.py` | `7cb3a21660990099e2391a175614bfadb50fd82dfcaef474416320605648620f` |
| E3 `verdict.py` | `e941a8f8a0afd9c777ff6e38e7e223cea6beb992b80d845d2cc341c0db502bc9` |

`experiment-spec/` のファイル（`supplement-p0b-results.json` の `digests.spec_files` にも同じ値がある）:

| ファイル | sha256 |
|---|---|
| `E1.builder.diff` | `af1fdd8d7d7e8afe27052fe54156e720a07db8a4a4cb33ca41927ccccb72affc` |
| `E1.verdict.diff` | `da0c61497f1ff2d13ef0eb81433158db1e7250fd00e1116f324e622c0c0e2e85` |
| `E2.builder.diff` | `dbc2e47bd285ede97c53068ce27305263d9c0ed5e34ab085b1c8908231334679` |
| `E2.verdict.diff` | `843a5ac60dbd1eb43dd1951381f54dafe302e218674bf891962d14e1b3d074e2` |
| `E3.builder.diff` | `b0311b6bac576b85f1deb228eaa6f8b18ef3f9d34dc67174b357b7ce55d48c1c` |
| `E3.verdict.diff` | `7b3b03a21bb49b6ba15eab8c57a9cbe7c1703e321e4cc29de6c6239d46540ac8` |
| `probe_run.py.txt` | `6714d62572916550b45f8987520d946990d2503a52c95d091cf17a78a82ce754` |
| `probe_run_snap.py.txt` | `5edab2d6dd231750c6b9ef04387b912bd4b4356fe1aef8df5bd0ab53cc3c9829` |
| `replay_run.py.txt` | `e44b9765250ae7b58d05556295f9b0f07879db58b43b7131729102eef2a2b68b` |
| `control_run.py.txt` | `d73667542b7cae2d12daf4698afe4f0bae44771397ec9317c12891a4bd1337ba` |
| `trace_run.py.txt` | `b0dbbb245cd6cab5d22ef77b604c2563b3be831aed7bbe0e559f0bf76c2ffb00` |
| `test-ids-a17.txt` | `f6250e9821be80fa8e092e85a780e0fd281d1d620fd34f2e1af5da08a0fe7d5a` |
| `test-ids-a19-13.txt` | `ef260bd0e144764f84a108a74de529a04dcbd1902fe1540e719688497e69e131` |
| `supplement_analyze.py.txt` | `bb9b8c9d466085aa01e092b3406a8a17862b985f4700f76a497f8e0d6e4207b7` |

## 10. 含まれないもの

- P0b の集計スクリプト（`demotion-results.json` と `test-inventory.json` を作ったもの）は、このディレクトリに含まれない。その集計の定義は `DEMOTION-PROBE.md` にある。
- スナップショットの実体（作業ディレクトリの複製）は含まない。入力のダイジェストだけを `supplement-p0b-results.json` に残した。
- `probe_run.py.txt` は P0b の実行時のもの（補足でも同じものを使用）。
