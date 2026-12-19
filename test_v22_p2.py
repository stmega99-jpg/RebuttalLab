"""v2.2 P2: fewer confirmation steps without weaker checks.

Positions to open, changed items first, reuse of evidence a person already recorded, the
execution log and the comparison table / observation log imports. Every test also checks that
nothing is approved for the person: decisions and reasons stay empty until they are written.
Synthetic data only.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import import_table
import ledger
import testkit_r4
import replay
import review
import stats_check
import study
from test_v22_p1a import Case

HERE = Path(__file__).resolve().parent


class Positions(Case):
    def test_submission_offset_maps_back_across_an_inserted_result(self):
        draft = "## R1.Q1\nBefore [S1] after Name here.\n"
        local = {"S1": "a much longer inserted local result"}
        text, _ = review.candidate_text(draft, local)
        at = text.index("Name")
        self.assertEqual(review.source_offset(draft, local, at), draft.index("Name"))
        inside = text.index("longer")
        self.assertEqual(review.source_offset(draft, local, inside), draft.index(" [S1]"))
        self.assertEqual(review.source_offset(draft, local, 3), 3)

    def test_prepare_gives_file_line_and_column(self):
        self.put("response.md", "## R1.Q1\nThank you.\n\nAdditional ablations confirm the effect.\n\n"
                                "## AC.1\nExample answer.\n")
        result = review.prepare(self.run)
        [item] = [n for n in result["next"] if n["kind"] == "completion"]
        self.assertEqual(item["location"], "response.md:4:1")
        table = review.read(self.run/ledger.FOLDER/"review-table.md")
        self.assertIn(item["id"] + "　completion　R1.Q1　response.md:4:1", table)
        self.assertEqual(review.line_column("a\nbc", 3), (2, 2))

    def test_open_items_come_before_cleared_ones(self):
        self.put("response.md", "## R1.Q1\nAdditional ablations confirm the effect.\n\n"
                                "## AC.1\nAdditional analyses confirm the gain.\n")
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        ids = sorted(data["items"])
        first, second = ids
        data["items"][first].update(decision="supported", reason="Checked")
        # r4: the old fixture ("r", "i", "o", "v") is now an invalid, empty entry; use a registered run.
        data["items"][first]["fields"].update(testkit_r4.with_record(
            self.run, "supported", dict(stage="result", run_id="run-1", inputs="in.csv", outputs="out.csv",
                                        version="v1")))
        data["items"][second].update(decision="supported", reason="")  # invalid: no reason
        self.put(ledger.FILE, data)
        review.prepare(self.run)
        rows = json.loads(review.read(self.run/ledger.FOLDER/"candidates.json"))["candidates"]
        self.assertEqual([r["status"] for r in rows], ["invalid", "cleared"])
        table = review.read(self.run/ledger.FOLDER/"review-table.md")
        self.assertLess(table.index("### 記入不備"), table.index("## 確認済み"))


class ChangedItems(Case):
    def entries(self):
        return json.loads(review.read(self.run/ledger.FILE))["items"]

    def test_edit_shows_the_item_first_and_carries_fields_but_not_the_decision(self):
        self.answer(R1_Q1="Additional ablations in run-7 confirm the effect.")
        [hold] = [h for h in self.check()["claim_holds"] if h["kind"] == "completion"]
        self.decide(hold["id"], "supported", stage="result", run_id="run-7", inputs="data v1",
                    outputs="table 3", version="2.0")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")
        self.answer(R1_Q1="Additional ablations in run-7 confirm the whole effect.")
        result = review.prepare(self.run)
        self.assertEqual(result["stale_decisions"], [hold["id"]])
        [item] = [n for n in result["next"] if n["kind"] == "completion"]
        self.assertEqual(item["status"], "changed")
        self.assertEqual(item["replaces"], [hold["id"]])
        entry = self.entries()[item["id"]]
        self.assertEqual((entry["decision"], entry["reason"]), ("", ""))
        self.assertEqual(entry["fields"]["run_id"], "run-7")
        self.assertEqual(entry["fields"]["stage"], "")  # the stage is decided again
        self.assertIn(hold["id"], entry["note"])
        # Nothing is approved by the carry-over: the edited claim is held until a person decides.
        self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")
        self.assertNotEqual(self.check()["verdict"], "submission_ready")
        # The earlier decision stays in the file as a record.
        self.assertEqual(self.entries()[hold["id"]]["decision"], "supported")
        # A later prepare still knows which issue the stale decision belonged to.
        result = review.prepare(self.run)
        self.assertEqual([n["status"] for n in result["next"] if n["kind"] == "completion"], ["changed"])

    def test_wrong_old_quote_is_not_carried(self):
        comment = EvidenceReuse.COMMENT
        self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", comment + "\n\nExample comment.")
        self.answer(R1_Q1=EvidenceReuse.ANSWER)
        holds = [h for h in self.check()["claim_holds"] if h["kind"] == "request"]
        for hold in holds:
            self.decide(hold["id"], "answered", answer_quote=EvidenceReuse.ANSWER)
        self.assertEqual(self.check()["axes"]["requests"]["status"], "pass")
        self.answer(R1_Q1="Section 6 describes them.")
        result = review.prepare(self.run)
        new = [h for h in self.check()["claim_holds"] if h["kind"] == "request"]
        self.assertEqual(len(new), 2)
        for item in new:
            self.assertNotIn(item["id"], [h["id"] for h in holds])
            self.assertEqual(self.entries()[item["id"]]["fields"]["answer_quote"], "")
        # r3.1: unclassified answer sentences are listed too; the request items are the ones checked.
        self.assertEqual({n["status"] for n in result["next"] if n["kind"] == "request"}, {"changed"})
        self.gate([("AC.1", "Example answer."), ("R1.Q1", "Section 6 describes them.")],  # r3.1
                  decide={"Section 6 describes them.": ("existing_content", {"location": "Section 6"})})


class EvidenceReuse(Case):
    COMMENT = "Please justify the choice of the threshold. Please justify the choice of the window size."
    ANSWER = "Section 5 now explains both settings in detail."

    def setUp(self):
        super().setUp()
        self.start(f"## R1.Q1\n{self.COMMENT}\n## AC.1\nExample comment.", self.COMMENT + "\n\nExample comment.")
        self.answer(R1_Q1=self.ANSWER)

    def test_one_answer_sentence_serves_two_requests_each_decided_once(self):
        result = review.prepare(self.run)
        first, second = [n["id"] for n in result["next"] if n["kind"] == "request"]  # r3.1
        self.decide(first, "answered", answer_quote=self.ANSWER)
        result = review.prepare(self.run)
        self.assertEqual(result["prefilled_entries"], 1)
        [item] = [n for n in result["next"] if n["kind"] == "request"]  # r3.1
        self.assertEqual((item["id"], item["prefilled_from"]), (second, [first]))
        entry = json.loads(review.read(self.run/ledger.FILE))["items"][second]
        self.assertEqual(entry["fields"]["answer_quote"], self.ANSWER)
        self.assertEqual(entry["decision"], "")
        # Still held: a pre-filled field is not an approval.
        self.assertEqual(self.check()["axes"]["requests"]["status"], "review_required")
        self.decide(second, "answered")
        self.assertEqual(self.check()["axes"]["requests"]["status"], "pass")
        report = self.gate([("AC.1", "Example answer."), ("R1.Q1", self.ANSWER)],  # r3.1
                           decide={self.ANSWER: ("existing_content", {"location": "Section 5"})})
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])

    def test_person_typed_fields_are_never_replaced(self):
        result = review.prepare(self.run)
        first, second = [n["id"] for n in result["next"] if n["kind"] == "request"]  # r3.1
        data = json.loads(review.read(self.run/ledger.FILE))
        data["items"][second]["fields"]["answer_quote"] = "my own words"
        self.put(ledger.FILE, data)
        self.decide(first, "answered", answer_quote=self.ANSWER)
        review.prepare(self.run)
        entry = json.loads(review.read(self.run/ledger.FILE))["items"][second]
        self.assertEqual(entry["fields"]["answer_quote"], "my own words")
        self.gate([("AC.1", "Example answer."), ("R1.Q1", self.ANSWER)],  # r3.1: other decisions keep it
                  decide={self.ANSWER: ("existing_content", {"location": "Section 5"})})
        entry = json.loads(review.read(self.run/ledger.FILE))["items"][second]
        self.assertEqual(entry["fields"]["answer_quote"], "my own words")

    def test_unresolved_items_cannot_be_approved_together(self):
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        self.assertTrue(all(e["decision"] == "" for e in data["items"].values()))
        self.assertFalse(hasattr(review, "approve_all"))
        self.assertNotIn("--all", review.read(HERE/"review.py"))


class RunLog(Case):
    def log(self, text, name="runs.csv"):
        path = self.root/name
        path.write_text(text, encoding="utf-8")
        return path

    def entry(self, kind="completion", issue="R1.Q1"):
        holds = [h for h in self.check()["claim_holds"] if h["kind"] == kind and h["issue"] == issue]
        return json.loads(review.read(self.run/ledger.FILE))["items"][holds[0]["id"]]

    def test_named_run_fills_run_fields_in_two_issues(self):
        self.answer(R1_Q1="Additional ablations in run-7 confirm the effect.",
                    AC_1="The robustness check in run-7 now shows the same gain.")
        log = self.log("run_id,inputs,outputs,version\nrun-7,data v1,table 3,code 2.0\nrun-70,x,y,z\n")
        result = review.prepare(self.run, runs=log)
        self.assertEqual(result["prefilled_entries"], 2)
        for issue in ("R1.Q1", "AC.1"):
            entry = self.entry(issue=issue)
            self.assertEqual(entry["fields"]["run_id"], "run-7")
            self.assertEqual(entry["fields"]["inputs"], "data v1")
            self.assertEqual((entry["decision"], entry["fields"]["stage"]), ("", ""))
        self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")

    def test_log_given_later_fills_untouched_entries(self):
        self.answer(R1_Q1="Additional ablations in run-7 confirm the effect.")
        review.prepare(self.run)
        self.assertEqual(self.entry()["fields"]["run_id"], "")
        review.prepare(self.run, runs=self.log('{"run_id":"run-7","inputs":"a","outputs":"b","version":"c"}\n',
                                               "runs.jsonl"))
        self.assertEqual(self.entry()["fields"]["run_id"], "run-7")

    def test_two_runs_in_one_paragraph_are_offered_not_chosen(self):
        self.answer(R1_Q1="Additional ablations in run-7 and run-8 confirm the effect.")
        review.prepare(self.run, runs=self.log("run_id,inputs,outputs,version\nrun-7,a,b,c\nrun-8,d,e,f\n"))
        self.assertEqual(self.entry()["fields"]["run_id"], "")
        table = review.read(self.run/ledger.FOLDER/"review-table.md")
        self.assertIn("該当する実行ID: run-7, run-8", table)

    def test_similar_ids_do_not_match(self):
        self.answer(R1_Q1="Additional ablations in run-70 confirm the effect.")
        review.prepare(self.run, runs=self.log("run_id,inputs,outputs,version\nrun-7,a,b,c\n"))
        self.assertEqual(self.entry()["fields"]["run_id"], "")

    def test_bad_logs_are_refused(self):
        self.answer(R1_Q1="Additional ablations in run-7 confirm the effect.")
        for text, name, code in [("run_id,inputs,outputs,version\nrun-7,a,b,c\nrun-7,a,b,c\n", "r.csv", "duplicate_run_id"),
                                 ("run_id,inputs,outputs\nrun-7,a,b\n", "r.csv", "invalid_run_log"),
                                 ("run_id,inputs,outputs,version\nrun-7,a,,c\n", "r.csv", "invalid_run_log_row"),
                                 ("run_id\tinputs\toutputs\tversion\nrun 7\ta\tb\tc\n", "r.tsv", "invalid_run_id"),
                                 ("x", "r.xlsx", "unsupported_run_log_format")]:
            with self.subTest(code=code):
                with self.assertRaises(review.Invalid) as caught:
                    review.prepare(self.run, runs=self.log(text, name))
                self.assertEqual(str(caught.exception), code)

    def test_local_result_cited_by_the_paragraph_fills_run_fields(self):
        self.local([6, 8], [1, 5], "Additional analyses [S1] confirm the effect.")
        review.prepare(self.run)
        sha = json.loads(review.read(self.run/"evidence.json"))["sources"]["S1"]["sha256"]
        fields = self.entry()["fields"]
        self.assertEqual(fields["run_id"], "S1 result " + sha[:16])
        self.assertEqual(fields["outputs"], "S1.json (sha256 " + sha[:16] + ")")
        self.assertIn("comparisons A (family Example)", fields["inputs"])
        self.assertIn("python", fields["version"])
        self.assertEqual(self.entry()["decision"], "")

    def test_cli_prints_positions_and_no_answer_text(self):
        secret_line = "Additional ablations in run-7 confirm the effect."
        self.answer(R1_Q1=secret_line)
        log = self.log("run_id,inputs,outputs,version\nrun-7,data v1,table 3,code 2.0\n")
        done = subprocess.run([sys.executable, "-B", str(HERE/"review.py"), "prepare", str(self.run),
                               "--runs", str(log)], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertTrue(any(n["location"] == "response.md:2:1" for n in out["next"]))
        self.assertNotIn("ablations", done.stdout)
        self.assertNotIn("data v1", done.stdout)


class Tables(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def table(self, text, name="t.csv"):
        path = self.root/name
        path.write_text(text, encoding="utf-8-sig")
        return path

    def test_comparison_table_gives_the_same_result_as_written_json(self):
        path = self.table("id,basis,a_hits,a_total,b_hits,b_total,both,a_only,b_only,neither\n"
                          "A,independent_samples,6,8,1,5,,,,\nP,paired,,,,,10,15,5,40\n")
        import_table.import_comparisons(path, "Example", self.root/"in")
        plan = json.loads((self.root/"in"/"plan.json").read_text())
        by_hand = dict(family="Example", planned_count=2, scope=dict(comparisons=["A", "P"]),
                       comparisons=[dict(id="A", basis="independent_samples", a=[6, 8], b=[1, 5]),
                                    dict(id="P", basis="paired", pairs=[10, 15, 5, 40])])
        self.assertEqual(plan, by_hand)
        result = stats_check.analyze(plan)
        self.assertNotIn("family_scope_undeclared", result["warnings"])
        family = json.loads((self.root/"in"/"family.json").read_text())
        self.assertEqual(family["comparisons"], [dict(id="A", basis="independent_samples"),
                                                 dict(id="P", basis="paired")])

    def test_observation_log_feeds_counts_and_replay_from_one_file(self):
        rows = ["id,basis,unit,group,hit,a,b"]
        rows += [f"A,independent_samples,u{i},{'a' if i < 8 else 'b'},{'yes' if i < 6 or 8 <= i < 9 else 'no'},,"
                 for i in range(13)]
        rows += ["P,paired,p1,,,true,false", "P,paired,p2,,,1,1", "P,paired,p3,,,0,TRUE"]
        path = self.table("\n".join(rows) + "\n")
        result = import_table.import_observations(path, "Example", self.root/"replay")
        self.assertEqual(result["observations"], 16)
        folder = self.root/"replay"
        plan = json.loads((folder/"plan.json").read_text())
        self.assertEqual(plan["comparisons"][0], dict(id="A", basis="independent_samples", a=[6, 8], b=[1, 5]))
        self.assertEqual(plan["comparisons"][1]["pairs"], [1, 1, 1, 0])
        raw = json.loads(study.encoded(stats_check.analyze(plan)))
        spec = json.loads((folder/"manifest.json").read_text())["S1"]
        proof = replay.verify(folder, spec, raw)
        self.assertEqual(proof["status"], "observations_replayed")
        # A changed count no longer replays.
        bad = dict(plan, comparisons=[dict(plan["comparisons"][0], a=[5, 8]), plan["comparisons"][1]])
        with self.assertRaises(ValueError):
            replay.verify(folder, spec, json.loads(study.encoded(stats_check.analyze(bad))))

    def test_invalid_tables_are_refused_and_leave_nothing(self):
        cases = [("id,basis,a_hits,a_total,b_hits,b_total\nA,independent_samples,9,8,1,5\n", "hits <= total"),
                 ("id,basis,a_hits,a_total,b_hits,b_total\nA,independent_samples,6,8,1,5\nA,unknown,1,2,1,2\n",
                  "Duplicate comparison ID"),
                 ("id,basis,a_hits,a_total,b_hits,b_total\nA,independent,6,8,1,5\n", "basis must be"),
                 ("id,basis,a_hits,a_total,b_hits,b_total\nA,independent_samples,6.0,8,1,5\n", "whole numbers"),
                 ("id,basis,a_hits,a_total,b_hits,b_total,both,a_only,b_only,neither\n"
                  "A,paired,6,8,1,5,1,1,1,1\n", "A paired comparison"),
                 ("id,basis,hits,a_total,b_hits,b_total\nA,unknown,6,8,1,5\n", "Unknown column"),
                 ("id,basis\nA,unknown\n", "Required columns"),
                 ("id,basis,a_hits,a_total,b_hits,b_total\nA B,unknown,6,8,1,5\n", "Comparison IDs")]
        for text, message in cases:
            with self.subTest(message=message):
                out = self.root/"out"
                with self.assertRaises(import_table.TableError) as caught:
                    import_table.import_comparisons(self.table(text), "Example", out)
                self.assertIn(message, str(caught.exception))
                self.assertFalse(out.exists())
                self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".")], [])

    def test_observation_errors(self):
        for text, message in [("id,basis,unit,group,hit\nA,unknown,u1,a,maybe\n", "true/false"),
                              ("id,basis,unit,group,hit\nA,unknown,u1,a,1\nA,unknown,u1,b,0\n", "unique"),
                              ("id,basis,unit,group,hit\nA,unknown,u1,a,1\nA,paired,u2,b,0\n", "more than one basis"),
                              ("id,basis,unit,group,hit\nA,unknown,u1,a,1\n", "both groups"),
                              ("id,basis,unit,group,hit\nA,unknown,u1,c,1\n", "group must be")]:
            with self.subTest(message=message):
                with self.assertRaises(import_table.TableError) as caught:
                    import_table.import_observations(self.table(text), "Example", self.root/"o")
                self.assertIn(message, str(caught.exception))
                self.assertFalse((self.root/"o").exists())

    def test_formats_and_existing_folders(self):
        good = "id,basis,a_hits,a_total,b_hits,b_total\nA,unknown,6,8,1,5\n"
        for name in ("t.xlsx", "t.json", "t"):
            with self.subTest(name=name):
                with self.assertRaises(import_table.TableError) as caught:
                    import_table.import_comparisons(self.table(good, name), "E", self.root/"x")
                self.assertIn("Unsupported format", str(caught.exception))
        (self.root/"x").mkdir()
        (self.root/"x"/"keep.txt").write_text("mine")
        with self.assertRaises(import_table.TableError):
            import_table.import_comparisons(self.table(good), "E", self.root/"x")
        self.assertEqual((self.root/"x"/"keep.txt").read_text(), "mine")
        path = self.root/"utf16.csv"
        path.write_bytes(good.encode("utf-16"))
        with self.assertRaises(import_table.TableError) as caught:
            import_table.import_comparisons(path, "E", self.root/"y")
        self.assertIn("UTF-8", str(caught.exception))
        tsv = self.table(good.replace(",", "\t"), "t.tsv")
        self.assertEqual(import_table.import_comparisons(tsv, "E", self.root/"z")["comparisons"], 1)

    def test_cli(self):
        path = self.table("id,basis,a_hits,a_total,b_hits,b_total\nA,unknown,6,8,1,5\n")
        done = subprocess.run([sys.executable, "-B", str(HERE/"import_table.py"), "comparisons", str(path),
                               "--family", "E", "--out", str(self.root/"cli")],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["files"], ["family.json", "plan.json"])
        done = subprocess.run([sys.executable, "-B", str(HERE/"import_table.py"), "comparisons", str(path),
                               "--family", "E", "--out", str(self.root/"cli")],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 1)
        self.assertIn("already exists", json.loads(done.stdout)["errors"][0])


if __name__ == "__main__":
    unittest.main()
