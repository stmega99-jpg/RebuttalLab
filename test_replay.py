"""Offline checks against independent local inputs, using synthetic data only."""
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

import replay
import review
import stats_check
import study
import wildchat


class ReplayTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.case=review.initialize("## R1.1\nExample",self.root,raw="Example")
        self.manifest=self.root/"manifest.json"
        self.data=self.root/"sample.jsonl"
        self.plan=self.root/"plan.json"
        self.ledger=self.root/"log"/"history.sqlite3"
        # v2.2 (I-01, I-03): the registry is kept outside the workspace.
        self.registry=self.root/"registry"
        base=Path(__file__).resolve().parent
        shutil.copyfile(base/"study-sample.jsonl",self.data)
        self.config=json.loads((base/"study-example.json").read_bytes())
        self.spec=dict(plan=self.plan.name,files=[self.data.name])
        self.setup_manifest(self.config)

    def setup_manifest(self,plan):
        self.plan.write_bytes(study.encoded(plan))
        self.manifest.write_bytes(study.encoded({"S1":self.spec}))

    def attach(self,result):
        raw=study.encoded(result)
        (self.case/"S1.json").write_bytes(raw)
        obj=review.parse(review.read(self.case/"evidence.json"))
        obj["issues"]["R1.1"].update(manuscript="Example",basis="Example",limitations="Example",
                                    decision="answer",sources=["S1"])
        obj["sources"]["S1"]=dict(file="S1.json",sha256=review.digest(raw),locator="Example",
                                   verified=True,sampling_limits="Example")
        (self.case/"evidence.json").write_bytes(study.encoded(obj))
        (self.case/"response.md").write_bytes(b"## R1.1\n[S1]\n")

    def run_study(self):
        self.spec["ledgers"]=["log/history.sqlite3"]
        self.spec["registry"]="registry"
        self.setup_manifest(self.config)
        study.execute([self.data],self.config,"register",self.ledger.parent,registry=self.registry)
        result=study.execute([self.data],self.config,"confirm",self.ledger.parent,registry=self.registry)
        self.attach(result)
        return result

    def check(self):
        return review.check(self.case,strict=True,replay_map=self.manifest)[0]

    def test_registered_replay_is_read_only_and_scoped(self):
        self.run_study()
        original=self.ledger.read_bytes()
        refused=review.export(self.case,"submission",strict=True)
        self.assertIn("S1:replay_required",refused["errors"])
        self.assertNotIn("folder",refused)
        report,answer,_=review.check(self.case,strict=True,replay_map=self.manifest)
        self.assertEqual(report["errors"],[])
        self.assertEqual(report["verdict"],"submission_ready")
        self.assertIn("Registered split",answer)
        self.assertNotIn("Held-out",answer)
        self.assertNotIn(str(self.root),str(report))
        self.assertEqual(report["local_results"]["S1"]["confirmations"],1)
        self.assertEqual(original,self.ledger.read_bytes())
        other=self.root/"alternative"
        # The registry refuses a second registration of the same study elsewhere ...
        with self.assertRaises(ValueError):
            study.execute([self.data],self.config|dict(seed=7),"register",other,registry=self.registry)
        # ... so the second run here bypasses it, and only the listed ledger reveals it.
        for phase in ("register","confirm"):
            study.execute([self.data],self.config|dict(seed=7),phase,other)
        self.assertEqual(report["snapshot"],self.check()["snapshot"])
        self.spec["ledgers"].append("alternative/history.sqlite3")
        self.setup_manifest(self.config)
        again=self.check()
        # v2.2: several registered runs for one result allow selective reporting, so a person
        # has to confirm which run is reported (a warning only in v2.1).
        self.assertEqual(again["errors"],["S1:multiple_study_runs"])
        self.assertEqual(again["verdict"],"draft_only")
        self.assertEqual(again["local_results"]["S1"]["plans"],2)
        self.assertNotEqual(report["snapshot"],again["snapshot"])

    def test_forged_registration_and_missing_history(self):
        result=self.run_study()
        result["registration"]["time"]="2000-01-01T00:00:00+00:00"
        result.pop("output_sha256")
        result["output_sha256"]=study.fingerprint(result)
        self.attach(result)
        self.assertIn("S1:replay_mismatch",self.check()["errors"])
        self.ledger.unlink()
        self.assertIn("S1:replay_mismatch",self.check()["errors"])
        self.assertFalse(self.ledger.exists())

    def test_matching_rehashed_ledger_does_not_replace_input(self):
        result=self.run_study()
        result["group_totals"][0]["turns"]+=1
        result.pop("output_sha256")
        result["output_sha256"]=study.fingerprint(result)
        self.attach(result)
        db=sqlite3.connect(self.ledger)
        try:
            event=json.loads(db.execute("SELECT record FROM events WHERE id=2").fetchone()[0])
            event["output_sha256"]=result["output_sha256"]
            db.execute("UPDATE events SET record=? WHERE id=2",(json.dumps(event),))
            db.commit()
        finally:
            db.close()
        self.assertIn("S1:replay_mismatch",self.check()["errors"])

    def test_corpus_recomputed_from_input(self):
        plan=dict(dataset_version="sample",terms=["Example"])
        self.setup_manifest(plan)
        self.attach(wildchat.analyze([self.data],**plan))
        report=self.check()
        self.assertFalse(report["errors"])
        self.assertEqual(report["local_results"]["S1"]["status"],"corpus_replayed")
        self.data.write_bytes(self.data.read_bytes()+b"\n")
        self.assertIn("S1:replay_mismatch",self.check()["errors"])

    def test_binary_units_and_paired_cells(self):
        defs=[dict(id="A",basis="independent_samples"),dict(id="P",basis="paired")]
        # v2.2 (I-09): the full comparison plan is declared, so nothing waits for review.
        plan=dict(family="Example",planned_count=2,comparisons=defs,scope=dict(comparisons=["A","P"]))
        self.setup_manifest(plan)
        groups=[dict(id="A",unit=str(i),group="a" if i<2 else "b",hit=i==0) for i in range(4)]
        pairs=[dict(id="P",unit=str(i),a=i<2,b=i!=1) for i in range(3)]
        def write(rows):
            self.data.write_bytes(b"\n".join(map(study.encoded,rows)))
        write(groups+pairs)
        cells=[defs[0]|dict(a=[1,2],b=[0,2]),defs[1]|dict(pairs=[1,1,1,0])]
        self.attach(stats_check.analyze(plan|dict(comparisons=cells)))
        report=self.check()
        self.assertEqual(report["errors"],[])
        self.assertEqual(report["local_results"]["S1"]["status"],"observations_replayed")
        write(groups+pairs+[pairs[0]])
        self.assertIn("S1:replay_mismatch",self.check()["errors"])
        write(groups+pairs)
        cells[0].update(a=[2,2])
        self.attach(stats_check.analyze(plan|dict(comparisons=cells)))
        self.assertIn("S1:replay_mismatch",self.check()["errors"])

    def test_duplicate_keys_and_paths(self):
        self.manifest.write_bytes(b'{"S1":{},"S1":{}}')
        with self.assertRaises(ValueError):
            replay.manifest(self.manifest)
        for name in ("../sample.jsonl","/sample.jsonl","sample.jsonl:stream","./sample.jsonl"):
            with self.assertRaises(ValueError):
                replay.member(self.root,name,{".jsonl"})
