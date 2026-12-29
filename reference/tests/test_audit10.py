"""Tests of the tenth independent audit (A-155 .. A-159) that are not single controls: every counterexample of tests.repro_audit11 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round
adds its section."""
import unittest

from refeval import evaluate

from . import repro_audit11 as r11


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A155RetiredIdReused(unittest.TestCase):
    def test_every_counterexample_and_control_of_a155_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-155"]
        self.assertEqual(len(rows), 172)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_second_retirement_of_the_reused_id_does_not_remove_the_reasons_of_the_first(self):
        for m in r11.MODES:
            for sel in r11.SEL155:
                for reason in ("duplicate_registration", "data_entry_error"):
                    for by in ("P-author", "P-rev"):
                        for reason2 in ("duplicate_registration", "data_entry_error", "protocol_change"):
                            for order in ("12", "21"):
                                three = result(r11.build155(m, sel, reason, by, steps=3, order=order))
                                four = result(r11.build155(m, sel, reason, by, steps=4, reason2=reason2, by2="P-author", order=order))
                                self.assertEqual(three[0], "blocked")
                                self.assertTrue(set(three[1]) <= set(four[1]), (m, sel, reason, by, reason2, order))

    def test_the_reuse_and_the_unverifiable_past_competition_are_reported_independently(self):
        r = evaluate(r11.build155("independent", "only_result", "data_entry_error", "P-rev", steps=4))
        codes = {x["code"]: x for x in r["reasons"]}
        self.assertIn("evidence_resolution_invalid", codes)
        self.assertIn("numeric_selection_undisclosed", codes)
        self.assertEqual(codes["numeric_selection_undisclosed"]["refs"]["resolution"], "RES-1")

    def test_a_note_only_change_of_a_retired_duplicate_stays_ready_and_a_return_to_the_content_is_reported(self):
        for m in r11.MODES:
            self.assertEqual(result(r11.build155(m, "only_result", "duplicate_registration", "P-rev", steps=2, note_only=True, x_same=True)), ("ready", ()))
            self.assertIn("evidence_resolution_invalid", result(r11.build155(m, "only_result", "data_entry_error", "P-rev", versions=3))[1])


if __name__ == "__main__":
    unittest.main()
