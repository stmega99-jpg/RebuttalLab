"""r4: a harmless frame (question, greeting, plan, not done, decline, restatement, pointer,
definition, cited prior work) exempts only a sentence that asserts nothing under it.

Counterexample (independent audit of 98b6696): with no evidence and no decision,
"Our model achieved perfect accuracy." waited, but the same claim inside a question
("Why did our model achieve perfect accuracy?", "..., didn't we?") reached submission_ready and
a response.md was written. Each frame below has counterexamples (a claim carried by the frame)
and normal cases (the frame used as intended), in English, Japanese and mixed text. The checks
run on the whole tool (check and a strict submission export), on the shared condition, and with
an independent signature. Synthetic data only; no network.
"""
import json
import shutil
import sys
import unittest
from unittest import mock

import assertion
import attestation as att
import claims
import confirmation_gates
import review
from test_r4_independent import IndependentBase, fake_cryptography
from test_v22_p1a import Case

CLAIM_EN = "our model achieved perfect accuracy"
CLAIM_JA = "我々のモデルは完璧な精度を達成した"

# frame -> (counterexamples, normal cases)
FRAMES = {
    "question": (
        ["Is it surprising that our model achieved perfect accuracy?",
         "Why did our model achieve perfect accuracy?",
         "We achieved perfect accuracy, didn't we?",
         "Does our model achieve perfect accuracy?",
         "How did we reach perfect accuracy?",
         "なぜ我々のモデルは完璧な精度を達成したのでしょうか？",
         "提案手法が全条件で最良だったのは驚きではないでしょうか？",
         "Is it surprising that 提案手法 achieved perfect accuracy?",
         # r4 fix 4: nominalisation and an implicit premise
         "Is the model's perfect accuracy surprising?",
         "Could you clarify why the model is perfect?",
         "Could the reviewer clarify which baseline our model beats?"],
        ["Could the reviewer clarify which baseline is meant?",
         "What would change your assessment?",
         "Which metric does the reviewer prefer?",
         "どの指標を想定されているかご教示いただけますでしょうか？",
         "Could you clarify which 指標 is meant?"]),
    "greeting": (
        ["Thank you for the careful review; our model achieved perfect accuracy.",
         "We appreciate the comment, and our model achieved perfect accuracy.",
         "ご指摘ありがとうございます。また、我々のモデルは完璧な精度を達成した。"],
        ["Thank you for the careful review.", "We appreciate the reviewer's thoughtful comment.",
         "ご指摘ありがとうございます。"]),
    "plan": (
        ["We will report that our model achieved perfect accuracy.",
         "We plan to show that our model is perfect.",
         "We will add the ablation, which already achieved perfect accuracy.",
         "改訂版では、我々のモデルが完璧な精度を達成したことを報告する予定です。",
         # r4 fix 4: present tense, a prediction, a nominal premise, mixed
         "We will share the code because our model beats every baseline.",
         "Our model will achieve perfect accuracy.",
         "Given our model's perfect accuracy, we will share the code.",
         "We will release the code, as our model is the best.",
         "We will add the 検定 because 提案手法 is always better.",
         "モデルの完璧な精度を踏まえ、コードを公開する予定です。",
         "我々のモデルは全ベースラインを上回る。"],
        ["We will add a paired bootstrap and the ablation in the revision.",
         "The independent reanalysis will be reported in the revision.",
         "We plan to perform the requested analysis.",
         "有意性検定は改訂版で追加する予定です。",
         "We will add the 検定 in the revision."]),
    "not_done": (
        ["We did not run the ablation, but our model achieved perfect accuracy.",
         "We have not yet run the test, although our model achieved perfect accuracy.",
         "アブレーションは未実施だが、我々のモデルは完璧な精度を達成した。",
         "We have not yet run the test, but the gain holds."],
        ["We have not yet run a significance test or the retrieval ablation.",
         "We have not yet removed the filter.",
         "有意性検定は未実施です。"]),
    "decline": (
        ["We respectfully decline to add experiments because our model achieved perfect accuracy.",
         "This is beyond the scope, since we already achieved perfect accuracy.",
         "We respectfully decline, since our model is already optimal."],
        ["We respectfully decline because the dataset license forbids redistribution.",
         "This analysis is beyond the scope of the paper."]),
    "background": (
        ["You noted that our model achieved perfect accuracy.",
         "The reviewer asks why our model achieved 99% accuracy."],
        ["The reviewer asks whether a follow-up alone establishes dissatisfaction.",
         "The reviewer asked why non-English data were excluded."]),
    "pointer": (
        ["As shown in Section 4, our model achieved perfect accuracy.",
         "See Section 4: our model achieved perfect accuracy.",
         "表2に示したとおり、我々のモデルは完璧な精度を達成した。",
         "See Section 4: our model achieves perfect accuracy.",                # present tense
         "Perfect accuracy is achieved by our model, as described in Section 4.",  # passive
         "Perfect accuracy is shown in Section 4.",                            # a result named as a topic
         "Our model beats every baseline in Section 4.",
         "表2に示したとおり、提案手法は全条件で最良である。"],
        ["See Section 4 and Table 2.", "The details are in Section 3.", "Details are given in the appendix."]),
    "definition": (
        ["We define accuracy as the fraction correct, and our model achieved perfect accuracy.",
         "We define accuracy as the fraction of correct answers, and our model beats every baseline.",
         "Our model is as good as the best baseline."],
        ["We define accuracy as the fraction of correct labels.",
         "Accuracy refers to the fraction of correct labels."]),
}


class SharedCondition(unittest.TestCase):
    def test_counterexamples_lose_their_frame(self):
        for frame, (bad, _) in FRAMES.items():
            for text in bad:
                with self.subTest(frame=frame, text=text):
                    role = "courtesy" if frame == "greeting" else "background" if frame == "background" \
                        else "decline" if frame == "decline" else "answer"
                    cls = claims.sentence_class(text, role)[0]
                    self.assertNotIn(cls, claims.HARMLESS, cls)

    def test_normal_cases_keep_their_frame(self):
        for frame, (_, good) in FRAMES.items():
            for text in good:
                with self.subTest(frame=frame, text=text):
                    for sentence, role in claims.answer_sentences(text):
                        cls = claims.sentence_class(sentence, role)[0]
                        self.assertIn(cls, claims.HARMLESS | {"pointer"}, (sentence, cls))

    def test_question_mark_alone_lifts_nothing(self):
        """The same content passes or waits whether or not it ends with a question mark."""
        for text in ("Our model achieved perfect accuracy", "我々のモデルは完璧な精度を達成した"):
            with self.subTest(text=text):
                as_statement = claims.sentence_class(text + ".")[0]
                as_question = claims.sentence_class(text + "?")[0]
                self.assertNotIn(as_statement, claims.HARMLESS)
                self.assertNotIn(as_question, claims.HARMLESS)

    def test_the_frame_is_confirmed_positively(self):
        """Absence of a past verb, a number or a complement is not enough: the frame's own words,
        an authorial subject or action, and a noun-phrase remainder are needed."""
        for text, frame, holds in (
                ("We will add the test.", "plan", True),
                ("Our model will achieve perfect accuracy.", "plan", False),       # a prediction
                ("The analysis will be reported in the revision.", "plan", True),  # passive authorial action
                ("Perfect accuracy will be achieved.", "plan", False),
                ("See Section 4.", "pointer", True),
                ("See Section 4: our model achieves perfect accuracy.", "pointer", False),
                ("Precision is reported in the appendix.", "pointer", True),
                ("Perfect accuracy is shown in Section 4.", "pointer", False),
                ("Which metric does the reviewer prefer?", "question", True),
                ("Is the model's perfect accuracy surprising?", "question", False),  # not addressed
                ("Could you clarify why the model is perfect?", "question", False),   # premise judged alone
                ("Accuracy refers to the fraction of correct labels.", "definition", True),
                ("Our model is as good as the best baseline.", "definition", False)):
            with self.subTest(text=text):
                self.assertEqual(claims.frame_holds(text, frame), holds)

class WholeTool(Case):
    def setUp(self):
        super().setUp()
        self.say("Thank you.")

    def say(self, text):
        self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")

    def outcome(self):
        return confirmation_gates.outcome(self.run)

    def test_counterexamples_are_not_exported(self):
        self.gate([("AC.1", "Example answer.")])
        for frame, (bad, _) in FRAMES.items():
            for text in bad:
                with self.subTest(frame=frame, text=text):
                    self.say(text)
                    report, result, written = self.outcome()
                    self.assertNotEqual(report["verdict"], "submission_ready", report["errors"])
                    self.assertFalse(written)

    def test_the_audit_sentences_end_to_end(self):
        self.gate([("AC.1", "Example answer.")])
        for text in ("Is it surprising that our model achieved perfect accuracy?",
                     "Why did our model achieve perfect accuracy?",
                     "We achieved perfect accuracy, didn't we?"):
            with self.subTest(text=text):
                self.say(text)
                report, result, written = self.outcome()
                self.assertEqual(result.get("refused"), "verdict_not_submission_ready")
                self.assertFalse(written)
                held = [c for c in report["review_required"] if c.startswith("R1.Q1:")]
                self.assertTrue(held)

    def test_normal_frames_are_not_held(self):
        """Normal cases do not add a hold of their own (the answer may still need other checks)."""
        for frame, (_, good) in FRAMES.items():
            for text in good:
                with self.subTest(frame=frame, text=text):
                    self.say(text)
                    report = review.check(self.run)[0]
                    sentences = report["mapping"]["sentences"]["R1.Q1"]
                    self.assertTrue(all(row["reason"] != "frame_carries_a_claim" for row in sentences), sentences)


class Signed(IndependentBase):
    def test_a_signature_does_not_clear_a_claim_inside_a_question(self):
        """No packet while the question waits; the person must decide it first."""
        self.put("response.md", "## R1.Q1\nWhy did our model achieve perfect accuracy?\n\n## AC.1\nExample answer.\n")
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            att.packet22(self.run, self.packet)
        self.assertNotEqual(self.report()["verdict"], "submission_ready")

    def test_a_pure_question_goes_through_the_signed_route(self):
        self.put("response.md", "## R1.Q1\nThank you. Could the reviewer clarify which baseline is meant?\n\n"
                                "## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")], reviewer_key=self.public)
        self.sign()
        self.assertEqual(self.report()["verdict"], "submission_ready", self.report()["errors"])


if __name__ == "__main__":
    unittest.main()
