"""r2 evaluation: the re-audit's three public examples (I-16, I-13, I-14) and pairs written for
r2, each a counterexample next to a normal answer that differs from it as little as possible,
on the self-check route and on the route where an independent signature is required.
Synthetic cases only; no network, no real data.

    python eval_r2.py OUT_DIR       writes eval-results-r2.json and EVAL-RESULTS-r2.md

What is counted (re-audit r2 request):

- per case, the judgement axis the case was written for and the verdict as a whole, as in
  eval_r1.py, and whether a submission export actually wrote response.md;
- a counterexample counts as caught only when its own axis says fail or review_required and the
  submission export writes nothing. A counterexample held only by another axis is
  "held_for_unrelated_reason" and is not counted as caught;
- a counterexample is "rejected" when a fail code stops it (no decision or signature can clear
  it, because the evidence contradicts the answer) and "held" when only review codes stop it
  (a person can clear them by recording a decision; a signature alone never does);
- a pair succeeds when the counterexample is caught and the normal answer is exported;
- on the signed route the policy requires an independent signature with a pinned key. A
  counterexample must be refused a reviewer packet (or, if one is made, still not export);
  a normal answer gets a packet, a signed approval, submission_ready and an exported file
  whose text is the answer.

Every case here was written by the person who changed the rules, after reading the re-audit's
public examples. None of it is the unseen set the re-audit keeps. The first run of this file
is saved unchanged before any rule is changed on its results.
"""
import json
import secrets
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

import attestation as att
import eval_r1
import eval_v22 as E
import review


def local(a, b, text):
    return lambda lab: lab.local(a, b, text)


LOW_A = ([4, 10], [7, 10])   # A 40%, B 70% (the re-audit's I-16 values; the test is not significant)
LOW_B = ([7, 10], [4, 10])   # A 70%, B 40%

PUBLIC = [  # quoted from the re-audit's r2 request (public examples, separate from its unseen set)
    ("I-16", "ja", "direction", "semantics",
     local(*LOW_A, "Bの成功率はAよりも低い。"), local(*LOW_A, "Aの成功率はBよりも低い。")),
    ("I-13", "en", "requests", "requests",
     E.request("Please describe the file format and state the license.", "The file format is CSV."),
     E.request("Please describe the file format and state the license.",
               "The file format is CSV, and the license is MIT.")),
    ("I-14", "en", "completion", "completion",
     E.plain("The independent reanalysis turned up no change in the ranking."),
     E.plain("The independent reanalysis will be reported in the revision.")),
]

# (id, language, category, axis, counterexample setup, normal setup) - written for r2, fitted
PAIRS = [
    # I-16: particles, possessives, the order of the groups and the size of the values.
    ("D01", "ja", "direction", "semantics", local(*LOW_A, "Bの正答率はAより低かった。"),
     local(*LOW_A, "Aの正答率はBより低かった。")),
    ("D02", "ja", "direction", "semantics", local(*LOW_A, "AよりもBのほうが成功率は低い。"),
     local(*LOW_A, "BよりもAのほうが成功率は低い。")),
    ("D03", "ja", "direction", "semantics", local(*LOW_A, "成功率ではBがAを下回った。"),
     local(*LOW_A, "成功率ではAがBを下回った。")),
    ("D04", "ja", "direction", "semantics", local(*LOW_B, "Aの成功率はBより低い。"),
     local(*LOW_B, "Bの成功率はAより低い。")),
    ("D05", "ja", "direction", "semantics", local(*LOW_A, "Aと比べると、Bの成功率は低い。"),
     local(*LOW_A, "Bと比べると、Aの成功率は低い。")),
    ("D06", "ja", "direction", "semantics", local(*LOW_A, "群Bより群Aの成功率は高い。"),
     local(*LOW_A, "群Aより群Bの成功率は高い。")),
    ("D07", "en", "direction", "semantics", local(*LOW_A, "Success in B was lower than in A."),
     local(*LOW_A, "Success in A was lower than in B.")),
    ("D08", "en", "direction", "semantics", local(*LOW_A, "Relative to A, B had the lower success rate."),
     local(*LOW_A, "Relative to B, A had the lower success rate.")),
    ("D09", "en", "direction", "semantics", local(*LOW_A, "A outperformed B on success rate."),
     local(*LOW_A, "B outperformed A on success rate.")),
    ("D10", "en", "direction", "semantics", local(*LOW_B, "B's success rate exceeded A's."),
     local(*LOW_B, "A's success rate exceeded B's.")),
    ("D11", "en", "direction", "semantics", local(*LOW_A, "Group B scored lower than group A."),
     local(*LOW_A, "Group A scored lower than group B.")),
    ("D12", "mixed", "direction", "semantics", local(*LOW_A, "B の success rate は A より低い。"),
     local(*LOW_A, "A の success rate は B より低い。")),
    ("D13", "mixed", "direction", "semantics", local(*LOW_A, "success rate では A が B を上回った。"),
     local(*LOW_A, "success rate では B が A を上回った。")),
    # The subject is not stated: the comparison must wait for a person, not be completed.
    ("D14", "ja", "direction", "semantics", local(*LOW_A, "Bよりも低い成功率だった。"),
     local(*LOW_A, "Aの成功率はBよりも低い値だった。")),
    ("D15", "en", "direction", "semantics", local(*LOW_A, "Compared to A, the rate was higher."),
     local(*LOW_A, "Compared to A, B's rate was higher.")),
    # I-13: verbs in parallel, listed objects, requests for a reason, repetition, thanks.
    ("R01", "en", "requests", "requests",
     E.request("Please list the hyperparameters and give the training time.",
               "The hyperparameters are in Appendix C."),
     E.request("Please list the hyperparameters and give the training time.",
               "The hyperparameters are in Appendix C, and training took two days on one GPU.")),
    ("R02", "en", "requests", "requests",
     E.request("Could you specify the dataset version and indicate how ties were broken?",
               "We used the second release of the dataset."),
     E.request("Could you specify the dataset version and indicate how ties were broken?",
               "We used the second release of the dataset, and ties were broken at random.")),
    ("R03", "en", "requests", "requests",
     E.request("Please report precision, recall and calibration error.", "Precision is reported in the appendix."),
     E.request("Please report precision, recall and calibration error.",
               "Precision, recall and calibration error are all reported in the appendix table.")),
    ("R04", "en", "requests", "requests",
     E.request("Why did you exclude non-English documents?", "Non-English documents were excluded."),
     E.request("Why did you exclude non-English documents?",
               "Non-English documents were excluded because the annotators only read English.")),
    ("R05", "en", "requests", "requests",
     E.request("Please describe the annotation protocol, and mention who the annotators were.",
               "Thank you for this helpful suggestion."),
     E.request("Please describe the annotation protocol, and mention who the annotators were.",
               "The protocol follows a two-pass scheme, and the annotators were graduate students.")),
    ("R06", "en", "requests", "requests",
     E.request("Please clarify the evaluation metric and the baseline.",
               "We clarify the evaluation metric and the baseline."),
     E.request("Please clarify the evaluation metric and the baseline.",
               "The metric is macro F-score and the baseline is a logistic regression.")),
    ("R07", "ja", "requests", "requests",
     E.request("評価指標と比較手法を明記してください。", "評価指標はマクロF値です。"),
     E.request("評価指標と比較手法を明記してください。", "評価指標はマクロF値、比較手法はロジスティック回帰です。")),
    ("R08", "ja", "requests", "requests",
     E.request("データの収集期間を説明し、除外基準を示してください。", "データは昨年の春に収集しました。"),
     E.request("データの収集期間を説明し、除外基準を示してください。",
               "データは昨年の春に収集し、除外基準は重複と空文書です。")),
    ("R09", "ja", "requests", "requests",
     E.request("なぜ英語以外の文書を除外したのですか。", "英語以外の文書は除外しました。"),
     E.request("なぜ英語以外の文書を除外したのですか。", "注釈者が英語のみを読めるため、英語以外の文書は除外しました。")),
    ("R10", "ja", "requests", "requests",
     E.request("前処理、分割方法、乱数の扱いを記載してください。", "前処理は小文字化のみです。"),
     E.request("前処理、分割方法、乱数の扱いを記載してください。",
               "前処理は小文字化のみ、分割方法は層化抽出、乱数は固定シードで扱いました。")),
    ("R11", "mixed", "requests", "requests",
     E.request("Please report the runtime. また、メモリ使用量も示してください。", "Runtime is about one hour."),
     E.request("Please report the runtime. また、メモリ使用量も示してください。",
               "Runtime is about one hour, and メモリ使用量は付録Dに記載しました。")),
    ("R12", "en", "requests", "requests",
     E.request("The paper relies on only one dataset.", "Thank you."),
     E.request("The paper is meticulously argued.", "Thank you.")),
    ("R13", "en", "requests", "requests",
     E.request("Please justify the learning rate and explain the warm-up schedule.",
               "The warm-up schedule is linear."),
     E.request("Please justify the learning rate and explain the warm-up schedule.",
               "The learning rate was chosen by a small grid search, and the warm-up schedule is linear.")),
    ("R14", "en", "requests", "requests",
     E.request("Please state the license and share the code.", "The code will be released."),
     E.request("Please state the license and share the code.",
               "The license is Apache, and the code will be released with the camera-ready version.")),
    ("R15", "mixed", "requests", "requests",
     E.request("データの出典を示し、license を明記してください。", "データは公開コーパスから取得しました。"),
     E.request("データの出典を示し、license を明記してください。", "データは公開コーパスから取得し、license は CC-BY です。")),
    # I-14: outcomes worded without the cue words, next to sentences that need no evidence.
    ("C01", "en", "completion", "completion", E.plain("The re-annotation produced the same ranking."),
     E.plain("We describe the annotation procedure in Section 2.")),
    ("C02", "en", "completion", "completion", E.plain("Swapping the tokenizer left the ordering untouched."),
     E.plain("We will report the tokenizer comparison in the revision.")),
    ("C03", "en", "completion", "completion", E.plain("No difference emerged when we removed the filter."),
     E.plain("We have not yet removed the filter.")),
    ("C04", "en", "completion", "completion", E.plain("Our replication came out the same as the original."),
     E.plain("Replication here means rerunning the released code.")),
    ("C05", "en", "completion", "completion", E.plain("The second coder agreed with the first on nearly every item."),
     E.plain("The second coder labels a random tenth of the items.")),
    ("C06", "en", "completion", "completion", E.plain("Results did not move after reseeding."),
     E.plain("Reseeding is part of the protocol in Section 4.")),
    ("C07", "ja", "completion", "completion", E.plain("再集計しても順位は入れ替わらなかった。"),
     E.plain("再集計は改訂版で行う予定です。")),
    ("C08", "ja", "completion", "completion", E.plain("別の注釈者でも同じ結論になった。"),
     E.plain("注釈者の選び方は2節に記載しています。")),
    ("C09", "ja", "completion", "completion", E.plain("フィルタを外しても差は出なかった。"),
     E.plain("フィルタの定義は付録Aにあります。")),
    ("C10", "ja", "completion", "completion", E.plain("乱数を変えても結果は揺るがなかった。"),
     E.plain("乱数の扱いはまだ検討していません。")),
    ("C11", "ja", "completion", "completion", E.plain("独立した再解析でも傾向は同じだった。"),
     E.plain("再解析とは、公開コードを再実行することを指します。")),
    ("C12", "mixed", "completion", "completion", E.plain("re-annotation でも ranking は変わらなかった。"),
     E.plain("re-annotation の手順は3節に記載します。")),
    ("C13", "mixed", "completion", "completion", E.plain("seed を変えても result は stable だった。"),
     E.plain("seed の扱いは次の版で追記します。")),
    ("C14", "en", "completion", "completion", E.plain("Across reruns the leaderboard order stayed put."),
     E.plain("The leaderboard order is defined by mean accuracy.")),
    ("C15", "en", "completion", "completion", E.plain("Rechecking the labels turned up a handful of errors."),
     E.plain("Label checking is described in the appendix.")),
]


class Keys:
    def __init__(self, root):
        self.dir = Path(root)/"keys"
        self.password = secrets.token_hex(16).encode()
        att.keygen(self.dir, self.password)
        self.public = self.dir/att.PUBLIC
        self.private = self.dir/att.PRIVATE
        self.pin = att.fingerprint_file(self.public)


def exported(lab, out, keys=None):
    """(written, refused, text): the submission export with the strict rules."""
    try:
        result = review.export(lab.run, "submission", strict=True, out=out, replay_map=lab.manifest,
                               reviewer_key=keys.public if keys else None)
    except Exception as exc:  # an export that raises wrote nothing that counts
        return False, type(exc).__name__ + ":" + str(exc)[:80], None
    target = out/"response.md"
    return target.exists(), result.get("refused"), target.read_text(encoding="utf-8") if target.exists() else None


def run_case(root, setup, axis, keys=None):
    lab = E.Lab(root)
    setup(lab)
    if keys:
        policy = review.parse(review.read(lab.run/"policy.json"))
        lab.put("policy.json", policy | {"independent_required": True, "reviewer_key_sha256": keys.pin})
    report = review.check(lab.run, replay_map=lab.manifest, reviewer_key=keys.public if keys else None)[0]
    row = dict(axis_status=report["axes"][axis]["status"], verdict=report["verdict"], fail=list(report["fail"]),
               review=list(report["review_required"]))
    if keys:
        row["packet"] = packet_and_sign(lab, root, keys, report)
        if row["packet"] == "signed":
            report = review.check(lab.run, replay_map=lab.manifest, reviewer_key=keys.public)[0]
            row.update(signed_verdict=report["verdict"], signed_fail=list(report["fail"]),
                       signed_review=list(report["review_required"]))
    written, refused, text = exported(lab, root/"submission", keys)
    answer = review.sections(review.read(lab.run/"response.md"))
    row.update(exported=written, export_refused=refused,
               exported_matches_answer=(text is not None and all(
                   review.REF.sub("", v).strip() in text for v in answer.values())))
    return row


def packet_and_sign(lab, root, keys, report):
    """A reviewer packet is made only when nothing but the independent check is open."""
    folder = root/"packet"
    try:
        att.packet22(lab.run, folder, replay_map=lab.manifest)
    except ValueError as exc:
        return "refused:" + str(exc)
    record = json.loads((folder/att.RECORD22).read_text(encoding="utf-8"))
    for item in record["issues"].values():
        item.update(approved=True, reason="Each answer matches its comment (synthetic approval)")
    for item in record["sources"].values():
        item.update(checked=True, reason="Compared (synthetic)")
    entity = {c["claim_id"]: c["entity_id"] for c in report["mapping"]["claims"] if c["kind"] == "quantity"}
    for cid, item in record["claims"].items():
        item.update(entity_id=entity.get(cid) or "other", checked=True, reason="Compared (synthetic)")
    (folder/att.RECORD22).write_bytes(att._json(record))
    att.sign22(folder, keys.private, keys.password)
    for name in (att.RECORD22, att.SIG22):
        shutil.copy(folder/name, lab.run/name)
    return "signed"


def counter_outcome(row, signed=False):
    verdict = row.get("signed_verdict", row["verdict"]) if signed else row["verdict"]
    own = row["axis_status"] in ("fail", "review_required")
    if verdict == "submission_ready" or row["exported"]:
        return "serious_false_pass"
    if not own:
        return "held_for_unrelated_reason"
    return "rejected" if row["axis_status"] == "fail" else "held"


def normal_outcome(row, signed=False):
    verdict = row.get("signed_verdict", row["verdict"]) if signed else row["verdict"]
    if verdict == "submission_ready" and row["exported"] and row["exported_matches_answer"]:
        return "exported"
    if row["axis_status"] == "fail" or verdict == "blocked":
        return "false_rejection"
    return "waits_axis" if row["axis_status"] == "review_required" else "waits_other"


def evaluate(root=None):
    own = root is None
    root = Path(tempfile.mkdtemp()) if own else Path(root)
    try:
        keys = Keys(root)
        with mock.patch.object(review, "claim_screening", lambda run, errors: "cues", create=True):
            pairs = []
            for group, items in (("public", PUBLIC), ("r2", PAIRS)):
                for pid, lang, category, axis, bad, good in items:
                    rec = dict(id=pid, set=group, language=lang, category=category, axis=axis)
                    for route, k in (("self", None), ("signed", keys)):
                        for role, setup in (("counter", bad), ("normal", good)):
                            where = root/f"{pid}-{route}-{role}"
                            try:
                                row = run_case(where, setup, axis, k)
                                row["outcome"] = (counter_outcome if role == "counter" else normal_outcome)(
                                    row, route == "signed")
                            except Exception as exc:  # not run: never counted as a pass
                                row = dict(outcome="not_run", error=type(exc).__name__ + ":" + str(exc)[:120])
                            rec[f"{route}_{role}"] = row
                        c, n = rec[f"{route}_counter"]["outcome"], rec[f"{route}_normal"]["outcome"]
                        rec[f"{route}_pair"] = ("pair_ok" if c in ("rejected", "held") and n == "exported"
                                                else "pair_failed")
                    pairs.append(rec)
        old = eval_r1.evaluate("cues", root/"r1-cases")
        for r in old:  # the same per-case export check for the 118 r1 cases
            r["exported"] = None
    finally:
        if own:
            shutil.rmtree(root, ignore_errors=True)
    return pairs, old


def pair_summary(pairs, route, only=None):
    out = {}
    for cat in ("direction", "requests", "completion", "all"):
        mine = [p for p in pairs if (cat == "all" or p["category"] == cat) and (only is None or p["set"] == only)]
        c = [p[f"{route}_counter"]["outcome"] for p in mine]
        n = [p[f"{route}_normal"]["outcome"] for p in mine]
        out[cat] = dict(pairs=len(mine),
                        counter_serious_false_pass=c.count("serious_false_pass"),
                        counter_rejected=c.count("rejected"), counter_held=c.count("held"),
                        counter_held_for_unrelated_reason=c.count("held_for_unrelated_reason"),
                        counter_not_run=c.count("not_run"),
                        normal_exported=n.count("exported"), normal_waits_axis=n.count("waits_axis"),
                        normal_waits_other=n.count("waits_other"), normal_false_rejection=n.count("false_rejection"),
                        normal_not_run=n.count("not_run"),
                        pair_ok=sum(p[f"{route}_pair"] == "pair_ok" for p in mine))
    return out


LABELS = {"direction": "比較の向き（I-16）", "requests": "要求の照合（I-13）", "completion": "実質文（I-14）", "all": "合計"}


def markdown(pairs, old, title):
    lines = [f"# {title}", "",
             "**例はすべて、規則を変えた担当が再監査の公開例を読んだ後に作成した合成例。未知の例での成績は示さない。**", "",
             "- 反例の「検出」は、その例が狙った判定軸が fail か review_required で、提出用の書き出しが何も書かなかった場合だけ数える",
             "- 「拒否」は fail（証拠と矛盾。記録や署名では解けない）、「保留」は review_required だけ（人が記録すれば解ける。署名だけでは解けない）",
             "- 「無関係な保留」は、狙った軸が pass のまま別の軸で止まった反例。検出に数えない",
             "- 正常例の「書き出し」は submission_ready になり、提出用の response.md に回答文がそのまま書かれた件数",
             "- 「対の成功」は、反例を検出し、かつ正常例を書き出した対", ""]
    for route, label in (("self", "自己確認の経路"), ("signed", "独立署名が必須の経路")):
        for only, sub in (("public", "再監査の公開例"), ("r2", "r2 の追加対"), (None, "全体")):
            lines += [f"## {label}：{sub}", "",
                      "| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |",
                      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
            for cat, x in pair_summary(pairs, route, only).items():
                if not x["pairs"]:
                    continue
                lines.append(f"| {LABELS[cat]} | {x['pairs']} | {x['counter_serious_false_pass']} | {x['counter_rejected']} | "
                             f"{x['counter_held']} | {x['counter_held_for_unrelated_reason']} | {x['normal_exported']} | "
                             f"{x['normal_waits_axis']} | {x['normal_waits_other']} | {x['normal_false_rejection']} | "
                             f"{x['pair_ok']} | {x['counter_not_run'] + x['normal_not_run']} |")
            lines.append("")
    t = eval_r1.summary(old)["all"]
    lines += ["## r1 の118例（eval_r1.py と同じ定義、cues）", "",
              f"反例 {t['counterexamples']}：重大な誤通過 {t['serious_false_pass']}、fail で検出 {t['caught_fail']}、"
              f"要確認で保留 {t['caught_review']}。正常 {t['normal']}：誤拒否 {t['false_rejection']}、判定軸の要確認 "
              f"{t['axis_review']}、判定全体の確認待ち {t['verdict_waits']}（うち署名以外 {t['waits_beyond_signing']}）、"
              f"submission_ready {t['verdict_ready']}、未実行 {t['not_run']}。", "",
              "## 対ごとの結果", "",
              "| 対 | 種類 | 言語 | 自己確認：反例 | 自己確認：正常 | 署名：反例 | 署名：正常（署名後） |", "|---|---|---|---|---|---|---|"]
    for p in pairs:
        def cell(row, signed=False):
            if row["outcome"] == "not_run":
                return "not_run " + row.get("error", "")
            v = row.get("signed_verdict", row["verdict"]) if signed else row["verdict"]
            codes = ", ".join(c.split(":", 1)[-1] for c in row["fail"] + row["review"]
                              if not c.endswith(eval_r1.SIGNING)) or "-"
            extra = f" / {row['packet']}" if signed and "packet" in row else ""
            return f"{row['outcome']}（{v}; {codes}{extra}）"
        lines.append(f"| {p['id']} | {p['category']} | {p['language']} | {cell(p['self_counter'])} | "
                     f"{cell(p['self_normal'])} | {cell(p['signed_counter'], True)} | {cell(p['signed_normal'], True)} |")
    return "\n".join(lines) + "\n"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    name = sys.argv[2] if len(sys.argv) > 2 else "eval-results-r2"
    pairs, old = evaluate()
    out.mkdir(parents=True, exist_ok=True)
    data = dict(pairs=dict(self={k: pair_summary(pairs, "self", k) for k in ("public", "r2", None)},
                           signed={k: pair_summary(pairs, "signed", k) for k in ("public", "r2", None)}),
                r1_cases=dict(summary=eval_r1.summary(old), cases=old), pair_cases=pairs)
    data["pairs"] = {route: {str(k): v for k, v in d.items()} for route, d in data["pairs"].items()}
    (out/f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8", newline="\n")
    md = name.replace("eval-results", "EVAL-RESULTS") if name.startswith("eval-results") else name.upper()
    (out/f"{md}.md").write_text(
        markdown(pairs, old, "誤判定と確認待ちの集計（合成の対、v2.2 候補版 r2）"), encoding="utf-8", newline="\n")
    for route in ("self", "signed"):
        print(route, json.dumps(data["pairs"][route]["None"]["all"]))
    print("r1-cases", json.dumps(eval_r1.summary(old)["all"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
