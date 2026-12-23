# reference/ : 独立参照評価器（P1a）

製品本体から独立した全再評価器の骨格。標準ライブラリだけで動き、製品のモジュールを import しない。製品には接続していない。

| ファイル | 内容 |
|---|---|
| `SPEC.md` | 仕様（入力スキーマ、四つの状態、承認と失効、科学的主張の外枠、テンプレートと数値、停止理由の語彙、実装済みと未実装の不変条件、P1b の課題） |
| `AUDIT-A24-A35.md` | 独立監査（Windows、3bf18af）の指摘 A-24〜A-35 への対応記録（反例の再現結果、修正の要点、既存対照の変更の有無） |
| `AUDIT-A44-A48.md` | 独立再監査（Windows、7b380e6）の指摘 A-44〜A-48 への対応記録 |
| `AUDIT-A36-A43.md` | 独立再監査（Windows、ee00188）の指摘 A-36〜A-43 への対応記録（反例の再現結果、履歴入力の保証範囲、既存対照への影響） |
| `ATTRIBUTE-MIGRATION.md` | 暫定の属性と正式 7 属性（F1〜F7）の対応、`science.py` に埋め込まれた属性名の一覧、移行計画、P1b の必須反例 |
| `CONTROLS.md` | 合成対照の、手作業で確定した期待と実測（`tests/gen_controls_md.py` で生成。最新であることを試験が確認する） |
| `refeval/` | 実装。`vocab.py`（閉じた語彙と規則表）、`schema.py`、`canon.py`、`render.py`、`science.py`、`approval.py`、`evaluate.py` |
| `tests/` | 標準ライブラリの `unittest`。`controls.py` が合成対照の表 |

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

## 注意

- 規則 R1〜R14 は実装していない。規則を要する主張は、`unsupported_rule_required` で ready にならない。
- 7 属性の名称は暫定（`SPEC.md` §7）。統合仕様との突き合わせが要る。
- 署名の暗号検証は含まない。`signatures[].verification` は外部の検証者の結果を表す抽象入力。
