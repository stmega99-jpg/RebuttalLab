"""The counterexamples of the tenth independent audit (A-155 .. A-159), built with the fixtures API of the audited commit (b401a1f) so that the
same file runs against it and the corrected tree: `python -B -m tests.repro_audit11`. Same conventions as tests.repro_audit10. Each stage of the
round appends its section."""
import json

from refeval import evaluate

from .fixtures import Case, base_fact
from .repro_audit9 import EXACT, ROUND, MODES, REASONS, agg_run, blocked_with, not_ready, run, say, second, _ctl

CASES = []


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


# ---------------------------------------------------------------- A-155: a retired fact ID reused, and retired again
def build155(mode, selection, reason, by, steps=4, reason2="duplicate_registration", by2=None, v2="same", note_only=False, order="12", at1=400, at2=450,
             versions=2, x_same=False):
    """E1/F1 RUN-1 seed 1 accuracy 74.84 % (bound), group G, protocol PROT-1, n_eval 10000. E2/F2 version 1 = another run (RUN-2, 90.00), retired
    as `reason` by `by` at `at1` (RES-1). Version 2 of E2 (steps >= 3) has F2 as the SAME observation and value as E1/F1 (v2 = same), or another
    content (v2 = other: RUN-4 seed 4 80.00). steps 4: version 2 of F2 is retired too (`reason2`, `at2`, RES-2). note_only: version 2 only
    changes a note of the same content. order: 12 / 21 the order of the resolution records. versions 3: a third version of E2 returns to the content of
    version 1 (X, Y, X). selection: only_result, none, preselected_run, best_of_runs (F3 RUN-3 60.00, k=2), group_statistic (mean of F3 70 and F4 80
    and the run of F2: 90 as another run)."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    f1 = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.84", value_object=EXACT("74.84"), n_eval=10000)
    if selection == "group_statistic":
        f1 = dict(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value="75.0", value_object=EXACT("75.0"), n_eval=10000)
        for i, v in enumerate(("70.0", "80.0")):
            second(c, f"E{i + 3}", f"F{i + 3}", cite=False, run_id=f"RUN-{i + 3}", seed=i + 3, run=run("G", i + 3, f"RUN-{i + 3}"), value=v,
                   value_object=EXACT(v), n_eval=10000)
    c.reset_fact(**f1)
    x = dict(run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="90.00", value_object=EXACT("90.00"), n_eval=10000)
    if x_same:                                           # version 1 of F2 is a true duplicate of E1/F1 (digest equal)
        x = dict(f1)
        x.pop("aggregation", None)
    second(c, "E2", "F2", **x)
    extra = {}
    if selection == "group_statistic":
        say(c, "75.0", 1, aggregation="mean", selection="group_statistic", k=2)
    else:
        if selection == "best_of_runs":
            second(c, "E3", "F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="60.00", value_object=EXACT("60.00"), n_eval=10000)
            extra = dict(selection="best_of_runs", k=2)
        elif selection != "none":
            extra = dict(selection=selection)
        say(c, "74.84", 2, **extra)
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason=reason, by=by, at=at1)
    if note_only:
        c.set_content("E2", dict(facts=[base_fact("F2", **x)], note="the same record, a note only"))
    elif v2 == "same":
        y = dict(f1)
        y.pop("aggregation", None)
        c.set_content("E2", dict(facts=[base_fact("F2", **f1)]))
    else:
        y = dict(run_id="RUN-4", seed=4, run=run("G", 4, "RUN-4"), value="80.00", value_object=EXACT("80.00"), n_eval=10000)
        c.set_content("E2", dict(facts=[base_fact("F2", **y)]))
    c.refresh_deps()
    if versions == 3:
        c.set_content("E2", dict(facts=[base_fact("F2", **x)]))
        c.refresh_deps()
    if steps >= 4:
        resolve(c, "RES-2", "retired", entry_of(c, "E2", "F2"), reason=reason2, by=by2 or by, at=at2)
    if order == "21":
        c.inp["evidence_resolutions"].reverse()
    return c.standard_approvals().finish()


SEL155 = ("only_result", "none", "preselected_run", "best_of_runs", "group_statistic")
for _mode in MODES:
    for _sel in SEL155:
        for _reason in ("duplicate_registration", "data_entry_error"):
            for _by in ("P-author", "P-rev"):
                for _order in ("12", "21"):
                    case("A-155", f"{_sel}: F2 retired as {_reason} by {_by}, then version 2 is the observation of F1, not retired again ({_mode}, {_order})",
                         blocked_with("evidence_resolution_invalid"))(
                        lambda m=_mode, s=_sel, r=_reason, b=_by, o=_order: build155(m, s, r, b, steps=3, order=o))
                    case("A-155", f"{_sel}: F2 retired as {_reason} by {_by}, version 2 the observation of F1 retired again ({_mode}, {_order})",
                         lambda r: r["submission"] != "ready" and "evidence_resolution_invalid" in r["reason_codes"])(
                        lambda m=_mode, s=_sel, r=_reason, b=_by, o=_order: build155(m, s, r, b, steps=4, order=o))


for _mode in MODES:
    for _by in ("P-author", "P-rev"):
        case("A-155", f"control: a true duplicate retired, then a note-only change of the same content stays ready ({_mode}, {_by})", "ready")(
            lambda m=_mode, b=_by: build155(m, "only_result", "duplicate_registration", b, steps=2, note_only=True, x_same=True))
        case("A-155", f"a true duplicate retired, then another content of the same ID retired again: the reuse is reported ({_mode}, {_by})",
             lambda r: r["submission"] == "blocked" and "evidence_resolution_invalid" in r["reason_codes"])(
            lambda m=_mode, b=_by: build155(m, "only_result", "duplicate_registration", b, v2="other", x_same=True))
        case("A-155", f"X, Y, X of a distinct run: the second X is a new node, retired again, still reported ({_mode}, {_by})",
             lambda r: r["submission"] != "ready" and "evidence_resolution_invalid" in r["reason_codes"])(
            lambda m=_mode, b=_by: build155(m, "only_result", "data_entry_error", b, versions=3))


# ---------------------------------------------------------------- A-156: the kind of a vanished record is not the current kind of its element
def build156(mode, selection, by, reason="withdrawn_by_source", kind2="S", at=400, keep_old_kind=False):
    """E1/F1 RUN-1 seed 1 accuracy 74.84 % (bound), group G, protocol PROT-1, n_eval 10000. E2 version 1 is kind E and holds F2 (RUN-2, 90.00 %, another
    run of the same measure). F2 is retired as `reason` by `by` at `at`. E2 version 2 has the kind `kind2` (S: a literature element with facts [], E: an
    experiment element with facts []). The trusted register and the resolution are kept. selection as in build155 (best_of_runs adds RUN-3 60.00, k=2;
    group_statistic bounds the mean 75.0 of RUN-3 70.0 and RUN-4 80.0 and F2 is another run). keep_old_kind: version 2 stays kind E (control)."""
    from refeval.canon import element_digest
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    f1 = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.84", value_object=EXACT("74.84"), n_eval=10000)
    if selection == "group_statistic":
        f1 = dict(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value="75.0", value_object=EXACT("75.0"), n_eval=10000)
        for i, v in enumerate(("70.0", "80.0")):
            second(c, f"E{i + 3}", f"F{i + 3}", cite=False, run_id=f"RUN-{i + 3}", seed=i + 3, run=run("G", i + 3, f"RUN-{i + 3}"), value=v,
                   value_object=EXACT(v), n_eval=10000)
    c.reset_fact(**f1)
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="90.00", value_object=EXACT("90.00"), n_eval=10000)
    extra = {}
    if selection == "group_statistic":
        say(c, "75.0", 1, aggregation="mean", selection="group_statistic", k=2)
    else:
        if selection == "best_of_runs":
            second(c, "E3", "F3", run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"), value="60.00", value_object=EXACT("60.00"), n_eval=10000)
            extra = dict(selection="best_of_runs", k=2)
        elif selection != "none":
            extra = dict(selection=selection)
        say(c, "74.84", 2, **extra)
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason=reason, by=by, at=at)
    e2 = c.el("E2")
    e2["kind"] = "E" if keep_old_kind else kind2
    e2["content"] = dict(facts=[]) if e2["kind"] == "E" else dict(title="A study", facts=[])
    e2["version"] += 1
    e2["content_digest"] = element_digest(e2["kind"], e2["content"])
    c.refresh_deps()
    return c.standard_approvals().finish()


def held156(r):
    return r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"]


for _mode in MODES:
    for _sel in SEL155:
        for _by in ("P-author", "P-rev"):
            case("A-156", f"{_sel}: F2 of another run retired as withdrawn_by_source by {_by}, E2 becomes a literature element without facts ({_mode})", held156)(
                lambda m=_mode, s=_sel, b=_by: build156(m, s, b))
            case("A-156", f"{_sel}: F2 retired as withdrawn_by_source by {_by}, E2 stays an experiment element without facts ({_mode})", held156)(
                lambda m=_mode, s=_sel, b=_by: build156(m, s, b, kind2="E"))
            case("A-156", f"{_sel}: F2 retired as protocol_change by {_by}, E2 becomes a literature element without facts ({_mode})", held156)(
                lambda m=_mode, s=_sel, b=_by: build156(m, s, b, reason="protocol_change"))
    for _by in ("P-author", "P-rev"):
        case("A-156", f"control: a literature fact withdrawn_by_source that stays in its element is judged as on b401a1f, not a competing candidate ({_mode}, {_by})",
             lambda r: "numeric_competing_candidate" not in r["reason_codes"] and r["submission"] != "blocked")(
            lambda m=_mode, b=_by: _ctl_lit(m, b))


def _ctl_lit(mode, by):
    from .repro_audit9 import lit_retired
    return lit_retired(mode, "withdrawn_by_source", "only_result", by)


# ---------------------------------------------------------------- A-157: the evaluated items of one observation, judged with every retirement candidate at once
def build157(mode, metric, variant, n_evals=(None, 1000, 2000), retire=("E2", "E3"), by="P-author", other_run=None, selection=None):
    """Three records E1/F1, E2/F2, E3/F3 of ONE observation (RUN-1 seed 1, group G, protocol PROT-1), exact 50.0 %, with the n_eval `n_evals`. metric
    precision / recall (per_class, class cat, counts 5/10), f1 (per_class, no counts) or accuracy (variant mean: the same aggregate observation,
    k=2, over the component runs RUN-4 and RUN-5, 50.0 %, n_eval 1000). E1 is bound. `retire`: the records retired as duplicate_registration (RES-1,
    RES-2). other_run (best_of_runs, k=2): E3 is another run (RUN-3, 40.0 %, counts 4/10) with its n_eval."""
    from .fixtures import SLOTS
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    mean = variant == "mean"
    over = {} if metric == "accuracy" else dict(metric=metric, metric_variant="per_class", class_name="cat")
    counts = dict(numerator=5, denominator=10) if metric in ("precision", "recall") else None
    if mean:
        base = dict(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1)
        for i in (4, 5):
            second(c, f"E{i}", f"F{i}", cite=False, run_id=f"RUN-{i}", seed=i, run=run("G", i, f"RUN-{i}"), value="50.0", value_object=EXACT("50.0"), n_eval=1000)
    else:
        base = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1)
    kw = dict(value="50.0", value_object=EXACT("50.0"), observed_counts=counts, **over, **base)
    c.reset_fact(n_eval=n_evals[0], **kw)
    second(c, "E2", "F2", n_eval=n_evals[1], **kw)
    if other_run:
        okw = dict(kw, value="40.0", value_object=EXACT("40.0"), run_id="RUN-3", seed=3, run=run("G", 3, "RUN-3"),
                   observed_counts=dict(numerator=4, denominator=10) if counts else None)
        second(c, "E3", "F3", n_eval=n_evals[2], **okw)
    else:
        second(c, "E3", "F3", n_eval=n_evals[2], **kw)
    if metric != "accuracy":
        c.set_content("R1", dict(c.el("R1")["content"], metric=metric))
        c.refresh_deps()
        c.claim()["rendering"]["slots"] = dict(SLOTS, metric=metric, metric_variant="per_class", class_name="cat")
    extra = {}
    if mean:
        extra = dict(aggregation="mean", selection="group_statistic", k=2)
    elif other_run:
        extra = dict(selection="best_of_runs", k=2)
    say(c, "50.0", 1, **extra)
    for i, e in enumerate(retire):
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason="duplicate_registration", by=by, at=400 + 10 * i)
    return c.standard_approvals().finish()


METRICS157 = (("precision", "per_class"), ("recall", "per_class"), ("f1", "per_class"), ("accuracy", "mean"))
for _mode in MODES:
    for _metric, _variant in METRICS157:
        for _retire in ((), ("E2",), ("E3",), ("E2", "E3")):
            case("A-157", f"{_metric}/{_variant}: three records of one observation with n_eval None, 1000, 2000, retired {list(_retire)} ({_mode})",
                 blocked_with("numeric_fact_contradiction"))(
                lambda m=_mode, me=_metric, v=_variant, r=_retire: build157(m, me, v, retire=r))
        case("A-157", f"control: {_metric}/{_variant}: n_eval None, 1000, 1000, E2 and E3 retired as duplicates of E1 stays judged on the whole set ({_mode})",
             lambda r: "numeric_fact_contradiction" not in r["reason_codes"])(
            lambda m=_mode, me=_metric, v=_variant: build157(m, me, v, n_evals=(None, 1000, 1000)))
        case("A-157", f"control: {_metric}/{_variant}: n_eval 1000 on all three records, E2 and E3 retired ({_mode})", "ready")(
            lambda m=_mode, me=_metric, v=_variant: build157(m, me, v, n_evals=(1000, 1000, 1000)))
    for _metric in ("precision", "recall", "f1"):
        for _retire in ((), ("E2",)):
            case("A-157", f"{_metric}: best_of_runs k=2, E1 and E2 one run (50.0, n_eval None and 1000), E3 another run (40.0, n_eval 2000), retired {list(_retire)} ({_mode})",
                 lambda r: r["submission"] != "ready" and "numeric_sample_size_differs" in r["reason_codes"])(
                lambda m=_mode, me=_metric, r=_retire: build157(m, me, "per_class", n_evals=(None, 1000, 2000), retire=r, other_run=True))
        case("A-157", f"control: {_metric}: best_of_runs k=2, E2 retired, the other run has the same n_eval 1000 ({_mode})", "ready")(
            lambda m=_mode, me=_metric: build157(m, me, "per_class", n_evals=(None, 1000, 1000), retire=("E2",), other_run=True))

# ---------------------------------------------------------------- A-158: a duplicate retirement must not erase a rounding boundary check
def build158(mode, selection, e1_value="50.5", e2_rule="nearest_unspecified", e2_value="50", retire="duplicate_registration", by="P-author", corrected_to=None,
             joint=None):
    """Accuracy, ONE observation (RUN-1 seed 1, group G, protocol PROT-1), n_eval 1000. E1/F1 exact_decimal `e1_value` is bound, E2/F2 is rounded
    `e2_value` under `e2_rule`. retire: the reason of the retirement of F2 (RES-1, at 400), None for no retirement, "corrected" for a formal
    correction of F2 to a record E3/F3 (corrected_to: its value, exact_decimal, the same observation). joint (a value): E1 is rounded `e1_value`
    nearest_even, and E3/F3 is another duplicate, exact `joint`, retired too (RES-2): only the three records together are on an end. selection: none, only_result, preselected_run."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    one = dict(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, n_eval=1000)
    c.reset_fact(value=e1_value, value_object=ROUND(e1_value) if joint else EXACT(e1_value), **one)
    second(c, "E2", "F2", value=e2_value, value_object=ROUND(e2_value, e2_rule), **one)
    extra = {} if selection == "none" else dict(selection=selection)
    say(c, e1_value, 1, **extra)
    if joint:
        second(c, "E3", "F3", cite=False, value=joint, value_object=EXACT(joint), **one)
    if retire == "corrected":
        second(c, "E3", "F3", cite=False, value=corrected_to, value_object=EXACT(corrected_to), **one)
        resolve(c, "RES-1", "corrected", entry_of(c, "E2", "F2"), corrected_row=entry_of(c, "E3", "F3"), reason="data_entry_error", by=by, at=400)
    elif retire:
        resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason=retire, by=by, at=400)
        if joint:
            resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"), reason=retire, by=by, at=410)
    return c.standard_approvals().finish()


def held_with(*codes):
    return lambda r: r["submission"] != "ready" and set(codes) <= set(r["reason_codes"])


SEL158 = ("none", "only_result", "preselected_run")
for _mode in MODES:
    for _sel in SEL158:
        for _v in ("50.5", "49.5"):
            for _reason in ("duplicate_registration", "data_entry_error"):
                case("A-158", f"accuracy {_v} exact, a rounded 50 nearest_unspecified duplicate retired as {_reason} keeps the rounding boundary check ({_sel}, {_mode})",
                     held_with("numeric_rounding_boundary"))(
                    lambda m=_mode, s=_sel, v=_v, r=_reason: build158(m, s, e1_value=v, retire=r))
            case("A-158", f"accuracy {_v} exact with the rounded 50 nearest_unspecified duplicate, no retirement ({_sel}, {_mode})",
                 held_with("numeric_rounding_boundary"))(
                lambda m=_mode, s=_sel, v=_v: build158(m, s, e1_value=v, retire=None))
            case("A-158", f"control: nearest_even 50 with both ends valid, retired as a duplicate of {_v} ({_sel}, {_mode})", "ready")(
                lambda m=_mode, s=_sel, v=_v: build158(m, s, e1_value=v, e2_rule="nearest_even"))
        case("A-158", f"a rounded 50 nearest_even live record with a nearest_unspecified duplicate and an exact 50.5 duplicate: only the two retirements together put the value on an end ({_sel}, {_mode})",
             held_with("numeric_rounding_boundary"))(
            lambda m=_mode, s=_sel: build158(m, s, e1_value="50", joint="50.5"))
        case("A-158", f"control: a formal correction (not a duplicate retirement) of the rounded 50 record to an exact 50.5 record of the same observation is judged as before ({_sel}, {_mode})",
             lambda r: "numeric_rounding_boundary" not in r["reason_codes"])(
            lambda m=_mode, s=_sel: build158(m, s, e1_value="50.5", retire="corrected", corrected_to="50.5"))
        case("A-158", f"control: the interior 50.0 exact with the rounded 50 nearest_unspecified duplicate retired ({_sel}, {_mode})", "ready")(
            lambda m=_mode, s=_sel: build158(m, s, e1_value="50.0"))
        case("A-158", f"control: the interior 50.0 exact with the rounded 50 nearest_unspecified, no retirement ({_sel}, {_mode})", "ready")(
            lambda m=_mode, s=_sel: build158(m, s, e1_value="50.0", retire=None))


# ---------------------------------------------------------------- A-159: a condition the sentence states, and the conditions it does not show
ITEMS159 = ("dataset_version", "setting", "population_id", "time_id")
PAIRS159 = [(p, q) for p in ITEMS159 for q in ITEMS159 if p != q]          # (stated condition item, unshown condition item): 12 shown/hidden choices


def build159(mode, stated="setting", hidden="time_id", e1=("50", "round"), e2=("49.9", "B", "Y"), e3=("50.1", "B", "Z"), qualified=True, same_run=False,
             selection="none"):
    """Accuracy, n_eval 1000, separate runs (RUN-1 .. RUN-3, no group), one core key. E1 (bound) has the condition item `stated` = COND-A and `hidden`
    = COND-X and the value e1 (rounded nearest_even or exact); E2 and E3 are exact with (value, stated, hidden) = e2 and e3 (the condition values are
    COND-<letter>; "unknown" is the unknown state). The sentence states `stated` = COND-A (qualified) and omits `hidden`. same_run: E3 is one observation
    with E2 (RUN-2, the same hidden condition) with another value."""
    c = Case(mode)
    cv = lambda v: v if v == "unknown" else "COND-" + v
    obj = (lambda v: ROUND(v)) if e1[1] == "round" else (lambda v: EXACT(v))
    c.reset_fact(run=run(None, 1, "RUN-1"), run_id="RUN-1", seed=1, value=e1[0], value_object=obj(e1[0]), n_eval=1000, **{stated: cv("A"), hidden: cv("X")})
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=2, run=run(None, 2, "RUN-2"), value=e2[0], value_object=EXACT(e2[0]), n_eval=1000,
           **{stated: cv(e2[1]), hidden: cv(e2[2])})
    r3 = (2, "RUN-2") if same_run else (3, "RUN-3")
    second(c, "E3", "F3", cite=False, run_id=r3[1], seed=r3[0], run=run(None, r3[0], r3[1]), value=e3[0], value_object=EXACT(e3[0]), n_eval=1000,
           **{stated: cv(e3[1]), hidden: cv(e3[2])})
    c.claim()["cites"] = ["E1", "S1", "E2", "E3"]
    slots = {} if selection == "none" else dict(selection=selection)
    if qualified:
        slots["qualifiers"] = {stated: "COND-A"}
    say(c, e1[0], 0, **slots)
    c.refresh_deps()
    return c.standard_approvals().finish()


_cu159 = lambda r: r["submission"] != "ready" and "numeric_condition_unreviewed" in r["reason_codes"]
for _mode in MODES:
    for _p, _q in PAIRS159:
        case("A-159", f"E1 {_p}=A {_q}=X rounded 50, E2 and E3 {_p}=B, the sentence states {_p}=A and omits {_q} ({_mode})", "ready")(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q))
        case("A-159", f"E2 {_p}=A, E3 {_p}=B, the sentence states {_p}=A and omits {_q} ({_mode})", "ready")(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, e2=("49.9", "A", "Y")))
        case("A-159", f"control: the sentence does not state {_p}, E1 {_p}=A, E2 and E3 {_p}=B, {_q} differs too ({_mode})", _cu159)(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, qualified=False))
        case("A-159", f"control: E2 and E3 match the stated {_p}=A and conflict in the unshown {_q} ({_mode})", _cu159)(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, e2=("49.9", "A", "Y"), e3=("50.1", "A", "Z")))
        case("A-159", f"control: E2 matches the stated {_p}=A and conflicts with the exact bound 50.0 in the unshown {_q}, E3 {_p}=B ({_mode})", _cu159)(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, e1=("50.0", "exact"), e2=("49.9", "A", "Y")))
        case("A-159", f"control: the {_p} of E2 and E3 is unknown (not a clear difference), they conflict in the unshown {_q} ({_mode})", _cu159)(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, e2=("49.9", "unknown", "Y"), e3=("50.1", "unknown", "Z")))
        case("A-159", f"control: E2 and E3 {_p}=B are one observation with two values: the contradiction is kept ({_mode})",
             blocked_with("numeric_fact_contradiction"))(
            lambda m=_mode, p=_p, q=_q: build159(m, p, q, e3=("50.1", "B", "Y"), same_run=True))
    for _p in ITEMS159:
        case("A-159", f"control: {_p} not shown, s1 75 rounded, s2 74.6, s3 75.4 (A, B, C) is held ({_mode})", _cu159)(
            lambda m=_mode, p=_p: build159(m, p, "population_id" if p != "population_id" else "time_id", e1=("75", "round"), e2=("74.6", "B", "X"),
                                           e3=("75.4", "C", "X"), qualified=False))
        case("A-159", f"control: {_p} not shown, s1 75 rounded, s2 and s3 74.6 is ready ({_mode})", "ready")(
            lambda m=_mode, p=_p: build159(m, p, "population_id" if p != "population_id" else "time_id", e1=("75", "round"), e2=("74.6", "B", "X"),
                                           e3=("74.6", "C", "X"), qualified=False))



# ---------------------------------------------------------------- ruling 1: the release paths of A-150, ruling 2: a count supplied by a true duplicate
def build_release(mode, how, by="P-rev", n=10000):
    """E1/F1 exact 74.84 % (bound) and E2/F2 the SAME observation rounded 74.8 % (RUN-1 seed 1, group G, n_eval `n`), F2 retired as a
    duplicate_registration by `by` at 400. how: kept (F2 stays), removed (E2 version 2 has no facts), restored_same_id (version 3 returns to the original
    content under the same ID), restored_new_id (version 3 registers the same content as F9), restored_new_element (E2 leaves, a new element E9 holds the
    same content as F9), lost_other (version 3 holds another content, 74.9 %, under the ID F2). The trusted register and the resolution are kept."""
    from .repro_audit10 import drop_element
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.84", value_object=EXACT("74.84"), n_eval=n)
    dup = dict(run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value="74.8", value_object=ROUND("74.8"), n_eval=n)
    second(c, "E2", "F2", **dup)
    say(c, "74.84", 2)
    resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration", by=by, at=400)
    if how != "kept":
        if how == "restored_new_element":
            drop_element(c, "E2")
            second(c, "E9", "F9", cite=False, **dup)
        else:
            c.set_content("E2", dict(facts=[]))
            c.refresh_deps()
            if how != "removed":
                f = dict(restored_same_id=base_fact("F2", **dup), restored_new_id=base_fact("F9", **dup),
                         lost_other=base_fact("F2", **dict(dup, value="74.9", value_object=ROUND("74.9"))))[how]
                c.set_content("E2", dict(facts=[f]))
                c.refresh_deps()
    return c.standard_approvals().finish()


def build_counts(mode, n1, by="P-rev", retire=True):
    """E1/F1 rounded 74.8 % without counts (n_eval `n1`, bound) and E2/F2 the same observation with the counts 748/1000, retired as a duplicate."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.8", value_object=ROUND("74.8"), n_eval=n1)
    second(c, "E2", "F2", run_id="RUN-1", seed=1, run=run("G", 1, "RUN-1"), value="74.8", value_object=ROUND("74.8"), n_eval=1000,
           observed_counts=dict(numerator=748, denominator=1000))
    say(c, "74.8", 1)
    if retire:
        resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration", by=by, at=400)
    return c.standard_approvals().finish()


_held150 = lambda r: r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"]
for _mode in MODES:
    for _by in ("P-author", "P-rev"):
        case("R-1", f"the rounded duplicate stays in its element, retired ({_by}, {_mode})", "ready")(lambda m=_mode, b=_by: build_release(m, "kept", b))
        case("R-1", f"the rounded duplicate removed and retired is held ({_by}, {_mode})", _held150)(lambda m=_mode, b=_by: build_release(m, "removed", b))
        for _how in ("restored_same_id", "restored_new_id", "restored_new_element"):
            case("R-1", f"the rounded duplicate removed, then restored ({_how}) and approved again is ready ({_by}, {_mode})", "ready")(
                lambda m=_mode, b=_by, h=_how: build_release(m, h, b))
        case("R-1", f"the original lost, another content under the same ID: not restored, blocked ({_by}, {_mode})",
             blocked_with("evidence_resolution_invalid"))(lambda m=_mode, b=_by: build_release(m, "lost_other", b))
        for _n1 in (None, 1000):
            case("R-2", f"control: 74.8 % without counts (n_eval {_n1}) and a retired duplicate with 748/1000 is ready ({_by}, {_mode})", "ready")(
                lambda m=_mode, n=_n1, b=_by: build_counts(m, n, b))
    for _n1 in (None, 1000):
        case("R-2", f"control: 74.8 % without counts (n_eval {_n1}) and a live record with 748/1000 of the same observation is ready ({_mode})", "ready")(
            lambda m=_mode, n=_n1: build_counts(m, n, retire=False))



# ---------------------------------------------------------------- ruling 5: the trust boundary of a formal correction
def build_correction(mode, selection, by="P-rev", split_to="test"):
    """E1/F1 (RUN-1 seed 1, group G, split test) accuracy 74.84 % is bound, n_eval 10000. E2/F2 version 1 is ANOTHER run (RUN-2 seed 2, 90.00 %, split
    test). Version 2 of F2 is the same run with 74.84 % and the split `split_to`, and a formal correction (kind corrected, data_entry_error, `by`) names
    version 1 as the target and version 2 as the corrected record. The evaluator trusts the correction: it cannot see whether it is true. selection: none or
    only_result. Not a redesign of the correction system: the audited commit judges these inputs the same way (the case is a statement of the boundary)."""
    resolve, entry_of = _ctl("resolve"), _ctl("entry_of")
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="74.84", value_object=EXACT("74.84"), n_eval=10000)
    second(c, "E2", "F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="90.00", value_object=EXACT("90.00"), n_eval=10000)
    say(c, "74.84", 2, **({} if selection == "none" else dict(selection=selection)))
    old = entry_of(c, "E2", "F2")
    c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="74.84", value_object=EXACT("74.84"), n_eval=10000,
                                              split=split_to)]))
    c.refresh_deps()
    resolve(c, "RES-1", "corrected", old, entry_of(c, "E2", "F2"), reason="data_entry_error", by=by, at=400)
    return c.standard_approvals().finish()


for _mode in MODES:
    for _by in ("P-author", "P-rev"):
        case("R-5", f"formal correction of another run's 90 % to 74.84 %, selection none, split test ({_by}, {_mode})", "ready")(
            lambda m=_mode, b=_by: build_correction(m, "none", b))
        case("R-5", f"formal correction of another run's 90 % to 74.84 %, selection only_result, split test ({_by}, {_mode})",
             blocked_with("numeric_selection_conflict"))(lambda m=_mode, b=_by: build_correction(m, "only_result", b))
        case("R-5", f"formal correction of another run's 90 % to 74.84 % and of its split from test to dev, selection only_result ({_by}, {_mode})", "ready")(
            lambda m=_mode, b=_by: build_correction(m, "only_result", b, split_to="dev"))


def build159b(mode, c_value="50.4", stated="setting", hidden="time_id"):
    """best_of_runs k=2 over the group G: E1 (bound, rounded 50, `stated`=A, `hidden`=X) and E2 (49.9, the same stated condition, hidden Y) are the runs of the
    group; E3 (group H, 50.1, stated A, hidden X) is another run of the stated condition that must agree with the bound one; E4 (group H, `c_value`,
    stated B) is clearly another condition than the stated one. E2 conflicts with the set E1 + E3 in the unshown condition: reported, and E4 must not
    change that."""
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value="50", value_object=ROUND("50"), n_eval=1000, **{stated: "COND-A", hidden: "COND-X"})
    second(c, "E2", "F2", cite=False, run_id="RUN-2", seed=2, run=run("G", 2, "RUN-2"), value="49.9", value_object=EXACT("49.9"), n_eval=1000,
           **{stated: "COND-A", hidden: "COND-Y"})
    second(c, "E3", "F3", cite=False, run_id="RUN-3", seed=3, run=run("H", 3, "RUN-3"), value="50.1", value_object=EXACT("50.1"), n_eval=1000,
           **{stated: "COND-A", hidden: "COND-X"})
    second(c, "E4", "F4", cite=False, run_id="RUN-4", seed=4, run=run("H", 4, "RUN-4"), value=c_value, value_object=EXACT(c_value), n_eval=1000,
           **{stated: "COND-B", hidden: "COND-Z"})
    c.claim()["cites"] = ["E1", "S1", "E2", "E3", "E4"]
    say(c, "50", 0, selection="best_of_runs", k=2, qualifiers={stated: "COND-A"})
    c.refresh_deps()
    return c.standard_approvals().finish()


for _mode in MODES:
    for _p, _q in PAIRS159:
        case("A-159", f"control: best_of_runs k=2, a record of the stated {_p} outside the group agrees with the bound one, the joint check is as before ({_mode})", _cu159)(
            lambda m=_mode, p=_p, q=_q: build159b(m, stated=p, hidden=q))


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
