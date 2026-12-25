"""The counterexamples of the fifth independent audit (A-120 .. A-130), built with the fixtures API of ca70869 so that the same file runs
against the audited commit and the corrected tree: `python -B -m tests.repro_audit6`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result (A-128 .. A-130); established = it says otherwise. Inputs refused as invalid are
`rejected`, builder failures `builder_error`: neither is counted as a fix."""
import json

from refeval import digest, element_digest, evaluate
from refeval.render import render

from .controls_p1b1 import EXACT, ROUND, conflicting, entry_of, finished, pct, resolve
from .fixtures import SLOTS, Case, base_fact, s_fact

CASES = []
MODES = ("self_confirmed", "independent")
U = lambda v: ROUND(v, "nearest_unspecified")


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role="single_run", group_id=group, k=None)


def say(c, value, places, source=None, **slot_extra):
    """The claim shows `source` (the bound record's value, default `value`) with `places`; the text is the template's own rendering."""
    claim = c.claim()
    slots = dict(claim["rendering"]["slots"], value=dict(decimal=source or value, places=places, display_unit="percent"), **slot_extra)
    claim["rendering"]["slots"] = slots
    text = render(claim["rendering"]["template_id"], slots)
    claim["rendering"]["text"] = text
    c.set_content("C1", dict(text=text))
    c.set_content("D1", Case.doc_content(text))
    c.refresh_deps()


def refresh(c, eid, check=True):
    c.el(eid)["content_digest"] = element_digest(c.el(eid)["kind"], c.el(eid)["content"])
    c.reg_log = {}
    c.log_register()
    if check and "T1" in {e["id"] for e in c.inp["elements"]} and c.el("T1")["content"].get("check"):
        now = next((f for f in c.facts() if f.id == "FS1"), None)
        if now is not None:
            c.el("T1")["content"]["check"]["fact"]["fact_digest"] = now.digest
            c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
    c.refresh_deps()
    c.rebind()


def lit(mode, value="74.84", **source):
    c = Case(mode).literature(value=value)
    c.el("S1")["content"]["facts"][0]["source"].update(source)
    refresh(c, "S1")
    return c


def other_study(c, value, group="G", study="STUDY-2", locator="Table-3", cite=False):
    c.add("S9", "S", dict(title="Another study", facts=[s_fact("FS9", value=value, source=dict(
        study_id=study, source_version="V1", locator=locator, statistic_role="single_run", source_kind="primary_text",
        group_id=group, k=None, cited_primary=None))]))
    if cite:
        c.claim()["cites"].append("S9")


# ---------------------------------------------------------------- A-120: a literature group is local to its source
def lit_best(mode, with_other):
    c = lit(mode, group_id="G")
    if with_other:
        other_study(c, "61.00")
    say(c, "74.84", 2, selection="best_of_runs", k=2)
    return finished(c)


def lit_selection(mode, selection, with_other):
    c = lit(mode)
    if with_other:
        other_study(c, "61.00", group=None)
    say(c, "74.84", 2, selection=selection)
    return finished(c)


for _mode in MODES:
    case("A-120", f"literature best of 2 with one run of the source ({_mode})", "not_ready")(lambda m=_mode: lit_best(m, False))
    case("A-120", f"literature best of 2, another study with the same group_id ({_mode})", "not_ready")(lambda m=_mode: lit_best(m, True))
    for _sel in ("only_result", "preselected_run"):
        case("A-120", f"literature {_sel}, the source alone ({_mode})", "not_ready")(lambda m=_mode, s=_sel: lit_selection(m, s, False))
        case("A-120", f"literature {_sel}, another study: held, not refused ({_mode})", "draft_only")(lambda m=_mode, s=_sel: lit_selection(m, s, True))
    case("A-120", f"literature value quoted with no selection ({_mode})", "ready")(lambda m=_mode: finished(lit(m)))


# ---------------------------------------------------------------- A-121: both sides of a comparison are whole observations
def two_records(mode, bind, selection="none", e3="74.76", e3_setting=None, best=False):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value="74.8", value_object=ROUND("74.8"))
    second(c, "E2", "F2", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
    over = {} if e3_setting is None else dict(setting=dict(kind="value", id=e3_setting))
    c.add("E3", "E", dict(facts=[base_fact("F3", run_id="RUN-3", seed=3, run=run("H", 3, "RUN-3"), value_object=EXACT(e3), **over)]))
    if best:
        c.add("E4", "E", dict(facts=[base_fact("F4", run_id="RUN-4", seed=4, run=run("G", 4, "RUN-4"), value_object=EXACT("61.00"))]))
    if bind == "E2":
        c.bind("CL1", "E2", "F2")
    extra = dict(selection="best_of_runs", k=2) if best else ({} if selection == "none" else dict(selection=selection))
    say(c, "74.8", 1, source="74.84" if bind == "E2" else "74.8", **extra)
    return finished(c)


def second(c, eid, fid, cite=True, **over):
    c.add(eid, "E", dict(facts=[base_fact(fid, **over)]))
    if cite:
        c.claim()["cites"].append(eid)


for _mode in MODES:
    for _bind in ("E1", "E2"):
        for _sel in ("none", "preselected_run"):
            case("A-121", f"E1 74.8 and E2 74.84 one observation, E3 74.76 another run; bound {_bind}, {_sel} ({_mode})", "not_ready")(
                lambda m=_mode, b=_bind, s=_sel: two_records(m, b, s))
            case("A-121", f"the same with E3 74.84; bound {_bind}, {_sel} ({_mode})", "ready")(lambda m=_mode, b=_bind, s=_sel: two_records(m, b, s, e3="74.84"))
        case("A-121", f"E3 74.76 in another setting; bound {_bind} ({_mode})", "not_ready")(
            lambda m=_mode, b=_bind: two_records(m, b, e3_setting="other-setting"))
        case("A-121", f"best of 2 with RUN-4 61.00, E3 74.76 outside the group; bound {_bind} ({_mode})", "not_ready")(
            lambda m=_mode, b=_bind: two_records(m, b, best=True))


def exact_vs_lattice(mode, n_eval):
    c = Case(mode)
    c.reset_fact(value="74.00", value_object=EXACT("74.00"))
    second(c, "E2", "F2", run_id="RUN-2", seed=2, value_object=ROUND("74"), n_eval=n_eval)
    say(c, "74.00", 2)
    return finished(c)


for _mode in MODES:
    case("A-121", f"exact 74.00 and another run 74 over 159 items (117 or 118 successes) ({_mode})", "not_ready")(lambda m=_mode: exact_vs_lattice(m, 159))
    case("A-121", f"exact 74.00 and another run 74 over 200 items (148/200 possible) ({_mode})", "ready")(lambda m=_mode: exact_vs_lattice(m, 200))


# ---------------------------------------------------------------- A-122, A-123: a citation joined with its primary
def cited(mode, primary_value, secondary_value, rule="nearest_unspecified", primary_extra=None, primary_rule=None):
    c = Case(mode)
    primary = s_fact("P1", value=primary_value, source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None), **(primary_extra or {}))
    primary["value"] = ROUND(primary_value, primary_rule or rule)
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "P1"), value=secondary_value)
    c.el("S1")["content"]["facts"][0]["value"] = ROUND(secondary_value, rule)
    refresh(c, "S1")
    c.el("S1")["content"]["facts"][0]["source"]["cited_primary"] = c.primary_ref("S2", "P1")
    refresh(c, "S1")
    c.claim()["cites"].append("S2")
    places = len(secondary_value.split(".")[1]) if "." in secondary_value else 0
    say(c, secondary_value, places)
    return finished(c)


for _mode in MODES:
    case("A-122", f"primary 74.9 and citation 74.8, both unspecified: one measurement only at 74.85 ({_mode})", "not_ready")(
        lambda m=_mode: cited(m, "74.9", "74.8"))
    case("A-122", f"primary 74.8 and citation 74.9, both unspecified ({_mode})", "not_ready")(lambda m=_mode: cited(m, "74.8", "74.9"))
    case("A-122", f"primary 74.8 and citation 74.8, both unspecified ({_mode})", "ready")(lambda m=_mode: cited(m, "74.8", "74.8"))
    case("A-122", f"primary 74.7 and citation 74.9, nearest_even: not one measurement ({_mode})", "blocked")(
        lambda m=_mode: cited(m, "74.7", "74.9", "nearest_even"))
    case("A-123", f"primary 74.8 with counts 7484/10000, citation 74.84 ({_mode})", "not_ready")(
        lambda m=_mode: cited(m, "74.8", "74.84", "nearest_even", dict(observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)))
    case("A-123", f"primary 74.8 without counts, citation 74.84 ({_mode})", "not_ready")(lambda m=_mode: cited(m, "74.8", "74.84", "nearest_even"))
    case("A-123", f"primary 74.84 with counts, citation 74.8 ({_mode})", "ready")(
        lambda m=_mode: cited(m, "74.84", "74.8", "nearest_even", dict(observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)))


# ---------------------------------------------------------------- A-124: the identity at the end of a correction path
def chained(mode, v2_over, direct=False):
    c = conflicting(Case(mode))
    c.add("E3", "E", dict(facts=[base_fact("F3", run_id="RUN-1", seed=1, value="67.00")]))
    v1 = entry_of(c, "E3", "F3")
    c.set_content("E3", dict(facts=[base_fact("F3", **v2_over)]))
    v2 = entry_of(c, "E3", "F3")
    resolve(c, "RES-1", "corrected", entry_of(c, "E2", "F2"), v2 if direct else v1, at=200)
    resolve(c, "RES-2", "corrected", v1, v2, at=300)
    return finished(c)


for _mode in MODES:
    case("A-124", f"E2 -> E3 v1 -> E3 v2 where v2 is RUN-9 seed 9 ({_mode})", "not_ready")(
        lambda m=_mode: chained(m, dict(run_id="RUN-9", seed=9, value="74.84")))
    case("A-124", f"E2 -> E3 v1 -> E3 v2 where v2 is on the dev split ({_mode})", "not_ready")(
        lambda m=_mode: chained(m, dict(run_id="RUN-1", seed=1, value="67.00", split="dev")))
    case("A-124", f"E2 -> E3 v1 -> E3 v2, the same observation, the value corrected ({_mode})", "ready")(
        lambda m=_mode: chained(m, dict(run_id="RUN-1", seed=1, value="74.84")))


# ---------------------------------------------------------------- A-125: a precision without counts and its n_eval
def ratio(mode, metric, variant, value_object, n_eval):
    c = Case(mode)
    cls = dict(class_name="cat") if variant == "per_class" else {}
    c.reset_fact(metric=metric, metric_variant=variant, value="74.84", value_object=value_object, n_eval=n_eval, **cls)
    c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
    c.refresh_deps()
    slot = dict(class_name="cat") if variant == "per_class" else dict(positive_class="pos")
    c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant=variant, **slot)
    say(c, "74.84", 2)
    return finished(c)


for _mode in MODES:
    for _metric in ("precision", "recall"):
        for _variant in ("binary", "per_class"):
            for _kind, _obj, _cases in (("rounded", ROUND("74.84"), ((10, "blocked"), (154, "blocked"), (155, "ready"))),
                                        ("exact", EXACT("74.84"), ((10, "blocked"), (2499, "blocked"), (2500, "ready")))):
                for _n, _want in _cases:
                    case("A-125", f"{_metric} {_variant} {_kind} 74.84 with n_eval {_n} ({_mode})", _want)(
                        lambda m=_mode, me=_metric, v=_variant, o=_obj, n=_n: ratio(m, me, v, o, n))


# ---------------------------------------------------------------- A-126, A-127: 0 % and 100 %
def boundary_display(mode, shown, counts=None, basis="value", exact_record=None, n_eval=1000):
    c = Case(mode)
    c.reset_fact(value=shown, value_object=ROUND(shown), observed_counts=counts, n_eval=n_eval)
    if exact_record:
        second(c, "E2", "F2", run_id="RUN-1", seed=1, value_object=EXACT(exact_record), cite=False)
    if basis == "observed_counts":
        c.bind("CL1", "E1", "F1", basis="observed_counts")
        claim = c.claim()
        slots = dict(claim["rendering"]["slots"], value=dict(ratio=[counts["numerator"], counts["denominator"]], places=0, display_unit="percent"))
        claim["rendering"]["slots"] = slots
        text = render(claim["rendering"]["template_id"], slots)
        claim["rendering"]["text"] = text
        c.set_content("C1", dict(text=text))
        c.set_content("D1", Case.doc_content(text))
        c.refresh_deps()
    else:
        say(c, shown, 0)
    return finished(c)


C = lambda k: dict(numerator=k, denominator=1000)
for _mode in MODES:
    for _basis in ("value", "observed_counts"):
        case("A-126", f"0 shown, counts 1/1000, basis {_basis} ({_mode})", "blocked")(lambda m=_mode, b=_basis: boundary_display(m, "0", C(1), b))
        case("A-126", f"100 shown, counts 999/1000, basis {_basis} ({_mode})", "blocked")(lambda m=_mode, b=_basis: boundary_display(m, "100", C(999), b))
        case("A-126", f"0 shown, counts 0/1000, basis {_basis} ({_mode})", "ready")(lambda m=_mode, b=_basis: boundary_display(m, "0", C(0), b))
        case("A-126", f"100 shown, counts 1000/1000, basis {_basis} ({_mode})", "ready")(lambda m=_mode, b=_basis: boundary_display(m, "100", C(1000), b))
    case("A-126", f"100 shown, the same observation recorded as exact 99.9 ({_mode})", "blocked")(
        lambda m=_mode: boundary_display(m, "100", exact_record="99.9"))
    for _n in (399, 400, 1000):
        case("A-127", f"0 nearest_even with n_eval {_n}, no counts ({_mode})", "ready")(lambda m=_mode, n=_n: boundary_display(m, "0", n_eval=n))
    case("A-127", f"100 nearest_even with n_eval 1000, no counts ({_mode})", "ready")(lambda m=_mode: boundary_display(m, "100", n_eval=1000))


# ---------------------------------------------------------------- A-128: the register check and a lineage that contradicts it
def bad_lineage(mode):
    c = Case(mode)
    e1 = c.el("E1")
    e1["lineage"] = [dict(version=e1["version"], digest=digest({"kind": "E", "content": e1["content"]}), facts=[dict(fact_id="F1", fact_digest="0" * 64)])]
    return finished(c)


def register_not_pass(r):
    st = r.get("claims", {}).get("CL1", {}).get("check_status", {})
    return r["submission"] == "blocked" and st.get("register") not in ("pass",)


for _mode in MODES:
    case("A-128", f"a lineage at the current version with another fact digest: register is not a pass ({_mode})", register_not_pass)(
        lambda m=_mode: bad_lineage(m))


# ---------------------------------------------------------------- A-129: a required check that could not run keeps its reason
def lit_mean(mode, approved):
    c = Case(mode).literature()
    f = c.el("S1")["content"]["facts"][0]
    f["aggregation"] = "mean"
    f["source"].update(statistic_role="aggregate", group_id="G", k=2)
    refresh(c, "S1")
    say(c, "74.84", 2, aggregation="mean", selection="group_statistic", k=2)
    return c.standard_approvals().finish() if approved else c.finish()


def keeps_unknown(r):
    st = r.get("claims", {}).get("CL1", {}).get("check_status", {})
    named = any(x["code"] == "required_check_unknown" and x["subject"] == "CL1" for x in r["reasons"])
    own = any(x["subject"] == "CL1" and x["code"].startswith("numeric_selection") for x in r["reasons"])
    return r["submission"] != "ready" and st.get("selection") == "unknown" and (named or own)


for _mode in MODES:
    for _approved in (False, True):
        case("A-129", f"a literature mean of 2: the selection check is unknown and keeps its reason (approved {_approved}, {_mode})", keeps_unknown)(
            lambda m=_mode, a=_approved: lit_mean(m, a))


# ---------------------------------------------------------------- A-130: the cited primary of another split checked on its own
def primary_dev(mode):
    c = Case(mode)
    primary = s_fact("P1", value="74.84", source_kind="primary_text", split="dev", n_eval=100, source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None))
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "P1"))
    c.claim()["cites"].append("S2")
    return finished(c)


def both_codes(r):
    return r["submission"] == "blocked" and {"numeric_fact_inconsistent", "numeric_source_record_mismatch"} <= set(r["reason_codes"])


for _mode in MODES:
    case("A-130", f"a cited primary on dev over 100 items (impossible) is reported as inconsistent ({_mode})", both_codes)(lambda m=_mode: primary_dev(m))


def run_all():
    out = []
    for ident, label, build, expect in CASES:
        try:
            r = evaluate(build())
        except Exception as exc:
            out.append(dict(id=ident, label=label, submission="builder_error", codes=[type(exc).__name__ + ": " + str(exc)[:100]], established=False, rejected=False))
            continue
        codes = sorted(r["reason_codes"])
        rejected = bool({"input_invalid", "unsupported_schema_version", "input_schema_superseded"} & set(codes))
        if callable(expect):
            bad, shown = not expect(r), "predicate"
        else:
            bad = r["submission"] == "ready" if expect == "not_ready" else r["submission"] != expect
            shown = expect
        out.append(dict(id=ident, label=label, submission=r["submission"], codes=codes, expected=shown, established=bad and not rejected, rejected=rejected))
    return out


if __name__ == "__main__":
    rows = run_all()
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    print(json.dumps({"total": len(rows), "established": sum(r["established"] for r in rows), "rejected": sum(r["rejected"] for r in rows),
                      "builder_errors": sum(r["submission"] == "builder_error" for r in rows)}))
