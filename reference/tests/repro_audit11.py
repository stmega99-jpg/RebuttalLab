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
