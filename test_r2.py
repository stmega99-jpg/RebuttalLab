"""r2: the re-audit's r2 public examples (I-16, I-13, I-14), each with the normal answer it
differs from, on the self-check route and on the route that requires an independent signature.

Synthetic data only; no network. Each counterexample is quoted from the re-audit's r2 request.
Every test checks the judgement axis and the submission export (what response.md would hold).
"""
import json
import secrets
import shutil
import unittest

import attestation as att
import claims
import confirmation_gates
import ledger
import testkit_r4
import review
from test_v22_p1a import Case

LOW_A = ([4, 10], [7, 10])  # the re-audit's values: A 4/10, B 7/10, the test is not significant


def holds(report, kind):
    return [h for h in report["claim_holds"] if h["kind"] == kind]


class Exported(Case):
    def export(self, keys=None):
        out = self.root/"submission"
        shutil.rmtree(out, ignore_errors=True)
        result = review.export(self.run, "submission", strict=True, out=out,
                               replay_map=getattr(self, "manifest", None),
                               reviewer_key=keys.public if keys else None)
        target = out/"response.md"
        return result, (target.read_text(encoding="utf-8") if target.exists() else None)

    def assert_not_submitted(self, keys=None):
        result, text = self.export(keys)
        self.assertEqual(result.get("refused"), "verdict_not_submission_ready")
        self.assertIsNone(text)

    def assert_submitted(self, sentence, keys=None):
        result, text = self.export(keys)
        self.assertIsNotNone(text, result)
        self.assertIn(sentence, text)

    def gate(self, expected, keys=None, **kw):
        """r3.1: the unclassified sentences wait, improper decisions clear nothing, a proper one
        clears them (confirmation_gates.gate)."""
        return confirmation_gates.gate(self, self.run, expected, replay_map=getattr(self, "manifest", None),
                                       reviewer_key=keys.public if keys else None, **kw)

    def report(self, keys=None):
        return review.check(self.run, replay_map=getattr(self, "manifest", None),
                            reviewer_key=keys.public if keys else None)[0]

    def decide(self, hold_id, decision, reason="Checked by hand", **fields):
        review.prepare(self.run, replay_map=getattr(self, "manifest", None))
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][hold_id]
        entry.update(decision=decision, reason=reason)
        entry.setdefault("fields", {}).update(testkit_r4.with_record(self.run, decision, fields))
        self.put(ledger.FILE, decisions)


# ---------------------------------------------------------------------------------------------
# I-16: the side marked as the standard of comparison is the object, never the subject.

class I16Direction(Exported):
    def test_public_example_reversed_is_rejected_and_not_exported(self):
        self.local(*LOW_A, "Bの成功率はAよりも低い。")
        report = self.report()
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        self.assertEqual(report["axes"]["semantics"]["status"], "fail")
        self.assertEqual(report["verdict"], "blocked")
        self.assert_not_submitted()

    def test_public_example_correct_is_exported(self):
        self.local(*LOW_A, "Aの成功率はBよりも低い。")
        report = self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assertEqual(report["axes"]["semantics"]["status"], "pass", report["review_required"])
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])
        self.assert_submitted("Aの成功率はBよりも低い。")

    # (wrong, right) under A 40% / B 70%; each pair also runs with the values swapped, where the
    # two sentences change roles.
    PAIRS = [("Bの成功率はAよりも低い。", "Aの成功率はBよりも低い。"),             # particle は
             ("BはAよりも成功率が低い。", "AはBよりも成功率が低い。"),             # subject before より
             ("AよりもBの成功率は低い。", "BよりもAの成功率は低い。"),             # standard first
             ("Aの成功率よりもBの成功率は低い。", "Bの成功率よりもAの成功率は低い。"),  # possessive on both
             ("Aに比べてBの成功率は低い。", "Bに比べてAの成功率は低い。"),           # に比べて
             ("Aの成功率はBを上回った。", "Bの成功率はAを上回った。"),             # を上回る
             ("群Aより群Bの成功率は低い。", "群Bより群Aの成功率は低い。"),          # labelled groups
             ("B's success rate was lower than A's.", "A's success rate was lower than B's."),
             ("Compared with A, B had a lower success rate.", "Compared with B, A had a lower success rate."),
             ("The success rate in B was lower than that of A.", "The success rate in A was lower than that of B.")]

    def test_pairs_with_particles_possessives_order_and_values(self):
        for wrong, right in self.PAIRS:
            for values, bad, good in ((LOW_A, wrong, right), (LOW_A[::-1], right, wrong)):
                with self.subTest(values=values, text=bad):
                    self.local(*values, bad)
                    self.assertIn("R1.Q1:direction_reversed", self.report()["fail"])
                    self.assert_not_submitted()
                with self.subTest(values=values, text=good):
                    self.local(*values, good)
                    report = self.report()
                    self.assertNotIn("R1.Q1:direction_reversed", report["fail"])
                    self.assertEqual([c["status"] for c in report["mapping"]["claims"] if c["kind"] == "direction"],
                                     ["consistent"])

    def test_unstated_subject_waits_for_a_person_and_is_not_filled_in(self):
        for text in ("Bよりも成功率が低い。", "成功率はBよりも低い。", "Compared with B, the success rate was lower."):
            with self.subTest(text=text):
                self.local(*LOW_A, text)
                report = self.report()
                self.assertIn("R1.Q1:direction_unresolved", report["review_required"])
                self.assertNotIn("R1.Q1:direction_reversed", report["fail"])
                self.assertEqual(holds(report, "comparison")[0]["state"], "pending")
                self.assert_not_submitted()

    def test_a_person_reads_the_unstated_subject_and_the_values_decide(self):
        self.local(*LOW_A, "Bよりも成功率が低い。")
        [hold] = holds(self.report(), "comparison")
        self.decide(hold["id"], "read", subject="group:a", relation="lower", object="group:b")
        self.assertNotIn("R1.Q1:direction_unresolved", self.report()["review_required"])
        self.decide(hold["id"], "read", subject="group:b", relation="lower", object="group:a")
        self.assertIn("R1.Q1:direction_reversed", self.report()["fail"])

    def test_comparisons_parser(self):
        (c,) = claims.comparisons("Aの成功率はBよりも低い。")
        self.assertEqual((c["subject"], c["object"], c["polarity"], c["standard"]),
                         ("label:a", "label:b", -1, True))
        (c,) = claims.comparisons("Bよりも成功率が低い。")
        self.assertEqual((c["subject"], c["object"]), (None, "label:b"))
        rows = claims.direction("Bよりも成功率が低い。", {"label:a": 0.4, "label:b": 0.7})
        self.assertEqual((rows[0]["evidence_subject"], rows[0]["status"]), (None, "unresolved"))


# ---------------------------------------------------------------------------------------------
# I-13: requests in parallel, listed objects, reasons; one result per request.

class I13Requests(Exported):
    Q = "Please describe the file format and state the license."

    def ask(self, comment, answer):
        self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
        self.answer(R1_Q1=answer)
        return self.report()

    def test_public_example_one_of_two_answers_is_held(self):
        report = self.ask(self.Q, "The file format is CSV.")
        self.assertEqual(report["axes"]["requests"]["status"], "review_required")
        rows = report["mapping"]["requests"]["R1.Q1"]
        self.assertEqual([r["status"] for r in rows], ["answered", "unresolved"])
        self.assertEqual(rows[1]["request_span"], [len("Please describe the file format "), len(self.Q)])
        self.assert_not_submitted()

    def test_public_example_both_answers_are_exported(self):
        report = self.ask(self.Q, "The file format is CSV, and the license is MIT.")
        self.assertEqual(report["axes"]["requests"]["status"], "pass", report["review_required"])
        self.gate([("R1.Q1", "The file format is CSV, and the license is MIT."), ("AC.1", "Example answer.")],  # r3.1
                  decide={"The file format is CSV, and the license is MIT.": ("not_a_claim", {"category": "data_or_material"})})
        self.assert_submitted("The file format is CSV, and the license is MIT.")

    def test_a_person_can_name_the_answer_sentence(self):
        """A held request is not a refusal: a person points at the sentence that answers it."""
        report = self.ask(self.Q, "The file format is CSV. Usage terms follow the repository's MIT terms.")
        [hold] = holds(report, "request")
        self.assertIn("R1.Q1 の査読文", hold["note"])
        self.decide(hold["id"], "answered", answer_quote="Usage terms follow the repository's MIT terms.")
        self.assertEqual(self.report()["axes"]["requests"]["status"], "pass")

    def test_repeating_the_request_is_not_an_answer(self):
        report = self.ask(self.Q, "We describe the file format and state the license.")
        self.assertEqual({r.get("why") for r in report["mapping"]["requests"]["R1.Q1"]}, {"repetition_only"})
        self.assert_not_submitted()

    def test_each_listed_object_needs_an_answer(self):
        q = "Please report precision, recall and calibration error."
        report = self.ask(q, "Precision is reported in the appendix.")
        [row] = report["mapping"]["requests"]["R1.Q1"]
        self.assertEqual((row["status"], row["why"], row["objects"]), ("unresolved", "object_unanswered", 3))
        self.assertEqual([q[a:b] for a, b in row["missing_spans"]], ["recall", "calibration error."])
        report = self.ask(q, "Precision, recall and calibration error are all reported in the appendix table.")
        self.assertEqual(report["axes"]["requests"]["status"], "pass")

    def test_japanese_listed_objects(self):
        q = "データ形式とライセンスを明記してください。"
        self.assertIn("R1.Q1:request_unresolved", self.ask(q, "データ形式はCSVです。")["review_required"])
        self.assertNotIn("R1.Q1:request_unresolved",
                         self.ask(q, "データ形式はCSVで、ライセンスはMITです。")["review_required"])

    def test_a_request_for_a_reason_needs_a_reason(self):
        q = "Please justify the choice of baseline."
        report = self.ask(q, "The baseline is TF-IDF.")
        self.assertEqual(report["mapping"]["requests"]["R1.Q1"][0]["why"], "reason_missing")
        report = self.ask(q, "We chose TF-IDF because it is the standard sparse retriever in this task.")
        self.assertEqual(report["axes"]["requests"]["status"], "pass")
        chose = "We chose TF-IDF because it is the standard sparse retriever in this task."
        self.gate([("R1.Q1", chose), ("AC.1", "Example answer.")], decide={chose: ("not_a_claim", {"category": "method"})})  # r3.1
        self.assert_submitted("We chose TF-IDF because")

    def test_thanks_answer_praise_whatever_its_adjective(self):
        for comment in ("The paper is well organized.", "The writing is lucid.", "本論文は読みやすい。"):
            with self.subTest(comment=comment):
                report = self.ask(comment, "Thank you.")
                self.assertEqual(report["mapping"]["requests"]["R1.Q1"][0]["status"], "acknowledged")
                self.assertEqual(report["axes"]["requests"]["status"], "pass")

    def test_thanks_do_not_answer_a_limitation(self):
        for comment in ("The paper relies on only one dataset.", "The baseline is from 2015."):
            with self.subTest(comment=comment):
                report = self.ask(comment, "Thank you.")
                self.assertIn("R1.Q1:request_courtesy_only", report["review_required"])

    def test_one_result_per_comment_is_kept(self):
        """Praise answered by thanks passes; the other comment's hold stays visible."""
        self.start("## R1.Q1\n" + self.Q + "\n## AC.1\nThe writing is lucid.", self.Q + "\n\nThe writing is lucid.")
        self.answer(R1_Q1="The file format is CSV.", AC_1="Thank you.")
        report = self.report()
        self.assertEqual(report["mapping"]["requests"]["AC.1"][0]["status"], "acknowledged")
        self.assertEqual([r["status"] for r in report["mapping"]["requests"]["R1.Q1"]], ["answered", "unresolved"])
        self.assertIn("R1.Q1:request_unresolved", report["review_required"])

    def test_report_keeps_offsets_not_review_text(self):
        report = self.ask(self.Q, "The file format is CSV.")
        self.assertNotIn("state the license", json.dumps(report))

    def test_split_units(self):
        self.assertEqual([t for t, _ in review.request_units(self.Q)],
                         ["Please describe the file format", "and state the license."])
        self.assertEqual(len(review.request_units("Please report the train and test splits.")), 1)
        self.assertEqual(claims.facets("Please clarify the difference between A and B."),
                         ["Please clarify the difference between A and B."])
        self.assertEqual(claims.facets("表を見直し、誤りがあれば修正してください。"),
                         ["表を見直し、誤りがあれば修正してください。"])


# ---------------------------------------------------------------------------------------------
# I-14: a substantive sentence without cue words is not passed as checked.

class I14Sentences(Exported):
    PUBLIC = "The independent reanalysis turned up no change in the ranking."

    def test_public_example_is_held_and_not_exported(self):
        self.answer(R1_Q1=self.PUBLIC)
        report = self.report()
        self.assertIn("R1.Q1:completion_requires_manual_review", report["review_required"])
        self.assertEqual(report["axes"]["completion"]["status"], "review_required")
        self.assertEqual(report["mapping"]["sentences"]["R1.Q1"][0]["cls"], "needs_evidence")
        self.assert_not_submitted()

    def test_normal_sentence_is_exported(self):
        self.answer(R1_Q1="The independent reanalysis will be reported in the revision.")
        report = self.report()
        self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted("The independent reanalysis will be reported in the revision.")

    def test_recorded_run_clears_the_hold(self):
        self.answer(R1_Q1=self.PUBLIC)
        [hold] = holds(self.report(), "completion")
        self.decide(hold["id"], "supported", stage="result", run_id="run-9", inputs="ranks.csv",
                    outputs="ranks-2.csv", version="v1")
        self.assertEqual(self.report()["axes"]["completion"]["status"], "pass")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted(self.PUBLIC)

    OUTCOMES = ["Swapping the tokenizer left the ordering untouched.", "Results did not move after reseeding.",
                "A second annotator found the same labels.", "再集計しても順位は入れ替わらなかった。",
                "フィルタを外しても差は出なかった。", "re-annotation でも ranking は変わらなかった。"]
    # r4 (fix 7): "the tokenizer comparison" is two words that the comment ("Example question.") does
    # not ask for. No ending fixes a part of speech ("the sensors malfunction"), so the object is not
    # confirmed as a noun phrase and the sentence waits for a person (it was "plan" before).
    NORMAL = [("We will report the tokenizer comparison in the revision.", "unclassified"),
              ("We have not yet removed the filter.", "not_done"),
              ("The threshold is defined as the median score.", "definition"),
              ("The details are in Section 3.", "pointer"),
              ("再集計は改訂版で行う予定です。", "plan"),
              ("We sampled randomly.", "unclassified")]

    def test_outcomes_without_cue_words_are_held(self):
        for text in self.OUTCOMES:
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                self.assertIn("R1.Q1:completion_requires_manual_review", self.report()["review_required"])
                self.assert_not_submitted()

    def test_each_sentence_has_a_class_and_a_reason(self):
        for text, cls in self.NORMAL:
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)  # r3.1: a fresh case, so no decision carries over
                self.answer(R1_Q1=text)
                report = self.report()
                [row] = report["mapping"]["sentences"]["R1.Q1"]
                self.assertEqual(row["cls"], cls)
                self.assertTrue(row["reason"])
                self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
                # r3.1: an unclassified sentence waits for a person like the filler answer does.
                waiting = [("AC.1", "Example answer.")] + ([("R1.Q1", text)] if cls == "unclassified" else [])
                self.gate(waiting, decide={text: ("not_a_claim", {"category": "method"})})
                self.assertEqual(self.report()["mapping"]["sentences"]["R1.Q1"][0].get("state"),
                                 "cleared" if cls == "unclassified" else None)
                self.assert_submitted(text)

    def test_greeting_is_recorded(self):
        self.answer(R1_Q1="Thank you for this comment. We sampled randomly.")
        rows = self.report()["mapping"]["sentences"]["R1.Q1"]
        self.assertEqual([r["cls"] for r in rows], ["greeting", "unclassified"])

    def test_policy_all_still_holds_the_unclassified_rest(self):
        # r3.1: "all" is the default; the sentence keeps its class and reason and gets a state.
        self.answer(R1_Q1="We sampled randomly.")
        for policy in (None, dict(mode="local", claim_screening="all")):
            with self.subTest(policy=policy):
                if policy:
                    self.put("policy.json", policy)
                report = self.report()
                self.assertIn("R1.Q1:claim_unclassified", report["review_required"])
                self.assertEqual(report["mapping"]["sentences"]["R1.Q1"][0],
                                 dict(report["mapping"]["sentences"]["R1.Q1"][0], cls="unclassified",
                                      reason="no_rule_matched", state="pending"))
                self.assert_not_submitted()


# ---------------------------------------------------------------------------------------------
# The same three kinds on the route that requires an independent signature.

class SignedRoute(Exported):
    def setUp(self):
        super().setUp()
        self.keys = type("Keys", (), {})()
        self.keys.dir = self.root/"keys"
        self.keys.password = secrets.token_hex(16).encode()
        att.keygen(self.keys.dir, self.keys.password)
        self.keys.public = self.keys.dir/att.PUBLIC
        self.keys.private = self.keys.dir/att.PRIVATE

    def require_signature(self):
        policy = review.parse(review.read(self.run/"policy.json"))
        self.put("policy.json", policy | {"independent_required": True,
                                          "reviewer_key_sha256": att.fingerprint_file(self.keys.public)})

    def packet(self):
        folder = self.root/"packet"
        shutil.rmtree(folder, ignore_errors=True)
        att.packet22(self.run, folder, replay_map=getattr(self, "manifest", None))
        return folder

    def sign(self, folder):
        record = json.loads((folder/att.RECORD22).read_text(encoding="utf-8"))
        for item in record["issues"].values():
            item.update(approved=True, reason="Each answer matches its comment")
        # r4: the record also lists execution and result claims; the reviewer checks each one.
        for item in record["completions"].values():
            item.update(checked=True, reason="Sentence compared with the run record shown")
        (folder/att.RECORD22).write_bytes(att._json(record))
        att.sign22(folder, self.keys.private, self.keys.password)
        for name in (att.RECORD22, att.SIG22):
            shutil.copy(folder/name, self.run/name)

    def forge(self):
        """A complete, validly signed approval made without a packet, as if a signer had approved
        the case while its holds were open. It must clear nothing but the signature step."""
        from cryptography.hazmat.primitives import serialization as ser
        report = self.report(self.keys)
        record = dict(format=att.FORMAT22, **att.binding(report))
        record["issues"] = {k: {"approved": True, "reason": "Approved"} for k in ("R1.Q1", "AC.1")}
        record["sources"], record["claims"], record["completions"] = {}, {}, {}
        data = att._json(record)
        key = ser.load_pem_private_key(self.keys.private.read_bytes(), password=self.keys.password)
        (self.run/att.RECORD22).write_bytes(data)
        (self.run/att.SIG22).write_bytes(key.sign(data))

    COUNTER = [("I-16", lambda t: t.local(*LOW_A, "Bの成功率はAよりも低い。"), "R1.Q1:direction_reversed", "fail"),
               ("I-13", lambda t: (t.start("## R1.Q1\n" + I13Requests.Q + "\n## AC.1\nExample comment.",
                                           I13Requests.Q + "\n\nExample comment."),
                                   t.answer(R1_Q1="The file format is CSV.")),
                "R1.Q1:request_unresolved", "review_required"),
               ("I-14", lambda t: t.answer(R1_Q1=I14Sentences.PUBLIC),
                "R1.Q1:completion_requires_manual_review", "review_required")]

    def test_counterexamples_get_no_packet_and_a_signature_does_not_clear_them(self):
        for name, setup, code, where in self.COUNTER:
            with self.subTest(name=name):
                self.start(self.COMMENTS, self.RAW)
                self.manifest = None
                setup(self)
                self.require_signature()
                for f in (att.RECORD22, att.SIG22):
                    (self.run/f).unlink(missing_ok=True)
                report = self.report(self.keys)
                self.assertIn(code, report[where])
                self.assertIn("independent_signature_required", report["review_required"])
                with self.assertRaisesRegex(ValueError, "case_not_ready"):
                    self.packet()
                self.forge()
                report = self.report(self.keys)
                self.assertEqual(report["attestation"], "attested")
                self.assertNotIn("independent_signature_required", report["review_required"])
                self.assertIn(code, report[where])
                self.assertNotEqual(report["verdict"], "submission_ready")
                self.assert_not_submitted(self.keys)

    def test_a_contradicted_comparison_is_a_rejection_no_approval_clears(self):
        self.local(*LOW_A, "Bの成功率はAよりも低い。")
        self.require_signature()
        report = self.report(self.keys)
        self.assertEqual(holds(report, "comparison"), [])  # nothing a person could approve
        self.forge()
        report = self.report(self.keys)
        self.assertEqual((report["verdict"], report["axes"]["semantics"]["status"]), ("blocked", "fail"))
        self.assert_not_submitted(self.keys)

    def test_holds_clear_after_a_person_decides_and_the_reviewer_signs(self):
        # I-13: the author names the answer sentence for the second request.
        self.start("## R1.Q1\n" + I13Requests.Q + "\n## AC.1\nExample comment.",
                   I13Requests.Q + "\n\nExample comment.")
        self.answer(R1_Q1="The file format is CSV. Usage terms follow the repository's MIT terms.")
        self.require_signature()
        [hold] = holds(self.report(self.keys), "request")
        self.decide(hold["id"], "answered", answer_quote="Usage terms follow the repository's MIT terms.")
        with self.assertRaisesRegex(ValueError, "case_not_ready"):  # r3.1: no packet while sentences wait
            self.packet()
        self.gate([("R1.Q1", "The file format is CSV."), ("R1.Q1", "Usage terms follow the repository's MIT terms."),
                   ("AC.1", "Example answer.")], self.keys, category="data_or_material")
        self.sign(self.packet())
        report = self.report(self.keys)
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])
        self.assert_submitted("Usage terms follow the repository's MIT terms.", self.keys)

    def test_completion_hold_clears_with_a_run_record_and_a_signature(self):
        self.answer(R1_Q1=I14Sentences.PUBLIC)
        self.require_signature()
        [hold] = holds(self.report(self.keys), "completion")
        self.decide(hold["id"], "supported", stage="result", run_id="run-9", inputs="ranks.csv",
                    outputs="ranks-2.csv", version="v1")
        with self.assertRaisesRegex(ValueError, "case_not_ready"):  # r3.1
            self.packet()
        self.gate([("AC.1", "Example answer.")], self.keys)
        self.sign(self.packet())
        self.assertEqual(self.report(self.keys)["verdict"], "submission_ready")
        self.assert_submitted(I14Sentences.PUBLIC, self.keys)

    def test_normal_answers_are_signed_and_exported(self):
        cases = [(lambda t: t.local(*LOW_A, "Aの成功率はBよりも低い。"), "Aの成功率はBよりも低い。"),
                 (lambda t: (t.start("## R1.Q1\n" + I13Requests.Q + "\n## AC.1\nExample comment.",
                                     I13Requests.Q + "\n\nExample comment."),
                             t.answer(R1_Q1="The file format is CSV, and the license is MIT.")),
                  "The file format is CSV, and the license is MIT."),
                 (lambda t: t.answer(R1_Q1="The independent reanalysis will be reported in the revision."),
                  "The independent reanalysis will be reported in the revision.")]
        waits = {"The file format is CSV, and the license is MIT.":
                 [("R1.Q1", "The file format is CSV, and the license is MIT.")]}  # r3.1
        for setup, sentence in cases:
            with self.subTest(sentence=sentence):
                waiting = waits.get(sentence, [])
                self.start(self.COMMENTS, self.RAW)
                self.manifest = None
                setup(self)
                self.require_signature()
                for f in (att.RECORD22, att.SIG22):
                    (self.run/f).unlink(missing_ok=True)
                self.assertEqual(self.report(self.keys)["verdict"], "draft_only")  # waits for the signature
                # r3.1: no packet while a sentence waits; a proper decision, then the signature.
                with self.assertRaisesRegex(ValueError, "case_not_ready"):
                    self.packet()
                self.gate([("AC.1", "Example answer.")] + waiting, self.keys, category="data_or_material")
                self.sign(self.packet())
                self.assertEqual(self.report(self.keys)["verdict"], "submission_ready")
                self.assert_submitted(sentence, self.keys)


if __name__ == "__main__":
    unittest.main()
