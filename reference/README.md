# reference/ : 独立参照評価器（P1a、P1b-1）

製品本体から独立した全再評価器の骨格。標準ライブラリだけで動き、製品のモジュールを import しない。製品には接続していない。

版: 評価器 `p1b-1.13`、入力 `refeval-input/3`、結果 `refeval-result/3`、規則 `ref-rules-2`、数値規則 `ref-numeric-12`。**ready の意味**: この評価器版の扱う範囲で、与えられた入力のスナップショットと明示した前提の下で、必要な機械検査と記録上の承認条件が成立し、停止理由が残っていない。科学的真理、実験の実施、全結果の登録、原典の内容、本人性、統計的独立性、外部時刻、暗号署名、提出ファイルとの一致、製品での提出許可は含まない。参照評価器の判定は製品の提出ゲートではない。結果の `evaluation_scope` が同じ内容を機械処理できる形で持つ（`SPEC.md` §13.15）。

| ファイル | 内容 |
|---|---|
| `SPEC.md` | 仕様（入力スキーマ、四つの状態、承認と失効、科学的主張の外枠、テンプレートと数値、停止理由の語彙、実装済みと未実装の不変条件、P1b の課題） |
| `P1B1-NUMERIC.md` | P1b-1（数値と根拠の結び付き）: 監査 A-49〜A-70 と裁定 D-1〜D-16 への対応、判定表、移行の集計、保証範囲、上限 |
| `AUDIT-A24-A35.md` | 独立監査（Windows、3bf18af）の指摘 A-24〜A-35 への対応記録（反例の再現結果、修正の要点、既存対照の変更の有無） |
| `AUDIT-A44-A48.md` | 独立再監査（Windows、7b380e6）の指摘 A-44〜A-48 への対応記録 |
| `AUDIT-A36-A43.md` | 独立再監査（Windows、ee00188）の指摘 A-36〜A-43 への対応記録（反例の再現結果、履歴入力の保証範囲、既存対照への影響） |
| `ATTRIBUTE-MIGRATION.md` | 暫定の属性と正式 7 属性（F1〜F7）の対応、`science.py` に埋め込まれた属性名の一覧、移行計画、P1b の必須反例 |
| `CONTROLS.md` | 合成対照の、手作業で確定した期待と実測（`tests/gen_controls_md.py` で生成。最新であることを試験が確認する） |
| `refeval/` | 実装。`vocab.py`（閉じた語彙と規則表）、`schema.py`、`canon.py`、`render.py`、`science.py`、`approval.py`、`evaluate.py`、`numeric.py`、`facts.py`、`evidence.py`、`document.py`、`legacy.py`、`p1a/`（`ba88e28` の凍結複製。旧入力の閲覧用） |
| `tests/` | 標準ライブラリの `unittest`。`controls.py` が P1a の 287 対照、`controls_p1b1.py` が P1b-1 の追加対照、`legacy/` が P1a の凍結した対照と試験（v2 とは別に集計: `python -B -m tests.run_suites`）、`repro_audit1.py` が第 1 回独立監査の反例（`python -B -m tests.repro_audit1`。監査した版と修正後の両方で動く）、`repro_audit2.py` が第 2 回の反例（5a23fb0 と修正後の両方で動く）、`repro_audit3.py` が第 3 回の反例（c8bd0da と修正後の両方で動く。`python -B -m tests.repro_audit3`）、`test_audit3.py`（分母 1〜1000、登録順序とモード、訂正の履歴、確認・承認の時刻）、`repro_audit4.py`（補足指示 DOTS、A-101〜A-106 の反例。c8bd0da と修正後の両方で動く）、`repro_audit5.py` と `test_audit4.py`（第 4 回の反例 A-111〜A-119。5729adf と修正後の両方で動く）、`legacy3/`（5729adf の旧い文の入力）、`repro_audit6.py` と `test_audit5.py`（第 5 回の反例 A-120〜A-130。ca70869 と修正後の両方で動く）、`repro_audit7.py` と `test_audit6.py`（第 6 回の反例 A-131〜A-137。94bc1aa と修正後の両方で動く）、`legacy5/`（94bc1aa で承認した入力。新しい規則の保証を自動では満たさないこと）、`repro_audit8.py` と `test_audit7.py`（第 7 回の反例 A-138〜A-141。e2859f0 と修正後の両方で動く）、`legacy6/`（e2859f0 で承認した入力。新しい規則の保証を自動では満たさないこと）、`repro_audit9.py` と `test_audit8.py`（第 8 回の反例 A-142〜A-149。032f9f0 と修正後の両方で動く。`python -B -m tests.repro_audit9`）、`legacy7/`（032f9f0 で承認した入力。新しい規則の保証を自動では満たさないこと）、`repro_audit10.py` と `test_audit9.py`（第 9 回の反例 A-150〜A-154。0050a6f と修正後の両方で動く。`python -B -m tests.repro_audit10`）、`legacy8/`（0050a6f で承認した ready の 438 入力。新しい規則の保証を自動では満たさないこと）、`repro_audit11.py` と `test_audit10.py`（第 10 回の反例 A-155〜A-159 と裁定 1、2、5。b401a1f と修正後の両方で動く。`python -B -m tests.repro_audit11`）、`legacy9/`（b401a1f で承認した ready の 238 入力。新しい規則の保証を自動では満たさないこと）、`repro_audit12.py` と `test_audit11.py`（第 11 回の反例 A-160〜A-163 と、A-164 の変異再開記録の試験。35a56f7 と修正後の両方で動く。`python -B -m tests.repro_audit12`）、`legacy10/`（35a56f7 で承認した ready の 1,026 入力。新しい規則の保証を自動では満たさないこと）、`repro_audit13.py` と `test_audit12.py`（第 12 回の反例 A-165〜A-169。6962e0e と修正後の両方で動く。`python -B -m tests.repro_audit13`）、`legacy11/`（6962e0e で承認した ready の 1,116 入力。新しい規則の保証を自動では満たさないこと）、`repro_audit14.py` と `test_audit13.py`（第 13 回の反例 A-170〜A-174 と `EarlierApprovals`。8391b8b と修正後の両方で動く。`python -B -m tests.repro_audit14`）、`legacy12/`（8391b8b で承認した ready の 670 入力。新しい規則の保証を自動では満たさないこと）、`test_wording168.py`（A-168 の診断文）と `test_a169.py`（A-169 の変異の責務の分離）、`mutantlog.py` と `test_mutant_infra.py`（変異試験の子プロセスの時間切れ、進捗・再開の記録。全変異は実行しない）、`test_mean_oracle.py` と `test_common_oracle.py`（同じ n の平均、集合全体の共通の真の値の全列挙による照合）、`test_numeric_oracle.py` と `test_identity_oracle.py`（評価器と独立した全列挙の判定器による照合）、`test_scope.py`（ready の意味、`evaluation_scope`、検査の状態）、`test_schema_versions.py` と `legacy2/`（`refeval-input/2` の凍結入力。識別だけで評価しないこと、`migrate_v2_to_v3` の起源の要求）、`frozen.py` と `test_frozen.py` が凍結入力による変異試験、`control_ids.json` が追加対照の安定した識別子、`perf_multiclaim.py` が複数主張の処理量 |

## 使い方

```python
from refeval import evaluate
result = evaluate(frozen_input)       # 辞書を返す。result["submission"] は ready / draft_only / blocked
```

## 試験の実行

`reference/` で実行する（製品のあるリポジトリの外にコピーしても同じ）。

```
python -B -m unittest discover -s tests -t .
```

Python 3.10 以上（`sys.stdlib_module_names` を使う）。ネットワーク、時計、外部ファイルを使わない。子プロセスを使う試験（`test_independence.py`、`test_mutants.py`）は、`tests/childenv.py` の環境（`PATH`、Windows の `SystemRoot` など必要なものだけを継承、UTF-8）で動かす。

## 変異試験の時間切れと進捗の記録

`tests/test_mutants.py` の子プロセスの時間切れは環境変数 `REFEVAL_MUTANT_TIMEOUT`（秒、既定 900。数でない値、0 以下は `ValueError`）で変える。時間切れは「検出された」に数えない（未検出と同じ扱い）。基準の試験数、合格数、新しい `AssertionError` の条件は変わらない。

`REFEVAL_MUTANT_LOG`（既定は未設定、記録しない）にファイル名を与えると、変異ごとの結果を JSON Lines で追記する（`[i/total] 名前: 結果 (秒)` を即時に標準エラーへも出す）。再実行では、同じ識別（git の SHA、`refeval/` と `tests/` の全ファイル（`__pycache__` と `*.pyc` を除く。`*.json` の基準や凍結入力などの試験データを含む）のダイジェスト、変異表のダイジェスト、基準の試験数）で「検出された」と記録された変異だけを飛ばす。時間切れなど他の結果は再実行し、識別が違う記録は無視する（版を混ぜない。ファイルは追記だけ）。

例（全変異の試験を、時間切れを延ばし、進捗を記録して実行。長時間かかる。通常の `run_suites --exclude test_mutants` には含まれない）:

```
REFEVAL_MUTANT_TIMEOUT=1800 REFEVAL_MUTANT_LOG=mutants.jsonl python -B -m unittest tests.test_mutants
```

## 注意

- 入力は `refeval-input/2`。`refeval-input/1` は閲覧と移行（`legacy.migrate_v1_to_v2`）だけで提出できない。
- 規則 R1〜R14 は実装していない。規則を要する主張は、`unsupported_rule_required` で ready にならない。
- 7 属性の名称は暫定（`SPEC.md` §7）。統合仕様との突き合わせが要る。
- 署名の暗号検証は含まない。`signatures[].verification` は外部の検証者の結果を表す抽象入力。
- 文献の撤回で消えた記録（`numeric_selection_undisclosed`、`retired_absent`）の手引き: 元の文献記録を要素に残す、または同じ ID で後続版に戻して新しく承認する。元の記録がなければ評価器は内容を推定しない。登録簿への `kind` の追加は将来課題で、入力スキーマの版は変えない（`SPEC.md` §13.23）。
