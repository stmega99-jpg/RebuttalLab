import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import review
from privacy import risks


EXAMPLE = Path(__file__).resolve().parent / "example"
SCRIPT = EXAMPLE.parent / "review.py"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.case = self.root / "見本"
        self.case.mkdir()
        for name in ("reviews.md", "response.md", "evidence.json", "S1.source.json", "queries.txt"):
            shutil.copyfile(EXAMPLE / name, self.case / name)
        self.response = review.read(self.case/"response.md")
        self.data = review.parse(review.read(self.case/"evidence.json"))

    def put(self, name, text):
        (self.case/name).write_text(text, encoding="utf-8")

    def write_data(self):
        self.put("evidence.json", review.pretty(self.data))

    def errors(self):
        return review.check(self.case)[0]["errors"]

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", SCRIPT, *args], capture_output=True,
                              env={**os.environ, "PYTHONIOENCODING": "cp932"}, timeout=20)

    def test_init_to_export(self):
        original = review.read(self.case/"reviews.md")
        run = review.initialize(original, self.root/"runs", 100, 700)
        # v2.2: export needs an explicit kind; omitting it stops with a reason.
        result = self.cli("export", run)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["errors"], ["export_kind_required"])
        result = self.cli("export", run, "--submission", "--strict")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("R1.2:empty_or_unfinished_answer", json.loads(result.stdout)["errors"])
        self.assertEqual(list(run.glob("checked-*"))+list(run.glob("submission-*")), [])
        for name in ("response.md", "evidence.json", "S1.source.json", "queries.txt"):
            shutil.copyfile(self.case/name, run/name)
        result = self.cli("export", run, "--draft")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        output = run/report["folder"]
        clean = self.response.replace(" [S1]", "")
        self.assertEqual(report["counts"]["chars"], len(clean))
        self.assertEqual(report["counts"]["words"], len(clean.split()))
        self.assertEqual(sorted(p.name for p in output.iterdir()), ["response.md"])
        self.assertEqual((output/"response.md").read_bytes(), clean.encode())
        self.assertEqual(review.parse(review.read(run/report["record"]))["errors"], report["errors"])
        internal = json.loads(self.cli("export", run, "--internal", "--evidence").stdout)
        self.assertIn("R1.2", review.read(run/internal["folder"]/"evidence.md"))
        self.assertNotEqual(review.export(run, "draft")["folder"], report["folder"])

    def test_bad_input_headings(self):
        for value in ("", "Review\n## R1.1\nExample", "## R1.1\n", "## R1.1\nA\n## R1.1\nB",
                      "## R2\nExample"):
            with self.subTest(value=value), self.assertRaises(review.Invalid):
                review.initialize(value, self.root)

    def test_missing_extra_and_pending(self):
        self.put("response.md", self.response.split("## R1.2")[0] + "## R2.1\nExample")
        self.assertIn("R1.2:missing_answer", self.errors())
        self.assertIn("unexpected_id", self.errors())
        self.put("response.md", self.response)
        self.data["issues"]["R1.1"]["pending"] = ["Example"]
        del self.data["issues"]["R1.2"]
        self.write_data()
        self.assertIn("R1.1:unresolved", self.errors())
        self.assertIn("R1.2:missing_evidence", self.errors())

    def test_limits_include_markdown(self):
        clean = self.response.replace(" [S1]", "")
        self.data.update(max_chars=len(clean)-1, max_words=len(clean.split())-1)
        self.write_data()
        self.assertEqual(review.check(self.case)[0]["fail"], ["over_max_words", "over_max_chars"])
        self.data["max_words"] = True
        self.write_data()
        with self.assertRaises(review.Invalid):
            self.errors()

    def test_numbers_and_citations(self):
        for original, bad, code in (("108", "180", "unmatched_number"),
                                    ("108", "108%", "unmatched_number"),
                                    ("108", "108 %", "unmatched_number"),
                                    ("108", "108 percent", "unmatched_number"),
                                    ("108", "− 108", "unmatched_number"),
                                    ("[S1]", "[S2]", "citation_mismatch"),
                                    ("[S1]", "", "citation_mismatch"),
                                    ("[S1]", "[S1] [1]", "unrecognized_citation")):
            self.put("response.md", self.response.replace(original, bad))
            self.assertIn("R1.2:"+code, self.errors())
        self.put("response.md", self.response)
        self.data["sources"]["S1"]["verified"] = False
        self.write_data()
        self.assertIn("S1:incomplete_verification", self.errors())

    def test_private_file_integrity(self):
        src = self.data["sources"]["S1"]
        del src["url"]
        src.update(file="S1.txt", sha256=review.digest(b"Example"))
        self.write_data()
        self.put("S1.txt", "Example")
        self.assertIn("S1:unstructured_result", self.errors())
        self.put("S1.txt", "Changed")
        self.assertIn("S1:source_digest_mismatch", self.errors())
        src["file"] = "../S1.txt"
        self.write_data()
        with self.assertRaises(review.Invalid):
            self.errors()

    def test_independent_record_bound_to_content(self):
        first = review.check(self.case, True)[0]
        self.assertIn("independent_signature_required", first["errors"])
        # v2.2: a v2.1 decision file is legacy history. It is reported, never counted as an
        # independent check, and a rejection bound to the current content keeps blocking.
        record = dict(snapshot=first["snapshot"], response_sha256=first["response_sha256"], issues={
            k: {"approved": True, "reason": "Example"} for k in self.data["issues"]})
        self.put("independent.json", review.pretty(record))
        legacy = review.check(self.case,True)[0]
        self.assertIn("independent_signature_required",legacy["errors"])
        self.assertIn("legacy_attestation_ignored",legacy["errors"])
        self.assertEqual(review.check(self.case,True,draft_only=True)[0]["verdict"],"draft_only")
        record["issues"]["R1.1"]["approved"] = False
        self.put("independent.json", review.pretty(record))
        self.assertIn("independent_review_rejected", self.errors())
        self.assertEqual(review.check(self.case)[0]["verdict"], "blocked")
        self.put("response.md", self.response+"\n")
        self.assertNotIn("independent_review_rejected", self.errors())
        self.assertNotEqual(review.check(self.case)[0]["verdict"], "submission_ready")

    def test_screening(self):
        for value in ("user@example.invalid", "C:\\Example\\file.txt", "https://example.invalid",
                      "(/home/example/file)", "(@example)", "(~/example)",
                      "００００-００００-００００-００００", "API_KEY = Example", "@example",
                      "Ex\u200bample", "ＥＸＡＭＰＬＥ"):
            self.assertTrue(risks(value, ["example"] if value == "ＥＸＡＭＰＬＥ" else []))
        self.put("private.txt", "Example")
        self.put("response.md", self.response+"\nExample")
        result = self.cli("export", self.case, "--submission", "--strict")
        self.assertIn("private_term", json.loads(result.stdout)["errors"])
        self.assertNotIn(b"Example", result.stdout+result.stderr)
        self.assertFalse(list(self.case.glob("checked-*")))

    def test_search_filter(self):
        self.put("policy.json",review.pretty(dict(mode="public",external_approved=True)))
        self.put("queries.txt", "user feedback\nresponse quality")
        self.assertFalse(review.queries(self.case)["errors"])
        self.put("private.txt", "Example")
        self.put("manuscript.txt", "This passage belongs to the manuscript.")
        self.put("queries.txt", "Example\nThis passage belongs to the manuscript\nHow many conversations are actually")
        result = self.cli("queries", self.case)
        self.assertNotIn(b"Example", result.stdout+result.stderr)
        self.assertEqual(json.loads(result.stdout)["errors"],
                         ["query_1:private_term", "query_2:copied_passage", "query_3:copied_passage"])
        self.assertIn("query_1:private_term", self.errors())

    def test_swapped_labels_despite_real_source(self):
        self.put("response.md", self.response.replace("74 LMSYS and 34 WildChat","34 LMSYS and 74 WildChat"))
        self.assertIn("R1.2:unverified_passage", self.errors())
        self.put("response.md",self.response)
        self.put("queries.txt","")
        self.assertIn("S1:missing_search_history", self.errors())

    def test_policy_before_search(self):
        self.assertIn("missing_policy", review.queries(self.case)["errors"])
        self.put("policy.json",'{"mode":"local"}')
        self.assertIn("local_mode_no_search",review.queries(self.case)["errors"])
        self.put("policy.json",'{"mode":"assisted","external_approved":true}')
        self.assertIn("missing_policy_venue_rules",self.errors())
        self.assertIn("missing_policy_disclosure",review.queries(self.case)["errors"])

    def test_malformed_json(self):
        self.put("evidence.json", '{"Example":1,"Example":2}')
        result = self.cli("check", self.case)
        self.assertEqual(json.loads(result.stdout)["errors"], ["duplicate_json_key"])
        self.assertNotIn(b"Example", result.stdout+result.stderr)


if __name__ == "__main__":
    unittest.main()
