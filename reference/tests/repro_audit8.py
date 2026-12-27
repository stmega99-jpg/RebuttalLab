"""The counterexamples of the seventh independent audit (A-138 .. A-141), built with the fixtures API of 94bc1aa so that the same file runs
against the audited commit (e2859f0) and the corrected tree: `python -B -m tests.repro_audit8`. A case states what the evaluator must say:
a state, `not_ready`, or a predicate on the whole result; established = it says otherwise. Inputs refused as invalid are `rejected`,
builder failures `builder_error`: neither is counted as a counterexample or as a fix. Every finding has normal controls that must stay
as they are, and every case is built in both modes."""
import itertools
import json

from refeval import evaluate

from refeval import element_digest
from refeval.render import render

from .fixtures import Case, base_fact

CASES = []
EXACT = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
ROUND = lambda v, rule="nearest_even": dict(original_string=v, scale="percent", exactness="rounded", rounding=rule)
MODES = ("self_confirmed", "independent")


def finished(c):
    from .controls_p1b1 import finished as f
    return f(c)


def restate(*a, **k):
    from .controls_p1b1 import restate as f
    return f(*a, **k)


def pct(*a, **k):
    from .controls_p1b1 import pct as f
    return f(*a, **k)


def case(ident, label, expect):
    def register(fn):
        CASES.append((ident, label, fn, expect))
        return fn
    return register


def run(group, seed, rid, protocol="PROT-1"):
    return dict(run_id=rid, seed=seed, protocol_id=protocol, statistic_role="single_run", group_id=group, k=None)


# ---------------------------------------------------------------- A-141: one run id under two protocols
def two_records(mode, first, second):
    """E1 = first and E2 = second, each (run_id, seed, protocol_id); the same exact value, core key, measure and group G; only_result."""
    c = Case(mode)
    (r1, s1, p1), (r2, s2, p2) = first, second
    c.reset_fact(run=run("G", s1, r1, p1), run_id=r1, seed=s1, value_object=EXACT("74.84"))
    c.add("E2", "E", dict(facts=[base_fact("F2", run_id=r2, seed=s2, run=run("G", s2, r2, p2), value_object=EXACT("74.84"))]))
    c.claim()["cites"].append("E2")
    restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (the only run).", selection="only_result")
    return finished(c)


def blocked_by_conflict(r):
    return r["submission"] == "blocked" and "numeric_selection_conflict" in r["reason_codes"]


def held_undisclosed(r):
    return r["submission"] == "draft_only" and "numeric_selection_undisclosed" in r["reason_codes"]


# (label, first, second, expectation): the five normal controls of the audit and the cases around the finding
A141 = [
    ("RUN-1 seed 1 P1 and RUN-1 seed 1 P2: another protocol is distinct", ("RUN-1", 1, "P1"), ("RUN-1", 1, "P2"), blocked_by_conflict),
    ("RUN-1 seed 1 P1 and RUN-1 seed 1 P2 (control: the run id differs, it was already blocked)", ("RUN-1", 1, "P1"), ("RUN-2", 1, "P2"), blocked_by_conflict),
    ("same protocol, run id, seed and value: the same observation", ("RUN-1", 1, "P1"), ("RUN-1", 1, "P1"), "ready"),
    ("same protocol and run id, another seed: unknown", ("RUN-1", 1, "P1"), ("RUN-1", 2, "P1"), held_undisclosed),
    ("same protocol, another run id, the same seed: unknown", ("RUN-1", 1, "P1"), ("RUN-2", 1, "P1"), held_undisclosed),
    ("same protocol, another run id, both seeds known and different: distinct", ("RUN-1", 1, "P1"), ("RUN-2", 2, "P1"), blocked_by_conflict),
    ("another protocol, the same run id, a seed unknown: distinct", ("RUN-1", None, "P1"), ("RUN-1", 1, "P2"), blocked_by_conflict),
]
for _mode in MODES:
    for _label, _a, _b, _expect in A141:
        case("A-141", f"{_label} ({_mode})", _expect)(lambda m=_mode, a=_a, b=_b: two_records(m, a, b))

# the 24 conditions of the audit: protocol (2) x run id (2) x seed (3) for the second record, the first being RUN-1 seed 1 P1
for _mode in MODES:
    for _p, _r, _s in itertools.product(("P1", "P2"), ("RUN-1", "RUN-2"), (1, 2, None)):
        if (_p, _r, _s) == ("P1", "RUN-1", 1):
            _expect = "ready"
        elif _p == "P2" or (_r == "RUN-2" and _s == 2):
            _expect = blocked_by_conflict
        else:
            _expect = held_undisclosed
        case("A-141", f"grid: RUN-1 seed 1 P1 against {_r} seed {_s} {_p} ({_mode})", _expect)(
            lambda m=_mode, b=(_r, _s, _p): two_records(m, ("RUN-1", 1, "P1"), b))


# ---------------------------------------------------------------- shared builders of A-138 / A-139: a mean of runs over one n
def agg_run(group, k, rid="RUN-G", seed=None):
    return dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="aggregate", group_id=group, k=k)


def second(c, eid, fid, cite=True, **over):
    c.add(eid, "E", dict(facts=[base_fact(fid, **over)]))
    if cite:
        c.claim()["cites"].append(eid)


def say(c, value, places, **slot_extra):
    claim = c.claim()
    slots = dict(claim["rendering"]["slots"], value=dict(decimal=value, places=places, display_unit="percent"), **slot_extra)
    claim["rendering"]["slots"] = slots
    text = render(claim["rendering"]["template_id"], slots)
    claim["rendering"]["text"] = text
    c.set_content("C1", dict(text=text))
    c.set_content("D1", Case.doc_content(text))
    c.refresh_deps()


# ---------------------------------------------------------------- A-138: a mean with three or more candidates and the 0 % / 100 % display
def mean_display(mode, parts, shown, n_eval):
    """accuracy, group G, mean of k=2 runs (nearest_even, no counts), the aggregate record rounded `shown`, the sentence shows `shown` with no decimal."""
    c = Case(mode)
    c.reset_fact(aggregation="mean", run=agg_run("G", 2), value=shown, value_object=ROUND(shown))
    for i, v in enumerate(parts):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=run("G", i + 1, f"RUN-{i + 1}"), value=v,
               value_object=ROUND(v), n_eval=n_eval, cite=False)
    restate(c, pct(0, decimal=shown), f"The accuracy of ours was {shown}% on the example-set test split (mean over 2 runs).",
            aggregation="mean", selection="group_statistic", k=2)
    return finished(c)


def misrepresented(r):
    return r["submission"] == "blocked" and "numeric_boundary_misrepresented" in r["reason_codes"]


# the 24 conditions: n_eval (3) x [0 from 0.1/0.3, 100 from 99.9/99.7, controls 0.0/0.0 -> 0, 100.0/100.0 -> 100] x mode (2)
for _mode in MODES:
    for _n in (1000, 10000, 100000):
        case("A-138", f"mean of rounded 0.1 and 0.3 over {_n} items shown as 0 ({_mode})", misrepresented)(
            lambda m=_mode, n=_n: mean_display(m, ("0.1", "0.3"), "0", n))
        case("A-138", f"mean of rounded 99.9 and 99.7 over {_n} items shown as 100 ({_mode})", misrepresented)(
            lambda m=_mode, n=_n: mean_display(m, ("99.9", "99.7"), "100", n))
        case("A-138", f"mean of rounded 0.0 and 0.0 over {_n} items shown as 0 (control) ({_mode})", "ready")(
            lambda m=_mode, n=_n: mean_display(m, ("0.0", "0.0"), "0", n))
        case("A-138", f"mean of rounded 100.0 and 100.0 over {_n} items shown as 100 (control) ({_mode})", "ready")(
            lambda m=_mode, n=_n: mean_display(m, ("100.0", "100.0"), "100", n))


# ---------------------------------------------------------------- A-139: the range and the lattice of a mean against another aggregate observation
def competing(r):
    return r["submission"] == "draft_only" and "numeric_competing_candidate" in r["reason_codes"]


def two_means(mode, g_runs, g_shown, places, n, h_value, h_runs=False, bound="G", h_first=False, reorder=False):
    """G (RUN-G, group G, seed 1, rounded g_shown) with runs g_runs over n items; H (RUN-H, group H, seed 2, k=2, exact h_value), optionally with
    its own registered runs (exact, 100000 items); the claim is bound to G or H; h_first registers H's records before G's runs; reorder changes the
    run ids and seeds (and so their sorted order)."""
    names = ("RUN-Z", "RUN-A") if reorder else ("RUN-1", "RUN-2")
    seeds = (9, 7) if reorder else (1, 2)
    c = Case(mode)
    g = dict(aggregation="mean", run=agg_run("G", 2, "RUN-G", 1), run_id="RUN-G", seed=1, value=g_shown, value_object=ROUND(g_shown))
    h = dict(aggregation="mean", run=agg_run("H", 2, "RUN-H", 2), run_id="RUN-H", seed=2, value=h_value, value_object=EXACT(h_value))
    if bound == "G":
        c.reset_fact(**g)
        fh = base_fact("F9", **h)
    else:
        c.reset_fact(**h)
        fh = base_fact("F9", **g)

    def add_runs(group, values, rounded, first, n=n):
        for i, v in enumerate(values):
            second(c, f"E{first + i}", f"F{first + i}", run_id=names[i] + group, seed=seeds[i] + (10 if group == "H" else 0),
                   run=run(group, seeds[i] + (10 if group == "H" else 0), names[i] + group), value=v,
                   value_object=ROUND(v) if rounded else EXACT(v), n_eval=n, cite=False)

    def add_other():
        c.add("E9", "E", dict(facts=[fh]))
        c.claim()["cites"].append("E9")
    if h_first:
        add_other()
    add_runs("G", g_runs, True, 2)
    if h_runs:
        add_runs("H", h_runs, False, 5, n=100000)
    if not h_first:
        add_other()
    say(c, g_shown if bound == "G" else h_value, len(g_shown.partition(".")[2]) if bound == "G" else len(h_value.partition(".")[2]),
        aggregation="mean", selection="group_statistic", k=2)
    return finished(c)


def halves(h):
    """exact runs whose mean is h (percent): h-10 and h+10."""
    from decimal import Decimal
    d = Decimal(h)
    return (str(d - 10), str(d + 10))


# (G runs, G shown, places, n, [(H value, expectation)]): the two modes of the audit
A139 = [
    (("20.00", "80.00"), "50.0", 1, 100000, [("50.04", competing), ("50.004", "ready"), ("50.00", "ready"), ("51.00", competing)]),
    (("20.0", "80.0"), "50", 0, 10000, [("50.001", competing), ("50.04", "ready"), ("50.00", "ready"), ("51.00", competing)]),
]
for _mode in MODES:
    for _runs, _shown, _pl, _n, _hs in A139:
        for _h, _expect in _hs:
            case("A-139", f"mean G = {_shown} (runs {_runs[0]}, {_runs[1]} over {_n}); another aggregate H exact {_h} ({_mode})", _expect)(
                lambda m=_mode, r=_runs, s=_shown, p=_pl, n=_n, h=_h: two_means(m, r, s, p, n, h))
            # variations: H's own runs registered, the order and the ids changed, the sides swapped (the claim bound to H, whose runs are registered)
            case("A-139", f"the same, H with registered runs ({_mode}), H = {_h}, n {_n}", _expect)(
                lambda m=_mode, r=_runs, s=_shown, p=_pl, n=_n, h=_h: two_means(m, r, s, p, n, h, h_runs=halves(h)))
            case("A-139", f"the same, H first and other run ids and seeds ({_mode}), H = {_h}, n {_n}", _expect)(
                lambda m=_mode, r=_runs, s=_shown, p=_pl, n=_n, h=_h: two_means(m, r, s, p, n, h, h_runs=halves(h), h_first=True, reorder=True))
            case("A-139", f"swapped: the claim bound to H = {_h} (runs registered), G is the other ({_mode}), n {_n}", _expect)(
                lambda m=_mode, r=_runs, s=_shown, p=_pl, n=_n, h=_h: two_means(m, r, s, p, n, h, h_runs=halves(h), bound="H"))


# ---------------------------------------------------------------- A-140: three observations, a coarse rounded value hides the others
def three(mode, e2, e3, bind=1, selection="none", cite=True, reverse=False, ids=False, shown_rule="nearest_even"):
    """accuracy, group G, own experiment, every run n_eval 1000, no counts. E1/F1 RUN-1 seed 1 rounded 50 %; E2/F2 RUN-2 seed 2 exact e2;
    E3/F3 RUN-3 seed 3 exact e3. The claim is bound to E<bind> and shows its value. `reverse` registers E3 before E2 (E2 and E3 swap their
    elements and ids), `ids` uses other run ids and seeds, `cite` off leaves the others uncited, `selection` the disclosed selection."""
    c = Case(mode)
    rid = ("RUN-C", "RUN-A", "RUN-B") if ids else ("RUN-1", "RUN-2", "RUN-3")
    sd = (7, 5, 3) if ids else (1, 2, 3)
    c.reset_fact(run=run("G", sd[0], rid[0]), run_id=rid[0], seed=sd[0], value="50", value_object=ROUND("50", shown_rule), n_eval=1000)
    vals = (e2, e3) if not reverse else (e3, e2)
    for i, v in enumerate(vals):
        second(c, f"E{i + 2}", f"F{i + 2}", cite=cite or bind == i + 2, run_id=rid[i + 1], seed=sd[i + 1], run=run("G", sd[i + 1], rid[i + 1]),
               value=v, value_object=EXACT(v), n_eval=1000)
    if bind != 1:
        c.bind("CL1", f"E{bind}", f"F{bind}")
    shown = {1: "50", 2: vals[0], 3: vals[1]}[bind]
    extra = dict(selection=selection) if selection != "none" else {}
    if selection == "best_of_runs":
        extra["k"] = 1
    say(c, shown, len(shown.partition(".")[2]), **extra)
    return finished(c)


def outside_group(mode, e2, e3, selection="best_of_runs"):
    """E1 and E4 are the two runs of group G (50 %, best_of_runs k=2, bound to E1); E2 and E3 are runs of other groups H and I (candidates
    outside the group, A-140), which must still be able to share one value with the reported one."""
    c = Case(mode)
    c.reset_fact(run=run("G", 1, "RUN-1"), value="50", value_object=ROUND("50"), n_eval=1000)
    for i, (g, v) in enumerate((("H", e2), ("I", e3))):
        second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 2}", seed=i + 2, run=run(g, i + 2, f"RUN-{i + 2}"), value=v, value_object=EXACT(v), n_eval=1000)
    second(c, "E4", "F4", run_id="RUN-4", seed=4, run=run("G", 4, "RUN-4"), value="40.0", value_object=EXACT("40.0"), n_eval=1000)
    say(c, "50", 0, selection=selection, k=2)
    return finished(c)


def held_any(r):
    return r["submission"] == "draft_only" and bool({"numeric_selection_undisclosed", "numeric_competing_candidate"} & set(r["reason_codes"]))


def competing_held(r):
    return r["submission"] == "draft_only" and "numeric_competing_candidate" in r["reason_codes"]


for _mode in MODES:
    for _bind in (1, 2, 3):
        # the 24 conditions of the audit: 3 bindings x (E2, E3) = (49.9, 50.1) and the swap, and the two normal controls, in both modes
        case("A-140", f"E1 50% nearest_even, E2 49.9, E3 50.1, bound to E{_bind} ({_mode})", held_undisclosed)(
            lambda m=_mode, b=_bind: three(m, "49.9", "50.1", b))
        case("A-140", f"E2 50.1, E3 49.9 (swapped), bound to E{_bind} ({_mode})", held_undisclosed)(
            lambda m=_mode, b=_bind: three(m, "50.1", "49.9", b))
        case("A-140", f"control E2 50.0, E3 50.0, bound to E{_bind} ({_mode})", "ready")(lambda m=_mode, b=_bind: three(m, "50.0", "50.0", b))
        case("A-140", f"control E2 49.9, E3 49.9, bound to E{_bind} ({_mode})", "ready")(lambda m=_mode, b=_bind: three(m, "49.9", "49.9", b))
        # variations: records registered in the other order, other run ids and seeds, the others not cited, the selection preselected_run
        case("A-140", f"reversed registration, bound to E{_bind} ({_mode})", held_undisclosed)(lambda m=_mode, b=_bind: three(m, "49.9", "50.1", b, reverse=True))
        case("A-140", f"other run ids and seeds, bound to E{_bind} ({_mode})", held_undisclosed)(lambda m=_mode, b=_bind: three(m, "49.9", "50.1", b, ids=True))
        case("A-140", f"the others not cited, bound to E{_bind} ({_mode})", held_undisclosed)(lambda m=_mode, b=_bind: three(m, "49.9", "50.1", b, cite=False))
        case("A-140", f"preselected_run, bound to E{_bind} ({_mode})", held_undisclosed)(
            lambda m=_mode, b=_bind: three(m, "49.9", "50.1", b, selection="preselected_run"))
        case("A-140", f"control preselected_run, E2 50.0, E3 50.0, bound to E{_bind} ({_mode})", "ready")(
            lambda m=_mode, b=_bind: three(m, "50.0", "50.0", b, selection="preselected_run"))
        # other groups: best_of_runs counts only the group, so the candidates outside it must still agree with each other and with the value
    case("A-140", f"best_of_runs k=2, E2 and E3 in other groups 49.9 / 50.1, bound to E1 ({_mode})", competing_held)(
        lambda m=_mode: outside_group(m, "49.9", "50.1"))
    case("A-140", f"control best_of_runs k=2, E2 and E3 in other groups 50.0 / 50.0, bound to E1 ({_mode})", "ready")(
        lambda m=_mode: outside_group(m, "50.0", "50.0"))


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
