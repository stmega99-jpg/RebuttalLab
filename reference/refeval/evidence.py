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


def _r(code, claim_id, detail):
    return dict(code=code, subject=claim_id, detail=detail)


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
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: counts only for a single binomial proportion"))
        elif not nm.counts_consistent(f.fv, counts):
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: observed_counts disagree with the value under its rounding rule"))
        if n is not None and kind == SINGLE_PROPORTION and n != counts["denominator"]:
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: n_eval differs from the denominator of the counts"))
        elif n is not None and kind in COUNTS_METRICS and counts["denominator"] > n:
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: more predicted or actual positives than evaluated items"))
    elif n is not None and kind == SINGLE_PROPORTION and d["aggregation"] == "single" and not nm.successes_possible(f.fv, n):
        out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: no whole number of successes out of {n} items gives the value"))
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
    elif role in ROLE_SOURCE:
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
    rec["value"] = "evaluated"
    return out, rec


# ======================================================================================================================
# trusted register, resolutions, competition and selection (SPEC 13.5 - 13.7)
# ======================================================================================================================
def _ref(ref):
    return (ref["element_id"], ref["fact_id"], ref["version"], ref["fact_digest"])


def _row_ref(r):
    return (r["element_id"], r["fact_id"], r["version"], r["fact_digest"])


def check_registry(facts, register, resolutions, elements, now):
    """Reasons about the trusted register, the lineage and the evidence resolutions, and the set of excluded facts.

    * every current fact has the register row of its version (digest, identity, value, core all equal); no two rows for one
      (element, fact, version); an element is never older than its newest register row (a version rolled back while the trusted
      register keeps the newer row is `evidence_version_rollback`);
    * the lineage lists each fact once per version and agrees with the register;
    * between two consecutive rows of one fact a change of identity OR of the numeric content (value, counts, n_eval), and the
      disappearance of a fact, must be the target of a resolution;
    * resolutions: the set is validated as a whole, then applied. A target with two resolutions invalidates all of them; a
      resolution_id is used once (the input check); a correction names a registered, current fact that does not end in a retired
      fact or a cycle. An invalid resolution is not applied, whatever the order of the records."""
    out = []
    rows, seen = {}, set()
    for r in register:
        key = (r["element_id"], r["fact_id"], r["version"])
        if key in rows:
            out.append(_r("evidence_register_conflict", None, f"two register rows for {key[0]}/{key[1]} version {key[2]}"))
        rows.setdefault(key, r)
        seen.add(key)
    by_ref = {_row_ref(r): r for r in rows.values()}
    current = {(f.eid, f.id): f for f in facts}
    for f in facts:
        row = rows.get((f.eid, f.id, f.version))
        if row is None:
            out.append(_r("evidence_register_entry_missing", f.eid, f"{f.id} version {f.version} is not in the trusted register"))
        elif (row["fact_digest"], row["identity_digest"], row["value_digest"], row["core"]) != (f.digest, f.identity_digest(), f.value_digest(), core_dict(f.core)):
            out.append(_r("evidence_register_conflict", f.eid, f"{f.id} version {f.version} differs from its register row"))
    newest = {}
    for r in rows.values():
        newest[r["element_id"]] = max(newest.get(r["element_id"], 0), r["version"])
    for eid, version in sorted(newest.items()):
        if eid in elements and elements[eid]["version"] < version:
            out.append(_r("evidence_version_rollback", eid, f"the element is at version {elements[eid]['version']} but the trusted register holds version {version}"))
    for eid, e in sorted(elements.items()):                 # the lineage against the register
        for x in e.get("lineage", []):
            ids = [y["fact_id"] for y in x.get("facts", [])]
            for dup in sorted({i for i in ids if ids.count(i) > 1}):
                out.append(_r("lineage_inconsistent", eid, f"version {x['version']} lists the fact {dup} more than once"))
            for y in x.get("facts", []):
                row = rows.get((eid, y["fact_id"], x["version"]))
                if row is not None and row["fact_digest"] != y["fact_digest"]:
                    out.append(_r("lineage_inconsistent", eid, f"version {x['version']}: the lineage and the register disagree on {y['fact_id']}"))
    # ---- resolutions: structure first, then the whole set, then application
    groups = {}
    for x in resolutions:
        groups.setdefault(_ref(x["target"]), []).append(x)
    bad = set()
    for t, group in groups.items():
        if len(group) > 1:
            for x in group:
                out.append(_r("evidence_resolution_invalid", x["resolution_id"], f"{len(group)} resolutions of {t[0]}/{t[1]} version {t[2]}: none is applied"))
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
            if c is None:
                problem = "a correction needs its target"
            elif _ref(c) == t:
                problem = "a resolution points at itself"
            elif _ref(c) not in by_ref:
                problem = "the correction target is not a row of the trusted register"
            elif not any(_ref(c) == (f.eid, f.id, f.version, f.digest) for f in facts):
                problem = "the correction target is not a current fact"
        if problem:
            out.append(_r("evidence_resolution_invalid", rid, problem))
            bad.add(rid)
    valid = {t: g[0] for t, g in groups.items() if g[0]["resolution_id"] not in bad}      # a repeated target is in `bad` entirely
    changed = True
    while changed:                                            # a correction must end in a live fact: remove until stable
        changed = False
        for t, x in sorted(valid.items()):
            if x["kind"] == "retired":
                continue
            cur, trail = _ref(x["corrected_to"]), {t}
            while cur in valid and valid[cur]["kind"] != "retired" and cur not in trail:
                trail.add(cur)
                cur = _ref(valid[cur]["corrected_to"])
            if cur in trail:                                  # every member of a cycle is invalid, whichever comes first
                for member in sorted(trail):
                    out.append(_r("evidence_resolution_invalid", valid[member]["resolution_id"], "the corrections form a cycle"))
                    del valid[member]
                changed = True
                break
            if cur in valid and valid[cur]["kind"] == "retired":
                out.append(_r("evidence_resolution_invalid", x["resolution_id"], "the correction ends in a retired fact"))
                del valid[t]
                changed = True
                break
    # ---- history: a change of identity or of the numeric content, or a disappearance, must be recorded
    history = {}
    for r in rows.values():
        history.setdefault((r["element_id"], r["fact_id"]), []).append(r)
    for key, entries in sorted(history.items()):
        entries.sort(key=lambda r: r["version"])
        now_fact = current.get(key)
        for i, r in enumerate(entries):
            nxt = entries[i + 1] if i + 1 < len(entries) else None
            if nxt is not None:
                differs = (r["identity_digest"], r["value_digest"], r["core"]) != (nxt["identity_digest"], nxt["value_digest"], nxt["core"])
            elif now_fact is None:
                differs = True
            elif now_fact.version != r["version"]:
                differs = (r["identity_digest"], r["value_digest"], r["core"]) != (now_fact.identity_digest(), now_fact.value_digest(), core_dict(now_fact.core))
            else:
                differs = False
            recorded = _row_ref(r) in valid
            if differs and not recorded:
                out.append(_r("evidence_change_unrecorded", key[0],
                              f"{key[1]} version {r['version']} was registered and its identity or numeric content changed (or it is gone) "
                              "without a recorded resolution"))
        retired = [r for r in entries if _row_ref(r) in valid and valid[_row_ref(r)]["kind"] == "retired"]
        if retired and now_fact is not None and now_fact.version > min(r["version"] for r in retired):
            out.append(_r("evidence_resolution_invalid", key[0], f"the retired fact {key[1]} is used again in a later version"))
    excluded = {(f.eid, f.id) for f in facts if (f.eid, f.id, f.version, f.digest) in valid
                and valid[(f.eid, f.id, f.version, f.digest)]["kind"] in ("retired", "corrected")}
    return out, excluded


def _differs(a, b):
    """The values of two facts cannot be the same value (their intervals of possible true values do not meet)."""
    return not factlib.overlap(a, b)


def components(members):
    """Groups of facts that are one observation or may be one (relation same or unknown), by union-find, so that the count does not
    depend on the order. Registering an observation again never adds a member; a row whose identity is unknown is never counted as an
    independent run."""
    parent = list(range(len(members)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if factlib.observation_relation(members[i], members[j]) in ("same", "unknown"):
                parent[find(i)] = find(j)
    groups = {}
    for i, m in enumerate(members):
        groups.setdefault(find(i), []).append(m)
    return sorted(groups.values(), key=lambda g: min((x.eid, x.id) for x in g))


def core_findings(a):
    """(contradictions, candidates, notes) inside one relevant set A, computed once per core key: pairs of facts with the same
    measure, grouped so that facts of different measures are never compared."""
    contradictions, candidates, notes = [], [], []
    by_measure = {}
    for f in a:
        by_measure.setdefault((f.family, f.measure), []).append(f)
    for _key, group in sorted(by_measure.items(), key=lambda kv: repr(kv[0])):
        for i, f in enumerate(group):
            for g in group[i + 1:]:
                label, why = factlib.classify(f, g)
                pair = sorted([f, g], key=lambda x: (x.eid, x.id))
                names = f"{pair[0].eid}/{pair[0].id} and {pair[1].eid}/{pair[1].id}"
                if label == "CONFLICT":
                    contradictions.append(f"{names}: {why}")
                elif label == "UNKNOWN":
                    if not factlib.same_value(f, g):
                        candidates.append(f"{names}: values differ and it is not known whether they are one observation")
                    else:
                        notes.append(f"same_value_identity_unconfirmed: {pair[0].eid}/{pair[0].id} {pair[1].eid}/{pair[1].id}")
    return sorted(contradictions), sorted(candidates), sorted(notes)


MAX_DETAILS = 20


def _capped(code, cid, details):
    """At most MAX_DETAILS diagnostics per code and claim, then one line that counts the rest: with n facts of one observation the
    pairs grow with n squared and so would the report. The code, and so the state, never depends on the cap."""
    out = [_r(code, cid, d) for d in details[:MAX_DETAILS]]
    if len(details) > MAX_DETAILS:
        out.append(_r(code, cid, f"... and {len(details) - MAX_DETAILS} more pair(s) of the same kind"))
    return out


def check_competition(claim, facts, excluded, record, cache=None):
    """A-63, A-65, A-66, A-67, A-77, A-78: contradictions inside A, other candidates, the selection that has to be disclosed and the
    conditions that the sentence does not show. A is built from the claim's core key, never from its citations. The findings of a
    core key are computed once and shared by every claim of that key (cache)."""
    cid, out = claim["claim_id"], []
    core = claim_core(claim, {(f.eid, f.id): f for f in facts})
    slots = value_slots(claim)
    if core is None or slots is None:
        return out
    a = [f for f in relevant_facts(core, facts) if (f.eid, f.id) not in excluded]
    record["competition"] = "evaluated"
    key = (tuple(core), tuple(sorted((f.eid, f.id) for f in a)))
    if cache is not None and key in cache:
        contradictions, candidates, notes = cache[key]
    else:
        contradictions, candidates, notes = core_findings(a)
        if cache is not None:
            cache[key] = (contradictions, candidates, notes)
    out += _capped("numeric_fact_contradiction", cid, contradictions)
    out += _capped("numeric_competing_candidate", cid, candidates)
    record["notes"] = list(notes)
    b = next((x for x in claim.get("numeric_bindings", []) if x["slot"] == "value"), None)
    bound = None if b is None else next((f for f in a if (f.eid, f.id) == (b["source"]["element_id"], b["source"]["fact_id"])), None)
    if b is not None and bound is None and (b["source"]["element_id"], b["source"]["fact_id"]) in excluded:
        out.append(_r("numeric_source_retired", cid, f"{b['source']['element_id']}/{b['source']['fact_id']} was retired or corrected"))
    if bound is None:
        record["selection"] = "not_evaluated: no usable bound fact"
        return out
    # ---- conditions the sentence does not show (A-67)
    qualifiers = slots.get("qualifiers", {}) if isinstance(slots.get("qualifiers", {}), dict) else {}
    for g in a:
        if g is bound or g.family != bound.family:
            continue
        hidden = [k for k in factlib.CONDITION_KEYS if g.cond(k) != bound.cond(k) and k not in qualifiers]
        if g.what == bound.what and hidden and _differs(bound, g):
            out.append(_r("numeric_condition_unreviewed", cid, f"{g.eid}/{g.id} differs in {','.join(hidden)}, which the sentence does not show"))
    # ---- selection (A-66, A-77, A-78)
    others = [g for g in a if g is not bound and g.family == bound.family and g.measure == bound.measure
              and factlib.observation_relation(bound, g) == "distinct"]
    differing = [g for g in others if _differs(bound, g)]
    selection = slots.get("selection", "none")
    k = slots.get("k")
    record["selection"] = "evaluated"
    if selection == "only_result" and others:
        out.append(_r("numeric_selection_conflict", cid, f"declared the only result, but {len(others)} other observation(s) are registered"))
    elif selection == "best_of_runs":
        cands = [g for g in a if g.family == bound.family and g.measure == bound.measure and g.group_id == bound.group_id
                 and g.d["aggregation"] == "single"]
        comps = components(cands) if bound.group_id is not None else []
        members = len(comps)
        in_group = {id(g) for c in comps for g in c}
        outside = [g for g in differing if id(g) not in in_group]
        if bound.group_id is None:
            out.append(_r("numeric_selection_undisclosed", cid, "best_of_runs needs a run group; the fact has none"))
        elif members > k:
            out.append(_r("numeric_selection_conflict", cid, f"{members} distinct runs of the group are registered, the sentence says {k}"))
        elif members < k:
            out.append(_r("numeric_selection_undisclosed", cid, f"only {members} distinct run(s) of the {k} are registered"))
        elif any(g.interval().lo > bound.interval().hi for g in cands):
            out.append(_r("numeric_selection_conflict", cid, "a registered run of the group has a higher value than the one reported"))
        elif any(factlib.overlap(bound, g) and not bound.interval().lo >= g.interval().hi for g in cands if g is not bound):
            out.append(_r("numeric_selection_undisclosed", cid, "the maximum cannot be decided from the rounded values"))
        for g in outside:
            out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another observation outside the run group"))
    elif selection == "preselected_run":
        if differing:
            out.append(_r("numeric_selection_undisclosed", cid, "a preselection is the authors' declaration that the evaluator cannot verify; "
                                                                  "it does not lift the need for a disclosed selection"))
    elif selection == "group_statistic":
        out += group_statistic(cid, bound, a, differing, record)
    elif differing:                                           # no selection disclosed
        out.append(_r("numeric_selection_undisclosed", cid, f"{len(differing)} other observation(s) of the same measure have other values"))
    return out


def group_statistic(cid, bound, a, differing, record):
    """An aggregate of our own runs must be backed by registered single runs of the same group (A-78). The members are the single
    runs of the group with the same measure except the aggregation and the same protocol, counted as distinct observations. Fewer
    than k: held; more than k: refused. max and min are compared with the members; a mean or median is only checked to lie between
    the smallest and the largest member (it is NOT recomputed). A literature aggregate has no registered members and is not checked."""
    out = []
    record["selection"] = "evaluated; the statistic is not recomputed from its members"
    if bound.kind != "E":
        record["selection"] = "not_evaluated: a literature aggregate has no registered members"
        return out
    protocol = bound.d["run"]["protocol_id"]
    cands = [g for g in a if g.family == "E" and g.d["aggregation"] == "single" and g.group_id == bound.group_id
             and g.measure_without_aggregation == bound.measure_without_aggregation and g.d["run"]["protocol_id"] == protocol]
    comps = components(cands)
    n, k = len(comps), bound.k
    if n > k:
        out.append(_r("numeric_selection_conflict", cid, f"{n} distinct runs of the group are registered, the statistic says {k}"))
    elif n < k:
        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} of the {k} constituent runs are registered"))
    else:
        reps = [sorted(c, key=lambda g: (g.eid, g.id))[0] for c in comps]
        lows, highs = [r.interval().lo for r in reps], [r.interval().hi for r in reps]
        iv, aggregation = bound.interval(), bound.d["aggregation"]
        points = all(r.fv.exactness != "rounded" for r in reps) and bound.fv.exactness != "rounded"
        if aggregation in ("mean", "median"):
            if iv.hi < min(lows) or iv.lo > max(highs):
                out.append(_r("numeric_selection_conflict", cid, f"the {aggregation} lies outside the range of its constituent runs"))
        else:
            target_lo, target_hi = (max(lows), max(highs)) if aggregation == "max" else (min(lows), min(highs))
            if iv.hi < target_lo or iv.lo > target_hi:
                out.append(_r("numeric_selection_conflict", cid, f"the {aggregation} is not the {aggregation} of its constituent runs"))
            elif not (points and target_lo == target_hi == bound.fv.exact):
                out.append(_r("numeric_selection_undisclosed", cid, f"the {aggregation} cannot be decided from the rounded values"))
    for g in differing:
        out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another statistic with another value"))
    return out


CHECK_OUTCOMES = ("agrees", "disagrees", "withdrawn")


def check_literature(claim, f, ctx):
    """Provenance of a fact of a literature element (A-57, A-74). The evaluator compares the recorded check with the fact; it does
    not read the publication. A fact is `numeric_source_unverified` (hold) unless a T element in the claim's citations records a check
    of exactly this fact and source that agrees, made by a person who is not an author when the case is independent. A secondary
    citation, an author summary or a figure reading is never promoted to an original report: that is the source_role check; the
    citation may name the primary fact it cites (`cited_primary`), which must be a registered primary text."""
    cid = claim["claim_id"]
    if f.kind != "S":
        return []
    out = []
    cp = f.d["source"]["cited_primary"]
    if cp is not None:
        target = ctx.fact_by_ref.get((cp["element_id"], cp["fact_id"]))
        if target is None or target.kind != "S" or target.d["source"]["source_kind"] != "primary_text":
            out.append(_r("numeric_source_record_mismatch", cid, "cited_primary is not a registered primary text fact"))
    sc, src = f.d["source_check"], f.d["source"]
    if sc["check_state"] != "checked":
        return out + [_r("numeric_source_unverified", cid, f"{f.eid}/{f.id} is a {src['source_kind']} with no recorded check against its source")]
    check = ctx.elements.get(sc["check_element"])
    reach = set()
    for ref in claim["cites"]:
        reach |= ctx.closure(ref)
    if check is None or check["kind"] != "T" or sc["check_element"] not in reach:
        return out + [_r("numeric_source_unverified", cid, "the check record is missing, not of kind T, or not reachable from the claim's citations")]
    rec = check["content"].get("check")
    shape = {"fact", "source", "checked_by", "outcome"}
    if not (isinstance(rec, dict) and set(rec) == shape and isinstance(rec["fact"], dict) and isinstance(rec["source"], dict)):
        return out + [_r("numeric_source_unverified", cid, "the check record has not the closed shape")]
    if rec["fact"] != dict(element_id=f.eid, fact_id=f.id, fact_digest=f.digest) or sc["checked_version"] != check["version"]:
        out.append(_r("numeric_source_record_mismatch", cid, "the check record names another content of the fact or another version of itself"))
    if rec["source"] != {k: src[k] for k in ("study_id", "source_version", "locator")} or rec["checked_by"] != sc["checked_by"]:
        out.append(_r("numeric_source_record_mismatch", cid, "the source or the checker in the check record differs from the fact"))
    if rec["outcome"] not in CHECK_OUTCOMES:
        out.append(_r("numeric_source_record_mismatch", cid, "the outcome of the check is outside its closed list"))
    elif rec["outcome"] != "agrees":
        out.append(_r("numeric_source_unverified", cid, f"the check was recorded as {rec['outcome']}"))
    if ctx.independent and str(rec["checked_by"]).casefold() in ctx.authors_cf:
        out.append(_r("numeric_source_unverified", cid, "in an independent case the check must be made by a person who is not an author"))
    return out
