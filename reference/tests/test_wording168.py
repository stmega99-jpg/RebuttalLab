"""Wording of two diagnostic details (A-168, twelfth audit): the verdict and the reason codes are unchanged, only the detail text says what is true.
A module of the mutant run (tests.test_mutants.MODULES)."""
import unittest

from refeval import evaluate

from . import repro_audit13 as r13


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


def details(data, code, key=None):
    return [x["detail"] for x in evaluate(data)["reasons"] if x["code"] == code and (key is None or x["refs"].get(key))]


class A168TheDiagnosticTextsSayWhatIsTrue(unittest.TestCase):
    STATES = ("unknown", "not_applicable")

    def test_a_condition_the_sentence_states_is_not_called_unshown(self):
        for m in r13.MODES:
            for i in r13.ITEMS167:
                for st in self.STATES:
                    d = details(r13._b163(m, i, "time_id" if i != "time_id" else "setting", st, "same"), "numeric_condition_unreviewed")
                    self.assertEqual(len(d), 1)
                    self.assertIn("which the sentence states but this record does not confirm", d[0])
                    self.assertIn(f"{i} ({st})", d[0])
                    self.assertNotIn("does not show", d[0])

    def test_an_unshown_condition_keeps_the_old_text(self):
        for m in r13.MODES:
            d = details(r13._b163(m, "setting", "time_id", "same", "other"), "numeric_condition_unreviewed")
            self.assertEqual(len(d), 1)
            self.assertTrue(d[0].endswith("differs in time_id, which the sentence does not show"), d[0])

    def test_the_verdict_does_not_change_with_the_text(self):
        for m in r13.MODES:
            self.assertEqual(result(r13._b163(m, "setting", "time_id", "unknown", "same")), ("draft_only", ("numeric_condition_unreviewed",)))
            self.assertEqual(result(r13._b163(m, "setting", "time_id", "unknown", "same", v2="50.0")), ("ready", ()))

    def test_the_vanished_record_text_is_kind_neutral_and_keeps_the_literature_guidance(self):
        for m in r13.MODES:
            for kind in ("S", "E"):
                d = details(r13._b156(m, "only_result", "P-rev", kind), "numeric_selection_undisclosed", "retired_absent")
                self.assertEqual(len(d), 1)
                for phrase in r13._VANISHED168:
                    self.assertIn(phrase, d[0])


if __name__ == "__main__":
    unittest.main()
