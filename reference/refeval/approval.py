"""Approvals, signatures and their bindings. Everything is recomputed from the frozen input.

Signature authenticity is NOT decided here: it is the abstract result of an outside verifier (trust boundary,
SPEC.md section 4). This module only decides whether an authentic signature applies to the current version.
"""
from . import vocab
from .canon import approval_core_digest

VALIDITY_ORDER = ("foreign_case", "withdrawn", "revoked", "target_mismatch", "below_min_spec", "rules_version_changed",
                  "expired", "invalidated", "impact_pending", "not_independent")
PROBLEM_CODE = {
    "foreign_case": "approval_foreign_case", "withdrawn": "approval_withdrawn", "revoked": "approval_revoked",
    "target_mismatch": "approval_target_mismatch", "below_min_spec": "approval_below_min_spec",
    "rules_version_changed": "approval_rules_version_changed", "expired": "approval_expired",
    "invalidated": "approval_invalidated", "impact_pending": "approval_impact_pending",
    "not_independent": "approval_not_independent"}


class Context:
    """Read-only view of what an approval is evaluated against. Built once by evaluate.py."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


def closure(eid, ctx):
    seen, todo = set(), [eid]
    while todo:
        cur = todo.pop()
        if cur in seen or cur not in ctx.elements:
            continue
        seen.add(cur)
        todo.extend(d["id"] for d in ctx.elements[cur]["depends_on"])
    return seen


def expected_ids(approval, ctx):
    """Ids an approval of this kind and subject must be bound to. 'claim:<id>' stands for the claim record itself."""
    kind, subject = approval["kind"], approval["subject"]
    if kind == "element":
        return closure(subject, ctx)
    if kind == "claim":
        claim = ctx.claims.get(subject)
        if claim is None:
            return set()
        ids = closure(claim["element_id"], ctx) | {"claim:" + subject}
        for ref in claim["cites"]:
            ids |= closure(ref, ctx)
        return ids
    if kind == "document":
        if subject != ctx.document["element_id"]:
            return set()
        ids = closure(subject, ctx) | {"claim:" + cid for cid in ctx.claims}
        for ref in ctx.document["includes"]:
            ids |= closure(ref, ctx)
        return ids
    joint = ctx.joints.get(subject)                          # kind == "joint"
    return set(joint["members"]) & set(ctx.elements) if joint else set()


def _judged(approval, eid, frm, to, ctx):
    """'covered', 'invalidates' or 'pending' for one changed element."""
    found = [j for j in ctx.judgements if j["approval_id"] == approval["approval_id"] and j["element_id"] == eid
             and j["from_digest"] == frm and j["to_digest"] == to]
    if any(j["outcome"] == "invalidates" for j in found):
        return "invalidates"
    need = vocab.LEVEL_RANK[approval["level"]]
    for j in found:
        if vocab.LEVEL_RANK[j["level"]] >= need and not (approval["level"] == "independent" and j["judged_by"] in ctx.authors):
            return "covered"
    return "pending"


def binding(approval, ctx):
    """How the approval's bound versions compare with the current ones: ok, tolerated, pending or invalidated."""
    bound = {b["id"]: b["digest"] for b in approval["bound"]}
    expected = expected_ids(approval, ctx)
    changes = []
    for eid in sorted(set(bound) | expected):
        frm = bound.get(eid)
        to = ctx.digest.get(eid) if eid in expected else None
        if frm != to:
            changes.append((eid, _judged(approval, eid, frm, to, ctx)))
    if any(s == "invalidates" for _, s in changes):
        return "invalidated", changes
    open_changes = [c for c in changes if c[1] == "pending"]
    if approval["kind"] == "joint":
        k = ctx.joints[approval["subject"]]["min_changed_members"] if approval["subject"] in ctx.joints else 1
        if not open_changes:
            return "ok", changes
        if len(open_changes) < k:
            return "tolerated", changes           # fewer simultaneous changes than the approval was given to tolerate
        return ("invalidated" if k >= 2 else "pending"), changes
    return ("pending" if open_changes else "ok"), changes


def signature_state(approval, bind_status, ctx):
    """(authenticity, applicability, details) of the approval's signature. Authenticity is the outside verifier's word."""
    sid = approval["signature_id"]
    if sid is None:
        return "none", "none", []
    sig = ctx.signatures[sid]
    authenticity = {"verified": "authentic", "failed": "not_authentic", "not_checked": "unverified"}[sig["verification"]]
    failing = []
    if sig["spec_version"] < ctx.min_spec or approval["spec_version"] < ctx.min_spec:
        failing.append("below_min_spec")
    if sig["signer"] != approval["approver"]:
        failing.append("signer_mismatch")
    if sig["signed_digest"] != approval_core_digest(approval):
        failing.append("signed_digest_mismatch")
    if approval["case_id"] != ctx.case_id:
        failing.append("wrong_case")
    if approval["target"] != ctx.target:
        failing.append("wrong_target")
    if bind_status in ("pending", "invalidated"):
        failing.append("stale_binding")
    return authenticity, (failing[0] if failing else "applies"), failing


def evaluate(approval, ctx):
    """Per-approval record: validity (state 3), binding, signature states (states 1 and 2) and the problem codes."""
    base = dict(validity="valid", binding="ok", problems=[], signature=dict(id=approval["signature_id"],
                authenticity="none", applicability="none"))
    if approval["case_id"] != ctx.case_id:
        base.update(validity="foreign_case", binding="not_evaluated", problems=["approval_foreign_case"])
        return base
    states = set()
    kinds = {r["kind"] for r in ctx.revocations if r["approval_id"] == approval["approval_id"]}
    if "withdrawn" in kinds:
        states.add("withdrawn")
    if "explicit_revocation" in kinds:
        states.add("revoked")
    if approval["target"] != ctx.target:
        states.add("target_mismatch")
    if approval["spec_version"] < ctx.min_spec:
        states.add("below_min_spec")
    if approval["rules_version"] != ctx.rules_version:
        states.add("rules_version_changed")
    if approval.get("expires_at") is not None and approval["expires_at"] <= ctx.now:
        states.add("expired")
    status, _ = binding(approval, ctx)
    if status == "invalidated":
        states.add("invalidated")
    elif status == "pending":
        states.add("impact_pending")
    if approval["level"] == "independent" and approval["approver"] in ctx.authors:
        states.add("not_independent")
    ordered = [s for s in VALIDITY_ORDER if s in states]
    problems = [PROBLEM_CODE[s] for s in ordered]
    authenticity, applicability, _ = signature_state(approval, status, ctx)
    if approval["signature_id"] is None:
        if approval["level"] == "independent":
            problems.append("approval_signature_missing")
    else:
        if authenticity == "unverified":
            problems.append("signature_unverified")
        elif authenticity == "not_authentic":
            problems.append("signature_not_authentic")
        if applicability != "applies":
            problems.append("signature_not_applicable")
    base.update(validity=ordered[0] if ordered else "valid", binding=status, problems=sorted(set(problems)),
                signature=dict(id=approval["signature_id"], authenticity=authenticity, applicability=applicability))
    return base
