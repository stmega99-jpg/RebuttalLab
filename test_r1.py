"""r1: the re-audit's counterexamples (I-13, I-14, I-16) and the fallback that sends claims no rule
classified to a person (re-audit condition 1), with normal cases that must still pass.

Synthetic data only; no network. Each counterexample is quoted from the re-audit as written.
"""
import json
import unittest

import claims
import confirmation_gates
import ledger
import testkit_r4
import review
from test_v22_p1a import Case


def holds(report, kind):
    return [h for h in report["claim_holds"] if h["kind"] == kind]


class ReauditCounterexamples(Case):
    """Each sentence below reached submission_ready in v2.2 and was written to response.md."""

    def assert_not_submitted(self, report):
        self.assertNotEqual(report["verdict"], "submission_ready")
        out = self.root/"submission"
        result = review.export(self.run, "submission", strict=True, out=out,
                               replay_map=getattr(self, "manifest", None))
        self.assertEqual(result.get("refused"), "verdict_not_submission_ready")
        self.assertFalse((out/"response.md").exists())

    def test_i16_reversed_comparisons_fail(self):
        # Observed: group A 10%, group B 30%.
        for text in ("The match rate in group B trailed that of group A.", "B's rate was below A's."):
            with self.subTest(text=text):
                self.local([1, 10], [3, 10], text)
                report = review.check(self.run, replay_map=self.manifest)[0]
                self.assertIn("R1.Q1:direction_reversed", report["fail"])
                self.assertEqual(report["verdict"], "blocked")
                self.assert_not_submitted(report)

    def test_i16_correct_direction_is_not_failed(self):
        for text in ("The match rate in group A trailed that of group B.", "A's rate was below B's."):
            with self.subTest(text=text):
                self.start(self.COMMENTS, self.RAW)  # r3.1: a fresh case, so no decision carries over
                self.local([1, 10], [3, 10], text)
                report = review.check(self.run, replay_map=self.manifest)[0]
                self.assertFalse([c for c in report["fail"] + report["review_required"]
                                  if "direction" in c or c.startswith("R1.Q1:")], report["review_required"])
                # r3.1: the filler answer of AC.1 waits for a person; after that the axis passes.
                report = confirmation_gates.gate(self, self.run, [("AC.1", "Example answer.")],
                                                 replay_map=self.manifest)
                self.assertEqual(report["axes"]["semantics"]["status"], "pass", report["review_required"])

    def test_i14_unrecorded_completion_claims_are_held(self):
        for text in ("The requested robustness check is complete.", "ご要望の感度分析は完了済みです。",
                     "全条件で改善を認めた。"):
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                report = self.check()
                self.assertIn("R1.Q1:completion_requires_manual_review", report["review_required"])
                self.assertEqual(report["axes"]["completion"]["status"], "review_required")
                self.assert_not_submitted(report)

    def test_i14_recorded_run_clears_the_hold(self):
        """Not a blanket refusal: the same sentence passes once a person records the run."""
        self.answer(R1_Q1="The requested robustness check is complete.")
        [hold] = holds(self.check(), "completion")
        self.decide(hold["id"], "supported", stage="execution", run_id="run-3", inputs="inputs.csv",
                    outputs="out.csv", version="v1")
        report = self.check()
        self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])

    def test_i13_second_request_needs_its_own_answer(self):
        self.start("## R1.Q1\nPlease explain sampling and justify the threshold.\n## AC.1\nExample comment.",
                   "Please explain sampling and justify the threshold.\n\nExample comment.")
        self.answer(R1_Q1="We sampled randomly.")
        report = self.check()
        self.assertIn("R1.Q1:request_unresolved", report["review_required"])
        self.assertEqual([r["status"] for r in report["mapping"]["requests"]["R1.Q1"]],
                         ["answered", "unresolved"])
        self.assert_not_submitted(report)
        self.answer(R1_Q1="We sampled randomly, and the threshold follows the validation split in Section 3.")
        self.assertEqual(self.check()["axes"]["requests"]["status"], "pass")

    def test_i13_japanese_compound_request(self):
        self.start("## R1.Q1\nサンプリング方法を説明し、閾値の根拠を示してください。\n## AC.1\nExample comment.",
                   "サンプリング方法を説明し、閾値の根拠を示してください。\n\nExample comment.")
        self.answer(R1_Q1="サンプリング方法は無作為抽出です。")
        self.assertIn("R1.Q1:request_unresolved", self.check()["review_required"])
        self.answer(R1_Q1="サンプリング方法は無作為抽出で、閾値は検証用データで選びました。")
        self.assertEqual(self.check()["axes"]["requests"]["status"], "pass")


class RequestUnits(unittest.TestCase):
    def test_coordinated_requests_are_separate_units(self):
        self.assertEqual([t for t, _ in review.request_units(
            "Please explain sampling and justify the threshold.")],
            ["Please explain sampling", "and justify the threshold."])
        self.assertEqual([t for t, _ in review.request_units("サンプリング方法を説明し、閾値の根拠を示してください。")],
                         ["サンプリング方法を説明し、", "閾値の根拠を示してください。"])

    def test_one_request_with_two_objects_stays_one(self):
        self.assertEqual(len(review.request_units("Please report X and Y.")), 1)
        self.assertEqual(len(review.request_units("表を見直し、誤りがあれば修正してください。")), 1)

    def test_single_request_must_share_content(self):
        items = [("Please justify the threshold.", "request")]
        self.assertEqual(claims.cover(items, "We sampled randomly.")[0]["status"], "unresolved")
        self.assertEqual(claims.cover(items, "The threshold was chosen on held-out data.")[0]["status"],
                         "answered")

    def test_general_comment_takes_any_substantive_answer(self):
        self.assertEqual(claims.cover([("Example question.", "general")], "Example answer.")[0]["status"],
                         "answered")


class ComparisonReading(Case):
    """A comparison the parser cannot read is read by a person and checked against the values."""

    def decide(self, hold_id, decision, reason="Checked by hand", **fields):
        review.prepare(self.run, replay_map=self.manifest)  # r1: prepare takes the replay manifest
        decisions = json.loads(review.read(self.run/ledger.FILE))
        entry = decisions["items"][hold_id]
        entry.update(decision=decision, reason=reason)
        entry.setdefault("fields", {}).update(testkit_r4.with_record(self.run, decision, fields))
        self.put(ledger.FILE, decisions)

    def test_unparsed_comparison_waits_for_a_person(self):
        self.pending_reading()

    def pending_reading(self):
        self.local([1, 10], [3, 10], "Group B matched group A.")
        report = review.check(self.run, replay_map=self.manifest)[0]
        self.assertIn("R1.Q1:direction_unresolved", report["review_required"])
        [hold] = holds(report, "comparison")
        self.assertEqual(hold["state"], "pending")
        return hold

    def test_reading_contradicting_the_values_fails(self):
        hold = self.pending_reading()
        self.decide(hold["id"], "read", subject="group:b", relation="equal", object="group:a")
        report = review.check(self.run, replay_map=self.manifest)[0]
        self.assertIn("R1.Q1:direction_reversed", report["fail"])

    def test_reading_matching_the_values_passes(self):
        self.local([1, 10], [3, 10], "Relative to group A, group B stood out.")
        report = review.check(self.run, replay_map=self.manifest)[0]
        [hold] = holds(report, "comparison")
        self.decide(hold["id"], "read", subject="group:b", relation="higher", object="group:a")
        report = review.check(self.run, replay_map=self.manifest)[0]
        self.assertNotIn("R1.Q1:direction_unresolved", report["review_required"])
        self.assertNotIn("R1.Q1:direction_reversed", report["fail"])

    def test_reading_outside_the_evidence_is_not_a_decision(self):
        hold = self.pending_reading()
        self.decide(hold["id"], "read", subject="group:c", relation="higher", object="group:a")
        report = review.check(self.run, replay_map=self.manifest)[0]
        self.assertEqual(holds(report, "comparison")[0]["state"], "invalid")
        self.assertIn("R1.Q1:direction_unresolved", report["review_required"])

    def test_not_a_comparison_needs_a_reason(self):
        hold = self.pending_reading()
        self.decide(hold["id"], "not_a_comparison", reason="")
        self.assertIn("R1.Q1:direction_unresolved",
                      review.check(self.run, replay_map=self.manifest)[0]["review_required"])
        self.decide(hold["id"], "not_a_comparison", reason="It restates the design, not a result")
        self.assertNotIn("R1.Q1:direction_unresolved",
                         review.check(self.run, replay_map=self.manifest)[0]["review_required"])


class ClaimScreening(Case):
    def test_unclassified_result_claim_waits_for_a_person(self):
        self.answer(R1_Q1="The method is robust to noise.")
        report = self.check()
        self.assertIn("R1.Q1:claim_unclassified", report["review_required"])
        [hold] = [h for h in holds(report, "claim") if h["issue"] == "R1.Q1"]  # r3.1: AC.1's filler waits too
        self.decide(hold["id"], "not_a_claim", reason="")
        self.assertIn("R1.Q1:claim_unclassified", self.check()["review_required"])
        self.decide(hold["id"], "supported", reason="Table 4 of the paper", basis="")
        self.assertIn("R1.Q1:claim_unclassified", self.check()["review_required"])
        self.decide(hold["id"], "supported", reason="Checked", basis="Table 4 reports the noise sweep")
        self.assertNotIn("R1.Q1:claim_unclassified", self.check()["review_required"])
        self.decide(hold["id"], "unsupported")
        self.assertIn("R1.Q1:claim_rejected", self.check()["fail"])

    def test_plans_and_cited_prior_work_are_not_screened(self):
        for text in ("We will check robustness to noise in the revision.", "追加実験は次の版で実施する予定です。",
                     "Prior work reported consistent gains.", "We explain X in Section 3 and cite Y there."):
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                report = self.check()
                self.assertFalse([c for c in report["review_required"] + report["fail"]
                                  if c.startswith("R1.Q1:") and ("claim_" in c or "completion" in c)], text)
        # r3.1: a sentence that no rule classifies is no longer let through; it waits for a person.
        self.start(self.COMMENTS, self.RAW)
        self.answer(R1_Q1="We sampled randomly.")
        confirmation_gates.gate(self, self.run, [("R1.Q1", "We sampled randomly."), ("AC.1", "Example answer.")],
                                category="method")

    def test_modal_verbs_do_not_hide_a_claim(self):
        self.answer(R1_Q1="We can confirm that all checks passed.")
        self.assertIn("R1.Q1:completion_requires_manual_review", self.check()["review_required"])

    def test_policy_all_screens_every_unclassified_sentence(self):
        self.answer(R1_Q1="We sampled randomly.")
        # r3.1: every unclassified sentence is screened by default.
        self.assertIn("R1.Q1:claim_unclassified", self.check()["review_required"])
        self.put("policy.json", dict(mode="local", claim_screening="all"))
        self.assertIn("R1.Q1:claim_unclassified", self.check()["review_required"])
        # "cues" lets the sentence through unread, so the case can never be submission_ready.
        self.put("policy.json", dict(mode="local", claim_screening="cues"))
        report = self.check()
        self.assertNotIn("R1.Q1:claim_unclassified", report["review_required"])
        self.assertIn("claim_screening_partial", report["review_required"])
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.put("policy.json", dict(mode="local", claim_screening="none"))
        self.assertIn("invalid_policy_claim_screening", self.check()["fail"])

    def test_screened_items_are_in_the_signed_mapping(self):
        self.answer(R1_Q1="The method is robust to noise.")
        report = self.check()
        self.assertEqual(report["mapping"]["screened"]["R1.Q1"][0]["state"], "pending")


class Screen(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(claims.screen("The requested robustness check is complete."), "completion")
        self.assertEqual(claims.screen("全条件で改善を認めた。"), "completion")
        self.assertEqual(claims.screen("The method is robust to noise."), "claim")
        # r4: a question that presupposes a result ("the gain") and is not addressed to the reviewer is
        # no longer exempt from screening; it waits for a person ("claim"), not for a run record.
        self.assertEqual(claims.screen("Does the gain persist?"), "claim")
        self.assertIsNone(claims.screen("Does the reviewer prefer a paired test?"))
        self.assertIsNone(claims.screen("Example answer."))
        # Cited prior work is not screened (the v2.2 completion rule may still hold some forms).
        self.assertIsNone(claims.screen("先行研究では一貫した改善が報告されている。"))

    def test_decision_kinds_are_registered(self):
        self.assertIn("comparison", ledger.ALLOWED)
        self.assertIn("claim", ledger.ALLOWED)
        self.assertEqual(ledger.ALLOWED["claim"]["unsupported"], "reject")


if __name__ == "__main__":
    unittest.main()
