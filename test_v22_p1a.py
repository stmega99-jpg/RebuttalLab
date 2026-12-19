"""v2.2 P1-A: numbers bound to their target (I-10), signed attestation (I-11), requests (I-13),
completion claims (I-14), revisions that are really shown (I-15) and comparison direction (I-16).

Each counterexample from the audit is paired with a normal case. Synthetic data only; the
signature tests use real Ed25519 keys made in a temporary folder and are never mocked.
"""
import copy
import json
import secrets
import shutil
import tempfile
import unittest
from pathlib import Path

import attestation as att
import ledger
import testkit_r4
import metadata_check
import review
import scholar

DOI = " (doi:10.0000/example) [S1]."
SOURCE = " doi:10.0000/example"


def pdf_of(path, *lines, color=(0, 0, 0)):
    """A stand-in for the author's compiled PDF. Nothing is compiled from TeX."""
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((72, 72 + 18*i), line, fontsize=11, color=color)
    path.write_bytes(doc.tobytes())
    doc.close()


class Case(unittest.TestCase):
    COMMENTS = "## R1.Q1\nExample question.\n## AC.1\nExample comment."
    RAW = "Example question.\n\nExample comment."

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/"case").mkdir()
        self.start(self.COMMENTS, self.RAW)

    def start(self, comments, raw):
        if (self.root/"case").exists():
            shutil.rmtree(self.root/"case")
        (self.root/"case").mkdir()
        self.run = review.initialize(comments, self.root/"case", raw=raw)
        self.ev = review.parse(review.read(self.run/"evidence.json"))
        for item in self.ev["issues"].values():
            item.update(manuscript="見本", basis="見本の説明", limitations="見本の限界", decision="answer")
        self.save()

    def put(self, name, data):
        text = data if isinstance(data, str) else review.pretty(data)
        (self.run/name).write_bytes(text.encode())
        return review.digest(text.encode())

    def save(self):
        self.put("evidence.json", self.ev)

    def answer(self, **by_key):
        keys = list(review.sections(review.read(self.run/"reviews.md")))
        self.put("response.md", "".join(
            f"## {k}\n{by_key.get(k.replace('.', '_'), 'Example answer.')}\n\n" for k in keys))

    def paper(self, passage, finding):
        """One public source S1 (synthetic) behind the answer to AC.1."""
        self.put("queries.txt", "example sample\nexample limitations")
        title, url = "Example study", "https://doi.org/10.0000/example"
        sha = self.put("S1.metadata.json", dict(DOI="10.0000/example", title=[title],
                       author=[dict(given="Example", family="A")], issued={"date-parts": [[2025]]}))
        links = []
        for i, purpose in enumerate(("support", "challenge"), 1):
            body, _, _ = scholar.prepare(self.run, i, 2)
            rows = [dict(id="doi:10.0000/example", title=title, url=url)] if i == 1 else []
            scholar.cache(self.run, i, 2, body | dict(response=dict(data=rows)), "import")
            links.append(scholar.trace(self.run, i, 2, purpose)[0])
        rec = dict(title=title, url=url, origin="search", authors=["Example A"], year=2025,
                   passages=[passage], finding=finding, locator="Table 1", searches=links,
                   metadata_sha256=sha, metadata_retrieved=metadata_check.today().isoformat())
        self.answer(AC_1=passage)
        self.ev["issues"]["AC.1"]["sources"] = ["S1"]
        self.ev["sources"] = {"S1": dict(url=url, finding=finding, locator="Table 1", verified=True,
                                         record_sha256=self.put("S1.source.json", rec))}
        self.save()

    def gate(self, expected, **kw):
        """r3.1: unclassified sentences wait; improper decisions clear nothing; a proper decision
        clears them (confirmation_gates.gate). Returns the report after the proper decision."""
        import confirmation_gates
        kw.setdefault("replay_map", getattr(self, "manifest", None))
        return confirmation_gates.gate(self, self.run, expected, **kw)

    def local(self, a, b, text):
        """A local 2x2 result S1 with a replay manifest; A = a hits, B = b hits."""
        import stats_check
        import study
        # v2.2 P1-C (I-09): the full comparison plan is declared.
        plan = dict(family="Example", planned_count=1, comparisons=[dict(id="A", basis="unknown")],
                    scope=dict(comparisons=["A"]))
        data = study.encoded(stats_check.analyze(
            plan | dict(comparisons=[dict(id="A", basis="unknown", a=a, b=b)])))
        m = self.root/"replay"
        if m.exists():
            shutil.rmtree(m)
        m.mkdir()
        (m/"plan.json").write_bytes(study.encoded(plan))
        rows = [dict(id="A", unit=f"{g}{i}", group=g, hit=i < cell[0])
                for g, cell in (("a", a), ("b", b)) for i in range(cell[1])]
        (m/"obs.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
        (m/"manifest.json").write_bytes(study.encoded({"S1": dict(plan="plan.json", files=["obs.jsonl"])}))
        self.manifest = m/"manifest.json"
        (self.run/"S1.json").write_bytes(data)
        self.ev["sources"] = {"S1": dict(verified=True, file="S1.json", locator="Example",
                                         sha256=review.digest(data))}
        self.ev["issues"]["R1.Q1"]["sources"] = ["S1"]
        self.save()
        self.answer(R1_Q1="[S1]\n\n" + text)

    def check(self, **kw):
        return review.check(self.run, **kw)[0]

    def decide(self, hold_id, decision, reason="Checked by hand", **fields):
        review.prepare(self.run)
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][hold_id]
        entry.update(decision=decision, reason=reason)
        entry.setdefault("fields", {}).update(testkit_r4.with_record(self.run, decision, fields))
        self.put(ledger.FILE, decisions)


class QuantityTargets(Case):
    """I-10: a number counts only for the same target, unit and denominator as its source."""

    WRONG = [("Ours reached 40% and the baseline 30%", "The baseline reached 40% and ours 30%",
              "quantity_target_mismatch"),
             ("Group A reached 40% and group B 30%", "Group A reached 30% and group B 40%",
              "quantity_target_mismatch"),
             ("Method X scored 40% and Method Y 30%", "Method Y scored 40% and Method X 30%",
              "quantity_target_mismatch"),
             ("提案手法は40%、従来手法は30%であった", "提案手法は30%、従来手法は40%",
              "quantity_target_mismatch"),
             ("Ours reached 40% (4 of 10)", "Ours reached 40% (8 of 20)", "quantity_count_mismatch"),
             ("Ours improved by 10 points", "Ours improved by 10%", "quantity_unit_mismatch")]
    RIGHT = [("Ours reached 40% and the baseline 30%", "Ours reached 40% and the baseline 30%"),
             ("Ours reached 0.40", "Ours reached 40%"),
             ("Ours reached 40.0%", "Ours reached 39.96%"),
             ("提案手法は40%、従来手法は30%であった", "提案手法は40%、従来手法は30%"),
             ("Ours reached 40% (4 of 10)", "Ours reached 40% (4 of 10)")]

    def test_counterexamples_fail_numbers(self):
        for passage, finding, code in self.WRONG:
            with self.subTest(passage=passage):
                self.start(self.COMMENTS, self.RAW)
                self.paper(passage + DOI, finding + SOURCE)
                report = self.check()
                self.assertEqual(report["verdict"], "blocked")
                self.assertEqual(report["axes"]["numbers"]["status"], "fail")
                self.assertIn("AC.1:" + code, report["fail"])

    def test_normal_cases_pass_numbers(self):
        for passage, finding in self.RIGHT:
            with self.subTest(passage=passage):
                self.start(self.COMMENTS, self.RAW)
                self.paper(passage + DOI, finding + SOURCE)
                report = self.check()
                self.assertEqual(report["axes"]["numbers"]["status"], "pass", report["fail"])
                self.assertEqual(report["fail"], [])
                # Held only by the independent check and the primary-source comparison
                # (r3.1: and by the filler answer of R1.Q1, until a person confirms it).
                self.assertEqual(set(report["review_required"]),
                                 {"independent_signature_required", "reviewer_key_pin_required",
                                  "S1:primary_source_review_required", "R1.Q1:claim_unclassified"})
                report = self.gate([("R1.Q1", "Example answer.")])
                self.assertEqual(set(report["review_required"]),
                                 {"independent_signature_required", "reviewer_key_pin_required",
                                  "S1:primary_source_review_required"})

    def test_every_number_is_mapped_with_its_span(self):
        self.paper("Ours reached 40% and the baseline 30% in 4 of 10 runs" + DOI,
                   "Ours reached 40% and the baseline 30% in 4 of 10 runs" + SOURCE)
        report, draft, _ = review.check(self.run)
        rows = [c for c in report["mapping"]["claims"] if c["kind"] == "quantity"]
        self.assertEqual([r["value"] for r in rows], ["40%", "30%", "4 of 10"])
        for row in rows:
            start, end = row["reply_span"]
            self.assertEqual(draft[start:end], row["value"])
            self.assertEqual(row["status"], "matched")
        self.assertEqual([r["entity_id"] for r in rows], ["ours", "baseline", "baseline"])
        self.assertEqual(len({r["claim_id"] for r in rows}), 3)

    def test_number_without_source_is_held(self):
        self.answer(AC_1="Ours reached 40% on the new set.")
        report = self.check()
        self.assertIn("AC.1:quantity_unconfirmed", report["review_required"])
        self.assertNotEqual(report["verdict"], "submission_ready")

    def test_alias_is_decided_by_a_person(self):
        self.paper("Our model reached 40%" + DOI, "Method X reached 40% and Method Y 30%" + SOURCE)
        report = self.check()
        self.assertIn("AC.1:quantity_alias_unconfirmed", report["review_required"])
        [hold] = [h for h in report["claim_holds"] if h["kind"] == "alias"]
        self.assertEqual(hold["state"], "pending")
        # A choice outside the listed source entities is not a decision.
        self.decide(hold["id"], "same", evidence_entity="method:z")
        self.assertEqual([h for h in self.check()["claim_holds"] if h["id"] == hold["id"]][0]["state"],
                         "invalid")
        self.decide(hold["id"], "same", evidence_entity="method:x")
        cleared = self.check()
        self.assertNotIn("AC.1:quantity_alias_unconfirmed", cleared["review_required"])
        self.assertEqual(cleared["axes"]["numbers"]["status"], "pass")
        self.decide(hold["id"], "different")
        self.assertIn("AC.1:alias_rejected", self.check()["fail"])


class SignedAttestation(Case):
    """I-11: a real signature by a pinned key over the inputs, candidate and the target mapping."""

    def setUp(self):
        super().setUp()
        self.keys = self.root/"keys"
        self.password = secrets.token_bytes(16).hex().encode()
        att.keygen(self.keys, self.password)
        self.public = self.keys/att.PUBLIC
        self.paper("Ours reached 40% and the baseline 30%" + DOI,
                   "Ours reached 40% and the baseline 30%" + SOURCE)
        policy = review.parse(review.read(self.run/"policy.json"))
        self.put("policy.json", policy | {"reviewer_key_sha256": att.fingerprint_file(self.public)})
        self.packet = self.root/"packet"
        # r3.1: the filler answer of R1.Q1 waits for a person; no reviewer packet is made until a
        # proper decision clears it (improper ones and a rejection do not).
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            att.packet22(self.run, self.root/"early-packet")
        self.gate([("R1.Q1", "Example answer.")], reviewer_key=self.public)

    def signed(self, choose=None, packet=None, keys=None, password=None):
        """The reviewer reads the packet, fills every field and signs it outside the case."""
        packet = packet or self.packet
        record = att.packet22(self.run, packet)
        claims = {c["claim_id"]: c for c in json.loads((packet/"claims.json").read_text())}
        for item in record["issues"].values():
            item.update(approved=True, reason="Each answer matches its comment")
        for item in record["sources"].values():
            item.update(checked=True, reason="Table 1 compared")
        for cid, item in record["claims"].items():
            item.update(entity_id=(choose or self.truth)(claims[cid]), checked=True,
                        reason="Compared with Table 1")
        (packet/att.RECORD22).write_bytes(att._json(record))
        att.sign22(packet, (keys or self.keys)/att.PRIVATE, password or self.password)
        for name in (att.RECORD22, att.SIG22):
            shutil.copy(packet/name, self.run/name)
        return record

    @staticmethod
    def truth(claim):
        return "ours" if claim["value"] == "40%" else "baseline"

    def test_packet_never_shows_the_authors_targets(self):
        att.packet22(self.run, self.packet)
        for claim in json.loads((self.packet/"claims.json").read_text()):
            self.assertNotIn("entity_id", claim)
            self.assertNotIn("answer_entity", claim)
            self.assertEqual(claim["choose_entity_from"], ["baseline", "ours", "other"])
            self.assertEqual(claim["sentence"], "Ours reached 40% and the baseline 30% (doi:10.0000/example).")

    def test_correct_attestation_clears_independence(self):
        before = self.check(reviewer_key=self.public)
        self.assertEqual(before["verdict"], "draft_only")
        self.signed()
        report = self.check(reviewer_key=self.public)
        self.assertEqual(report["attestation"], "attested")
        self.assertEqual(report["verdict"], "submission_ready")
        self.assertEqual(report["independence_kind"], "independent")
        # Without the pinned public key nothing is trusted.
        self.assertNotEqual(self.check()["verdict"], "submission_ready")

    def test_reversed_target_is_rejected(self):
        self.signed(choose=lambda c: "baseline" if c["value"] == "40%" else "ours")
        report = self.check(reviewer_key=self.public)
        self.assertIn("attestation_target_mismatch", report["fail"])
        self.assertEqual(report["verdict"], "blocked")

    def test_change_after_signing_is_outdated(self):
        self.signed()
        response = review.read(self.run/"response.md").replace("Example answer.", "Example answer, revised.")
        self.put("response.md", response)
        report = self.check(reviewer_key=self.public)
        self.assertEqual(report["attestation"], "outdated")
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.assertIn("attestation_outdated", report["errors"])

    def test_changed_mapping_is_outdated(self):
        self.signed()
        # Same bytes in response.md would not do: the source now names other targets.
        self.ev["sources"]["S1"]["finding"] = "Ours reached 40% and the control 30%" + SOURCE
        self.save()
        report = self.check(reviewer_key=self.public)
        self.assertNotEqual(report["attestation"], "attested")
        self.assertNotEqual(report["verdict"], "submission_ready")

    def test_tampered_record_or_wrong_key(self):
        self.signed()
        record = json.loads((self.run/att.RECORD22).read_text())
        record["claims"] = {k: dict(v, reason=v["reason"] + "!") for k, v in record["claims"].items()}
        (self.run/att.RECORD22).write_bytes(att._json(record))
        report = self.check(reviewer_key=self.public)
        self.assertEqual(report["attestation"], "invalid")
        self.assertIn("independent_signature_invalid", report["fail"])
        # A record signed by a key that was never pinned does not count.
        other = self.root/"other"
        att.keygen(other, self.password)
        for name in (att.RECORD22, att.SIG22):
            (self.run/name).unlink()
        self.signed(packet=self.root/"packet2", keys=other)
        report = self.check(reviewer_key=other/att.PUBLIC)
        self.assertNotEqual(report["attestation"], "attested")
        self.assertIn("reviewer_key_not_pinned", report["errors"])

    def test_incomplete_record_cannot_be_signed(self):
        att.packet22(self.run, self.packet)
        with self.assertRaises(ValueError):
            att.sign22(self.packet, self.keys/att.PRIVATE, self.password)
        self.assertFalse((self.packet/att.SIG22).exists())

    def test_no_packet_while_something_else_is_open(self):
        self.answer(AC_1="Ours reached 40% on the new set.", R1_Q1="Example answer.")
        with self.assertRaises(ValueError):
            att.packet22(self.run, self.packet)


class RequestCoverage(Case):
    """I-13: every request in a comment needs an answer; thanks alone is not one."""

    def comment(self, text, answer):
        self.start(f"## R1.Q1\n{text}\n## AC.1\nExample comment.", f"{text}\n\nExample comment.")
        self.answer(R1_Q1=answer)
        return self.check()

    def test_missing_or_courtesy_answers_are_held(self):
        report = self.comment("I would like to see X. The authors should also discuss Y.",
                              "We now report X in Table 2.")
        self.assertIn("R1.Q1:request_unresolved", report["review_required"])
        report = self.comment("Please clarify the definition of X.", "Thank you for the comment.")
        self.assertIn("R1.Q1:request_courtesy_only", report["review_required"])
        for r in (report,):
            self.assertNotEqual(r["verdict"], "submission_ready")

    def test_answered_requests_pass(self):
        for comment, answer in [
                ("I would like to see X. The authors should also discuss Y.",
                 "We will report X and discuss Y in the camera-ready version."),
                ("The paper is well written and the idea is interesting.", "Thank you for the kind words."),
                ("Please add experiment X.",
                 "We cannot add experiment X because the data license forbids it, and we state this limit.")]:
            with self.subTest(comment=comment):
                report = self.comment(comment, answer)
                self.assertEqual(report["axes"]["requests"]["status"], "pass", report["review_required"])
                report = self.gate([("AC.1", "Example answer.")])  # r3.1: only the filler waits
                self.assertEqual(report["verdict"], "submission_ready")

    def test_declared_decline_needs_a_reason_and_a_stated_decline(self):
        decline = "We do not discuss Y here because it is outside the scope of the venue."
        self.comment("I would like to see X. The authors should also discuss Y.",
                     "We now report X in Table 2. " + decline)
        rows = [{"request": "I would like to see X.", "answer": "We now report X in Table 2."},
                {"request": "The authors should also discuss Y.", "answer": "", "status": "declined"}]
        self.ev["issues"]["R1.Q1"]["responses"] = rows
        self.save()
        self.assertIn("R1.Q1:invalid_request_map", self.check()["fail"])
        # A reason in the mapping alone is not enough: the reviewer reads only the response.
        rows[1]["reason"] = "Y is outside the scope of the venue"
        self.save()
        self.assertIn("R1.Q1:request_unresolved", self.check()["review_required"])
        rows[1]["answer"] = decline
        self.save()
        report = self.check()
        self.assertEqual(report["axes"]["requests"]["status"], "pass", report["review_required"])

    def test_person_can_point_to_the_answer(self):
        report = self.comment("I would like to see X. The authors should also discuss Y.",
                              "We now report X in Table 2. Section 5 now covers this point.")
        # The second sentence shares no word with request Y, so the machine cannot link it.
        [hold] = [h for h in report["claim_holds"] if h["kind"] == "request"]
        self.assertEqual(report["axes"]["requests"]["status"], "review_required")
        self.decide(hold["id"], "answered", answer_quote="Thank you")
        self.assertNotEqual(self.check()["axes"]["requests"]["status"], "pass")
        self.decide(hold["id"], "answered", answer_quote="Section 5 now covers this point.")
        self.assertEqual(self.check()["axes"]["requests"]["status"], "pass")


class CompletionClaims(Case):
    """I-14: a claimed result or execution needs evidence; a plan is not a claim of completion."""

    CLAIMS = ("Running the ablation revealed improvements.", "The ablation now shows a gain.",
              "Additional ablations confirm the effect.", "追加の実験で効果が持続することがわかった。")

    def test_result_claims_are_held(self):
        for text in self.CLAIMS:
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                report = self.check()
                self.assertEqual(report["axes"]["completion"]["status"], "review_required")
                self.assertNotEqual(report["verdict"], "submission_ready")

    def test_plans_pass(self):
        for text in ("We will run the ablation in the revision.", "追加実験は次の版で実施する予定です。"):
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_completion_decision_needs_run_or_scope(self):
        self.answer(R1_Q1="Additional ablations confirm the effect.")
        [hold] = [h for h in self.check()["claim_holds"] if h["kind"] == "completion"]
        self.decide(hold["id"], "supported", stage="result")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")
        self.decide(hold["id"], "supported", stage="result", run_id="run-1", inputs="data v1",
                    outputs="table 3", version="1.0")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")
        self.decide(hold["id"], "not_done")
        self.assertEqual(self.check()["verdict"], "blocked")


class RevisionDisplay(Case):
    """I-15: a revision counts only when it is shown in the paper."""

    CLAIM = "We revised the limitations."

    def revise(self, revised):
        self.answer(R1_Q1=self.CLAIM)
        self.put("original.tex", "Example A.\nOld wording here.\n")
        self.put("revised.tex", "Example A.\n" + revised)
        self.put("changes.json", {"R1.Q1": [dict(before="Old wording here.", after=" ".join(revised.split()),
                                                 answer=self.CLAIM)]})
        return self.check()

    def test_hidden_revisions_are_rejected(self):
        for revised in ("\\if0 Limitations are now discussed.\\fi\n",
                        "\\iffalse Limitations are now discussed.\\fi\n",
                        "\\newcommand{\\unused}{Limitations are now discussed.}\n",
                        "{\\color{white}Limitations are now discussed.}\n",
                        "\\textcolor{white}{Limitations are now discussed.}\n",
                        "\\phantom{Limitations are now discussed.}\n",
                        "% Limitations are now discussed.\n"):
            with self.subTest(revised=revised):
                self.start(self.COMMENTS, self.RAW)
                report = self.revise(revised)
                self.assertEqual(report["verdict"], "blocked", report["review_required"])

    def test_visible_revision_needs_display_confirmation(self):
        report = self.revise("Limitations are now discussed.\n")
        self.assertIn("R1.Q1:revision_render_unverified", report["review_required"])
        pdf_of(self.run/"revised.pdf", "Example A.", "Limitations are now discussed.")
        report = self.check()
        self.assertEqual(report["revision_display"][0]["status"], "verified_in_pdf")
        report = self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])

    def test_white_text_in_pdf_is_rejected(self):
        self.revise("Limitations are now discussed.\n")
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Example A.", fontsize=11)
        page.insert_text((72, 90), "Limitations are now discussed.", fontsize=11, color=(1, 1, 1))
        (self.run/"revised.pdf").write_bytes(doc.tobytes())
        doc.close()
        report = self.check()
        self.assertIn("R1.Q1:revision_hidden_text", report["fail"])

    def test_display_confirmed_by_a_person(self):
        report = self.revise("Limitations are now discussed.\n")
        [hold] = [h for h in report["claim_holds"] if h["kind"] == "render"]
        self.decide(hold["id"], "visible_confirmed")
        self.assertIn("R1.Q1:revision_render_unverified", self.check()["review_required"])
        self.decide(hold["id"], "visible_confirmed", checked_in="compiled PDF, page 4")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assertEqual(self.check()["verdict"], "submission_ready")
        self.decide(hold["id"], "not_visible")
        self.assertIn("R1.Q1:revision_not_rendered", self.check()["fail"])


class ComparisonDirection(Case):
    """I-16: which side is higher must match the data, across paragraphs and languages.

    The local result has A = 1/10 and B = 3/10, so B is higher."""

    def test_reversed_direction_is_rejected(self):
        for text in ("Aの方が高い結果となった。", "Group A had a higher rate than group B.",
                     "Group B had a lower rate than group A.", "群Bより群Aの方が高かった。"):
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.local([1, 10], [3, 10], text)
                report = self.check(replay_map=self.manifest)
                self.assertIn("R1.Q1:direction_reversed", report["fail"])
                self.assertEqual(report["verdict"], "blocked")

    def test_unresolved_subject_is_held(self):
        for text in ("Rates were higher in our condition.", "The treatment condition produced more matches.",
                     "Group A performed better than group B."):
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.local([1, 10], [3, 10], text)
                report = self.check(replay_map=self.manifest)
                self.assertEqual(report["fail"], [])
                self.assertNotEqual(report["verdict"], "submission_ready")

    def test_correct_direction_passes(self):
        for text in ("Group B had a higher rate than group A.", "Bの方が高い結果となった。",
                     "Group A had a lower rate than group B."):
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)
                self.local([1, 10], [3, 10], text)
                report = self.check(replay_map=self.manifest)
                self.assertEqual(report["fail"], [])
                report = self.gate([("AC.1", "Example answer.")])  # r3.1
                self.assertEqual(report["verdict"], "submission_ready", report["review_required"])


if __name__ == "__main__":
    unittest.main()
