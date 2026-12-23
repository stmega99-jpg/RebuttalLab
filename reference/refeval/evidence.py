"""Evidence of a claim: which facts compete (set A), what the trusted register and the resolutions say about them, and the
evidence set that approvals bind. The checks themselves are added by the later P1b-1 commits in this module.

Three sets are kept apart (SPEC section 8): A, the facts registered in the case that are relevant to the claim's core key
(entity, metric, dataset, split), whatever the claim cites; B, the facts the claim binds; C, the elements the claim cites.
B must be reachable from C. Removing a citation never removes a fact from A.
"""
from .canon import evidence_set_digest


def claim_core(claim):
    """(entity, metric, dataset, split) of a value statement, or None for any other claim (plan, free text, unusable slots)."""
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
