"""v2.2 delivery condition 3: one case from init to signing, final conversion and re-reading.

The commands run as a person runs them (``python review.py ...`` in a new process), except the
two that ask for a passphrase at a terminal (key generation and signing). Those are called
through the same functions, and the command line is checked to refuse a missing terminal.
Covered: change after signing, missing input, unsupported formats, v2.1 material (old exports,
old decision files and an old local result), and no partial output when an export fails.
The anonymity test lists every file the flow created and screens every file meant for others.
Synthetic data only; no network.
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import attestation as att
import execution_record
import ledger
import review
import study
from test_v22_p1a import Case

HERE = Path(__file__).resolve().parent
DOI = " (doi:10.0000/example) [S1]."
SOURCE = " doi:10.0000/example"
PRIVATE_NAMES = ("Hanako Suzuki", "鈴木 花子")
# Output of v2.1 stats_check.py for the same counts (planned_count 1, A 1/10, B 3/10).
V21_RESULT = json.dumps({
    "family": "Example", "planned_count": 1,
    "comparisons": [{"id": "A", "basis": "unknown", "a": [1, 10], "b": [3, 10], "rate_a": 0.1,
                     "rate_b": 0.3, "difference_a_minus_b": -0.2}],
    "warnings": ["family_and_design_self_reported", "single_comparison_family"],
    "python": "3.13.0", "inference": "withheld", "reasons": ["independence_unverified"]}, indent=2) + "\n"


class Flow(Case):
    """A public source behind AC.1 and a completion claim in R1.Q1 backed by a run log."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/"inputs").mkdir()
        (self.root/"inputs"/"comments.md").write_text(self.COMMENTS, encoding="utf-8")
        (self.root/"inputs"/"raw.txt").write_text(self.RAW, encoding="utf-8")
        (self.root/"inputs"/"runs.csv").write_text(
            "run_id,inputs,outputs,version\nrun-7,data.csv sha256 1f2e,out.json sha256 3c4d,python 3.13\n"
            "run-8,data.csv sha256 1f2e,out2.json sha256 5e6f,python 3.13\n", encoding="utf-8")
        (self.root/"ws").mkdir()
        made = self.cli("review.py", "init", self.root/"inputs"/"comments.md",
                        "--raw", self.root/"inputs"/"raw.txt", "--workspace", self.root/"ws")
        self.assertEqual(made.returncode, 0, made.stderr)
        self.run = self.root/"ws"/json.loads(made.stdout)["run"]
        self.ev = review.parse(review.read(self.run/"evidence.json"))
        for item in self.ev["issues"].values():
            # Private notes may name the authors; they must never reach a shared file.
            item.update(manuscript="鈴木 花子の原稿 2節", basis="見本の説明", limitations="見本の限界",
                        decision="answer")
        self.save()
        self.put("private.txt", "\n".join(PRIVATE_NAMES) + "\n")
        self.paper("Ours reached 40% and the baseline 30%" + DOI, "Ours reached 40% and the baseline 30%" + SOURCE)
        self.answer(R1_Q1="We reran the analysis and the result held.",
                    AC_1="Ours reached 40% and the baseline 30%" + DOI)
        self.keys = self.root/"keys"
        self.password = secrets.token_hex(16).encode()
        att.keygen(self.keys, self.password)
        self.public = self.keys/att.PUBLIC
        policy = review.parse(review.read(self.run/"policy.json"))
        self.put("policy.json", policy | {"reviewer_key_sha256": att.fingerprint_file(self.public)})

    def cli(self, script, *args, **kw):
        return subprocess.run([sys.executable, "-B", str(HERE/script), *map(str, args)], capture_output=True,
                              text=True, cwd=self.root, stdin=subprocess.DEVNULL,
                              timeout=kw.pop("timeout", 300), **kw)  # r1: a wait for input fails, never hangs

    def json_cli(self, script, *args):
        result = self.cli(script, *args)
        return result.returncode, json.loads(result.stdout)

    def decide_completion(self):
        """The person names the run in the decision file, reads the copied fields and decides."""
        code, prepared = self.json_cli("review.py", "prepare", self.run, "--runs", self.root/"inputs"/"runs.csv")
        self.assertEqual(code, 0)
        (item,) = prepared["next"]
        self.assertEqual((item["kind"], item["status"], item["location"]), ("completion", "pending", "response.md:2:1"))
        table = review.read(self.run/ledger.FOLDER/"review-table.md")
        self.assertIn("run_id 欄に一つ書くと", table)
        self.assertIn("run-7, run-8", table)
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][item["id"]]
        self.assertEqual((entry["decision"], entry["reason"]), ("", ""))  # nothing approved for the person
        entry["fields"]["run_id"] = "run-7"
        self.put(ledger.FILE, decisions)
        code, prepared = self.json_cli("review.py", "prepare", self.run, "--runs", self.root/"inputs"/"runs.csv")
        self.assertEqual(prepared["next"][0]["prefilled_from"], ["実行ログ run-7"])
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][item["id"]]
        self.assertEqual(entry["fields"]["outputs"], "out.json sha256 3c4d")
        self.assertEqual((entry["decision"], entry["reason"], entry["fields"]["stage"]), ("", "", ""))
        entry.update(decision="supported", reason="Opened out.json of run-7 and compared it")
        entry["fields"]["stage"] = "result"
        # r4: an execution or result claim must name a registered run. The person registers the
        # files of run-7 (synthetic here); the log's own fields above are unchanged.
        (self.run/"data.csv").write_text("synthetic input\n", encoding="utf-8")
        (self.run/"out.json").write_text("{}\n", encoding="utf-8")
        record = execution_record.register(self.run, "run-7", "python 3.13", ["out.json"], ["data.csv"])
        entry["fields"]["record_sha256"] = record["record_sha256"]
        self.put(ledger.FILE, decisions)

    def sign(self, packet):
        code, made = self.json_cli("attestation.py", "packet22", self.run, packet)
        self.assertEqual((code, made.get("success")), (0, True), made)
        record = json.loads((packet/att.RECORD22).read_text(encoding="utf-8"))
        claims = {c["claim_id"]: c for c in json.loads((packet/"claims.json").read_text(encoding="utf-8"))}
        for item in record["issues"].values():
            item.update(approved=True, reason="Each answer matches its comment")
        for item in record["completions"].values():  # r4: execution and result claims
            item.update(checked=True, reason="Sentence compared with the run record shown")
        for item in record["sources"].values():
            item.update(checked=True, reason="Table 1 compared")
        for cid, item in record["claims"].items():
            item.update(entity_id="ours" if claims[cid]["value"] == "40%" else "baseline", checked=True,
                        reason="Compared with Table 1")
        (packet/att.RECORD22).write_bytes(att._json(record))
        # The command asks for the passphrase at a terminal and refuses without one.
        refused = self.cli("attestation.py", "sign22", packet, self.keys/att.PRIVATE)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("interactive_terminal_required", refused.stdout + refused.stderr)
        self.assertFalse((packet/att.SIG22).exists())
        att.sign22(packet, self.keys/att.PRIVATE, self.password)
        for name in (att.RECORD22, att.SIG22):
            shutil.copy(packet/name, self.run/name)

    def ready(self):
        self.decide_completion()
        before = json.loads(self.cli("review.py", "check", self.run, "--strict").stdout)
        self.assertEqual(before["verdict"], "draft_only")
        self.sign(self.root/"packet")
        code, report = self.json_cli("review.py", "check", self.run, "--strict", "--reviewer-key", self.public)
        self.assertEqual((code, report["verdict"], report["fail"], report["review_required"]),
                         (0, "submission_ready", [], []))
        return report

    def export(self, out, *extra):
        return self.json_cli("review.py", "export", self.run, "--submission", "--strict", "--reviewer-key",
                             self.public, "--out", out, *extra)

    # -----------------------------------------------------------------------------------------

    def test_init_to_signed_submission_and_reread(self):
        report = self.ready()
        out = self.root/"submit"
        code, done = self.export(out)
        self.assertEqual(code, 0, done)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["response.md"])
        body = (out/"response.md").read_bytes()
        # Re-read the real file: its bytes are the ones checked and signed.
        self.assertEqual(review.digest(body), report["response_sha256"])
        self.assertEqual(done["file_sha256"], {"response.md": report["response_sha256"]})
        self.assertEqual(body.decode("utf-8"), "## R1.Q1\nWe reran the analysis and the result held.\n\n"
                                               "## AC.1\nOurs reached 40% and the baseline 30% (doi:10.0000/example).\n\n")
        self.assertNotIn(b"[S1]", body)
        # The same folder is never written twice.
        code, again = self.export(out)
        self.assertNotEqual(code, 0)
        self.assertEqual((out/"response.md").read_bytes(), body)

    def test_change_after_signing_blocks_the_submission(self):
        self.ready()
        self.put("response.md", review.read(self.run/"response.md").replace("result held", "result clearly held"))
        code, report = self.json_cli("review.py", "check", self.run, "--strict", "--reviewer-key", self.public)
        self.assertEqual(report["attestation"], "outdated")
        self.assertNotEqual(report["verdict"], "submission_ready")
        code, done = self.export(self.root/"submit")
        self.assertNotEqual(code, 0)
        self.assertFalse((self.root/"submit").exists())

    def test_missing_input_blocks_the_submission(self):
        self.ready()
        (self.run/"S1.source.json").unlink()
        code, done = self.export(self.root/"submit")
        self.assertNotEqual(code, 0)
        self.assertNotEqual(done.get("verdict"), "submission_ready")
        self.assertFalse((self.root/"submit").exists())

    def test_unsupported_formats_stop_without_output(self):
        self.ready()
        code, done = self.export(self.root/"submit", "--pdf")
        self.assertNotEqual(code, 0)
        self.assertIn("internal_contents_not_allowed_for_submission", done["errors"])
        self.assertFalse((self.root/"submit").exists())
        sheet = self.root/"inputs"/"runs.xlsx"
        sheet.write_bytes(b"PK\x03\x04 not a table")
        code, prepared = self.json_cli("review.py", "prepare", self.run, "--runs", sheet)
        self.assertNotEqual(code, 0)
        self.assertIn("unsupported_run_log_format", json.dumps(prepared))
        code, imported = self.json_cli("import_table.py", "observations", sheet, "--family", "Example",
                                       "--out", self.root/"replay-in")
        self.assertNotEqual(code, 0)
        self.assertFalse((self.root/"replay-in").exists())

    def test_no_partial_output_when_the_export_fails(self):
        self.ready()
        out = self.root/"submit"
        before = sorted(p.name for p in self.root.iterdir())
        with mock.patch.object(review, "screen_text", return_value=["synthetic_failure"]):
            refused = review.export(self.run, "submission", reviewer_key=self.public, strict=True, out=out)
        self.assertTrue(refused["refused"].startswith("submission_screening"))
        with mock.patch.object(review, "screen_text", side_effect=RuntimeError("disk")):
            with self.assertRaises(RuntimeError):
                review.export(self.run, "submission", reviewer_key=self.public, strict=True, out=out)
        self.assertFalse(out.exists())
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), before)  # no staging folder left

    def test_v21_material_is_history_only(self):
        self.decide_completion()
        # A v2.1 export folder and a v2.1 decision file with a forged approval.
        (self.run/"checked-20250101-000000").mkdir()
        (self.run/"checked-20250101-000000"/"response.md").write_text("old\n", encoding="utf-8")
        report = review.check(self.run, strict=True)[0]
        self.put("independent.json", dict(snapshot=report["snapshot"], response_sha256=report["response_sha256"],
                                          issues={k: dict(approved=True, reason="Old") for k in self.ev["issues"]}))
        (self.run/"independent.sig").write_bytes(b"old signature")
        legacy_bytes = {p: p.read_bytes() for p in self.run.rglob("*") if p.is_file()
                        and (p.name.startswith("independent") or "checked-" in str(p))}
        report = review.check(self.run, strict=True, reviewer_key=self.public)[0]
        self.assertIn("legacy_attestation_ignored", report["review_required"] + report["warnings"])
        self.assertIn("legacy_exports_present", report["review_required"] + report["warnings"])
        self.assertNotEqual(report["verdict"], "submission_ready")
        # A v2.2 signature is what counts; the old files stay as they were.
        self.sign(self.root/"packet")
        report = review.check(self.run, strict=True, reviewer_key=self.public)[0]
        self.assertEqual(report["verdict"], "submission_ready")
        self.assertEqual({p: p.read_bytes() for p in legacy_bytes}, legacy_bytes)
        # An explicit rejection in the old file that points at this version still blocks.
        old = json.loads(review.read(self.run/"independent.json"))
        old["issues"]["AC.1"]["approved"] = False
        self.put("independent.json", old)
        report = review.check(self.run, strict=True, reviewer_key=self.public)[0]
        self.assertIn("independent_review_rejected", report["fail"])
        self.assertEqual(report["verdict"], "blocked")

    def test_anonymity_of_every_created_file(self):
        self.ready()
        code, done = self.export(self.root/"submit")
        self.assertEqual(code, 0)
        created = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file())
        top = {p.split("/", 1)[0] for p in created}
        self.assertEqual(top, {"inputs", "ws", "keys", "packet", "submit"})
        # Files that leave the person: the submission and the packet the reviewer receives.
        shared = [p for p in created if p.split("/", 1)[0] in ("submit", "packet")]
        self.assertEqual(sorted(shared), ["packet/attestation.json", "packet/attestation.sig", "packet/bundle.json",
                                          "packet/claims.json", "packet/completions.json",  # r4
                                          "packet/response.md", "packet/sources.json",
                                          "submit/response.md"])
        secret_key = (self.keys/att.PRIVATE).read_bytes()
        for rel in created:
            data = (self.root/rel).read_bytes()
            text = data.decode("utf-8", "replace")
            with self.subTest(file=rel):
                if rel != "keys/" + att.PRIVATE:
                    self.assertNotIn(secret_key, data)  # the private key is never copied
                if rel in shared:
                    for name in PRIVATE_NAMES:
                        self.assertNotIn(name.lower(), text.lower())
                        self.assertNotIn(name.replace(" ", "").lower(), text.lower())
                    self.assertNotIn(str(self.root), text)  # no local paths
        # The name is still in the private notes, so the screen had something to keep out.
        self.assertIn("鈴木 花子", review.read(self.run/"evidence.json"))

    def test_a_name_in_the_answer_blocks_every_shared_output(self):
        self.decide_completion()
        self.answer(R1_Q1="We reran the analysis as Hanako Suzuki suggested and the result held.",
                    AC_1="Ours reached 40% and the baseline 30%" + DOI)
        report = review.check(self.run, strict=True, reviewer_key=self.public)[0]
        self.assertNotEqual(report["axes"]["anonymity"]["status"], "pass")
        with self.assertRaises(ValueError):
            att.packet22(self.run, self.root/"packet")
        self.assertFalse((self.root/"packet").exists())
        code, done = self.export(self.root/"submit")
        self.assertNotEqual(code, 0)
        self.assertFalse((self.root/"submit").exists())


class LocalResultFlow(unittest.TestCase):
    """Observation table -> counts -> local result -> replayed check; and a v2.1 result."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        rows = ["id,basis,unit,group,hit"] + [f"A,unknown,{g}{i},{g},{'yes' if i < k else 'no'}"
                                               for g, k in (("a", 1), ("b", 3)) for i in range(10)]
        (self.root/"log.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")

    def cli(self, script, *args, **kw):
        return subprocess.run([sys.executable, "-B", str(HERE/script), *map(str, args)], capture_output=True,
                              text=True, cwd=self.root, stdin=subprocess.DEVNULL,
                              timeout=kw.pop("timeout", 300), **kw)  # r1: a wait for input fails, never hangs

    def case(self, result_bytes, text):
        c = Case("run")
        c.root = self.root
        c.start(Case.COMMENTS, Case.RAW)
        (c.run/"S1.json").write_bytes(result_bytes)
        c.ev["sources"] = {"S1": dict(verified=True, file="S1.json", locator="Example",
                                      sha256=review.digest(result_bytes))}
        c.ev["issues"]["R1.Q1"]["sources"] = ["S1"]
        c.save()
        c.answer(R1_Q1="[S1]\n\n" + text)
        return c.run

    def test_observation_table_to_replayed_result(self):
        made = self.cli("import_table.py", "observations", self.root/"log.csv", "--family", "Example",
                        "--out", self.root/"replay-in")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        counted = self.cli("stats_check.py", self.root/"replay-in"/"plan.json")
        self.assertEqual(counted.returncode, 0, counted.stderr)
        result = counted.stdout.encode("utf-8")
        run = self.case(result, "Group B had a higher rate than group A.")
        # r3.1: the filler answer of AC.1 waits for a person first (confirmation_gates.gate).
        import confirmation_gates
        confirmation_gates.gate(self, run, [("AC.1", "Example answer.")],
                                replay_map=self.root/"replay-in"/"manifest.json")
        out = self.cli("review.py", "check", run, "--strict", "--replay", self.root/"replay-in"/"manifest.json")
        report = json.loads(out.stdout)
        self.assertEqual(report["verdict"], "submission_ready", report)
        # Without the replay inputs the result is not trusted.
        self.assertNotEqual(json.loads(self.cli("review.py", "check", run, "--strict").stdout)["verdict"],
                            "submission_ready")
        # The reversed statement is caught against the replayed counts.
        run = self.case(result, "Group A had a higher rate than group B.")
        report = json.loads(self.cli("review.py", "check", run, "--strict", "--replay",
                                     self.root/"replay-in"/"manifest.json").stdout)
        self.assertEqual(report["verdict"], "blocked")

    def test_v21_local_result_must_be_rerun(self):
        made = self.cli("import_table.py", "observations", self.root/"log.csv", "--family", "Example",
                        "--out", self.root/"replay-in")
        self.assertEqual(made.returncode, 0)
        run = self.case(V21_RESULT.encode("utf-8"), "Group B had a higher rate than group A.")
        report = json.loads(self.cli("review.py", "check", run, "--strict", "--replay",
                                     self.root/"replay-in"/"manifest.json").stdout)
        self.assertIn("S1:replay_mismatch", report["fail"])
        self.assertEqual(report["verdict"], "blocked")


if __name__ == "__main__":
    unittest.main()
