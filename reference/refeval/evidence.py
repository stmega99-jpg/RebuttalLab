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
