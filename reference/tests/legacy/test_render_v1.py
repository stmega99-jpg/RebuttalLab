import unittest
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from refeval.p1a.render import RenderError, number_text, render, round_half_even, to_fraction

from fractions import Fraction


class Rounding(unittest.TestCase):
    def test_hand_written_cases(self):
        cases = [
            ({"decimal": "74.84", "places": 1}, "74.8"), ({"decimal": "74.85", "places": 1}, "74.8"),
            ({"decimal": "74.75", "places": 1}, "74.8"), ({"decimal": "0.25", "places": 1}, "0.2"),
            ({"decimal": "0.35", "places": 1}, "0.4"), ({"decimal": "0.5", "places": 0}, "0"),
            ({"decimal": "1.5", "places": 0}, "2"), ({"decimal": "2.5", "places": 0}, "2"),
            ({"decimal": "-0.25", "places": 1}, "-0.2"), ({"decimal": "-0.35", "places": 1}, "-0.4"),
            ({"decimal": "-0.04", "places": 1}, "0.0"), ({"decimal": "5", "places": 2}, "5.00"),
            ({"decimal": "0.001", "places": 2}, "0.00"), ({"decimal": "0.005", "places": 2}, "0.00"),
            ({"decimal": "0.015", "places": 2}, "0.02"), ({"ratio": [1, 8], "places": 2}, "0.12"),
            ({"ratio": [3, 8], "places": 2}, "0.38"), ({"ratio": [1, 3], "places": 3}, "0.333"),
            ({"ratio": [2, 3], "places": 3}, "0.667"), ({"ratio": [60, 100], "places": 1, "percent": True}, "60.0%"),
            ({"ratio": [1, 8], "places": 1, "percent": True}, "12.5%"), ({"ratio": [1, 16], "places": 1, "percent": True}, "6.2%"),
            ({"ratio": [3, 16], "places": 1, "percent": True}, "18.8%"), ({"ratio": [-1, 8], "places": 2}, "-0.12"),
            ({"ratio": [0, 5], "places": 2}, "0.00"), ({"decimal": "100", "places": 0, "percent": False}, "100"),
        ]
        for number, expected in cases:
            with self.subTest(number=number):
                self.assertEqual(number_text(number), expected)

    def test_agrees_with_decimal_half_even_on_a_grid(self):
        """An outside oracle (decimal.quantize) over exact ratios; the evaluator itself never uses Decimal."""
        checked = 0
        for denominator in (1, 2, 3, 4, 5, 7, 8, 16, 20, 25, 40, 100, 125, 1000):
            for numerator in range(-300, 1301, 7):
                for places in (0, 1, 2, 3):
                    with localcontext() as ctx:
                        ctx.prec = 60
                        quotient = Decimal(numerator) / Decimal(denominator)
                        oracle = int(quotient.scaleb(places).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
                    self.assertEqual(round_half_even(Fraction(numerator, denominator), places), oracle, (numerator, denominator, places))
                    checked += 1
        self.assertGreater(checked, 10000)

    def test_ties_go_to_the_even_neighbour_and_non_ties_do_not(self):
        self.assertEqual([round_half_even(Fraction(n, 2), 0) for n in range(-5, 6)], [-2, -2, -2, -1, 0, 0, 0, 1, 2, 2, 2])
        self.assertEqual(round_half_even(Fraction(1, 3), 0), 0)
        self.assertEqual(round_half_even(Fraction(2, 3), 0), 1)

    def test_no_float_is_involved(self):
        self.assertEqual(to_fraction({"decimal": "0.1"}) + to_fraction({"decimal": "0.2"}), Fraction(3, 10))
        self.assertEqual(number_text({"decimal": "0.1234565", "places": 6}), "0.123456")      # exact tie, even neighbour
        self.assertEqual(number_text({"decimal": "0.1234575", "places": 6}), "0.123458")

    def test_refused_numbers(self):
        for number in ({"decimal": "1e3", "places": 1}, {"decimal": "01.5", "places": 1}, {"decimal": 1.5, "places": 1},
                       {"decimal": "1.5"}, {"decimal": "1.5", "places": 7}, {"decimal": "1.5", "places": -1},
                       {"decimal": "1.5", "places": True}, {"decimal": "1.5", "ratio": [1, 2], "places": 1},
                       {"ratio": [1, 0], "places": 1}, {"ratio": [1.0, 2], "places": 1}, {"ratio": [1, 2, 3], "places": 1},
                       {"places": 1}, {"decimal": "1.5", "places": 1, "mode": "half_up"},
                       {"decimal": "1.5", "places": 1, "percent": "yes"}, "1.5", 1.5, None):
            with self.subTest(number=number):
                with self.assertRaises(RenderError) as ctx:
                    number_text(number)
                self.assertEqual(ctx.exception.code, "template_slot_invalid")


class Templates(unittest.TestCase):
    SLOTS = dict(metric="accuracy", entity="ours", value={"decimal": "74.84", "places": 1}, dataset="example-set", split="test")

    def test_value_statement(self):
        self.assertEqual(render("value_statement", self.SLOTS), "The accuracy of ours was 74.8 on the example-set test split.")

    def test_plan_statement(self):
        slots = {k: v for k, v in self.SLOTS.items() if k != "value"}
        self.assertEqual(render("plan_statement", slots), "We plan to report the accuracy of ours on the example-set test split.")

    def test_unknown_and_incomplete_templates_are_never_rendered(self):
        with self.assertRaises(RenderError) as ctx:
            render("poem", {})
        self.assertEqual(ctx.exception.code, "unsupported_template")
        with self.assertRaises(RenderError) as ctx:
            render("comparison_statement", dict(subject="ours", object="base"))
        self.assertEqual(ctx.exception.code, "template_incomplete")

    def test_slots_are_exact_and_closed(self):
        bad = [dict(self.SLOTS, extra="x"), {k: v for k, v in self.SLOTS.items() if k != "split"},
               dict(self.SLOTS, metric="bleu"), dict(self.SLOTS, split="validation"), dict(self.SLOTS, entity="Ours"),
               dict(self.SLOTS, entity="o" * 40), dict(self.SLOTS, dataset="bad dataset"), dict(self.SLOTS, dataset=3),
               dict(self.SLOTS, value=74.8), dict(self.SLOTS, metric=["accuracy"]), []]
        for slots in bad:
            with self.subTest(slots=slots):
                with self.assertRaises(RenderError) as ctx:
                    render("value_statement", slots)
                self.assertEqual(ctx.exception.code, "template_slot_invalid")

    def test_the_template_table_has_both_kinds(self):
        from refeval.p1a.vocab import TEMPLATES
        self.assertEqual(sorted(k for k, v in TEMPLATES.items() if v["complete"]), ["plan_statement", "value_statement"])
        self.assertEqual(sorted(k for k, v in TEMPLATES.items() if not v["complete"]), ["comparison_statement"])


if __name__ == "__main__":
    unittest.main()
