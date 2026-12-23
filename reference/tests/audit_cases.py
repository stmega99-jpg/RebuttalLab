"""The audit counterexamples (A-24 .. A-34 and the P1b mandatory counterexample), built exactly as reported.

They use only the fixtures API. `run_all()` returns {id: [{step, submission, codes, ...}]}; `python -B -m tests.audit_cases`
prints it as JSON (run it in an older tree to reproduce what the older evaluator said).
"""
import copy
import json

from refeval import digest, element_digest, evaluate, history_record

from .fixtures import Case, attr, original_edits, ready_case


def old(case, eid):
    return element_digest(case.el(eid)["kind"], case.el(eid)["content"])


def show(label, data):
    r = evaluate(data)
    return dict(step=label, submission=r["submission"], codes=r["reason_codes"],
                sig={k: v["signature"]["applicability"] for k, v in r["approvals"].items() if v["signature"]["id"]},
                validity={k: v["validity"] for k, v in r["approvals"].items()})


def run_all():
    out = {}
    # A-24
    c = ready_case("independent"); d0 = old(c, "D1"); c.set_content("D1", dict(c.el("D1")["content"], note="A different document."))
    s1 = show("D1 changed", c.finish()); c.judge("AP-doc", "D1", d0, old(c, "D1")); s2 = show("no_impact judged for D1", c.finish())
    out["A-24"] = [s1, s2]
    # A-25
    c = ready_case("independent"); d = c.finish(); d["artifact_inventory"][0]["name"] = "revision.md"; a = show("inventory entry renamed", d)
    d = ready_case("independent").finish(); d["artifact_inventory"].append(dict(name="supplement.txt", element_id="S1", digest=element_digest("S", d["elements"][1]["content"])))
    out["A-25"] = [a, show("supplement.txt -> S1 added", d)]
    # A-26
    c = ready_case("independent"); x = dict(c.el("E1")["content"]); dx = old(c, "E1")
    c.set_content("E1", dict(x, value="61.0")); dy = old(c, "E1"); c.refresh_deps()
    c.judge("AP-doc", "E1", dx, dy, outcome="invalidates"); c.judge("AP-claim", "E1", dx, dy, outcome="invalidates")
    s1 = show("E1 changed, invalidates recorded", c.finish())
    c.set_content("E1", x); c.el("E1")["lineage"] = [dict(version=1, digest=dx), dict(version=2, digest=dy)]; c.refresh_deps()
    out["A-26"] = [s1, show("E1 reverted, invalidates still recorded", c.finish())]
    # A-27
    c = Case(); c.add("E2", "E", dict(metric="accuracy", dataset="example-set", split="test", value="74.84")); c.claim()["cites"].append("E2")
    c.standard_approvals(); s1 = show("E2 cited, approved", c.finish()); c.set_content("E2", dict(c.el("E2")["content"], value="61.00"))
    s2 = show("cited E2 changed to 61.00", c.finish())
    c = Case("independent"); c.inp["claims"] = []; c.set_content("D1", dict(text="", claim_spans=[])); c.refresh_deps(); c.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
    out["A-27"] = [s1, s2, show("claims=[] but C1 present", c.finish())]
    # A-28
    c = ready_case("independent"); c.el("C1")["depends_on"][0]["version"] = 999
    out["A-28"] = [show("dependency version 999", c.finish())]
    # A-29
    c = Case(); c.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=1); c.approve("joint", "J1", "AP-joint")
    c.set_content("R1", dict(c.el("R1")["content"], request="Please report the accuracy, thank you.")); c.refresh_deps(); c.approve("document", "D1", "AP-doc")
    steps = [show("k=1, R1 changed", c.finish())]
    for k in (2, 99):
        c.inp["joint_conditions"][0]["min_changed_members"] = k; steps.append(show(f"k rewritten to {k}", c.finish()))
    out["A-29"] = steps
    # A-30
    c = Case("independent"); c.inp["authors"] = []
    c.approve("document", "D1", "AP-doc", level="independent", approver="P-author"); c.approve("claim", "CL1", "AP-claim", level="independent", approver="P-author")
    s1 = show("authors=[]", c.finish())
    # the approvals are given against the author set they were judged with (A-46), so this step builds them after it is set
    c2 = Case("independent")
    c2.approve("document", "D1", "AP-doc", level="independent", approver="P-author"); c2.approve("claim", "CL1", "AP-claim", level="independent", approver="P-author")
    s2 = show("authors=['P-author']", c2.finish()); c.inp["authors"] = ["P-author\n"]
    out["A-30"] = [s1, s2, show("author id with trailing newline", c.finish())]
    # A-31
    c = Case(); c.approve("document", "D1", "AP-doc"); b = c.approval("AP-doc")["bound"]; b.insert(0, dict(id="E1", version=1, digest="0" * 64))
    s1 = show("bound has a wrong E1 row first", c.finish()); b.reverse(); out["A-31"] = [s1, show("bound reversed", c.finish())]
    # A-32
    c = Case(); c.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True); c.approve("document", "D1", "AP-doc")
    c.approve("claim", "CL1", "Z", judgment_for=["population"]); s1 = show("only Z (covers population)", c.finish()); c.approve("claim", "CL1", "A")
    out["A-32"] = [s1, show("Z and A (A covers nothing)", c.finish())]
    # A-33
    c = Case(); c.set_content("E1", dict(c.el("E1")["content"], group=True)); c.set_content("R1", dict(c.el("R1")["content"], group=1)); c.refresh_deps()
    c.inp["joint_conditions"][0]["params"] = dict(field="group"); c.standard_approvals(); out["A-33"] = [show("group True vs 1", c.finish())]
    # A-34
    c = Case(); c.set_content("U1", {"verified": True, "ready": True}); c.standard_approvals(); out["A-34"] = [show("flags inside content", c.finish())]
    # P1b mandatory counterexample
    with original_edits():
        c = Case("independent"); c.set_content("E1", dict(c.el("E1")["content"], value="61.00")); c.refresh_deps(); c.standard_approvals()
    out["P1b-1"] = [show("E1 value 61.00 before approval, text still says 74.8", c.finish())]

    # ---- second audit round: A-36 .. A-42 (built as reported; run against ee00188 they give the older answers)
    c = ready_case("self_confirmed"); c.depend("D1", "R1")
    c.approval("AP-doc")["bound"].append(dict(id="graph:X9", version=1, digest="0" * 64))
    c.judge("AP-doc", "graph:X9", "0" * 64, None, level="self", by="P-author")
    out["A-36"] = [show("graph:X9 in the bound list, judged", c.finish())]
    c = ready_case("independent"); c.depend("D1", "R1"); s1 = show("D1->R1 only", c.finish())
    c = ready_case("independent"); c.depend("D1", "U1"); c.judge("AP-doc", "U1", None, old(c, "U1")); s2 = show("D1->U1 judged for U1", c.finish())
    c.depend("D1", "R1"); s3 = show("... and D1->R1 added", c.finish())
    c = ready_case("independent"); c.depend("D1", "U1"); c.judge("AP-doc", "U1", None, old(c, "U1"))
    c.el("D1")["depends_on"] = [d for d in c.el("D1")["depends_on"] if d["id"] != "C1"]
    out["A-37"] = [s1, s2, s3, show("D1->C1 removed after D1->U1 judged", c.finish())]
    c = Case("independent"); c.inp["joint_conditions"][0]["requires_approval"] = True
    c.approve("joint", "J1", "AP-joint", level="independent", approver="P-rev"); c.standard_approvals()
    steps = [show("J1 requires an approval, all approved", c.finish())]
    c.revoke("AP-joint", "withdrawn"); steps.append(show("AP-joint withdrawn", c.finish()))
    c.inp["joint_conditions"][0]["requires_approval"] = False; steps.append(show("J1.requires_approval -> False", c.finish()))
    c.inp["joint_conditions"] = []; steps.append(show("J1 deleted", c.finish()))
    c = Case("independent"); c.el("E1")["requires_approval"] = True; c.standard_approvals()
    c.approve("element", "E1", "AP-e1", level="independent", approver="P-rev"); c.revoke("AP-e1", "withdrawn")
    steps.append(show("E1 requires an approval, AP-e1 withdrawn", c.finish()))
    c.el("E1")["requires_approval"] = False; steps.append(show("E1.requires_approval -> False", c.finish()))
    out["A-38"] = steps
    c = ready_case("independent"); d0 = old(c, "E1")
    c.el("E1")["content"] = dict(c.el("E1")["content"], note="change"); c.el("E1")["content_digest"] = old(c, "E1"); c.el("E1")["version"] = 1
    c.refresh_deps(); c.judge("AP-doc", "E1", d0, old(c, "E1")); c.judge("AP-claim", "E1", d0, old(c, "E1"))
    data = ready_case("independent").finish(); next(b for b in data["approvals"][0]["bound"] if b["id"] == "inventory:D1")["version"] = 999
    out["A-39"] = [show("E1 changed, version put back to 1, no_impact", c.finish()), show("inventory:D1 with version 999", data)]
    c = Case("independent"); c.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2)
    c.approve("joint", "J1", "AP-joint", level="independent", approver="P-rev")
    c.approval("AP-joint")["bound"] = [b for b in c.approval("AP-joint")["bound"] if b["id"] != "E1"]; c.resign("AP-joint"); c.standard_approvals()
    out["A-40"] = [show("AP-joint without the E1 row, re-signed", c.finish())]
    c = Case(); c.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2); c.approve("joint", "J1", "AP-joint")
    for e in ("E1", "R1"):
        c.set_content(e, dict(c.el(e)["content"], note="new"))
    c.refresh_deps(); c.approve("document", "D1", "doc1", granted_at=800); s1 = show("E1 and R1 changed, doc1", c.finish())
    c.set_content("R1", {k: v for k, v in c.el("R1")["content"].items() if k != "note"}); c.refresh_deps(); c.approve("document", "D1", "doc2", granted_at=900)
    out["A-41"] = [s1, show("R1 restored, doc2; no history record (the documented unguaranteed range)", c.finish())]
    c = Case(); c.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
    c.approve("document", "D1", "AP-doc"); c.approve("claim", "CL1", "Z", judgment_for=["population"]); c.approve("claim", "CL1", "A")
    r = evaluate(c.finish())
    out["A-42"] = [dict(step="Z covers population, A covers nothing", submission=r["submission"], codes=r["reason_codes"],
                        providers=r["claims"]["CL1"]["judgment_providers"])]

    # ---- third audit round: A-44 .. A-48 (built as reported)
    def a44(variant):
        c = Case(); c.claim()["attributes"]["population"] = attr("declared", "sample", needs_judgment=True)
        c.standard_approvals(); c.approve("claim", "CL1", "Z", judgment_for=["population"]); steps = [show("Z covers the judgement", c.finish())]
        c.revoke("Z", "withdrawn"); steps.append(show("Z withdrawn", c.finish()))
        before = digest(c.claim())
        if variant == "flag_false":
            c.claim()["attributes"]["population"]["needs_judgment"] = False
        else:
            del c.claim()["attributes"]["population"]["needs_judgment"]
        c.judge("AP-doc", "claim:CL1", before, digest(c.claim()), level="self", by="P-author")
        steps.append(show(f"needs_judgment removed ({variant}), no_impact on claim:CL1", c.finish()))
        return steps
    out["A-44"] = a44("flag_false") + a44("key_removed")[2:]
    from .fixtures import SLOTS, VALUE_TEXT
    c = Case(); c.claim()["rendering"] = None; c.standard_approvals(); c.approve("claim", "CL1", "Z", judgment_for=["rendering"]); c.revoke("Z", "withdrawn")
    before = digest(c.claim())
    c.claim()["rendering"] = dict(template_id="value_statement", slots=copy.deepcopy(SLOTS), text=VALUE_TEXT)
    c.judge("AP-doc", "claim:CL1", before, digest(c.claim()), level="self", by="P-author")
    out["A-44"].append(show("free text turned into a template claim, no_impact", c.finish()))
    c = Case("independent")
    c.approve("document", "D1", "Doc", level="independent", approver="P-rev", spec=2); c.approve("claim", "CL1", "Old", level="independent", approver="P-rev", spec=1)
    s1 = show("min_spec_version=2", c.finish()); c.inp["rules"]["min_spec_version"] = 1
    out["A-45"] = [s1, show("min_spec_version lowered to 1", c.finish())]
    c = Case("independent"); c.inp["authors"] = ["P-author", "P-rev"]; c.standard_approvals()
    s1 = show("authors = P-author, P-rev", c.finish()); c.inp["authors"] = ["P-author"]
    out["A-46"] = [s1, show("P-rev removed from authors", c.finish())]
    c = Case("independent"); d0 = old(c, "E1")
    c.approve("document", "D1", "Doc", level="independent", approver="P-rev")
    c.el("E1")["content"] = dict(c.el("E1")["content"], note="alternate"); c.el("E1")["content_digest"] = old(c, "E1"); c.el("E1")["version"] = 1; c.refresh_deps()
    d1 = old(c, "E1"); c.approve("claim", "CL1", "Claim", level="independent", approver="P-rev")
    s1 = show("two contents for E1 version 1", c.finish())
    c.el("E1")["content"] = dict(c.el("E1")["content"], note="third"); c.el("E1")["content_digest"] = old(c, "E1"); c.el("E1")["version"] = 2; c.refresh_deps(); c.rebind()
    c.judge("Doc", "E1", d0, old(c, "E1")); c.judge("Claim", "E1", d1, old(c, "E1"))
    out["A-47"] = [s1, show("E1 version 2, both approvals judged no_impact", c.finish())]
    c = Case(); c.inp["joint_conditions"][0].update(requires_approval=True, min_changed_members=2); c.approve("joint", "J1", "AP-joint")
    for e in ("E1", "R1"):
        c.set_content(e, dict(c.el(e)["content"], note="new"))
    c.refresh_deps(); c.approve("document", "D1", "doc1", granted_at=800)
    first = evaluate(c.finish()); entry = (first["history_to_record"] or [{}])[0]
    data = c.finish()
    if entry:
        data["revocation_history"].append(history_record(entry, "REV1", "P-author", 850))
    again = evaluate(data)
    out["A-48"] = [dict(step="the entry has only machine fields: " + ", ".join(sorted(entry)), submission=first["submission"], codes=first["reason_codes"]),
                   show("the entry converted by history_record and registered", data),
                   dict(step="requests for further records after registering", submission=again["submission"], codes=again["reason_codes"],
                        requests=len(again["history_to_record"]))]
    return out


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=1))
