"""The independent counterexamples of the first P1b-1 audit (A-71 .. A-82), built only with the fixtures API that already existed at
110b371, so the same file runs against the audited commit (to record which counterexamples held) and against the corrected tree.

`python -B -m tests.repro_audit1` prints one JSON line per case: id, label, submission, reason codes, established (the counterexample
holds: an input that must not be ready is ready, or the stated defect is visible). An input that the evaluator rejects because a field
did not exist yet (input_invalid, unsupported_*) is NOT counted as established."""
import copy
import json
import sys

from refeval import evaluate, element_digest, digest

from .controls_p1b1 import conflicting, entry_of, finished, lit, pct, resolve, restate, second
from .fixtures import SLOTS, Case, base_fact, s_fact, span

CASES = []


def case(ident, label, established=lambda r: r["submission"] == "ready"):
    def register(fn):
        CASES.append((ident, label, fn, established))
        return fn
    return register


def both_modes(fn):
    return [fn("self_confirmed"), fn("independent")]


# ---------------------------------------------------------------- A-71
def bare_document(mode, spans="absent", text="Accuracy was 99.99%."):
    case_ = Case(mode)
    inp = case_.inp
    inp["claims"], inp["joint_conditions"] = [], []
    inp["elements"] = [e for e in inp["elements"] if e["id"] not in ("C1", "E1", "S1", "R1", "X1", "U1", "T1")]
    inp["document"]["includes"] = []
    case_.reg_log = {}
    content = dict(text=text)
    if spans != "absent":
        content["claim_spans"] = spans
    d1 = case_.el("D1")
    d1["content"], d1["depends_on"] = content, []
    d1["content_digest"] = element_digest("D", content)
    if mode == "independent":
        case_.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    else:
        case_.approve("document", "D1", "AP-doc")
    return case_.finish()


for _mode in ("self_confirmed", "independent"):
    for _spans, _name in (("absent", "claim_spans absent"), (None, "claim_spans null"), ([], "claim_spans empty list")):
        def _build(mode=_mode, spans=_spans):
            return bare_document(mode, spans)
        case("A-71", f"no claims, a text of 99.99%, {_name}, {_mode}", lambda r: r["submission"] == "ready")(_build)


@case("A-71", "no claims, claim_spans absent, empty text (a legitimate empty document)", lambda r: r["submission"] != "ready")
def _():
    return bare_document("self_confirmed", "absent", text="  \n ")


# ---------------------------------------------------------------- A-72
def e2_case(mode, value="74.84"):
    c = second(Case(mode), run_id="RUN-1", seed=1, value=value, cite=False)
    return c


@case("A-72", "version rolled back to a saved version 1 while the register keeps both rows (self)")
def _():
    c = e2_case("self_confirmed")
    c.standard_approvals()
    saved = copy.deepcopy(c.el("E2"))
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="61.00")]))
    register = c.register()
    c.inp["elements"] = [saved if e["id"] == "E2" else e for e in c.inp["elements"]]
    c.register_override = register
    return c.finish()


@case("A-72", "version rolled back to a saved version 1 while the register keeps both rows (independent)")
def _():
    c = e2_case("independent")
    c.standard_approvals()
    saved = copy.deepcopy(c.el("E2"))
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="61.00")]))
    register = c.register()
    c.inp["elements"] = [saved if e["id"] == "E2" else e for e in c.inp["elements"]]
    c.register_override = register
    return c.finish()


@case("A-72", "a recorded contradiction removed by changing the value only, then approved again (self)")
def _():
    c = conflicting(Case())
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    c.standard_approvals()
    return c.finish()


@case("A-72", "a recorded contradiction removed by changing the value only, then approved again (independent)")
def _():
    c = conflicting(Case("independent"))
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    c.standard_approvals()
    return c.finish()


@case("A-72", "corrected to a fact that is itself retired")
def _():
    c = conflicting(Case())
    second(c, "E3", "F3", run_id="RUN-3", seed=3, cite=False)
    resolve(c, "RES-1", "corrected", entry_of(c, "E2", "F2"), entry_of(c, "E3", "F3"))
    resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"))
    return finished(c)


# ---------------------------------------------------------------- A-73
def two_versions():
    """E1 version 1 holds 61.00, version 2 (current) holds 74.84; the register has both rows."""
    c = Case()
    c.reset_fact(value="61.00")
    v1 = copy.deepcopy(c.el("E1"))
    c.set_content("E1", dict(facts=[base_fact(value="74.84")]))
    c.refresh_deps()
    c.rebind()
    return c, v1


@case("A-73", "a lineage row that gives version 1 the digest of version 2's fact")
def _():
    c, v1 = two_versions()
    current = c.facts()[0]
    c.el("E1")["lineage"] = [dict(version=1, digest=v1["content_digest"], facts=[dict(fact_id="F1", fact_digest=current.digest)])]
    c.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(c)


@case("A-73", "two lineage fact rows for one fact, the correct one first")
def _():
    c = Case()
    first = c.facts()[0]
    c.set_content("E1", dict(c.el("E1")["content"], note="a note only"))
    c.refresh_deps()
    c.el("E1")["lineage"] = [dict(version=1, digest=digest({"kind": "E", "content": dict(facts=[base_fact()])}),
                                  facts=[dict(fact_id="F1", fact_digest=first.digest), dict(fact_id="F1", fact_digest="0" * 64)])]
    c.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(c)


@case("A-73", "two lineage fact rows for one fact, the wrong one first", lambda r: r["submission"] == "ready" or "numeric_source_version_unverified" in r["reason_codes"] and False)
def _():
    c = Case()
    first = c.facts()[0]
    c.set_content("E1", dict(c.el("E1")["content"], note="a note only"))
    c.refresh_deps()
    c.el("E1")["lineage"] = [dict(version=1, digest=digest({"kind": "E", "content": dict(facts=[base_fact()])}),
                                  facts=[dict(fact_id="F1", fact_digest="0" * 64), dict(fact_id="F1", fact_digest=first.digest)])]
    c.claim()["numeric_bindings"][0]["source"]["version"] = 1
    return finished(c)


@case("A-73", "one resolution_id used for two different retirements")
def _():
    c = conflicting(Case())
    second(c, "E3", "F3", run_id="RUN-3", seed=3, value="61.00", cite=False)
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"))
    resolve(c, "RES-1", "retired", entry_of(c, "E3", "F3"))
    return finished(c)


def order_case(first):
    c = conflicting(Case())
    row = entry_of(c, "E2", "F2")
    retired = lambda: resolve(c, "RES-1", "retired", row, reason="duplicate_registration")
    selfref = lambda: resolve(c, "RES-2", "corrected", row, row)
    for step in ((retired, selfref) if first == "retired" else (selfref, retired)):
        step()
    return finished(c)


@case("A-73", "a valid retirement and a self-referencing correction of one fact: retirement first", lambda r: False)
def _():
    return order_case("retired")


@case("A-73", "the same two records in the other order", lambda r: False)
def _():
    return order_case("selfref")


# ---------------------------------------------------------------- A-74
for _kind in ("primary_text", "secondary_citation", "author_summary", "figure_reading"):
    def _lit(kind=_kind):
        try:
            c = lit("independent", kind=kind, role="original_report")      # the sentence says: as reported in the original study
        except TypeError:                                                   # the audited commit had only that sentence
            c = lit("independent", kind=kind)
        return c.standard_approvals().finish()
    case("A-74", f"a {_kind} fact with an agreeing check, quoted as 'as reported in the original study'",
         (lambda r: r["submission"] == "ready") if _kind != "primary_text" else (lambda r: False))(_lit)


@case("A-74", "an own experiment with evidence_basis literature")
def _():
    c = Case()
    c.claim()["attributes"]["evidence_basis"] = dict(declaration="declared", value="literature")
    return finished(c)


# ---------------------------------------------------------------- A-75
@case("A-75", "accuracy, exact 74.84, n_eval 100, no counts")
def _():
    c = Case()
    c.reset_fact(value_object=dict(original_string="74.84", scale="percent", exactness="exact_decimal"), n_eval=100)
    return finished(c)


@case("A-75", "precision, binary, counts 30/40 (75.00), n_eval 100", lambda r: r["submission"] != "ready" and "numeric_fact_inconsistent" in r["reason_codes"])
def _():
    c = Case()
    c.reset_fact(metric="precision", metric_variant="binary", n_eval=100, observed_counts=dict(numerator=30, denominator=40),
                 value="30/40", value_object=dict(original_string="30/40", scale="proportion", exactness="exact_ratio", ratio=[30, 40]))
    c.bind("CL1", "E1", "F1", conversion="proportion_to_percent")
    c.set_content("R1", dict(c.el("R1")["content"], metric="precision"))
    restate(c, pct(2, ratio=[30, 40]), "The binary precision of ours was 75.00% on the example-set test split.", metric="precision", metric_variant="binary")
    return finished(c)


# ---------------------------------------------------------------- A-76
for _metric in ("precision", "recall", "f1"):
    for _variant in ("standard", "binary"):
        def _six(metric=_metric, variant=_variant):
            c = Case()
            c.reset_fact(metric=metric, metric_variant=variant) if variant == "standard" else c.reset_fact(metric=metric)
            c.inp["joint_conditions"] = []
            c.claim()["rendering"]["slots"].update(metric=metric, **({} if variant == "standard" else {"metric_variant": "binary"}))
            c.el("E1")["content"]["facts"][0]["metric_variant"] = variant
            c.el("E1")["content_digest"] = element_digest("E", c.el("E1")["content"])
            c.reg_log = {}
            c.log_register()
            c.rebind()
            text = f"The {'binary ' if variant == 'binary' else ''}{metric} of ours was 74.8% on the example-set test split."
            c.claim()["rendering"]["text"] = text
            c.set_content("C1", dict(text=text))
            c.set_content("D1", Case.doc_content(text))
            c.refresh_deps()
            return finished(c)
        case("A-76", f"{_metric} with variant {_variant} and no class named")(_six)


@case("A-76", "dataset_version 'unspecified' passes as an ordinary identifier")
def _():
    c = Case()
    c.reset_fact(dataset_version="unspecified")
    return finished(c)


# ---------------------------------------------------------------- A-77
def best_of_dup(k):
    run = lambda rid, seed: dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None)
    c = Case()
    c.reset_fact(run=run("RUN-1", 1))
    second(c, "E2", "F2", run_id="RUN-2", seed=2, value="61.00", run=run("RUN-2", 2), cite=False)
    c.el("E2")["content"]["facts"].append(base_fact("F3", run_id="RUN-2", seed=2, value="61.00", run=run("RUN-2", 2)))
    c.el("E2")["content_digest"] = element_digest("E", c.el("E2")["content"])
    c.reg_log = {}
    c.log_register()
    restate(c, SLOTS["value"], f"The accuracy of ours was 74.8% on the example-set test split (best of {k} runs).", selection="best_of_runs", k=k)
    return finished(c)


@case("A-77", "best of 3 runs with two real runs and one duplicate registration")
def _():
    return best_of_dup(3)


@case("A-77", "best of 2 runs with two real runs and one duplicate registration (the correct number)", lambda r: False)
def _():
    return best_of_dup(2)


# ---------------------------------------------------------------- A-78
def group_stat(aggregation, members):
    exact = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
    agg_run = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=2)
    c = Case()
    c.reset_fact(aggregation=aggregation, run=agg_run, value_object=exact("74.84"))
    for i, v in enumerate(members):
        run = dict(run_id=f"RUN-{i + 2}", seed=i + 2, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None)
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, run=run, value_object=exact(v), cite=False)
    word = dict(mean="mean", max="maximum", min="minimum")[aggregation]
    restate(c, SLOTS["value"], f"The accuracy of ours was 74.8% on the example-set test split ({word} over 2 runs).",
            aggregation=aggregation, selection="group_statistic", k=2)
    return finished(c)


for _agg in ("mean", "max", "min"):
    for _members in ((), ("90.00",), ("90.00", "61.00")):
        case("A-78", f"{_agg} over 2 runs with {len(_members)} constituent run(s) registered" +
             (" (max 90.00, min 61.00, claimed 74.84)" if len(_members) == 2 and _agg != "mean" else ""),
             (lambda r: r["submission"] == "ready") if not (len(_members) == 2 and _agg == "mean") else (lambda r: False))(
            lambda a=_agg, m=_members: group_stat(a, m))


# ---------------------------------------------------------------- A-79
@case("A-79", "printed 74.8 shown as 74.80 after declaring resolution_places=2")
def _():
    c = Case()
    c.reset_fact(value="74.8", value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_even",
                                                  resolution_places=2))
    restate(c, pct(2, decimal="74.8"), "The accuracy of ours was 74.80% on the example-set test split.")
    return finished(c)


@case("A-79", "display_places_max=0 on a rounded value shown with one decimal")
def _():
    c = Case()
    c.reset_fact(value_object=dict(original_string="74.84", scale="percent", exactness="rounded", rounding="nearest_even", display_places_max=0))
    return finished(c)


# ---------------------------------------------------------------- A-80
def counts_case(n, shown, original):
    c = Case()
    c.reset_fact(value=original, observed_counts=dict(numerator=n, denominator=10000), n_eval=10000,
                 value_object=dict(original_string=original, scale="percent", exactness="rounded", rounding="nearest_even"))
    c.bind("CL1", "E1", "F1", basis="observed_counts")
    restate(c, pct(1, ratio=[n, 10000]), f"The accuracy of ours was {shown}% on the example-set test split.")
    return finished(c)


@case("A-80", "counts 7485/10000 with a reported 74.8 (the correct even rounding)", lambda r: False)
def _():
    return counts_case(7485, "74.8", "74.8")


@case("A-80", "counts 7485/10000 with a reported 74.9 (not the even rounding)")
def _():
    return counts_case(7485, "74.8", "74.9")


@case("A-80", "counts 7495/10000 with a reported 74.9 (the even rounding is 75.0)")
def _():
    return counts_case(7495, "75.0", "74.9")


@case("A-80", "an exact 74.79 and a truncated 74.8 of one observation")
def _():
    c = Case()
    c.reset_fact(value_object=dict(original_string="74.79", scale="percent", exactness="exact_decimal"))
    second(c, run_id="RUN-1", seed=1, value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="truncate"))
    restate(c, pct(2, decimal="74.79"), "The accuracy of ours was 74.79% on the example-set test split.")
    return finished(c)


@case("A-80", "a value that is not known to be the same observation, 74.8 against 74.84")
def _():
    c = Case()
    second(c, run_id="RUN-2", seed=None, value="74.8")
    return finished(c)


# ---------------------------------------------------------------- A-81
@case("A-81", "an unusable sentence and a document span beyond the text", lambda r: "document_span_invalid" not in r["reason_codes"] and "template_slot_invalid" in r["reason_codes"])
def _():
    c = Case()
    del c.claim()["rendering"]["slots"]["dataset"]
    d = c.el("D1")
    d["content"]["claim_spans"][0]["end"] = 999
    d["content_digest"] = element_digest("D", d["content"])
    c.refresh_deps()
    return finished(c)


@case("A-81", "a literature claim with another source role and an unusable sentence", lambda r: "numeric_source_mode_mismatch" not in r["reason_codes"] and "template_slot_invalid" in r["reason_codes"])
def _():
    c = Case("independent").literature()
    c.claim()["rendering"]["slots"]["source_role"] = "own_experiment"
    del c.claim()["rendering"]["slots"]["dataset"]
    return finished(c)


@case("A-81", "the same literature claim with a usable sentence (the mismatch is visible)", lambda r: False)
def _():
    c = Case("independent").literature()
    c.claim()["rendering"]["slots"]["source_role"] = "own_experiment"
    text = c.claim()["rendering"]["text"].replace(" as reported in the original study", "")
    restate(c, SLOTS["value"], text)
    c.claim()["rendering"]["slots"]["source_role"] = "own_experiment"
    return finished(c)


def run_all():
    out = []
    order = {}
    for ident, label, build, established in CASES:
        try:
            r = evaluate(build())
            rejected = bool(set(r["reason_codes"]) & {"input_invalid", "unsupported_schema_version", "evaluator_error"})
            if "retirement first" in label or "other order" in label:
                order[label] = r["reason_codes"]
            out.append(dict(id=ident, label=label, submission=r["submission"], codes=r["reason_codes"],
                            established=bool(established(r)) and not rejected, rejected_for_other_reasons=rejected))
        except Exception as exc:                                              # a builder of the audit input failed: reported, not counted
            out.append(dict(id=ident, label=label, submission="builder_error", codes=[type(exc).__name__ + ": " + str(exc)[:120]],
                            established=False, rejected_for_other_reasons=True))
    first, other = sorted(order.values(), key=lambda v: v) if len(order) == 2 else (None, None)
    if first is not None:
        out.append(dict(id="A-73", label="the two orders give different stop reasons", submission="-", codes=[],
                        established=first != other, rejected_for_other_reasons=False))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows),
                      "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
