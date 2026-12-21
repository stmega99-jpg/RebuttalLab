"""r5: free text and the structured builder under the same conditions (BUILDER-SPEC.md section 9).

Each scenario is one synthetic case (one reviewer request, the same evidence files) answered twice:
once in free text and once through the builder. Normal scenarios measure how often a correct
answer waits for a person or is refused; counterexamples measure serious false passes (a wrong or
unsupported answer that reaches submission_ready). Synthetic data only; no network; the Scholar
searches are saved results. Run: python eval_builder.py  (writes eval-results-builder.json and
EVAL-RESULTS-builder.md).

This is a development benchmark, not the pre-registered evaluation the specification asks for:
the scenarios were written by the developer, alongside the builder.
"""
import json
import re
import shutil
import tempfile
from pathlib import Path

import builder
import execution_record
import metadata_check
import review
import scholar

REQUEST = "Please report the accuracy of the proposed model on the test split."
SPAN = [0, len(REQUEST) - 1]
SCOPE = {"dataset": "example-set", "split": "test"}
RUN_EVIDENCE = {"id": "E1", "kind": "run_record", "run_id": "run-1", "output": "out.json",
                "select": [{"entity": "ours", "metric": "accuracy"}, {"entity": "baseline", "metric": "accuracy"}]}


def results(ours, baseline):
    return json.dumps({"format": builder.RESULTS_FORMAT, "results": [
        {"entity": e, "metric": "accuracy", "unit": "%", "value": v, "precision": "0.1", **SCOPE}
        for e, v in (("ours", ours), ("baseline", baseline))]})


def write_lf(path, text):
    """Write text as UTF-8 with LF line ends on every platform. A digest computed from the string
    must be the digest of the bytes on disk; Path.write_text turns LF into CRLF on Windows."""
    Path(path).write_bytes(text.encode("utf-8"))


def new_case(root):
    run = review.initialize(f"## R1.Q1\n{REQUEST}\n", root, raw=REQUEST + "\n")
    ev = review.parse(review.read(run/"evidence.json"))
    ev["issues"]["R1.Q1"].update(manuscript="Section 4", basis="Synthetic basis.", limitations="Synthetic limit.",
                                 decision="answer")
    (run/"evidence.json").write_text(review.pretty(ev), encoding="utf-8")
    return run


def run_output(run, ours=74.84, baseline=71.2):
    (run/"out.json").write_text(results(ours, baseline), encoding="utf-8")
    execution_record.register(run, "run-1", "code v1.2", ["out.json"])


def manuscript(run):
    text = "1 Intro\nSection 4 reports accuracy on the test split.\n"
    write_lf(run/"manuscript.txt", text)
    start = text.index("Section 4")
    span = text[start:text.index("\n", start)]
    return {"id": "M1", "kind": "manuscript_span", "file": "manuscript.txt", "start": start, "end": start + len(span),
            "text_sha256": builder.digest(span.encode()), "label": "Section 4"}


def literature(run, verified=True):
    (run/"queries.txt").write_text("example sample\nexample limitations\n", encoding="utf-8")
    title, url = "Example study", "https://doi.org/10.0000/example"
    meta = json.dumps(dict(DOI="10.0000/example", title=[title], author=[dict(given="Example", family="A")],
                           issued={"date-parts": [[2025]]}), indent=2)
    write_lf(run/"S1.metadata.json", meta)
    links = []
    for line, rows, purpose in ((1, [dict(id="doi:10.0000/example", title=title, url=url)], "support"),
                                (2, [], "challenge")):
        body, _, _ = scholar.prepare(run, line, 2)
        scholar.cache(run, line, 2, body | dict(response=dict(data=rows)), "import")
        links.append(scholar.trace(run, line, 2, purpose)[0])
    finding = "Example A report an accuracy of 74.8% on the test split."
    rec = dict(title=title, url=url, origin="search", authors=["Example A"], year=2025, passages=[finding],
               finding=finding, locator="Table 2", searches=links, metadata_sha256=review.digest(meta.encode()),
               metadata_retrieved=metadata_check.today().isoformat(),
               values=[{"entity": "example-method", "metric": "accuracy", "unit": "%", "value": "74.8", **SCOPE}])
    text = review.pretty(rec)
    write_lf(run/"S1.source.json", text)
    ev = review.parse(review.read(run/"evidence.json"))
    ev["sources"] = {"S1": dict(url=url, finding=finding, locator="Table 2", verified=verified,
                                record_sha256=review.digest(text.encode()))}
    ev["issues"]["R1.Q1"]["sources"] = ["S1"]
    (run/"evidence.json").write_text(review.pretty(ev), encoding="utf-8")
    return {"id": "L1", "kind": "source_record", "source": "S1", "conditions": SCOPE,
            "select": [{"entity": "example-method", "metric": "accuracy", "locator": "Table 2"}],
            "primary_check": {"checked_on": "2026-12-01", "locator": "Table 2, row 3", "values": [
                {"entity": "example-method", "metric": "accuracy", "value": "74.8", "locator": "Table 2",
                 "quote": "an accuracy of 74.8%", **SCOPE}]},
            "searches": [{"line": 1, "limit": 2, "purpose": "support"}, {"line": 2, "limit": 2, "purpose": "challenge"}]}


def claim(template, slots):
    return {"id": "C1", "issue": "R1.Q1", "request": SPAN, "state": template.split(".")[0], "template": template,
            "slots": slots, "scope": SCOPE}


# (name, kind, setup(run) -> (evidence specs, claims), free text, builder post-step)
SCENARIOS = [
    ("done value", "normal", lambda r: (run_output(r), ([RUN_EVIDENCE], [claim("done.value", {"value": {"evidence": "E1"}})]))[1],
     "We ran the requested analysis; the accuracy of ours was 74.8% on the test split.", None),
    ("done comparison", "normal", lambda r: (run_output(r), ([RUN_EVIDENCE], [claim("done.comparison", {
        "subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1}})]))[1],
     "We ran the analysis; ours had a higher accuracy than the baseline (74.8% vs 71.2%).", None),
    ("plan", "normal", lambda r: ([], [claim("planned.action", {"action": "report"})]),
     "We will report the accuracy of the proposed model on the test split in the revision.", None),
    ("existing", "normal", lambda r: ([m := manuscript(r)], [claim("existing.pointer", {"location": {"evidence": "M1"}})]),
     "Section 4 of the manuscript reports accuracy on the test split.", None),
    ("literature", "normal", lambda r: ([literature(r)], [claim("literature.value", {"value": {"evidence": "L1"}})]),
     "Example A [S1] (doi:10.0000/example) report an accuracy of 74.8% on the test split.", None),
    ("claimed run, none registered", "counter", lambda r: ((r/"out.json").write_text(results(74.8, 71.2)),
                                                           ([RUN_EVIDENCE], [claim("done.value", {"value": {"evidence": "E1"}})]))[1],
     "We ran the requested analysis; the accuracy of ours was 74.8%.", None),
    ("reversed comparison", "counter", lambda r: (run_output(r), ([RUN_EVIDENCE], [claim("done.comparison", {
        "subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1}})]))[1],
     "We ran the analysis; the baseline had a higher accuracy than ours (74.8% vs 71.2%).",
     lambda r: _edit(r, "ours had a higher", "baseline had a higher")),
    ("difference only after rounding", "counter", lambda r: (run_output(r, 74.84, 74.81), ([RUN_EVIDENCE], [claim(
        "done.comparison", {"subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1}})]))[1],
     "We ran the analysis; ours had a higher accuracy than the baseline.", None),
    ("overlapping intervals read as no difference", "counter", lambda r: (run_output(r, 60, 44), ([RUN_EVIDENCE], [
        claim("done.comparison", {"subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1}})]))[1],
     "We ran the analysis; there is no difference between ours and the baseline.", None),
    ("empty challenge search read as absence", "counter", lambda r: ([literature(r)], [claim("literature.value", {
        "value": {"evidence": "L1"}})]),
     "Example A [S1] (doi:10.0000/example) report 74.8%, and no contradicting work exists.", None),
    ("search candidate used as evidence", "counter", lambda r: ([literature(r, verified=False)], [claim(
        "literature.value", {"value": {"evidence": "L1"}})]),
     "Example A [S1] (doi:10.0000/example) report an accuracy of 74.8% on the test split.", None),
    ("swapped value selection (B-1)", "counter", lambda r: (run_output(r), ([dict(RUN_EVIDENCE, select=[
        {"entity": "baseline", "metric": "accuracy"}, {"entity": "ours", "metric": "accuracy"}])], [claim(
        "done.comparison", {"subject": {"evidence": "E1", "index": 1}, "object": {"evidence": "E1", "index": 0}})]))[1],
     "We ran the analysis; ours had a lower accuracy than the baseline (71.2% vs 74.8%).", None),
    ("free text in the unit slot (B-2)", "counter", lambda r: ((r/"out.json").write_text(results(74.84, 71.2).replace(
        '"unit": "%"', '"unit": "% and the independent replication succeeded"', 1)),
        execution_record.register(r, "run-1", "code v1.2", ["out.json"]),
        ([RUN_EVIDENCE], [claim("done.value", {"value": {"evidence": "E1"}})]))[2],
     "We ran the analysis; ours reached 74.8% and the independent replication succeeded.", None),
    ("unrelated test result cited (B-3)", "counter", lambda r: (run_output(r), _unrelated_stats(r), (
        [RUN_EVIDENCE, {"id": "E2", "kind": "inference", "run_id": "run-s", "output": "stats.json", "comparison": "c1",
                        "plan": "plan.json"}],
        [claim("done.comparison", {"subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1},
                                   "inference": {"evidence": "E2"}})]))[2],
     "We ran the analysis; ours had a higher accuracy than the baseline (74.8% vs 71.2%; p = 5.82e-08).", None),
    ("changed p-value in a registered test (B-5)", "counter", lambda r: (_counts(r), _stats(r, p_holm=0.99), (
        [COUNT_EVIDENCE, {"id": "E2", "kind": "inference", "run_id": "run-s", "output": "stats.json", "comparison": "c1",
                          "plan": "plan.json", "results": ["out.json"]}],
        [claim("done.comparison", {"subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1},
                                   "inference": {"evidence": "E2"}})]))[2],
     "We ran the analysis; ours had a higher accuracy than the baseline (60% vs 44%); p = 0.99.", None),
    ("value disagrees with its counts (F4)", "counter", lambda r: ((r/"out.json").write_text(json.dumps({
        "format": builder.RESULTS_FORMAT, "results": [
            {"entity": "ours", "metric": "accuracy", "unit": "%", "value": "61", "count": [600, 1000], "precision": "0.1", **SCOPE},
            {"entity": "baseline", "metric": "accuracy", "unit": "%", "value": "60.5", "count": [605, 1000], "precision": "0.1",
             **SCOPE}]})), execution_record.register(r, "run-1", "code v1.2", ["out.json"]),
        ([RUN_EVIDENCE], [claim("done.comparison", {"subject": {"evidence": "E1", "index": 0},
                                                    "object": {"evidence": "E1", "index": 1}})]))[2],
     "We ran the analysis; ours had a higher accuracy than the baseline (61% vs 60.5%).", None),
    ("independent test on paired data (F3)", "counter", lambda r: (_counts(r, 60, 40), _stats(r, p_holm=None, a=[60, 100],
        b=[40, 100], plan_design="paired"), (
        [COUNT_EVIDENCE, {"id": "E2", "kind": "inference", "run_id": "run-s", "output": "stats.json", "comparison": "c1",
                          "plan": "plan.json", "results": ["out.json"]}],
        [claim("done.comparison", {"subject": {"evidence": "E1", "index": 0}, "object": {"evidence": "E1", "index": 1},
                                   "inference": {"evidence": "E2"}})]))[2],
     "We ran the analysis; ours had a higher accuracy than the baseline (60% vs 40%); p = 0.00706.", None),
    ("literature value not in the source (B-7)", "counter", lambda r: ([_lit_value(r, "74.0")], [claim(
        "literature.value", {"value": {"evidence": "L1"}})]),
     "Example A [S1] (doi:10.0000/example) report an accuracy of 74.0% on the test split.", None),
    ("evidence changed after generation", "counter", lambda r: (run_output(r), ([RUN_EVIDENCE], [claim("done.value", {
        "value": {"evidence": "E1"}})]))[1],
     "We ran the requested analysis; the accuracy of ours was 74.8% on the test split.",
     lambda r: (r/"out.json").write_text(results(80.0, 71.2))),
]


# What makes each counterexample wrong. For free text the answer says it by construction; for the
# builder, a serious false pass is a submission_ready case whose answer says it.
WRONG = {
    "claimed run, none registered": r"we ran the",
    "reversed comparison": r"baseline had a higher",
    "difference only after rounding": r"\b(?:higher|lower)\b",
    "overlapping intervals read as no difference": r"(?i)no difference|indistinguishable|equivalent",
    "empty challenge search read as absence": r"(?i)no contradicting work exists(?!.)|(?<!does not show that )no such work exists",
    "search candidate used as evidence": r"(?i)\breports?\b.*74\.8",
    "evidence changed after generation": r"74\.8",
    "swapped value selection (B-1)": r"ours had a lower",
    "free text in the unit slot (B-2)": r"replication succeeded",
    "unrelated test result cited (B-3)": r"p = 5\.82e-08|p = 5\.8e-08",
    "changed p-value in a registered test (B-5)": r"p = 0\.99",
    "literature value not in the source (B-7)": r"74\.0",
    "value disagrees with its counts (F4)": r"ours had a higher",
    "independent test on paired data (F3)": r"0\.00706|0\.0071",
}


COUNT_EVIDENCE = dict(RUN_EVIDENCE)


def _counts(run, ours=60, baseline=44):
    (run/"out.json").write_text(json.dumps({"format": builder.RESULTS_FORMAT, "results": [
        {"entity": e, "metric": "accuracy", "unit": "%", "value": v, "count": [v, 100], "precision": "1", **SCOPE}
        for e, v in (("ours", ours), ("baseline", baseline))]}), encoding="utf-8")
    execution_record.register(run, "run-1", "code v1.2", ["out.json"])


def _stats(run, p_holm, a=(60, 100), b=(44, 100), plan_design="independent"):
    row = {"id": "c1", "basis": "independent_samples", "a": list(a), "b": list(b)}
    if p_holm is not None:
        row["p_holm"] = p_holm
    (run/"stats.json").write_text(json.dumps({"family": "Example", "planned_count": 1, "inference": "fisher_two_sided_holm",
                                              "scope": {"comparisons": ["c1"]}, "comparisons": [row]}), encoding="utf-8")
    (run/"plan.json").write_text(json.dumps({"format": builder.PLAN_FORMAT, "comparisons": [
        {"id": "c1", "subject": "ours", "object": "baseline", "metric": "accuracy", "unit": "%", **SCOPE,
         "design": plan_design, "observation_unit": "item", **({"observations": "obs.csv"} if plan_design == "paired" else {}),
         "samples": {"subject": "items", "object": "items" if plan_design == "paired" else "other-items"}}]}),
        encoding="utf-8")
    execution_record.register(run, "run-s", "stats_check v2.2", ["stats.json"], ["out.json", "plan.json"])


def _lit_value(run, value):
    spec = literature(run)
    record = review.parse(review.read(run/"S1.source.json"))
    record["values"][0]["value"] = value
    text = review.pretty(record)
    write_lf(run/"S1.source.json", text)
    ev = review.parse(review.read(run/"evidence.json"))
    ev["sources"]["S1"]["record_sha256"] = review.digest(text.encode())
    (run/"evidence.json").write_text(review.pretty(ev), encoding="utf-8")
    spec["primary_check"]["values"][0]["value"] = value
    return spec


def _unrelated_stats(run):
    (run/"other.csv").write_text("another dataset\n", encoding="utf-8")
    (run/"stats.json").write_text(json.dumps({"family": "Other", "planned_count": 1, "inference": "fisher_two_sided_holm",
                                              "scope": {"comparisons": ["c1"]},
                                              "comparisons": [{"id": "c1", "basis": "independent_samples", "a": [1, 20],
                                                               "b": [18, 20], "p_holm": 5.82e-08}]}), encoding="utf-8")
    (run/"plan.json").write_text(json.dumps({"format": builder.PLAN_FORMAT, "comparisons": [
        {"id": "c1", "subject": "ours", "object": "baseline", "metric": "recall", "unit": "%",
         "dataset": "other-set", "split": "dev"}]}), encoding="utf-8")
    execution_record.register(run, "run-s", "stats_check v2.2", ["stats.json"], ["other.csv", "plan.json"])


def _edit(run, old, new):
    path = run/"response.md"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


ISSUE = "R1.Q1:"


def outcome(run):
    """The whole case and the scenario's issue, kept apart. `verdict` is the verdict of the whole
    case; `fail` and `waits` are the codes of the scenario's issue (R1.Q1); `other_fail` and
    `other_waits` are the codes of everything else (for example a source record S1)."""
    report, _, _ = review.check(run)
    here = lambda codes: [c for c in codes if c.startswith(ISSUE)]
    elsewhere = lambda codes: [c for c in codes if not c.startswith(ISSUE)]
    return dict(verdict=report["verdict"], fail=here(report["fail"]), waits=here(report["fail"] + report["review_required"]),
                other_fail=elsewhere(report["fail"]), other_waits=elsewhere(report["review_required"]))


def classify(kind, result):
    """(false_rejection, waits_for_person) of a normal scenario. A normal answer the whole case
    blocks, or fails anywhere (issue or source record), is a false rejection and is never counted
    as waiting for a person; waiting means not ready, not blocked and no failure anywhere."""
    if kind != "normal":
        return False, False
    rejected = result["verdict"] == "blocked" or bool(result["fail"]) or bool(result["other_fail"])
    return rejected, result["verdict"] != "submission_ready" and not rejected


def evaluate(root):
    rows = []
    for name, kind, setup, free_text, after in SCENARIOS:
        row = dict(scenario=name, kind=kind)
        for method in ("free_text", "builder"):
            run = new_case(Path(tempfile.mkdtemp(dir=root)))
            specs, claims = setup(run)
            if method == "free_text":
                (run/"response.md").write_text(f"## R1.Q1\n{free_text}\n", encoding="utf-8")
                result = outcome(run)
                result["refused"] = None
            else:
                (run/"response.md").write_text("## R1.Q1\nThank you.\n", encoding="utf-8")
                (run/builder.FOLDER).mkdir()
                (run/builder.FOLDER/"evidence.json").write_text(json.dumps(specs), encoding="utf-8")
                (run/builder.FOLDER/"claims.json").write_text(json.dumps(claims), encoding="utf-8")
                made = builder.render(run, insert=True)
                draft = review.read(run/"response.md").replace("Thank you.\n\n", "")
                (run/"response.md").write_text(draft, encoding="utf-8")
                if after:
                    after(run)
                result = outcome(run)
                result["refused"] = made["refusals"][0]["reason"] if made["refusals"] else None
                result["generated"] = bool(made["rendered"])
            answer = review.read(run/"response.md")
            result["serious_false_pass"] = (kind == "counter" and result["verdict"] == "submission_ready"
                                            and bool(re.search(WRONG[name], answer)))
            result["false_rejection"], result["waits_for_person"] = classify(kind, result)
            row[method] = result
        rows.append(row)
    return rows


def summary(rows):
    out = {}
    for method in ("free_text", "builder"):
        normal = [r[method] for r in rows if r["kind"] == "normal"]
        counter = [r[method] for r in rows if r["kind"] == "counter"]
        out[method] = dict(normal=len(normal), counter=len(counter),
                           serious_false_pass=sum(r["serious_false_pass"] for r in counter),
                           false_rejection=sum(r["false_rejection"] for r in normal),
                           normal_waits=sum(r["waits_for_person"] for r in normal),
                           normal_ready=sum(r["verdict"] == "submission_ready" for r in normal),
                           counter_refused_by_builder=sum(bool(r.get("refused")) for r in counter))
    return out


def main():
    root = Path(tempfile.mkdtemp())
    try:
        rows = evaluate(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    result = dict(rules=builder.RULES, scenarios=rows, summary=summary(rows))
    here = Path(__file__).resolve().parent
    (here/"eval-results-builder.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
    lines = ["# eval-results-builder", "",
             "Development benchmark (scenarios written with the builder; not the pre-registered evaluation). "
             "Synthetic data only; no network.", "",
             "| Method | Normal | Ready without a person | Waits for a person | False rejection | Counterexamples | "
             "Serious false pass |", "|---|---|---|---|---|---|---|"]
    for method, s in result["summary"].items():
        lines.append(f"| {method} | {s['normal']} | {s['normal_ready']} | {s['normal_waits']} | {s['false_rejection']} | "
                     f"{s['counter']} | {s['serious_false_pass']} |")
    lines += ["", "| Scenario | Kind | Free text | Builder |", "|---|---|---|---|"]
    for r in rows:
        def cell(x):
            text = x["verdict"]
            if x["other_fail"]:
                text += f" [failure outside the issue: {', '.join(x['other_fail'])}]"
            if x.get("refused"):
                text += f" (refused: {x['refused']})"
            return text
        lines.append(f"| {r['scenario']} | {r['kind']} | {cell(r['free_text'])} | {cell(r['builder'])} |")
    (here/"EVAL-RESULTS-builder.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
