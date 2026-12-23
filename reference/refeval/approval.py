"""Approvals, signatures and their bindings. Everything is recomputed from the frozen input.

Signature authenticity is NOT decided here: it is the abstract result of an outside verifier (trust boundary,
SPEC.md section 4). This module only decides whether an authentic signature applies to the current version.
"""
from . import vocab
from .canon import approval_core_digest, graph_digest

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

    def is_author(self, person):
        return person.casefold() in self.authors_cf


def closure(eid, ctx):
    seen, todo = set(), [eid]
    while todo:
        cur = todo.pop()
        if cur in seen or cur not in ctx.elements:
            continue
        seen.add(cur)
        todo.extend(d["id"] for d in ctx.elements[cur]["depends_on"])
    return seen


def claim_nodes(claim, ctx):
    ids = closure(claim["element_id"], ctx)
    for ref in claim["cites"]:
        ids |= closure(ref, ctx)
    return ids


def document_nodes(ctx):
    """Every element the submitted document stands on: the document, what it includes, and for EVERY claim the claim's
    element, its citations and all their transitive dependencies."""
    ids = closure(ctx.document["element_id"], ctx)
    for ref in ctx.document["includes"]:
        ids |= closure(ref, ctx)
    for claim in ctx.claims.values():
        ids |= claim_nodes(claim, ctx)
    return ids


def _edges(nodes, ctx):
    return [(n, d["id"]) for n in nodes for d in ctx.elements[n]["depends_on"]]


def expected_items(approval, ctx):
    """(items, own): id -> current digest of everything the approval must be bound to, and the ids that are the approval's
    own subject (a change of those can never be waved through by an impact judgement)."""
    kind, subject = approval["kind"], approval["subject"]
    items, own = {}, set()
    if kind == "element":
        nodes, own = closure(subject, ctx), {subject}
        graph = "graph:" + subject
    elif kind == "claim":
        claim = ctx.claims.get(subject)
        nodes = claim_nodes(claim, ctx) if claim else set()
        if claim:
            items["claim:" + subject] = ctx.digest["claim:" + subject]
            own = {claim["element_id"], "claim:" + subject}
        graph = "graph:" + subject
    elif kind == "document":
        doc = ctx.document["element_id"]
        nodes = document_nodes(ctx) if subject == doc else set()
        if subject == doc:
            items.update({"claim:" + cid: ctx.digest["claim:" + cid] for cid in ctx.claims})
            items["inventory:" + doc] = ctx.digest["inventory:" + doc]
            own = {doc, "inventory:" + doc}
        graph = "graph:" + subject
    else:                                                    # joint: the members and the definition itself
        joint = ctx.joints.get(subject)
        nodes = set(joint["members"]) & set(ctx.elements) if joint else set()
        if joint:
            items["joint:" + subject] = ctx.digest["joint:" + subject]
            own = {"joint:" + subject}
        graph = None
    items.update({n: ctx.digest[n] for n in nodes})
    if graph:
        items[graph] = graph_digest(_edges(nodes, ctx))
    return items, own


def _judged(approval, eid, frm, to, ctx, own):
    """'covered', 'invalidates' or 'pending' for one changed item. An own item can never be 'covered'."""
    found = [j for j in ctx.judgements if j["approval_id"] == approval["approval_id"] and j["element_id"] == eid
             and j["from_digest"] == frm and j["to_digest"] == to]
    if any(j["outcome"] == "invalidates" for j in found):
        return "invalidates"
    if eid in own:
        return "pending"
    need = vocab.LEVEL_RANK[approval["level"]]
    for j in found:
        if vocab.LEVEL_RANK[j["level"]] >= need and not (approval["level"] == "independent" and ctx.is_author(j["judged_by"])):
            return "covered"
    return "pending"


def _version_bad(item, ctx):
    """A bound version that does not exist for the element, or that the lineage contradicts."""
    element = ctx.elements.get(item["id"])
    if element is None:
        return False
    if item["version"] > element["version"]:
        return True
    return any(x["version"] == item["version"] and x["digest"] != item["digest"] for x in element.get("lineage", []))


def binding(approval, ctx):
    """(status, changes): ok, tolerated, pending or invalidated, and the changed items with their judgement state."""
    bound = {b["id"]: b for b in approval["bound"]}
    items, own = expected_items(approval, ctx)
    graph_id = next((i for i in set(bound) | set(items) if i.startswith("graph:")), None)
    changes, reach_changed, bad_version = [], False, False
    for eid in sorted((set(bound) | set(items)) - ({graph_id} if graph_id else set())):
        frm = bound[eid]["digest"] if eid in bound else None
        to = items.get(eid)
        if eid in bound and _version_bad(bound[eid], ctx):
            bad_version = True
        if frm is None or to is None:
            reach_changed = True
        if frm != to:
            changes.append((eid, _judged(approval, eid, frm, to, ctx, own)))
    if graph_id:
        frm = bound[graph_id]["digest"] if graph_id in bound else None
        to = items.get(graph_id)
        # a change of the relations between the SAME reachable ids is a change of its own; when ids come or go the id
        # changes above already have to be judged
        if frm != to and not reach_changed:
            changes.append((graph_id, _judged(approval, graph_id, frm, to, ctx, own)))
    if bad_version or any(s == "invalidates" for _, s in changes):
        return "invalidated", changes
    open_changes = [c for c in changes if c[1] == "pending"]
    if approval["kind"] == "joint":
        k = ctx.joints[approval["subject"]]["min_changed_members"] if approval["subject"] in ctx.joints else 1
        if not open_changes:
            return "ok", changes
        if any(eid in own for eid, _ in open_changes):
            return "pending", changes                         # the definition itself changed: no tolerance
        if len(open_changes) < k:
            return "tolerated", changes                       # fewer simultaneous changes than the approval tolerates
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
    base = dict(validity="valid", binding="ok", terminated=False, problems=[], signature=dict(id=approval["signature_id"],
                authenticity="none", applicability="none"))
    if approval["case_id"] != ctx.case_id:
        base.update(validity="foreign_case", binding="not_evaluated", problems=["approval_foreign_case"])
        return base
    states = set()
    aid = approval["approval_id"]
    kinds = {r["kind"] for r in ctx.revocations if r["approval_id"] == aid}
    if "withdrawn" in kinds:
        states.add("withdrawn")
    if "explicit_revocation" in kinds:
        states.add("revoked")
    if any(j["approval_id"] == aid and j["outcome"] == "invalidates" for j in ctx.judgements):
        states.add("invalidated")                              # an invalidation, once recorded, is final for this approval id
    terminated = bool(states)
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
    if approval["level"] == "independent" and ctx.is_author(approval["approver"]):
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
    base.update(validity=ordered[0] if ordered else "valid", binding=status, terminated=terminated,
                problems=sorted(set(problems)),
                signature=dict(id=approval["signature_id"], authenticity=authenticity, applicability=applicability))
    return base
