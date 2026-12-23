"""The P1b-1 controls (tests/controls_p1b1.py): hand-written expectations, counted apart from the 287 P1a controls."""
import unittest

from refeval import evaluate

from .controls import CONTROLS
from .controls_p1b1 import NEW
from .gate import normalized


class P1b1Controls(unittest.TestCase):
    def test_every_new_control_has_its_hand_written_result(self):
        for name, kind, build, state, codes, twin in NEW:
            with self.subTest(control=name):
                result = evaluate(build())
                self.assertEqual(normalized(result), (state, set(codes)),
                                 [(r["code"], r["subject"], r["detail"]) for r in result["reasons"]])

    def test_names_are_unique_and_do_not_reuse_a_p1a_name(self):
        names = [c[0] for c in NEW]
        self.assertEqual(len(set(names)), len(names))
        self.assertFalse(set(names) & {c[0] for c in CONTROLS})

    def test_the_19_original_constructions_are_all_present(self):
        twins = sorted(c[5] for c in NEW if c[1] == "twin_b")
        self.assertEqual(twins, [6, 27, 28, 29, 30, 31, 32, 62, 63, 64, 65, 145, 146, 153, 154, 165, 242, 282, 283])
        self.assertEqual({c[3] for c in NEW if c[1] == "twin_b"}, {"blocked"})
        self.assertTrue(all("numeric_source_changed" in c[4] for c in NEW if c[1] == "twin_b"))

    def test_both_kinds_of_inputs_exist_in_every_state(self):
        for kind in ("normal", "anomaly"):
            self.assertTrue(any(c[1] == kind for c in NEW), kind)
        self.assertEqual({c[3] for c in NEW if c[1] == "normal"}, {"ready"})
        self.assertEqual({c[3] for c in NEW if c[1] == "anomaly"}, {"blocked", "draft_only"})


if __name__ == "__main__":
    unittest.main()
