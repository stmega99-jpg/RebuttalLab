"""Adversarial examples for row identity, exposure and interval reliability."""
import json
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cluster
import results
import study
from test_study import row
import wildchat


def calibration(repeats=500):
    """Optional reproducible sensitivity check, outside the unit test suite."""
    import numpy as np
    result=[]
    for count in (10,15,30,50,100,300):
        rng=np.random.default_rng(1000+count)
        covered=issued=0
        for trial in range(repeats):
            events=rng.binomial(20,rng.beta(.5,4.5,size=count))
            histogram=[[k,20,freq] for k,freq in sorted(Counter(map(int,events)).items())]
            ci=cluster.summarize(histogram,1,trial,2000)["groups"][0]["ci95"]
            if ci is not None:
                issued+=1
                covered+=int(ci[0]<=.1<=ci[1])
        result.append(dict(clusters=count,issued=issued,withheld=repeats-issued,covered=covered))
    return result


class ExposureTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/"sample.jsonl"
        self.plan=json.loads(Path(__file__).with_name("study-example.json").read_bytes())
        self.plan["terms"]=["Yes"]

    def write(self,rows):
        self.file.write_bytes(b"\n".join(map(study.encoded,rows)))

    def event(self,i,model,n,hits):
        item=row(i,model,"Yes")
        item["conversation"]=[dict(role="user",content="Yes" if j<hits else "No")
                              for j in range(n)]
        return item

    def ids(self,count):
        return [i for i in range(6*count) if study.bucket(
            f"sample-{i}",self.plan["seed"],self.plan["explore_percent"])=="confirm"][:count]

    def scan(self,rows):
        self.write(rows)
        study.execute([self.file],self.plan,"register",self.file.parent)
        return study.execute([self.file],self.plan,"confirm",self.file.parent)

    def test_equal_turn_rates_with_no_common_length(self):
        rows=[]
        for j,i in enumerate(self.ids(100)):
            rows.extend([self.event(i,"A",5,j%2),self.event(i,"B",1,j%10==0)])
        result=self.scan(rows)
        self.assertAlmostEqual(result["summary"]["difference"],.4)
        self.assertIsNone(result["summary"]["difference_ci95"])
        comparison=result["length_comparison"]
        self.assertEqual(comparison["status"],"no_common_length")
        self.assertEqual(comparison["turn_difference"],0)
        self.assertIsNone(comparison["standardized_difference"])
        self.assertIn("No common",results.render(result))
        comparison["standardized_difference"]=.4
        result.pop("output_sha256")
        result["output_sha256"]=study.fingerprint(result)
        with self.assertRaises(ValueError):
            results.render(result)

    def test_standardization_removes_composition_difference(self):
        rows=[]
        for j,i in enumerate(self.ids(100)):
            rows.extend([self.event(i,"A",1 if j<20 else 2,int(j>=20)),
                         self.event(i,"B",1 if j<80 else 2,int(j>=80))])
        result=self.scan(rows)
        self.assertAlmostEqual(result["summary"]["difference"],.6)
        self.assertEqual(result["length_comparison"]["standardized_difference"],0)
        self.assertIn("unequal_length_distribution",result["warnings"])
        self.assertIsNone(result["summary"]["difference_ci95"])
        self.assertIn("standardized",results.render(result))

    def test_unrelated_rows_and_hash_collisions(self):
        i,j=self.ids(2)
        item=row(i,"A","Yes")
        other=dict(item,hashed_ip=f"sample-{j}")
        excluded=dict(item,model="C")
        del excluded["hashed_ip"]
        result=self.scan([excluded,item,other,item,dict(item,model="B")])
        self.assertEqual(result["outside_groups"],1)
        self.assertEqual(result["duplicate_rows"],1)
        self.assertEqual([g["eligible"] for g in result["summary"]["groups"]],[2,1])
        self.write([item,other,item,dict(item,model="B")])
        corpus=wildchat.analyze([self.file],["Yes"],deduplicate=True)
        self.assertEqual((corpus["duplicate_rows"],corpus["matched_rows"]),(1,3))

    def test_timeout_excludes_whole_row_and_is_reported(self):
        i,j=self.ids(2)
        rows=[self.event(i,"A",2,1),self.event(j,"B",1,1)]
        def matches(text):
            if text=="No":
                raise wildchat.MatchTimeout
            return True
        with patch.object(wildchat,"matcher",return_value=matches):
            result=self.scan(rows)
            corpus=wildchat.analyze([self.file],["Yes"],dataset_version="example")
        for obj in (result,corpus):
            self.assertEqual(obj["timeout_rows"],1)
            self.assertIn("timed out",results.render(obj))
        self.assertEqual(corpus["eligible_turns"],1)
        self.assertEqual(result["group_totals"][0]["rows"],0)

    def test_sparse_and_unbalanced_differences_withheld(self):
        for histogram in ([[1,1,0,0,50],[0,1,0,0,50],[0,0,1,1,1]],
                          [[1,1,0,1,50],[0,1,0,1,50]]):
            result=cluster.summarize(histogram,2,5,1000)
            self.assertIsNotNone(result["groups"][0]["ci95"])
            self.assertIsNone(result["groups"][1]["ci95"])
            self.assertIsNone(result["difference_ci95"])
        for n in (10,15,30):
            group=cluster.summarize([[1,2,n]],1,5,1000)["groups"][0]
            self.assertEqual(group["interval_status"],"too_few_clusters")


if __name__=="__main__":
    print(json.dumps(calibration()))
