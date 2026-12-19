"""v2.2 P0: confidential names (audit I-17) and the split of verdict and outputs (I-18).

Each counterexample from the v2.1 audit is paired with a normal case. Synthetic data only.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ledger
import privacy
import review

NAME = "Taro Fictus"
GRANT = "JP99X99999"
SCRIPT = Path(__file__).resolve().parent/"review.py"


def pdf_of(path, *lines, color=(0, 0, 0)):
    """A stand-in for the author's compiled PDF (v2.2, I-15). Nothing is compiled from TeX."""
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((72, 72 + 18*i), line, fontsize=11, color=color)
    path.write_bytes(doc.tobytes())
    doc.close()


def tree(root):
    """Every file under root, relative path -> bytes (hidden staging folders included)."""
    # r1: as_posix, so the names compare with "folder/file" on Windows too.
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        raw = "Example question.\n\nExample comment."
        self.run = review.initialize("## R1.Q1\nExample question.\n## AC.1\nExample comment.",
                                     self.root, raw=raw)
        self.evidence = review.parse(review.read(self.run/"evidence.json"))
        for item in self.evidence["issues"].values():
            item.update(manuscript="見本", basis="見本の説明", limitations="見本の限界", decision="answer")
        self.put("evidence.json", self.evidence)
        self.put("private.txt", NAME+"\n"+GRANT+"\n")
        self.answer("Example answer.")

    def put(self, name, data):
        text = data if isinstance(data, str) else review.pretty(data)
        (self.run/name).write_bytes(text.encode())

    def answer(self, first, second="Example text."):
        self.put("response.md", f"## R1.Q1\n{first}\n\n## AC.1\n{second}\n")

    def check(self, **kw):
        return review.check(self.run, **kw)[0]

    def gate(self, expected=(("R1.Q1", "Example answer."), ("AC.1", "Example text.")), **kw):
        """r3.1: the filler answers wait for a person; improper decisions clear nothing; a proper
        decision clears them (confirmation_gates.gate)."""
        import confirmation_gates
        return confirmation_gates.gate(self, self.run, list(expected), **kw)


class NameVariants(Case):
    """I-17: a registered name in another spelling is a definite leak, not a pass."""

    DEFINITE = ("Fictus Taro", "Fictus, Taro", "Taro-Fictus", "Táro Fíctus", "ＴＡＲＯ　ＦＩＣＴＵＳ",
                "taro fictus", "Taro\u00adFictus", "In our earlier work (Fictus et al., 2023) we did so.",
                "We thank Dr. Fictus for help.", "See https://anonymous.4open.science/r/taro-fictus-1.")

    def test_counterexamples_block(self):
        policy = review.parse(review.read(self.run/"policy.json"))
        self.put("policy.json", policy | {"anonymous_hosts": ["anonymous.4open.science"]})
        for text in self.DEFINITE:
            with self.subTest(text=text):
                self.answer(text)
                report = self.check()
                self.assertEqual(report["verdict"], "blocked")
                self.assertEqual(report["axes"]["anonymity"]["status"], "fail")
                self.assertNotIn("Fictus", json.dumps(report, ensure_ascii=False))
                for kind in ("submission", "draft"):
                    done = review.export(self.run, kind, strict=True)
                    self.assertNotIn("folder", done)
        self.assertEqual(tree(self.run/"drafts"), {})
        self.assertFalse(list(self.run.glob("submission-*")))

    def test_japanese_name(self):
        self.put("private.txt", "架空 太郎\n")
        for text in ("架空太郎の研究", "架空・太郎", "太郎 架空"):
            with self.subTest(text=text):
                self.answer(text)
                self.assertIn("private_term", self.check()["fail"])

    def test_normal_text_is_not_flagged(self):
        self.put("private.txt", "Li Na\nTYL\n")
        for text in ("A linear model is styled here.", "Example answer."):
            with self.subTest(text=text):
                self.answer(text)
                report = self.check()
                self.assertEqual(report["axes"]["anonymity"]["status"], "pass")
                self.assertEqual(report["name_holds"], [])

    def test_ambiguous_name_is_held_and_decided_once(self):
        self.answer("Fictus et al. reported a related result.")
        report = self.check()
        self.assertEqual(report["verdict"], "draft_only")
        [hold] = report["name_holds"]
        self.assertEqual(hold["state"], "pending")
        self.assertEqual(hold["reason"], "name_in_citation")
        withheld = review.export(self.run, "draft")
        self.assertEqual(withheld["withheld"], "anonymity_name_review_open")
        prepared = review.prepare(self.run)
        # r3.1: the two answer sentences that no rule classifies get entries too.
        claim_holds = [h for h in report["claim_holds"] if h["kind"] == "claim"]
        self.assertEqual(sorted(h["issue"] for h in claim_holds), ["AC.1", "R1.Q1"])
        self.assertEqual(prepared["new_decision_entries"], 1 + len(claim_holds))
        self.assertNotIn("Fictus", review.read(self.run/"review"/"candidates.json"))
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][hold["id"]]
        self.assertFalse(entry["decision"])
        # A second prepare changes nothing and never overwrites a person's decision.
        self.assertEqual(review.prepare(self.run)["new_decision_entries"], 0)
        entry.update(decision="third_party_citation", reason="Cited work by other authors")
        self.put(ledger.FILE, decisions)
        cleared = self.check()
        self.assertEqual(cleared["name_holds"][0]["state"], "cleared")
        self.assertEqual(cleared["axes"]["anonymity"]["status"], "pass")
        self.assertEqual(review.prepare(self.run)["new_decision_entries"], 0)
        self.assertEqual(json.loads(review.read(self.run/ledger.FILE))["items"][hold["id"]]["decision"],
                         "third_party_citation")
        entry.update(decision="identifying")
        self.put(ledger.FILE, decisions)
        self.assertIn(hold["id"]+":name_hold_rejected", self.check()["fail"])
        # A decision without a reason, or for changed text, is not a decision.
        entry.update(decision="third_party_citation", reason="")
        self.put(ledger.FILE, decisions)
        unreasoned = self.check()
        self.assertEqual(unreasoned["name_holds"][0]["state"], "invalid")
        self.assertEqual(unreasoned["axes"]["anonymity"]["status"], "review_required")
        entry.update(reason="Cited work by other authors")
        self.put(ledger.FILE, decisions)
        self.answer("Fictus et al. reported the opposite result.")
        stale = self.check()
        self.assertNotEqual(stale["name_holds"][0]["id"], hold["id"])
        self.assertEqual(stale["name_holds"][0]["state"], "pending")
        self.assertIn(hold["id"], stale["stale_decisions"])

    def test_initials_are_held(self):
        for text in ("T. Fictus proposed this.", "As Fictus, T. noted."):
            with self.subTest(text=text):
                self.answer(text)
                report = self.check()
                self.assertEqual(report["axes"]["anonymity"]["status"], "review_required")
                self.assertEqual(report["name_holds"][0]["reason"], "name_initials")

    def test_finder_offsets_are_code_points(self):
        text = "前置き\r\nFictus Taro"
        found = privacy.name_findings(text, [("authors", NAME)])
        self.assertEqual([text[f["start"]:f["end"]] for f in found], ["Fictus Taro"])


class Outputs(Case):
    """I-18: submission output holds response.md only; internal files are inspected first."""

    def test_submission_contains_only_the_answer(self):
        self.gate()  # r3.1
        report = self.check()
        self.assertEqual(report["verdict"], "submission_ready")
        self.assertIn("この版の指定項目を確認済み", report["display"][0])
        self.assertIn("自己確認のみ", report["display"][1])
        before = tree(self.run)
        done = review.export(self.run, "submission", strict=True)
        after = tree(self.run)
        created = sorted(set(after) - set(before))
        self.assertEqual(created, sorted([done["folder"]+"/response.md", done["record"]]))
        self.assertEqual(after[done["folder"]+"/response.md"], review.read(self.run/"response.md").encode())
        self.assertEqual(done["file_sha256"]["response.md"], review.digest(after[done["folder"]+"/response.md"]))
        self.assertFalse(list(self.run.rglob(".staging-*")))
        out = self.root/"submit-here"
        elsewhere = review.export(self.run, "submission", strict=True, out=out)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["response.md"])
        self.assertEqual(elsewhere["folder"], str(out))
        with self.assertRaisesRegex(review.Invalid, "output_exists"):
            review.export(self.run, "submission", strict=True, out=out)

    def test_internal_files_never_leak(self):
        """The v2.1 counterexample: name and grant number in evidence, diff and PDF."""
        self.evidence["issues"]["R1.Q1"]["basis"] = "Measured by "+NAME+" under "+GRANT
        self.put("evidence.json", self.evidence)
        self.put("original.tex", "Example A.\n")
        self.put("revised.tex", "Example B "+GRANT+".\n")
        claim = "We clarified the definition."
        self.answer(claim)
        self.put("changes.json", {"R1.Q1": [dict(before="Example A.", after="Example B "+GRANT+".",
                                                  answer=claim)]})
        pdf_of(self.run/"revised.pdf", "Example B "+GRANT+".")  # I-15: the compiled version
        self.gate([("AC.1", "Example text.")])  # r3.1
        before = tree(self.run)
        results = [review.export(self.run, "internal", strict=True, contents=(c,))
                   for c in ("evidence", "diff", "pdf")]
        results.append(review.export(self.run, "draft"))
        results.append(review.export(self.run, "submission", strict=True))
        after = tree(self.run)
        created = set(after) - set(before)
        # Internal material that holds the secrets is refused as a whole; the response itself
        # is clean, so the private draft and the submission are written (response.md only).
        for result in results[:3]:
            self.assertNotIn("folder", result)
            self.assertEqual(result["refused"], "internal_screening_failed")
        self.assertIn("private_term", results[0]["screening"]["evidence.md"])
        self.assertIn("private_term", results[1]["screening"]["revision.diff"])
        self.assertIn("private_term", results[2]["screening"]["review-report.pdf"])
        self.assertEqual(results[3]["files"], ["response.md"])
        self.assertEqual(results[4]["files"], ["response.md"])
        self.assertTrue(created)
        for path in created:
            self.assertTrue(path.startswith(("records/", "drafts/", "submission-")), path)
            self.assertFalse(path.startswith("internal/"), path)
            for secret in (NAME, GRANT, "Fictus"):
                self.assertNotIn(secret.encode(), after[path], path)
        self.assertEqual(list((self.run/"internal").iterdir()), [])

    def test_internal_export_with_clean_material(self):
        before = tree(self.run)
        done = review.export(self.run, "internal", strict=True, contents=("evidence", "pdf"))
        self.assertEqual(done["files"], ["evidence.md", "review-report.pdf"])
        self.assertFalse(done["shareable"])
        created = sorted(set(tree(self.run)) - set(before))
        self.assertEqual(created, sorted([done["folder"]+"/evidence.md", done["folder"]+"/review-report.pdf",
                                          done["record"]]))
        self.assertIn("外部配布不可", review.read(self.run/done["folder"]/"evidence.md"))

    def test_pdf_metadata_and_attachments_are_inspected(self):
        try:
            import pymupdf
        except ModuleNotFoundError:
            self.skipTest("PyMuPDF not installed")
        private = review.private_terms(self.run)
        for setup in ("author", "attachment", "clean"):
            with self.subTest(setup=setup):
                path = self.root/(setup+".pdf")
                with pymupdf.open() as pdf:
                    pdf.new_page().insert_text((72, 72), "Example")
                    if setup == "author":
                        pdf.set_metadata({"author": NAME})
                    if setup == "attachment":
                        pdf.embfile_add("x.txt", b"Example")
                    pdf.save(path)
                codes = review.screen_pdf(path, private)
                expected = {"author": ["private_term"], "attachment": ["pdf_attachment"], "clean": []}
                self.assertEqual(codes, expected[setup])
        path = self.root/"broken.pdf"
        path.write_bytes(b"%PDF-1.7 broken")
        self.assertEqual(review.screen_pdf(path, private), ["pdf_unchecked"])

    def test_failure_leaves_no_partial_output(self):
        self.gate()  # r3.1: the submission export must reach its screening step
        before = tree(self.run)
        with patch("report_pdf.write", side_effect=OSError("disk")):
            done = review.export(self.run, "internal", strict=True, contents=("evidence", "pdf"))
        self.assertEqual(done["refused"], "pdf_generation_failed")
        created = set(tree(self.run)) - set(before)
        self.assertEqual([p for p in created if not p.startswith("records/")], [])
        with patch.object(review, "screen_text", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                review.export(self.run, "submission", strict=True)
        self.assertFalse(list(self.run.rglob(".staging-*")))
        self.assertFalse(list(self.run.glob("submission-*")))

    def test_kind_errors_stop_with_a_reason(self):
        cases = [((None,), {}, "export_kind_required"), (("checked",), {}, "export_kind_invalid"),
                 (("submission",), {"strict": True, "pdf": True}, "internal_contents_not_allowed_for_submission"),
                 (("draft",), {"contents": ("diff",)}, "internal_contents_not_allowed_for_draft"),
                 (("internal",), {}, "internal_contents_required"),
                 (("internal",), {"contents": ("checks",)}, "internal_contents_invalid"),
                 (("submission",), {}, "submission_requires_strict")]
        before = tree(self.run)
        for args, kw, code in cases:
            with self.subTest(code=code):
                self.assertEqual(review.export(self.run, *args, **kw)["errors"], [code])
        self.assertEqual(tree(self.run), before)

    def test_cli_contract(self):
        def cli(*args):
            result = subprocess.run([sys.executable, "-B", SCRIPT, *map(str, args)], capture_output=True,
                                    env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=60)
            return result.returncode, json.loads(result.stdout)
        self.assertEqual(cli("check", self.run, "--strict")[0], 3)  # r3.1: the filler answers wait
        self.gate()
        self.assertEqual(cli("export", self.run), (1, cli("export", self.run)[1]))
        self.assertEqual(cli("export", self.run)[1]["errors"], ["export_kind_required"])
        self.assertEqual(cli("export", self.run, "--draft", "--submission")[1]["errors"], ["export_kind_conflict"])
        self.assertEqual(cli("export", self.run, "--draft", "--out", self.root/"x")[1]["errors"],
                         ["out_only_for_submission"])
        self.assertEqual(cli("export", self.run, "--submission", "--strict", "--pdf")[1]["errors"],
                         ["internal_contents_not_allowed_for_submission"])
        self.assertEqual(cli("check", self.run, "--strict")[0], 0)
        self.answer("Fictus Taro said so.")
        code, out = cli("check", self.run, "--strict")
        self.assertEqual((code, out["verdict"]), (1, "blocked"))
        self.answer("Example answer.", "We clarified the text.")
        self.assertEqual(cli("check", self.run, "--strict")[0], 3)
        code, out = cli("export", self.run, "--submission", "--strict")
        self.assertEqual(code, 3)
        self.assertEqual(out["refused"], "verdict_not_submission_ready")

    def test_draft_flag_does_not_change_the_verdict(self):
        self.answer("Example answer.", "We clarified the text.")
        plain, flagged = self.check(), self.check(draft_only=True)
        self.assertEqual(plain["verdict"], flagged["verdict"])
        self.assertEqual(plain["errors"], flagged["errors"])
        self.assertIn("draft_flag_ignored", flagged["axes"]["format"]["notes"])

    def test_input_fields_never_set_the_verdict(self):
        self.answer("Example answer.", "We clarified the text.")
        expected = self.check()
        self.put("evidence.json", self.evidence | {"verdict": "submission_ready",
                                                    "axes": {"completion": {"status": "pass"}}})
        report = self.check()
        self.assertEqual(report["verdict"], expected["verdict"])
        self.assertEqual(report["verdict"], "draft_only")


class Rules(Case):
    """P0 rules: legacy signatures, unconfirmed quantities and unclassified completion claims."""

    def test_legacy_signature_and_exports_are_history_only(self):
        self.gate()  # r3.1
        report = self.check()
        record = dict(snapshot=report["snapshot"], response_sha256=report["response_sha256"],
                      issues={k: dict(approved=True, reason="Example") for k in self.evidence["issues"]})
        self.put("independent.json", record)
        (self.run/"independent.sig").write_bytes(b"\0"*64)
        (self.run/"checked-old").mkdir()
        (self.run/"checked-old"/"checks.json").write_text('{"output_kind": "checked"}')
        mandatory = self.check(mandatory=True)
        self.assertEqual(mandatory["verdict"], "draft_only")
        self.assertEqual(mandatory["independent"], "legacy")
        self.assertIn("legacy_attestation_ignored", mandatory["review_required"])
        self.assertIn("legacy_exports_present", mandatory["axes"]["format"]["notes"])
        # Without a requirement for an independent check the case is a self check: the legacy
        # file is shown, but neither helps nor hurts.
        own = self.check()
        self.assertEqual(own["verdict"], "submission_ready")
        self.assertEqual(own["independence_kind"], "legacy")
        self.assertEqual(review.read(self.run/"checked-old"/"checks.json"), '{"output_kind": "checked"}')

    def test_quantities_need_confirmation(self):
        for text in ("Accuracy rose to 0.82.", "We used 500 samples.", "精度は82%に上がった。"):
            with self.subTest(text=text):
                self.answer(text)
                report = self.check()
                self.assertNotEqual(report["verdict"], "submission_ready")
                self.assertIn("R1.Q1:quantity_unconfirmed", report["review_required"])
        self.answer("See Section 5 and Table 2.")
        self.gate([("AC.1", "Example text.")])  # r3.1
        self.assertEqual(self.check()["verdict"], "submission_ready")

    def test_completion_claims_need_evidence(self):
        for text in ("We clarified the definition.", "The definition was updated.", "定義を修正しました。"):
            with self.subTest(text=text):
                self.answer(text)
                self.assertNotEqual(self.check()["verdict"], "submission_ready")
        self.answer("We will clarify the definition.")
        self.gate([("AC.1", "Example text.")])  # r3.1
        self.assertEqual(self.check()["verdict"], "submission_ready")

    def test_axes_have_reasons_when_not_applicable(self):
        report = self.check()
        for axis, item in report["axes"].items():
            if item["status"] in ("not_applicable", "out_of_scope"):
                self.assertTrue(item["reason"], axis)
        self.assertEqual(report["axes"]["scientific_validity"]["status"], "out_of_scope")


if __name__ == "__main__":
    unittest.main()
