"""Builders for synthetic frozen inputs. Test-only helper; it never decides an expected result.

Expected results are written by hand in the tests. The helper only assembles inputs (digests included) so that a case
can be changed in one controlled way, and approvals can be created before or after a change.
"""
import copy
import re

from refeval import approval_core_digest, digest, element_digest
from refeval import evidence, science
from refeval import facts as factlib
from refeval.canon import (authors_digest, claim_digest, edge_digest, inventory_digest, joint_digest, numeric_digest, policy_digest,
                           rules_digest)
from refeval.vocab import EVALUATOR_VERSION, NUMERIC_RULES_VERSION

import contextlib

ORIGINAL_EDITS = False        # see original_edits()
NOW = 1000
GRANTED = 500
RULES = "ref-rules-2"
VALUE_TEXT = "The accuracy of ours was 74.8% on the example-set test split."
SLOTS = dict(metric="accuracy", entity="ours", value={"decimal": "74.84", "places": 1, "display_unit": "percent"},
             dataset="example-set", split="test")


def cond(value):
    """A condition as the schema states it. Shorthand for the tests: "unknown" and "not_applicable" are the two states, any other
    string is a concrete identifier (kind value). A dict is taken as it is, so that a test can also build a malformed one."""
    if isinstance(value, dict):
        return value
    if value in ("unknown", "not_applicable"):
        return dict(kind=value, id=None)
    return dict(kind="value", id=value)


def base_fact(fact_id="F1", value="74.84", run_id="RUN-1", seed=1, value_object=None, **over):
    """One E fact: accuracy of ours on the example-set test split, printed as a rounded percent value."""
    fact = dict(
        fact_id=fact_id, entity="ours", metric="accuracy", metric_variant="standard", class_name=None, positive_class=None,
        aggregation="single", dataset="example-set", dataset_version=cond("not_applicable"), split="test", setting=cond("not_applicable"),
        population_id=cond("not_applicable"), time_id=cond("not_applicable"),
        value=value_object or dict(original_string=value, scale="percent", exactness="rounded", rounding="nearest_even"),
        observed_counts=None, n_eval=None,
        run=dict(run_id=run_id, seed=seed, protocol_id="PROT-1", statistic_role="single_run", group_id=None, k=None))
    fact.update(over)
    for key in ("dataset_version", "setting", "population_id", "time_id"):
        fact[key] = cond(fact[key])
    if fact["metric_variant"] == "binary" and "positive_class" not in over:
        fact["positive_class"] = "pos"
    return fact


@contextlib.contextmanager
def original_edits():
    """Build a control the way P1a built it: an edit of the evidence VALUE really changes the fact, and nobody updates the claim's
    binding. (The default construction keeps every control's purpose by editing a part of the element no number depends on; the twin
    built inside this context is the original input, which the v2 evaluator must refuse for the new reason.)"""
    global ORIGINAL_EDITS
    ORIGINAL_EDITS = True
    try:
        yield
    finally:
        ORIGINAL_EDITS = False


def attr(state, value=None, **extra):
    out = {"declaration": state}
    if value is not None:
        out["value"] = value
    out.update(extra)
    return out


def s_fact(fact_id="FS1", value="74.84", source_kind="primary_text", check=None, **over):
    """One S fact: the same statistic as base_fact, reported in a publication (study STUDY-1, Table-2)."""
    fact = base_fact(fact_id, value)
    del fact["run"]
    fact["source"] = dict(study_id="STUDY-1", source_version="V1", locator="Table-2", statistic_role="single_run", source_kind=source_kind,
                          group_id=None, k=None, cited_primary=None)
    fact["source_check"] = check or dict(check_state="not_checked", check_element=None, checked_by=None, checked_version=None)
    fact.update(over)
    for key in ("dataset_version", "setting", "population_id", "time_id"):
        fact[key] = cond(fact[key])
    return fact


def span(claim_id, text, start, end):
    """A claim span of a document text (code point positions) with the digest of the text it covers."""
    return dict(claim_id=claim_id, start=start, end=end, text_digest=digest({"text": text[start:end]}))


def procedural_attributes():
    """The frame of a procedural_report: only population and evidence_basis apply."""
    na = lambda why: attr("not_applicable", basis=why)
    return {"estimand": na("no estimate is made"), "population": attr("declared", "sample"), "comparator": na("no comparison"),
            "inference_mode": na("no inference"), "multiplicity": na("no test"), "design": na("no causal statement"),
            "evidence_basis": attr("declared", "own_experiment")}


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
            schema="refeval-input/3", case_id="CASE-A", target=dict(venue="V1", submission_version="SUB-1"),
            authors=["P-author"], mode=mode, evaluation_time=NOW,
            rules=dict(rules_version=RULES, min_spec_version=2, trusted_min_spec_version=2, trusted_min_rules_version=RULES),
            elements=[], trusted_evidence_register=[], evidence_resolutions=[],
            document=dict(element_id="D1", includes=["C1", "E1", "S1", "R1", "X1"]),
            claims=[], approvals=[], signatures=[], artifact_inventory=[], joint_conditions=[],
            impact_judgements=[], revocation_history=[], warnings=[])
        self.keep_inventory = False
        self.reg_log = {}
        self.add("E1", "E", dict(facts=[base_fact()]))
        self.add("S1", "S", dict(title="Example study", finding="Example A report an accuracy of 74.8%."))
        self.add("R1", "R", dict(metric="accuracy", dataset="example-set", split="test", request="Please report the accuracy."))
        self.add("X1", "X", dict(scope="example-set test split"))
        self.add("U1", "X", dict(note="unrelated exploration, not part of the document"))
        self.add("T1", "T", dict(note="log reference"))
        self.add("C1", "C", dict(text=VALUE_TEXT), deps=["E1", "S1"])
        self.add("D1", "D", self.doc_content(VALUE_TEXT), deps=["C1"])
        self.inp["claims"].append(dict(
            claim_id="CL1", element_id="C1", claim_types=["descriptive_estimate"], rules_required=[], cites=["E1", "S1"],
            attributes=descriptive_attributes(), rendering=dict(template_id="value_statement", slots=copy.deepcopy(SLOTS), text=VALUE_TEXT),
            numeric_bindings=[]))
        self.bind("CL1", "E1", "F1")
        self.inp["joint_conditions"].append(dict(id="J1", members=["E1", "R1"], rule="equal_field",
                                                 params=dict(field="metric", resolvers=dict(E1="F1")),
                                                 requires_approval=False, min_changed_members=1))

    # ---- elements
    def el(self, eid):
        return next(e for e in self.inp["elements"] if e["id"] == eid)

    def add(self, eid, kind, content, deps=()):
        if kind in ("E", "S") and "facts" not in content and set(content) & {"metric", "dataset", "split", "value"}:
            flat = {k: content[k] for k in ("metric", "dataset", "split") if k in content}      # the P1a flat form of an evidence record
            content = dict({k: v for k, v in content.items() if k not in ("metric", "dataset", "split", "value")},
                           facts=[base_fact("F-" + eid, value=content.get("value", "74.84"), run_id="RUN-" + eid, **flat)])
        self.inp["elements"].append(dict(id=eid, kind=kind, version=1, content=copy.deepcopy(content),
                                         content_digest=element_digest(kind, content), depends_on=[]))
        for d in deps:
            self.depend(eid, d)
        self.log_register()

    # ---- evidence: facts, register, bindings
    @staticmethod
    def doc_content(text, note=None):
        """Content of the final document: its text and the claim span that covers the whole text."""
        out = dict(text=text, claim_spans=[dict(claim_id="CL1", start=0, end=len(text), text_digest=digest({"text": text}))])
        if note is not None:
            out["note"] = note
        return out

    def facts(self):
        return factlib.collect({e["id"]: e for e in self.inp["elements"]})

    def log_register(self):
        """The trusted register only grows: every (element, fact, version) ever seen stays, with its digests."""
        for f in self.facts():
            self.reg_log.setdefault((f.eid, f.id, f.version), dict(
                element_id=f.eid, fact_id=f.id, version=f.version, fact_digest=f.digest, identity_digest=f.identity_digest(),
                value_digest=f.value_digest(), core=evidence.core_dict(f.core)))

    def register(self):
        if getattr(self, "register_override", None) is not None:
            return copy.deepcopy(self.register_override)
        self.log_register()
        return [self.reg_log[k] for k in sorted(self.reg_log)]

    def bind(self, claim_id, element_id, fact_id, slot="value", conversion="identity", basis="value"):
        """Bind a slot of a claim to the CURRENT version of a fact (replaces an earlier binding of the slot)."""
        c = self.claim(claim_id)
        f = next(f for f in self.facts() if f.eid == element_id and f.id == fact_id)
        c["numeric_bindings"] = [b for b in c["numeric_bindings"] if b["slot"] != slot] + [dict(
            slot=slot, source=dict(element_id=element_id, fact_id=fact_id, version=f.version, fact_digest=f.digest),
            scale_conversion=conversion, basis=basis)]

    ROLE_OF_KIND = dict(primary_text="original_report", secondary_citation="secondary_report", author_summary="author_summary",
                        figure_reading="figure_reading")

    def literature(self, kind="primary_text", checked=True, outcome="agrees", checked_by="P-rev", value="74.84", record=None, cite_check=True,
                   role=None, cited_primary=None):
        """The claim now reports a published value: S1 holds the S fact FS1 (and T1 the recorded check of it), the claim is a
        literature_report bound to FS1 and quotes it as the original study's. The checker is not an author unless said so."""
        check = dict(check_state="checked", check_element="T1", checked_by=checked_by, checked_version=1) if checked else None
        fact = s_fact(value=value, source_kind=kind, check=check)
        fact["source"]["cited_primary"] = cited_primary
        s1 = self.el("S1")
        s1["content"] = dict(title="Example study", facts=[fact])
        s1["content_digest"] = element_digest("S", s1["content"])
        t1 = self.el("T1")
        f = self.facts()[-1] if False else next(x for x in self.facts() if x.id == "FS1")
        t1["content"] = dict(check=record or dict(fact=dict(element_id="S1", fact_id="FS1", fact_digest=f.digest),
                                                  source=dict(study_id="STUDY-1", source_version="V1", locator="Table-2"),
                                                  checked_by=checked_by, checked_at=400, outcome=outcome))
        t1["content_digest"] = element_digest("T", t1["content"])
        self.reg_log = {}
        self.log_register()
        claim = self.claim()
        claim["cites"] = ["S1"] + (["T1"] if cite_check else [])
        claim["claim_types"] = ["literature_report"]
        claim["attributes"] = dict(procedural_attributes(), evidence_basis=attr("declared", "literature"))
        role = role or self.ROLE_OF_KIND[kind]
        claim["rendering"]["slots"]["source_role"] = role
        from refeval.render import ROLE_PHRASE
        text = VALUE_TEXT[:-1] + ROLE_PHRASE[role] + "."
        claim["rendering"]["text"] = text
        self.set_content("C1", dict(text=text))
        self.set_content("D1", self.doc_content(text))
        self.refresh_deps()
        self.bind("CL1", "S1", "FS1")
        return self

    def primary_ref(self, eid, fact_id):
        """A cited_primary reference to the CURRENT version and digest of a fact."""
        f = next(f for f in self.facts() if f.eid == eid and f.id == fact_id)
        return dict(element_id=eid, fact_id=fact_id, version=f.version, fact_digest=f.digest)

    def reset_fact(self, **over):
        """Build E1 with another fact from the start (version 1, a fresh register): a case that never had the old fact."""
        e = self.el("E1")
        e["content"] = dict(facts=[base_fact(**over)])
        e["content_digest"] = element_digest("E", e["content"])
        e["version"] = 1
        self.reg_log = {}
        self.log_register()
        self.refresh_deps()
        self.rebind()

    def rebind(self):
        """Bring every binding to the current version and digest of its fact (what an author does after editing a fact)."""
        by_ref = {(f.eid, f.id): f for f in self.facts()}
        for c in self.inp["claims"]:
            for b in c.get("numeric_bindings", []):
                f = by_ref.get((b["source"]["element_id"], b["source"]["fact_id"]))
                if f is not None:
                    b["source"].update(version=f.version, fact_digest=f.digest)

    def translate_legacy_content(self, eid, content):
        """The P1a controls edit an evidence element with flat keys (value, metric, dataset, split). In a v2 input those keys are
        reserved: the edit is applied to the first fact instead. `value` is mapped to the plain key recorded_value (a change of the
        element that no displayed number depends on; a real change of a fact is built with set_fact), the others to the fact field of the same name."""
        flat = {k: content[k] for k in ("value", "metric", "dataset", "split") if k in content}
        content = {k: v for k, v in content.items() if k not in flat}
        if not flat or self.el(eid)["kind"] not in ("E", "S"):
            return dict(content, **flat)
        content = copy.deepcopy(content)
        facts_ = content.setdefault("facts", copy.deepcopy(self.el(eid)["content"].get("facts", [])))
        for k, v in flat.items():
            if k == "value" and ORIGINAL_EDITS and facts_:
                facts_[0]["value"] = dict(facts_[0]["value"], original_string=v)
            elif k == "value":
                content["recorded_value"] = v                        # a change of the element that no number depends on
            elif facts_:
                facts_[0][k] = v
                if k == "metric":
                    facts_[0]["metric_variant"] = "standard" if v == "accuracy" else "macro"
        return content

    def depend(self, eid, dep):
        target = self.el(dep)
        self.el(eid)["depends_on"].append(dict(id=dep, version=target["version"], digest=target["content_digest"]))

    def set_content(self, eid, content, rebind=True):
        e = self.el(eid)
        content = self.translate_legacy_content(eid, content)
        if e["kind"] == "D" and "text" in content and "claim_spans" not in content:
            content = dict(content, **self.doc_content(content["text"]))
        e["content"] = copy.deepcopy(content)
        e["version"] += 1
        e["content_digest"] = element_digest(e["kind"], e["content"])
        self.log_register()
        if rebind and not ORIGINAL_EDITS:
            self.rebind()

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

    def claim_items(self, claim):
        """numeric:<claim> and evidence_set:<claim>, as the evaluator defines them (SPEC sections 6 and 8)."""
        by_ref = {(f.eid, f.id): f for f in self.facts()}
        bound = [None if (f := by_ref.get((b["source"]["element_id"], b["source"]["fact_id"]))) is None else f.digest
                 for b in claim.get("numeric_bindings", [])]
        cid = claim["claim_id"]
        return {"numeric:" + cid: (1, numeric_digest(claim, bound)),
                "evidence_set:" + cid: (1, evidence.set_digest(evidence.claim_core(claim, by_ref), self.facts(), evidence.trusted_register(self.register())[2],
                                                               self.inp["evidence_resolutions"]))}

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
            items["claim:" + subject] = (1, claim_digest(c))
            items.update(self.claim_items(c))
        elif kind == "document":
            nodes = self.doc_nodes()
            for c in self.inp["claims"]:
                items["claim:" + c["claim_id"]] = (1, claim_digest(c))
                items.update(self.claim_items(c))
            items["inventory:" + subject] = (1, inventory_digest(self.current_inventory()))
            items["policy:" + subject] = (1, self.policy_digest())
        else:
            j = next(j for j in self.inp["joint_conditions"] if j["id"] == subject)
            nodes, edges = {m for m in j["members"] if any(e["id"] == m for e in self.inp["elements"])}, False
            items["joint:" + subject] = (1, joint_digest(j, self.inp["rules"]["rules_version"]))
        items["rules:" + self.inp["case_id"]] = (1, rules_digest(self.inp["rules"]["rules_version"], NUMERIC_RULES_VERSION,
                                                                 EVALUATOR_VERSION))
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
                 subject=subject, level=level, approver=approver, granted_at=granted_at, rules_version=RULES,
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

    def standard_approvals(self, granted_at=None, suffix=""):
        """The approvals that make the base case ready in its mode (given at `granted_at` when it is named)."""
        extra = {} if granted_at is None else dict(granted_at=granted_at)
        if self.inp["mode"] == "self_confirmed":
            self.approve("document", "D1", "AP-doc" + suffix, **extra)
        else:
            self.approve("document", "D1", "AP-doc" + suffix, level="independent", approver="P-rev", **extra)
            self.approve("claim", "CL1", "AP-claim" + suffix, level="independent", approver="P-rev", **extra)
        return self

    # ---- output
    def sync_inventory(self):
        self.keep_inventory = False
        self.inp["artifact_inventory"] = self.current_inventory()

    def finish(self):
        if not self.keep_inventory:
            self.sync_inventory()
        self.inp["trusted_evidence_register"] = self.register()
        return copy.deepcopy(self.inp)


def ready_case(mode="self_confirmed"):
    return Case(mode).standard_approvals()
