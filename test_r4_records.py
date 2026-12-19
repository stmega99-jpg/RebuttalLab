"""r4 Phase 1, F-1: completion decisions need a registered run, not just filled-in fields.

Each defect has a counterexample (must stay unresolved) and a normal case (must still pass).
Synthetic data only; no network.
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import execution_record as er
import ledger
import review
import testkit_r4
from test_v22_p1a import Case

HERE = Path(__file__).resolve().parent
CLAIM = "Additional ablations confirm the effect."
EDIT = "We have revised the limitations section."
CLAIM_JA = "追加実験を実施し、効果を確認した。"
# An edit statement with a second report in the same sentence or paragraph (independent audit,
# 5f57387). The first group is the audit's list; the others are worded differently on purpose.
MIXED = [
    "We have revised the appendix and completed the robustness checks.",
    "We have revised the appendix and verified every label.",
    "We have revised the appendix and validated the model on unseen data.",
    "We have revised the appendix and doubled the sample size.",
    "We have revised the appendix and achieved perfect accuracy.",
    "本文の説明を修正し、全件の再点検を完了した。",
    "We have revised the appendix. We completed the robustness checks.",
    "We have revised the appendix, 全件の再点検を完了した。",          # English and Japanese in one sentence
    "We have revised the appendix and the pipeline now runs end to end without errors.",
    "We revised the text and every reviewer concern is resolved.",
    "We corrected the text and the sample is now balanced.",
    "We have revised the appendix and nothing else was affected.",
]
EDITS = [
    "We have revised the appendix.",
    "We have revised the appendix, as requested by Reviewer 2.",
    "We revised the text per the reviewer's comment and fixed typos.",
    "We have revised the 本文 and clarified the definition.",         # English and Japanese
    "本文の説明を修正した。",
    "原稿の定義を明確化し、脚注を追記した。",
    "Thank you. We have revised the appendix.",
]
GOOD = dict(stage="result", run_id="run-1", inputs="in.csv", outputs="out.csv", version="code v1.2")


class Records(Case):
    SENTENCE = CLAIM

    def setUp(self):
        super().setUp()
        self.say(self.SENTENCE)

    def say(self, text):
        self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")

    def hold(self):
        report = self.check()
        [item] = [c for c in report["claim_holds"] if c["kind"] == "completion"]
        return report, item

    def check(self):
        return review.check(self.run)[0]

    def decide(self, decision="supported", reason="Checked by hand", register=True, **fields):
        _, item = self.hold()
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        entry = data["items"][item["id"]]
        fields = dict(GOOD, **fields)
        if register:
            fields = testkit_r4.with_record(self.run, decision, fields)
        entry.update(decision=decision, reason=reason)
        entry.setdefault("fields", {}).update(fields)
        self.put(ledger.FILE, data)
        return item["id"]

    def codes(self):
        return self.check()["review_required"]

    # --- empty entries -------------------------------------------------------------------

    def test_empty_entries_do_not_approve(self):
        """Counterexample: "x" in every field used to clear the hold (F-1)."""
        for bad in ("x", "n/a", "TBD", "同上", "  ", "..", "ok"):
            with self.subTest(bad=bad):
                self.decide(register=False, run_id=bad, inputs=bad, outputs=bad, version=bad)
                report = self.check()
                self.assertEqual(report["axes"]["completion"]["status"], "review_required")
                self.assertIn("R1.Q1:completion_requires_manual_review", report["review_required"])

    def test_one_empty_field_is_enough_to_refuse(self):
        for field in ("run_id", "inputs", "outputs", "version"):
            with self.subTest(field=field):
                self.decide(register=False, **{field: "x"})
                self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")

    def test_same_text_in_every_field_is_refused(self):
        self.decide(register=False, run_id="run-1", inputs="run-1", outputs="run-1", version="run-1")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")

    def test_a_filled_in_registered_run_still_passes(self):
        """Normal case: the same sentence clears once the run is registered and described."""
        self.decide()
        report = self.check()
        self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
        self.assertEqual(report["assurance"]["kind"], "self")
        self.assertTrue(any("登録済み実行記録" in line for line in report["assurance"]["covered"]))

    # --- existence of the record -------------------------------------------------------------

    def test_plausible_but_unregistered_run_is_refused(self):
        self.decide(register=False)
        report = self.check()
        self.assertIn("R1.Q1:completion_run_unregistered", report["review_required"])
        self.assertEqual(report["axes"]["completion"]["status"], "review_required")
        self.assertNotEqual(report["verdict"], "submission_ready")

    def test_a_stage_label_does_not_lift_the_requirement(self):
        """Counterexample (independent audit): the same sentence and an unregistered run, with the
        stage changed to interpretation or edit, used to reach submission_ready."""
        for text in (CLAIM, CLAIM_JA, "We reran the analysis and the result held."):
            for stage in ("interpretation", "edit"):
                with self.subTest(text=text[:20], stage=stage):
                    self.say(text)
                    self.decide(register=False, stage=stage, run_id="run-9", inputs="notes.txt",
                                outputs="notes-2.txt", version="draft 2")
                    report = self.check()
                    self.assertIn("R1.Q1:completion_stage_mismatch", report["review_required"])
                    self.assertEqual(report["axes"]["completion"]["status"], "review_required")
                    self.assertNotEqual(report["verdict"], "submission_ready")

    def exported(self):
        """(verdict, was response.md written) for a strict submission export on a copy of the case."""
        import confirmation_gates
        report, result, written = confirmation_gates.outcome(self.run)
        return report["verdict"], written

    def test_no_submission_file_for_a_work_claim_under_a_soft_label(self):
        """The audit's reproduction, end to end: no response.md is written, for either label."""
        self.gate([("AC.1", "Example answer.")])
        for stage in ("interpretation", "edit"):
            with self.subTest(stage=stage):
                self.decide(register=False, stage=stage, run_id="run-9", inputs="notes.txt",
                            outputs="notes-2.txt", version="draft 2")
                verdict, written = self.exported()
                self.assertNotEqual(verdict, "submission_ready")
                self.assertFalse(written)

    def test_the_same_sentence_with_a_registered_run_is_exported(self):
        """Normal case for the pair above."""
        self.gate([("AC.1", "Example answer.")])
        fields = testkit_r4.with_record(self.run, "supported", dict(GOOD))
        self.decide(register=False, stage="interpretation", run_id=fields["run_id"],
                    record_sha256=fields["record_sha256"])
        verdict, written = self.exported()
        self.assertEqual(verdict, "submission_ready")
        self.assertTrue(written)

    def test_an_edit_does_not_lift_the_requirement_for_the_rest_of_the_sentence(self):
        """Counterexample (independent audit of 5f57387): "revised the appendix and completed the
        checks" with an unregistered run and stage=edit used to reach submission_ready."""
        self.gate([("AC.1", "Example answer.")])
        for text in MIXED:
            with self.subTest(text=text):
                self.say(text)
                self.decide(register=False, stage="edit", run_id="run-9", inputs="notes.txt",
                            outputs="notes-2.txt", version="draft 2")
                report = self.check()
                self.assertIn("R1.Q1:completion_stage_mismatch", report["review_required"])
                verdict, written = self.exported()
                self.assertNotEqual(verdict, "submission_ready")
                self.assertFalse(written)

    def test_the_same_mixed_sentences_pass_with_a_registered_run(self):
        """Normal case for the pair above: the record is what lifts the requirement."""
        self.gate([("AC.1", "Example answer.")])
        fields = testkit_r4.with_record(self.run, "supported", dict(GOOD))
        for text in MIXED[:6]:
            with self.subTest(text=text):
                self.say(text)
                self.decide(register=False, stage="edit", run_id=fields["run_id"],
                            record_sha256=fields["record_sha256"])
                self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_an_edit_alone_needs_no_run(self):
        """Normal case: sentences that only report editing, English, Japanese and mixed."""
        self.gate([("AC.1", "Example answer.")])
        for text in EDITS:
            with self.subTest(text=text):
                self.say(text)
                self.decide(register=False, stage="edit", run_id="run-9", inputs="notes.txt",
                            outputs="notes-2.txt", version="draft 2")
                report = self.check()
                self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
                verdict, written = self.exported()
                self.assertEqual(verdict, "submission_ready")
                self.assertTrue(written)

    def test_a_written_basis_for_a_mixed_sentence_needs_an_independent_check(self):
        for text in MIXED:
            with self.subTest(text=text):
                self.say(text)
                self.manual("Re-read the dated lab notebook entry", "Second ablation table only", stage="edit")
                report = self.check()
                self.assertIn("R1.Q1:completion_manual_basis", report["review_required"])
                self.assertTrue(report["independence_required"])
                self.assertNotEqual(report["verdict"], "submission_ready")

    def test_an_edit_with_a_written_basis_stays_self_confirmed(self):
        for text in EDITS:
            with self.subTest(text=text):
                self.say(text)
                self.manual("Compared the revised paragraph with the previous draft", "Appendix only", stage="edit")
                report = self.check()
                self.assertNotIn("R1.Q1:completion_manual_basis", report["review_required"])
                self.assertFalse(report["independence_required"])

    def test_closed_vocabulary_and_clauses(self):
        """The rule, not the word list: one word outside the editing vocabulary, or one unknown
        clause among several, makes the sentence need a run."""
        for text, expected in (
                ("We have revised the appendix and the model is robust.", "work"),    # no work word needed
                ("We have revised the appendix and it works.", "work"),
                ("The appendix is now complete and the sample balanced.", "work"),
                ("本文を修正し、結果が安定した。", "work"),
                ("We have revised the appendix.", "edit"),
                ("We have revised the text, as requested by Reviewer 2.", "edit"),
                ("The gap may reflect sampling.", "interpretation"),
                ("The gap may reflect sampling, and we validated the model.", "work"),
                ("The gap may reflect sampling and we validate the model.", "work"),   # first person acting
                ("We will revise the appendix.", None)):                               # one unknown clause
            with self.subTest(text=text):
                self.assertEqual(er.classify_sentence(text), expected)

    def test_a_stage_label_does_not_lift_it_for_a_written_basis_either(self):
        for stage in ("interpretation", "edit"):
            with self.subTest(stage=stage):
                self.manual("Re-read the dated lab notebook entry", "Second ablation table only", stage=stage)
                report = self.check()
                self.assertIn("R1.Q1:completion_manual_basis", report["review_required"])
                self.assertTrue(report["independence_required"])
                self.assertNotEqual(report["verdict"], "submission_ready")

    def test_a_registered_run_satisfies_any_stage_label(self):
        """Normal case: the label does not matter when the record is there."""
        for stage in ("interpretation", "edit", "execution", "result"):
            with self.subTest(stage=stage):
                fields = testkit_r4.with_record(self.run, "supported", dict(GOOD, run_id="run-" + stage))
                self.decide(register=False, stage=stage, run_id=fields["run_id"],
                            record_sha256=fields["record_sha256"])
                self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_a_clear_edit_needs_no_run(self):
        """Normal case: a sentence that only reports an edit is not forced to name a run."""
        self.say(EDIT)
        self.decide(register=False, stage="edit", run_id="run-9", inputs="notes.txt",
                    outputs="notes-2.txt", version="draft 2")
        report = self.check()
        self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
        self.assertEqual(report["assurance"]["kind"], "self")

    def test_a_clear_edit_with_a_written_basis_is_not_escalated(self):
        for text, stage in ((EDIT, "edit"), ("本文の説明を修正した。", "edit")):
            with self.subTest(text=text):
                self.say(text)
                self.manual("Compared the revised paragraph with the previous draft", "Section 5 only", stage=stage)
                report = self.check()
                self.assertNotIn("R1.Q1:completion_manual_basis", report["review_required"])
                self.assertEqual(report["axes"]["completion"]["status"], "pass")

    def test_an_edit_that_also_reports_a_result_needs_a_run(self):
        """Counterexample: an edit statement carrying a result is read as work."""
        for text in ("We revised the discussion, and the added ablation confirms the gain.",
                     "We have revised the limitations section; accuracy rose by 3 points.",
                     "本文を修正し、追加実験で効果を確認した。"):
            with self.subTest(text=text):
                self.say(text)
                self.decide(register=False, stage="edit", run_id="run-9", inputs="notes.txt",
                            outputs="notes-2.txt", version="draft 2")
                self.assertIn("R1.Q1:completion_stage_mismatch", self.check()["review_required"])

    def test_an_unclear_sentence_waits_for_a_run(self):
        """A completion-like sentence that no rule can place as an edit or an interpretation."""
        self.say("The requested robustness check is complete.")
        self.decide(register=False, stage="interpretation", run_id="run-9", inputs="notes.txt",
                    outputs="notes-2.txt", version="draft 2")
        self.assertIn("R1.Q1:completion_stage_mismatch", self.check()["review_required"])

    def test_wording_classes(self):
        for text, expected in ((CLAIM, "work"), (CLAIM_JA, "work"), (EDIT, "edit"), ("本文の説明を修正した。", "edit"),
                               ("These findings suggest that the effect may depend on sample size.", "interpretation"),
                               ("この差は注釈者の違いによる可能性がある。", "interpretation"),
                               ("We revised Section 3 of the manuscript.", "edit"),   # a section number is not a figure
                               ("We revised the text and accuracy rose to 74.8%.", "work"),
                               ("We found a typo and corrected the wording.", "work"),  # uncertain: waits for a run
                               ("Thank you.", None)):
            with self.subTest(text=text):
                self.assertEqual(er.classify_sentence(text), expected)

    def test_input_output_and_version_must_match_the_record(self):
        self.decide()
        for change in (dict(outputs="other.csv"), dict(inputs="other-in.csv"), dict(version="code v9")):
            with self.subTest(change=change):
                data = json.loads(review.read(self.run/ledger.FILE))
                [entry] = [e for e in data["items"].values() if e["kind"] == "completion"]
                saved = dict(entry["fields"])
                entry["fields"].update(change)
                self.put(ledger.FILE, data)
                self.assertIn("R1.Q1:completion_record_mismatch", self.codes())
                entry["fields"] = saved
                self.put(ledger.FILE, data)
                self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_the_table_says_why_a_decision_does_not_apply(self):
        self.decide()
        (self.run/"out.csv").write_text("a different result\n", encoding="utf-8")
        review.prepare(self.run)
        table = review.read(self.run/ledger.FOLDER/"review-table.md")
        self.assertIn("### 記入不備", table)
        self.assertIn("登録した入力・出力ファイルが変更または削除されています", table)

    def test_the_record_digest_field_must_match(self):
        self.decide(record_sha256="0" * 64)
        self.assertIn("R1.Q1:completion_record_stale", self.codes())

    # --- changes after approval ------------------------------------------------------------

    def test_changed_output_file_withdraws_the_approval(self):
        self.decide()
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")
        (self.run/"out.csv").write_text("a different result\n", encoding="utf-8")
        report = self.check()
        self.assertIn("R1.Q1:completion_run_changed", report["review_required"])
        self.assertEqual(report["axes"]["completion"]["status"], "review_required")
        (self.run/"out.csv").write_text("synthetic file for out.csv\n", encoding="utf-8")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")  # restored: applies again

    def test_deleted_output_file_withdraws_the_approval(self):
        self.decide()
        (self.run/"out.csv").unlink()
        self.assertIn("R1.Q1:completion_run_changed", self.codes())

    def test_changed_input_file_withdraws_the_approval(self):
        self.decide()
        (self.run/"in.csv").write_text("edited input\n", encoding="utf-8")
        self.assertIn("R1.Q1:completion_run_changed", self.codes())

    def test_unrelated_file_change_does_not_withdraw_it(self):
        """Normal case: only files named in the record matter."""
        self.decide()
        (self.run/"notes.txt").write_text("unrelated\n", encoding="utf-8")
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_second_run_does_not_disturb_the_first(self):
        self.decide()
        testkit_r4.with_record(self.run, "supported", dict(GOOD, run_id="run-2", outputs="out2.csv"))
        self.assertEqual(self.check()["axes"]["completion"]["status"], "pass")

    def test_edited_registry_is_refused(self):
        self.decide()
        path = self.run/er.FILE
        data = json.loads(path.read_text(encoding="utf-8"))
        data["records"][0]["version"] = "code v9.9"
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(review.Invalid):
            self.check()

    def test_registry_change_changes_the_snapshot(self):
        before = self.check()["snapshot"]
        self.decide()
        self.assertNotEqual(before, self.check()["snapshot"])

    # --- manual basis ---------------------------------------------------------------------

    def manual(self, substitute, scope, stage="result"):
        self.decide(register=False, stage=stage, run_id="", inputs="", outputs="", version="",
                    substitute=substitute, scope=scope)

    def test_manual_basis_must_say_something(self):
        for substitute, scope in (("x", "y"), ("n/a", "n/a"), ("same", "same"), ("checked by hand", "ok"),
                                  ("a written note from a colleague", "a written note from a colleague")):
            with self.subTest(substitute=substitute, scope=scope):
                self.manual(substitute, scope)
                self.assertEqual(self.check()["axes"]["completion"]["status"], "review_required")

    def test_manual_basis_needs_an_independent_check(self):
        self.manual("Re-read the lab notebook entry dated before submission",
                    "Only the second ablation table; not the raw logs")
        report = self.check()
        self.assertIn("R1.Q1:completion_manual_basis", report["review_required"])
        self.assertTrue(report["independence_required"])
        self.assertNotEqual(report["verdict"], "submission_ready")
        self.assertTrue(any("代替根拠" in line for line in report["assurance"]["covered"]))

    # --- assurance statement --------------------------------------------------------------

    def test_assurance_says_what_is_not_covered(self):
        self.decide()
        a = self.check()["assurance"]
        joined = "\n".join(a["not_covered"])
        self.assertIn("実験が実際に行われたこと", joined)
        self.assertIn("独立した第三者", joined)  # self confirmation is not independent
        self.assertEqual(a["kind"], "self")

    # --- prepare offers the record's fields, never a decision -------------------------------

    def test_prepare_copies_record_fields_but_not_the_decision(self):
        testkit_r4.with_record(self.run, "supported", GOOD)
        _, item = self.hold()
        review.prepare(self.run)
        data = json.loads(review.read(self.run/ledger.FILE))
        data["items"][item["id"]]["fields"]["run_id"] = "run-1"
        self.put(ledger.FILE, data)
        review.prepare(self.run)
        entry = json.loads(review.read(self.run/ledger.FILE))["items"][item["id"]]
        self.assertEqual((entry["decision"], entry["reason"]), ("", ""))
        self.assertEqual(entry["fields"]["outputs"], "out.csv")
        self.assertEqual(entry["fields"]["record_sha256"], er.assess(self.run)["run-1"]["record_sha256"])
        self.assertEqual(entry["fields"]["stage"], "")


class ClauseRule(unittest.TestCase):
    """The rule, not a word list: an edit statement followed or joined by any other report needs a
    run. The reports below avoid the words the older lists knew; the protection is that anything
    outside the closed editing vocabulary, or any unknown clause or sentence, counts as work."""

    @staticmethod
    def needs(paragraph):
        import claims

        def harmless(clause, role):
            name = claims.sentence_class(clause, role)[0]
            return name if name in review.HARMLESS_CLASSES else None
        return er.requires_run(claims.answer_sentences(review.REF.sub(" ", paragraph)), harmless)

    REPORTS_EN = ["the results held", "everything passes", "it is robust", "we are confident", "no errors remain",
                  "the reviewers agreed", "the baseline lost", "coverage is complete", "the bug is gone",
                  "performance doubled", "the model generalizes", "nothing changed", "the gap closed",
                  "all labels are correct", "we did it", "the checks are done"]
    REPORTS_JA = ["結果は安定した", "すべて問題なかった", "精度が上がった", "誤りはなくなった", "全件を確認した",
                  "差は消えた", "うまくいった", "問題は解消した"]
    EDIT_EN = ["We have revised the appendix", "We revised the text", "We clarified the definition",
               "We have added a limitation paragraph"]
    EDIT_JA = ["本文の説明を修正し", "原稿の定義を明確化し", "脚注を追記し"]

    def test_edit_plus_another_report_needs_a_run(self):
        cases = []
        for edit in self.EDIT_EN:
            for report in self.REPORTS_EN:
                for joint in (" and ", ", ", "; ", ", and ", " and also ", ", but ", ": "):
                    cases.append(f"{edit}{joint}{report}.")
                cases.append(f"{edit}. {report[0].upper() + report[1:]}.")
            for report in self.REPORTS_JA:
                cases += [f"{edit}、{report}。", f"{edit}。{report}。"]          # English edit, Japanese report
        for edit in self.EDIT_JA:
            for report in self.REPORTS_JA + self.REPORTS_EN:
                end = "。" if report in self.REPORTS_JA else "."
                cases += [f"{edit}、{report}{end}", f"{edit}。{report}{end}", f"{edit} and {report}{end}"]
        self.assertGreater(len(cases), 700)
        missed = [c for c in cases if not self.needs(c)]
        self.assertEqual(missed, [])

    def test_edits_alone_and_harmless_neighbours_need_no_run(self):
        """Normal cases: English, Japanese and mixed."""
        for text in ("We have revised the appendix.", "We have revised the appendix, as requested by Reviewer 2.",
                     "We revised the 本文 and clarified the definition.", "本文の説明を修正した。",
                     "原稿の定義を明確化し、脚注を追記した。", "We have revised Section 3 and Table 2 for clarity.",
                     "本文を修正し、図2のキャプションを訂正した。",
                     "Thank you for the careful reading. We have revised the appendix.",
                     "We have revised the appendix. We will add the checks in the next version.",
                     "We have revised the appendix. See Section 5 for details.",
                     "We have revised the appendix. Could the reviewer clarify which experiment is meant?",
                     "本文を修正した。追加実験は改訂版で行う予定です。",
                     "We have revised the appendix and will run the ablation in the next version."):
            with self.subTest(text=text):
                self.assertFalse(self.needs(text))

    def test_a_plan_cannot_hide_a_report(self):
        for text in ("We have revised the appendix. We achieved perfect accuracy and will revise the text.",
                     "We have revised the appendix. Since we completed the checks, we will now revise the text.",
                     "We have revised the appendix. The appendix now lists all prompts.",
                     # r4: a question that presupposes a past fact is not harmless
                     "We have revised the appendix. Why was the experiment excluded?"):
            with self.subTest(text=text):
                self.assertTrue(self.needs(text))


class RegisterRun(unittest.TestCase):
    def setUp(self):
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        (self.run/"out.csv").write_text("result\n", encoding="utf-8")
        (self.run/"in.csv").write_text("input\n", encoding="utf-8")

    def reg(self, **kw):
        args = dict(run_id="run-1", version="v1", outputs=["out.csv"], inputs=["in.csv"])
        args.update(kw)
        return er.register(self.run, **args)

    def code(self, **kw):
        with self.assertRaises(er.RecordError) as caught:
            self.reg(**kw)
        return str(caught.exception)

    def test_normal_registration_and_chain(self):
        first = self.reg()
        (self.run/"out2.csv").write_text("more\n", encoding="utf-8")
        second = self.reg(run_id="run-2", outputs=["out2.csv"])
        self.assertEqual(second["prev_sha256"], first["record_sha256"])
        self.assertEqual({k: v["status"] for k, v in er.assess(self.run).items()},
                         {"run-1": "registered", "run-2": "registered"})
        text = (self.run/er.FILE).read_text(encoding="utf-8")
        self.assertNotIn(str(self.run), text)  # no absolute path is stored

    def test_refusals(self):
        self.assertEqual(self.code(run_id="x"), "invalid_run_id")
        self.assertEqual(self.code(version="x"), "vacuous_version")
        self.assertEqual(self.code(outputs=[]), "output_required")
        self.assertEqual(self.code(outputs=["missing.csv"]), "artifact_missing")
        self.assertEqual(self.code(outputs=["../out.csv"]), "invalid_artifact_name")
        self.assertEqual(self.code(outputs=["/etc/hostname"]), "invalid_artifact_name")
        self.assertEqual(self.code(outputs=["C:/x/out.csv"]), "invalid_artifact_name")
        self.assertEqual(self.code(outputs=["out.csv"], inputs=["out.csv"]), "duplicate_artifact")
        self.reg()
        self.assertEqual(self.code(), "duplicate_run_id")

    def test_links_are_refused(self):
        outside = self.run.parent/(self.run.name + "-outside.txt")
        outside.write_text("x\n", encoding="utf-8")
        self.addCleanup(outside.unlink)
        try:
            os.symlink(outside, self.run/"link.csv")
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links are not available")
        self.assertEqual(self.code(outputs=["link.csv"]), "artifact_missing")

    def test_declared_input_digest_cannot_be_rechecked_and_is_marked(self):
        entry = self.reg(inputs=[], input_digests=[("big/input.parquet", "a" * 64)])
        self.assertFalse(entry["inputs"][0]["verifiable"])
        self.assertEqual(er.assess(self.run)["run-1"]["status"], "registered")
        self.assertEqual(er.assess(self.run)["run-1"]["declared_inputs"], ["big/input.parquet"])

    def test_edit_or_removal_in_the_middle_is_detected(self):
        self.reg()
        (self.run/"out2.csv").write_text("more\n", encoding="utf-8")
        self.reg(run_id="run-2", outputs=["out2.csv"])
        path = self.run/er.FILE
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["records"][0]
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(er.RecordError):
            er.load(self.run)

    def test_cli_registers_and_verifies(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run([sys.executable, "-B", str(HERE/"execution_record.py"), "register", str(self.run),
                               "--id", "run-5", "--version", "v2", "--output", "out.csv", "--input", "in.csv"],
                              capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("does not show that the run took place", done.stdout)
        ok = subprocess.run([sys.executable, "-B", str(HERE/"execution_record.py"), "verify", str(self.run)],
                            capture_output=True, text=True, env=env)
        self.assertEqual(ok.returncode, 0)
        (self.run/"out.csv").write_text("changed\n", encoding="utf-8")
        bad = subprocess.run([sys.executable, "-B", str(HERE/"execution_record.py"), "verify", str(self.run)],
                             capture_output=True, text=True, env=env)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("artifact_changed", bad.stdout)

    def test_vacuous_function_pairs(self):
        for text in ("x", "", "  ", "n/a", "同上", "ｘｘ", "....", "none", "ok", "-"):
            self.assertTrue(er.vacuous(text), text)
        for text in ("run-3", "v1", "out.csv", "二回目の追加実験", "code 2.0", "ablation_no_retrieval"):
            self.assertFalse(er.vacuous(text), text)


if __name__ == "__main__":
    unittest.main()
