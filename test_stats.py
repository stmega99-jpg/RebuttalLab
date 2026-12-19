import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from stats_check import analyze, assemble_family, extreme_log10, holm, paired_interval


def sample():
    return {
        "family": "Example",
        "planned_count": 2,
        "comparisons": [
            {"id": "A", "a": [6, 8], "b": [1, 5], "basis": "independent_samples"},
            {"id": "B", "a": [8, 10], "b": [1, 6], "basis": "randomized_once"},
        ],
    }


class StatsTests(unittest.TestCase):
    def test_two_sided_examples_and_adjustment(self):
        # SciPy 1.16.2 fisher_exact documentation, both worked 2x2 tables.
        result = analyze(sample())
        self.assertEqual(result["inference"], "fisher_two_sided_holm")
        a, b = result["comparisons"]
        self.assertAlmostEqual(a["difference_a_minus_b"], 0.55)
        self.assertAlmostEqual(a["sample_odds_ratio"],12)
        self.assertAlmostEqual(a["risk_ratio"],3.75)
        low,high=a["difference_ci95_newcombe"]
        self.assertTrue(-1 <= low < .55 < high <= 1)
        self.assertAlmostEqual(a["p_fisher_two_sided"], 0.10256410256410257)
        self.assertAlmostEqual(b["p_fisher_two_sided"], 0.034965034965034975)
        self.assertAlmostEqual(a["p_holm"], 0.10256410256410257)
        self.assertAlmostEqual(b["p_holm"], 0.06993006993006995)

    def test_holm_ties_and_running_maximum(self):
        self.assertEqual(holm([0.9, 0.01, 0.9, 0.01, 0.011]), [1, 0.05, 1, 0.05, 0.05])

    def test_single_and_zero_events(self):
        result = analyze({"family": "Example", "planned_count": 1, "comparisons": [
            {"id": "A", "a": [0, 3], "b": [1, 2], "basis": "independent_samples"}]})
        row = result["comparisons"][0]
        self.assertEqual(row["difference_a_minus_b"], -0.5)
        self.assertEqual(row["p_holm"], row["p_fisher_two_sided"])

    def assert_withheld(self, plan, reason):
        result = analyze(plan)
        self.assertEqual(result["inference"], "withheld")
        self.assertIn(reason, result["reasons"])
        for row in result["comparisons"]:
            self.assertIn("difference_a_minus_b", row)
            self.assertNotIn("p_fisher_two_sided", row)
            self.assertNotIn("p_holm", row)

    def test_incomplete_or_nonindependent_family(self):
        for basis in ["unknown", "clustered", "paired"]:
            plan = sample()
            plan["comparisons"][1]["basis"] = basis
            self.assert_withheld(plan, "independence_unverified")
        self.assert_withheld(dict(sample(), planned_count=3), "incomplete_family")

    def test_underflow_never_reported_as_zero(self):
        plan = sample()
        plan["comparisons"][0].update(a=[2000, 2000], b=[0, 2000])
        first,second=analyze(plan)["comparisons"]
        self.assertIsNone(first["p_fisher_two_sided"])
        self.assertLess(first["log10_p_fisher"], -1000)
        self.assertAlmostEqual(second["p_holm"], 0.034965034965034975)

    def test_fisher_tails_match_exact_integer_weights(self):
        # Enumerate both tails independently with integer combination counts.
        for n,m in ((1,1),(3,4),(8,5),(160,3),(3,180)):
            for x in range(n+1):
                for y in range(m+1):
                    if n+m > 100 and (x+y)%11:
                        continue
                    s = x+y
                    weights = [math.comb(n,k)*math.comb(m,s-k)
                               for k in range(max(0,s-m),min(n,s)+1)]
                    cutoff = math.comb(n,x)*math.comb(m,y)
                    p = sum(w for w in weights if w<=cutoff) / math.comb(n+m,s)
                    got = extreme_log10([[x,n-x],[y,m-y]])
                    self.assertAlmostEqual(got, math.log10(p), places=12)

    def test_wide_fisher_support_preserves_other_tests(self):
        plan=sample()
        plan["comparisons"][0].update(a=[1600000,3000000],b=[1400000,3000000])
        plan["comparisons"][1].update(a=[55,1000],b=[32,1000])
        first,second=analyze(plan)["comparisons"]
        # Equal group sizes give two symmetric tails. Sum a fixed number
        # of masses from the separate SciPy implementation as a reference.
        import numpy as np
        from scipy.special import logsumexp
        from scipy.stats import hypergeom
        tails=hypergeom.logpmf(np.arange(1600000,1601000),6000000,3000000,3000000)
        reference=(math.log(2)+logsumexp(tails))/math.log(10)
        self.assertAlmostEqual(first["log10_p_fisher"],reference,places=6)
        self.assertAlmostEqual(first["log10_p_holm"],reference+math.log10(2),places=6)
        self.assertIsNone(first["p_holm"])
        self.assertAlmostEqual(second["p_holm"],.01543176,places=7)

    def test_subnormal_probabilities_use_log_only(self):
        import results
        for row,kind,numeric,expected in (
            (dict(id="A",basis="independent_samples",a=[3750,25000],b=[1230,25000]),
             "fisher","p_fisher_two_sided",-322.18141761738),
            (dict(id="P",basis="paired",pairs=[0,0,1070,0]),
             "mcnemar","p_mcnemar_exact",-1069*math.log10(2))):
            report=analyze(dict(family="Example",planned_count=1,comparisons=[row]))
            res=report["comparisons"][0]
            self.assertIsNone(res[numeric])
            self.assertIsNone(res["p_holm"])
            self.assertAlmostEqual(res["log10_p_"+kind],expected,places=8)
            self.assertAlmostEqual(res["log10_p_holm"],expected,places=8)
            answer=results.render(report)
            self.assertIn("log10(p)",answer)
            self.assertNotIn("e-323",answer)

    def test_large_paired_tail_and_interval_symmetry(self):
        row=dict(id="A",basis="paired",pairs=[0,2100000,2700000,0])
        report=analyze(dict(family="Example",planned_count=1,comparisons=[row]))
        result=report["comparisons"][0]
        low,high=result["difference_ci95_paired"]
        self.assertLess(low,-.125)
        self.assertGreater(high,-.125)
        self.assertLess(result["log10_p_mcnemar"],-10000)
        self.assertIsNone(result["p_holm"])
        self.assertEqual(paired_interval([0,2700000,2100000,0]),[-high,-low])
        left,right=paired_interval([4,0,0,2])
        self.assertAlmostEqual(right,1-.0125**(1/6))
        self.assertAlmostEqual(left,-right)
        self.assertEqual(paired_interval([0,1,0,0])[1],1)

    def test_small_paired_interval_coverage(self):
        n=8
        bounds={(a,b):paired_interval([n-a-b,a,b,0])
                for a in range(n+1) for b in range(n-a+1)}
        for i in range(11):
            for j in range(11-i):
                p,q,r=i/10,j/10,(10-i-j)/10
                covered=sum(math.comb(n,a)*math.comb(n-a,b)*p**a*q**b*r**(n-a-b)
                            for (a,b),(lo,hi) in bounds.items() if lo<=p-q<=hi)
                self.assertGreaterEqual(covered,.95)

    def test_family_split_needs_full_plan(self):
        rows=sample()["comparisons"]
        scope=dict(family="Example",planned_count=2,comparisons=[
            dict(id=r["id"],basis=r["basis"]) for r in rows])
        one,two=[dict(family=r["id"],planned_count=1,comparisons=[r]) for r in rows]
        self.assertIn("single_comparison_family",analyze(one)["warnings"])
        self.assert_withheld(assemble_family(scope,[two]),"incomplete_family")
        pooled=analyze(assemble_family(scope,[two,one]))
        # v2.2 (I-09): an assembled family carries its full plan as its scope.
        self.assertEqual(pooled,analyze(sample()|dict(scope=dict(comparisons=["A","B"]))))
        self.assertIn("family_and_design_self_reported",pooled["warnings"])
        self.assertGreater(pooled["comparisons"][1]["p_holm"],.05)
        self.assertLess(analyze(two)["comparisons"][0]["p_holm"],.05)
        with self.assertRaises(ValueError):
            assemble_family(scope,[one,one])
        with self.assertRaises(ValueError):
            assemble_family(dict(scope,planned_count=3),[one,two])
        for change in (dict(basis="unknown"),dict(id="C")):
            with self.assertRaises(ValueError):
                assemble_family(scope,[one,dict(two,comparisons=[rows[1]|change])])

    def test_family_cli(self):
        rows=sample()["comparisons"]
        scope=dict(family="Example",planned_count=2,comparisons=[
            dict(id=r["id"],basis=r["basis"]) for r in rows])
        with tempfile.TemporaryDirectory() as root:
            scope_file = Path(root)/"plan.json"
            scope_file.write_bytes(json.dumps(scope).encode())
            part=Path(root)/"b.json"
            part.write_bytes(json.dumps(dict(family="B",planned_count=1,comparisons=rows[1:])).encode())
            body=json.dumps(dict(family="A",planned_count=1,comparisons=rows[:1])).encode()
            result=self.cli(body,"--family-plan",scope_file,"--include",part)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout),analyze(sample()|dict(scope=dict(comparisons=["A","B"]))))
            self.assertEqual(self.cli(body,"--include",part).returncode,2)

    def test_reject_invalid_counts(self):
        for pair in ([1, 0], [0, 0], [-1, 3], [2, 1], [1, 1.0], [True, 2], [1], None, [0, 2**31]):
            plan = sample()
            plan["comparisons"][1]["a"] = pair
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                analyze(plan)

    def test_no_implicit_design_or_scope(self):
        for change in ({"family": " "}, {"planned_count": 1}, {"planned_count": True},
                       {"comparisons": []}, {"extra": 1}):
            with self.assertRaises(ValueError):
                analyze(dict(sample(), **change))
        for key in ("basis", "b", "id"):
            plan = sample()
            del plan["comparisons"][0][key]
            with self.assertRaises(ValueError):
                analyze(plan)
        for change in ({"id": "B"}, {"basis": "yes"}):
            plan = sample()
            plan["comparisons"][0].update(change)
            with self.assertRaises(ValueError):
                analyze(plan)

    @staticmethod
    def cli(body,*args):
        return subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("stats_check.py")), "-",*args],
            input=body, capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp932"),
            timeout=30,
        )

    def test_utf8_stdin_and_output(self):
        plan = sample()
        plan["family"] = "見本🌐"
        plan["comparisons"][0]["basis"] = "unknown"
        result = self.cli(json.dumps(plan, ensure_ascii=False).encode("utf-8-sig"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), analyze(plan))

    def test_invalid_cli_never_emits_partial_report(self):
        for raw in (b'{"family":"A","family":"B"}', b'{"family":', b'\xff'):
            result = self.cli(raw)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"Traceback", result.stderr)
