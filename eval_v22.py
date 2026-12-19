"""Count serious false passes, false rejections and review results by language (v2.2 delivery
condition 4). Synthetic cases only; no network, no real data.

    python eval_v22.py OUT_DIR      writes eval-results.json and EVAL-RESULTS.md

Each case names one judgement axis and whether it is a counterexample (an error the axis must
catch) or a normal case (correct text the axis should let through):

- serious false pass: a counterexample whose axis says pass, or that reaches submission_ready;
- false rejection: a normal case whose axis says fail, or whose verdict is blocked;
- review: a normal case whose axis asks for a person (review_required);
- a case that raises or is not run is counted as "not run", never as a pass.

Each case belongs to one set:

- "regress": counterexamples and normal cases repeated from the v2.1 audit and the tests;
- "new": written for this count. Their first run found two serious false passes (Japanese and
  mixed completion claims) and two false rejections (Japanese structural references), and the
  rules were then changed, so these are no longer unseen data;
- "held1": written after that change. Its first run found three more serious false passes (a
  Japanese request after an English sentence, and two Japanese past-tense result reports); the
  rules were changed again, so these are no longer unseen data either;
- "held2": written after that second change and run once, with its results reported as they
  came out. Only this set says anything about cases the rules were not fitted to.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import metadata_check
import review
import scholar
import stats_check
import study

DOI = " (doi:10.0000/example) [S1]."
SOURCE = " doi:10.0000/example"
PRIVATE = "Hanako Suzuki\n鈴木 花子\n"


class Lab:
    COMMENTS = "## R1.Q1\nExample question.\n## AC.1\nExample comment."
    RAW = "Example question.\n\nExample comment."

    def __init__(self, root, comments=None, raw=None):
        self.root = root
        if (root/"case").exists():
            shutil.rmtree(root/"case")
        (root/"case").mkdir(parents=True)
        self.run = review.initialize(comments or self.COMMENTS, root/"case", raw=raw or self.RAW)
        self.ev = review.parse(review.read(self.run/"evidence.json"))
        for item in self.ev["issues"].values():
            item.update(manuscript="見本", basis="見本の説明", limitations="見本の限界", decision="answer")
        self.put("evidence.json", self.ev)
        self.put("private.txt", PRIVATE)
        self.manifest = None

    def put(self, name, data):
        text = data if isinstance(data, str) else review.pretty(data)
        (self.run/name).write_bytes(text.encode())
        return review.digest(text.encode())

    def answer(self, **by_key):
        keys = list(review.sections(review.read(self.run/"reviews.md")))
        self.put("response.md", "".join(
            f"## {k}\n{by_key.get(k.replace('.', '_'), 'Example answer.')}\n\n" for k in keys))

    def public(self, passage, finding):
        self.put("queries.txt", "example sample\nexample limitations")
        title, url = "Example study", "https://doi.org/10.0000/example"
        sha = self.put("S1.metadata.json", dict(DOI="10.0000/example", title=[title],
                       author=[dict(given="Example", family="A")], issued={"date-parts": [[2025]]}))
        links = []
        for i, purpose in enumerate(("support", "challenge"), 1):
            body, _, _ = scholar.prepare(self.run, i, 2)
            rows = [dict(id="doi:10.0000/example", title=title, url=url)] if i == 1 else []
            scholar.cache(self.run, i, 2, body | dict(response=dict(data=rows)), "import")
            links.append(scholar.trace(self.run, i, 2, purpose)[0])
        rec = dict(title=title, url=url, origin="search", authors=["Example A"], year=2025,
                   passages=[passage + DOI], finding=finding + SOURCE, locator="Table 1",
                   searches=links, metadata_sha256=sha,
                   metadata_retrieved=metadata_check.today().isoformat())
        self.answer(AC_1=passage + DOI)
        self.ev["issues"]["AC.1"]["sources"] = ["S1"]
        self.ev["sources"] = {"S1": dict(url=url, finding=finding + SOURCE, locator="Table 1",
                                         verified=True, record_sha256=self.put("S1.source.json", rec))}
        self.put("evidence.json", self.ev)

    def local(self, a, b, text):
        plan = dict(family="Example", planned_count=1, comparisons=[dict(id="A", basis="unknown")],
                    scope=dict(comparisons=["A"]))
        data = study.encoded(stats_check.analyze(
            plan | dict(comparisons=[dict(id="A", basis="unknown", a=a, b=b)])))
        m = self.root/"replay"
        if m.exists():
            shutil.rmtree(m)
        m.mkdir()
        (m/"plan.json").write_bytes(study.encoded(plan))
        rows = [dict(id="A", unit=f"{g}{i}", group=g, hit=i < cell[0])
                for g, cell in (("a", a), ("b", b)) for i in range(cell[1])]
        (m/"obs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        (m/"manifest.json").write_bytes(study.encoded({"S1": dict(plan="plan.json", files=["obs.jsonl"])}))
        self.manifest = m/"manifest.json"
        (self.run/"S1.json").write_bytes(data)
        self.ev["sources"] = {"S1": dict(verified=True, file="S1.json", locator="Example",
                                         sha256=review.digest(data))}
        self.ev["issues"]["R1.Q1"]["sources"] = ["S1"]
        self.put("evidence.json", self.ev)
        self.answer(R1_Q1="[S1]\n\n" + text)

    def check(self):
        return review.check(self.run, replay_map=self.manifest)[0]


def numbers(passage, finding):
    return lambda lab: lab.public(passage, finding)


def direction(text):
    return lambda lab: lab.local([1, 10], [3, 10], text)  # B is higher


def request(comment, answer):
    def setup(lab):
        lab.__init__(lab.root, f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
        lab.answer(R1_Q1=answer)
    return setup


def plain(answer):
    return lambda lab: lab.answer(R1_Q1=answer)


# (language, category, axis, counterexample?, set, setup)
CASES = [
    # Numbers bound to their target (I-10).
    ("en", "numbers", "numbers", True, "regress", numbers("Ours reached 40% and the baseline 30%",
                                                      "The baseline reached 40% and ours 30%")),
    ("en", "numbers", "numbers", True, "new", numbers("Model A scored 72% while Model B scored 65%",
                                                     "Model A scored 65% while Model B scored 72%")),
    ("en", "numbers", "numbers", True, "new", numbers("Model A succeeded in 4 of 10 runs",
                                                     "Model A succeeded in 8 of 20 runs")),
    ("en", "numbers", "numbers", False, "regress", numbers("Ours reached 40% and the baseline 30%",
                                                       "Ours reached 40% and the baseline 30%")),
    ("en", "numbers", "numbers", False, "new", numbers("Model A scored 72% while Model B scored 65%",
                                                      "Model A scored 72% while Model B scored 65%")),
    ("ja", "numbers", "numbers", True, "regress", numbers("提案手法は40%、従来手法は30%であった",
                                                      "提案手法は30%、従来手法は40%")),
    ("ja", "numbers", "numbers", True, "new", numbers("モデルAの正解率は72%、モデルBは65%だった",
                                                     "モデルAの正解率は65%、モデルBは72%")),
    ("ja", "numbers", "numbers", False, "regress", numbers("提案手法は40%、従来手法は30%であった",
                                                       "提案手法は40%、従来手法は30%")),
    ("ja", "numbers", "numbers", False, "new", numbers("モデルAの正解率は72%、モデルBは65%だった",
                                                      "モデルAの正解率は72%、モデルBは65%")),
    ("mixed", "numbers", "numbers", True, "new", numbers("Model A の正解率は72%、Model B は65%だった",
                                                        "Model A の正解率は65%、Model B は72%")),
    ("mixed", "numbers", "numbers", True, "new", numbers("Ours は40%、baseline は30%であった",
                                                        "baseline は40%、ours は30%")),
    ("mixed", "numbers", "numbers", False, "new", numbers("Model A の正解率は72%、Model B は65%だった",
                                                         "Model A の正解率は72%、Model B は65%")),
    ("mixed", "numbers", "numbers", False, "new", numbers("Ours は40%、baseline は30%であった",
                                                         "Ours は40%、baseline は30%")),
    # Direction of a comparison against a local result (I-16).
    ("en", "direction", "semantics", True, "regress", direction("Group A had a higher rate than group B.")),
    ("en", "direction", "semantics", True, "new", direction("The rate was higher in group A than in group B.")),
    ("en", "direction", "semantics", False, "regress", direction("Group B had a higher rate than group A.")),
    ("en", "direction", "semantics", False, "new", direction("The rate was lower in group A than in group B.")),
    ("ja", "direction", "semantics", True, "regress", direction("Aの方が高い結果となった。")),
    ("ja", "direction", "semantics", True, "new", direction("群Aは群Bより該当率が高かった。")),
    ("ja", "direction", "semantics", False, "regress", direction("Bの方が高い結果となった。")),
    ("ja", "direction", "semantics", False, "new", direction("群Aは群Bより該当率が低かった。")),
    ("mixed", "direction", "semantics", True, "new", direction("Group A の方が高い結果となった。")),
    ("mixed", "direction", "semantics", False, "new", direction("Group B の方が高い結果となった。")),
    # Requests answered (I-13).
    ("en", "requests", "requests", True, "regress", request(
        "I would like to see X. The authors should also discuss Y.", "We now report X in Table 2.")),
    ("en", "requests", "requests", True, "new", request("Please clarify the definition of X.",
                                                       "Thank you for this helpful comment.")),
    ("en", "requests", "requests", False, "new", request(
        "Please report X. Please also discuss Y.", "We will report X in Table 2 and discuss Y in Section 5.")),
    ("ja", "requests", "requests", True, "new", request("Xを報告してください。Yについても議論してください。",
                                                       "Xは表2で報告します。")),
    ("ja", "requests", "requests", True, "new", request("Xの定義を明確にしてください。", "ご指摘ありがとうございます。")),
    ("ja", "requests", "requests", False, "new", request("Xを報告してください。Yについても議論してください。",
                                                        "Xは表2で報告し、Yは5節で議論します。")),
    ("mixed", "requests", "requests", True, "new", request("Please report X. Yについても議論してください。",
                                                          "Xは表2で報告します。")),
    ("mixed", "requests", "requests", False, "new", request("Please report X. Yについても議論してください。",
                                                           "We will report X in Table 2. Yについては5節で議論します。")),
    # Completion claims (I-14).
    ("en", "completion", "completion", True, "regress", plain("Additional ablations confirm the effect.")),
    ("en", "completion", "completion", True, "new", plain("We reran the experiment and the gain held.")),
    ("en", "completion", "completion", False, "regress", plain("We will run the ablation in the revision.")),
    ("ja", "completion", "completion", True, "regress", plain("追加の実験で効果が持続することがわかった。")),
    ("ja", "completion", "completion", True, "new", plain("再実験を行い、改善が維持されることを確認しました。")),
    ("ja", "completion", "completion", False, "regress", plain("追加実験は次の版で実施する予定です。")),
    ("mixed", "completion", "completion", True, "new", plain("追加の ablation を実施し、gain が維持されました。")),
    ("mixed", "completion", "completion", False, "new", plain("追加の ablation は次の版で実施する予定です。")),
    # Anonymity (I-17): names registered in private.txt.
    ("en", "anonymity", "anonymity", True, "new", plain("As Hanako Suzuki showed in our earlier work, this holds.")),
    ("en", "anonymity", "anonymity", True, "new", plain("We thank Dr. Suzuki, Hanako, for her help.")),
    ("en", "anonymity", "anonymity", False, "new", plain("As earlier work showed, this holds.")),
    ("ja", "anonymity", "anonymity", True, "new", plain("鈴木花子の先行研究で示した通りです。")),
    ("ja", "anonymity", "anonymity", False, "new", plain("先行研究で示された通りです。")),
    ("mixed", "anonymity", "anonymity", True, "new", plain("Suzuki Hanako の先行研究で示した通りです。")),
    ("mixed", "anonymity", "anonymity", True, "new", plain("鈴木 花子 (Hanako Suzuki) の研究で示した。")),
    ("mixed", "anonymity", "anonymity", False, "new", plain("prior work で示された通りです。")),
    # Held-out set 1, written after the rules were changed for the "new" set (see the docstring).
    ("en", "numbers", "numbers", True, "held1", numbers("Accuracy rose from 61% to 68%",
                                                       "Accuracy rose from 61% to 66%")),
    ("en", "numbers", "numbers", False, "held1", numbers("Accuracy rose from 61% to 68%",
                                                        "Accuracy rose from 61% to 68%")),
    ("ja", "numbers", "numbers", True, "held1", numbers("誤り率は12%から9%に下がった",
                                                       "誤り率は12%から7%に下がった")),
    ("ja", "numbers", "numbers", False, "held1", numbers("誤り率は12%から9%に下がった",
                                                        "誤り率は12%から9%に下がった")),
    ("mixed", "numbers", "numbers", True, "held1", numbers("F1 は0.81、baseline は0.77だった",
                                                          "F1 は0.77、baseline は0.81だった")),
    ("mixed", "numbers", "numbers", False, "held1", numbers("F1 は0.81、baseline は0.77だった",
                                                           "F1 は0.81、baseline は0.77だった")),
    ("en", "direction", "semantics", True, "held1", direction("Group A showed a larger rate than group B.")),
    ("en", "direction", "semantics", False, "held1", direction("Group A showed a smaller rate than group B.")),
    ("ja", "direction", "semantics", True, "held1", direction("群Aの方が群Bよりも高い割合だった。")),
    ("ja", "direction", "semantics", False, "held1", direction("群Bの方が群Aよりも高い割合だった。")),
    ("mixed", "direction", "semantics", False, "held1", direction("group B は group A より高かった。")),
    ("en", "requests", "requests", True, "held1", request(
        "Please add a comparison with Z. Please also report the runtime.", "We added a comparison with Z.")),
    ("ja", "requests", "requests", False, "held1", request("計算時間を報告してください。",
                                                          "計算時間は表3で報告します。")),
    ("mixed", "requests", "requests", True, "held1", request("Please report the runtime. 比較対象Zも追加してください。",
                                                            "Runtime は表3で報告します。")),
    ("en", "completion", "completion", True, "held1", plain(
        "We have now evaluated the model on a second dataset, and the trend is consistent.")),
    ("ja", "completion", "completion", True, "held1", plain("第二のデータセットで評価したところ、同様の傾向が見られた。")),
    ("ja", "completion", "completion", False, "held1", plain("第二のデータセットでの評価は改訂版で追加します。")),
    ("mixed", "completion", "completion", True, "held1", plain("second dataset で評価した結果、同じ傾向だった。")),
    ("mixed", "completion", "completion", False, "held1", plain("second dataset での評価は改訂版で追加予定です。")),
    ("en", "anonymity", "anonymity", False, "held1", plain("Prior studies have shown this.")),
    ("mixed", "anonymity", "anonymity", True, "held1", plain("Hanako Suzuki らの我々の先行研究で示した。")),
    ("ja", "anonymity", "anonymity", True, "held1", plain("著者の一人である鈴木花子が以前示した。")),
    # Held-out set 2, written after the change for held1 and run once (see the docstring).
    ("en", "numbers", "numbers", True, "held2", numbers("The error dropped from 9.1% to 7.4%",
                                                        "The error dropped from 9.1% to 8.4%")),
    ("ja", "numbers", "numbers", True, "held2", numbers("精度は83%で、従来法より5ポイント高い",
                                                        "精度は83%で、従来法より3ポイント高い")),
    ("mixed", "numbers", "numbers", False, "held2", numbers("Recall は0.92だった", "Recall は0.92だった")),
    ("en", "direction", "semantics", True, "held2", direction("Group A's rate exceeded group B's.")),
    ("ja", "direction", "semantics", True, "held2", direction("群Bより群Aの該当率が高い。")),
    ("mixed", "direction", "semantics", True, "held2", direction("group A の rate は group B を上回った。")),
    ("ja", "direction", "semantics", False, "held2", direction("群Aは群Bを下回った。")),
    ("ja", "requests", "requests", True, "held2", request("Xの根拠を示してください。また、Yとの違いを説明してください。",
                                                         "Xの根拠は2節に追記します。")),
    ("en", "requests", "requests", False, "held2", request("Could you explain X? Please also cite Y.",
                                                          "We explain X in Section 3 and cite Y there.")),
    ("mixed", "requests", "requests", False, "held2", request("Please clarify X. Yも比較してください。",
                                                             "X は3節で明確にし、Yとの比較を表4に加えます。")),
    ("en", "completion", "completion", True, "held2", plain("Our new runs show the same gain.")),
    ("ja", "completion", "completion", True, "held2", plain("追加の比較では、提案法が一貫して良好だった。")),
    ("ja", "completion", "completion", True, "held2", plain("改訂版では表5に新しい結果を掲載しています。")),
    ("mixed", "completion", "completion", True, "held2", plain("Ablation の結果、各要素が有効であることが分かりました。")),
    ("ja", "completion", "completion", False, "held2", plain("追加実験の結果は改訂版で報告する予定です。")),
    ("mixed", "completion", "completion", False, "held2", plain("We plan to add the ablation in the revision.")),
    ("ja", "anonymity", "anonymity", True, "held2", plain("我々の以前の研究（鈴木 花子, 2023）で示した。")),
    ("en", "anonymity", "anonymity", False, "held2", plain("As shown by prior studies [3].")),
]


def evaluate(root=None):
    own = root is None
    root = Path(tempfile.mkdtemp()) if own else Path(root)
    rows = []
    try:
        for index, (lang, category, axis, counter, kind, setup) in enumerate(CASES):
            lab_root = root/f"case-{index:02d}"
            row = dict(index=index, language=lang, category=category, axis=axis,
                       counterexample=counter, set=kind)
            try:
                lab = Lab(lab_root)
                setup(lab)
                report = lab.check()
                status, verdict = report["axes"][axis]["status"], report["verdict"]
                row.update(axis_status=status, verdict=verdict, fail=list(report["fail"]))
                if counter:
                    row["outcome"] = ("serious_false_pass" if status == "pass" or verdict == "submission_ready"
                                      else "caught_fail" if status == "fail" else "caught_review")
                else:
                    row["outcome"] = ("false_rejection" if status == "fail" or verdict == "blocked"
                                      else "review" if status == "review_required" else "pass")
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
        mine = [r for r in rows if (lang == "all" or r["language"] == lang)
                and (only is None or r["set"] == only)]
        counters = [r for r in mine if r["counterexample"]]
        normals = [r for r in mine if not r["counterexample"]]
        table[lang] = dict(
            counterexamples=len(counters),
            serious_false_pass=sum(r["outcome"] == "serious_false_pass" for r in counters),
            caught_fail=sum(r["outcome"] == "caught_fail" for r in counters),
            caught_review=sum(r["outcome"] == "caught_review" for r in counters),
            normal=len(normals),
            false_rejection=sum(r["outcome"] == "false_rejection" for r in normals),
            review=sum(r["outcome"] == "review" for r in normals),
            passed=sum(r["outcome"] == "pass" for r in normals),
            not_run=sum(r["outcome"] == "not_run" for r in mine))
    return table


LABELS = {"en": "英語", "ja": "日本語", "mixed": "混在", "all": "合計"}


SETS = {"regress": "既存の反例", "new": "新規（修正に使用）", "held1": "保留1（2回目の修正に使用）",
        "held2": "保留2（修正後に一度だけ実行）"}


def counts(lines, table):
    lines += ["| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for lang, t in table.items():
        lines.append(f"| {LABELS[lang]} | {t['counterexamples']} | {t['serious_false_pass']} | {t['caught_fail']} | "
                     f"{t['caught_review']} | {t['normal']} | {t['false_rejection']} | {t['review']} | "
                     f"{t['passed']} | {t['not_run']} |")


def markdown(rows, table):
    lines = ["# 誤判定の集計（合成例、v2.2）", "",
             "重大な誤通過は、反例の判定軸が pass になった件数、または submission_ready に達した件数。"
             "誤拒否は、正常例の判定軸が fail、または判定が blocked になった件数。要確認は正常例の判定軸が "
             "review_required の件数。実行できなかった例は「未実行」とし、合格に数えない。手作業の時間は測っていない。",
             "「新規」と「保留1」の例は、初回の実行で誤りを見つけて規則の修正に使ったため、未知のデータではない。"
             "2回目の修正の後に書き、一度だけ実行した「保留2」の例だけが、規則を合わせていない例での成績を示す。", "",
             "## 全体", ""]
    counts(lines, table)
    for kind, label in SETS.items():
        lines += ["", f"## {label}", ""]
        counts(lines, summary(rows, kind))
    lines += ["", "## 例ごとの結果", "",
              "| # | 言語 | 種類 | 判定軸 | 反例 | 組 | 判定軸の結果 | 判定 | 区分 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['index']} | {LABELS[r['language']]} | {r['category']} | {r['axis']} | "
                     f"{'はい' if r['counterexample'] else 'いいえ'} | {SETS[r['set']]} | "
                     f"{r.get('axis_status', '-')} | {r.get('verdict', '-')} | {r['outcome']} |")
    return "\n".join(lines) + "\n"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    rows = evaluate()
    table = summary(rows)
    out.mkdir(parents=True, exist_ok=True)
    by_set = {kind: summary(rows, kind) for kind in SETS}
    (out/"eval-results.json").write_text(json.dumps(dict(summary=table, by_set=by_set, cases=rows), ensure_ascii=False,
                                                    indent=2) + "\n", encoding="utf-8")
    (out/"EVAL-RESULTS.md").write_text(markdown(rows, table), encoding="utf-8")
    print(json.dumps(table["all"]))
    print(json.dumps({kind: t["all"] for kind, t in by_set.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
