"""Approvals, signatures and their bindings. Everything is recomputed from the frozen input.

Signature authenticity is NOT decided here: it is the abstract result of an outside verifier (trust boundary,
SPEC.md section 4). This module only decides whether an authentic signature applies to the current version.
"""
from . import vocab
from .canon import approval_core_digest, edge_digest

VALIDITY_ORDER = ("foreign_case", "withdrawn", "revoked", "target_mismatch", "below_min_spec", "rules_version_changed",
                  "expired", "invalidated", "impact_pending", "predates_record", "record_order_unknown", "not_independent")
PROBLEM_CODE = {
    "foreign_case": "approval_foreign_case", "withdrawn": "approval_withdrawn", "revoked": "approval_revoked",
    "target_mismatch": "approval_target_mismatch", "below_min_spec": "approval_below_min_spec",
    "rules_version_changed": "approval_rules_version_changed", "expired": "approval_expired",
    "invalidated": "approval_invalidated", "impact_pending": "approval_impact_pending", "predates_record": "approval_predates_record", "record_order_unknown": "approval_record_order_unknown",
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


PSEUDO_VERSION = 1       # a pseudo id has no version history: its version is always 1


def edge_id(source, target):
    return f"edge:{source}>{target}"


def is_pseudo(item_id):
    return ":" in item_id


def pseudo_allowed(approval, item_id):
    """May an approval of this kind and subject carry this pseudo id? (Plain element ids are always allowed: an element that
    disappeared since the approval is a legitimate history.)"""
    kind, subject = approval["kind"], approval["subject"]
    if not is_pseudo(item_id):
        return True
    prefix, rest = item_id.split(":", 1)
    if prefix == "edge":
        return kind in ("element", "claim", "document")
    if prefix == "claim":
        return kind == "document" or (kind == "claim" and rest == subject)
    if prefix in ("inventory", "policy"):
        return kind == "document" and rest == subject
    if prefix == "joint":
        return kind == "joint" and rest == subject
    if prefix in ("numeric", "evidence_set"):                # the numbers of a claim and the evidence set they were checked in
        return kind == "document" or (kind == "claim" and rest == subject)
    if prefix == "rules":                                    # the rules the approval was given under: every approval carries it
        return True                                          # an id for another case simply never matches the current one
    if prefix == "authors":                                  # only an independent approval is given against an author set
        return approval["level"] == "independent" and rest == approval["case_id"]
    return False


def _edge_items(nodes, ctx):
    return {edge_id(n, d["id"]): edge_digest(n, d["id"]) for n in nodes for d in ctx.elements[n]["depends_on"]}


def expected_items(approval, ctx):
    """(items, own): id -> current digest of everything the approval must be bound to, and the ids that are the approval's
    own subject (a change of those can never be waved through by an impact judgement)."""
    kind, subject = approval["kind"], approval["subject"]
    items, own = {}, set()
    edges = True
    if kind == "element":
        nodes, own = closure(subject, ctx), {subject}
    elif kind == "claim":
        claim = ctx.claims.get(subject)
        nodes = claim_nodes(claim, ctx) if claim else set()
        if claim:
            numeric = {p + subject for p in ("numeric:", "evidence_set:")}
            items["claim:" + subject] = ctx.digest["claim:" + subject]
            items.update({k: ctx.digest[k] for k in numeric})
            own = {claim["element_id"], "claim:" + subject} | numeric
    elif kind == "document":
        doc = ctx.document["element_id"]
        nodes = document_nodes(ctx) if subject == doc else set()
        if subject == doc:
            items.update({"claim:" + cid: ctx.digest["claim:" + cid] for cid in ctx.claims})
            for prefix in ("inventory:", "policy:"):
                items[prefix + doc] = ctx.digest[prefix + doc]
            numeric = {p + cid for cid in ctx.claims for p in ("numeric:", "evidence_set:")}
            items.update({k: ctx.digest[k] for k in numeric})
            own = {doc, "inventory:" + doc, "policy:" + doc} | numeric
    else:                                                    # joint: the members and the definition itself
        joint = ctx.joints.get(subject)
        nodes, edges = (set(joint["members"]) & set(ctx.elements) if joint else set()), False
        if joint:
            items["joint:" + subject] = ctx.digest["joint:" + subject]
            own = {"joint:" + subject}
    rules_id = "rules:" + approval["case_id"]
    items[rules_id] = ctx.digest[rules_id]                   # every approval is given under a rules version and numeric rules
    own = own | {rules_id}
    if approval["level"] == "independent":                   # the author set the independence was judged against
        items["authors:" + approval["case_id"]] = ctx.digest["authors:" + approval["case_id"]]
        own = own | {"authors:" + approval["case_id"]}
    items.update({n: ctx.digest[n] for n in nodes})
    if edges:
        items.update(_edge_items(nodes, ctx))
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
    """A bound version that cannot be right: beyond the current one, the current version with other content (one id and
    one version with two contents), or contradicted by the lineage."""
    element = ctx.elements.get(item["id"])
    if element is None:
        return False
    if item["version"] > element["version"]:
        return True
    if item["version"] == element["version"]:
        return item["digest"] != ctx.digest[item["id"]]
    return any(x["version"] == item["version"] and x["digest"] != item["digest"] for x in element.get("lineage", []))


def scoped_records(approval, ctx):
    """The (time, holder) of every check record and evidence resolution in the scope of this approval: a claim approval, the records of
    its claim; a document approval, of every claim; others, none. The holder is the bound item that carries the record (the T element of a
    check, `evidence_set:<claim>` for a resolution). Records outside the scope never matter."""
    rows = ctx.record_time
    if approval["kind"] == "claim":
        return list(rows.get(approval["subject"], []))
    if approval["kind"] == "document" and approval["subject"] == ctx.document["element_id"]:
        return sorted(r for v in rows.values() for r in v)
    return []


def record_time(approval, ctx):
    """The latest time of a record in the scope of the approval (0 when there is none)."""
    return max((t for t, _ in scoped_records(approval, ctx)), default=0)


def record_order(approval, ctx):
    """'after' when a record in the scope is dated after the approval (it did not exist yet: the approval cannot have covered it),
    'unknown' when a record has the SAME time and the order cannot be verified, else 'ok'. The same time is ordered only by what the
    evaluator can check: the approval's own binding holds the item that carries the record with its CURRENT digest (the approval then
    covered that content). The order of arrays and the order of ids are never evidence of time."""
    state = "ok"
    bound = {b["id"]: b for b in approval["bound"]}
    for t, holder in scoped_records(approval, ctx):
        if t > approval["granted_at"]:
            return "after"
        if t == approval["granted_at"] and not (holder in bound and holder in ctx.digest and bound[holder].get("digest") == ctx.digest[holder]):
            state = "unknown"
    return state


def binding(approval, ctx):
    """(status, changes, why): ok, tolerated, pending or invalidated; the changed items with their judgement state; and, for
    'invalidated', why (judged_invalidates, bound_version_invalid, incomplete_joint_binding, combined_change)."""
    bound = {b["id"]: b for b in approval["bound"]}
    items, own = expected_items(approval, ctx)
    ids = set(bound) | set(items)
    changes, state_of, moved, bad_version = [], {}, set(), False
    for eid in sorted(i for i in ids if not i.startswith("edge:")):
        frm = bound[eid]["digest"] if eid in bound else None
        to = items.get(eid)
        if eid in bound and _version_bad(bound[eid], ctx):
            bad_version = True
        if frm != to:
            state_of[eid] = _judged(approval, eid, frm, to, ctx, own)
            changes.append((eid, state_of[eid]))
            if (frm is None or to is None) and not is_pseudo(eid):
                moved.add(eid)                                   # an element that came into or went out of the evaluation
    for eid in sorted(i for i in ids if i.startswith("edge:")):
        frm = bound[eid]["digest"] if eid in bound else None
        to = items.get(eid)
        if frm == to:
            continue
        state = _judged(approval, eid, frm, to, ctx, own)
        if state == "pending":
            source, target = eid[5:].split(">", 1)
            ends = [x for x in (source, target) if x in moved]
            # an edge that touches an element which came or went is explained by that element's (covered) judgement;
            # an edge between elements that were there all along needs a judgement of its own
            if ends and all(state_of.get(x) == "covered" for x in ends):
                state = "covered"
        changes.append((eid, state))
    why = None
    if approval["kind"] == "joint" and approval["subject"] in ctx.joints:
        key = "joint:" + approval["subject"]
        if key in bound and bound[key]["digest"] == items.get(key):
            if [m for m in ctx.joints[approval["subject"]]["members"] if m in ctx.elements and m not in bound]:
                why = "incomplete_joint_binding"           # the definition is the approved one but members were never bound
    if why is None and bad_version:
        why = "bound_version_invalid"
    if why is None and any(s == "invalidates" for _, s in changes):
        why = "judged_invalidates"
    if why:
        return "invalidated", changes, why
    open_changes = [c for c in changes if c[1] == "pending"]
    if approval["kind"] == "joint":
        k = ctx.joints[approval["subject"]]["min_changed_members"] if approval["subject"] in ctx.joints else 1
        if not open_changes:
            return "ok", changes, None
        if any(eid in own for eid, _ in open_changes):
            return "pending", changes, None                   # the definition itself changed: no tolerance
        if len(open_changes) < k:
            return "tolerated", changes, None                 # fewer simultaneous changes than the approval tolerates
        return ("invalidated", changes, "combined_change") if k >= 2 else ("pending", changes, None)
    return ("pending" if open_changes else "ok"), changes, None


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
    base = dict(validity="valid", binding="ok", terminated=False, binding_defect=None, invalidation_basis=None, problems=[], signature=dict(id=approval["signature_id"],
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
    if "invalidated_by_combined_change" in kinds:
        states.add("invalidated")                              # a recorded combined-change invalidation is final as well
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
    status, _, why = binding(approval, ctx)
    if status == "invalidated":
        states.add("invalidated")
    elif status == "pending":
        states.add("impact_pending")
    order = record_order(approval, ctx)
    if order == "after":
        states.add("predates_record")                           # it covers a check or a resolution that did not exist yet when it was given
    elif order == "unknown":
        states.add("record_order_unknown")                      # the same time and no verifiable order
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
    basis = "recorded" if terminated else ("current_state" if status == "invalidated" and why == "combined_change" else
                                           "record_defect" if status == "invalidated" else None)
    base.update(validity=ordered[0] if ordered else "valid", binding=status, terminated=terminated,
                binding_defect=why if status == "invalidated" and why in ("incomplete_joint_binding", "bound_version_invalid") else None,
                invalidation_basis=basis,
                problems=sorted(set(problems)),
                signature=dict(id=approval["signature_id"], authenticity=authenticity, applicability=applicability))
    return base
