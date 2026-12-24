"""Work and diagnostics when several claims depend on one relevant set A (A-82). `python -B -m tests.perf_multiclaim` prints, for a few
sizes, the evaluation time, the number of reasons and the number of distinct pair findings computed (the cache computes the findings of
a core key once, however many claims share it)."""
import copy
import sys
import time

from refeval import evaluate, evidence

from .fixtures import SLOTS, VALUE_TEXT, Case, base_fact, span


def many_claims(claims, facts):
    """`claims` claims about one core key; the key has `facts` facts of ONE observation with all different values (every pair is a
    contradiction), spread over elements of 40 facts each."""
    case = Case()
    elements = {}
    for n in range(1, facts):
        elements.setdefault(f"EV{n // 40}", []).append(base_fact(f"G{n}", run_id="RUN-1", seed=1, value=f"{50 + n / 100:.2f}"))
    for eid, fs in elements.items():
        case.add(eid, "E", dict(facts=fs))
    text = "\n".join([VALUE_TEXT] * claims)
    spans = []
    cursor = 0
    base = case.claim()
    out_claims = [base]
    for i in range(1, claims):
        c = copy.deepcopy(base)
        c.update(claim_id=f"CL{i + 1}", element_id=f"C{i + 1}")
        case.add(f"C{i + 1}", "C", dict(text=VALUE_TEXT), deps=["E1", "S1"])
        out_claims.append(c)
    case.inp["claims"] = out_claims
    for i in range(claims):
        spans.append(span(f"CL{i + 1}", text, cursor, cursor + len(VALUE_TEXT)))
        cursor += len(VALUE_TEXT) + 1
    case.set_content("D1", dict(text=text, claim_spans=spans))
    for i in range(1, claims):
        case.depend("D1", f"C{i + 1}")
    case.refresh_deps()
    case.inp["document"]["includes"] += [f"C{i + 1}" for i in range(1, claims)]
    return case.standard_approvals().finish()


if __name__ == "__main__":
    for claims, facts in ((1, 40), (10, 40), (40, 40), (10, 120), (20, 360)):
        data = many_claims(claims, facts)
        calls = []
        original = evidence.core_findings
        evidence.core_findings = lambda a, _o=original: (calls.append(len(a)), _o(a))[1]
        started = time.time()
        result = evaluate(data)
        took = time.time() - started
        evidence.core_findings = original
        pairs = sum(n * (n - 1) // 2 for n in calls)
        print(f"claims={claims:3d} facts={facts:4d} time={took:6.2f}s reasons={len(result['reasons']):6d} "
              f"findings_computed={len(calls)} pair_checks={pairs} state={result['submission']}")
