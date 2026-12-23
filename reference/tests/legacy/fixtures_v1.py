"""Builders for synthetic frozen inputs. Test-only helper; it never decides an expected result.

Expected results are written by hand in the tests. The helper only assembles inputs (digests included) so that a case
can be changed in one controlled way, and approvals can be created before or after a change.
"""
import copy
import re

from refeval.p1a.canon import approval_core_digest, digest, element_digest
from refeval.p1a import science
from refeval.p1a.canon import authors_digest, edge_digest, inventory_digest, joint_digest, policy_digest

NOW = 1000
GRANTED = 500
VALUE_TEXT = "The accuracy of ours was 74.8 on the example-set test split."
SLOTS = dict(metric="accuracy", entity="ours", value={"decimal": "74.84", "places": 1}, dataset="example-set", split="test")


def attr(state, value=None, **extra):
    out = {"declaration": state}
    if value is not None:
        out["value"] = value
    out.update(extra)
    return out


def descriptive_attributes():
    return {
        "estimand": attr("declared", "proportion"), "population": attr("declared", "sample"),
        "comparator": attr("not_applicable", basis="no comparison is made"),
        "inference_mode": attr("declared", "descriptive_only"),
        "multiplicity": attr("not_applicable", basis="no test is made"),
        "design": attr("not_applicable", basis="no causal statement"),
        "evidence_basis": attr("declared", "own_experiment"),
    }


class Case:
    """A mutable synthetic case. `finish()` returns an independent deep copy of the frozen input."""

    def __init__(self, mode="self_confirmed"):
        self.inp = dict(
            schema="refeval-input/1", case_id="CASE-A", target=dict(venue="V1", submission_version="SUB-1"),
            authors=["P-author"], mode=mode, evaluation_time=NOW,
            rules=dict(rules_version="ref-rules-1", min_spec_version=2, trusted_min_spec_version=2), elements=[],
            document=dict(element_id="D1", includes=["C1", "E1", "S1", "R1", "X1"]),
            claims=[], approvals=[], signatures=[], artifact_inventory=[], joint_conditions=[],
            impact_judgements=[], revocation_history=[], warnings=[])
        self.keep_inventory = False
        self.add("E1", "E", dict(metric="accuracy", dataset="example-set", split="test", value="74.84"))
        self.add("S1", "S", dict(title="Example study", finding="Example A report an accuracy of 74.8%."))
        self.add("R1", "R", dict(metric="accuracy", dataset="example-set", split="test", request="Please report the accuracy."))
        self.add("X1", "X", dict(scope="example-set test split"))
        self.add("U1", "X", dict(note="unrelated exploration, not part of the document"))
        self.add("T1", "T", dict(note="log reference"))
        self.add("C1", "C", dict(text=VALUE_TEXT), deps=["E1", "S1"])
        self.add("D1", "D", dict(text=VALUE_TEXT), deps=["C1"])
        self.inp["claims"].append(dict(
            claim_id="CL1", element_id="C1", claim_types=["descriptive_estimate"], rules_required=[], cites=["E1", "S1"],
            attributes=descriptive_attributes(), rendering=dict(template_id="value_statement", slots=copy.deepcopy(SLOTS), text=VALUE_TEXT)))
        self.inp["joint_conditions"].append(dict(id="J1", members=["E1", "R1"], rule="equal_field", params=dict(field="metric"),
                                                 requires_approval=False, min_changed_members=1))

    # ---- elements
    def el(self, eid):
        return next(e for e in self.inp["elements"] if e["id"] == eid)

    def add(self, eid, kind, content, deps=()):
        self.inp["elements"].append(dict(id=eid, kind=kind, version=1, content=copy.deepcopy(content),
                                         content_digest=element_digest(kind, content), depends_on=[]))
        for d in deps:
            self.depend(eid, d)

    def depend(self, eid, dep):
        target = self.el(dep)
        self.el(eid)["depends_on"].append(dict(id=dep, version=target["version"], digest=target["content_digest"]))

    def set_content(self, eid, content):
        e = self.el(eid)
        e["content"] = copy.deepcopy(content)
        e["version"] += 1
        e["content_digest"] = element_digest(e["kind"], e["content"])

    def refresh_deps(self):
        for e in self.inp["elements"]:
            for d in e["depends_on"]:
                t = self.el(d["id"])
                d["version"], d["digest"] = t["version"], t["content_digest"]

    def claim(self, cid="CL1"):
        return next(c for c in self.inp["claims"] if c["claim_id"] == cid)

    # ---- approvals
    def closure(self, eid):
        seen, todo = set(), [eid]
        while todo:
            cur = todo.pop()
            if cur not in seen and any(e["id"] == cur for e in self.inp["elements"]):
                seen.add(cur)
                todo += [d["id"] for d in self.el(cur)["depends_on"]]
        return seen

    def doc_nodes(self):
        ids = self.closure(self.inp["document"]["element_id"])
        for ref in self.inp["document"]["includes"]:
            ids |= self.closure(ref)
        for c in self.inp["claims"]:
            ids |= self.closure(c["element_id"])
            for ref in c["cites"]:
                ids |= self.closure(ref)
        return ids

    def current_inventory(self):
        if self.keep_inventory:
            return self.inp["artifact_inventory"]
        return [dict(name="response.md", element_id="D1", digest=element_digest("D", self.el("D1")["content"]))]

    def set_inventory(self, entries):
        """Fix the inventory by hand (it is then no longer synchronised with D1 at finish())."""
        self.inp["artifact_inventory"] = copy.deepcopy(entries)
        self.keep_inventory = True

    def claim_needs(self):
        """[(claim id, needs its own approval, judgements it needs)] derived from the claim records, as the evaluator does."""
        elements = {e["id"]: e for e in self.inp["elements"]}
        needs = []
        for c in self.inp["claims"]:
            judgments = science.evaluate_claim(c, elements)[1]
            needs.append((c["claim_id"], self.inp["mode"] == "independent" or bool(judgments), judgments))
        return needs

    def policy_digest(self):
        return policy_digest(self.inp["mode"], self.inp["rules"]["min_spec_version"], self.inp["elements"],
                             self.inp["joint_conditions"], self.inp["rules"]["rules_version"], self.claim_needs())

    def bound_for(self, kind, subject, level="self"):
        """What an approval given NOW is bound to (the same normalisation as SPEC.md section 6)."""
        items, edges = {}, True
        if kind == "element":
            nodes = self.closure(subject)
        elif kind == "claim":
            c = self.claim(subject)
            nodes = self.closure(c["element_id"])
            for ref in c["cites"]:
                nodes |= self.closure(ref)
            items["claim:" + subject] = (1, digest(c))
        elif kind == "document":
            nodes = self.doc_nodes()
            for c in self.inp["claims"]:
                items["claim:" + c["claim_id"]] = (1, digest(c))
            items["inventory:" + subject] = (1, inventory_digest(self.current_inventory()))
            items["policy:" + subject] = (1, self.policy_digest())
        else:
            j = next(j for j in self.inp["joint_conditions"] if j["id"] == subject)
            nodes, edges = {m for m in j["members"] if any(e["id"] == m for e in self.inp["elements"])}, False
            items["joint:" + subject] = (1, joint_digest(j, self.inp["rules"]["rules_version"]))
        if level == "independent":
            items["authors:" + self.inp["case_id"]] = (1, authors_digest(self.inp["authors"]))
        for i in nodes:
            items[i] = (self.el(i)["version"], element_digest(self.el(i)["kind"], self.el(i)["content"]))
        if edges:
            for n in nodes:
                for d in self.el(n)["depends_on"]:
                    items[f"edge:{n}>{d['id']}"] = (1, edge_digest(n, d["id"]))
        return [dict(id=i, version=v, digest=d) for i, (v, d) in sorted(items.items())]

    def edge(self, source, target):
        """The id and digest of one dependency edge, as an impact judgement names it."""
        return f"edge:{source}>{target}", edge_digest(source, target)

    def approve(self, kind, subject, approval_id, level="self", approver="P-author", signed=None, spec=2, granted_at=GRANTED,
                verification="verified", **extra):
        """Add an approval bound to the CURRENT versions (and a signature over it when signed)."""
        a = dict(approval_id=approval_id, case_id="CASE-A", target=dict(venue="V1", submission_version="SUB-1"), kind=kind,
                 subject=subject, level=level, approver=approver, granted_at=granted_at, rules_version="ref-rules-1",
                 spec_version=spec, bound=self.bound_for(kind, subject, level), signature_id=None)
        a.update(extra)
        signed = (level == "independent") if signed is None else signed
        if signed:
            a["signature_id"] = "SIG-" + approval_id
        self.inp["approvals"].append(a)
        if signed:
            self.inp["signatures"].append(dict(signature_id=a["signature_id"], signer=approver,
                                               signed_digest=approval_core_digest(a), spec_version=spec, verification=verification))
        return a

    def approval(self, approval_id):
        return next(a for a in self.inp["approvals"] if a["approval_id"] == approval_id)

    def signature(self, approval_id):
        return next(s for s in self.inp["signatures"] if s["signature_id"] == "SIG-" + approval_id)

    def resign(self, approval_id):
        """Bring the signature of an approval back in step with its record (after a deliberate change of the record)."""
        self.signature(approval_id)["signed_digest"] = approval_core_digest(self.approval(approval_id))

    def judge(self, approval_id, element_id, frm, to, outcome="no_impact", by="P-rev", level="independent", at=700, jid=None):
        self.inp["impact_judgements"].append(dict(
            judgement_id=jid or "J-" + re.sub(r"[^A-Za-z0-9._-]", "-", f"{approval_id}-{element_id}") + f"-{len(self.inp['impact_judgements'])}", approval_id=approval_id,
            element_id=element_id, from_digest=frm, to_digest=to, outcome=outcome, judged_by=by, level=level, at=at))

    def revoke(self, approval_id, kind, at=700, by="P-author"):
        self.inp["revocation_history"].append(dict(record_id=f"REV-{approval_id}-{kind}", approval_id=approval_id, kind=kind, by=by, at=at))

    def warn(self, wid="W1", severity="critical", raised_at=900, resolved_at=None, resolved_by=None):
        self.inp["warnings"].append(dict(warning_id=wid, severity=severity, raised_at=raised_at, resolved_at=resolved_at,
                                         resolved_by=resolved_by))

    def standard_approvals(self):
        """The approvals that make the base case ready in its mode."""
        if self.inp["mode"] == "self_confirmed":
            self.approve("document", "D1", "AP-doc")
        else:
            self.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
            self.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev")
        return self

    # ---- output
    def sync_inventory(self):
        self.keep_inventory = False
        self.inp["artifact_inventory"] = self.current_inventory()

    def finish(self):
        if not self.keep_inventory:
            self.sync_inventory()
        return copy.deepcopy(self.inp)


def ready_case(mode="self_confirmed"):
    return Case(mode).standard_approvals()
