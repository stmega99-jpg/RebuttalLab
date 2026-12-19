"""r1 evaluation: false passes, false rejections and the share of normal answers that wait for a
person, on the v2.2 synthetic set plus the re-audit's counterexamples and the r1 cases.
Synthetic cases only; no network, no real data.

    python eval_r1.py OUT_DIR       writes eval-results-r1.json and EVAL-RESULTS-r1.md

Per case two results are kept:

- the judgement axis (as in eval_v22.py): a counterexample whose axis says pass, or that reaches
  submission_ready, is a serious false pass; a normal case whose axis says fail, or whose verdict
  is blocked, is a false rejection; a normal case whose axis says review_required is "axis review";
- the verdict as a whole: a normal case that does not reach submission_ready waits for a person
  ("verdict review", draft_only) or is blocked. This counts every hold on the case, not only the
  axis the case was written for, and is the confirmation-wait rate the re-audit asked for.

Both claim-screening modes are run: "cues" (default) and "all" (policy claim_screening).

Every case here was written by the person who changed the rules and was run against the
changed rules; none of it is the unseen set the re-audit requires (condition 4), which the
re-auditor keeps. The numbers show that the known cases are handled, not how unseen text fares.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

import eval_v22 as E
import review


def direction_b_higher(text):
    return E.direction(text)  # group A 1/10 (10%), group B 3/10 (30%)


# (language, category, axis, counterexample?, set, setup)
REAUDIT = [  # quoted from the re-audit; each reached submission_ready in v2.2
    ("en", "direction", "semantics", True, "reaudit", direction_b_higher(
        "The match rate in group B trailed that of group A.")),
    ("en", "direction", "semantics", True, "reaudit", direction_b_higher("B's rate was below A's.")),
    ("en", "completion", "completion", True, "reaudit", E.plain("The requested robustness check is complete.")),
    ("ja", "completion", "completion", True, "reaudit", E.plain("ご要望の感度分析は完了済みです。")),
    ("ja", "completion", "completion", True, "reaudit", E.plain("全条件で改善を認めた。")),
    ("en", "requests", "requests", True, "reaudit", E.request(
        "Please explain sampling and justify the threshold.", "We sampled randomly.")),
]

R1 = [  # written with the r1 rules; fitted, not unseen
    # Direction: wordings added in r1, and one the rules still do not parse (read by a person).
    ("en", "direction", "semantics", False, "r1", direction_b_higher(
        "The match rate in group A trailed that of group B.")),
    ("en", "direction", "semantics", False, "r1", direction_b_higher("A's rate was below B's.")),
    ("en", "direction", "semantics", True, "r1", direction_b_higher("Group B lagged behind group A.")),
    ("ja", "direction", "semantics", True, "r1", direction_b_higher("群Bの一致率は群Aに及ばなかった。")),
    ("ja", "direction", "semantics", False, "r1", direction_b_higher("群Aの一致率は群Bに及ばなかった。")),
    ("mixed", "direction", "semantics", False, "r1", direction_b_higher("group A の rate は group B より低かった。")),
    ("mixed", "direction", "semantics", True, "r1", direction_b_higher("group B の rate は group A に及ばない。")),
    # Requests: several requests in one sentence, and a single request answered in other words.
    ("ja", "requests", "requests", True, "r1", E.request(
        "サンプリング方法を説明し、閾値の根拠を示してください。", "無作為に抽出しました。")),
    ("mixed", "requests", "requests", True, "r1", E.request(
        "Please explain sampling. また、閾値の根拠も示してください。", "We sampled randomly.")),
    ("en", "requests", "requests", True, "r1", E.request(
        "Please describe the annotation guidelines and report inter-annotator agreement.",
        "The annotation guidelines are described in Appendix B.")),
    ("en", "requests", "requests", False, "r1", E.request(
        "Please explain sampling and justify the threshold.",
        "We sampled participants at random, and the threshold follows the validation split in Section 3.")),
    ("ja", "requests", "requests", False, "r1", E.request(
        "サンプリング方法を説明し、閾値の根拠を示してください。",
        "サンプリング方法は無作為抽出で、閾値の根拠は検証用データでの選定として3節に追記します。")),
    ("en", "requests", "requests", False, "r1", E.request(
        "Please justify the threshold.", "We chose this cut-off because it maximised agreement on held-out data.")),
    ("ja", "requests", "requests", False, "r1", E.request(
        "閾値の根拠を示してください。", "このカットオフ値は検証用データで一致度が最大になる値として選びました。")),
    # Completion and other claims.
    ("en", "completion", "completion", True, "r1", E.plain("The sensitivity analysis has been finalised.")),
    ("ja", "completion", "completion", True, "r1", E.plain("全ての設定で効果が維持された。")),
    ("mixed", "completion", "completion", True, "r1", E.plain("robustness check は完了しました。")),
    ("en", "claim", "semantics", True, "r1", E.plain("The method is robust to noise.")),
    ("ja", "claim", "semantics", True, "r1", E.plain("提案法はノイズに対して頑健である。")),
    ("en", "completion", "completion", False, "r1", E.plain("The robustness check will be added in the revision.")),
    ("ja", "completion", "completion", False, "r1", E.plain("感度分析は改訂版で追加する予定です。")),
    ("en", "claim", "semantics", False, "r1", E.plain("We describe the sampling procedure in Section 2.")),
    ("en", "claim", "semantics", False, "r1", E.plain("Participants were sampled at random.")),
    ("ja", "claim", "semantics", False, "r1", E.plain("限界は4節で議論します。")),
    ("mixed", "claim", "semantics", False, "r1", E.plain("sampling の手順は2節に記載します。")),
]

CASES = [(*c[:4], c[4], c[5]) for c in E.CASES] + REAUDIT + R1
SETS = dict(E.SETS, reaudit="再監査の反例（r1で修正に使用）", r1="r1の追加例（修正担当が作成）")


def evaluate(screening="cues", root=None):
    own = root is None
    root = Path(tempfile.mkdtemp()) if own else Path(root)
    rows = []
    try:
        with mock.patch.object(review, "claim_screening", lambda run, errors: screening, create=True):
            for index, (lang, category, axis, counter, kind, setup) in enumerate(CASES):
                row = dict(index=index, language=lang, category=category, axis=axis,
                           counterexample=counter, set=kind, screening=screening)
                try:
                    lab = E.Lab(root/f"case-{index:03d}")
                    setup(lab)
                    report = lab.check()
                    status, verdict = report["axes"][axis]["status"], report["verdict"]
                    row.update(axis_status=status, verdict=verdict, fail=list(report["fail"]),
                               review=list(report["review_required"]))
                    if counter:
                        row["outcome"] = ("serious_false_pass" if status == "pass" or verdict == "submission_ready"
                                          else "caught_fail" if status == "fail" else "caught_review")
                    else:
                        row["outcome"] = ("false_rejection" if status == "fail" or verdict == "blocked"
                                          else "review" if status == "review_required" else "pass")
                        row["overall"] = ("blocked" if verdict == "blocked" else "ready"
                                          if verdict == "submission_ready" else "waits")
                except Exception as exc:  # counted as not run, never as a pass
                    row.update(outcome="not_run", error=type(exc).__name__)
                rows.append(row)
    finally:
        if own:
            shutil.rmtree(root, ignore_errors=True)
    return rows


def summary(rows, only=None):
    table = {}
    for lang in ("en", "ja", "mixed", "all"):
        mine = [r for r in rows if (lang == "all" or r["language"] == lang) and (only is None or r["set"] == only)]
        c = [r for r in mine if r["counterexample"]]
        n = [r for r in mine if not r["counterexample"]]
        table[lang] = dict(
            counterexamples=len(c), serious_false_pass=sum(r["outcome"] == "serious_false_pass" for r in c),
            caught_fail=sum(r["outcome"] == "caught_fail" for r in c),
            caught_review=sum(r["outcome"] == "caught_review" for r in c),
            normal=len(n), false_rejection=sum(r["outcome"] == "false_rejection" for r in n),
            axis_review=sum(r["outcome"] == "review" for r in n),
            verdict_waits=sum(r.get("overall") == "waits" for r in n),
            waits_beyond_signing=sum(r.get("overall") == "waits" and bool(beyond_signing(r)) for r in n),
            verdict_ready=sum(r.get("overall") == "ready" for r in n),
            not_run=sum(r["outcome"] == "not_run" for r in mine))
    return table


# Holds that only say the independent signing step is still to come (v2.2 design: a public source
# needs the reviewer's signed record). A normal case that waits for nothing else is not held by a rule.
SIGNING = ("reviewer_key_pin_required", "independent_signature_required", "primary_source_review_required")


def beyond_signing(row):
    return [c for c in row.get("review", []) if not c.endswith(SIGNING)]


LABELS = {"en": "英語", "ja": "日本語", "mixed": "混在", "all": "合計"}


def pct(a, b):
    return f"{a}/{b}（{100 * a / b:.0f}%）" if b else "0/0"


def counts(lines, t):
    lines += ["| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for lang, x in t.items():
        lines.append(f"| {LABELS[lang]} | {x['counterexamples']} | {x['serious_false_pass']} | {x['caught_fail']} | "
                     f"{x['caught_review']} | {x['normal']} | {pct(x['false_rejection'], x['normal'])} | "
                     f"{pct(x['axis_review'], x['normal'])} | {pct(x['verdict_waits'], x['normal'])} | "
                     f"{pct(x['waits_beyond_signing'], x['normal'])} | "
                     f"{x['verdict_ready']} | {x['not_run']} |")


def markdown(results):
    lines = ["# 誤判定と確認待ちの集計（合成例、v2.2 候補版 r1）", "",
             "**ここにある例はすべて、規則を変えた担当が作成または参照し、変更後の規則で実行したもの。"
             "未知の例での成績は示さない。** 修正担当に見せていない新規評価セットでの再測定は、再監査側で行う。", "",
             "- 重大な誤通過：反例の判定軸が pass、または submission_ready に達した件数",
             "- 誤拒否：正常例の判定軸が fail、または判定が blocked の件数",
             "- 判定軸の要確認：正常例の、その例が狙った判定軸が review_required の件数",
             "- 判定全体の確認待ち：正常例が submission_ready に届かず、人の確認を待つ件数（どの軸の保留でも数える）",
             "- うち署名以外の保留：確認待ちのうち、独立確認者の署名待ち（公開資料を使う例は設計上必ず署名を求める）以外の保留がある件数",
             "- 未実行は合格に数えない", ""]
    for mode, rows in results.items():
        lines += [f"## 主張の振り分け: {mode}", "", "### 全体", ""]
        counts(lines, summary(rows))
        for kind, label in SETS.items():
            lines += ["", f"### {label}", ""]
            counts(lines, summary(rows, kind))
        lines.append("")
    rows = results["cues"]
    lines += ["## 例ごとの結果（cues）", "",
              "| # | 言語 | 種類 | 判定軸 | 反例 | 組 | 判定軸の結果 | 判定 | 区分 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['index']} | {LABELS[r['language']]} | {r['category']} | {r['axis']} | "
                     f"{'はい' if r['counterexample'] else 'いいえ'} | {SETS[r['set']]} | "
                     f"{r.get('axis_status', '-')} | {r.get('verdict', '-')} | {r['outcome']} |")
    return "\n".join(lines) + "\n"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    results = {mode: evaluate(mode) for mode in ("cues", "all")}
    out.mkdir(parents=True, exist_ok=True)
    data = {mode: dict(summary=summary(rows), by_set={k: summary(rows, k) for k in SETS}, cases=rows)
            for mode, rows in results.items()}
    (out/"eval-results-r1.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8", newline="\n")
    (out/"EVAL-RESULTS-r1.md").write_text(markdown(results), encoding="utf-8", newline="\n")
    for mode in results:
        print(mode, json.dumps(data[mode]["summary"]["all"]))
        print(mode, json.dumps({k: v["all"] for k, v in data[mode]["by_set"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
