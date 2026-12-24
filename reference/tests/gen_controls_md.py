"""Writes CONTROLS.md: every synthetic control with its hand-written expectation and the measured result.
usage (from reference/): python -B -m tests.gen_controls_md > CONTROLS.md"""
from refeval import evaluate

from .controls import CONTROLS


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
    return "\n".join(lines)


if __name__ == "__main__":
    print(render(), end="")
