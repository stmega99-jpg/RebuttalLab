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
from fractions import Fraction  # noqa: E402

from . import facts as factlib  # noqa: E402
from .render import RenderError, render  # noqa: E402
from . import numeric as nm  # noqa: E402

BINDABLE_SLOTS = ("value",)
BASES = ("value", "observed_counts")
COUNTS_METRICS = {("accuracy", "standard"), ("precision", "binary"), ("precision", "per_class"), ("recall", "binary"),
                  ("recall", "per_class")}


def _r(code, claim_id, detail):
    return dict(code=code, subject=claim_id, detail=detail)


def value_slots(claim):
    """The rendering slots of a value statement as a dict, or None (another template, no rendering, unusable slots)."""
    r = claim.get("rendering")
    if isinstance(r, dict) and r.get("template_id") == "value_statement" and isinstance(r.get("slots"), dict):
        return r["slots"]
    return None


def fact_consistency(f, claim_id):
    """Internal agreement of one fact (A-52): counts against the value, n_eval against the counts, counts only for a single
    binomial proportion."""
    out, d = [], f.d
    counts = d["observed_counts"]
    if counts is not None:
        if (d["metric"], d["metric_variant"]) not in COUNTS_METRICS or d["aggregation"] != "single":
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: counts only for a single binomial proportion"))
        elif not nm.counts_consistent(f.fv, counts):
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: observed_counts disagree with the value"))
        if d["n_eval"] is not None and d["n_eval"] != counts["denominator"]:
            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: n_eval differs from the denominator of the counts"))
    return out


def check_claim_numbers(claim, ctx):
    """(reasons, record) for one value-statement claim: binding, source, version, context, scale, value, precision, counts.
    `ctx` has elements, fact_by_ref and the claim's citations. A check whose inputs are unusable is recorded as not evaluated;
    it never invents a mismatch, and it never stops the checks that do not depend on it."""
    cid = claim["claim_id"]
    slots = value_slots(claim)
    out, rec = [], {}
    if slots is None:
        return out, rec
    number = slots.get("value")
    number_ok = isinstance(number, dict) and not nm.number_problems(number)
    try:
        render(claim["rendering"]["template_id"], slots)
        sentence_ok = True
    except RenderError:
        sentence_ok = False                                  # the slots are unusable: nothing can honestly be compared with them
    bindings = {b["slot"]: b for b in claim.get("numeric_bindings", [])}
    for name in sorted(set(bindings) - set(BINDABLE_SLOTS)):
        out.append(_r("numeric_binding_unknown_slot", cid, name[:64]))
    b = bindings.get("value")
    if b is None:
        out.append(_r("numeric_binding_missing", cid, "the value slot is not bound to any fact"))
        rec.update(source="not_evaluated: no binding", value="not_evaluated: no binding")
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
        rec.update(source="evaluated", version="not_evaluated: source not found", context="not_evaluated: source not found",
                   value="not_evaluated: source not found")
        return out, rec
    if src["element_id"] not in reach:
        out.append(_r("numeric_source_not_cited", cid, f"{src['element_id']} is not reachable from the claim's citations"))
    rec["source"] = "evaluated"
    # ---- version and content of the bound fact
    version_ok = True
    if src["version"] > element["version"]:
        out.append(_r("numeric_source_not_found", cid, f"{src['element_id']} has no version {src['version']}"))
        version_ok = False
    elif src["fact_digest"] != f.digest:
        out.append(_r("numeric_source_changed", cid, f"{src['element_id']}/{src['fact_id']} is not the fact the claim was bound to"))
        version_ok = False
    elif src["version"] < element["version"]:
        row = next((x for x in element.get("lineage", []) if x["version"] == src["version"]), None)
        recorded = None if row is None else next((x["fact_digest"] for x in row.get("facts", []) if x["fact_id"] == src["fact_id"]), None)
        if recorded != src["fact_digest"]:
            out.append(_r("numeric_source_version_unverified", cid,
                          f"no recorded history of {src['fact_id']} in version {src['version']} of {src['element_id']}"))
    rec["version"] = "evaluated" if version_ok else "evaluated: the binding names another content of the fact"
    out += fact_consistency(f, cid)
    d = f.d
    unknown = [k for k in factlib.CONDITION_KEYS if d[k] == factlib.UNKNOWN]
    if unknown:
        out.append(_r("numeric_condition_unknown", cid, "conditions not known: " + ",".join(unknown)))
    types = set(claim["claim_types"])
    allowed_kinds = {k for t, k in (("descriptive_estimate", "E"), ("literature_report", "S")) if t in types}
    if allowed_kinds and f.kind not in allowed_kinds:
        out.append(_r("numeric_source_mode_mismatch", cid, f"claim types {','.join(sorted(types))} do not rest on a fact of an element of kind {f.kind}"))
    out += check_literature(claim, f, ctx)
    if not sentence_ok or not version_ok:
        why = "the sentence cannot be rendered" if not sentence_ok else "the binding names another content of the fact"
        rec.update(context="not_evaluated: " + why, value="not_evaluated: " + why)     # no mismatch is invented from what cannot be compared
        return out, rec
    # ---- the sentence is about the bound fact (identity of what is measured)
    ctx_ok = True
    pairs = (("entity", "entity"), ("metric", "metric"), ("dataset", "dataset"), ("split", "split"), ("metric_variant", "metric_variant"),
             ("class_name", "class_name"), ("aggregation", "aggregation"))
    defaults = dict(metric_variant="standard", class_name=None, aggregation="single")
    for slot_key, fact_key in pairs:
        if slots.get(slot_key, defaults.get(slot_key)) != d[fact_key]:
            out.append(_r("numeric_context_mismatch", cid, f"{slot_key}: the sentence says {slots.get(slot_key, defaults.get(slot_key))!r}, "
                                                           f"the fact says {d[fact_key]!r}"))
            ctx_ok = False
    quals = slots.get("qualifiers", {}) if isinstance(slots.get("qualifiers", {}), dict) else {}
    for key, value in sorted(quals.items()):
        if key in factlib.CONDITION_KEYS and value != d[key]:
            out.append(_r("numeric_context_mismatch", cid, f"{key}: the sentence says {value!r}, the fact says {d[key]!r}"))
            ctx_ok = False
    if d["aggregation"] != "single" and slots.get("k") != f.k:
        out.append(_r("numeric_context_mismatch", cid, "k: the sentence and the fact disagree on the number of runs"))
        ctx_ok = False
    role = slots.get("source_role", "own_experiment")
    if role == "recomputed":
        out.append(_r("unsupported_numeric_rule", cid, "recomputation from an original report is not implemented"))
    elif (role == "own_experiment") != (f.kind == "E"):
        out.append(_r("numeric_source_mode_mismatch", cid, f"source_role {role} but the fact is in an element of kind {f.kind}"))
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


def check_registry(facts, register, resolutions, elements, now):
    """Reasons about the trusted register and the evidence resolutions, and the set of excluded facts (retired or corrected).

    Every current fact needs the register row of its version (same digests, same core). A fact whose identity changed from one
    version to the next, or that is gone, leaves an old row that must be the target of a resolution; a resolution names a closed
    reason, a target row and, for a correction, an existing row to correct to. Self-reference, a cycle, two resolutions of one row,
    a missing correction target and the reuse of a retired fact id are refused."""
    out = []
    rows = {}
    for r in register:
        key = (r["element_id"], r["fact_id"], r["version"])
        if key in rows and _ref(rows[key]) != _ref(r) or key in rows and rows[key]["identity_digest"] != r["identity_digest"]:
            out.append(_r("evidence_register_conflict", None, f"two register rows for {key[0]}/{key[1]} version {key[2]}"))
        rows.setdefault(key, r)
    by_ref = {_ref(r): r for r in rows.values()}
    for f in facts:
        row = rows.get((f.eid, f.id, f.version))
        if row is None:
            out.append(_r("evidence_register_entry_missing", f.eid, f"{f.id} version {f.version} is not in the trusted register"))
        elif row["fact_digest"] != f.digest or row["identity_digest"] != f.identity_digest() or row["core"] != core_dict(f.core):
            out.append(_r("evidence_register_conflict", f.eid, f"{f.id} version {f.version} differs from its register row"))
    # ---- resolutions
    targets, bad = {}, set()
    for x in resolutions:
        rid, t, c = x["resolution_id"], _ref(x["target"]), x["corrected_to"]
        if t not in by_ref:
            out.append(_r("evidence_resolution_invalid", rid, "the target is not a row of the trusted register"))
            bad.add(rid)
        if t in targets:
            out.append(_r("evidence_resolution_invalid", rid, f"two resolutions of {t[0]}/{t[1]} version {t[2]}"))
            bad.add(rid)
        targets.setdefault(t, x)
        problem = None
        if x["at"] > now:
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
    for x in resolutions:                                     # cycles through corrected_to
        seen, cur = set(), _ref(x["target"])
        while cur in targets and targets[cur]["corrected_to"] is not None and cur not in seen:
            seen.add(cur)
            cur = _ref(targets[cur]["corrected_to"])
        if cur in seen:
            out.append(_r("evidence_resolution_invalid", x["resolution_id"], "the corrections form a cycle"))
            bad.add(x["resolution_id"])
    valid = {t: x for t, x in targets.items() if x["resolution_id"] not in bad}
    # ---- history: a change of identity, or a disappearance, must be recorded
    current = {(f.eid, f.id): f for f in facts}
    history = {}
    for r in rows.values():
        history.setdefault((r["element_id"], r["fact_id"]), []).append(r)
    for key, entries in sorted(history.items()):
        entries.sort(key=lambda r: r["version"])
        now_fact = current.get(key)
        for i, r in enumerate(entries):
            nxt = entries[i + 1] if i + 1 < len(entries) else None
            if nxt is not None:
                changed = r["identity_digest"] != nxt["identity_digest"] or r["core"] != nxt["core"]
            else:
                changed = now_fact is None or (now_fact.version != r["version"] and (
                    r["identity_digest"] != now_fact.identity_digest() or r["core"] != core_dict(now_fact.core)))
            if changed and _ref(r) not in targets:
                out.append(_r("evidence_change_unrecorded", key[0],
                              f"{key[1]} version {r['version']} was relevant to {r['core']} and its identity changed or it is gone, "
                              "without a recorded resolution"))
        retired = [r for r in entries if _ref(r) in targets and targets[_ref(r)]["kind"] == "retired"]
        if retired and now_fact is not None and now_fact.version > min(r["version"] for r in retired):
            out.append(_r("evidence_resolution_invalid", key[0], f"the retired fact {key[1]} is used again in a later version"))
    excluded = {(f.eid, f.id) for f in facts if (f.eid, f.id, f.version, f.digest) in valid
                and valid[(f.eid, f.id, f.version, f.digest)]["kind"] in ("retired", "corrected")}
    return out, excluded


def _differs(a, b):
    """The values of two facts cannot be the same value (their intervals of possible true values do not meet)."""
    return not factlib.overlap(a, b)


def check_competition(claim, facts, excluded, record):
    """A-63, A-65, A-66, A-67: contradictions inside A, other candidates, the selection that has to be disclosed and the conditions
    that the sentence does not show. `facts` are all current facts; A is built from the claim's core key, never from its citations."""
    cid, out = claim["claim_id"], []
    core = claim_core(claim, {(f.eid, f.id): f for f in facts})
    slots = value_slots(claim)
    if core is None or slots is None:
        return out
    a = [f for f in relevant_facts(core, facts) if (f.eid, f.id) not in excluded]
    record["competition"] = "evaluated"
    notes = []
    by_measure = {}
    for f in a:
        by_measure.setdefault((f.family, f.measure), []).append(f)
    for _key, group in sorted(by_measure.items(), key=lambda kv: repr(kv[0])):
        for i, f in enumerate(group):
            for g in group[i + 1:]:
                label, why = factlib.classify(f, g)
                if label == "CONFLICT":
                    out.append(_r("numeric_fact_contradiction", cid, f"{f.eid}/{f.id} and {g.eid}/{g.id}: {why}"))
                elif label == "UNKNOWN":
                    if _differs(f, g) or not factlib.same_value(f, g) and False:
                        out.append(_r("numeric_competing_candidate", cid, f"{f.eid}/{f.id} and {g.eid}/{g.id}: values differ and it is not "
                                                                          "known whether they are one observation"))
                    else:
                        notes.append(f"same_value_identity_unconfirmed: {f.eid}/{f.id} {g.eid}/{g.id}")
    record["notes"] = sorted(notes)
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
        same_what = (g.measure[:7] == bound.measure[:7])
        hidden = [k for k in factlib.CONDITION_KEYS if g.d[k] != bound.d[k] and k not in qualifiers]
        if same_what and hidden and _differs(bound, g):
            out.append(_r("numeric_condition_unreviewed", cid, f"{g.eid}/{g.id} differs in {','.join(hidden)}, which the sentence does not show"))
    # ---- selection (A-66)
    others = [g for g in a if g is not bound and g.family == bound.family and g.measure == bound.measure
              and factlib.observation_relation(bound, g) == "distinct"]
    differing = [g for g in others if _differs(bound, g)]
    selection = slots.get("selection", "none")
    k = slots.get("k")
    record["selection"] = "evaluated"
    if selection == "only_result" and others:
        out.append(_r("numeric_selection_conflict", cid, f"declared the only result, but {len(others)} other observation(s) are registered"))
    elif selection == "best_of_runs":
        group = [g for g in others if g.group_id is not None and g.group_id == bound.group_id and g.d["aggregation"] == "single"]
        members = 1 + len(group)
        outside = [g for g in differing if g not in group]
        if bound.group_id is None:
            out.append(_r("numeric_selection_undisclosed", cid, "best_of_runs needs a run group; the fact has none"))
        elif members > k:
            out.append(_r("numeric_selection_conflict", cid, f"{members} runs of the group are registered, the sentence says {k}"))
        elif members < k:
            out.append(_r("numeric_selection_undisclosed", cid, f"only {members} of the {k} runs are registered"))
        elif any(g.interval()[0] > bound.interval()[1] for g in group):
            out.append(_r("numeric_selection_conflict", cid, "a registered run of the group has a higher value than the one reported"))
        elif any(g.interval()[1] > bound.interval()[0] and not bound.interval()[0] >= g.interval()[1] for g in group):
            out.append(_r("numeric_selection_undisclosed", cid, "the maximum cannot be decided from the rounded values"))
        for g in outside:
            out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another observation outside the run group"))
    elif selection == "preselected_run":
        if differing:
            out.append(_r("numeric_selection_undisclosed", cid, "a preselection is a declaration the evaluator cannot verify; it does not "
                                                                  "lift the need for a disclosed selection"))
    elif selection == "group_statistic":
        record["selection"] = "evaluated; the statistic is not recomputed from its members"
        members = [g for g in a if g.family == bound.family and g.d["aggregation"] == "single" and g.group_id == bound.group_id
                   and g.measure[:4] + g.measure[5:] == bound.measure[:4] + bound.measure[5:]]
        if len(members) > bound.k:
            out.append(_r("numeric_selection_conflict", cid, f"{len(members)} runs of the group are registered, the statistic says {bound.k}"))
        for g in differing:
            out.append(_r("numeric_competing_candidate", cid, f"{g.eid}/{g.id} is another statistic with another value"))
    elif differing:                                           # no selection disclosed
        out.append(_r("numeric_selection_undisclosed", cid, f"{len(differing)} other observation(s) of the same measure have other values"))
    return out


CHECK_OUTCOMES = ("agrees", "disagrees", "withdrawn")


def check_literature(claim, f, ctx):
    """Provenance of a fact of a literature element (A-57). The evaluator compares the recorded check with the fact; it does not
    read the publication. A fact is `numeric_source_unverified` (hold) unless a T element in the claim's citations records a check
    of exactly this fact and source that agrees, made by a person who is not an author when the case is independent."""
    cid = claim["claim_id"]
    if f.kind != "S":
        return []
    sc, src = f.d["source_check"], f.d["source"]
    if sc["check_state"] != "checked":
        return [_r("numeric_source_unverified", cid, f"{f.eid}/{f.id} is a {src['source_kind']} with no recorded check against the original")]
    check = ctx.elements.get(sc["check_element"])
    reach = set()
    for ref in claim["cites"]:
        reach |= ctx.closure(ref)
    if check is None or check["kind"] != "T" or sc["check_element"] not in reach:
        return [_r("numeric_source_unverified", cid, "the check record is missing, not of kind T, or not reachable from the claim's citations")]
    rec = check["content"].get("check")
    shape = {"fact", "source", "checked_by", "outcome"}
    if not (isinstance(rec, dict) and set(rec) == shape and isinstance(rec["fact"], dict) and isinstance(rec["source"], dict)):
        return [_r("numeric_source_unverified", cid, "the check record has not the closed shape")]
    out = []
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
