"""r3.1 evaluation: what total classification costs and what it catches. Synthetic cases only; no
network.

    python eval_r31.py OUT_DIR [NAME]     writes NAME.json and NAME.md (default eval-results-r31)

Two parts:

1. The pairs of eval_r3.py (dev, eval, r2-public, r2) on the self-check route and on the route
   that requires an independent signature, counted as in eval_r2.py.
2. Per normal answer and per counterexample on the self-check route (the pairs above and the 118
   r1 cases), with the default rules:
   - waits: at least one answer sentence waits as unclassified (claim_unclassified);
   - sentences: how many sentences wait, with and without the filler answers of the other issue
     ("Example answer.", "Example text.", "Example comment.");
   - after: the verdict once a person records a proper decision (not_a_claim, other_statement)
     for every waiting sentence; a normal answer then counts as exported, waiting for something
     else, or rejected (blocked = false rejection);
   - for counterexamples, how many would pass if a person wrongly cleared every waiting sentence
     (caught by total classification alone). These depend on the person's reading.

The first run of this file on the r3.1 rules is saved unchanged before any rule is changed.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import eval_r1
import eval_r2 as R2
import eval_r3 as R3
import eval_v22 as E
import ledger
import review

FILLERS = {"Example answer.", "Example text.", "Example comment."}
GROUPS = (("dev", R3.DEV), ("eval", R3.EVAL), ("r2-public", R2.PUBLIC), ("r2", R2.PAIRS))


def waiting(run, replay_map):
    """[(issue, sentence)] of the sentences that wait as unclassified."""
    review.prepare(run, replay_map=replay_map)
    data = json.loads(review.read(run/ledger.FOLDER/"candidates.json"))
    answers = review.sections(review.read(run/"response.md"))
    return [(c["issue"], answers[c["issue"]][c["start"]:c["end"]].strip(), c["id"])
            for c in data["candidates"] if c["kind"] == "claim" and c["status"] != "cleared"]


def clear_all(run, ids):
    path = run/ledger.FILE
    data = json.loads(review.read(path))
    for i in ids:
        data["items"][i].update(decision="not_a_claim", reason="Read by hand (synthetic evaluation)",
                                fields={"category": "other_statement"})
    path.write_bytes(review.pretty(data).encode())


def measure(root, setup, axis, counter):
    lab = E.Lab(root)
    setup(lab)
    report = review.check(lab.run, replay_map=lab.manifest)[0]
    held = waiting(lab.run, lab.manifest)
    row = dict(verdict=report["verdict"], axis_status=report["axes"][axis]["status"],
               waits=bool(held), sentences=len(held),
               sentences_without_filler=sum(1 for _, s, _ in held if s not in FILLERS),
               held=[[i, s] for i, s, _ in held], fail=list(report["fail"]),
               review=list(report["review_required"]))
    clear_all(lab.run, [i for _, _, i in held])
    after = review.check(lab.run, replay_map=lab.manifest)[0]
    row.update(after_verdict=after["verdict"], after_fail=list(after["fail"]),
               after_review=list(after["review_required"]))
    if counter:
        row["outcome"] = ("serious_false_pass" if report["verdict"] == "submission_ready" else
                          "caught_fail" if report["fail"] else "caught_review")
        row["passes_if_wrongly_cleared"] = after["verdict"] == "submission_ready"
    else:
        row["outcome"] = ("false_rejection" if report["verdict"] == "blocked" else
                          "ready" if report["verdict"] == "submission_ready" else "waits")
        row["after_outcome"] = ("false_rejection" if after["verdict"] == "blocked" else
                                "ready" if after["verdict"] == "submission_ready" else "waits_other")
    return row


def cases():
    for group, items in GROUPS:
        for pid, lang, category, axis, bad, good in items:
            yield group, pid, lang, category, axis, True, bad
            yield group, pid, lang, category, axis, False, good
    for index, (lang, category, axis, counter, kind, setup) in enumerate(eval_r1.CASES):
        yield "r1-cases", f"{index:03d}", lang, category, axis, counter, setup


def rates(rows):
    normal = [r for r in rows if not r["counter"] and "outcome" in r and r["outcome"] != "not_run"]
    counter = [r for r in rows if r["counter"] and "outcome" in r and r["outcome"] != "not_run"]
    waits = [r for r in normal if r["waits"]]
    n = len(normal) or 1
    return dict(
        normal=len(normal),
        normal_waits_for_confirmation=len(waits),
        confirmation_wait_rate=round(len(waits) / n, 4),
        normal_waits_without_filler=sum(1 for r in normal if r["sentences_without_filler"]),
        confirmation_wait_rate_without_filler=round(sum(1 for r in normal if r["sentences_without_filler"]) / n, 4),
        sentences_to_confirm=sum(r["sentences"] for r in normal),
        sentences_to_confirm_without_filler=sum(r["sentences_without_filler"] for r in normal),
        sentences_per_waiting_answer=round(sum(r["sentences"] for r in waits) / (len(waits) or 1), 2),
        normal_ready_before=sum(r["outcome"] == "ready" for r in normal),
        normal_ready_after_confirmation=sum(r["after_outcome"] == "ready" for r in normal),
        normal_waits_other_after_confirmation=sum(r["after_outcome"] == "waits_other" for r in normal),
        false_rejections=sum(r["outcome"] == "false_rejection" for r in normal),
        false_rejection_rate=round(sum(r["outcome"] == "false_rejection" for r in normal) / n, 4),
        counterexamples=len(counter),
        counter_serious_false_pass=sum(r["outcome"] == "serious_false_pass" for r in counter),
        counter_caught_only_by_total_classification=sum(r["passes_if_wrongly_cleared"] for r in counter),
        not_run=sum(1 for r in rows if r.get("outcome") == "not_run"))


def evaluate(root=None):
    own = root is None
    root = Path(tempfile.mkdtemp()) if own else Path(root)
    try:
        (root/"pairs").mkdir(parents=True, exist_ok=True)
        pairs, _ = R3.evaluate(root/"pairs")
        rows = []
        for k, (group, pid, lang, category, axis, counter, setup) in enumerate(cases()):
            row = dict(group=group, id=pid, language=lang, category=category, axis=axis, counter=counter)
            try:
                row.update(measure(root/f"m{k:04d}", setup, axis, counter))
            except Exception as exc:  # never counted as a pass
                row.update(outcome="not_run", error=type(exc).__name__ + ":" + str(exc)[:120])
            rows.append(row)
    finally:
        if own:
            shutil.rmtree(root, ignore_errors=True)
    return pairs, rows


def summary(pairs, rows):
    groups = ("dev", "eval", "r2-public", "r2", "r1-cases")
    return dict(pairs=R3.summary(pairs),
                rates={g: rates([r for r in rows if r["group"] == g]) for g in groups} |
                {"all": rates(rows), "pairs-only": rates([r for r in rows if r["group"] != "r1-cases"])})


def markdown(data, title):
    lines = ["# " + title, "", "合成データのみ。通信なし。自己確認の経路・既定の規則（全域分類）。", "",
             "## 確認待ち率・確認対象の文数・誤拒否率（正常回答）", "",
             "| 組 | 正常 | 確認待ち | 確認待ち率 | 見本回答を除く確認待ち率 | 確認対象の文 | 見本回答を除く文 | 待つ回答1件あたりの文 | 確認前に提出可 | 確認後に提出可 | 確認後も別の理由で待ち | 誤拒否 | 誤拒否率 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, r in data["summary"]["rates"].items():
        lines.append(f"| {g} | {r['normal']} | {r['normal_waits_for_confirmation']} | {r['confirmation_wait_rate']:.1%} | "
                     f"{r['confirmation_wait_rate_without_filler']:.1%} | {r['sentences_to_confirm']} | "
                     f"{r['sentences_to_confirm_without_filler']} | {r['sentences_per_waiting_answer']} | "
                     f"{r['normal_ready_before']} | {r['normal_ready_after_confirmation']} | "
                     f"{r['normal_waits_other_after_confirmation']} | {r['false_rejections']} | {r['false_rejection_rate']:.1%} |")
    lines += ["", "## 反例", "", "| 組 | 反例 | 重大な誤通過 | 人が誤って確認待ちを全部解いた場合に通るもの |", "|---|---|---|---|"]
    for g, r in data["summary"]["rates"].items():
        lines.append(f"| {g} | {r['counterexamples']} | {r['counter_serious_false_pass']} | "
                     f"{r['counter_caught_only_by_total_classification']} |")
    lines += ["", "## eval_r3.py の組（r3.1 の規則で再実行）", ""]
    for route in ("self", "signed"):
        for group in ("dev", "eval", "r2-public", "r2"):
            lines.append(f"- {route} {group}: " + json.dumps(data["summary"]["pairs"][route][group]["all"]))
    return "\n".join(lines) + "\n"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    name = sys.argv[2] if len(sys.argv) > 2 else "eval-results-r31"
    pairs, rows = evaluate()
    data = dict(format="rebuttallab-eval-r31", summary=summary(pairs, rows), cases=rows, pairs=pairs)
    (out/f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out/f"{name}.md").write_text(markdown(data, name), encoding="utf-8")
    for g, r in data["summary"]["rates"].items():
        print(g, json.dumps(r))


if __name__ == "__main__":
    main()
