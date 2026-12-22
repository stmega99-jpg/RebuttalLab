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
    return "\n".join(lines)


if __name__ == "__main__":
    print(render(), end="")
