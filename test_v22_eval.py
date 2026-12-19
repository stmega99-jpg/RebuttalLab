"""v2.2 final: paired tests for the defects the synthetic count found, and the count itself.

Each defect has a counterexample that must be caught and a normal case that must not be blocked.
The full count (eval_v22.py) must run every case and leave no serious false pass. Synthetic only.
"""
import unittest

import claims
import eval_v22
import review


class JapaneseStructuralReferences(unittest.TestCase):
    def test_table_and_section_numbers_are_not_quantities(self):
        self.assertFalse(review.measured("Xは表2で報告し、Yは5節で議論します。", {}))
        self.assertFalse(review.measured("式(4)と第2章、12行目を参照。", {}))

    def test_a_percentage_after_a_table_name_is_still_a_quantity(self):
        self.assertTrue(review.measured("表2%の改善", {}))
        self.assertTrue(review.measured("改善は表2で12%だった。", {}))

    def test_footnote_is_not_structural(self):
        # English "note 5" is not stripped ("we note 3 failures"), so 脚注5 is not either.
        self.assertTrue(review.measured("脚注5", {}))


class JapaneseCompletion(unittest.TestCase):
    CLAIMS = ("再実験を行い、改善が維持されることを確認しました。",
              "追加の ablation を実施し、gain が維持されました。",
              "第二のデータセットで評価したところ、同様の傾向が見られた。",
              "second dataset で評価した結果、同じ傾向だった。",
              "改訂版では表5に新しい結果を掲載しています。")
    PLANS = ("追加実験は次の版で実施する予定です。",
             "第二のデータセットでの評価は改訂版で追加します。",
             "追加実験の結果は改訂版で報告する予定です。",
             "ご指摘に同意しています。")

    def test_claims_are_caught(self):
        for text in self.CLAIMS:
            with self.subTest(text=text):
                self.assertTrue(review.completion_signal(text))

    def test_plans_are_not_claims(self):
        for text in self.PLANS:
            with self.subTest(text=text):
                self.assertFalse(review.completion_signal(text))


class MixedRequests(unittest.TestCase):
    def test_japanese_request_after_english_sentence_is_its_own_item(self):
        items = claims.request_items("Please report the runtime. 比較対象Zも追加してください。")
        self.assertEqual(len(items), 2)
        _, rows = claims.request_coverage("Please report the runtime. 比較対象Zも追加してください。",
                                          "Runtime は表3で報告します。")
        self.assertEqual([r["status"] for r in rows], ["answered", "unresolved"])

    def test_both_answered(self):
        _, rows = claims.request_coverage("Please clarify X. Yも比較してください。",
                                          "X は3節で明確にし、Yとの比較を表4に加えます。")
        self.assertEqual([r["status"] for r in rows], ["answered", "answered"])


class JapaneseOvertaking(unittest.TestCase):
    def test_object_marked_by_wo(self):
        for text, polarity in (("群Aは群Bを下回った。", -1), ("群Aは群Bを上回った。", 1),
                               ("group A の rate は group B を上回った。", 1)):
            with self.subTest(text=text):
                (c,) = claims.comparisons(text)
                self.assertEqual((c["subject"], c["object"], c["polarity"]), ("group:a", "group:b", polarity))

    def test_direction_against_values(self):
        values = {"group:a": 1, "group:b": 3}
        self.assertEqual(claims.direction("群Aは群Bを下回った。", values)[0]["status"], "consistent")
        self.assertEqual(claims.direction("群Aは群Bを上回った。", values)[0]["status"], "reversed")


class Count(unittest.TestCase):
    def test_every_case_runs_and_none_passes_wrongly(self):
        rows = eval_v22.evaluate()
        self.assertEqual(len(rows), len(eval_v22.CASES))
        self.assertEqual([r for r in rows if r["outcome"] == "not_run"], [])
        self.assertEqual([r["index"] for r in rows if r["outcome"] == "serious_false_pass"], [])
        # The one blocked normal case cites "[3]", which the format rules reject on purpose.
        for r in rows:
            if r["outcome"] == "false_rejection":
                self.assertIn("R1.Q1:unrecognized_citation", r["fail"], r)


if __name__ == "__main__":
    unittest.main()
