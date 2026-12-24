"""The independent counterexamples of the second P1b-1 audit (A-83 .. A-90), built with the fixtures API of 5a23fb0 so that the same file
runs against the audited commit and the corrected tree: `python -B -m tests.repro_audit2`.
Each case states what the evaluator MUST say (`expect`: a state, or 'differ'/'same' for a pair); established = the evaluator says
otherwise. An input rejected only because a field is new is not counted (reported as rejected)."""
import copy
import json

from refeval import element_digest, evaluate

from .controls_p1b1 import (EX, RD, entry_of, exact_ratio, finished, lit, pct, resolve, restate, second)
from .fixtures import SLOTS, Case, base_fact, s_fact

CASES = []     # (id, label, builder, expect)


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1", role="single_run", k=None):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role=role, group_id=group, k=k)


def best_of_pair(mode, other, k=2, bound="74.84", bound_object=None, other_object=None, **over):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value=bound, **({"value_object": bound_object} if bound_object else {}))
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value=other, cite=False,
           **({"value_object": other_object} if other_object else {}), **over)
    restate(c, SLOTS["value"], f"The accuracy of ours was {bound}% on the example-set test split (best of {k} runs).", selection="best_of_runs", k=k)
    c.claim()["rendering"]["slots"]["value"] = dict(decimal=bound, places=2, display_unit="percent")
    c.claim()["rendering"]["text"] = f"The accuracy of ours was {bound}% on the example-set test split (best of {k} runs)."
    c.set_content("C1", dict(text=c.claim()["rendering"]["text"]))
    c.set_content("D1", Case.doc_content(c.claim()["rendering"]["text"]))
    c.refresh_deps()
    return finished(c)


# ---------------------------------------------------------------- A-83
for _mode in ("self_confirmed", "independent"):
    for _v, _exp in (("74.83", "ready"), ("74.84", "ready"), ("74.85", "blocked"), ("74.86", "blocked")):
        case("A-83", f"best of 2 runs, the bound 74.84 and the other run {_v} ({_mode})", _exp)(lambda m=_mode, v=_v: best_of_pair(m, v))

# ---------------------------------------------------------------- A-84
def f2_counts(mode, value_object, counts, n_eval, protocol="PROT-1", value="61.00"):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"))
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2", protocol), value_object=value_object, observed_counts=counts,
           n_eval=n_eval, value=value, cite=False)
    restate(c, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
    return finished(c)


for _mode in ("self_confirmed", "independent"):
    case("A-84", f"a constituent run of 61.00 with counts 98/100 ({_mode})", "not_ready")(
        lambda m=_mode: f2_counts(m, EX("61.00"), dict(numerator=98, denominator=100), 100))
    case("A-84", f"a constituent run of exact 61.23 over 100 items ({_mode})", "not_ready")(
        lambda m=_mode: f2_counts(m, EX("61.23"), None, 100, value="61.23"))
    case("A-84", f"a constituent run under another protocol ({_mode})", "not_ready")(
        lambda m=_mode: f2_counts(m, EX("61.00"), None, None, protocol="PROT-2"))


def max_group(bad_member):
    c = Case()
    agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=2)
    c.reset_fact(aggregation="max", run=agg, value_object=EX("74.84"))
    second(c, "E2", "F2", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=EX("74.84"), cite=False)
    kw = dict(value_object=EX("61.00"), observed_counts=dict(numerator=98, denominator=100), n_eval=100) if bad_member else dict(value_object=EX("61.00"))
    second(c, "E3", "F3", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="61.00", cite=False, **kw)
    restate(c, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (maximum over 2 runs).", aggregation="max", selection="group_statistic", k=2)
    return finished(c)


case("A-84", "a maximum over two runs, one of them with counts that contradict its value", "not_ready")(lambda: max_group(True))
case("A-84", "the same maximum with a sound second run", "ready")(lambda: max_group(False))

# ---------------------------------------------------------------- A-85
def dup_case(dup_of, dup_id="F3", eid="E2"):
    c = Case()
    c.reset_fact(run=run("G", 1, "RUN-1"))
    second(c, eid, "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="61.00", cite=False)
    if dup_of == "bound":
        c.el(eid)["content"]["facts"].append(base_fact(dup_id, run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1")))
    else:
        c.el(eid)["content"]["facts"].append(base_fact(dup_id, run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="61.00"))
    c.el(eid)["content_digest"] = element_digest("E", c.el(eid)["content"])
    c.reg_log = {}
    c.log_register()
    c.refresh_deps()
    c.rebind()
    restate(c, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
    return finished(c)


case("A-85", "best of 2 runs, the bound run registered a second time", "ready")(lambda: dup_case("bound"))
case("A-85", "best of 2 runs, the other run registered a second time", "ready")(lambda: dup_case("other"))


def max_ids(exact_id, rounded_id, eid1="E2", eid2="E3", other_id="F9", rounded_first=False):
    c = Case()
    agg = dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=2)
    c.reset_fact(aggregation="max", run=agg, value_object=EX("74.84"))
    records = [base_fact(exact_id, run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=EX("74.84")),
               base_fact(rounded_id, run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=RD("74.8"), value="74.8")]
    c.add(eid1, "E", dict(facts=records[::-1] if rounded_first else records))
    second(c, eid2, other_id, run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value_object=EX("61.00"), cite=False)
    restate(c, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (maximum over 2 runs).", aggregation="max", selection="group_statistic", k=2)
    return finished(c)


case("A-85", "a maximum over two runs; the exact record of run 1 has the id A, the rounded one Z", "ready")(lambda: max_ids("A", "Z"))
case("A-85", "the same with the ids exchanged", "ready")(lambda: max_ids("Z", "A"))

# ---------------------------------------------------------------- A-86
def counts_original(basis):
    c = Case("independent").literature(value="74.8")
    s1 = c.el("S1")
    s1["content"]["facts"][0]["observed_counts"] = dict(numerator=7484, denominator=10000)
    s1["content"]["facts"][0]["n_eval"] = 10000
    s1["content_digest"] = element_digest("S", s1["content"])
    now = next(f for f in c.facts() if f.id == "FS1")
    c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
    c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
    c.reg_log = {}
    c.log_register()
    c.refresh_deps()
    c.bind("CL1", "S1", "FS1", basis=basis)
    if basis == "observed_counts":
        restate(c, pct(2, ratio=[7484, 10000]), "The accuracy of ours was 74.84% on the example-set test split as reported in the original study.",
                source_role="original_report")
    else:
        restate(c, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split as reported in the original study.",
                source_role="original_report")
    c.inp["approvals"], c.inp["signatures"] = [], []
    return c.standard_approvals().finish()


case("A-86", "a printed 74.8 quoted as printed, original report", "ready")(lambda: counts_original("value"))
case("A-86", "the recomputed 74.84 (from the counts) quoted as the original report", "not_ready")(lambda: counts_original("observed_counts"))

# ---------------------------------------------------------------- A-87
def secondary_with_primary(change):
    c = Case()
    over = dict(metric="recall", metric_variant="micro") if change == "metric" else dict(split="dev") if change == "split" else {}
    primary = s_fact("FP1", source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None), **over)
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    ref = c.primary_ref("S2", "FP1") if hasattr(c, "primary_ref") else dict(element_id="S2", fact_id="FP1")
    c.literature(kind="secondary_citation", cited_primary=ref)
    c.claim()["cites"].append("S2")
    if change == "retired":
        resolve(c, "RES-1", "retired", entry_of(c, "S2", "FP1"), reason="withdrawn_by_source")
    elif change == "uncited":
        c.claim()["cites"].remove("S2")
    return finished(c)


for _change in ("none", "metric", "split", "retired", "uncited"):
    case("A-87", f"a secondary citation naming a primary fact; change: {_change}", "ready" if _change == "none" else "not_ready")(
        lambda ch=_change: secondary_with_primary(ch))

# ---------------------------------------------------------------- A-88
def dup_register(bad_first):
    c = Case()
    from .controls_p1b1 import conflicting
    c = conflicting(Case())
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
    rows = c.register()
    target = next(r for r in rows if r["element_id"] == "E2" and r["fact_id"] == "F2")
    bad = dict(target, fact_digest="0" * 64)
    c.register_override = ([bad] + rows) if bad_first else (rows + [bad])
    return finished(c)


case("A-88", "a duplicated register row, the sound row first", "same")(lambda: dup_register(False))
case("A-88", "a duplicated register row, the unsound row first", "same")(lambda: dup_register(True))

# ---------------------------------------------------------------- A-89
def corrected_elsewhere():
    from .controls_p1b1 import conflicting
    c = conflicting(Case())
    old = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    second(c, "E3", "F3", run_id="RUN-3", seed=3, value="33.00", split="dev", cite=False)
    resolve(c, "RES-1", "corrected", old, entry_of(c, "E3", "F3"))
    return finished(c)


case("A-89", "an in-place change of E2 explained by a correction to an unrelated fact E3", "not_ready")(corrected_elsewhere)


def note_after_correction():
    from .controls_p1b1 import conflicting
    c = conflicting(Case())
    old = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value="74.84")]))
    v2 = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(c.el("E2")["content"], note="a note only"))
    resolve(c, "RES-1", "corrected", old, v2)
    return finished(c)


case("A-89", "a legitimate correction to version 2, then a note-only version 3", "ready")(note_after_correction)


def source_kind_change(kind):
    """The fact was a secondary source in version 1 (approved, registered) and is a primary text in version 2 with the same study,
    version and locator; S1, T1, the check record and the sentence are brought in step and approved again."""
    c = Case().literature(kind=kind)
    fact = copy.deepcopy(c.el("S1")["content"]["facts"][0])
    fact["source"]["source_kind"] = "primary_text"
    fact["source_check"]["checked_version"] = 2
    c.set_content("S1", dict(c.el("S1")["content"], facts=[fact]))
    now = next(f for f in c.facts() if f.id == "FS1")
    c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
    c.set_content("T1", c.el("T1")["content"])
    c.bind("CL1", "S1", "FS1")
    text = "The accuracy of ours was 74.8% on the example-set test split as reported in the original study."
    restate(c, SLOTS["value"], text, source_role="original_report")
    c.inp["approvals"], c.inp["signatures"] = [], []
    return c.standard_approvals().finish()


for _kind in ("secondary_citation", "author_summary", "figure_reading"):
    case("A-89", f"a {_kind} fact changed to a primary text in place, without a record", "not_ready")(lambda k=_kind: source_kind_change(k))


def counts_vs_exact(n):
    c = Case()
    c.reset_fact(value="74.8", value_object=RD("74.8"), observed_counts=dict(numerator=n, denominator=10000), n_eval=10000, run=run(None, 1, "RUN-1"))
    second(c, "E2", "F2", run_id="RUN-1", seed=1, value_object=EX("74.84"), n_eval=10000, cite=False)
    restate(c, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(c)


def dup_register_unused():
    pass


def k_changed():
    c = Case()
    agg = lambda k: dict(run_id="RUN-G", seed=None, protocol_id="PROT-1", statistic_role="aggregate", group_id="G", k=k)
    c.reset_fact(aggregation="max", run=agg(2), value_object=EX("79.68"))
    for i, v in enumerate(("70.00", "74.84", "79.68")):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, run=run("G", i + 2, f"RUN-{i + 2}"), value_object=EX(v), cite=False)
    c.set_content("E1", dict(facts=[base_fact(aggregation="max", run=agg(3), value_object=EX("79.68"))]))
    restate(c, pct(2, decimal="79.68"), "The accuracy of ours was 79.68% on the example-set test split (maximum over 3 runs).", aggregation="max", selection="group_statistic", k=3)
    return finished(c)


case("A-89", "the k of a registered maximum changed from 2 to 3 without a record", "not_ready")(k_changed)

# ---------------------------------------------------------------- A-90
def counts_vs_exact(n):
    c = Case()
    c.reset_fact(value="74.8", value_object=RD("74.8"), observed_counts=dict(numerator=n, denominator=10000), n_eval=10000, run=run(None, 1, "RUN-1"))
    second(c, "E2", "F2", run_id="RUN-1", seed=1, value_object=EX("74.84"), n_eval=10000, cite=False)
    restate(c, pct(1, decimal="74.8"), "The accuracy of ours was 74.8% on the example-set test split.")
    return finished(c)


for _n, _exp in ((7481, "not_ready"), (7484, "ready"), (7485, "not_ready")):
    case("A-90", f"one observation: counts {_n}/10000 printed 74.8, and an exact 74.84", _exp)(lambda n=_n: counts_vs_exact(n))


def run_all():
    out, pairs = [], {}
    for ident, label, build, expect in CASES:
        try:
            r = evaluate(build())
        except Exception as exc:
            out.append(dict(id=ident, label=label, submission="builder_error", codes=[type(exc).__name__ + ": " + str(exc)[:100]], established=False))
            continue
        codes = sorted(r["reason_codes"])
        rejected = bool({"input_invalid", "unsupported_schema_version"} & set(codes))
        if expect in ("ready", "blocked"):
            bad = r["submission"] != expect
        elif expect == "not_ready":
            bad = r["submission"] == "ready"
        else:
            pairs.setdefault((ident, "pair"), []).append(codes)
            bad = False
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=expect, established=bad and not rejected,
                        rejected=rejected))
    for (ident, _), rows in pairs.items():
        out.append(dict(id=ident, label="the two orders give different stop reasons", submission="-", codes=[], expected="same",
                        established=rows[0] != rows[1], rejected=False))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows)}))
