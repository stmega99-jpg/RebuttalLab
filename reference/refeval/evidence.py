"""Evidence of a claim: which facts compete (set A), what the trusted register and the resolutions say about them, and the
evidence set that approvals bind. The checks themselves are added by the later P1b-1 commits in this module.

Three sets are kept apart (SPEC section 8): A, the facts registered in the case that are relevant to the claim's core key
(entity, metric, dataset, split), whatever the claim cites; B, the facts the claim binds; C, the elements the claim cites.
B must be reachable from C. Removing a citation never removes a fact from A.
"""
from .canon import evidence_set_digest


def claim_core(claim, fact_by_ref=None):
    """(entity, metric, dataset, split) a value statement is about, or None for any other claim (plan, free text, unusable slots).
    The core key of the BOUND fact wins when there is one: a sentence that cannot be rendered (or names another metric) must not
    move the claim out of the set of facts it is bound to."""
    if fact_by_ref:
        b = next((x for x in claim.get("numeric_bindings", []) if x["slot"] == "value"), None)
        f = None if b is None else fact_by_ref.get((b["source"]["element_id"], b["source"]["fact_id"]))
        if f is not None and value_slots(claim) is not None:
            return list(f.core)
    r = claim.get("rendering")
    if not (isinstance(r, dict) and r.get("template_id") == "value_statement" and isinstance(r.get("slots"), dict)):
        return None
    slots = r["slots"]
    parts = [slots.get(k) for k in ("entity", "metric", "dataset", "split")]
    return list(parts) if all(isinstance(p, str) for p in parts) else None


def core_dict(core):
    return None if core is None else dict(zip(("entity", "metric", "dataset", "split"), core))


def relevant_facts(core, facts):
    """Set A: every current fact whose core key equals the claim's, in a fixed order."""
    return [f for f in facts if core is not None and list(f.core) == list(core)]


def register_rows(core, register, facts, resolutions):
    """The register rows an evidence set covers: the rows of the CURRENT version of the relevant facts, and every row a
    resolution of this core key points at. History rows nobody resolved are not part of it (an edit that is reverted leaves
    the evidence set as it was)."""
    now = {(f.eid, f.id, f.version, f.digest) for f in facts}
    pointed = set()
    for x in resolutions:
        for ref in (x["target"], x["corrected_to"]):
            if ref:
                pointed.add((ref["element_id"], ref["fact_id"], ref["version"], ref["fact_digest"]))
    return [r for r in register if core is not None and r["core"] == core_dict(core)
            and (r["element_id"], r["fact_id"], r["version"], r["fact_digest"]) in now | pointed]


def resolution_rows(core, register, resolutions):
    """Resolutions whose target or corrected_to row belongs to the claim's core key (past or present)."""
    rows = {(r["element_id"], r["fact_id"], r["version"], r["fact_digest"]): r for r in register}

    def about(ref):
        row = rows.get((ref["element_id"], ref["fact_id"], ref["version"], ref["fact_digest"])) if ref else None
        return row is not None and core is not None and row["core"] == core_dict(core)
    return [x for x in resolutions if about(x["target"]) or about(x["corrected_to"])]


def set_digest(core, facts, register, resolutions):
    a = relevant_facts(core, facts)
    rs = resolution_rows(core, register, resolutions)
    return evidence_set_digest(core_dict(core), a, register_rows(core, register, a, rs), rs)


# ======================================================================================================================
# numeric checks of one claim (SPEC 13.4): the displayed number against the bound fact. Every check that can run, runs.
# ======================================================================================================================
import json
from fractions import Fraction

from . import facts as factlib  # noqa: E402
from . import numeric as nm  # noqa: E402
from .render import RenderError, render  # noqa: E402

BINDABLE_SLOTS = ("value",)
BASES = ("value", "observed_counts")
COUNTS_METRICS = {("precision", "binary"), ("precision", "per_class"), ("recall", "binary"), ("recall", "per_class")}
SINGLE_PROPORTION = ("accuracy", "standard")           # successes / evaluated items
# source_role of the sentence -> (kind of the element the fact lives in, source_kind of a literature fact)
ROLE_SOURCE = {"own_experiment": ("E", None), "original_report": ("S", "primary_text"), "secondary_report": ("S", "secondary_citation"),
               "author_summary": ("S", "author_summary"), "figure_reading": ("S", "figure_reading")}


def _r(code, claim_id, detail, **refs):
    """A reason. `refs` is the machine-readable part of the diagnostic (fact ids, versions, resolution ids, counts): the text of `detail`
    is for people, `refs` is what a program compares."""
    out = dict(code=code, subject=claim_id, detail=detail)
    if refs:
        out["refs"] = {k: refs[k] for k in sorted(refs)}
    return out


def value_slots(claim):
    """The rendering slots of a value statement as a dict, or None (another template, no rendering, unusable slots)."""
    r = claim.get("rendering")
    if isinstance(r, dict) and r.get("template_id") == "value_statement" and isinstance(r.get("slots"), dict):
        return r["slots"]
    return None


def fact_consistency(f, claim_id):
    """Internal agreement of one fact (A-52, A-75). Counts and the evaluated items are related per metric:
    accuracy (standard): successes / evaluated items, so the denominator IS n_eval, and without counts n_eval must still allow a whole
    number of successes for the reported value; precision and recall (binary or per class): the denominator is the number of predicted
    (precision) or actual (recall) positives of the class, at most n_eval, never n_eval itself; other metrics and any aggregate carry
    no counts. Nothing is enumerated: whole-number feasibility is decided arithmetically."""
    out, d = [], f.d
    counts, n = d["observed_counts"], d["n_eval"]
    metric = d["metric"]
    kind = (metric, d["metric_variant"])
    if counts is not None:
        if (kind != SINGLE_PROPORTION and kind not in COUNTS_METRICS) or d["aggregation"] != "single":
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: counts only for a single binomial proportion", fact=[f.eid, f.id, f.version]))
        elif not nm.counts_consistent(f.fv, counts):
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: observed_counts disagree with the value under its rounding rule", fact=[f.eid, f.id, f.version]))
        if n is not None and kind == SINGLE_PROPORTION and n != counts["denominator"]:
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: n_eval differs from the denominator of the counts", fact=[f.eid, f.id, f.version]))
        elif n is not None and kind in COUNTS_METRICS and counts["denominator"] > n:
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: more predicted or actual positives than evaluated items", fact=[f.eid, f.id, f.version]))
    elif n is not None and kind == SINGLE_PROPORTION and d["aggregation"] == "single" and not nm.successes_possible(f.fv, n):
        out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: no whole number of successes out of {n} items gives the value", fact=[f.eid, f.id, f.version]))
    elif n is not None and kind in COUNTS_METRICS and d["aggregation"] == "single":
        # A-125, A-131: the denominator is the predicted or actual positives, some q with 1 <= q <= n (never n by assumption); decided exactly
        if not nm.ratio_possible(f.fv.interval(), n):
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: no ratio with a denominator of at most {n} gives the value", fact=[f.eid, f.id, f.version]))
    return out


def _cond_text(f, key):
    kind, ident = f.cond(key)
    return ident if kind == "value" else kind


def check_claim_numbers(claim, ctx):
    """(reasons, record) for one value-statement claim. `ctx` has elements, fact_by_ref, register_rows, the claim's citations and the
    case mode. Each check has its own preconditions (record[name] = evaluated | not_evaluated: <the input that is missing>); a check
    whose inputs are unusable is not run and never invents a mismatch, and it never stops a check that does not depend on it."""
    cid = claim["claim_id"]
    slots = value_slots(claim)
    out, rec = [], {}
    if slots is None:
        return out, rec
    number = slots.get("value")
    number_ok = isinstance(number, dict) and not nm.number_problems(number)
    sentence_problem = None
    try:
        render(claim["rendering"]["template_id"], slots)
    except RenderError as exc:
        sentence_problem = f"{exc.code}: {exc.detail}"[:160]
    sentence_ok = sentence_problem is None
    bindings = {b["slot"]: b for b in claim.get("numeric_bindings", [])}
    for name in sorted(set(bindings) - set(BINDABLE_SLOTS)):
        out.append(_r("numeric_binding_unknown_slot", cid, name[:64]))
    b = bindings.get("value")
    if b is None:
        out.append(_r("numeric_binding_missing", cid, "the value slot is not bound to any fact"))
        why = "not_evaluated: the value slot has no binding"
        rec.update(source=why, version=why, literature=why, mode=why, context=why, value=why)
        return out, rec
    if b["scale_conversion"] not in nm.CONVERSIONS or b["basis"] not in BASES:
        out.append(_r("unsupported_numeric_rule", cid, f"{b['scale_conversion'][:32]} / {b['basis'][:32]}"))
    src = b["source"]
    element = ctx.elements.get(src["element_id"])
    f = ctx.fact_by_ref.get((src["element_id"], src["fact_id"]))
    reach = set()
    for ref in claim["cites"]:
        reach |= ctx.closure(ref)
    if element is None or element["kind"] not in ("E", "S") or f is None:
        out.append(_r("numeric_source_not_found", cid, f"{src['element_id']}/{src['fact_id']}"))
        why = "not_evaluated: the bound fact does not exist"
        rec.update(source="evaluated", version=why, literature=why, mode=why, context=why, value=why)
        return out, rec
    if src["element_id"] not in reach:
        out.append(_r("numeric_source_not_cited", cid, f"{src['element_id']} is not reachable from the claim's citations"))
    rec["source"] = "evaluated"
    # ---- version and content of the bound fact (the lineage and the trusted register must both say so)
    version_ok = True
    if src["version"] > element["version"]:
        out.append(_r("numeric_source_not_found", cid, f"{src['element_id']} has no version {src['version']}"))
        version_ok = False
    elif src["fact_digest"] != f.digest:
        out.append(_r("numeric_source_changed", cid, f"{src['element_id']}/{src['fact_id']} is not the fact the claim was bound to"))
        version_ok = False
    elif src["version"] < element["version"]:
        row = next((x for x in element.get("lineage", []) if x["version"] == src["version"]), None)
        recorded = [] if row is None else [x["fact_digest"] for x in row.get("facts", []) if x["fact_id"] == src["fact_id"]]
        registered = ctx.register_rows.get((src["element_id"], src["fact_id"], src["version"]))
        if recorded != [src["fact_digest"]] or registered is None or registered["fact_digest"] != src["fact_digest"]:
            out.append(_r("numeric_source_version_unverified", cid,
                          f"no consistent record of {src['fact_id']} in version {src['version']} of {src['element_id']} (lineage and register)"))
    rec["version"] = "evaluated" if version_ok else "evaluated: the binding names another content of the fact"
    out += fact_consistency(f, cid)
    d = f.d
    unknown = [k for k in factlib.CONDITION_KEYS if f.cond(k)[0] == "unknown"]
    if unknown:
        out.append(_r("numeric_condition_unknown", cid, "conditions not known: " + ",".join(unknown)))
    # ---- provenance and source mode: they depend on the fact, the claim types and the source role, not on the rest of the sentence
    types = set(claim["claim_types"])
    allowed_kinds = {k for t, k in (("descriptive_estimate", "E"), ("literature_report", "S")) if t in types}
    if allowed_kinds and f.kind not in allowed_kinds:
        out.append(_r("numeric_source_mode_mismatch", cid, f"claim types {','.join(sorted(types))} do not rest on a fact of an element of kind {f.kind}"))
    basis = claim["attributes"]["evidence_basis"]
    basis_value = basis.get("value") if basis["declaration"] == "declared" else None
    if basis_value in ("own_experiment", "literature") and not (basis_value == "own_experiment" and "literature_report" in types):
        if (basis_value == "own_experiment") != (f.kind == "E"):
            out.append(_r("numeric_source_mode_mismatch", cid, f"evidence_basis {basis_value} but the fact is in an element of kind {f.kind}"))
    role = slots.get("source_role", "own_experiment")
    if role == "recomputed":
        out.append(_r("unsupported_numeric_rule", cid, "recomputation from an original report is not implemented"))
        rec["mode"] = "evaluated"
    elif isinstance(role, str) and role in ROLE_SOURCE:
        want_kind, want_source = ROLE_SOURCE[role]
        if f.kind != want_kind or (want_source is not None and d["source"]["source_kind"] != want_source):
            have = f.kind if f.kind == "E" else f"S/{d['source']['source_kind']}"
            out.append(_r("numeric_source_mode_mismatch", cid, f"source_role {role} but the fact is {have}: a {have.split('/')[-1]} is not promoted to another kind of source"))
        rec["mode"] = "evaluated"
    else:
        rec["mode"] = "not_evaluated: source_role is not one of the closed roles"
    lit = check_literature(claim, f, ctx)
    out += lit
    rec["literature"] = "evaluated" if f.kind == "S" else "not_evaluated: not a literature fact"
    if not sentence_ok or not version_ok:
        why = ("not_evaluated: " + sentence_problem) if not sentence_ok else "not_evaluated: the binding names another content of the fact"
        rec.update(context=why, value=why)                                 # no mismatch is invented from what cannot be compared
        return out, rec
    # ---- the sentence is about the bound fact (identity of what is measured)
    pairs = (("entity", "entity"), ("metric", "metric"), ("dataset", "dataset"), ("split", "split"), ("metric_variant", "metric_variant"),
             ("class_name", "class_name"), ("positive_class", "positive_class"), ("aggregation", "aggregation"))
    defaults = dict(metric_variant="standard", class_name=None, positive_class=None, aggregation="single")
    for slot_key, fact_key in pairs:
        if slots.get(slot_key, defaults.get(slot_key)) != d[fact_key]:
            out.append(_r("numeric_context_mismatch", cid, f"{slot_key}: the sentence says {slots.get(slot_key, defaults.get(slot_key))!r}, "
                                                           f"the fact says {d[fact_key]!r}"))
    quals = slots.get("qualifiers", {}) if isinstance(slots.get("qualifiers", {}), dict) else {}
    for key, value in sorted(quals.items()):
        if key in factlib.CONDITION_KEYS and f.cond(key) != ("value", value):
            out.append(_r("numeric_context_mismatch", cid, f"{key}: the sentence says {value!r}, the fact says {_cond_text(f, key)!r}"))
    if d["aggregation"] != "single" and slots.get("k") != f.k:
        out.append(_r("numeric_context_mismatch", cid, "k: the sentence and the fact disagree on the number of runs"))
    rec["context"] = "evaluated"
    # ---- scale, value, precision
    if not number_ok:
        rec["value"] = "not_evaluated: the displayed number is not a well-formed slot"
        return out, rec
    needed = nm.conversion_needed(d["value"]["scale"], number["display_unit"])
    if b["scale_conversion"] in nm.CONVERSIONS and b["scale_conversion"] != needed:
        out.append(_r("numeric_scale_mismatch", cid, f"the fact is in {d['value']['scale']}, the sentence in {number['display_unit']}: "
                                                      f"conversion {needed} is needed, not {b['scale_conversion']}"))
        rec["value"] = "not_evaluated: scale mismatch"
        return out, rec
    if b["basis"] == "observed_counts" and f.kind == "S":
        out.append(_r("unsupported_numeric_rule", cid, "a value computed from the observed counts of a source is a recomputation, not what the source printed; "
                                                       "recomputation is not implemented", fact=[f.eid, f.id]))
        rec["value"] = "not_evaluated: recomputation from counts of a literature fact is not supported"
        return out, rec
    if b["basis"] == "observed_counts":
        if d["observed_counts"] is None:
            out.append(_r("numeric_fact_incomplete", cid, "the binding names observed_counts but the fact has none"))
            rec["value"] = "not_evaluated: no counts"
            return out, rec
        counts = (d["observed_counts"]["numerator"], d["observed_counts"]["denominator"])
        found = nm.compare_display(f.fv, number, basis="observed_counts", counts=counts)
    else:
        found = nm.compare_display(f.fv, number)
    out += [_r(code, cid, detail) for code, detail in found]
    if f.kind == "E" and not any(code == "numeric_boundary_misrepresented" for code, _ in found):
        # A-126: an own experiment states its measured value: when ALL records of the observation fix it away from 0 or from 1, a display
        # of 0 % or 100 % misrepresents it, whatever the basis or the record bound. (A source's printed 0 % or 100 % may be quoted as
        # printed: the evaluator then says what the source printed, not the measured value.)
        same = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.excluded and g.family == f.family and g.measure == f.measure
                and (g is f or factlib.observation_relation(f, g) == "same")]
        records = same if f in same else same + [f]
        pool = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.excluded]
        fe = aggregate_feasible(factlib.feasible(records), records, pool)
        shown = nm.slot_proportion(number)[0]
        if not fe.empty and shown == 0 and fe.interval.lo > 0:
            out.append(_r("numeric_boundary_misrepresented", cid, "the observation is not zero, and the sentence shows zero"))
        elif not fe.empty and shown == 1 and fe.interval.hi < 1:
            out.append(_r("numeric_boundary_misrepresented", cid, "the observation is below one, and the sentence shows the maximum"))
    rec["value"] = "evaluated"
    return out, rec


# ======================================================================================================================
# trusted register, resolutions, competition and selection (SPEC 13.5 - 13.7)
# ======================================================================================================================
def _ref(ref):
    return (ref["element_id"], ref["fact_id"], ref["version"], ref["fact_digest"])


def _row_ref(r):
    return (r["element_id"], r["fact_id"], r["version"], r["fact_digest"])


def trusted_register(register):
    """(rows, conflicts, trusted): the register rows that can be trusted, by (element, fact, version), BEFORE anything is looked up.
    A key that is listed more than once (identical or not, in any order) is trusted for nothing: none of its rows is used by the
    register check, the lineage check, the evidence set or the resolutions, and the key is reported. So the order of the rows never
    matters, and a corrupt duplicate cannot be the row a resolution or a version check relies on."""
    groups = {}
    for r in register:
        groups.setdefault((r["element_id"], r["fact_id"], r["version"]), []).append(r)
    rows = {k: g[0] for k, g in groups.items() if len(g) == 1}
    conflicts = {k: len(g) for k, g in groups.items() if len(g) > 1}
    return rows, conflicts, [rows[k] for k in sorted(rows)]


def check_registry(facts, rows, conflicts, resolutions, elements, now):
    """Reasons about the trusted register, the lineage and the evidence resolutions, and the set of excluded facts.

    * every current fact has the register row of its version (digest, identity, value, core all equal); a key with several rows is
      reported and none of them is used; an element is never older than its newest register row (`evidence_version_rollback`);
    * the lineage lists each fact once per version and agrees with the register;
    * between two consecutive rows of one fact a change of identity (the measure and the whole observation record) OR of the numeric
      content (value, counts, n_eval), and the disappearance of a fact, must be the target of a resolution;
    * resolutions are validated as a whole and then applied. A target with two resolutions invalidates all of them; a correction names
      the next content of the same fact when the fact continues, or another fact of the SAME identity (any of its versions: the path is
      followed through its later corrections, A-116) when it does not; the path's terminal (active, retired, unresolved) decides, and a
      path to another fact must end in the corrected record's identity (A-124). Cycles and branches are invalid. An invalid resolution is not applied,
      whatever the order of the records."""
    out = []
    for (eid, fid, version), n in sorted(conflicts.items()):
        out.append(_r("evidence_register_conflict", eid, f"{n} register rows for {eid}/{fid} version {version}: none of them is trusted",
                      fact=[eid, fid, version], rows=n))
    by_ref = {_row_ref(r): r for r in rows.values()}
    current = {(f.eid, f.id): f for f in facts}
    for f in facts:
        row = rows.get((f.eid, f.id, f.version))
        if row is None:
            if (f.eid, f.id, f.version) not in conflicts:
                out.append(_r("evidence_register_entry_missing", f.eid, f"{f.id} version {f.version} is not in the trusted register", fact=[f.eid, f.id, f.version]))
        elif (row["fact_digest"], row["identity_digest"], row["value_digest"], row["core"]) != (f.digest, f.identity_digest(), f.value_digest(), core_dict(f.core)):
            out.append(_r("evidence_register_conflict", f.eid, f"{f.id} version {f.version} differs from its register row", fact=[f.eid, f.id, f.version]))
    newest = {}
    for r in rows.values():
        newest[r["element_id"]] = max(newest.get(r["element_id"], 0), r["version"])
    for eid, version in sorted(newest.items()):
        if eid in elements and elements[eid]["version"] < version:
            out.append(_r("evidence_version_rollback", eid, f"the element is at version {elements[eid]['version']} but the trusted register holds version {version}",
                          element=eid, version=elements[eid]["version"], register_version=version))
    for eid, e in sorted(elements.items()):                 # the lineage against the register
        for x in e.get("lineage", []):
            ids = [y["fact_id"] for y in x.get("facts", [])]
            for dup in sorted({i for i in ids if ids.count(i) > 1}):
                out.append(_r("lineage_inconsistent", eid, f"version {x['version']} lists the fact {dup} more than once", fact=[eid, dup, x["version"]]))
            for y in x.get("facts", []):
                row = rows.get((eid, y["fact_id"], x["version"]))
                if row is not None and row["fact_digest"] != y["fact_digest"]:
                    out.append(_r("lineage_inconsistent", eid, f"version {x['version']}: the lineage and the register disagree on {y['fact_id']}",
                                  fact=[eid, y["fact_id"], x["version"]], register=True))   # A-128: a contradiction of the register check

    def content(row):
        return (row["element_id"], row["fact_id"], row["identity_digest"], row["value_digest"], json.dumps(row["core"], sort_keys=True))

    def fact_content(f):
        return (f.eid, f.id, f.identity_digest(), f.value_digest(), json.dumps(core_dict(f.core), sort_keys=True))
    # A node is one STRETCH of a fact's history: consecutive versions with the same identity and numeric content (a note-only edit is the
    # same node). A later return to an earlier content (X, Y, X) is a NEW node: the path X -> Y -> X is a chain, not a cycle, and what
    # was recorded about the first X (a retirement, an approval) is not about the second.
    history, segment, chain = {}, {}, {}
    for r in rows.values():
        history.setdefault((r["element_id"], r["fact_id"]), []).append(r)
    for key, entries in history.items():
        entries.sort(key=lambda r: r["version"])
        nodes = []
        for r in entries:
            if not nodes or nodes[-1][:-1] != content(r):
                nodes.append(content(r) + (len(nodes),))
            segment[(r["element_id"], r["fact_id"], r["version"])] = len(nodes) - 1
        chain[key] = nodes

    def node(row):
        """What a row IS, apart from its version and notes: the fact, its identity, its numeric content and its stretch of history.
        A resolution about any row of a node is about the node."""
        return content(row) + (segment[(row["element_id"], row["fact_id"], row["version"])],)

    def fact_node(f):
        idx = segment.get((f.eid, f.id, f.version))
        if idx is None:                                   # an unregistered version: the last stretch when it continues it, else new
            nodes = chain.get((f.eid, f.id), [])
            idx = nodes[-1][-1] if nodes and nodes[-1][:-1] == fact_content(f) else -1
        return fact_content(f) + (idx,)
    live = {fact_node(f) for f in facts}

    def successor(n):
        nodes = chain.get((n[0], n[1]), [])
        return nodes[n[-1] + 1] if 0 <= n[-1] < len(nodes) - 1 and nodes[n[-1]] == n else None
    # ---- resolutions: structure first, then the whole set, then application. A resolution is about the NODE of its target row.
    groups = {}
    for x in resolutions:
        t = _ref(x["target"])
        groups.setdefault(node(by_ref[t]) if t in by_ref else ("?",) + t, []).append(x)
    bad = set()
    for n, group in groups.items():
        if len(group) > 1:                                   # the resolution ids are unique (checked with the input)
            for x in group:
                out.append(_r("evidence_resolution_invalid", x["resolution_id"], f"{len(group)} resolutions of {n[0]}/{n[1]}: none is applied",
                              resolution=x["resolution_id"], fact=[n[0], n[1]]))
                bad.add(x["resolution_id"])
    for x in resolutions:
        rid, t, c = x["resolution_id"], _ref(x["target"]), x["corrected_to"]
        problem = None
        if t not in by_ref:
            problem = "the target is not a row of the trusted register"
        elif x["at"] > now:
            problem = "recorded after the evaluation time"
        elif x["kind"] == "retired" and c is not None:
            problem = "a retirement has no correction target"
        elif x["kind"] != "retired":
            tn = node(by_ref[t])
            if c is None:
                problem = "a correction needs its target"
            elif _ref(c) == t:
                problem = "a resolution points at itself"
            elif _ref(c) not in by_ref:
                problem = "the correction target is not a row of the trusted register"
            else:
                cn, nxt = node(by_ref[_ref(c)]), successor(tn)
                if cn == tn:
                    problem = "a correction names the same fact content it corrects"
                elif nxt is not None and cn != nxt:
                    problem = "the fact continues with a changed content: a correction names that next content, and every change has its own record"
                elif nxt is None and (cn[0], cn[1]) == (tn[0], tn[1]):
                    problem = "the fact does not continue, and the correction names an earlier content of the same fact"
                # A-116: a correction to another fact need not name its CURRENT version: the path is followed through the later
                # corrections and judged by its terminal (active, retired, unresolved), below
                elif nxt is None and cn[2] != tn[2]:
                    problem = ("the correction target is another observation or measure (identity differs): a replacement by another "
                               "observation does not remove the original one")
        if problem:
            out.append(_r("evidence_resolution_invalid", rid, problem, resolution=rid, fact=[t[0], t[1], t[2]]))
            bad.add(rid)
    valid = {n: g[0] for n, g in groups.items() if g[0]["resolution_id"] not in bad and n[0] != "?"}      # a repeated target is in `bad` entirely
    changed = True
    while changed:                                            # every member of a cycle is invalid, whichever comes first: remove until stable
        changed = False
        for n, x in sorted(valid.items()):
            if x["kind"] == "retired":
                continue
            cur, trail = node(by_ref[_ref(x["corrected_to"])]), {n}
            while cur in valid and valid[cur]["kind"] != "retired" and cur not in trail:
                trail.add(cur)
                cur = node(by_ref[_ref(valid[cur]["corrected_to"])])
            if cur in trail:
                for member in sorted(trail):
                    out.append(_r("evidence_resolution_invalid", valid[member]["resolution_id"], "the corrections form a cycle",
                                  resolution=valid[member]["resolution_id"]))
                    del valid[member]
                changed = True
                break
    # ---- the terminal of every valid path (A-97): active (a live fact that is not retired), retired, unresolved (a content that is
    # neither live nor resolved: changed or gone without a record). Invalid paths were removed above. Only an active terminal resolves
    # what the path corrects; otherwise the old record is NOT revived as true (it stays out of A), and the effect of the correction is
    # reported as unresolved (hold). The explicit retirement of the old record itself is a different operation (kind retired).
    # A-124: a correction to ANOTHER fact stands in for the record it corrects (a proxy): the path may change the identity inside the other
    # fact by its own recorded corrections, but the terminal it reaches must still be the corrected record's observation (the identity
    # digest: measure, conditions, observation record). Otherwise the corrected record is replaced by another observation: the
    # correction is not applied (invalid), the original record stays. Decided for every path on the same set first (order free).
    replaced = []
    for n, x in sorted(valid.items()):
        if x["kind"] == "retired":
            continue
        cur, trail = node(by_ref[_ref(x["corrected_to"])]), [n]
        while cur in valid and valid[cur]["kind"] != "retired" and cur not in trail:
            trail.append(cur)
            cur = node(by_ref[_ref(valid[cur]["corrected_to"])])
        crossed = any(m[:2] != n[:2] for m in trail[1:] + [cur])
        if crossed and cur[2] != n[2] and cur not in trail:
            replaced.append((n, x))
    for n, x in replaced:
        out.append(_r("evidence_resolution_invalid", x["resolution_id"], "the correction path reaches another observation or measure: a "
                      "replacement by another observation does not remove the original one", resolution=x["resolution_id"]))
        del valid[n]
    terminal = {}
    for n, x in sorted(valid.items()):
        if x["kind"] == "retired":
            terminal[n] = "retired"
            continue
        cur, trail = node(by_ref[_ref(x["corrected_to"])]), {n}
        while cur in valid and valid[cur]["kind"] != "retired" and cur not in trail:
            trail.add(cur)
            cur = node(by_ref[_ref(valid[cur]["corrected_to"])])
        terminal[n] = "retired" if cur in valid else "active" if cur in live else "unresolved"
        if terminal[n] != "active":
            out.append(_r("evidence_correction_unresolved", x["resolution_id"],
                          f"the correction path ends in a {terminal[n]} fact: what it corrects is not resolved (the old record is not revived)",
                          resolution=x["resolution_id"], terminal=terminal[n]))
    # ---- history: a change of identity or of the numeric content, or a disappearance, must be recorded
    for key, entries in sorted(history.items()):
        now_fact = current.get(key)
        for i, r in enumerate(entries):
            nxt = entries[i + 1] if i + 1 < len(entries) else None
            if nxt is not None:
                differs = node(r) != node(nxt)
            elif now_fact is None:
                differs = True
            elif now_fact.version != r["version"]:
                differs = node(r) != fact_node(now_fact)
            else:
                differs = False
            if differs and node(r) not in valid:
                out.append(_r("evidence_change_unrecorded", key[0],
                              f"{key[1]} version {r['version']} was registered and its identity or numeric content changed (or it is gone) "
                              "without a recorded resolution", fact=[key[0], key[1], r["version"]]))
        # A-155: every retired node of the history is judged on its own: the fact being used again with another content (or after a return
        # X, Y, X) is a reuse of a retired ID whether or not the CURRENT node has a record of its own (a second retirement does not excuse it)
        # A-160: judged from the ORDER of the history nodes, whether or not the fact is a current fact (a fact deleted in a later version, or
        # its element, leaves the retirement records and the register behind: the earlier reuse stays). A node followed by a later node of
        # another content (the registered nodes, then the current fact when it is not the last registered node) is a reuse after retirement;
        # consecutive versions of one content and a note-only edit are one node and are not.
        seq = list(chain.get(key, []))
        if now_fact is not None and fact_node(now_fact) not in seq:
            seq.append(fact_node(now_fact))
        reused = [i for i, n in enumerate(seq[:-1]) if n in valid and valid[n]["kind"] == "retired"]
        if reused:
            out.append(_r("evidence_resolution_invalid", key[0], f"the retired fact {key[1]} is used again in a later version", fact=[key[0], key[1]]))
    retired = {(f.eid, f.id) for f in facts if fact_node(f) in valid and valid[fact_node(f)]["kind"] in ("retired", "corrected")}
    excluded = set(retired)
    # ---- A-146: a retirement removes a record from the evidence only when the removal cannot change what the other records say. Guaranteed
    # scope (SPEC 13.14): a retired record leaves the relevant set A when (a) it is the SAME observation (run identity proven) as a record that
    # stays live (not itself retired or corrected, so cycles and retirements of both records confirm nothing) with the same core key and measure,
    # so the number of runs, their order and the competition are those of the live record, and its value and counts are compatible with that
    # record (classify is SAME or COMPATIBLE: a value that cannot be the live record's value is a contradiction to report); or (b) it is a literature record (S) retired
    # as withdrawn_by_source. Any other retirement (another run, an observation of unknown identity, a self-experiment withdrawn "by the
    # source", no live record) is a declaration the evaluator cannot verify: the record stays in A and competes as before, so the selection
    # count, the ranking and the competition are never changed by it. A duplicate registration of a record that is proven distinct from
    # every live record of its measure is reported (evidence_resolution_invalid). The recorder, and an independent approval, never decide this.
    def _shape(fe):
        iv = fe.interval
        return (iv.lo, iv.lo_in, iv.hi, iv.hi_in, fe.den, fe.ks, fe.ratio_n, fe.values)
    def withdrawn(g):
        return g.kind == "S" and (g.eid, g.id) in retired and valid[fact_node(g)]["kind"] == "retired" and valid[fact_node(g)].get("reason") == "withdrawn_by_source"

    def replaced_by_correction(g):
        n = fact_node(g)
        return (g.eid, g.id) in retired and n in valid and valid[n]["kind"] == "corrected" and terminal.get(n) == "active"
    deferred = []
    for f in sorted(facts, key=lambda g: (g.eid, g.id)):
        if (f.eid, f.id) not in retired or valid[fact_node(f)]["kind"] != "retired":
            continue
        reason = valid[fact_node(f)].get("reason")
        peers = [g for g in facts if g is not f and (g.eid, g.id) not in retired and g.family == f.family and list(g.core) == list(f.core)
                 and g.measure == f.measure]
        relations = [factlib.observation_relation(f, g) for g in peers]
        # A-146 (second ruling): the SAME observation is not enough, the retired record must also be COMPATIBLE with it (one observation
        # whose values, counts and conditions can be one record); a same-observation record with an incompatible value is a contradiction
        # the retirement would hide, so it stays in A and is reported (numeric_fact_contradiction), whatever the reason.
        compatible = any(r == "same" and factlib.classify(f, g)[0] in ("SAME", "COMPATIBLE") for r, g in zip(relations, peers))
        if compatible:
            # A-151, A-152: one live record that fits is not enough. The live records of the observation together with the retired record
            # must still have a value (else the retirement hides a contradiction: numeric_fact_contradiction), and the retired record must not
            # narrow what the live records allow (a proven value constraint is not lost by the removal of a duplicate: a record that narrows
            # stays in A, so the competition with another run is judged as before). The count and run duplicate leaves; the constraint stays.
            # A mistaken value is not removed here: that is a recorded correction (kind corrected), another path.
            live = [g for r, g in zip(relations, peers) if r == "same"]
            with_live, whole = factlib.feasible(live), factlib.feasible(live + [f])
            if whole.empty or (not with_live.empty and _shape(whole) != _shape(with_live)):
                compatible = False
            # A-157: the retirement candidates of one observation are judged TOGETHER with the live records (not each alone: two records
            # that fit the live one separately can contradict each other, e.g. two n_eval).
            # A-173: a literature record withdrawn by its source (formally, S only) is no candidate: it says nothing about the observation any more
            # (A-166 `constraining`), so it can neither contradict nor narrow the retirement of another record. An ordinary retirement stays one.
            mates = [g for g in facts if g is not f and (g.eid, g.id) in retired and valid[fact_node(g)]["kind"] == "retired"
                     and not withdrawn(g)
                     and g.family == f.family and list(g.core) == list(f.core) and g.measure == f.measure
                     and factlib.observation_relation(f, g) == "same"]
            joint = factlib.feasible(live + [f] + mates) if mates else whole
            if compatible and mates:
                # Every constraint of a record only narrows the same hull, so a joint narrowing without a single narrowing candidate cannot
                # happen: what is left to find jointly is a contradiction (empty).
                if joint.empty:
                    compatible = False
            # A-158: a retired record of unknown rounding (nearest_unspecified) can be what puts every possible value on an end of its rounding
            # interval (the live records alone have no such end): the retirement as a duplicate would then erase the rounding boundary check
            # (numeric_rounding_boundary). Only that case is held: a rule that is known (both ends valid), an interior value, or a boundary the
            # live records already have, is not changed.
            if compatible and not with_live.empty and not with_live.boundary and (whole.boundary or joint.boundary):
                compatible = False
            # A-162: the rounding boundary can be found only AFTER the recomputation of the aggregate from the registered runs (the mean or
            # median lies on an end of the rounding interval of the retired record, whose value constraint alone has no such end). The
            # retirement of a record of unknown rounding must not drop that: it is judged with the recomputed value of the whole observation
            # (live records, the retired one and its mates) against the recomputed value of the live records alone.
            # A-165: the pool of constituent runs is not known yet: a retired run that is not itself a confirmed duplicate stays in A and is a
            # constituent like a live one. The check is deferred until every other retirement is settled (below the loop).
            # A-169: only an aggregate (mean, median, min, max of registered runs) can have a boundary the recomputation finds; for any other
            # record the check above (A-158) is the only judge of the boundary, so it is not covered by this one.
            if compatible and not with_live.empty and not joint.empty and f.kind == "E" and f.d["aggregation"] in ("mean", "median", "min", "max"):
                deferred.append((f, live, mates, with_live, joint))
            # A-157: the evaluated items are kept for the comparison with the other runs of the measure (sample_size_differs): a retired record
            # whose n_eval the live records of the observation do not carry must not hide a difference to another observation's n_eval.
            # A-161: the other observations are ALL the records of the measure that are not this observation, retired or not (a retired record
            # of another observation may stay in A, or leave only as a duplicate of a record that does not carry its count), each judged with
            # its own count (a record of an observation that is proven the same keeps its own too). So the retirements of several
            # observations cannot together drop the counts that each of them alone would have kept in the comparison. The result never
            # depends on the order of the retirements, of the registration, or on the IDs.
            if compatible and not with_live.empty and with_live.items is None and joint.items is not None:
                pool = [g for g in facts if g is not f and g.family == f.family and list(g.core) == list(f.core) and g.measure == f.measure]
                # A-173: what a formal correction replaced (its path ends in an active record) and a literature record withdrawn by its source
                # are no other observation: the corrected record stands in the comparison with its own count, a retirement stays what it was.
                others = [g for g in pool if factlib.observation_relation(f, g) != "same" and not withdrawn(g) and not replaced_by_correction(g)]
                if any(g.d["n_eval"] is not None and g.d["n_eval"] != joint.items for g in others):
                    compatible = False
        if compatible or (f.kind == "S" and reason == "withdrawn_by_source"):
            continue
        excluded.discard((f.eid, f.id))
        if reason == "duplicate_registration" and relations and all(r == "distinct" for r in relations):
            out.append(_r("evidence_resolution_invalid", valid[fact_node(f)]["resolution_id"],
                          f"{f.eid}/{f.id} is retired as a duplicate registration but is another observation than every live record of its measure",
                          resolution=valid[fact_node(f)]["resolution_id"], fact=[f.eid, f.id, f.version]))
    # A-165: the retirements of the aggregate observation are judged against the runs that stay in A once the constraints of the configuration
    # runs are settled (a retired run that stays in A is still a constituent, like a live one). Only single runs are constituents (members_of)
    # and the check can only change an observation whose value is an aggregate (aggregate_feasible is the identity for a single run, which the
    # A-158 check above already judged), so a candidate that returns to A never changes the pool of another: one pass over a fixed pool gives
    # a result that depends on neither the order of the retirements, the registration, nor the recorder.
    if deferred:
        pool_now = [g for g in facts if (g.eid, g.id) not in excluded]
        ids = {(g.eid, g.id) for g in pool_now}
        back = []
        for f, live, mates, with_live, joint in deferred:
            pool_all = pool_now + [g for g in [f] + mates if (g.eid, g.id) not in ids]
            if aggregate_feasible(joint, live + [f] + mates, pool_all).boundary and not aggregate_feasible(with_live, live, pool_now).boundary:
                back.append(f)
        for f in back:
            excluded.discard((f.eid, f.id))
    # ---- A-150: a retirement of a record that is no longer in the current facts (removed from its element, or the element is gone) is not
    # looked at by the loop above, and the record leaves A with it. The register keeps only digests: the value and the observation cannot be
    # read back from them. The record is accepted as gone only when the digests prove a true duplicate of a live record (same identity digest,
    # same value digest, same core key) or it is a literature element withdrawn by its source. Otherwise what it did to the number of runs, the
    # selection and the competition cannot be resolved: it is reported for every claim of its core key (`unverified`), held, never taken as
    # distinct and never as a duplicate.
    unverified = []
    live_digests = {(json.dumps(core_dict(f.core), sort_keys=True), f.identity_digest(), f.value_digest()) for f in facts if (f.eid, f.id) not in retired}
    present = {(f.eid, f.id) for f in facts}
    current_nodes = {fact_node(f) for f in facts}
    shielded = {(f.eid, f.id) for f in facts if fact_node(f) in valid and valid[fact_node(f)]["kind"] == "retired"}
    for n, x in sorted(valid.items()):
        # A-155: a retired node that is not the node of a current fact is a past record, even when the same ID is a current fact with another
        # content that is retired too (a reused ID, whose present record's own retirement must not excuse the earlier one): it is looked at like
        # a removed record. (A reused ID whose present record is live stays as before: reported as a reuse, `evidence_resolution_invalid`.)
        if x["kind"] != "retired" or n in current_nodes or ((n[0], n[1]) in present and (n[0], n[1]) not in shielded):
            continue
        if (n[4], n[2], n[3]) in live_digests:
            continue
        # A-156: the register keeps the kind of an old record only inside its identity digest, which cannot be read back, and the current element
        # kind says nothing about the vanished record (the element may have been another kind when it was registered). A record that is gone is
        # therefore never accepted as a withdrawn literature record: only a proven duplicate (above) leaves, anything else is held.
        unverified.append(dict(eid=n[0], fid=n[1], core=json.loads(n[4]), reason=x.get("reason"), resolution=x["resolution_id"]))
    # A-166: the records whose retirement does not lift what they say about their observation: a retired record keeps its value and count
    # constraints on its observation, whether it left A or stays in A for the competition. Not constraining: a literature record withdrawn by
    # its source (withdrawn_by_source), a formally corrected record (a correction replaces the value). (A retired record that contradicts the
    # live records of its own observation is reported by the registry, numeric_fact_contradiction, and is left out by check_literature, A-153.) `retired` (who may be a cited primary) and `constraining` (who still
    # constrains the numbers of one observation) are different questions.
    constraining = {(f.eid, f.id) for f in facts if (f.eid, f.id) in retired and valid[fact_node(f)]["kind"] == "retired"
                    and not (f.kind == "S" and valid[fact_node(f)].get("reason") == "withdrawn_by_source")}
    return out, excluded, retired, unverified, constraining


def _equal(a, b, values=None):
    """Can the two facts have the same true value (A-121, A-132)? True, False, or None: not decided (held by the caller, never taken as
    'different' or as 'the same' on its own). Each fact stands for its WHOLE observation (the Feasible of every record proven the same,
    `values`), and the values are compared with every constraint the observations kept (facts.can_be_equal)."""
    fa = (values.get(id(a)) if values else None) or factlib.feasible([a])
    fb = (values.get(id(b)) if values else None) or factlib.feasible([b])
    if fa.empty or fb.empty:                    # a contradictory observation (reported elsewhere): compare the records themselves
        return factlib.overlap(a, b)
    return factlib.can_be_equal(fa, fb)


def _differs(a, b, values=None):
    """The true values cannot be shown to be one value: they differ, or it is not decided (a hold, never a pass)."""
    return _equal(a, b, values) is not True


def jointly_differ(bound, others, values=None):
    """A-140: can the bound observation and ALL the other observations (every one a distinct run of the same measure) NOT be shown to share one
    true value? Pairs with the bound record are not enough: each other value can meet the bound one while no value is common to all of them
    (50 % rounded with 49.9 % and 50.1 % exact). True when the common value is proven impossible or not decided (a hold, never a pass), False
    when it is proven possible. The cost follows the number of observations, never the number of their possible values (facts.can_all_equal)."""
    fes = [(values.get(id(g)) if values else None) or factlib.feasible([g]) for g in [bound] + list(others)]
    return factlib.can_all_equal(fes) is not True


def joint_with(bound, others, g, values=None):
    """A-145: the observations that a selection requires to agree (the bound one and the others that must share its value), taken ALL together,
    can have one common true value (proven), but not together with the record `g` of another condition. A coarse bound value (50 % rounded)
    meets both 49.9 % and 50.1 % exact, so no pair with the bound record shows it; the set does. True only for that proven difference."""
    fe = lambda x: (values.get(id(x)) if values else None) or factlib.feasible([x])
    fes = [fe(x) for x in [bound] + list(others)]
    return factlib.can_all_equal(fes) is True and factlib.can_all_equal(fes + [fe(g)]) is not True


def joint_with_set(bound, others, cross, values=None):
    """A-172: the observations that a selection requires to agree (the bound one and the others that must share its value) CAN have one common true
    value (proven), but not together with ALL the observations of other conditions the sentence does not show (`cross`, each a distinct observation,
    whatever the pair with the bound record or with each other allows). Three records of 50 % over 202, 206 and 10403 items meet pair by pair, no
    value is common to the three. True only for that proven difference or an undecided one (a hold, never a pass). Arithmetic only (facts.can_all_equal)."""
    fe = lambda x: (values.get(id(x)) if values else None) or factlib.feasible([x])
    base = [fe(x) for x in [bound] + list(others)]
    return bool(cross) and factlib.can_all_equal(base) is True and factlib.can_all_equal(base + [fe(g) for g in cross]) is not True


def conflict_edges(a, values=None):
    """A-142: id(x) -> {id(y)} for the pairs of facts of one measure that are KNOWN distinct observations whose true values cannot be shown to be
    one value. A relation among records that are not the bound one: it does not depend on which record a claim binds. Computed once per set A."""
    groups, edges = {}, {}
    for f in a:
        groups.setdefault((f.family, f.measure), []).append(f)
    for group in groups.values():
        for i, x in enumerate(group):
            for y in group[i + 1:]:
                if factlib.observation_relation(x, y) == "distinct" and _differs(x, y, values):
                    edges.setdefault(id(x), set()).add(id(y))
                    edges.setdefault(id(y), set()).add(id(x))
    return edges


def entangled(bound, unknown_others, edges, skip=()):
    """A-142: records of unknown identity to the bound one (so they never join it and never count as another observation) that stand in a
    KNOWN conflict with another record of the measure: two distinct observations that cannot share a value cannot both be the reported one.
    The unknown identity neither merges them nor hides their conflict. `skip` are the records a selection discloses (the runs of a group)."""
    skipped = set(skip)
    return [g for g in unknown_others if id(g) not in skipped and any(y != id(bound) and y not in skipped for y in edges.get(id(g), ()))]


def observation_values(a):
    """id(fact) -> the Feasible of the fact's observation (its `same` class among the facts of A with the same measure), A-121: every
    judgement about a true value uses this, whichever record of the observation is bound. An aggregate whose constituent runs are all
    registered also keeps what they give (A-135: aggregate_feasible), so later checks compare the value it can have, not only the
    printed one."""
    out, groups = {}, {}
    for f in a:
        groups.setdefault((f.family, f.measure), []).append(f)
    for group in groups.values():
        for cls in observation_classes(group):
            fe = aggregate_feasible(factlib.feasible(cls), cls, a)
            for f in cls:
                out[id(f)] = fe
    return out


def aggregate_state(fe, cls, pool):
    """A-134, A-135, A-143, A-144: what the constituent runs of an aggregate observation (mean, median, max or min of registered runs) say about
    its reported value. ('narrowed', Feasible): the value it can have, narrowed to what the runs allow; ('impossible', None): the constituent
    runs are all registered (exactly the k distinct runs of the group, run_count ok), their values are determined and NO value of them gives
    the reported one (arithmetic, proven); ('none', fe): nothing is decided here (not an aggregate, constituents missing or not exactly
    determined, an aggregate that is not computed: undecided is neither empty nor narrowed nor a contradiction)."""
    rep = cls[0]
    if fe.empty or rep.kind != "E" or rep.d["aggregation"] not in ("mean", "median", "max", "min") or rep.group_id is None or rep.k is None:
        return "none", fe
    classes = observation_classes(members_of(rep, pool))
    if not classes or run_count(classes, rep.k)[0] != "ok":
        return "none", fe
    runs = [factlib.feasible(c) for c in classes]
    if rep.d["aggregation"] in ("max", "min"):
        # A-144: the exact extreme of runs that are all single numbers; a run that is not one number leaves the extreme undecided (not computed)
        if any(r.empty or r.point is None for r in runs):
            return "none", fe
        stat = (max if rep.d["aggregation"] == "max" else min)(r.point for r in runs)
        if not fe.interval.contains(stat):
            return "impossible", None
        return "narrowed", factlib.Feasible(interval=fe.interval, items=fe.items, records=cls, given_values=[stat])
    lat = mean_lattice(rep.d["aggregation"], runs)
    if lat is not None:
        # A-138, A-139: a mean of k runs over one n is S/(k*n) for every whole S in lo_sum..hi_sum; kept as that lattice, intersected with
        # the reported constraint, whatever the number of candidates (never an enumeration, never dropped for want of a short list).
        total, lo_sum, hi_sum = lat
        kr = factlib._k_range(fe.interval, total)
        if kr is None or kr[1] < lo_sum or kr[0] > hi_sum:
            return "impossible", None
        ks = (max(lo_sum, kr[0]), min(hi_sum, kr[1]))
        hull = nm.Interval(Fraction(ks[0], total), True, Fraction(ks[1], total), True)
        return "narrowed", factlib.Feasible(interval=hull, den=total, ks=ks, items=fe.items, records=cls)
    verdict, vals = recompute(rep.d["aggregation"], runs, fe.interval)
    vals = [v for v in (vals or ()) if fe.interval.contains(v)]
    if verdict == "impossible" or not vals:
        return ("impossible", None) if verdict == "impossible" else ("none", fe)
    return "narrowed", factlib.Feasible(interval=fe.interval, items=fe.items, records=cls, given_values=vals)


def aggregate_feasible(fe, cls, pool):
    """The Feasible of an observation that is a mean, median, maximum or minimum of registered runs, narrowed to the values the constituent
    runs allow (aggregate_state); `fe` itself when nothing is decided or the runs cannot give the value (that is reported by
    related_aggregates, never by silence: an empty intersection is not dropped)."""
    state, out = aggregate_state(fe, cls, pool)
    return out if state == "narrowed" else fe


def related_aggregates(a):
    """A-143, A-170: the aggregate observations of the relevant set A, bound or not, that the registered constituent runs judge:
    ([(class, aggregation)] whose runs PROVE that the reported value cannot be the statistic, [(class, aggregation)] whose recomputed
    statistic is CONFIRMED but lies on an end of a rounding interval of a record with an unknown rounding implementation). Computed once
    per core key (the caller caches it). Only a proof counts: constituents missing or not exactly determined, and aggregates that are not
    recomputed, are neither contradictions nor boundaries. Which record is bound does not matter."""
    out, boundary, groups = [], [], {}
    for f in a:
        if f.kind == "E" and f.d["aggregation"] in ("mean", "median", "max", "min"):
            groups.setdefault((f.family, f.measure), []).append(f)
    for _key, group in sorted(groups.items(), key=lambda kv: repr(kv[0])):
        for cls in observation_classes(group):
            if aggregate_state(factlib.feasible(cls), cls, a)[0] == "impossible":
                out.append((cls, cls[0].d["aggregation"]))
            elif aggregate_boundary(cls, a):
                boundary.append((cls, cls[0].d["aggregation"]))
    return out, boundary


def aggregate_boundary(cls, pool):
    """A-170: the recomputed mean, median, maximum or minimum of the registered constituent runs of the aggregate observation `cls` is
    determined, the reported value allows it, and it is on an end of the rounding interval of a record of `cls` whose rounding
    implementation is not known (factlib.boundary_only, A-114): the computation path must be confirmed, as for a bound aggregate."""
    fe = factlib.feasible(cls)
    rep = cls[0]
    if fe.empty or rep.kind != "E" or rep.d["aggregation"] not in ("mean", "median", "max", "min") or rep.group_id is None or rep.k is None:
        return False
    classes = observation_classes(members_of(rep, pool))
    if not classes or run_count(classes, rep.k)[0] != "ok":
        return False
    runs = [factlib.feasible(c) for c in classes]
    if rep.d["aggregation"] in ("max", "min"):
        if any(r.empty or r.point is None for r in runs):
            return False
        stat = (max if rep.d["aggregation"] == "max" else min)(r.point for r in runs)
        return fe.interval.contains(stat) and factlib.boundary_only((stat,), cls)
    verdict, values = recompute(rep.d["aggregation"], runs, fe.interval)
    return verdict == "confirmed" and factlib.boundary_only(values, cls)


def mean_lattice(aggregation, runs):
    """(k*n, lo_sum, hi_sum) for a mean of runs that are all lattices over ONE number of items n (the sum of their lowest and highest whole
    successes), else None. Not for single numbers (exact values), different n, a median or a run without a lattice (P1b-2)."""
    if aggregation != "mean" or not runs or any(r.empty or not r.lattice for r in runs) or len({r.den for r in runs}) != 1:
        return None
    return len(runs) * runs[0].den, sum(r.ks[0] for r in runs), sum(r.ks[1] for r in runs)


def components(members, relations, relation=None):
    """Groups of facts joined by the given relations (union-find, so that the groups do not depend on the order). Only `same` is used
    for counting (observation_classes): it is an equivalence. `unknown` is neither transitive nor evidence and never joins."""
    relation = relation or factlib.observation_relation
    parent = list(range(len(members)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if relation(members[i], members[j]) in relations:
                parent[find(i)] = find(j)
    groups = {}
    for i, m in enumerate(members):
        groups.setdefault(find(i), []).append(m)
    return sorted(groups.values(), key=lambda g: min((x.eid, x.id) for x in g))


def observation_classes(members, relation=None):
    """The classes of records PROVEN to be one observation (relation `same`), closed transitively. A run gives one observation per
    measure; the members of one group all have one measure, so within a group a class is one run (A-94)."""
    return components(members, ("same",), relation)


def component_interval(cls):
    """What the true value of one counted run can be: every record of the class is PROVEN to be one observation, so all their
    constraints hold at once (factlib.feasible, A-101): the exact hull of the possible values, with the whole successes of the number of
    items the class agrees on. Records of unknown identity are never in one class, so no hull of unknown records justifies a value.
    Returns (Interval, point or None). An empty class (a contradiction, reported by core_findings) of one record falls back to that record; of several records it has no
    value that can stand for the run: (None, None). A-148: no record of it (the first, the lowest id) is taken as a proxy, which would make the result depend on the order of
    the facts; the caller does not rank that run and says so."""
    fe = factlib.feasible(cls)
    if fe.empty:
        return (cls[0].interval(), None) if len(cls) == 1 else (None, None)       # one record that is inconsistent alone: it is its own proxy
    return fe.interval, fe.point


def identity_contradictions(classes, relation=None):
    """Pairs that the `same` closure puts into one observation although they are known distinct: a structural contradiction of the
    identity records (blocked). With the current identity rule `same` is equality of the whole observation record and `distinct` needs
    two different run ids, so it cannot happen through evaluate; the check is kept for any relation (tests use injected ones)."""
    relation = relation or factlib.observation_relation
    out = []
    for c in classes:
        for i, x in enumerate(c):
            for y in c[i + 1:]:
                if relation(x, y) == "distinct":
                    out.append(sorted([[x.eid, x.id, x.version], [y.eid, y.id, y.version]]))
    return sorted(out)


def _max_matching(edges):
    """The size of a maximum matching of a bipartite graph given as (left, right) edges (augmenting paths; independent of the order)."""
    adj = {}
    for left, right in edges:
        adj.setdefault(left, set()).add(right)
    owner = {}

    def augment(left, seen):
        for right in sorted(adj[left], key=repr):
            if right in seen:
                continue
            seen.add(right)
            if right not in owner or augment(owner[right], seen):
                owner[right] = left
                return True
        return False
    return sum(1 for left in sorted(adj, key=repr) if augment(left, set()))


def _max_clique(n, adjacent):
    """The exact size of a largest set of pairwise adjacent vertices (Bron-Kerbosch with a pivot) for small n only."""
    best = 0

    def expand(r, p, x):
        nonlocal best
        if not p and not x:
            best = max(best, r)
            return
        if r + len(p) <= best:
            return
        pivot = max(p | x, key=lambda u: len(p & adjacent[u]))
        for v in sorted(p - adjacent[pivot]):
            expand(r + 1, p & adjacent[v], x & adjacent[v])
            p = p - {v}
            x = x | {v}
    expand(0, set(range(n)), set())
    return best


GENERAL_CLIQUE_LIMIT = 24


def distinct_lower_bound(classes, relation=None):
    """L: the largest number of classes that are pairwise KNOWN distinct; at least that many runs exist. Exact (not a heuristic):
    * own experiments under the current identity rule (A-141): classes of different protocols are distinct; of one protocol they are
      distinct exactly when their run ids differ and both seeds are known and differ. L is the sum over the protocols of the following. A pairwise distinct set is therefore a set of classes with known seeds and pairwise different run
      ids and seeds: a matching of the bipartite graph run id x seed whose edges are the classes. L is the size of a maximum matching.
    * literature: distinct exactly when the study ids differ, so L is the number of different study ids.
    * any other relation (tests): an exact clique search up to GENERAL_CLIQUE_LIMIT classes, else the largest of the greedy cliques from
      every start (still a valid lower bound, documented as not exact).
    Adding a fact never lowers L (a set that was pairwise distinct stays so), so a proven excess is never lost by adding records."""
    reps = [c[0] for c in classes]
    if relation is None and reps and all(r.kind == "E" for r in reps):
        # A-141: classes of another protocol are all distinct from each other, so the clique of the whole set is the union of one clique
        # per protocol and L is the SUM of the per-protocol bounds (exact, no clique search, whatever the number of classes). Inside one
        # protocol a class of unknown seed is distinct from nothing, but it is a run: a non-empty set has at least one run (A-117)
        by_protocol = {}
        for c in classes:
            by_protocol.setdefault(c[0].d["run"]["protocol_id"], []).append(c[0])
        return sum(max(1, _max_matching([(r.d["run"]["run_id"], r.d["run"]["seed"]) for r in rs if r.d["run"]["seed"] is not None]))
                   for rs in by_protocol.values())
    if relation is None and reps and all(r.kind == "S" for r in reps):
        return len({r.d["source"]["study_id"] for r in reps})
    rel = relation or factlib.observation_relation
    n = len(reps)
    adjacent = {i: {j for j in range(n) if j != i and rel(reps[i], reps[j]) == "distinct"} for i in range(n)}
    if n <= GENERAL_CLIQUE_LIMIT:
        return _max_clique(n, adjacent)
    best = 0
    for start in range(n):
        chosen = [start]
        for j in range(n):
            if j != start and all(j in adjacent[i] for i in chosen):
                chosen.append(j)
        best = max(best, len(chosen))
    return best


def run_count(classes, k, relation=None):
    """What can be said about the NUMBER of runs of one group from its `same` classes (A-94): ('contradiction', pairs), ('excess', L),
    ('fewer', U), ('ok', k) or ('ambiguous', (L, U)). L = distinct_lower_bound, U = the number of classes (an upper bound of the runs
    REGISTERED in the group). The evaluator never knows that the registered runs are all runs (exhaustiveness is not established by any
    input field), so U < k is held (draft_only), not refused. L > k is refused. L = U = k satisfies the count; everything else is held."""
    pairs = identity_contradictions(classes, relation)
    if pairs:
        return "contradiction", pairs
    lower, upper = distinct_lower_bound(classes, relation), len(classes)
    if lower > k:
        return "excess", lower
    if upper < k:
        return "fewer", upper
    return ("ok", k) if lower == upper == k else ("ambiguous", (lower, upper))


def core_findings(a):
    """(contradictions, candidates, notes) inside one relevant set A, computed once per core key: pairs of facts with the same
    measure, grouped so that facts of different measures are never compared. Each is (text, refs)."""
    contradictions, candidates, notes = [], [], []
    by_measure = {}
    for f in a:
        by_measure.setdefault((f.family, f.measure), []).append(f)
    values = observation_values(a) if any(len(g) > 1 for g in by_measure.values()) else {}
    for _key, group in sorted(by_measure.items(), key=lambda kv: repr(kv[0])):
        for i, f in enumerate(group):
            for g in group[i + 1:]:
                label, why = factlib.classify(f, g)
                pair = sorted([f, g], key=lambda x: (x.eid, x.id))
                names = f"{pair[0].eid}/{pair[0].id} and {pair[1].eid}/{pair[1].id}"
                refs = dict(facts=[[x.eid, x.id, x.version] for x in pair])
                if label == "CONFLICT":
                    contradictions.append((f"{names}: {why}", refs))
                elif label == "UNKNOWN":
                    if not factlib.same_value(f, g):
                        candidates.append((f"{names}: values differ and it is not known whether they are one observation", refs))
                    elif _equal(f, g, values) is not True:
                        # A-133: the same printed value is no evidence of one observation: each observation keeps what it can be, and when
                        # those cannot be one value (or it is not decided) the records are competing candidates. Nothing is merged.
                        candidates.append((f"{names}: the values print alike but the observations cannot be shown to have one true value, "
                                           "and it is not known whether they are one observation", refs))
                    else:
                        notes.append(f"same_value_identity_unconfirmed: {pair[0].eid}/{pair[0].id} {pair[1].eid}/{pair[1].id}")
    # ---- A-101, A-102: every class of records PROVEN to be one observation must be satisfiable as a whole, not only pair by pair
    boundary = []
    for _key, group in sorted(by_measure.items(), key=lambda kv: repr(kv[0])):
        for cls in observation_classes(group):
            fe = factlib.feasible(cls)
            names = ", ".join(f"{x.eid}/{x.id}" for x in sorted(cls, key=lambda x: (x.eid, x.id)))
            refs = dict(facts=sorted([x.eid, x.id, x.version] for x in cls))
            if fe.empty and len(cls) > 1:
                contradictions.append((f"{names}: {fe.why}", refs))
            elif not fe.empty and fe.boundary:
                boundary.append((f"{names}: the value is possible only on an end of a rounding interval whose implementation is not known "
                                 "(nearest_unspecified): the computation path must be confirmed", refs))
    key = lambda item: item[0]
    return sorted(contradictions, key=key), sorted(candidates, key=key), sorted(notes), sorted(boundary, key=key)


MAX_DETAILS = 20


def _capped(code, cid, items):
    """At most MAX_DETAILS diagnostics per code and claim, then one line that counts the rest: with n facts of one observation the
    pairs grow with n squared and so would the report. The code, and so the state, never depends on the cap."""
    out = [_r(code, cid, text, **refs) for text, refs in items[:MAX_DETAILS]]
    if len(items) > MAX_DETAILS:
        out.append(_r(code, cid, f"... and {len(items) - MAX_DETAILS} more pair(s) of the same kind", more=len(items) - MAX_DETAILS))
    return out


def members_of(bound, a):
    """The single runs that count as runs of the bound fact's group: the same family and group, the same measure (apart from the
    aggregation), the same protocol (own experiments), single results. Only these are counted, ordered and checked: a run under
    another protocol, in another group or of another measure is no member, and no member is dropped silently."""
    protocol = bound.d["run"]["protocol_id"] if bound.kind == "E" else None
    return [g for g in a if g.family == bound.family and g.group_id == bound.group_id and g.d["aggregation"] == "single"
            and g.measure_without_aggregation == bound.measure_without_aggregation
            and (g.d["run"]["protocol_id"] == protocol if bound.kind == "E" else same_source(bound, g))]


def same_source(x, y):
    """A-120: a group_id of a literature fact is a name local to its source (study and version): records of another study or version are
    never runs of the group, whatever their group_id says."""
    sx, sy = x.d["source"], y.d["source"]
    return (sx["study_id"], sx["source_version"]) == (sy["study_id"], sy["source_version"])


def related_consistency(cid, a, binding, cache):
    """A-111: every record of the relevant set A (the same core key; retired and corrected records are not in A) is sound on its own,
    bound or not, cited or not: a record whose own numbers cannot hold is evidence the claim stands next to. The bound record is checked
    by check_claim_numbers already."""
    ref = None if binding is None else (binding["source"]["element_id"], binding["source"]["fact_id"])
    others = [g for g in a if (g.eid, g.id) != ref]
    found = [dict(r, detail="related " + r["detail"][len("constituent "):]) for r in member_consistency(cid, others, cache)]
    return capped_findings(cid, found)


def capped_findings(cid, found):
    """A-136: the code of every finding, and so the state, is fixed BEFORE anything is left out of the report. At most MAX_DETAILS lines per
    code are listed; the rest of a code is counted in ONE line that carries that same code (never another one), with the number of findings
    and of different target facts left out, so an omitted line never adds or changes a reason."""
    out, seen, omitted = [], {}, {}
    for r in found:
        n = seen[r["code"]] = seen.get(r["code"], 0) + 1
        if n <= MAX_DETAILS:
            out.append(r)
        else:
            omitted.setdefault(r["code"], []).append(tuple(r.get("refs", {}).get("fact", ())))
    for code in sorted(omitted):
        targets = omitted[code]
        out.append(_r(code, cid, f"... and {len(targets)} more related record finding(s) of {code}", more=len(targets), targets=len(set(targets))))
    return out


def member_consistency(cid, members, cache):
    """The numbers of every member must be sound on their own (fact_consistency), once per fact however many claims use it."""
    out = []
    for g in sorted(members, key=lambda x: (x.eid, x.id)):
        key = ("consistency", g.eid, g.id, g.version)
        if cache is not None and key in cache:
            found = cache[key]
        else:
            found = [(r["code"], r["detail"], r.get("refs", {})) for r in fact_consistency(g, None)]
            if cache is not None:
                cache[key] = found
        out += [_r(code, cid, "constituent " + detail, **refs) for code, detail, refs in found]
    return out


def claim_selection(slots):
    return slots.get("selection", "none")


def check_competition(claim, facts, excluded, record, cache=None, retired=None, unverified=()):
    """A-63, A-65, A-66, A-67, A-77, A-78, A-83..A-85: contradictions inside A, other candidates, the selection that has to be disclosed
    and the conditions that the sentence does not show. A is built from the claim's core key, never from its citations. The findings of
    a core key are computed once and shared by every claim of that key (cache)."""
    cid, out = claim["claim_id"], []
    core = claim_core(claim, {(f.eid, f.id): f for f in facts})
    slots = value_slots(claim)
    if core is None or slots is None:
        return out
    retired = excluded if retired is None else retired            # A-146: a retired record that is not confirmed as a duplicate stays in A
    a = [f for f in relevant_facts(core, facts) if (f.eid, f.id) not in excluded]
    record["competition"] = "evaluated"
    key = (tuple(core), tuple(sorted((f.eid, f.id) for f in a)))
    if cache is not None and ("core",) + key in cache:
        contradictions, candidates, notes, boundary = cache[("core",) + key]
    else:
        contradictions, candidates, notes, boundary = core_findings(a)
        if cache is not None:
            cache[("core",) + key] = (contradictions, candidates, notes, boundary)
    out += _capped("numeric_fact_contradiction", cid, contradictions)
    out += _capped("numeric_rounding_boundary", cid, boundary)
    out += _capped("numeric_competing_candidate", cid, candidates)
    record["notes"] = list(notes)
    b = next((x for x in claim.get("numeric_bindings", []) if x["slot"] == "value"), None)
    bound = None if b is None else next((f for f in a if (f.eid, f.id) == (b["source"]["element_id"], b["source"]["fact_id"])
                                         and (f.eid, f.id) not in retired), None)
    out += related_consistency(cid, a, b, cache)
    for u in unverified:                                            # A-150: a retired record that is no longer a current fact
        if u["core"] == core_dict(core):
            out.append(_r("numeric_selection_undisclosed", cid,
                          f"{u['eid']}/{u['fid']} was retired ({u['reason']}) and is no longer a current fact: the register keeps its digests only, so whether it was "
                          "a duplicate or another run, and what it did to the selection, the ranking and the competition, cannot be checked. To resolve this, restore the original "
                          "record, whatever its kind, in its element under the same ID in a later version (a literature record stays in its literature element: keep the "
                          "original literature record there) and have the evaluation approved again; "
                          "its content is never inferred when the original record is absent",
                          fact=[u["eid"], u["fid"]], resolution=u["resolution"], retired_absent=True))
    if cache is not None and ("aggregates",) + key in cache:         # A-143: once per core key, shared by every claim of it
        impossible, rounded = cache[("aggregates",) + key]
    else:
        impossible, rounded = related_aggregates(a)
        if cache is not None:
            cache[("aggregates",) + key] = (impossible, rounded)
    not_checked_here = lambda cls: not (b is not None and any((x.eid, x.id) == (b["source"]["element_id"], b["source"]["fact_id"]) for x in cls)
                                        and claim_selection(slots) == "group_statistic")        # the selection check of the bound aggregate says it
    out += _capped("numeric_selection_conflict", cid, [
        (f"{min((x.eid, x.id) for x in cls)[0]}/{min((x.eid, x.id) for x in cls)[1]}: no possible values of the constituent runs give this {agg}",
         dict(facts=sorted([x.eid, x.id, x.version] for x in cls))) for cls, agg in impossible if not_checked_here(cls)])
    out += _capped("numeric_rounding_boundary", cid, [
        (f"{min((x.eid, x.id) for x in cls)[0]}/{min((x.eid, x.id) for x in cls)[1]}: the recomputed {agg} of the constituent runs is on an end of the "
         "rounding interval of a record whose rounding implementation is not known (nearest_unspecified): the computation path must be confirmed",
         dict(facts=sorted([x.eid, x.id, x.version] for x in cls))) for cls, agg in rounded if not_checked_here(cls)])
    if b is not None and bound is None and (b["source"]["element_id"], b["source"]["fact_id"]) in retired:
        out.append(_r("numeric_source_retired", cid, f"{b['source']['element_id']}/{b['source']['fact_id']} was retired or corrected",
                      fact=[b["source"]["element_id"], b["source"]["fact_id"]]))
    if bound is None:
        record["selection"] = "not_evaluated: no usable bound fact"
        return out
    # ---- conditions the sentence does not show (A-67)
    qualifiers = slots.get("qualifiers", {}) if isinstance(slots.get("qualifiers", {}), dict) else {}
    if cache is not None and ("values",) + key in cache:            # computed once per core key, like the pair findings
        values = cache[("values",) + key]
    else:
        values = observation_values(a)
        if cache is not None:
            cache[("values",) + key] = values
    others = [g for g in a if g is not bound and g.family == bound.family and g.measure == bound.measure
              and factlib.observation_relation(bound, g) == "distinct"]
    selection = slots.get("selection", "none")
    k = slots.get("k")
    required = others                                  # the observations the selection requires to share the reported value
    if selection == "best_of_runs" and isinstance(k, int) and not isinstance(k, bool) and k >= 1 and bound.group_id is not None:
        grouped = {id(g) for c in observation_classes(members_of(bound, a)) for g in c}
        required = [g for g in others if id(g) not in grouped]      # the runs of the group are a disclosed selection
    # A-159: a record whose condition is CLEARLY another one than the condition the sentence states (both known values, not equal) is not a
    # record of the claim's own condition: it does not compete with it because of OTHER unshown conditions. An unknown condition is no clear
    # difference. Only this unreviewed-condition check is lifted; every other finding of the record stays.
    stated = [c for c in qualifiers if c in factlib.CONDITION_KEYS and bound.cond(c)[0] == "value" and bound.cond(c)[1] == qualifiers[c]]
    clear = lambda g: any(g.cond(c)[0] == "value" and g.cond(c) != bound.cond(c) for c in stated)
    # A-163: a condition the sentence states is not settled for a record that does not carry it (unknown, not_applicable): such a record is no clear
    # difference, and its difference in the stated condition is unreviewed like an unshown one.
    unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or c in stated)
    hidden_of = {}                                     # id(record) -> the unshown conditions in which it differs from the bound record
    for g in a:
        if g is not bound and g.family == bound.family and g.what == bound.what:
            hidden_of[id(g)] = [c for c in factlib.CONDITION_KEYS if unreviewed(g, c)]
    shown_apart = [g for g in a if g is not bound and g.family == bound.family and g.what == bound.what and hidden_of[id(g)] and not clear(g)]
    # A-167: a record of the bound measure whose identity to the bound record is UNKNOWN is neither the bound observation nor another one: it is no member of
    # `required`, yet a known conflict between it and a record of another unshown condition stays whatever it is (the same observation: it narrows the bound
    # value; another one: a competitor). The runs of a disclosed group are the selection itself.
    in_group = {id(g) for c in observation_classes(members_of(bound, a)) for g in c} \
        if selection == "best_of_runs" and isinstance(k, int) and not isinstance(k, bool) and k >= 1 and bound.group_id is not None else set()
    unknown_ids = [h for h in a if h is not bound and h.family == bound.family and h.measure == bound.measure and id(h) not in in_group
                   and factlib.observation_relation(bound, h) == "unknown"]
    # A-174: the relation of two observations presumes ONE measurement (one set of conditions). Two records of other conditions are other observations
    # whatever their run, seed and protocol say (`same`, `unknown`): the relation is asked only inside one measure.
    another = lambda g, h: g.measure != h.measure or factlib.observation_relation(g, h) == "distinct"
    unknown_conflict = lambda g: any(_equal(g, h, values) is False and another(g, h) for h in unknown_ids)
    # A-172: the records of other, unshown conditions that are KNOWN other observations: all of them, together with the set that must agree, are
    # one set (each pair meeting is not a common value of all of them). The runs of a disclosed group are the selection itself.
    cross = [g for g in a if g is not bound and g.family == bound.family and g.what == bound.what and hidden_of.get(id(g)) and not clear(g)
             and id(g) not in in_group and factlib.observation_relation(bound, g) == "distinct"]
    cross_fail = joint_with_set(bound, required, cross, values)
    cross_ids = {id(g) for g in cross}
    for g in a:
        if g is bound or g.family != bound.family or clear(g):
            continue
        hidden = [c for c in factlib.CONDITION_KEYS if unreviewed(g, c)]
        # A-145: not the bound record alone: the whole set that must agree, together, against the record of another condition
        # A-154: nor the coarse bound value alone: two records of other conditions (the same measure, both unshown-different from the bound one)
        # that are known distinct observations with values that cannot be one value conflict whatever the bound record allows
        if g.what == bound.what and hidden and (_differs(bound, g, values) or joint_with(bound, required, g, values) or unknown_conflict(g)
                                                or (cross_fail and id(g) in cross_ids)
                                                or any(h is not g and another(g, h) and _equal(g, h, values) is False
                                                       for h in shown_apart)):
            # A-168: the detail separates a condition the sentence does not show from one it states and this record leaves unconfirmed
            unshown = [c for c in hidden if c not in stated]
            unconfirmed = [c for c in hidden if c in stated]
            parts = []
            if unshown:
                parts.append(f"differs in {','.join(unshown)}, which the sentence does not show")
            if unconfirmed:
                parts.append(("differs in " if not unshown else "and in ") + ",".join(f"{c} ({g.cond(c)[0]})" for c in unconfirmed)
                             + ", which the sentence states but this record does not confirm: its value is unknown or not applicable, so the record is not "
                             "shown to be of the stated condition")
            out.append(_r("numeric_condition_unreviewed", cid, f"{g.eid}/{g.id} " + " ".join(parts),
                          fact=[g.eid, g.id, g.version], conditions=hidden))
    # ---- selection (A-66, A-77, A-78, A-83)
    differing = [g for g in others if _differs(bound, g, values)]
    record["selection"] = "evaluated"
    unknown_others = [g for g in a if g is not bound and g.family == bound.family and g.measure == bound.measure
                      and factlib.observation_relation(bound, g) == "unknown"]
    edges = []

    def entangled_of(skip=()):
        """A-142: the unknown-identity records in a known conflict with another record; the pairs are computed once per set A, lazily."""
        if not unknown_others:
            return []
        if not edges:
            if cache is not None and ("edges",) + key in cache:
                edges.append(cache[("edges",) + key])
            else:
                edges.append(conflict_edges(a, values))
                if cache is not None:
                    cache[("edges",) + key] = edges[0]
        return entangled(bound, unknown_others, edges[0], skip)
    ent = entangled_of() if selection != "best_of_runs" else []
    ent_text = lambda n: f"{n} record(s) of unknown identity stand next to two distinct observations that cannot share one true value"
    # A-147: a selection method that does not fit the role of the bound fact cannot be run on it (best_of_runs counts single runs, a group
    # statistic is an aggregate of k runs). The mismatch itself is the context check's (the sentence and the fact disagree on the aggregation);
    # this check is not evaluated, with its reason, and every other finding of the claim is kept.
    misfit = None
    if selection == "best_of_runs" and bound.d["aggregation"] != "single":
        misfit = f"best_of_runs counts single runs, the bound fact is a {bound.d['aggregation']} (an aggregate)"
    elif selection == "group_statistic" and (bound.d["aggregation"] == "single" or not isinstance(bound.k, int) or isinstance(bound.k, bool)):
        misfit = "a group statistic needs a bound aggregate of k runs, the bound fact is a single run"
    if misfit is not None:
        record["selection"] = "not_evaluated: " + misfit
    elif bound.kind == "S" and selection in ("only_result", "preselected_run"):
        # A-120: that the source says it has one run only, or that the run was selected before the evaluation, is not in any record the
        # evaluator has: held. Other sources neither prove nor refute the number of runs of this one (their values stay candidates).
        what = "the only run of its source" if selection == "only_result" else "selected before the evaluation by its source"
        out.append(_r("numeric_selection_undisclosed", cid, f"that the reported run is {what} is not recorded in a form the evaluator can check"))
        out += [_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another observation with another value", fact=[g.eid, g.id, g.version])
                for g in differing]
        if not differing and others and jointly_differ(bound, others, values):
            out.append(_r("numeric_competing_candidate", cid, f"{len(others)} other observation(s) cannot share one true value with the reported one",
                          others=len(others)))
        elif not differing and ent:
            out.append(_r("numeric_competing_candidate", cid, ent_text(len(ent)), unknown=len(ent)))
    elif selection == "only_result":
        # A-117: the scope is every registered record of the same measure in A (the bound one included); the runs are counted with the
        # same lower bound as a group (records of unknown identity among themselves can still prove two runs)
        pool = [bound] + [g for g in a if g is not bound and g.family == bound.family and g.measure == bound.measure]
        classes = observation_classes(pool)
        state, n = run_count(classes, 1)
        if state == "contradiction":
            out.append(_r("run_identity_contradiction", cid, "records joined as one observation are also known to be distinct runs", pairs=n[:MAX_DETAILS]))
        elif state == "excess":
            out.append(_r("numeric_selection_conflict", cid, f"declared the only result, but at least {n} distinct runs are registered",
                          others=len(others), registered=n))
        elif state == "ambiguous":
            out.append(_r("numeric_selection_undisclosed", cid, "declared the only result, but records of unknown identity may be other observations",
                          others=len(unknown_others), registered=len(classes)))
    elif selection == "best_of_runs" and not (isinstance(k, int) and not isinstance(k, bool) and k >= 1):
        record["selection"] = "not_evaluated: k is not a number of runs (the template reports it)"
    elif selection == "best_of_runs":
        out += best_of_runs(cid, bound, a, k, differing, cache, others, values, entangled_of)
    elif selection == "preselected_run":
        if differing or ent or (others and jointly_differ(bound, others, values)):
            out.append(_r("numeric_selection_undisclosed", cid, "a preselection is the authors' declaration that the evaluator cannot verify; "
                                                                  "it does not lift the need for a disclosed selection"))
    elif selection == "group_statistic":
        out += group_statistic(cid, bound, a, differing, record, cache, others, values, ent)
    elif differing:                                           # no selection disclosed
        out.append(_r("numeric_selection_undisclosed", cid, f"{len(differing)} other observation(s) of the same measure have other values", others=len(differing)))
    elif others and jointly_differ(bound, others, values):    # A-140: each meets the reported value, all of them together cannot
        out.append(_r("numeric_selection_undisclosed", cid, f"{len(others)} other observation(s) of the same measure cannot share one true value with the reported one",
                      others=len(others)))
    elif ent:                                                 # A-142: the conflict of two other observations is not hidden by an unknown one
        out.append(_r("numeric_selection_undisclosed", cid, ent_text(len(ent)), unknown=len(ent)))
    return out


def sample_size_differs(cid, classes):
    """A-103: the runs of one group claim one dataset, split and version; when their numbers of evaluated items differ, the difference of
    the samples needs an explanation (hold). This is a separate reason: the order of the values is still decided and reported."""
    dens = sorted({factlib.feasible(c).items for c in classes} - {None})       # evaluated items, never a precision or recall denominator (A-115)
    if len(dens) > 1:
        return [_r("numeric_sample_size_differs", cid, f"the runs of the group were evaluated on {dens} items: the difference of the samples is not explained",
                   items=dens[:MAX_DETAILS])]
    return []


def best_of_runs(cid, bound, a, k, differing, cache, others=(), values=None, entangled_of=None):
    """`k` runs of the group are counted from the classes of records proven to be one observation (A-94: an unknown identity joins
    nothing), each member is sound on its own, and the reported value is not certainly below any other run (A-83: the order of two
    values is decided by their Intervals, ends included, and narrowed by whole successes, A-93). A tie is accepted only when both
    true values are the same single number: equal PRINTED values are not a tie."""
    out = []
    cands = members_of(bound, a) if bound.group_id is not None else []
    out += member_consistency(cid, cands, cache)
    if bound.group_id is None:
        out.append(_r("numeric_selection_undisclosed", cid, "best_of_runs needs a run group; the fact has none"))
        out += [_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another observation outside the run group", fact=[g.eid, g.id, g.version]) for g in differing]
        if not differing and others and jointly_differ(bound, others, values):         # A-140
            out.append(_r("numeric_competing_candidate", cid, f"{len(others)} observation(s) outside the run group cannot share one true value with the reported one",
                          others=len(others)))
        return out
    classes = observation_classes(cands)
    in_group = {id(g) for c in classes for g in c}
    state, n = run_count(classes, k)
    refs = dict(registered=n if state == "excess" else len(classes), k=k)
    if state == "contradiction":
        out.append(_r("run_identity_contradiction", cid, "records joined as one observation are also known to be distinct runs", pairs=n[:MAX_DETAILS]))
    elif state == "excess":
        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the sentence says {k}", **refs))
    elif state == "fewer":
        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} run(s) of the {k} are registered (the registered group is the scope; other runs are not known)", **refs))
    elif state == "ambiguous":
        out.append(_r("numeric_selection_undisclosed", cid, "the number of distinct runs cannot be fixed: some records have an unknown identity", **refs))
    out += sample_size_differs(cid, classes)
    if state in ("ok", "ambiguous"):
        mine = next(c for c in classes if any(g is bound for g in c))
        biv, bpoint = component_interval(mine)
        unranked = []
        for c in classes:
            if c is mine:
                continue
            iv, point = component_interval(c)
            names = sorted([g.eid, g.id, g.version] for g in c)
            if biv is None or iv is None:                     # A-148: a run whose records contradict each other has no value to rank
                unranked += names
                continue
            if biv.certainly_less(iv):
                out.append(_r("numeric_selection_conflict", cid, "a registered run of the group has a higher value than the one reported", facts=names))
            elif iv.certainly_at_most(biv):
                continue                                      # certainly not higher; two equal single true values are a real tie
            else:
                out.append(_r("numeric_selection_undisclosed", cid, "the true order of the runs cannot be decided from the recorded values", facts=names))
        if unranked:
            out.append(_r("numeric_selection_undisclosed", cid, "the order of the runs is not evaluated: the records of a run contradict each other",
                          facts=sorted(unranked + ([] if biv is not None else [[g.eid, g.id, g.version] for g in mine]))))
    outside = [g for g in differing if id(g) not in in_group]
    for g in outside:
        out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another observation outside the run group", fact=[g.eid, g.id, g.version]))
    # A-140: the candidates outside the group must all be able to share the reported value; the runs of the group need not (a disclosed selection)
    rest = [g for g in others if id(g) not in in_group]
    if not outside and rest and jointly_differ(bound, rest, values):
        out.append(_r("numeric_competing_candidate", cid, f"{len(rest)} observation(s) outside the run group cannot share one true value with the reported one",
                      others=len(rest)))
    elif not outside and entangled_of is not None:            # A-142: outside the group, unknown identity does not hide a conflict among the others
        ent = entangled_of(in_group)
        if ent:
            out.append(_r("numeric_competing_candidate", cid, f"{len(ent)} record(s) of unknown identity outside the run group stand next to two distinct "
                                                              "observations that cannot share one true value", unknown=len(ent)))
    return out


def recompute(aggregation, runs, reported):
    """A-104: does the reported mean or median follow from the possible values of its constituent runs (each a Feasible)?
    'confirmed' (every combination of possible values gives a statistic the reported value can stand for), 'impossible' (none does),
    or why it is undecided. Rules, all exact:
    * every run is one number: the arithmetic mean (sum / k), the median (the middle value, the mean of the two middle values for an
      even k) is recomputed and compared with the Interval of the reported value;
    * a mean of runs that share one number of items n, each with a contiguous range of whole successes, combined freely: the mean is
      S/(k*n) for every whole S between the sums of the lowest and of the highest successes (the 1/n lattice of a single run is NOT
      used for the mean);
    * anything else (different numbers of items, a median of undetermined values, a run without a lattice) is not computed here
      (P1b-2): undecided, held."""
    k = len(runs)
    if any(r.empty for r in runs):
        return "a constituent run is itself contradictory", None
    if all(r.point is not None for r in runs):
        values = sorted(r.point for r in runs)
        if aggregation == "mean":
            stat = sum(values) / k
        else:
            stat = values[k // 2] if k % 2 else (values[k // 2 - 1] + values[k // 2]) / 2
        return ("confirmed" if reported.contains(stat) else "impossible"), (stat,)
    dens = {r.den for r in runs}
    if aggregation == "mean" and all(r.lattice for r in runs) and len(dens) == 1:
        n = dens.pop()
        lo_sum, hi_sum = sum(r.ks[0] for r in runs), sum(r.ks[1] for r in runs)
        total = k * n
        ks = factlib._k_range(reported, total)
        values = tuple(Fraction(t, total) for t in range(lo_sum, hi_sum + 1)) if hi_sum - lo_sum <= 1 else None
        if ks is None or ks[1] < lo_sum or ks[0] > hi_sum:
            return "impossible", values
        return ("confirmed" if ks[0] <= lo_sum and hi_sum <= ks[1] else "some possible values of the runs give another mean"), values
    if aggregation == "mean":
        return "the runs have different or unknown numbers of items: the mean is not recomputed (P1b-2)", None
    return "a median of values that are not single numbers is not recomputed (P1b-2)", None


def aggregate_class(bound, a):
    """The records of the bound fact's observation (relation same: the same aggregate of the same group, role and protocol), A-112."""
    return [g for g in a if g is bound or (g.family == bound.family and g.measure == bound.measure
                                           and factlib.observation_relation(bound, g) == "same")]


def group_statistic(cid, bound, a, differing, record, cache, others=(), observed=None, ent=()):
    """An aggregate of our own runs must be backed by registered single runs of the same group (A-78, A-84, A-85). The members are the
    single runs of the group (members_of), counted as distinct observations; each member is sound on its own. Fewer than k: held; more
    than k: refused. The statistic is the observation of ALL its records (A-112). A maximum or minimum must not be certainly below
    (above) a member nor certainly above (below) all of them, and is machine-confirmed only when it equals a member exactly; a mean or
    median is recomputed (recompute: exact values, or a common lattice for a mean) and held where it cannot be. A literature aggregate has
    no registered members: not evaluated, held (A-129)."""
    out = []
    record["selection"] = "evaluated"
    if bound.kind != "E":
        record["selection"] = "not_evaluated: a literature aggregate has no registered members"
        return out
    cands = members_of(bound, a)
    out += member_consistency(cid, cands, cache)
    classes = observation_classes(cands)
    k = bound.k
    state, n = run_count(classes, k)
    if state == "contradiction":
        out.append(_r("run_identity_contradiction", cid, "records joined as one observation are also known to be distinct runs", pairs=n[:MAX_DETAILS]))
    elif state == "excess":
        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the statistic says {k}", registered=n, k=k))
    elif state == "fewer":
        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} of the {k} constituent runs are registered (the registered group is the scope; other runs are not known)", registered=len(classes), k=k))
    elif state == "ambiguous":
        out.append(_r("numeric_selection_undisclosed", cid, "the number of constituent runs cannot be fixed: some records have an unknown identity", registered=len(classes), k=k))
    out += sample_size_differs(cid, classes)
    # A-112: the aggregate observation is ALL its records (proven the same aggregate of the same group): the statistic is checked against
    # what all of them allow at once, not against the bound record alone. Their own contradictions are reported by core_findings.
    own = aggregate_class(bound, a)
    agg = factlib.feasible(own)
    if state in ("ok", "ambiguous"):
        ivs = [component_interval(c) for c in classes]
        # an aggregate whose own records contradict each other: the bound record states the value (not an order of the facts)
        biv = bound.interval() if agg.empty else agg.interval
        aggregation = bound.d["aggregation"]
        refs = dict(facts=sorted([g.eid, g.id, g.version] for g in cands))
        bkey = biv.lo if biv.is_point() else None
        if any(iv is None for iv, _ in ivs):
            # A-148: a constituent run whose own records contradict each other has no value to compare: none of its records (the first one)
            # stands for it, which would make the findings depend on the order of the facts
            out.append(_r("numeric_selection_undisclosed", cid, f"the {aggregation} is not compared with its constituent runs: the records of a run "
                                                                 "contradict each other", **refs))
        elif aggregation in ("mean", "median"):
            if all(biv.certainly_less(iv) for iv, _ in ivs) or all(iv.certainly_less(biv) for iv, _ in ivs):
                out.append(_r("numeric_selection_conflict", cid, f"the {aggregation} lies outside the range of its constituent runs", **refs))
            else:
                verdict, values = recompute(aggregation, [factlib.feasible(c) for c in classes], biv) if state == "ok" else ("undecided", None)
                if verdict == "confirmed" and factlib.boundary_only(values, own):
                    out.append(_r("numeric_rounding_boundary", cid, f"the recomputed {aggregation} is on an end of the rounding interval of a record whose "
                                                                    "rounding implementation is not known (nearest_unspecified): the computation path must be confirmed", **refs))
                if verdict == "impossible":
                    out.append(_r("numeric_selection_conflict", cid, f"no possible values of the constituent runs give this {aggregation}", **refs))
                elif verdict != "confirmed":
                    out.append(_r("numeric_selection_undisclosed", cid, f"the {aggregation} cannot be confirmed from the constituent runs "
                                                                         f"({verdict})", **refs))
        else:
            sign = (lambda x, y: x.certainly_less(y)) if aggregation == "max" else (lambda x, y: y.certainly_less(x))
            if any(sign(biv, iv) for iv, _ in ivs) or all(sign(iv, biv) for iv, _ in ivs):
                out.append(_r("numeric_selection_conflict", cid, f"the {aggregation} is not the {aggregation} of its constituent runs", **refs))
            else:
                confirmed = state == "ok" and bkey is not None and any(key == bkey for _, key in ivs) and \
                    all((iv.certainly_at_most(biv) if aggregation == "max" else biv.certainly_at_most(iv)) for iv, _ in ivs)
                if not confirmed:
                    out.append(_r("numeric_selection_undisclosed", cid, f"the {aggregation} cannot be decided from the rounded values", **refs))
    for g in differing:
        out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another statistic with another value", fact=[g.eid, g.id, g.version]))
    if not differing and others and jointly_differ(bound, others, observed):        # A-140
        out.append(_r("numeric_competing_candidate", cid, f"{len(others)} other statistic(s) cannot share one true value with the reported one", others=len(others)))
    elif not differing and ent:                                                        # A-142
        out.append(_r("numeric_competing_candidate", cid, f"{len(ent)} statistic(s) of unknown identity stand next to two distinct ones that cannot share one true value", unknown=len(ent)))
    return out


CHECK_OUTCOMES = ("agrees", "disagrees", "withdrawn")
RECORD_KEYS = {"fact", "source", "checked_by", "checked_at", "outcome"}


def _mate_primaries(cid, f, cp, reach, ctx):
    """A-171: the cited primary of ANOTHER record of the citation's own observation. Records proven to be one observation (same study, version,
    locator and statistic role, one measure) are one measurement: a cited_primary named by a mate (live, or retired but still constraining as in
    A-166; never a record withdrawn by its source or formally corrected, A-153) is a primary of this observation too, so it must not be lost
    because another mate is bound. The mate's reference is used only for what the explicit numbers say: a contradiction with the observation, the
    number of evaluated items and a rounding boundary of the joint value. It is no source of a qualification: the check, the resolution printed
    by the primary and the chain of this record are judged from this record's own cited_primary alone. Nothing is demanded of an observation
    none of whose records names a primary."""
    if f.kind != "S":
        return []
    usable = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.retired]

    def one_observation(x, g):
        return g.family == x.family and g.what == x.what and g.measure == x.measure and factlib.observation_relation(x, g) == "same"

    def fits_alone(g):
        return not factlib.feasible([x for x in usable if x is not g and one_observation(g, x)] + [g]).empty
    standing = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) in ctx.constraining and fits_alone(g)]
    mates = [g for g in usable + standing if g is not f and g.kind == "S" and one_observation(f, g)]
    named = {}
    for m in mates:
        mcp = m.d["source"]["cited_primary"]
        if mcp is None or (cp is not None and (mcp["element_id"], mcp["fact_id"]) == (cp["element_id"], cp["fact_id"])):
            continue
        t = ctx.fact_by_ref.get((mcp["element_id"], mcp["fact_id"]))
        if (t is None or t.kind != "S" or t.d["source"]["source_kind"] != "primary_text" or (t.version, t.digest) != (mcp["version"], mcp["fact_digest"])
                or (t.eid, t.id) in ctx.retired or t.eid not in reach or t.what != f.what or any(t.cond(k) != f.cond(k) for k in factlib.CONDITION_KEYS)
                or _equal(f, t) is None):
            continue                                       # the mate's own reference is not a usable one: that is judged when the mate is bound
        named[(t.eid, t.id)] = t
    if not named:
        return []
    out = []
    citations = [g for g in usable + standing if g is f or one_observation(f, g)]
    citations = list(dict.fromkeys(citations))
    own = ctx.fact_by_ref.get((cp["element_id"], cp["fact_id"])) if cp is not None else None
    base = []
    if own is not None and own.kind == "S" and own.d["source"]["source_kind"] == "primary_text":
        base = [g for g in usable + standing if g is own or one_observation(own, g)]
    for key in sorted(named):
        t = named[key]
        theirs = list(dict.fromkeys(g for g in usable + standing if g is t or one_observation(t, g)))
        joint = factlib.feasible(citations + [g for g in theirs + base if g not in citations])
        cited = [key[0], key[1]]
        if joint.empty:
            if base and factlib.feasible(citations + [g for g in base if g not in citations]).empty:
                continue                                   # already reported for the record's own cited primary
            out.append(_r("numeric_source_record_mismatch", cid, "the citation and the cited primary named by another record of its "
                          "observation cannot be one measurement: " + joint.why, cited=cited, fact=[f.eid, f.id]))
        elif joint.boundary and not factlib.feasible(citations + [g for g in base if g not in citations]).boundary:
            out.append(_r("numeric_rounding_boundary", cid, "the citation and the cited primary named by another record of its "
                          "observation are one measurement only on an end of a rounding interval whose implementation is not known "
                          "(nearest_unspecified)", cited=cited, fact=[f.eid, f.id]))
    return out


def check_literature(claim, f, ctx):
    """Provenance of a fact of a literature element (A-57, A-74, A-87). The evaluator compares the recorded check with the fact; it does
    not read the publication. A fact is `numeric_source_unverified` (hold) unless a T element in the claim's citations records a check
    of exactly this fact and source that agrees, made at a time not after the evaluation by a person who is not an author when the case
    is independent. A secondary citation, an author summary or a figure reading is never promoted to an original report (the source_role
    check). A citation may name the primary fact it cites (`cited_primary`, with version and digest): that fact must be the current,
    live (not retired or corrected), cited primary text, of the same measure and conditions, with a value that can be the same. The
    relation says WHERE the number comes from; it does not say the primary was checked: the claim is still only a secondary report."""
    cid = claim["claim_id"]
    if f.kind != "S":
        return []
    out = []
    reach = set()
    for ref in claim["cites"]:
        reach |= ctx.closure(ref)
    cp = f.d["source"]["cited_primary"]
    if cp is not None:
        target = ctx.fact_by_ref.get((cp["element_id"], cp["fact_id"]))
        problem = None
        if target is None or target.kind != "S" or target.d["source"]["source_kind"] != "primary_text":
            problem = "cited_primary is not a registered primary text fact"
        elif (target.version, target.digest) != (cp["version"], cp["fact_digest"]):
            problem = "cited_primary names another version or content than the current one"
        elif (target.eid, target.id) in ctx.retired:
            # A-153: `excluded` is the set that left A (kept apart for the competition); a retired record that stays in A because it is not a
            # confirmed duplicate is still retired: it is never a usable primary. `retired` is every retired or corrected record.
            problem = "cited_primary was retired or corrected"
        elif target.eid not in reach:
            problem = "cited_primary is not reachable from the claim's citations"
        elif target.what != f.what or any(target.cond(k) != f.cond(k) for k in factlib.CONDITION_KEYS):
            problem = "cited_primary measures something else (metric, variant, class, dataset, split or conditions differ)"
        elif _equal(f, target) is False:
            problem = "the value of the secondary citation cannot be the value of the cited primary"
        elif _equal(f, target) is None:
            out.append(_r("numeric_fact_incomplete", cid, "whether the citation and its cited primary can have one value is not decided",
                          cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
        if problem:
            out.append(_r("numeric_source_record_mismatch", cid, problem, cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
        if target is not None and target.kind == "S" and target.d["source"]["source_kind"] == "primary_text":
            # the primary must be sound on its own (a value its own counts contradict cannot back a citation), and the two records must
            # agree on the explicit numbers of the one estimate: the items evaluated and, for an aggregate, the number of runs
            # A-113: the primary is EVERY record proven to be its observation (and the citation every record of the citation's): a
            # contradiction cannot be lifted by naming another record of the same source
            pool = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.retired]           # A-153: usable records only
            # A-166: the eligibility of the cited primary (above, A-153) and the constraints of one observation are different questions: a
            # retired record of the same observation as the citation or the primary (not withdrawn by its source, not corrected) is no usable
            # primary but still says what its observation is (value, rounding, evaluated items), so the joint constraints include it.
            def _fits_own(g):
                mates = [x for x in pool if x is not g and x.family == g.family and x.what == g.what and x.measure == g.measure
                         and factlib.observation_relation(g, x) == "same"]
                return not factlib.feasible(mates + [g]).empty
            kept = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) in ctx.constraining and _fits_own(g)]
            primaries = [g for g in pool if g is target or (g.family == target.family and g.what == target.what and g.measure == target.measure
                                                              and factlib.observation_relation(target, g) == "same")]
            citations = [g for g in pool if g is f or (g.family == f.family and g.what == f.what and g.measure == f.measure
                                                       and factlib.observation_relation(f, g) == "same")]
            primaries_c = primaries + [g for g in kept if g not in primaries and g.family == target.family and g.what == target.what
                                       and g.measure == target.measure and factlib.observation_relation(target, g) == "same"]
            citations_c = citations + [g for g in kept if g not in citations and g.family == f.family and g.what == f.what
                                       and g.measure == f.measure and factlib.observation_relation(f, g) == "same"]
            for g in sorted(primaries, key=lambda x: (x.eid, x.id)):
                out += [dict(r, subject=cid, detail="cited primary: " + r["detail"]) for r in fact_consistency(g, cid)]
            joint = factlib.feasible(citations_c + [g for g in primaries_c if g not in citations_c]) if target.what == f.what else None
            if joint is not None and joint.empty and problem is None:
                out.append(_r("numeric_source_record_mismatch", cid, "the citation and its cited primary cannot be one measurement: " + joint.why,
                              cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
            elif joint is not None and joint.boundary and problem is None:
                # A-122: each alone may be inside its interval, but as one measurement the value is on an end of a rounding interval
                # whose implementation is not known
                out.append(_r("numeric_rounding_boundary", cid, "the citation and its cited primary are one measurement only on an end of a "
                              "rounding interval whose implementation is not known (nearest_unspecified)", cited=[cp["element_id"], cp["fact_id"]],
                              fact=[f.eid, f.id]))
            mine, theirs = factlib.resolution_step(f), factlib.resolution_step(target)
            if theirs is not None and (mine is None or mine < theirs):
                # A-106: the resolution of each is computed in its own scale and compared in the proportion scale; digits the primary
                # does not print cannot come from it, so the more precise citation is held until an independent basis is recorded
                out.append(_r("numeric_source_unverified", cid, "the citation reports a finer value than its cited primary prints: the extra "
                                                              "digits do not come from the primary", cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
            da, db = factlib.feasible(citations_c).items, factlib.feasible(primaries_c).items
            if da is not None and db is not None and da != db:
                out.append(_r("numeric_source_record_mismatch", cid, f"the citation says {da} evaluated items, the cited primary {db}", cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
            if f.d["aggregation"] != "single":
                if f.k != target.k:
                    out.append(_r("numeric_source_record_mismatch", cid, f"the citation says {f.k} runs, the cited primary {target.k}", cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
                else:
                    out.append(_r("numeric_source_unverified", cid, "a group_id is a local name of its source: that two sources mean one group of runs "
                                                                  "cannot be confirmed", cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
            if tuple(f.d["source"][k] for k in ("study_id", "source_version", "locator")) == tuple(target.d["source"][k] for k in ("study_id", "source_version", "locator")):
                out.append(_r("numeric_source_unverified", cid, "the citation and its cited primary have the same study, version and locator: "
                                                              "that is no citation of another source and cannot be confirmed", cited=[cp["element_id"], cp["fact_id"]], fact=[f.eid, f.id]))
    out += _mate_primaries(cid, f, cp, reach, ctx)
    sc, src = f.d["source_check"], f.d["source"]
    if sc["check_state"] != "checked":
        return out + [_r("numeric_source_unverified", cid, f"{f.eid}/{f.id} is a {src['source_kind']} with no recorded check against its source", fact=[f.eid, f.id])]
    check = ctx.elements.get(sc["check_element"])
    if check is None or check["kind"] != "T" or sc["check_element"] not in reach:
        return out + [_r("numeric_source_unverified", cid, "the check record is missing, not of kind T, or not reachable from the claim's citations", fact=[f.eid, f.id])]
    rec = check["content"].get("check")
    if not (isinstance(rec, dict) and set(rec) == RECORD_KEYS and isinstance(rec["fact"], dict) and isinstance(rec["source"], dict)
            and isinstance(rec["checked_at"], int) and not isinstance(rec["checked_at"], bool) and rec["checked_at"] >= 0):
        return out + [_r("numeric_source_unverified", cid, "the check record has not the closed shape (fact, source, checked_by, checked_at, outcome)", fact=[f.eid, f.id])]
    if rec["fact"] != dict(element_id=f.eid, fact_id=f.id, fact_digest=f.digest) or sc["checked_version"] != check["version"]:
        out.append(_r("numeric_source_record_mismatch", cid, "the check record names another content of the fact or another version of itself", fact=[f.eid, f.id]))
    if rec["source"] != {k: src[k] for k in ("study_id", "source_version", "locator")} or rec["checked_by"] != sc["checked_by"]:
        out.append(_r("numeric_source_record_mismatch", cid, "the source or the checker in the check record differs from the fact", fact=[f.eid, f.id]))
    if rec["checked_at"] > ctx.now:
        out.append(_r("numeric_source_record_mismatch", cid, "the check is dated after the evaluation", fact=[f.eid, f.id], checked_at=rec["checked_at"]))
    if rec["outcome"] not in CHECK_OUTCOMES:
        out.append(_r("numeric_source_record_mismatch", cid, "the outcome of the check is outside its closed list", fact=[f.eid, f.id]))
    elif rec["outcome"] != "agrees":
        out.append(_r("numeric_source_unverified", cid, f"the check was recorded as {rec['outcome']}", fact=[f.eid, f.id]))
    if ctx.independent and str(rec["checked_by"]).casefold() in ctx.authors_cf:
        out.append(_r("numeric_source_unverified", cid, "in an independent case the check must be made by a person who is not an author", fact=[f.eid, f.id]))
    return out
