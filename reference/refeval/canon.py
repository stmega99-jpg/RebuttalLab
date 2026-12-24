"""Canonical bytes and digests of the reference evaluator (format defined in SPEC.md section 3).

The format: JSON with sorted keys, separators (",", ":"), non-ASCII kept, NaN refused, UTF-8, SHA-256 in lower-case hex.
Floats never occur in an input (schema.py refuses them), so no number formatting is involved.
"""
import hashlib
import json


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def element_digest(kind, content):
    """The digest an element's content must have (kind and content only; ids, versions and dependencies are separate)."""
    return digest({"kind": kind, "content": content})


def approval_core_digest(approval):
    """What a signature covers: the approval record without its own signature reference. `bound` and `judgment_for` are sets: they
    are put in a fixed order first, so that writing the same approval with its rows in another order is the same approval (P1-14)."""
    core = {k: v for k, v in approval.items() if k != "signature_id"}
    core["bound"] = sorted(core["bound"], key=lambda b: (b["id"], b["version"], b["digest"]))
    if "judgment_for" in core:
        core["judgment_for"] = sorted(core["judgment_for"])
    return digest(core)


def inventory_digest(entries):
    """Digest of the normalized artifact inventory: entries (name, element_id, digest) in a fixed order, so that a pure
    reordering is the same inventory and any change of a name, a reference or a digest is a different one."""
    rows = sorted(({"name": e["name"], "element_id": e["element_id"], "digest": e["digest"]} for e in entries),
                  key=lambda r: (r["name"], r["element_id"], r["digest"]))
    return digest({"inventory": rows})


def edge_digest(source, target):
    """The digest of one dependency edge (an edge is bound by its two ids only; versions and digests are not part of it)."""
    return digest({"edge": [source, target]})


def joint_digest(joint, rules_version):
    """What an approval of a joint condition fixes: id, rule, parameters, members (in order), threshold, approval need and
    the rules version."""
    return digest({"id": joint["id"], "rule": joint["rule"], "params": joint["params"], "members": list(joint["members"]),
                   "requires_approval": joint["requires_approval"], "min_changed_members": joint["min_changed_members"],
                   "rules_version": rules_version})


def same_json(a, b):
    """Equality of JSON values that keeps true and 1 (and false and 0) apart, at any depth."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_json(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same_json(x, y) for x, y in zip(a, b))
    return a == b


def policy_digest(mode, min_spec_version, elements, joints, rules_version, claim_needs):
    """What decides WHICH approvals are required and under which minimum format: the operating mode, the minimum accepted
    approval format, the elements that need an approval, every joint condition (whole definition, so that deleting or
    weakening one is a change), and for every claim whether it needs an approval of its own and which human judgements it
    needs. `claim_needs` is derived by the evaluator from the claim records, never read from the input as a flag:
    [(claim_id, requires_approval, [judgement names])]."""
    return digest({"mode": mode, "min_spec_version": min_spec_version,
                   "elements_requiring_approval": sorted(e["id"] for e in elements if e.get("requires_approval") is True),
                   "joint_conditions": sorted(({"id": j["id"], "definition": joint_digest(j, rules_version)} for j in joints),
                                              key=lambda r: r["id"]),
                   "claims": sorted(({"claim_id": c, "requires_approval": bool(r), "judgments": sorted(js)} for c, r, js in claim_needs),
                                    key=lambda r: r["claim_id"])})


def authors_digest(authors):
    """The author set an independent approval was given against: person ids with case folded, each once, in a fixed order.
    A reordering of the list is the same set; adding or removing a person is a different one."""
    return digest({"authors": sorted({a.casefold() for a in authors})})


def claim_digest(claim):
    """The claim record without what is bound by its own pseudo ids: the rendering, the numeric bindings and the free-text class
    (those are covered by numeric:<claim>)."""
    return digest({k: v for k, v in claim.items() if k not in ("rendering", "numeric_bindings", "free_text_class")})


def numeric_digest(claim, bound_fact_digests):
    """What numeric:<claim> fixes: the rendering, the bindings, the free-text class and the digests of the facts they point at
    (the facts are looked up by the evaluator; a missing fact is recorded as null). Version numbers are not part of it: a fact
    that is edited and edited back is the fact it was."""
    rows = [dict(b, source={k: v for k, v in b["source"].items() if k != "version"}) for b in claim.get("numeric_bindings", [])]
    return digest({"numeric": {"rendering": claim.get("rendering"), "numeric_bindings": rows,
                               "free_text_class": claim.get("free_text_class"), "facts": bound_fact_digests}})


def rules_digest(rules_version, numeric_version, evaluator_version):
    """What rules:<case> fixes: the rule sets that gave the approval its meaning. The trusted minimum is outside input and is
    not part of it (it only decides whether the rules version may be used at all)."""
    return digest({"rules": {"rules_version": rules_version, "numeric_rules": numeric_version, "evaluator": evaluator_version}})


def evidence_set_digest(core, facts, register, resolutions):
    """What evidence_set:<claim> fixes: the relevant facts (reference and digest), the register rows and the resolutions of the
    claim's core key (entity, metric, dataset, split), so that adding, changing, retiring or correcting any of them changes it."""
    return digest({"evidence_set": {
        "core": core, "facts": sorted([f.eid, f.id, f.digest] for f in facts),
        "register": sorted([r["element_id"], r["fact_id"], r["fact_digest"], r["identity_digest"], r["value_digest"]] for r in register),
        "resolutions": sorted(([r["resolution_id"], r["kind"], r["reason"], r["recorded_by"], r["at"], r["target"], r["corrected_to"]]
                               for r in resolutions), key=lambda row: row[0])}})
