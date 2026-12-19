import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import cluster
import results
import stats_check
import study
import wildchat


def row(i,model,text,ip=None):
    return dict(conversation_hash=f"record-{i}",hashed_ip=f"sample-{i if ip is None else ip}",
                model=model,language="English",timestamp="2024-01-01T00:00:00Z",
                conversation=[dict(role="user",content=text,language="English",extra="Example")])


class StudyTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.plan=dict(terms=["Example A"],hypothesis="Example",sampling_limits="Example",
                       groups=[dict(model="A"),dict(model="B")],seed=42,explore_percent=50,
                       dataset_version="example",repetitions=1000)
        self.rows=[row(2*i+j,model,"Example A" if (i%3)==j else "Example B",i)
                   for i in range(120) for j,model in enumerate("AB")]
        self.path=self.root/"Example.jsonl"
        self.write(self.rows)

    def write(self,rows):
        self.path.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8")

    def execute(self,phase,**options):
        return study.execute([self.path],dict(self.plan,**options),phase,self.root/"run")

    def test_split_and_lock(self):
        with self.assertRaises(ValueError):
            self.execute("confirm")
        a=self.execute("explore")
        self.assertEqual(a["phase"],"explore")
        with self.assertRaises(ValueError):
            self.execute("explore",seed=1)
        self.execute("register")
        for phase in ("register","explore"):
            with self.assertRaises(ValueError):
                self.execute(phase)
        with self.assertRaises(ValueError):
            self.execute("confirm",terms=["Example B"])
        b=self.execute("confirm")
        again=self.execute("confirm")
        self.assertEqual(b["summary"],again["summary"])
        self.assertEqual(b["execution"]+1,again["execution"])
        self.assertEqual(a["summary"]["clusters"]+b["summary"]["clusters"],120)
        for r in [a,b]:
            expected=[i for i in range(120)
                      if study.bucket(f"sample-{i}",42,50)==r["phase"]]
            self.assertEqual(r["summary"]["shared_clusters"],len(expected))
            for j,g in enumerate(r["summary"]["groups"]):
                self.assertEqual(g["matched"],sum(i%3==j for i in expected))
            self.assertNotIn("sample-",json.dumps(r))
            self.assertNotIn("Example A",json.dumps(r))
            self.assertIn("IP clusters",results.render(r))
        db=sqlite3.connect(self.root/"run"/"history.sqlite3")
        try:
            history=[json.loads(x[0]) for x in db.execute("SELECT record FROM events ORDER BY id")]
            self.assertEqual([h["phase"] for h in history],["explore","register","confirm","confirm"])
            self.assertEqual(history[-1]["output_sha256"],again["output_sha256"])
        finally:
            db.close()
        b["summary"]["groups"][0]["matched"]+=1
        b["output_sha256"]=study.fingerprint({k:v for k,v in b.items() if k!="output_sha256"})
        with self.assertRaises(ValueError):
            results.render(b)
        self.write(list(reversed(self.rows)))
        with self.assertRaises(ValueError):
            self.execute("confirm")

    def test_parquet_projection_and_duplicate(self):
        data=self.rows+[self.rows[0]]
        path=self.root/"sample.parquet"
        pq.write_table(pa.Table.from_pylist(data),path)
        r=study.scan([path],self.plan,"explore")
        self.assertEqual(r["duplicate_rows"],1)
        self.assertEqual(r["summary"],self.execute("explore")["summary"])
        w=wildchat.analyze([path],["Example A"],deduplicate=True)
        self.assertEqual((w["duplicate_rows"],w["matched_rows"]),(1,80))
        self.assertIn("80/240",results.render(dict(w,dataset_version="example")))

    def test_model_and_time(self):
        with self.assertRaises(ValueError):
            self.execute("explore",groups=[{},dict(model="A")])
        g=[dict(until="2024-01-01"),{"from":"2024-01-01"}]
        r=self.execute("explore",groups=g)
        self.assertEqual(r["summary"]["groups"][0]["eligible"],0)
        self.assertGreater(r["summary"]["groups"][1]["eligible"],0)
        del self.rows[0]["hashed_ip"]
        self.write(self.rows)
        with self.assertRaises(ValueError):
            study.scan([self.path],self.plan,"confirm")

    def test_turn_language_word_regex(self):
        r=row(1,"A","know")
        r["conversation"].append(dict(role="user",content="No",language="Japanese"))
        self.write([r])
        def hits(term,**kwargs):
            return wildchat.analyze([self.path],[term],**kwargs)["matched_turns"]
        self.assertEqual(hits("no"),1)
        self.assertEqual(hits("no",match="substring"),2)
        self.assertEqual(hits("no",match="word"),1)
        self.assertEqual(hits("no",match="word",turn_language="English"),0)
        self.assertEqual(hits(r"\bno\b",match="regex",turn_language="Japanese"),1)
        with self.assertRaises(ValueError):
            hits("(",match="regex")

    def test_shared_clusters_are_resampled_jointly(self):
        r=cluster.summarize([[0,1,0,1,50],[1,1,1,1,50]],2,42,1000)
        self.assertEqual(r["difference"],0)
        self.assertIsNone(r["difference_ci95"])
        self.assertIsNotNone(r["groups"][0]["ci95"])
        self.assertEqual(r["interval_status"],"degenerate_interval")

    def test_study_to_response(self):
        import review
        self.execute("register")
        result=self.execute("confirm")
        raw=json.dumps(result).encode()
        case=review.initialize("## R1.1\nExample",self.root/"cases")
        (case/"S1.json").write_bytes(raw)
        evidence=review.parse(review.read(case/"evidence.json"))
        evidence["issues"]["R1.1"].update(manuscript="Example",basis="Example",limitations="Example",
                                        decision="answer",sources=["S1"])
        evidence["sources"]["S1"]=dict(file="S1.json",sha256=review.digest(raw),locator="Example",
                                       verified=True,sampling_limits="Example")
        (case/"evidence.json").write_text(json.dumps(evidence),encoding="utf8")
        (case/"response.md").write_text("## R1.1\n[S1]",encoding="utf8")
        report=review.export(case,"draft")
        # v2.2: the unreplayed result keeps the case draft_only (a review item, not a failure).
        self.assertEqual(report["fail"],[])
        self.assertIn("S1:replay_required",report["review_required"])
        self.assertEqual(report["verdict"],"draft_only")
        self.assertIn("Unverified split",review.read(case/report["folder"]/"response.md"))
        self.assertNotIn("Held-out",results.render(result))
        result["registration"]["plan_sha256"]="0"*64
        result["output_sha256"]=study.fingerprint({k:v for k,v in result.items() if k!="output_sha256"})
        with self.assertRaises(ValueError):
            results.render(result)

    def test_high_frequency_cluster(self):
        r=cluster.summarize([[0,1,100],[100,100,1]],1,2,2000)
        g=r["groups"][0]
        self.assertEqual(g["fraction"],.5)
        self.assertAlmostEqual(g["cluster_any_fraction"],1/101)
        self.assertIsNone(g["ci95"])
        self.assertEqual(g["interval_status"],"concentrated_clusters")
        self.assertLess(g["effective_clusters"],4)
        self.assertIsNone(cluster.summarize([[0,1,3]],1,42,1000)["groups"][0]["ci95"])


class PairTests(unittest.TestCase):
    def compare(self,cells):
        return stats_check.analyze(dict(family="Example",planned_count=1,
            comparisons=[dict(id="A",basis="paired",pairs=cells)]))

    def test_exact(self):
        data=self.compare([4,1,9,2])
        r=data["comparisons"][0]
        self.assertAlmostEqual(r["p_mcnemar_exact"],22/1024)
        self.assertAlmostEqual(r["difference_a_minus_b"],-.5)
        self.assertNotIn("difference_ci95_newcombe",r)
        self.assertIn("Exact McNemar",results.render(data))
        self.assertEqual(self.compare([4,0,0,2])["comparisons"][0]["p_holm"],1.)
        for bad in ([0,0,0,0],[1,-1,2,3],[2,3],[True,1,2,3]):
            with self.assertRaises(ValueError):
                self.compare(bad)

    def test_mixed_family(self):
        data=stats_check.analyze(dict(family="Example",planned_count=2,comparisons=[
            dict(id="A",basis="paired",pairs=[2,0,10,1]),
            dict(id="B",basis="independent_samples",a=[6,8],b=[1,5])]))
        self.assertAlmostEqual(data["comparisons"][0]["p_holm"],4/1024)
        self.assertIn("Newcombe",results.render(data))
        r=self.compare([2,0,2000,1])["comparisons"][0]
        self.assertIsNone(r["p_holm"])
        self.assertAlmostEqual(r["log10_p_holm"],-1999*0.3010299956639812)
