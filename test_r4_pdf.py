"""r4 Phase 1, SG-7: the internal PDF shows the real state of the v2.2 signature.

ReportLab is replaced by a recording stand-in so that the text the PDF would contain can be
checked without the package. Layout and fonts are not tested here (test_final.py does that with
ReportLab and PyMuPDF when they are installed). Synthetic data only.
"""
import json
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import attestation as att
import ledger
import review
import verdict
from test_r4_independent import IndependentBase
from test_r4_records import CLAIM


class Recorder:
    def __init__(self, *a, **k):
        self.texts = []
        Recorder.last = self

    def __getattr__(self, name):
        return lambda *a, **k: None

    def drawString(self, x, y, text):
        self.texts.append(text)


def fake_reportlab():
    names = ("reportlab", "reportlab.lib", "reportlab.lib.colors", "reportlab.pdfbase",
             "reportlab.pdfbase.pdfmetrics", "reportlab.pdfbase.ttfonts", "reportlab.pdfgen",
             "reportlab.pdfgen.canvas")
    mods = {n: types.ModuleType(n) for n in names}
    mods["reportlab.lib.colors"].HexColor = lambda value: value

    class Widths(dict):
        def __contains__(self, item):
            return True
    face = types.SimpleNamespace(charWidths=Widths())
    metrics = mods["reportlab.pdfbase.pdfmetrics"]
    metrics.registerFont = lambda font: None
    metrics.stringWidth = lambda text, font, size: len(text) * size * 0.5
    metrics.getFont = lambda name: types.SimpleNamespace(face=face)
    mods["reportlab.pdfbase.ttfonts"].TTFont = lambda *a, **k: None
    mods["reportlab.pdfgen.canvas"].Canvas = Recorder
    return mods


class PdfSignatureState(IndependentBase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(sys.modules, fake_reportlab())
        patch.start()
        self.addCleanup(patch.stop)
        sys.modules.pop("report_pdf", None)
        self.addCleanup(sys.modules.pop, "report_pdf", None)
        font = self.root/"font.ttf"
        font.write_bytes(b"stand-in")
        patch_env = mock.patch.dict("os.environ", {"REBUTTAL_FONT_JAPANESE": str(font),
                                                   "REBUTTAL_FONT_STRONG": str(font)})
        patch_env.start()
        self.addCleanup(patch_env.stop)

    def pdf_text(self, **kw):
        import report_pdf
        report, draft, evidence = review.check(self.run, **kw)
        folder = self.root/"out"
        folder.mkdir(exist_ok=True)
        report_pdf.write(folder, draft, evidence, report)
        return "\n".join(Recorder.last.texts), report

    def test_no_signature_is_shown_as_unsigned(self):
        self.claim_case()
        text, report = self.pdf_text()
        self.assertEqual(report["attestation"], "absent")
        self.assertIn("[未署名]", text)
        self.assertNotIn("[検証成功]", text)

    def test_verified_signature_is_shown_as_verified(self):
        """The state the other auditor reproduced: attestation=attested while the v2.1 status is absent."""
        self.claim_case()
        self.sign()
        text, report = self.pdf_text(reviewer_key=self.public)
        self.assertEqual((report["attestation"], report["independent"]), ("attested", "absent"))
        self.assertIn("[検証成功]", text)
        self.assertNotIn("[未署名]", text)
        self.assertNotIn("独立確認は未確認", text)   # the old, wrong line

    def test_signature_without_the_pinned_key_is_unverified_not_unsigned(self):
        self.claim_case()
        self.sign()
        text, report = self.pdf_text()  # no --reviewer-key
        self.assertEqual(report["attestation"], "unverified")
        self.assertIn("[未検証]", text)
        self.assertNotIn("[検証成功]", text)

    def test_change_after_signing_is_invalid(self):
        self.claim_case()
        self.sign()
        (self.run/"out.csv").write_text("changed\n", encoding="utf-8")
        text, report = self.pdf_text(reviewer_key=self.public)
        self.assertIn(report["attestation"], ("outdated", "invalid"))
        self.assertIn("[無効]", text)
        self.assertNotIn("[検証成功]", text)

    def test_tampered_signature_is_invalid(self):
        self.claim_case()
        self.sign()
        sig = (self.run/att.SIG22).read_bytes()
        (self.run/att.SIG22).write_bytes(bytes([sig[0] ^ 1]) + sig[1:])
        text, report = self.pdf_text(reviewer_key=self.public)
        self.assertEqual(report["attestation"], "invalid")
        self.assertIn("[無効]", text)

    def test_reviewer_rejection_is_shown_as_rejected(self):
        self.claim_case()
        self.sign(mutate=lambda r: [i.update(checked=False, reason="Does not match the record")
                                    for i in r["completions"].values()])
        text, report = self.pdf_text(reviewer_key=self.public)
        self.assertEqual(report["attestation"], "rejected")
        self.assertIn("[拒否]", text)

    def test_the_pdf_states_what_was_and_was_not_checked(self):
        self.claim_case()
        text, report = self.pdf_text()
        self.assertIn("確認していない: 独立した第三者による確認", text)
        self.assertIn("確認していない: 実験が実際に行われたこと", text)
        self.assertIn("保証の範囲（自己確認のみ）", text)

    def test_every_state_has_a_distinct_line(self):
        lines = {state: verdict.signature_lines({"attestation": state})[0] for state in verdict.SIGNATURE}
        self.assertEqual(len(set(lines.values())), len(lines))
        self.assertEqual({l.split("]")[0] for l in lines.values()}, {"[未署名", "[未検証", "[検証成功", "[無効", "[拒否"})

    def test_display_lines_carry_the_signature_state(self):
        self.claim_case()
        self.sign()
        report = self.check(reviewer_key=self.public)
        self.assertTrue(any("[検証成功]" in line for line in report["display"]))


if __name__ == "__main__":
    unittest.main()
