"""The counterexamples of the sixth independent audit (A-131 .. A-137), built with the fixtures API of 94bc1aa so that the same file runs
against the audited commit and the corrected tree: `python -B -m tests.repro_audit7`. A case states what the evaluator must say: a state,
`not_ready`, or a predicate on the whole result (A-136, A-137); established = it says otherwise. Inputs refused as invalid are `rejected`,
builder failures `builder_error`: neither is counted as a counterexample or as a fix. Every finding has normal controls that must stay
as they are (an evaluator that refuses or holds everything does not pass), and every case is built in both modes."""
import json

from refeval import element_digest, evaluate
from refeval.render import render

from .fixtures import SLOTS, Case, base_fact, s_fact

CASES = []
# controls_p1b1 builds its controls from CASES at import, so this module must not import it at the top (a cycle): its helpers are used lazily
EXACT = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
ROUND = lambda v, rule="nearest_even": dict(original_string=v, scale="percent", exactness="rounded", rounding=rule)


def finished(c):
    from .controls_p1b1 import finished as f
    return f(c)


def restate(*a, **k):
    from .controls_p1b1 import restate as f
    return f(*a, **k)


def pct(*a, **k):
    from .controls_p1b1 import pct as f
    return f(*a, **k)

MODES = ("self_confirmed", "independent")
METRICS = ("precision", "recall")
VARIANTS = ("binary", "per_class")
U = lambda v: ROUND(v, "nearest_unspecified")


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role="single_run", group_id=group, k=None)


def agg_run(group, k, rid="RUN-G", seed=None):
    return dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="aggregate", group_id=group, k=k)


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


def second(c, eid, fid, cite=True, **over):
    c.add(eid, "E", dict(facts=[base_fact(fid, **over)]))
    if cite:
        c.claim()["cites"].append(eid)


def ratio_kind(c, metric, variant):
    """The claim and the request are about a precision or recall (binary or per class); returns the keyword arguments of its facts."""
    c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
    slot = dict(class_name="cat") if variant == "per_class" else dict(positive_class="pos")
    c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant=variant, **slot)
    c.refresh_deps()
    return dict(metric=metric, metric_variant=variant, **(dict(class_name="cat") if variant == "per_class" else {}))


def ratio_case(mode, metric, variant, first, others=(), bind=0, shown=None, places=None, cite=True, same_run=True, group="G"):
    """E1 is `first` = (value_object, n_eval, seed); the others follow as E2, E3 ... Each is (value_object, n_eval, seed).
    With same_run all records are the same observation (RUN-1 in group G, one seed), otherwise each is a run of its own."""
    c = Case(mode)
    kind = ratio_kind(c, metric, variant)
    records = [first] + list(others)
    for i, (obj, n, seed) in enumerate(records):
        rid, sd = ("RUN-1", 1) if same_run else (f"RUN-{seed}", seed)
        r = run(group, sd, rid) if same_run else run(group, sd, rid)
        if i == 0:
            c.reset_fact(run=r, value_object=obj, n_eval=n, value=obj["original_string"], **kind)
        else:
            second(c, f"E{i + 1}", f"F{i + 1}", cite=cite or bind == i, run_id=rid, seed=sd, run=r, value_object=obj, n_eval=n,
                   value=obj["original_string"], **kind)
    if bind:
        c.bind("CL1", f"E{bind + 1}", f"F{bind + 1}")
    bound = records[bind][0]["original_string"]
    say(c, shown or bound, places if places is not None else (len(bound.split(".")[1]) if "." in bound else 0), source=shown or bound)
    return finished(c)


# ---------------------------------------------------------------- A-131: a denominator search that stays open after the records are joined
for _mode in MODES:
    for _metric in METRICS:
        for _variant in VARIANTS:
            for _bind in (0, 1):
                _label = f"{_metric} {_variant}: E1 rounded 50 over n_eval N, E2 exact 50.0001 without n_eval, same observation; bound E{_bind + 1}"
                for _n, _want in ((200001, "blocked"), (200000, "blocked"), (1000000, "ready")):
                    case("A-131", f"{_label}; N={_n} ({_mode})", _want)(
                        lambda m=_mode, me=_metric, v=_variant, b=_bind, n=_n: ratio_case(
                            m, me, v, (ROUND("50"), n, 1), [(EXACT("50.0001"), None, 1)], bind=b, places=4 if b else 0))
            for _n, _want in ((200001, "not_ready"), (1000000, "ready")):
                case("A-131", f"{_metric} {_variant}: one record exact 50.0001 with n_eval {_n} ({_mode})", _want)(
                    lambda m=_mode, me=_metric, v=_variant, n=_n: ratio_case(m, me, v, (EXACT("50.0001"), n, 1), places=4))


def cited_ratio(mode, metric, variant, n):
    """S1 (a citation) says 50 with n_eval; the original S2 that it properly cites says exact 50.0001 with no n_eval."""
    c = Case(mode)
    kind = ratio_kind(c, metric, variant)
    primary = s_fact("P1", value="50.0001", source_kind="primary_text", source=dict(
        study_id="STUDY-0", source_version="V1", locator="Table-1", statistic_role="single_run", source_kind="primary_text",
        group_id=None, k=None, cited_primary=None), **kind)
    primary["value"] = EXACT("50.0001")
    if variant == "binary":
        primary["positive_class"] = "pos"
    c.inp["joint_conditions"] = []                          # the unrelated accuracy record E1 is not part of this claim
    c.claim()["cites"] = [x for x in c.claim()["cites"] if x != "E1"]
    c.add("S2", "S", dict(title="The original", facts=[primary]))
    c.literature(kind="secondary_citation", cited_primary=c.primary_ref("S2", "P1"), value="50")
    f = c.el("S1")["content"]["facts"][0]
    f.update(kind, n_eval=n, value=ROUND("50"), positive_class="pos" if variant == "binary" else None)
    refresh(c, "S1")
    f["source"]["cited_primary"] = c.primary_ref("S2", "P1")
    refresh(c, "S1")
    c.claim()["cites"].append("S2")
    say(c, "50", 0)
    return finished(c)


for _mode in MODES:
    for _metric in METRICS:
        for _variant in VARIANTS:
            for _n, _want in ((200001, "blocked"), (1000000, "ready")):
                case("A-131", f"{_metric} {_variant}: a citation 50 over {_n} items of an original exact 50.0001 ({_mode})", _want)(
                    lambda m=_mode, me=_metric, v=_variant, n=_n: cited_ratio(m, me, v, n))


# ---------------------------------------------------------------- A-132: the lattice of a ratio is kept in the later comparisons
for _mode in MODES:
    for _metric in METRICS:
        for _variant in VARIANTS:
            for _bind in (0, 1):
                case("A-132", f"{_metric} {_variant}: E1 rounded 74.84 over 155, E2 exact 74.84 over 2500, other runs; bound E{_bind + 1} ({_mode})", "draft_only")(
                    lambda m=_mode, me=_metric, v=_variant, b=_bind: ratio_case(
                        m, me, v, (ROUND("74.84"), 155, 1), [(EXACT("74.84"), 2500, 2)], bind=b, same_run=False, group=None, places=2))
            case("A-132", f"{_metric} {_variant}: E1 rounded 74.84 over 159, E2 exact 74.84 over 2500, other runs ({_mode})", "draft_only")(
                lambda m=_mode, me=_metric, v=_variant: ratio_case(
                    m, me, v, (ROUND("74.84"), 159, 1), [(EXACT("74.84"), 2500, 2)], same_run=False, group=None, places=2))
            case("A-132", f"{_metric} {_variant}: E1 rounded 74.84 over 2500, E2 exact 74.84 over 2500 (control) ({_mode})", "ready")(
                lambda m=_mode, me=_metric, v=_variant: ratio_case(
                    m, me, v, (ROUND("74.84"), 2500, 1), [(EXACT("74.84"), 2500, 2)], same_run=False, group=None, places=2))
            for _n, _want in ((160, "draft_only"), (159, "blocked"), (320, "ready")):
                case("A-132", f"{_metric} {_variant}: 14.37 unspecified over {_n} items, no counts ({_mode})", _want)(
                    lambda m=_mode, me=_metric, v=_variant, n=_n: ratio_case(m, me, v, (U("14.37"), n, 1), places=2))
            case("A-132", f"{_metric} {_variant}: 14.37 unspecified over 160 and the same observation exact 14.375 ({_mode})", "draft_only")(
                lambda m=_mode, me=_metric, v=_variant: ratio_case(m, me, v, (U("14.37"), 160, 1), [(EXACT("14.375"), None, 1)], places=2))


# ---------------------------------------------------------------- A-133: the same printed value, no known identity
def unknown_identity(mode, bind, seed2, n2=155, n1=10000, metric_places=2):
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value="74.84", value_object=ROUND("74.84"), n_eval=n1)
    second(c, "E2", "F2", run_id="RUN-2", seed=seed2, run=run("H", seed2, "RUN-2"), value="74.84", value_object=ROUND("74.84"), n_eval=n2)
    if bind:
        c.bind("CL1", "E2", "F2")
    say(c, "74.84", metric_places)
    return finished(c)


for _mode in MODES:
    for _bind in (0, 1):
        for _seed in (None, 1):
            case("A-133", f"E1 74.84 over 10000 (RUN-1, G, seed 1), E2 74.84 over 155 (RUN-2, H, seed {_seed}); bound E{_bind + 1} ({_mode})", "draft_only")(
                lambda m=_mode, b=_bind, s=_seed: unknown_identity(m, b, s))
        case("A-133", f"the same with E2 seed 2: the selection is undisclosed, as before; bound E{_bind + 1} ({_mode})", "draft_only")(
            lambda m=_mode, b=_bind: unknown_identity(m, b, 2))
        case("A-133", f"E2 over 10000 items (compatible): ready; bound E{_bind + 1}, seed 1 ({_mode})", "ready")(
            lambda m=_mode, b=_bind: unknown_identity(m, b, 1, n2=10000))
        case("A-133", f"E2 over 10000 items, no seed (compatible): ready; bound E{_bind + 1} ({_mode})", "ready")(
            lambda m=_mode, b=_bind: unknown_identity(m, b, None, n2=10000))


# ---------------------------------------------------------------- A-134: an aggregate settled by its runs and the 0 % / 100 % display
def aggregate_display(mode, aggregation, parts, shown, rule="nearest_even"):
    c = Case(mode)
    c.reset_fact(aggregation=aggregation, run=agg_run("G", 2), value=shown, value_object=ROUND(shown, rule))
    for i, v in enumerate(parts):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value=v,
               value_object=ROUND(v, rule), n_eval=1000, cite=False)
    word = dict(mean="mean", median="median")[aggregation]
    restate(c, pct(0, decimal=shown), f"The accuracy of ours was {shown}% on the example-set test split ({word} over 2 runs).",
            aggregation=aggregation, selection="group_statistic", k=2)
    return finished(c)


for _mode in MODES:
    for _agg in ("mean", "median"):
        case("A-134", f"{_agg} of rounded 0.1 and 0.3 over 1000 items shown as 0 ({_mode})", "blocked")(
            lambda m=_mode, a=_agg: aggregate_display(m, a, ("0.1", "0.3"), "0"))
        case("A-134", f"{_agg} of rounded 99.9 and 99.7 over 1000 items shown as 100 ({_mode})", "blocked")(
            lambda m=_mode, a=_agg: aggregate_display(m, a, ("99.9", "99.7"), "100"))
        case("A-134", f"{_agg} of rounded 0.0 and 0.0 shown as 0 (control) ({_mode})", "ready")(
            lambda m=_mode, a=_agg: aggregate_display(m, a, ("0.0", "0.0"), "0"))
        case("A-134", f"{_agg} of rounded 100.0 and 100.0 shown as 100 (control) ({_mode})", "ready")(
            lambda m=_mode, a=_agg: aggregate_display(m, a, ("100.0", "100.0"), "100"))


# ---------------------------------------------------------------- A-135: a recomputed aggregate against another aggregate observation
def two_groups(mode, aggregation, h_value, h_runs):
    c = Case(mode)
    c.reset_fact(aggregation=aggregation, run=agg_run("G", 2, "RUN-G", 1), value="50.0", value_object=ROUND("50.0"))
    for i, v in enumerate(("20.0", "80.0")):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value=v, value_object=EXACT(v),
               n_eval=10, cite=False)
    c.add("E9", "E", dict(facts=[base_fact("F9", aggregation=aggregation, run=agg_run("H", 2, "RUN-H", 2), run_id="RUN-H", seed=2,
                                           value=h_value, value_object=EXACT(h_value))]))
    c.claim()["cites"].append("E9")
    if h_runs:
        for i, v in enumerate(h_runs):
            second(c, f"E{i + 5}", f"F{i + 5}", run_id=f"RUN-{i + 3}", seed=i + 3, run=run("H", i + 3, f"RUN-{i + 3}"), value=v, value_object=EXACT(v),
                   n_eval=10000, cite=False)
    word = dict(mean="mean", median="median")[aggregation]
    restate(c, pct(1, decimal="50.0"), f"The accuracy of ours was 50.0% on the example-set test split ({word} over 2 runs).",
            aggregation=aggregation, selection="group_statistic", k=2)
    return finished(c)


H_RUNS = {"50.04": ("40.04", "60.04"), "50.00": ("40.00", "60.00"), "51.00": ("41.00", "61.00")}
for _mode in MODES:
    for _agg in ("mean", "median"):
        for _runs in (False, True):
            for _h, _want in (("50.04", "draft_only"), ("50.00", "ready"), ("51.00", "draft_only")):
                case("A-135", f"{_agg} G = 50.0 (runs 20.0, 80.0); another group's aggregate exact {_h}; its runs registered {_runs} ({_mode})", _want)(
                    lambda m=_mode, a=_agg, h=_h, r=_runs: two_groups(m, a, h, H_RUNS[h] if r else None))


# ---------------------------------------------------------------- A-136: a diagnostic cap must not decide the severity
def many_related(mode, count, broken_at=None, broken_first=False, e1_first=True):
    """E1 exact 50.0001 with no n_eval; `count` other records of other runs, exact 50.0001 over 10^6 items (not cited), one of them
    impossible (over 100 items) when broken_at names it."""
    c = Case(mode)
    kind = ratio_kind(c, "precision", "per_class")
    c.reset_fact(value="50.0001", value_object=EXACT("50.0001"), **kind)
    facts = []
    for i in range(count):
        n = 100 if broken_at == i else 1000000
        facts.append(base_fact(f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, value="50.0001", value_object=EXACT("50.0001"), n_eval=n, **kind))
    c.add("E2", "E", dict(facts=facts[::-1] if broken_first else facts))
    say(c, "50.0001", 4)
    return finished(c)


def no_block_from_omission(r):
    # the value is a true 500001/1000000 (A-131), so ready is right; what must never happen is a block that no real finding causes
    return "numeric_fact_inconsistent" not in r["reason_codes"] and r["submission"] != "blocked"


def blocked_by_a_real_one(r):
    return r["submission"] == "blocked" and "numeric_fact_inconsistent" in r["reason_codes"]


for _mode in MODES:
    for _count in (19, 20, 21, 22):
        case("A-136", f"E1 exact 50.0001 with no n_eval and {_count} other runs over 10^6 items, none cited: never blocked by the omission line ({_mode})", no_block_from_omission)(
            lambda m=_mode, n=_count: many_related(m, n))
        case("A-136", f"the same, the records in the opposite order ({_mode}, {_count})", no_block_from_omission)(
            lambda m=_mode, n=_count: many_related(m, n, broken_first=True))
        for _pos in ("first", "last"):
            case("A-136", f"{_count} other runs and one impossible record ({_pos}): blocked by it ({_mode})", blocked_by_a_real_one)(
                lambda m=_mode, n=_count, p=_pos: many_related(m, n, broken_at=0 if p == "first" else n - 1, broken_first=False))


# ---------------------------------------------------------------- A-137: an unevaluated required check keeps its own reason
def lit_mean(mode, approved, value="74.84", unknown_setting=False, disagrees=False):
    c = Case(mode).literature(value=value)
    f = c.el("S1")["content"]["facts"][0]
    f["aggregation"] = "mean"
    f["source"].update(statistic_role="aggregate", group_id="G", k=2)
    if unknown_setting:
        f["setting"] = dict(kind="unknown", id=None)
    refresh(c, "S1")
    if disagrees:
        c.el("T1")["content"]["check"]["outcome"] = "disagrees"
        c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
        c.refresh_deps()
        c.rebind()
    say(c, "74.84", 2, aggregation="mean", selection="group_statistic", k=2)
    return c.standard_approvals().finish() if approved else c.finish()


def keeps_selection_unknown(r):
    return r["submission"] != "ready" and any(
        x["code"] == "required_check_unknown" and x["subject"] == "CL1" and x.get("refs", {}).get("check") == "selection" for x in r["reasons"])


def keeps_and_has(code):
    return lambda r: keeps_selection_unknown(r) and code in r["reason_codes"]


for _mode in MODES:
    for _approved in (False, True):
        case("A-137", f"a literature mean of 2 without runs: the selection check keeps its reason (approved {_approved}, {_mode})", keeps_selection_unknown)(
            lambda m=_mode, a=_approved: lit_mean(m, a))
        case("A-137", f"the same with setting.kind unknown (approved {_approved}, {_mode})", keeps_and_has("numeric_condition_unknown"))(
            lambda m=_mode, a=_approved: lit_mean(m, a, unknown_setting=True))
        case("A-137", f"the same with the check of the source disagreeing (approved {_approved}, {_mode})", keeps_and_has("numeric_source_unverified"))(
            lambda m=_mode, a=_approved: lit_mean(m, a, disagrees=True))
        case("A-137", f"the same with a reported 35.00 and the text slot 74.84 (approved {_approved}, {_mode})", keeps_and_has("numeric_value_mismatch"))(
            lambda m=_mode, a=_approved: lit_mean(m, a, value="35.00"))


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
