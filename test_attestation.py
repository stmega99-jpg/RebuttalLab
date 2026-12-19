"""Signature tests. All reviewer keys live in an isolated temporary directory."""
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import attestation as att
import review


class SignatureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.keys = self.root/"keys"
        self.private = self.keys/att.PRIVATE
        self.public = self.keys/att.PUBLIC
        self.password = secrets.token_bytes(24).hex().encode()
        att.keygen(self.keys, self.password)
        self.packet = self.root/"review"
        self.packet.mkdir()
        self.body = b"## R1.1\n\nExample answer.\n"
        self.record = dict(snapshot="0"*64, response_sha256=hashlib.sha256(self.body).hexdigest(),
                           issues={"R1.1": {"approved": True, "reason": "Example"}})
        self.bundle = dict(snapshot=self.record["snapshot"],
                           response_sha256=self.record["response_sha256"], ids=["R1.1"])
        (self.packet/"response.md").write_bytes(self.body)
        (self.packet/"bundle.json").write_bytes(att._json(self.bundle))
        self.write_record()

    def write_record(self):
        (self.packet/att.RECORD).write_bytes(att._json(self.record))

    def test_encrypted_key_and_no_overwrites(self):
        self.assertTrue(self.private.read_bytes().startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----"))
        with self.assertRaises(FileExistsError):
            att.keygen(self.keys, self.password)
        with self.assertRaises(ValueError):
            att.keygen(self.packet/"keys", self.password)
        with self.assertRaises(ValueError):
            att.sign(self.packet, self.private, b"example")
        self.assertFalse((self.packet/att.SIGNATURE).exists())
        att.sign(self.packet, self.private, self.password)
        with self.assertRaises(FileExistsError):
            att.sign(self.packet, self.private, self.password)

    def test_exact_bytes_and_expected_record(self):
        att.sign(self.packet, self.private, self.password)
        self.assertTrue(att.verify(self.packet, self.public, self.record))
        self.assertFalse(att.verify(self.packet, self.public, dict(self.record, snapshot="9"*64)))
        f = self.packet/att.RECORD
        f.write_bytes(f.read_bytes()+b"\n")
        self.assertFalse(att.verify(self.packet, self.public))
        self.write_record()
        (self.packet/att.SIGNATURE).write_bytes(b"invalid")
        self.assertFalse(att.verify(self.packet, self.public))

    def test_reject_missing_wrong_or_local_key(self):
        self.assertFalse(att.verify(self.packet, self.public))
        att.sign(self.packet, self.private, self.password)
        second = self.root/"other"
        att.keygen(second, self.password)
        self.assertFalse(att.verify(self.packet, second/att.PUBLIC))
        self.assertFalse(att.verify(self.packet, second/"missing"))
        self.assertFalse(att.verify(self.packet, self.private))
        (self.packet/att.PUBLIC).write_bytes(self.public.read_bytes())
        self.assertFalse(att.verify(self.packet, self.packet/att.PUBLIC))

    def test_template_and_modified_packet(self):
        self.record["issues"]["R1.1"]["approved"] = None
        self.write_record()
        with self.assertRaises(ValueError):
            att.sign(self.packet, self.private, self.password)
        self.record["issues"]["R1.1"]["approved"] = True
        self.write_record()
        (self.packet/"response.md").write_bytes(self.body+b"Modified")
        with self.assertRaisesRegex(ValueError, "changed_response"):
            att.sign(self.packet, self.private, self.password)
        self.assertFalse((self.packet/att.SIGNATURE).exists())

    def test_detached_signature_in_separate_process(self):
        self.record["issues"]["R1.1"]["approved"] = False
        self.write_record()
        att.sign(self.packet, self.private, self.password)
        # A valid signature may authenticate a rejection. It is not approval.
        result = subprocess.run([sys.executable, "-B", att.__file__, "verify", self.packet, self.public],
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"action": "verify", "success": True})
        self.assertNotIn(b"Example", result.stdout+result.stderr)
        self.assertNotIn(self.password, result.stdout+result.stderr)

    def test_reject_unbound_and_duplicate_records(self):
        f = self.packet/att.RECORD
        del self.record["response_sha256"]
        self.write_record()
        with self.assertRaisesRegex(ValueError, "bad_digest"):
            att.sign(self.packet, self.private, self.password)
        f.write_bytes(b'{"snapshot":"A","snapshot":"B"}')
        with self.assertRaisesRegex(ValueError, "duplicate_key"):
            att.sign(self.packet, self.private, self.password)

    def test_packet_excludes_original_inputs(self):
        case = self.root/"input"
        case.mkdir()
        (case/"private.txt").write_bytes(b"Example A")
        (case/"reviews.md").write_bytes(b"Example A")
        (case/"manuscript.txt").write_bytes(b"Example A")
        target = self.root/"output"
        report = dict(self.bundle, errors=[], fail=[])
        with patch.object(review, "check", return_value=(report, self.body.decode(), self.record)):
            att.packet(case, target)
            with self.assertRaisesRegex(ValueError, "reviews_failed_screening"):
                att.packet(case, self.root/"comments", include_reviews=True)
        self.assertEqual({p.name for p in target.iterdir()}, {"response.md", att.RECORD, "bundle.json"})
        for path in target.iterdir():
            self.assertNotIn(b"Example A", path.read_bytes())
        form = json.loads((target/att.RECORD).read_bytes())
        self.assertIsNone(form["issues"]["R1.1"]["approved"])

    def test_signed_export_from_separate_packet(self):
        case = review.initialize("## R1.1\nExample question", self.root/"cases",
                                 raw="Example question")
        evidence = review.parse(review.read(case/"evidence.json"))
        evidence["issues"]["R1.1"].update(manuscript="Example", basis="Example",
                                         limitations="Example", decision="answer")
        (case/"evidence.json").write_bytes(att._json(evidence))
        (case/"response.md").write_bytes(self.body)
        policy=review.parse(review.read(case/"policy.json"))
        policy["reviewer_key_sha256"]=att.fingerprint_file(self.public)
        (case/"policy.json").write_bytes(att._json(policy))
        target = self.root/"separate"
        att.packet(case, target, include_reviews=True,include_evidence=True)
        form = json.loads((target/att.RECORD).read_bytes())
        form["issues"]["R1.1"] = {"approved": True, "reason": "Example"}
        (target/att.RECORD).write_bytes(att._json(form))
        att.sign(target, self.private, self.password)
        for name in (att.RECORD, att.SIGNATURE):
            (case/name).write_bytes((target/name).read_bytes())
        # v2.2 (P0): the v2.1 signature still verifies byte for byte, but the record is
        # legacy history and never makes a case submission_ready (SPEC 2).
        self.assertTrue(att.verify(case, self.public))
        report = review.export(case, "submission", reviewer_key=self.public, strict=True)
        self.assertEqual(report["independent"], "legacy")
        self.assertEqual(report["verdict"], "draft_only")
        self.assertIn("legacy_attestation_ignored", report["errors"])
        self.assertNotIn("folder", report)
        (case/att.RECORD).write_bytes(att._json(form)+b"\n")
        self.assertFalse(att.verify(case, self.public))
        report = review.export(case, "submission", reviewer_key=self.public, strict=True)
        self.assertNotIn("folder", report)
        self.assertEqual(list(case.glob("checked-*"))+list(case.glob("submission-*")), [])

    def test_materials_and_key_policy(self):
        case=review.initialize("## R1.1\nExample",self.root,raw="Example")
        (case/"response.md").write_bytes(self.body)
        evidence=review.parse(review.read(case/"evidence.json"))
        evidence["issues"]["R1.1"].update(manuscript="Example",basis="Example",
                                         limitations="Example",decision="answer")
        (case/"evidence.json").write_bytes(att._json(evidence))
        (case/"original.tex").write_bytes(b"Example A")
        (case/"revised.tex").write_bytes(b"Example B")
        policy=review.parse(review.read(case/"policy.json"))
        fingerprint=att.fingerprint_file(self.public)
        def set_policy(**extra):
            (case/"policy.json").write_bytes(att._json(policy|extra))
        def check():
            return review.check(case,True,strict=True,reviewer_key=self.public)[0]
        self.assertIn("reviewer_key_pin_required",check()["errors"])
        set_policy(reviewer_key_sha256=fingerprint,author_key_sha256=fingerprint)
        self.assertIn("reviewer_key_is_author",check()["errors"])
        set_policy(reviewer_key_sha256=fingerprint)
        for complete in (False,True):
            target=self.root/str(complete)
            att.packet(case,target,strict=True,include_reviews=True,include_evidence=True,include_diff=complete)
            form=json.loads((target/att.RECORD).read_bytes())
            form["issues"]["R1.1"]=dict(approved=True,reason="Example")
            (target/att.RECORD).write_bytes(att._json(form))
            saved=(target/"evidence.json").read_bytes()
            (target/"evidence.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError,"changed_material"):
                att.sign(target,self.private,self.password)
            (target/"evidence.json").write_bytes(saved)
            att.sign(target,self.private,self.password)
            for name in (att.RECORD,att.SIGNATURE):
                (case/name).write_bytes((target/name).read_bytes())
            # v2.2 (P0): a v2.1 signed record is legacy history, with or without the diff.
            # Material completeness is re-tested on the v2.2 record in test_v22_p1a.
            self.assertEqual(check()["verdict"],"draft_only")
            self.assertIn("legacy_attestation_ignored",check()["errors"])
            if complete:
                (target/"revision.diff").write_bytes(b"Changed")
                self.assertFalse(att.verify(target,self.public))
        set_policy(reviewer_key_sha256="0"*64)
        self.assertFalse(att.verify(case,self.public))
        set_policy(reviewer_key_sha256=fingerprint)
        (case/"private.txt").write_bytes(b"Example B")
        with self.assertRaisesRegex(ValueError,"material_failed_screening"):
            att.packet(case,self.root/"blocked",include_diff=True)
        self.assertFalse((self.root/"blocked").exists())


if __name__ == "__main__":
    unittest.main()
