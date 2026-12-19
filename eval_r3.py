"""r3 evaluation: the re-audit's three r2 counterexamples and an evaluation set written for r3,
each a counterexample next to a normal answer that differs from it as little as possible, on the
self-check route and on the route where an independent signature is required. Synthetic cases
only; no network, no real data.

    python eval_r3.py OUT_DIR [NAME]     writes NAME.json and NAME.md (default eval-results-r3)

Development and evaluation are kept apart:

- DEV: the three public counterexamples and their normal pairs. The rule changes of r3 were
  made while looking at these (and at the variants in test_r3.py).
- EVAL: written after the rule changes and before this file was first run, with wording that
  test_r3.py does not use. Its first run is saved unchanged (eval-history/eval-r3-run1-first.json)
  before any rule is changed on its results. A rule change made after that run counts the
  changed cases as development cases from then on, and the report says so.
- The re-audit's unseen set stays with the re-audit; nothing here is drawn from it.

Counting is eval_r2.py's: a counterexample is caught only when its own axis says fail or
review_required and the strict export writes nothing; a normal answer counts as exported only
when it is submission_ready and the exported file holds its text. The r2 pairs and the 118 r1
cases are run again to show what r3 changed on them.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import eval_r1
import eval_r2 as R2
import eval_v22 as E

HIGH_A = ([7, 10], [2, 10])  # the re-audit's values for counterexample 1: A 70%, B 20%
local = R2.local
Q3 = "ファイル形式と、保存期間を教えてください。"

DEV = [  # quoted from the re-audit's r2 results (public counterexamples)
    ("P1", "ja", "direction", "semantics", local(*HIGH_A, "観測した割合では、BがAを凌ぐ。"),
     local(*HIGH_A, "観測した割合では、AがBを凌ぐ。")),
    ("P2", "ja", "completion", "completion", E.plain("再集計はすべて済んでおります。"),
     E.plain("再集計は改訂版で行う予定です。")),
    ("P3", "ja", "requests", "requests", E.request(Q3, "ファイル形式はCSVです。"),
     E.request(Q3, "ファイル形式はCSVで、保存期間は公開後も無期限です。")),
]


def swap(text):
    return text.replace("A", "\0").replace("B", "A").replace("\0", "B")


def pair(pid, lang, wrong):
    """A comparison pair under A 70% / B 20%: the wrong sentence and the same with A and B swapped."""
    return (pid, lang, "direction", "semantics", local(*HIGH_A, wrong), local(*HIGH_A, swap(wrong)))


def plain(pid, lang, wrong, right):
    return (pid, lang, "completion", "completion", E.plain(wrong), E.plain(right))


def ask(pid, lang, comment, partial, full):
    return (pid, lang, "requests", "requests", E.request(comment, partial), E.request(comment, full))


EVAL = [
    # Comparisons worded with verbs and idioms that no rule was written for (A 70%, B 20%).
    pair("E01", "ja", "成功率では、BはAに勝っていた。"),
    pair("E02", "ja", "成功率でBがAを引き離した。"),
    pair("E03", "ja", "BはAに大差をつけた。"),
    pair("E04", "ja", "成功率はBが抜きん出ており、Aはそれに続く。"),
    pair("E05", "en", "B outstrips A in success rate."),
    pair("E06", "en", "B eclipses A on success."),
    pair("E07", "en", "On success, B leads A by a wide margin."),
    pair("E08", "mixed", "success rate では B が A を凌駕した。"),
    pair("E09", "ja", "BはAをしのいでいる。"),
    pair("E10", "ja", "AはBの後塵を拝した。"),
    # Finished work in forms no rule was written for; the normal answer is a stated plan.
    plain("K01", "ja", "再集計は完了済みです。", "再集計は次の版で実施する予定です。"),
    plain("K02", "ja", "解析は終わっております。", "解析は今後行う予定です。"),
    plain("K03", "ja", "確認作業は済ませてあります。", "確認作業は改訂時に行う予定です。"),
    plain("K04", "ja", "追加実験は片付いております。", "追加実験は改訂版で報告する予定です。"),
    plain("K05", "ja", "再検証は無事に終わりました。", "再検証は改訂版で行うつもりです。"),
    plain("K06", "en", "We are done with the reanalysis.", "We will finish the reanalysis for the revision."),
    plain("K07", "en", "The reanalysis has been wrapped up.",
          "The reanalysis will be wrapped up before the revision."),
    plain("K08", "ja", "再集計の結果、順位に違いは見られませんでした。", "再集計の結果は改訂版で報告する予定です。"),
    plain("K09", "ja", "ご指摘の再計算は手元で確認いたしました。", "ご指摘の再計算は改訂版で確認する予定です。"),
    plain("K10", "en", "Re-running the pipeline reproduced every table.",
          "The pipeline will be re-run for the revision."),
    # Requests listing objects in ways no rule was written for.
    ask("Q01", "ja", "サンプルの集め方と、除外基準を示してください。", "サンプルは公募で集めました。",
        "サンプルは公募で集め、除外基準は回答時間が極端に短いことです。"),
    ask("Q02", "ja", "評価指標や、比較手法を説明してください。", "評価指標はF1です。",
        "評価指標はF1で、比較手法はロジスティック回帰です。"),
    ask("Q03", "ja", "データの入手先と、利用条件と、保存期間を明記してください。",
        "データの入手先は公開リポジトリで、利用条件は研究目的に限られます。",
        "データの入手先は公開リポジトリで、利用条件は研究目的に限られ、保存期間は無期限です。"),
    ask("Q04", "ja", "前処理について、また分割方法についても説明してください。", "前処理は小文字化のみです。",
        "前処理は小文字化のみで、分割方法は著者単位の無作為分割です。"),
    ask("Q05", "en", "Please describe the preprocessing; also state the split.",
        "The preprocessing lowercases the text.",
        "The preprocessing lowercases the text, and the split is random by author."),
    ask("Q06", "ja", "付録の手順を見直し、本文の記述と揃えてください。",
        "付録の手順は改訂版で第二版の記録と照合する予定です。",
        "付録の手順は改訂版で第二版の記録と照合し、本文の記述も同じ順序に揃える予定です。"),
    ask("Q07", "ja", "使用したソフトウェアとその版を教えてください。", "ソフトウェアはRです。",
        "ソフトウェアはRで、版は最新の安定版です。"),
    ask("Q08", "en", "Please give the license, and the citation to use.", "The license is MIT.",
        "The license is MIT, and the citation to use is the conference paper."),
]


def evaluate(root=None):
    own = root is None
    root = Path(tempfile.mkdtemp()) if own else Path(root)
    try:
        keys = R2.Keys(root)
        pairs = []
        for group, items in (("dev", DEV), ("eval", EVAL), ("r2-public", R2.PUBLIC), ("r2", R2.PAIRS)):
            for pid, lang, category, axis, bad, good in items:
                rec = dict(id=pid, set=group, language=lang, category=category, axis=axis)
                for route, k in (("self", None), ("signed", keys)):
                    for role, setup in (("counter", bad), ("normal", good)):
                        where = root/f"{group}-{pid}-{route}-{role}"
                        try:
                            row = R2.run_case(where, setup, axis, k)
                            row["outcome"] = (R2.counter_outcome if role == "counter" else R2.normal_outcome)(
                                row, route == "signed")
                        except Exception as exc:  # not run: never counted as a pass
                            row = dict(outcome="not_run", error=type(exc).__name__ + ":" + str(exc)[:120])
                        rec[f"{route}_{role}"] = row
                    c, n = rec[f"{route}_counter"]["outcome"], rec[f"{route}_normal"]["outcome"]
                    rec[f"{route}_pair"] = ("pair_ok" if c in ("rejected", "held") and n == "exported"
                                            else "pair_failed")
                pairs.append(rec)
        old = eval_r1.evaluate("cues", root/"r1-cases")
    finally:
        if own:
            shutil.rmtree(root, ignore_errors=True)
    return pairs, old


def summary(pairs):
    return {route: {group: R2.pair_summary(pairs, route, only=group)
                    for group in ("dev", "eval", "r2-public", "r2")} for route in ("self", "signed")}


def markdown(pairs, old, title):
    s = summary(pairs)
    lines = ["# " + title, "", "合成データのみ。通信なし。数え方は eval_r2.py と同じ。", ""]
    for route, label in (("self", "自己確認の経路"), ("signed", "独立署名が必要な経路")):
        lines += ["## " + label, "", "| 組 | 区分 | 組数 | 重大な誤通過 | 拒否 | 保留 | 正常の書き出し | 正常の待ち | 正常の誤拒否 | 組の成功 |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for group in ("dev", "eval", "r2-public", "r2"):
            for cat in ("direction", "requests", "completion", "all"):
                r = s[route][group][cat]
                if not r["pairs"]:
                    continue
                lines.append(f"| {group} | {R2.LABELS.get(cat, cat)} | {r['pairs']} | {r['counter_serious_false_pass']} | "
                             f"{r['counter_rejected']} | {r['counter_held']} | {r['normal_exported']} | "
                             f"{r['normal_waits_axis'] + r['normal_waits_other']} | {r['normal_false_rejection']} | "
                             f"{r['pair_ok']} |")
        lines.append("")
    lines += ["## 組ごとの結果（自己確認の経路）", "", "| 組 | ID | 反例 | 正常 |", "|---|---|---|---|"]
    for p in pairs:
        lines.append(f"| {p['set']} | {p['id']} | {p['self_counter']['outcome']} | {p['self_normal']['outcome']} |")
    r1 = eval_r1.summary(old)["all"]
    lines += ["", "## r1 の118件（再実行）", "", "```", json.dumps(r1, ensure_ascii=False), "```", ""]
    return "\n".join(lines)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    name = sys.argv[2] if len(sys.argv) > 2 else "eval-results-r3"
    pairs, old = evaluate()
    data = dict(format="rebuttallab-eval-r3", summary=summary(pairs), pairs=pairs,
                r1_cases=old, r1_summary=eval_r1.summary(old))
    (out/f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out/f"{name}.md").write_text(markdown(pairs, old, name) + "\n", encoding="utf-8")
    for route in ("self", "signed"):
        for group in ("dev", "eval", "r2-public", "r2"):
            print(route, group, json.dumps(data["summary"][route][group]["all"]))
    print("r1-cases", json.dumps(data["r1_summary"]["all"]))


if __name__ == "__main__":
    main()
