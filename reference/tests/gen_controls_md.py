"""Writes CONTROLS.md: every synthetic control with its hand-written expectation and the measured result.
usage (from reference/): python -B -m tests.gen_controls_md > CONTROLS.md"""
from refeval import evaluate

from .controls import CONTROLS

# The change history that the reviews asked to keep next to the table (tenth audit rulings, approved in the eleventh audit).
HISTORY = [
    "## 変更履歴（期待値の変更と削除した変異）", "",
    "- **第 13 回独立監査（A-170〜A-175）**: 既存の対照 2,606 件（P1a 287 件と P1b-1 の P1B1-001〜P1B1-2319）の期待値・構築・名前の変更は 0 件（8391b8b の対照と現在の対照の比較で差は 0 件）。追加は 162 件（P1B1-2320〜P1B1-2481。A-170 26、A-171 42、A-172 30、A-173 30、A-174 34。A-175 は変異記録の試験で対照はない）。`tests/control_ids.json` に `changed_since_8391b8b` を持つ対照はない。基準は `tests/baselines/p1b1_controls_8391b8b.json`。",
    "- **第 12 回独立監査（A-165〜A-169）**: 既存の対照 2,436 件（P1a 287 件と P1b-1 の P1B1-001〜P1B1-2149）の期待値・構築・名前の変更は 0 件。追加は 170 件（P1B1-2150〜P1B1-2319。A-165 30、A-166 42、A-167 46、A-168 40、A-169 12）。`tests/control_ids.json` に `changed_since_6962e0e` を持つ対照はない。基準は `tests/baselines/p1b1_controls_6962e0e.json`。",
    "- **第 11 回独立監査（A-160〜A-164）**: 既存の対照 2,329 件（P1a 287 件と P1b-1 の P1B1-001〜P1B1-2042）の期待値・構築・名前の変更は 0 件。追加は 107 件（P1B1-2043〜P1B1-2149。A-161 28、A-162 22、A-160 29、A-163 28）。`tests/control_ids.json` に `changed_since_35a56f7` を持つ対照はない。",
    "- **第 10 回の承認済みの期待値の変更（A-156、第 11 回の裁定で承認）**: 削除済みの文献の旧正常対照「文献 S の `withdrawn_by_source` で廃止し、その事実を要素から除いた（A-150）」（`tests/repro_audit10.py` の「control: a literature study withdrawn_by_source whose fact is removed leaves the set」、`self_confirmed` と `independent` の 2 件。`tests/test_audit9.py` の 2 試験も同じ）を ready から draft_only（`numeric_selection_undisclosed`、`refs.resolution`）へ変更した。構築は変えない。理由: 登録簿は事実の種類（E または S）を `identity_digest` の中にだけ一方向に持ち、現行から消えた記録の種類は復元できない。要素の現在の種類は、消えた記録が文献だった証拠にならない（版ごとに種類が変わる入力がある）。元の文献記録を要素に残す、または同じ ID で後続版に復元して新しく承認すると ready。原記録がない場合に内容を推定しない。この対照は上の番号付きの 287 件と P1B1 の表の行ではなく反例の再現の正常対照なので、この表の行と期待値は変わらない。登録簿への `kind` の追加は今回見送った（`SPEC.md` §13.23）。",
    "- **第 10 回で削除した A-150 の変異 2 件（第 11 回で削除の理由を承認）**: (1)「A-150: an absent literature record withdrawn by its source is held」は、A-156 で挙動が変わった（文献でも消えた記録は保留する）ため、A-156 の最初の変異「the current element kind S certifies a vanished record withdrawn by its source」に置き換えた。(2)「A-150: any absent record withdrawn by the source is accepted as a withdrawn study」は、A-156 で置換の対象の行（現在の要素の種類 `elements.get(n[0], {}).get(\"kind\") == \"S\"`）が木からなくなり、同じ挙動の変異が A-156 の 3 件（要素の現在の種類 S、E または S、理由を問わない S）になったので削除した。どちらも検出の範囲は A-156 の 3 変異が引き継ぐ（`tests/test_mutants.py`）。",
    "",
]


def render():
    lines = ["# 合成対照の期待結果と実測結果", "",
             "期待は手作業で確定した値（`tests/controls.py`）。実測は `refeval.evaluate` の結果。`tests/test_spec_consistency.py` が、"
             "この表が最新であることを確認する。", "",
             "| # | 対照 | 期待の状態 | 実測の状態 | 期待の理由集合 | 実測の理由集合 | 一致 |", "|---|---|---|---|---|---|---|"]
    ok = 0
    for i, (name, build, state, codes) in enumerate(CONTROLS, 1):
        result = evaluate(build())
        got = set(result["reason_codes"])
        same = result["submission"] == state and got == set(codes)
        ok += same
        fmt = lambda s: ", ".join(f"`{c}`" for c in sorted(s)) or "（なし）"
        lines.append(f"| {i} | {name} | {state} | {result['submission']} | {fmt(codes)} | {fmt(got)} | {'はい' if same else '**いいえ**'} |")
    counts = {s: sum(1 for c in CONTROLS if c[2] == s) for s in ("ready", "draft_only", "blocked")}
    lines += ["", f"合計 {len(CONTROLS)} 件（ready {counts['ready']}、draft_only {counts['draft_only']}、blocked {counts['blocked']}）。"
              f"期待と実測の一致 {ok} 件。", ""]
    from .controls_p1b1 import NEW
    lines += ["## P1b-1 の追加対照（上の 287 件は変更しない）", "",
              "`ID` は挿入で変わらない識別子（`tests/control_ids.json`）で、`N` の番号は並びの位置。種別: `twin_b` は P1a の対照の**元の構築**（根拠の値を本当に変える）、`normal` は正常入力、`anomaly` は新しい検査が止める入力。",
              "", "| # | ID | 対照 | 種別 | P1a の元 | 期待の状態 | 実測の状態 | 期待の理由集合 | 実測の理由集合 | 一致 |", "|---|---|---|---|---|---|---|---|---|---|"]
    import json
    from .gen_control_ids import REGISTRY
    ids = {e["name"]: e["id"] for e in json.loads(REGISTRY.read_text(encoding="utf-8"))["controls"]}
    ok2 = 0
    for i, (name, kind, build, state, codes, twin) in enumerate(NEW, 1):
        result = evaluate(build())
        got = set(result["reason_codes"])
        same = result["submission"] == state and got == set(codes)
        ok2 += same
        fmt = lambda s: ", ".join(f"`{c}`" for c in sorted(s)) or "（なし）"
        lines.append(f"| N{i} | {ids.get(name, '?')} | {name} | {kind} | {twin or ''} | {state} | {result['submission']} | {fmt(codes)} | {fmt(got)} | {'はい' if same else '**いいえ**'} |")
    lines += ["", f"追加 {len(NEW)} 件（twin_b {sum(1 for c in NEW if c[1] == 'twin_b')}、normal {sum(1 for c in NEW if c[1] == 'normal')}、"
              f"anomaly {sum(1 for c in NEW if c[1] == 'anomaly')}）。期待と実測の一致 {ok2} 件。", ""]
    lines += HISTORY
    return "\n".join(lines)


if __name__ == "__main__":
    print(render(), end="")
