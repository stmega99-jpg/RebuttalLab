"""r3.1: total classification. Every answer sentence that no rule names a class for waits for a
person; a clear contradiction is never lifted by a person's decision or a signature; and a check
over many answers finds any unclassified sentence that slipped through unchecked.

Synthetic data only; no network. The random answers use a fixed seed and the standard library
(no new dependency).
"""
import json
import random
import unittest

import attestation as att
import claims
import confirmation_gates as cg
import eval_r2
import eval_r3
import ledger
import review
import test_r2
from test_r2 import holds

Exported = test_r2.Exported
HIGH_A = ([7, 10], [2, 10])
POSITIVE = {"greeting", "background", "decline", "question", "plan", "not_done", "prior_work",
            "definition", "pointer", "needs_evidence", "cited_or_revised"}


def unchecked(report):
    """Sentence records that no rule classified and that carry no decision state: a leak."""
    return [(issue, r) for issue, rows in report["mapping"].get("sentences", {}).items() for r in rows
            if r["cls"] not in POSITIVE and "state" not in r]


def leaks(report):
    """Everything that would let an unclassified sentence reach a submission unread."""
    found = [("unchecked", issue, r["start"]) for issue, r in unchecked(report)]
    for issue, rows in report["mapping"].get("sentences", {}).items():
        for r in rows:
            if r["cls"] == "unclassified" and r.get("state") not in (None, "cleared") and \
                    f"{issue}:claim_unclassified" not in report["review_required"] and \
                    f"{issue}:claim_rejected" not in report["fail"]:
                found.append(("state_without_code", issue, r["start"]))
            if report["verdict"] == "submission_ready" and r["cls"] == "unclassified" and r.get("state") != "cleared":
                found.append(("submitted_unread", issue, r["start"]))
    return found


def corpus():
    """Answer sentences from the evaluation pairs, test texts and the counterexamples so far."""
    texts = set()
    for items in (eval_r3.DEV, eval_r3.EVAL, eval_r2.PUBLIC, eval_r2.PAIRS):
        for item in items:
            for setup in item[4:6]:
                cell = setup.__closure__ or ()
                for c in cell:
                    if isinstance(c.cell_contents, str) and len(c.cell_contents) > 3:
                        texts.add(c.cell_contents)
    texts |= {"Example answer.", "We sampled randomly.", "The file format is CSV.", "BがAを圧倒する。",
              "再集計はすべて済んでおります。", "The reanalysis has been wrapped up.", "See Section 3.",
              "Thank you for this comment.", "We will report the comparison in the revision.",
              "The threshold is defined as the median score.", "Prior work reported consistent gains."}
    return sorted(t for t in texts if "\n" not in t and not t.startswith(("Please", "Could", "Why")))


class TotalClassification(Exported):
    def test_every_unclassified_sentence_waits_and_is_recorded(self):
        self.answer(R1_Q1="We sampled randomly. The file format is CSV. We will report it in the revision.")
        report = self.report()
        classes = [r["cls"] for r in report["mapping"]["sentences"]["R1.Q1"]]
        self.assertEqual(classes, ["unclassified", "unclassified", "plan"])
        self.assertEqual([r.get("state") for r in report["mapping"]["sentences"]["R1.Q1"]],
                         ["pending", "pending", None])
        self.assertEqual(len([h for h in holds(report, "claim") if h["issue"] == "R1.Q1"]), 2)
        self.assertEqual(leaks(report), [])
        self.assert_not_submitted()

    def test_a_result_claim_cannot_be_set_aside_as_not_a_claim(self):
        self.answer(R1_Q1="The method is robust to noise.")
        held = {s: i for i, (_, s) in cg.held(self.run).items()}
        cg.write(self.run, [held["The method is robust to noise."]], "not_a_claim", cg.REASON,
                 {"category": "other_statement"})
        self.assertIn("R1.Q1:claim_unclassified", self.report()["review_required"])
        cg.write(self.run, [held["The method is robust to noise."]], "supported", cg.REASON,
                 {"basis": "Table 4 reports the noise sweep"})
        self.assertNotIn("R1.Q1:claim_unclassified", self.report()["review_required"])

    def test_one_decision_per_sentence_no_bulk_approval(self):
        self.answer(R1_Q1="We sampled randomly. The file format is CSV.")
        held = cg.held(self.run)
        first = next(i for i, (_, s) in held.items() if s == "We sampled randomly.")
        cg.write(self.run, [first], "not_a_claim", cg.REASON, {"category": "method"})
        report = self.report()
        states = [r.get("state") for r in report["mapping"]["sentences"]["R1.Q1"]]
        self.assertEqual(states, ["cleared", "pending"])
        self.assertIn("R1.Q1:claim_unclassified", report["review_required"])
        self.assert_not_submitted()

    def test_a_decision_lapses_when_the_sentence_changes(self):
        self.answer(R1_Q1="We sampled randomly.")
        self.gate([("R1.Q1", "We sampled randomly."), ("AC.1", "Example answer.")], category="method")
        self.assert_submitted("We sampled randomly.")
        self.answer(R1_Q1="We sampled randomly, except for the first week.")
        report = self.report()
        self.assertIn("R1.Q1:claim_unclassified", report["review_required"])
        self.assert_not_submitted()

    def test_the_note_gives_a_place_not_the_sentence(self):
        self.answer(R1_Q1="Our collaborator Fictus Taro sampled randomly.")
        report = self.report()
        [hold] = [h for h in holds(report, "claim") if h["issue"] == "R1.Q1"]
        self.assertNotIn("Fictus", hold["note"])
        self.assertIn("R1.Q1 の回答", hold["note"])

    def test_policy_cues_is_never_submission_ready(self):
        self.answer(R1_Q1="We will report it in the revision.")
        self.gate([("AC.1", "Example answer.")])
        self.assert_submitted("We will report it in the revision.")
        self.put("policy.json", dict(mode="local", claim_screening="cues"))
        report = self.report()
        self.assertIn("claim_screening_partial", report["review_required"])
        self.assert_not_submitted()


class Contradictions(Exported):
    """A clear contradiction with the evidence is a rejection: decisions on the other holds,
    invented decision entries and a signature do not lift it."""

    def reversed_case(self):
        self.local(*HIGH_A, "観測した割合では、BがAを凌ぐ。\n\nWe sampled randomly.")
        report = self.report()
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        return report

    def clear_every_hold(self):
        review.prepare(self.run, replay_map=self.manifest)
        data = json.loads(review.read(self.run/ledger.FILE))
        for cid, entry in data["items"].items():
            kind = entry.get("kind")
            choice = {"claim": ("supported", {"basis": "Checked against the evidence by hand"}),
                      "comparison": ("not_a_comparison", {}), "completion": ("supported", dict(
                          stage="result", run_id="run-1", inputs="in.csv", outputs="out.csv", version="v1"))}
            if kind in choice:
                decision, fields = choice[kind]
                entry.update(decision=decision, reason="Approved by hand", fields=fields)
        # An invented entry that claims to confirm the direction.
        data["items"]["D-" + "0" * 16] = dict(kind="direction", digest="0" * 64, decision="confirmed",
                                              reason="Approved by hand", fields={"evidence_quote": "B is higher"})
        self.put(ledger.FILE, data)

    def test_approving_every_other_hold_does_not_lift_a_reversed_comparison(self):
        self.reversed_case()
        self.clear_every_hold()
        report = self.report()
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        self.assertEqual(report["verdict"], "blocked")
        self.assertEqual([c for c in report["review_required"] if c.endswith("claim_unclassified")], [])
        self.assert_not_submitted()

    def test_a_reading_against_the_values_is_a_rejection(self):
        self.local(*HIGH_A, "観測した割合では、BがAを圧倒する。")
        [hold] = holds(self.report(), "comparison")
        self.decide(hold["id"], "read", subject="group:b", relation="higher", object="group:a")
        report = self.report()
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        self.assert_not_submitted()

    def test_wrong_numbers_are_not_lifted_by_decisions(self):
        self.paper("Ours reached 30% and the baseline 40%" + " (doi:10.0000/example) [S1].",
                   "Ours reached 40% and the baseline 30% doi:10.0000/example")
        report = self.report()
        self.assertEqual(report["axes"]["numbers"]["status"], "fail")
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        for entry in data["items"].values():
            if entry.get("kind") in ("claim", "quantity"):
                entry.update(decision="confirmed" if entry["kind"] == "quantity" else "not_a_claim",
                             reason="Approved by hand",
                             fields={"entity": "ours", "unit": "%", "evidence": "Table 1", "category": "other_statement"})
        self.put(ledger.FILE, data)
        report = self.report()
        self.assertEqual(report["axes"]["numbers"]["status"], "fail")
        self.assertEqual(report["verdict"], "blocked")
        self.assert_not_submitted()


class ContradictionsSigned(test_r2.SignedRoute):
    # The r2 tests of the base class run in test_r2 only.
    test_counterexamples_get_no_packet_and_a_signature_does_not_clear_them = None
    test_a_contradicted_comparison_is_a_rejection_no_approval_clears = None
    test_holds_clear_after_a_person_decides_and_the_reviewer_signs = None
    test_completion_hold_clears_with_a_run_record_and_a_signature = None
    test_normal_answers_are_signed_and_exported = None

    def test_a_signature_over_a_contradiction_clears_nothing_but_the_signature_step(self):
        self.local(*HIGH_A, "観測した割合では、BがAを凌ぐ。\n\nWe sampled randomly.")
        self.require_signature()
        Contradictions.clear_every_hold(self)
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            self.packet()
        self.forge()
        report = self.report(self.keys)
        self.assertEqual(report["attestation"], "attested")
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        self.assertEqual(report["verdict"], "blocked")
        self.assert_not_submitted(self.keys)

    def test_a_signature_does_not_clear_a_waiting_sentence(self):
        self.answer(R1_Q1="We sampled randomly.")
        self.require_signature()
        with self.assertRaisesRegex(ValueError, "case_not_ready"):
            self.packet()
        self.forge()
        report = self.report(self.keys)
        self.assertEqual(report["attestation"], "attested")
        self.assertIn("R1.Q1:claim_unclassified", report["review_required"])
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.assert_not_submitted(self.keys)
        # A proper decision, then a real packet and signature, makes it submittable.
        for f in (att.RECORD22, att.SIG22):
            (self.run/f).unlink(missing_ok=True)
        self.gate([("R1.Q1", "We sampled randomly."), ("AC.1", "Example answer.")], self.keys, category="method")
        self.sign(self.packet())
        self.assertEqual(self.report(self.keys)["verdict"], "submission_ready")
        self.assert_submitted("We sampled randomly.", self.keys)

    def test_improper_decisions_get_no_packet(self):
        self.answer(R1_Q1="We sampled randomly.")
        self.require_signature()
        ids = list(cg.held(self.run))
        for label, decision, reason, fields in cg.IMPROPER:
            with self.subTest(label=label):
                cg.write(self.run, ids, decision, reason, fields)
                with self.assertRaisesRegex(ValueError, "case_not_ready"):
                    self.packet()


class LeakDetection(Exported):
    """Answers built from many sentences: no unclassified sentence may pass without a state."""

    def test_random_answers_have_no_unchecked_sentence(self):
        texts = corpus()
        self.assertGreater(len(texts), 80)
        rng = random.Random(20261219)
        for trial in range(60):
            picked = rng.sample(texts, rng.randint(1, 3))
            with self.subTest(trial=trial, picked=picked):
                self.answer(R1_Q1=" ".join(picked))
                report = self.report()
                self.assertEqual(leaks(report), [])
                self.assertEqual(sum(len(v) for v in report["mapping"]["sentences"].values()),
                                 sum(len(claims.answer_sentences(p)) for p in
                                     review.sections(review.read(self.run/"response.md")).values()))

    def test_every_single_sentence_of_the_corpus(self):
        for text in corpus():
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                report = self.report()
                self.assertEqual(leaks(report), [])
                if report["verdict"] == "submission_ready":
                    self.assertFalse([r for r in report["mapping"]["sentences"]["R1.Q1"]
                                      if r["cls"] == "unclassified"])

    def test_the_detector_finds_a_leak(self):
        """Negative control: with the old cue screening an unclassified sentence passes unread,
        and the detector reports it."""
        self.answer(R1_Q1="We sampled randomly.")
        self.put("policy.json", dict(mode="local", claim_screening="cues"))
        report = self.report()
        self.assertEqual(leaks(report), [("unchecked", "R1.Q1", 0), ("unchecked", "AC.1", 0)])

    def test_the_detector_finds_a_submitted_unread_sentence(self):
        fake = dict(verdict="submission_ready", review_required=[], fail=[],
                    mapping=dict(sentences={"R1.Q1": [dict(start=0, end=5, cls="unclassified", reason="x",
                                                           state="pending")]}))
        self.assertEqual(leaks(fake), [("state_without_code", "R1.Q1", 0), ("submitted_unread", "R1.Q1", 0)])


if __name__ == "__main__":
    unittest.main()
