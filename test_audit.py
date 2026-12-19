"""Regression tests for the external review, with synthetic data only."""
import json
import tempfile
import unittest
from pathlib import Path

import review
import wildchat
import privacy
import stats_check


FIXTURE_GAPS = {"raw_review_not_supplied", "policy_unrecorded", "S1:replay_required"}


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        self.write("reviews.md", "## R1.1\nExample")
        self.entry = dict(manuscript="Example", basis="Example", limitations="Example",
                          decision="revise", sources=[], pending=[])

    def write(self, name, value):
        if not isinstance(value, str):
            value = json.dumps(value)
        (self.case/name).write_text(value, encoding="utf8")

    def run_case(self, answer, source=None):
        self.entry["sources"] = ["S1"] if source else []
        self.write("response.md", "## R1.1\n"+answer)
        self.write("evidence.json", dict(issues={"R1.1": self.entry}, max_words=None, max_chars=None,
                                         sources={"S1":source} if source else {}))
        report = review.check(self.case)[0]
        # v2.2: check always applies the full rules. These fixtures have no raw_reviews.txt,
        # policy.json or replay manifest. Those input gaps are tested on their own in
        # test_final.test_old_case_is_not_strict, so only these exact codes are set aside here,
        # and only when they are review items (never when they block).
        gaps = [c for c in report["errors"] if c in FIXTURE_GAPS]
        assert set(gaps) <= set(report["review_required"]), gaps
        return [c for c in report["errors"] if c not in FIXTURE_GAPS]

    def local(self, data):
        self.write("S1.json", data)
        return dict(file="S1.json", sha256=review.digest((self.case/"S1.json").read_bytes()),
                    verified=True, locator="Example")

    def test_forged_result(self):
        src = self.local(dict(matched_rows=0, eligible_rows=100, inference="withheld"))
        src["finding"] = "95 of 100 (95%), p = 0.001"
        self.assertTrue(self.run_case("95% of cases (95 of 100, p = 0.001) [S1]", src))

    def test_generated_facts(self):
        data = wildchat.analyze([Path(__file__).with_name("sample.jsonl")],["Example C"],
                                language="English",followup=True,dataset_version="sample-v1")
        src = self.local(data)
        self.assertIn("S1:missing_sampling_limits",self.run_case("[S1]",src))
        src["sampling_limits"] = "Synthetic example"
        self.assertFalse(self.run_case("[S1]",src))
        report = review.export(self.case, "draft")
        self.assertEqual(report["verdict"], "draft_only")
        body = review.read(self.case/report["folder"]/"response.md")
        self.assertIn("1/3 (33.33%)",body)
        self.assertIn("1/2 (50.00%)",body)
        self.assertNotIn("[S1]",body)
        self.assertTrue(self.run_case("100% [S1]",src))
        src["finding"]="100%"
        self.assertIn("S1:result_mismatch",self.run_case("[S1]",src))
        data["matched_rows"]=0
        self.assertIn("S1:invalid_result",self.run_case("[S1]",self.local(data)))

    def test_generated_stats(self):
        # v2.2 (I-09): the full comparison plan is declared, so nothing waits for review.
        plan=dict(family="Example",planned_count=1,comparisons=[
            dict(id="A",a=[6,8],b=[1,5],basis="independent_samples")],scope=dict(comparisons=["A"]))
        data=stats_check.analyze(plan)
        self.assertFalse(self.run_case("[S1]",self.local(data)))
        data["comparisons"][0]["p_holm"]=.001
        self.assertIn("S1:invalid_result",self.run_case("[S1]",self.local(data)))
        plan["comparisons"][0]["basis"]="unknown"
        data=stats_check.analyze(plan)
        self.assertFalse(self.run_case("[S1]",self.local(data)))
        self.assertIn("Inference was withheld",review.check(self.case)[1])

    def test_turns(self):
        self.write("sample.jsonl",dict(language="English",conversation=[
            dict(role=role,content=text) for role,text in [
                ("system","Example"),("user","A"),("assistant",""),("user","B"),
                ("assistant","Example"),("user","C")]]))
        def test(**kw):
            return wildchat.analyze([self.case/"sample.jsonl"],["B"],**kw)
        self.assertEqual(test(followup=True)["fraction_turns"],0.5)
        self.assertEqual(test(exact_turn=2)["fraction_turns"],1)
        self.assertEqual(test(after_reply=True)["fraction_turns"],0)
        self.assertEqual(test(exact_turn=4)["eligible_rows"],0)

    def test_fake_paper(self):
        src = dict(url="https://example.invalid/paper", locator="Example", verified=True,
                   finding="Example")
        self.assertTrue(self.run_case("Example result [S1]", src))

    def test_unsubstantiated(self):
        for body in ("We conducted three additional human evaluations.",
                     "Section four has been updated.", "We have replicated the experiment.",
                     "We observed fifty positive examples.", "The result was statistically significant."):
            with self.subTest(body=body):
                self.assertTrue(self.run_case(body))
        self.assertFalse(self.run_case("We plan to run an experiment."))

    def test_swapped_groups(self):
        src = dict(url="https://example.invalid/paper", locator="Example", verified=True,
                   finding="Group A 74, group B 34.")
        self.assertTrue(self.run_case("Group A 34, group B 74 [S1].", src))

    def test_phrases(self):
        for phrase in ("doi:10.1234/example.1", "Fisher's exact test", "reinforcement learning"):
            self.assertFalse(privacy.query_risks(phrase, [], ["Example reinforcement learning model"]))
        for phrase in ("github.com/example/example", "Bearer EXAMPLE0123456789", "/data/example"):
            self.assertTrue(privacy.risks(phrase))
        self.assertTrue(privacy.query_risks("SampleX123 example", [], ["Example study of SampleX123"]))

    def test_numbers(self):
        self.assertEqual(review.numbers("GPT-4o GPT-3.5-turbo 10 - 20"), review.numbers("10 20"))
        self.assertEqual(review.numbers("0.50"), review.numbers("0.5"))

    def test_limitations(self):
        self.entry["limitations"] = "一般化可能性は未確認である。"
        # r3.1: the acknowledgement is a sentence no rule classifies; it waits for a person.
        self.assertEqual(self.run_case("We acknowledge this limitation."), ["R1.1:claim_unclassified"])
        import confirmation_gates
        confirmation_gates.gate(self, self.case, [("R1.1", "We acknowledge this limitation.")],
                                category="scope_or_limitation")
        self.assertFalse(self.run_case("We acknowledge this limitation."))

    def test_interval_and_review_heading(self):
        self.assertEqual(review.sections("## AC.1\n### Example\nAnswer")["AC.1"],"### Example\nAnswer")
        paragraph="The 95% CI is [0.10, 0.50] [S1]."
        self.entry["sources"]=["S1"]
        self.assertEqual(review.issue_errors("AC.1",paragraph,self.entry,
            {"S1":{"finding":"95% CI [0.1, 0.5]"}},{"S1":[paragraph]},{}),[])

    def test_utf16_and_workspace(self):
        path=self.case/"example.md"
        path.write_text("## Meta.1\nExample", encoding="utf-16")
        run=review.initialize(review.read(path),self.case/"workspace")
        self.assertEqual(run.parent,self.case/"workspace")
        self.assertEqual(review.read(run/"reviews.md"),"## Meta.1\nExample")

    def test_language(self):
        self.write("sample.jsonl", '\n'.join(json.dumps(dict(language=l, conversation=[
            dict(role="user", content="Example")])) for l in ["English", None, ""]))
        result = wildchat.analyze([self.case/"sample.jsonl"], ["Example"], language="English")
        self.assertEqual((result["unknown_language"],result["matched_rows"]), (2,1))

    def test_wilson(self):
        self.assertEqual(wildchat.wilson(100,100)[1], 1)
        with self.assertRaises(ValueError):
            wildchat.wilson(0,0)

    def test_extreme(self):
        result = stats_check.analyze(dict(family="Example", planned_count=2, comparisons=[
            dict(id="A", a=[4500,30000], b=[1500,30000], basis="independent_samples"),
            dict(id="B", a=[55,1000], b=[32,1000], basis="independent_samples")]))
        a,b = result["comparisons"]
        self.assertAlmostEqual(a["log10_p_fisher"], -378.522, places=2)
        self.assertAlmostEqual(b["p_holm"], .01543176, places=7)
