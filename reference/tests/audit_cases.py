"""The audit counterexamples (A-24 .. A-34 and the P1b mandatory counterexample), built exactly as reported.

They use only the fixtures API. `run_all()` returns {id: [{step, submission, codes, ...}]}; `python -B -m tests.audit_cases`
prints it as JSON (run it in an older tree to reproduce what the older evaluator said).
"""
import json

from refeval import element_digest, evaluate

from .fixtures import Case, attr, ready_case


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
    c = ready_case("independent"); d0 = old(c, "D1"); c.set_content("D1", dict(text="A different document."))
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
    c = Case("independent"); c.inp["claims"] = []; c.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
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
    s1 = show("authors=[]", c.finish()); c.inp["authors"] = ["P-author"]; s2 = show("authors=['P-author']", c.finish()); c.inp["authors"] = ["P-author\n"]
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
    c = Case("independent"); c.set_content("E1", dict(c.el("E1")["content"], value="61.00")); c.refresh_deps(); c.standard_approvals()
    out["P1b-1"] = [show("E1 value 61.00 before approval, text still says 74.8", c.finish())]
    return out


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=1))
