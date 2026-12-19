"""r4 Phase 1, SG-2: the independent reviewer also compares completion claims with run records.

The v2.2 signature code needs the `cryptography` package. These tests replace it with a small
stand-in whose "signature" is a keyed hash, so that the packet, the record, the binding and the
verdict logic run without the package. The stand-in proves nothing about real signatures; the
real-signature tests in test_v22_p1a.py and test_attestation.py cover those when the package is
installed. Synthetic data only; no network.
"""
import hashlib
import hmac
import json
import os
import shutil
import sys
import types
import unittest
from unittest import mock

import attestation as att
import execution_record as er
import ledger
import review
import testkit_r4
from test_r4_records import CLAIM, EDIT, EDITS, GOOD, MIXED
from test_v22_p1a import Case

SECRETS = {}


def fake_cryptography():
    """A minimal stand-in for the parts of `cryptography` that attestation.py uses."""
    class Enum:
        PEM = "PEM"; Raw = "Raw"; PKCS8 = "PKCS8"; SubjectPublicKeyInfo = "SPKI"

    ser = types.SimpleNamespace(Encoding=Enum, PublicFormat=Enum, PrivateFormat=Enum,
                                BestAvailableEncryption=lambda pw: ("enc", pw))

    class Public:
        def __init__(self, raw):
            self.raw = raw

        def public_bytes(self, encoding, form):
            return self.raw if encoding == "Raw" else b"PUB:" + self.raw.hex().encode()

        def verify(self, signature, data):
            secret = SECRETS[self.raw]
            if not hmac.compare_digest(signature, hmac.new(secret, data, hashlib.sha256).digest()):
                raise ValueError("bad signature")

    class Private:
        def __init__(self, secret):
            self.secret = secret
            self.raw = hashlib.sha256(secret).digest()
            SECRETS[self.raw] = secret

        @classmethod
        def generate(cls):
            return cls(os.urandom(32))

        def private_bytes(self, *args):
            return b"PRIV:" + self.secret.hex().encode()

        def public_key(self):
            return Public(self.raw)

        def sign(self, data):
            return hmac.new(self.secret, data, hashlib.sha256).digest()

    ser.load_pem_public_key = lambda data: Public(bytes.fromhex(data.decode()[4:]))
    ser.load_pem_private_key = lambda data, password=None: Private(bytes.fromhex(data.decode()[5:]))
    modules = {n: types.ModuleType(n) for n in (
        "cryptography", "cryptography.hazmat", "cryptography.hazmat.primitives",
        "cryptography.hazmat.primitives.serialization", "cryptography.hazmat.primitives.asymmetric",
        "cryptography.hazmat.primitives.asymmetric.ed25519")}
    modules["cryptography.hazmat.primitives"].serialization = ser
    modules["cryptography.hazmat.primitives.serialization"] = ser
    ed = modules["cryptography.hazmat.primitives.asymmetric.ed25519"]
    ed.Ed25519PrivateKey, ed.Ed25519PublicKey = Private, Public
    modules["cryptography.hazmat.primitives.asymmetric"].ed25519 = ed
    return modules


class IndependentBase(Case):
    """A case with a stand-in reviewer key and helpers; it has no tests of its own."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(sys.modules, fake_cryptography())
        patch.start()
        self.addCleanup(patch.stop)
        self.keys = self.root/"keys"
        att.keygen(self.keys, b"synthetic-passphrase")
        self.public = self.keys/att.PUBLIC
        policy = review.parse(review.read(self.run/"policy.json"))
        self.put("policy.json", policy | {"reviewer_key_sha256": att.fingerprint_file(self.public)})
        self.packet = self.root/"packet"

    # --- helpers ------------------------------------------------------------------------

    def claim_case(self, registered=True, stage="result", manual=None, text=CLAIM):
        self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")
        report = self.check()
        [item] = [c for c in report["claim_holds"] if c["kind"] == "completion"]
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        if manual:
            fields = dict(stage=stage, substitute=manual[0], scope=manual[1])
        else:
            fields = dict(GOOD, stage=stage)
            if registered:
                fields = testkit_r4.with_record(self.run, "supported", fields)
        data["items"][item["id"]].update(decision="supported", reason="Checked by hand")
        data["items"][item["id"]].setdefault("fields", {}).update(fields)
        self.put(ledger.FILE, data)
        self.gate([("AC.1", "Example answer.")], reviewer_key=self.public)
        return item["id"]

    def sign(self, mutate=None, packet=None):
        packet = packet or self.packet
        if packet.exists():
            shutil.rmtree(packet)
        record = att.packet22(self.run, packet)
        for section in ("issues",):
            for item in record[section].values():
                item.update(approved=True, reason="Answer matches its comment")
        for item in record["completions"].values():
            item.update(checked=True, reason="Sentence compared with the run record shown")
        if mutate:
            mutate(record)
        (packet/att.RECORD22).write_bytes(att._json(record))
        att.sign22(packet, self.keys/att.PRIVATE, b"synthetic-passphrase")
        for name in (att.RECORD22, att.SIG22):
            shutil.copy(packet/name, self.run/name)
        return record

    def report(self):
        return self.check(reviewer_key=self.public)



class Independent(IndependentBase):
    # --- what the reviewer sees ----------------------------------------------------------------

    def test_packet_lists_the_completion_claim_and_its_record(self):
        cid = self.claim_case()
        record = att.packet22(self.run, self.packet)
        self.assertEqual(list(record["completions"]), [cid])
        [view] = json.loads((self.packet/"completions.json").read_text(encoding="utf-8"))
        self.assertEqual((view["sentence"], view["stage"], view["basis"]), (CLAIM, "result", "registered"))
        self.assertEqual(view["run"]["version"], "code v1.2")
        self.assertEqual({a["name"] for a in view["run"]["artifacts"]}, {"in.csv", "out.csv"})
        self.assertTrue(all(len(a["sha256"]) == 64 for a in view["run"]["artifacts"]))
        text = (self.packet/"completions.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.run), text)             # no local path
        self.assertNotIn("synthetic file for", text)      # file contents are never copied
        self.assertNotIn("Checked by hand", text)         # the author's reason is not shown
        self.assertEqual(record["scope"], att.SCOPE22)
        self.assertIn("that the work took place is not verified", record["scope"])

    def test_a_clear_edit_is_not_listed(self):
        """Normal case: only claims that read as work are added to the reviewer's work."""
        self.claim_case(registered=False, stage="edit", text=EDIT)
        record = att.packet22(self.run, self.packet)
        self.assertEqual(record["completions"], {})

    def test_a_work_claim_labelled_as_interpretation_is_still_listed(self):
        """Counterexample: a written basis under an interpretation label is shown to the reviewer."""
        self.claim_case(manual=("Re-read the dated lab notebook entry", "Second ablation table only"),
                        stage="interpretation")
        att.packet22(self.run, self.packet)
        [view] = json.loads((self.packet/"completions.json").read_text(encoding="utf-8"))
        self.assertEqual((view["stage"], view["basis"], view["reads_as_work"]), ("interpretation", "manual", True))

    def test_a_signature_cannot_launder_an_unregistered_run_under_a_soft_label(self):
        """Counterexample: no packet is made while the decision names a run that is not registered."""
        self.put("response.md", f"## R1.Q1\n{CLAIM}\n\n## AC.1\nExample answer.\n")
        report = self.check()
        [item] = [c for c in report["claim_holds"] if c["kind"] == "completion"]
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        data["items"][item["id"]].update(decision="supported", reason="Checked by hand")
        data["items"][item["id"]].setdefault("fields", {}).update(
            stage="interpretation", run_id="run-9", inputs="notes.txt", outputs="notes-2.txt", version="draft 2")
        self.put(ledger.FILE, data)
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            att.packet22(self.run, self.packet)
        self.assertNotEqual(self.report()["verdict"], "submission_ready")

    def test_a_written_basis_under_a_soft_label_needs_and_gets_the_signature(self):
        self.claim_case(manual=("Re-read the dated lab notebook entry", "Second ablation table only"),
                        stage="edit")
        self.assertNotEqual(self.report()["verdict"], "submission_ready")
        self.sign()
        self.assertEqual(self.report()["verdict"], "submission_ready")

    def test_mixed_edit_sentences_are_listed_with_a_written_basis_and_need_the_signature(self):
        """Independent signature, counterexamples: an edit plus another report is listed for the
        reviewer, and without the signature the case is not ready."""
        for text in MIXED[:6]:
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.put("policy.json", review.parse(review.read(self.run/"policy.json"))
                         | {"reviewer_key_sha256": att.fingerprint_file(self.public)})
                self.claim_case(manual=("Re-read the dated lab notebook entry", "Second ablation table only"),
                                stage="edit", text=text)
                self.assertNotEqual(self.report()["verdict"], "submission_ready")
                att.packet22(self.run, self.root/"p")
                [view] = json.loads((self.root/"p"/"completions.json").read_text(encoding="utf-8"))
                self.assertEqual((view["stage"], view["basis"]), ("edit", "manual"))
                shutil.rmtree(self.root/"p")
                self.sign()
                self.assertEqual(self.report()["verdict"], "submission_ready", text)

    def test_mixed_edit_sentences_with_an_unregistered_run_get_no_packet(self):
        """A signature cannot launder an unregistered run: no packet is made."""
        for text in MIXED[:6]:
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.put("policy.json", review.parse(review.read(self.run/"policy.json"))
                         | {"reviewer_key_sha256": att.fingerprint_file(self.public)})
                self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")
                [item] = [c for c in self.check()["claim_holds"] if c["kind"] == "completion"]
                review.prepare(self.run)
                data = json.loads(review.read(self.run/ledger.FILE))
                data["items"][item["id"]].update(decision="supported", reason="Checked by hand")
                data["items"][item["id"]].setdefault("fields", {}).update(
                    stage="edit", run_id="run-9", inputs="notes.txt", outputs="notes-2.txt", version="draft 2")
                self.put(ledger.FILE, data)
                with self.assertRaisesRegex(ValueError, "case_not_ready"):
                    att.packet22(self.run, self.root/"p2")
                self.assertNotEqual(self.report()["verdict"], "submission_ready")

    def test_edits_alone_are_not_listed_and_need_no_signature(self):
        """Normal case: English, Japanese and mixed edit statements stay self-confirmed."""
        for text in EDITS:
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.put("policy.json", review.parse(review.read(self.run/"policy.json"))
                         | {"reviewer_key_sha256": att.fingerprint_file(self.public)})
                self.claim_case(registered=False, stage="edit", text=text)
                record = att.packet22(self.run, self.root/"p3")
                shutil.rmtree(self.root/"p3")
                self.assertEqual(record["completions"], {})

    def test_manual_basis_is_shown_in_full(self):
        self.claim_case(manual=("Re-read the dated lab notebook entry", "Second ablation table only"))
        att.packet22(self.run, self.packet)
        [view] = json.loads((self.packet/"completions.json").read_text(encoding="utf-8"))
        self.assertEqual(view["basis"], "manual")
        self.assertEqual(view["author_wrote"]["scope"], "Second ablation table only")
        self.assertNotIn("run", view)

    def test_private_name_in_a_file_name_stops_the_packet(self):
        """Counterexample: a registered file name that carries a registered private name."""
        self.put("policy.json", review.parse(review.read(self.run/"policy.json"))
                 | {"private_identifiers": {"authors": ["Zed Quillfeather"]}})
        self.claim_case()
        shutil.copy(self.run/"out.csv", self.run/"Zed-Quillfeather-out.csv")
        testkit_r4.with_record(self.run, "supported", dict(GOOD, run_id="run-2", outputs="Zed-Quillfeather-out.csv"))
        data = json.loads(review.read(self.run/ledger.FILE))
        [entry] = [e for e in data["items"].values() if e["kind"] == "completion"]
        entry["fields"].update(run_id="run-2", outputs="Zed-Quillfeather-out.csv",
                               record_sha256=er.assess(self.run)["run-2"]["record_sha256"])
        self.put(ledger.FILE, data)
        with self.assertRaisesRegex(ValueError, "material_failed_screening"):
            att.packet22(self.run, self.root/"packet2")

    def test_no_packet_while_the_completion_hold_is_open(self):
        self.put("response.md", f"## R1.Q1\n{CLAIM}\n\n## AC.1\nExample answer.\n")
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            att.packet22(self.run, self.packet)

    # --- the signed record and the verdict ---------------------------------------------------------

    def test_registered_claim_with_a_signature_is_independent(self):
        self.claim_case()
        self.sign()
        report = self.report()
        self.assertEqual(report["attestation"], "attested", report["errors"])
        self.assertEqual(report["verdict"], "submission_ready", report["errors"])
        self.assertEqual(report["assurance"]["kind"], "independent")
        self.assertTrue(any("実行・結果の完了報告" in line for line in report["assurance"]["covered"]))
        self.assertNotIn("独立した第三者による確認", "\n".join(report["assurance"]["not_covered"]))

    def test_manual_basis_needs_the_signature_and_the_signature_clears_it(self):
        self.claim_case(manual=("Re-read the dated lab notebook entry", "Second ablation table only"))
        before = self.report()
        self.assertNotEqual(before["verdict"], "submission_ready")
        self.assertIn("R1.Q1:completion_manual_basis", before["review_required"])
        self.sign()
        after = self.report()
        self.assertEqual(after["verdict"], "submission_ready", after["errors"])

    def test_record_without_the_completion_entry_is_refused(self):
        """Counterexample: a record signed for the old scope, without the completion section."""
        self.claim_case()
        record = self.sign()
        old = {k: v for k, v in record.items() if k != "completions"}
        (self.run/att.RECORD22).write_bytes(att._json(old))
        report = self.report()
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.assertNotEqual(report["attestation"], "attested")

    def test_completion_left_unchecked_cannot_be_signed(self):
        """Counterexample: the reviewer filled the issues but not the completion entry."""
        self.claim_case()
        record = att.packet22(self.run, self.packet)
        for item in record["issues"].values():
            item.update(approved=True, reason="Answer matches its comment")
        (self.packet/att.RECORD22).write_bytes(att._json(record))
        with self.assertRaisesRegex(ValueError, "incomplete_decision"):
            att.sign22(self.packet, self.keys/att.PRIVATE, b"synthetic-passphrase")

    def test_reviewer_rejecting_a_completion_blocks(self):
        self.claim_case()
        self.sign(mutate=lambda r: [i.update(checked=False, reason="Sentence says more than the record")
                                    for i in r["completions"].values()])
        report = self.report()
        self.assertIn("independent_review_rejected", report["fail"])
        self.assertEqual(report["verdict"], "blocked")
        self.assertEqual(report["attestation"], "rejected")

    def test_changed_output_after_signing_voids_the_signature_and_the_decision(self):
        self.claim_case()
        self.sign()
        (self.run/"out.csv").write_text("a different result\n", encoding="utf-8")
        report = self.report()
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.assertIn("R1.Q1:completion_run_changed", report["review_required"])
        self.assertNotEqual(report["attestation"], "attested")

    def test_new_registration_after_signing_voids_the_signature(self):
        self.claim_case()
        self.sign()
        testkit_r4.with_record(self.run, "supported", dict(GOOD, run_id="run-2", outputs="out2.csv"))
        self.assertEqual(self.report()["attestation"], "outdated")

    def test_signature_by_the_author_key_is_not_independent(self):
        self.claim_case()
        fingerprint = att.fingerprint_file(self.public)
        self.put("policy.json", review.parse(review.read(self.run/"policy.json"))
                 | {"author_key_sha256": fingerprint, "reviewer_key_sha256": fingerprint})
        self.assertIn("reviewer_key_is_author", self.report()["errors"])


if __name__ == "__main__":
    unittest.main()
