"""Rendering of the v2 templates (display_unit, closed phrase table). The P1a rendering tests are kept in tests/legacy."""
import unittest
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction

from refeval import numeric
from refeval.render import RenderError, render, round_half_even

number_text = numeric.number_text


def n(places, unit="proportion", **form):
    return dict(places=places, display_unit=unit, **form)


class Rounding(unittest.TestCase):
    def test_hand_written_cases(self):
        cases = [
            (n(1, decimal="74.84"), "74.8"), (n(1, decimal="74.85"), "74.8"), (n(1, decimal="74.75"), "74.8"),
            (n(1, decimal="0.25"), "0.2"), (n(1, decimal="0.35"), "0.4"), (n(0, decimal="0.5"), "0"), (n(0, decimal="1.5"), "2"),
            (n(0, decimal="2.5"), "2"), (n(1, decimal="0.04"), "0.0"), (n(2, decimal="5"), "5.00"), (n(2, decimal="0.001"), "0.00"),
            (n(2, decimal="0.005"), "0.00"), (n(2, decimal="0.015"), "0.02"), (n(2, ratio=[1, 8]), "0.12"),
            (n(2, ratio=[3, 8]), "0.38"), (n(3, ratio=[1, 3]), "0.333"), (n(3, ratio=[2, 3]), "0.667"),
            (n(1, "percent", ratio=[60, 100]), "60.0%"), (n(1, "percent", ratio=[1, 8]), "12.5%"),
            (n(1, "percent", ratio=[1, 16]), "6.2%"), (n(1, "percent", ratio=[3, 16]), "18.8%"), (n(2, ratio=[0, 5]), "0.00"),
            (n(0, decimal="100"), "100"), (n(1, "percent", decimal="74.85"), "74.8%"), (n(1, "percent", decimal="74.851"), "74.9%"),
        ]
        for number, expected in cases:
            with self.subTest(number=number):
                self.assertEqual(number_text(number), expected)

    def test_a_decimal_is_in_the_display_unit_and_a_ratio_is_a_proportion(self):
        self.assertEqual(number_text(n(1, "percent", decimal="60")), "60.0%")
        self.assertEqual(number_text(n(1, "percent", ratio=[60, 100])), "60.0%")
        self.assertEqual(number_text(n(2, "proportion", ratio=[60, 100])), "0.60")

    def test_agrees_with_decimal_half_even_on_a_grid(self):
        """An outside oracle (decimal.quantize) over exact ratios; the evaluator itself never uses Decimal."""
        checked = 0
        for denominator in (1, 2, 3, 4, 5, 7, 8, 16, 20, 25, 40, 100, 125, 1000):
            for numerator in range(0, 1301, 7):
                for places in (0, 1, 2, 3):
                    with localcontext() as ctx:
                        ctx.prec = 60
                        oracle = int((Decimal(numerator) / Decimal(denominator)).scaleb(places).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
                    self.assertEqual(round_half_even(Fraction(numerator, denominator), places), oracle, (numerator, denominator, places))
                    checked += 1
        self.assertGreater(checked, 10000)

    def test_ties_go_to_the_even_neighbour_and_non_ties_do_not(self):
        self.assertEqual([round_half_even(Fraction(k, 2), 0) for k in range(-5, 6)], [-2, -2, -2, -1, 0, 0, 0, 1, 2, 2, 2])
        self.assertEqual(round_half_even(Fraction(1, 3), 0), 0)
        self.assertEqual(round_half_even(Fraction(2, 3), 0), 1)

    def test_no_float_is_involved(self):
        self.assertEqual(number_text(n(5, decimal="0.123465")), "0.12346")      # exact tie, even neighbour
        self.assertEqual(number_text(n(5, decimal="0.123475")), "0.12348")

    def test_refused_numbers(self):
        for number in (n(1, decimal="1e3"), n(1, decimal="01.5"), n(1, decimal=1.5), dict(decimal="1.5", display_unit="percent"),
                       n(7, decimal="1.5"), n(-1, decimal="1.5"), n(True, decimal="1.5"), n(1, decimal="1.5", ratio=[1, 2]),
                       n(1, ratio=[1, 0]), n(1, ratio=[1.0, 2]), n(1, ratio=[1, 2, 3]), dict(places=1, display_unit="percent"),
                       dict(n(1, decimal="1.5"), mode="half_up"), dict(n(1, decimal="1.5"), percent=True),
                       dict(n(1, decimal="1.5"), percent=False), n(1, decimal="-1.5"), n(1, "bogus", decimal="1.5"), "1.5", 1.5, None):
            with self.subTest(number=number):
                with self.assertRaises(RenderError) as ctx:
                    number_text(number)
                self.assertEqual(ctx.exception.code, "template_slot_invalid")


class Templates(unittest.TestCase):
    SLOTS = dict(metric="accuracy", entity="ours", value=n(1, "percent", decimal="74.84"), dataset="example-set", split="test")

    def test_value_statement(self):
        self.assertEqual(render("value_statement", self.SLOTS), "The accuracy of ours was 74.8% on the example-set test split.")

    def test_the_phrase_table(self):
        """Every optional slot has its closed phrase; the strings are the specification (SPEC.md section 5)."""
        def text(**extra):
            return render("value_statement", dict(self.SLOTS, **extra))
        self.assertEqual(text(metric_variant="balanced"), "The balanced accuracy of ours was 74.8% on the example-set test split.")
        self.assertEqual(text(metric="recall", metric_variant="macro"), "The macro-averaged recall of ours was 74.8% on the example-set test split.")
        self.assertEqual(text(metric="precision", metric_variant="per_class", class_name="cat"),
                         "The per-class precision for class cat of ours was 74.8% on the example-set test split.")
        self.assertEqual(text(aggregation="mean", selection="group_statistic", k=5),
                         "The accuracy of ours was 74.8% on the example-set test split (mean over 5 registered runs in the specified group).")
        self.assertEqual(text(selection="best_of_runs", k=3), "The accuracy of ours was 74.8% on the example-set test split (best of 3 registered runs in the specified group).")
        self.assertEqual(text(selection="preselected_run"),
                         "The accuracy of ours was 74.8% on the example-set test split (a run that the authors state was selected before the evaluation).")
        self.assertEqual(text(selection="only_result"), "The accuracy of ours was 74.8% on the example-set test split (the only registered run).")
        self.assertEqual(text(metric="recall", metric_variant="binary", positive_class="spam"),
                         "The binary recall for positive class spam of ours was 74.8% on the example-set test split.")
        self.assertEqual(text(source_role="secondary_report"), "The accuracy of ours was 74.8% on the example-set test split as cited from a secondary source.")
        self.assertEqual(text(source_role="figure_reading"), "The accuracy of ours was 74.8% on the example-set test split as read from a figure of a source.")
        self.assertEqual(text(source_role="original_report"),
                         "The accuracy of ours was 74.8% on the example-set test split as reported in the original study.")
        self.assertEqual(text(qualifiers=dict(setting="s1", population_id="p1")),
                         "The accuracy of ours was 74.8% on the example-set test split (setting: s1, population: p1).")

    def test_inconsistent_optional_slots_are_refused(self):
        for extra in (dict(k=3), dict(selection="best_of_runs"), dict(selection="best_of_runs", k=1), dict(aggregation="mean", selection="group_statistic", k=1),
                      dict(metric_variant="binary"), dict(positive_class="spam"), dict(metric_variant="binary", class_name="x", positive_class="spam"), dict(aggregation="mean", k=3), dict(aggregation="mean", selection="group_statistic"),
                      dict(selection="group_statistic", k=3), dict(metric_variant="per_class"), dict(class_name="cat"),
                      dict(metric_variant="bogus"), dict(source_role="bogus"), dict(qualifiers=dict(bogus="x")), dict(k=0, selection="best_of_runs"),
                      dict(qualifiers=dict(setting="bad setting"))):
            with self.subTest(extra=extra):
                with self.assertRaises(RenderError) as ctx:
                    render("value_statement", dict(self.SLOTS, **extra))
                self.assertEqual(ctx.exception.code, "template_slot_invalid")

    def test_no_phrase_claims_strength_causes_or_reproducibility(self):
        from refeval import render as r
        words = " ".join(list(r.VARIANT_PHRASE.values()) + list(r.SELECTION_PHRASE.values()) + list(r.AGGREGATION_PHRASE.values())
                         + list(r.ROLE_PHRASE.values())).lower()
        for banned in ("significant", "outperform", "better", "superior", "cause", "because", "reproduc", "robust", "state-of-the-art", "proves"):
            self.assertNotIn(banned, words)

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
        from refeval.vocab import TEMPLATES
        self.assertEqual(sorted(k for k, v in TEMPLATES.items() if v["complete"]), ["plan_statement", "value_statement"])
        self.assertEqual(sorted(k for k, v in TEMPLATES.items() if not v["complete"]), ["comparison_statement"])


if __name__ == "__main__":
    unittest.main()
