"""Regression checks for the independent reviews. Synthetic fixtures only."""
import json
from pathlib import Path
import tempfile
import unittest

import attestation
import results
import review
import stats_check
import study
import test_replay


class AuditBoundaries(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.case=review.initialize("## R1.1\nExample",self.root,raw="Example")
        self.data=review.parse(review.read(self.case/"evidence.json"))
        self.item=self.data["issues"]["R1.1"]
        self.item.update(manuscript="Example",basis="Example",limitations="Example",decision="answer")

    def check(self,answer,**options):
        (self.case/"response.md").write_bytes(("## R1.1\n"+answer+"\n").encode())
        (self.case/"evidence.json").write_bytes(review.pretty(self.data).encode())
        return review.check(self.case,strict=True,**options)[0]

    def test_measurements_cannot_hide_in_identifiers(self):
        for body in ("We note 500 participants took part in our study.",
                     "A gain of top-95% was observed.","An AUC-0.72 result was observed."):
            self.assertIn("R1.1:unsupported_quantitative_claim",self.check(body)["errors"])
        self.assertEqual(self.check("See Section 4 and Table 2.")["errors"],[])

    def test_output_counts_match_selected_policy(self):
        self.data.update(max_chars=8,max_words=2)
        self.assertIn("over_max_words",self.check("Sample A.")["errors"])
        policy={"mode":"local","counting":{"include_whitespace":False,"include_id_headings":False}}
        (self.case/"policy.json").write_bytes(study.encoded(policy))
        result=self.check("Sample A.")
        self.assertEqual(result["counts"],dict(words=2,chars=8))
        # r3.1: the filler sentence waits for a person; the counts are unchanged.
        self.assertEqual(result["errors"],["R1.1:claim_unclassified"])
        import confirmation_gates
        confirmation_gates.gate(self, self.case, [("R1.1", "Sample A.")])
        result=self.check("Sample A.")
        self.assertEqual(result["errors"],[])
        with self.assertRaisesRegex(review.Invalid,"invalid_counting_policy"):
            review.measure_output("Example",{"counting":{"include_whitespace":0}})

    def test_private_name_in_multiline_evidence(self):
        self.item["basis"]="Example\nName"
        (self.case/"private.txt").write_bytes(b"Example Name")
        self.check("Example answer.")
        path=self.root/"packet"
        with self.assertRaisesRegex(ValueError,"material_failed_screening"):
            attestation.packet(self.case,path,include_evidence=True)
        self.assertFalse(path.exists())

    def test_citation_after_tag_removal(self):
        ids={"doi":"10.0000/example"}
        self.assertTrue(review.cites_identifier("doi:10.0000/example [S1].",ids))
        self.assertFalse(review.cites_identifier("doi:10.0000/example [S1]extra.",ids))

    def test_each_quantity_needs_its_own_signed_context(self):
        finding="Group A 74, Group B 34."
        answer="Group A 74, Group B 34 (doi:10.0000/example) [S1]."
        ids={"doi":"10.0000/example"}
        prompts=review.quantity_prompts([answer],finding,ids)
        self.assertEqual([r["value"] for r in prompts],["34","74"])
        checks=[r|dict(unit="Examples",target=group,locator="Example table",
                       answer_quote=group+" "+r["value"],finding_quote=group+" "+r["value"])
                for r,group in zip(prompts,["Group B","Group A"])]
        verify=review.quantities_checked
        self.assertTrue(verify(checks,prompts,[answer],finding,ids))
        self.assertFalse(verify(checks[:1],prompts,[answer],finding,ids))
        self.assertFalse(verify([checks[0]|{"answer_quote":"34"},checks[1]],prompts,[answer],finding,ids))
        self.assertTrue(review.conflicting_groups(["Group A 34, Group B 74."],finding))
        self.assertTrue(review.conflicting_groups(["Group A 74%"],finding))
        self.assertEqual(len(review.quantity_prompts([answer],finding+" Also 92.5%.",ids)),3)

    def test_local_inference_cannot_be_reversed_in_next_paragraph(self):
        # v2.2 (I-09): declare the full plan so only the reviewed wording remains.
        plan=dict(family="Example",planned_count=1,comparisons=[
            dict(id="A",basis="unknown",a=[1,10],b=[9,10])],scope=dict(comparisons=["A"]))
        data=study.encoded(stats_check.analyze(plan))
        (self.case/"S1.json").write_bytes(data)
        self.data["sources"]["S1"]=dict(verified=True,file="S1.json",locator="Example",sha256=review.digest(data))
        self.item["sources"]=["S1"]
        for claim in ("Group A substantially outperforms Group B.",
                      "This confirms our hypothesis.","A群がB群を大幅に上回った。"):
            self.assertIn("R1.1:interpretation_requires_manual_review",
                          self.check("[S1]\n\n"+claim,draft_only=True)["errors"])
        # v2.2: --draft no longer hides the replay requirement; nothing else remains.
        # r3.1: the sentence no rule classifies waits for a person as well.
        self.assertEqual(self.check("[S1]\n\nThe comparison is descriptive.",draft_only=True)["errors"],
                         ["R1.1:claim_unclassified","S1:replay_required"])
        import confirmation_gates
        confirmation_gates.gate(self, self.case, [("R1.1", "The comparison is descriptive.")], category="method")
        self.assertEqual(self.check("[S1]\n\nThe comparison is descriptive.",draft_only=True)["errors"],
                         ["S1:replay_required"])

    def test_generated_comparisons_do_not_print_subnormal_p_values(self):
        plan=dict(family="Example",planned_count=1,comparisons=[
            dict(id="A",basis="independent_samples",a=[3750,25000],b=[1230,25000])])
        text=results.render(stats_check.analyze(plan))
        self.assertIn("log10(p) = -322.18",text)
        self.assertNotIn("e-323",text)
        plan.update(comparisons=[dict(id="P",basis="paired",pairs=[4,1,9,2])])
        self.assertIn("Conservative paired 95% CI",results.render(stats_check.analyze(plan)))

    def test_exploration_under_another_seed_is_recorded(self):
        fixture=test_replay.ReplayTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.run_study()
        initial=fixture.check()["local_results"]["S1"]
        study.execute([fixture.data],fixture.config|dict(seed=7),"explore",fixture.root/"other")
        fixture.spec["ledgers"].append("other/history.sqlite3")
        fixture.setup_manifest(fixture.config)
        report,answer,_=review.check(fixture.case,strict=True,replay_map=fixture.manifest)
        # v2.2 (audit I-02): the overlap with an exploration under another seed is measured
        # (counts only) and stops the submission verdict (it was only a warning in v2.1).
        self.assertEqual(report["errors"],["S1:exploration_overlap"])
        self.assertEqual(report["fail"],[])
        self.assertEqual(report["verdict"],"draft_only")
        proof=report["local_results"]["S1"]
        self.assertGreater(proof["overlap_units"],0)
        self.assertIn(f"saw {proof['overlap_units']} of {proof['confirm_units']} confirmation units",answer)
        self.assertNotIn("sample-",json.dumps(proof))
        self.assertNotEqual(initial["history_sha256"],proof["history_sha256"])
        self.assertEqual(proof["other_split_explorations"],1)
