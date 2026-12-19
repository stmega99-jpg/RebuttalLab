"""r3: the re-audit's three r2 counterexamples, each with the normal answer it differs from, on the
self-check route and on the route that requires an independent signature.

Synthetic data only; no network. Each counterexample is quoted from the re-audit's r2 results.
Every test checks the judgement axis and the submission export (what response.md would hold).
"""
import datetime
import json
import unittest
from unittest import mock

import attestation as att
import claims
import ledger
import review
import verdict
import test_r2
from test_r2 import holds

Exported = test_r2.Exported  # no tests of its own

HIGH_A = ([7, 10], [2, 10])  # the re-audit's values: A 70%, B 20%


# ---------------------------------------------------------------------------------------------
# Counterexample 1: a comparison worded with a verb no word list had (凌ぐ).

class C1Comparison(Exported):
    WRONG = "観測した割合では、BがAを凌ぐ。"
    RIGHT = "観測した割合では、AがBを凌ぐ。"

    def test_public_example_is_rejected_and_not_exported(self):
        self.local(*HIGH_A, self.WRONG)
        report = self.report()
        self.assertIn("R1.Q1:direction_reversed", report["fail"])
        self.assertEqual(report["axes"]["semantics"]["status"], "fail")
        self.assertEqual(report["verdict"], "blocked")
        self.assert_not_submitted()

    def test_normal_pair_is_exported(self):
        self.local(*HIGH_A, self.RIGHT)
        report = self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assertEqual(report["axes"]["semantics"]["status"], "pass", report["review_required"])
        self.assertEqual([c["status"] for c in report["mapping"]["claims"] if c["kind"] == "direction"],
                         ["consistent"])
        self.assert_submitted(self.RIGHT)

    def test_kana_and_conjugated_forms(self):
        for wrong, right in (("BがAをしのぐ。", "AがBをしのぐ。"),
                             ("BはAを凌いだ。", "AはBを凌いだ。"),
                             ("群Bの成功率は群Aを凌いでいる。", "群Aの成功率は群Bを凌いでいる。")):
            self.start(self.COMMENTS, self.RAW)  # r3.1: a fresh case, so no decision carries over
            with self.subTest(text=wrong):
                self.local(*HIGH_A, wrong)
                self.assertIn("R1.Q1:direction_reversed", self.report()["fail"])
                self.assert_not_submitted()
            with self.subTest(text=right):
                self.local(*HIGH_A, right)
                self.assertNotIn("R1.Q1:direction_reversed", self.report()["fail"])
                self.gate([("AC.1", "Example answer.")])  # r3.1
                self.assert_submitted(right)

    def test_two_sides_with_an_unknown_verb_wait_for_a_person(self):
        """A sentence naming both evidence entities is read even when no word list knows its verb;
        the person's reading is then checked against the values."""
        for text in ("観測した割合では、BがAを圧倒する。", "In the observed rates, B dwarfs A."):
            with self.subTest(text=text):
                self.local(*HIGH_A, text)
                report = self.report()
                self.assertIn("R1.Q1:direction_unresolved", report["review_required"])
                self.assertEqual(holds(report, "comparison")[0]["state"], "pending")
                self.assert_not_submitted()

    def test_the_reading_of_an_unknown_verb_is_checked_against_the_values(self):
        self.local(*HIGH_A, "観測した割合では、BがAを圧倒する。")
        [hold] = holds(self.report(), "comparison")
        self.decide(hold["id"], "read", subject="group:b", relation="higher", object="group:a")
        self.assertIn("R1.Q1:direction_reversed", self.report()["fail"])
        self.assert_not_submitted()
        self.decide(hold["id"], "read", subject="group:a", relation="higher", object="group:b")
        self.assertNotIn("R1.Q1:direction_reversed", self.report()["fail"])

    def test_side_by_side_values_are_left_to_the_number_checks(self):
        self.assertFalse(claims.screen_comparison("Ours reached 40% and the baseline 30%.",
                                                  ["ours", "baseline"]))
        self.assertTrue(claims.screen_comparison("BがAを圧倒する。", ["group:a", "group:b"]))
        self.assertTrue(claims.screen_comparison("BがAを凌ぐ（20%）。", ["group:a", "group:b"]))


# ---------------------------------------------------------------------------------------------
# Counterexample 2: a completion worded with a form of 済む that no cue had.

class C2Completion(Exported):
    PUBLIC = "再集計はすべて済んでおります。"
    NORMAL = "再集計は改訂版で行う予定です。"

    def test_public_example_is_held_and_not_exported(self):
        self.answer(R1_Q1=self.PUBLIC)
        report = self.report()
        self.assertIn("R1.Q1:completion_requires_manual_review", report["review_required"])
        self.assertEqual(report["axes"]["completion"]["status"], "review_required")
        self.assertEqual(report["mapping"]["sentences"]["R1.Q1"][0]["cls"], "needs_evidence")
        self.assert_not_submitted()

    def test_normal_pair_is_exported(self):
        self.answer(R1_Q1=self.NORMAL)
        report = self.report()
        self.assertEqual(report["axes"]["completion"]["status"], "pass", report["review_required"])
        self.assertEqual(report["mapping"]["sentences"]["R1.Q1"][0]["cls"], "plan")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted(self.NORMAL)

    def test_other_forms_of_finished_work_are_held(self):
        for text in ("再集計は済んでいます。", "再集計は既に行いました。", "再集計はすでに終えております。",
                     "集計表は完成しております。", "再集計を完遂しました。", "残りの作業は片付けてあります。"):
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                self.assertIn("R1.Q1:completion_requires_manual_review", self.report()["review_required"])
                self.assert_not_submitted()

    def test_recorded_run_clears_the_hold(self):
        self.answer(R1_Q1=self.PUBLIC)
        [hold] = holds(self.report(), "completion")
        self.decide(hold["id"], "supported", stage="result", run_id="run-3", inputs="counts.csv",
                    outputs="counts-2.csv", version="v1")
        self.assertEqual(self.report()["axes"]["completion"]["status"], "pass")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted(self.PUBLIC)


# ---------------------------------------------------------------------------------------------
# Counterexample 3: "Xと、Y" is a list; an uncertain split is answered piece by piece or held.

class C3Requests(Exported):
    Q = "ファイル形式と、保存期間を教えてください。"
    PUBLIC = "ファイル形式はCSVです。"
    NORMAL = "ファイル形式はCSVで、保存期間は公開後も無期限です。"

    def ask(self, comment, answer):
        self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
        self.manifest = None
        self.answer(R1_Q1=answer)
        return self.report()

    def test_public_example_is_held_and_not_exported(self):
        report = self.ask(self.Q, self.PUBLIC)
        self.assertEqual(report["axes"]["requests"]["status"], "review_required")
        self.assertIn("R1.Q1:request_unresolved", report["review_required"])
        [row] = report["mapping"]["requests"]["R1.Q1"]
        self.assertEqual(row["status"], "unresolved")
        self.assertEqual(row["why"], "object_unanswered")
        self.assert_not_submitted()

    def test_normal_pair_is_exported(self):
        report = self.ask(self.Q, self.NORMAL)
        self.assertEqual(report["axes"]["requests"]["status"], "pass", report["review_required"])
        self.gate([("R1.Q1", self.NORMAL), ("AC.1", "Example answer.")], category="data_or_material")  # r3.1
        self.assert_submitted(self.NORMAL)

    def test_list_markers(self):
        for text in (self.Q, "ファイル形式と保存期間を教えてください。", "ファイル形式、保存期間を教えてください。",
                     "ファイル形式と，保存期間を教えてください。"):
            with self.subTest(text=text):
                state, pieces = claims.facet_split(text)
                self.assertEqual(state, "list")
                self.assertEqual(len(pieces), 2)

    def test_uncertain_split_is_answered_piece_by_piece_or_held(self):
        comment = "表の数値を見直し、図の凡例を修正してください。"
        self.assertEqual(claims.facet_split(comment)[0], "uncertain")
        self.assertEqual(claims.facets(comment), [comment])  # the r2 public facets() is unchanged
        report = self.ask(comment, "表の数値は原データと照合し、改訂版に記載します。")
        [row] = report["mapping"]["requests"]["R1.Q1"]
        self.assertEqual((row["status"], row["why"]), ("unresolved", "split_uncertain"))
        [hold] = holds(report, "request")
        self.assertIn("回答が見つからない対象", hold["note"])
        self.assert_not_submitted()
        report = self.ask(comment, "表の数値は原データと照合し、図の凡例は軸名を加えて改訂版に記載します。")
        self.assertNotIn("R1.Q1:request_unresolved", report["review_required"])


# ---------------------------------------------------------------------------------------------
# Evaluation run 1 (eval_r3.py, saved before these rules): K07, Q06 and Q07 passed as serious
# false passes. The rules below were changed for them, so they are development cases from now on.

class EvalRun1Fixes(Exported):
    def ask(self, comment, answer):
        self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
        self.manifest = None
        self.answer(R1_Q1=answer)
        return self.report()

    def test_k07_phrasal_completion_is_held(self):
        for text in ("The reanalysis has been wrapped up.", "The relabelling is sorted out.",
                     "The missing runs were taken care of."):
            with self.subTest(text=text):
                self.answer(R1_Q1=text)
                self.assertIn("R1.Q1:completion_requires_manual_review", self.report()["review_required"])
                self.assert_not_submitted()
        self.answer(R1_Q1="The reanalysis will be wrapped up before the revision.")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted("The reanalysis will be wrapped up before the revision.")

    def test_q06_a_piece_without_keywords_waits_for_a_person(self):
        comment = "付録の手順を見直し、本文の記述と揃えてください。"
        self.assertEqual(claims.facet_split(comment), ("uncertain", ["付録の手順を見直し", "本文の記述と揃えてください。"]))
        report = self.ask(comment, "付録の手順は改訂版で第二版の記録と照合する予定です。")
        [row] = report["mapping"]["requests"]["R1.Q1"]
        self.assertEqual((row["status"], row["why"]), ("unresolved", "split_uncertain"))
        self.assert_not_submitted()

    def test_q07_a_list_with_sono(self):
        comment = "使用したソフトウェアとその版を教えてください。"
        self.assertEqual(claims.facet_split(comment), ("list", ["使用したソフトウェア", "その版を教えてください。"]))
        report = self.ask(comment, "ソフトウェアはRです。")
        self.assertIn("R1.Q1:request_unresolved", report["review_required"])
        self.assert_not_submitted()

    def test_a_joining_word_is_not_a_requirement(self):
        for comment in ("Please report the runtime. また、メモリ使用量も示してください。", "また、メモリ使用量も示してください。"):
            with self.subTest(comment=comment):
                self.assertEqual(claims.facet_split(comment)[0], "single")


# ---------------------------------------------------------------------------------------------
# A decision lapses when what it rests on changes: the comment, the answer, the evidence, a
# cited source's record, the manuscript or the rule version.

class DecisionsLapse(Exported):
    def cleared(self):
        self.answer(R1_Q1=C2Completion.PUBLIC)
        [hold] = holds(self.report(), "completion")
        self.decide(hold["id"], "supported", stage="result", run_id="run-3", inputs="counts.csv",
                    outputs="counts-2.csv", version="v1")
        report = self.report()
        self.assertEqual(holds(report, "completion")[0]["state"], "cleared")
        self.gate([("AC.1", "Example answer.")])  # r3.1
        self.assert_submitted(C2Completion.PUBLIC)
        return hold["id"]

    def assert_lapsed(self, old_id):
        report = self.report()
        [hold] = holds(report, "completion")
        self.assertEqual(hold["state"], "pending")
        self.assertNotEqual(hold["id"], old_id)
        self.assertIn("R1.Q1:completion_requires_manual_review", report["review_required"])
        self.assert_not_submitted()
        review.prepare(self.run, replay_map=getattr(self, "manifest", None))
        candidates = json.loads((self.run/ledger.FOLDER/"candidates.json").read_text(encoding="utf-8"))
        [row] = [c for c in candidates["candidates"] if c["kind"] == "completion"]
        self.assertEqual((row["status"], row["changed_from"]), ("changed", [old_id]))
        self.assertEqual(row["prefill"].get("run_id"), "run-3")  # offered again, not decided
        decisions = json.loads((self.run/ledger.FILE).read_text(encoding="utf-8"))
        self.assertEqual(decisions["items"][row["id"]]["decision"], "")

    def test_each_change_makes_the_decision_lapse(self):
        def comment(t):
            t.put("reviews.md", review.read(t.run/"reviews.md").replace("Example question.", "Example question?"))
        def other_paragraph(t):
            t.answer(R1_Q1=C2Completion.PUBLIC + "\n\nThe table is in Section 2.")
        def evidence(t):
            t.ev["issues"]["R1.Q1"]["limitations"] = "見本の限界（改訂）"
            t.save()
        def manuscript(t):
            t.put("revised.tex", "\\section{Example}\nRevised text.\n")
        def rules(t):
            t.rules = mock.patch.object(verdict, "RULES_VERSION", verdict.RULES_VERSION + "-next")
            t.rules.start()
            t.addCleanup(t.rules.stop)
        for name, change in (("comment", comment), ("answer", other_paragraph), ("evidence", evidence),
                             ("manuscript", manuscript), ("rules", rules)):
            with self.subTest(change=name):
                self.start(self.COMMENTS, self.RAW)
                self.manifest = None
                old = self.cleared()
                change(self)
                self.assert_lapsed(old)
                if name == "rules":
                    self.rules.stop()

    def test_a_cited_source_record_change_makes_the_decision_lapse(self):
        self.local(*HIGH_A, "観測した割合では、BがAを圧倒する。")
        [hold] = holds(self.report(), "comparison")
        self.decide(hold["id"], "read", subject="group:a", relation="higher", object="group:b")
        self.assertEqual(holds(self.report(), "comparison")[0]["state"], "cleared")
        self.ev["sources"]["S1"]["locator"] = "Example (second run)"
        self.save()
        [hold] = holds(self.report(), "comparison")
        self.assertEqual(hold["state"], "pending")
        self.assert_not_submitted()

    def test_a_change_to_another_issue_leaves_the_decision(self):
        old = self.cleared()
        self.answer(R1_Q1=C2Completion.PUBLIC, AC_1="Example answer, with the details in Section 4.")
        [hold] = [h for h in holds(self.report(), "completion") if h["issue"] == "R1.Q1"]
        self.assertEqual((hold["id"], hold["state"]), (old, "cleared"))


# ---------------------------------------------------------------------------------------------
# A hand-entered source is allowed with its acquisition route and verification history, and is
# never shown as found through Context.dev Scholar.

DOI = " (doi:10.0000/example) [S1]."
SOURCE = " doi:10.0000/example"
TODAY = "2026-12-19"


class ManualSources(Exported):
    PROVENANCE = dict(acquisition=dict(route="publisher_page", detail="the publisher's article page",
                                       obtained_on="2026-12-01"),
                      verification=[dict(checked_on="2026-12-02", checked=["passage", "locator"], by="author"),
                                    dict(checked_on="2026-12-03", checked=["bibliography"], by="coauthor")])

    def setUp(self):
        super().setUp()
        patch = mock.patch("metadata_check.today", return_value=datetime.date.fromisoformat(TODAY))
        patch.start()
        self.addCleanup(patch.stop)

    def direct(self, **fields):
        self.paper("Prior work reported the same split" + DOI, "Prior work reported the same split" + SOURCE)
        record = json.loads((self.run/"S1.source.json").read_text(encoding="utf-8"))
        record.update(origin="direct")
        record.pop("searches", None)
        record.update(fields)
        self.ev["sources"]["S1"]["record_sha256"] = self.put("S1.source.json", record)
        self.save()
        return self.report()

    def test_without_route_and_history_it_waits_and_is_not_exported(self):
        report = self.direct()
        self.assertIn("S1:manual_source_provenance_missing", report["review_required"])
        self.assertEqual(report["axes"]["provenance"]["status"], "review_required")
        self.assert_not_submitted()

    def test_with_route_and_history_it_is_labelled_as_hand_entered(self):
        report = self.direct(**self.PROVENANCE)
        self.assertNotIn("S1:manual_source_provenance_missing", report["review_required"])
        entry = report["bibliography"]["S1"]
        self.assertEqual(entry["origin"], "direct")
        self.assertEqual(entry["manual"], {"route": "publisher_page", "obtained_on": "2026-12-01",
                                           "verifications": 2, "latest_check": "2026-12-03",
                                           "checkers": ["author", "coauthor"]})
        notes = review.source_notes(entry)
        self.assertIn("手入力の出典（Context.dev Scholar 経由ではありません）。支持・反証の検索記録なし", notes)
        self.assertFalse([n for n in notes if "Context.dev API取得記録" in n])
        self.assertNotIn("the publisher's article page", json.dumps(report, ensure_ascii=False))
        # Still not a way round the primary-source check: it waits for that, as before r3.
        self.assertIn("S1:primary_source_review_required", report["review_required"])
        self.assert_not_submitted()

    def test_incomplete_or_impossible_records_wait(self):
        good = self.PROVENANCE
        cases = {"unknown route": dict(good, acquisition=dict(good["acquisition"], route="somewhere")),
                 "no detail": dict(good, acquisition=dict(good["acquisition"], detail=" ")),
                 "future date": dict(good, acquisition=dict(good["acquisition"], obtained_on="2027-01-01")),
                 "checked before obtained": dict(good, verification=[dict(good["verification"][0], checked_on="2026-11-30")]),
                 "no passage check": dict(good, verification=[good["verification"][1]]),
                 "unknown checker": dict(good, verification=[dict(good["verification"][0], by="someone")]),
                 "unknown check": dict(good, verification=[dict(good["verification"][0], checked=["passage", "vibes"])]),
                 "empty history": dict(good, verification=[])}
        for name, fields in cases.items():
            with self.subTest(case=name):
                self.start(self.COMMENTS, self.RAW)
                self.assertIn("S1:manual_source_provenance_missing", self.direct(**fields)["review_required"])

    def test_a_hand_entered_record_cannot_carry_search_records(self):
        self.paper("Prior work reported the same split" + DOI, "Prior work reported the same split" + SOURCE)
        record = json.loads((self.run/"S1.source.json").read_text(encoding="utf-8"))
        record.update(origin="direct", **self.PROVENANCE)
        self.ev["sources"]["S1"]["record_sha256"] = self.put("S1.source.json", record)
        self.save()
        self.assertIn("S1:conflicting_origin", self.report()["fail"])

    def test_a_scholar_record_is_not_relabelled_by_an_acquisition_field(self):
        self.paper("Prior work reported the same split" + DOI, "Prior work reported the same split" + SOURCE)
        record = json.loads((self.run/"S1.source.json").read_text(encoding="utf-8"))
        record.update(**self.PROVENANCE)
        self.ev["sources"]["S1"]["record_sha256"] = self.put("S1.source.json", record)
        self.save()
        entry = self.report()["bibliography"]["S1"]
        self.assertEqual(entry["origin"], "search")
        self.assertNotIn("manual", entry)
        self.assertFalse([n for n in review.source_notes(entry) if "手入力" in n])


# ---------------------------------------------------------------------------------------------
# The same three on the route that requires an independent signature.

class R3SignedRoute(test_r2.SignedRoute):
    COUNTER = [("1", lambda t: t.local(*HIGH_A, C1Comparison.WRONG), "R1.Q1:direction_reversed", "fail"),
               ("2", lambda t: t.answer(R1_Q1=C2Completion.PUBLIC),
                "R1.Q1:completion_requires_manual_review", "review_required"),
               ("3", lambda t: (t.start("## R1.Q1\n" + C3Requests.Q + "\n## AC.1\nExample comment.",
                                        C3Requests.Q + "\n\nExample comment."),
                                t.answer(R1_Q1=C3Requests.PUBLIC)),
                "R1.Q1:request_unresolved", "review_required")]

    def test_normal_answers_are_signed_and_exported(self):
        cases = [(lambda t: t.local(*HIGH_A, C1Comparison.RIGHT), C1Comparison.RIGHT),
                 (lambda t: t.answer(R1_Q1=C2Completion.NORMAL), C2Completion.NORMAL),
                 (lambda t: (t.start("## R1.Q1\n" + C3Requests.Q + "\n## AC.1\nExample comment.",
                                     C3Requests.Q + "\n\nExample comment."),
                             t.answer(R1_Q1=C3Requests.NORMAL)), C3Requests.NORMAL)]
        for setup, sentence in cases:
            with self.subTest(sentence=sentence):
                self.start(self.COMMENTS, self.RAW)
                self.manifest = None
                setup(self)
                self.require_signature()
                for f in (att.RECORD22, att.SIG22):
                    (self.run/f).unlink(missing_ok=True)
                self.assertEqual(self.report(self.keys)["verdict"], "draft_only")
                with self.assertRaisesRegex(ValueError, "case_not_ready"):  # r3.1
                    self.packet()
                self.gate([("AC.1", "Example answer.")] + ([("R1.Q1", sentence)] if sentence == C3Requests.NORMAL else []),
                          self.keys, category="data_or_material")
                self.sign(self.packet())
                self.assertEqual(self.report(self.keys)["verdict"], "submission_ready")
                self.assert_submitted(sentence, self.keys)

    # The r2 tests below are inherited unchanged; they run again here only through the r2 module.
    test_holds_clear_after_a_person_decides_and_the_reviewer_signs = None
    test_completion_hold_clears_with_a_run_record_and_a_signature = None
    test_a_contradicted_comparison_is_a_rejection_no_approval_clears = None


if __name__ == "__main__":
    unittest.main()
