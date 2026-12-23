"""Unit tests of the exact numeric library (refeval.numeric), P1b-1 commit 1. Spec expectations are written by hand."""
import unittest
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction

from refeval import numeric as nm
from refeval.render import RenderError


def fact(original, scale="percent", exactness="rounded", rounding="nearest_even", **extra):
    v = dict(original_string=original, scale=scale, exactness=exactness)
    if exactness == "rounded":
        v["rounding"] = rounding
    v.update(extra)
    return v


def slot(decimal=None, places=1, unit="percent", ratio=None):
    s = dict(places=places, display_unit=unit)
    s.update(decimal=decimal) if ratio is None else s.update(ratio=ratio)
    return s


def codes(fv, number, **kw):
    return [c for c, _ in nm.compare_display(nm.FactValue(fv), number, **kw)]


class Parsing(unittest.TestCase):
    def test_decimal_forms(self):
        self.assertEqual(nm.parse_decimal("74.84"), (Fraction(1871, 25), 2))
        for bad in ("-1", "1e3", "1.", ".5", "01", "1.1234567", "0x1", " 1", "1" * 17, 7, None, "٣"):
            self.assertIsNone(nm.parse_decimal(bad), bad)

    def test_value_object_is_closed(self):
        self.assertEqual(nm.value_problems(fact("74.84")), [])
        self.assertTrue(nm.value_problems(dict(fact("74.84"), extra=1)))
        self.assertTrue(nm.value_problems(fact("101", "percent")))
        self.assertTrue(nm.value_problems(fact("1.5", "proportion")))
        self.assertTrue(nm.value_problems(dict(fact("74.84"), rounding="bogus")))
        self.assertTrue(nm.value_problems(fact("74.84", resolution_places=1)), "resolution cannot be coarser than the digits")
        self.assertEqual(nm.value_problems(fact("7/10", "proportion", "exact_ratio", ratio=[7, 10])), [])
        self.assertTrue(nm.value_problems(fact("7/11", "proportion", "exact_ratio", ratio=[7, 10])))
        self.assertTrue(nm.value_problems(fact("1", "proportion", "exact_ratio", ratio=[11, 10])))

    def test_old_percent_flag_is_not_accepted(self):
        self.assertTrue(nm.number_problems(dict(decimal="74.8", places=1, percent=True, display_unit="percent")))
        self.assertTrue(nm.number_problems(dict(decimal="74.8", places=1)))
        with self.assertRaises(RenderError):
            nm.number_text(dict(decimal="74.8", places=1, percent=True))


class Rounding(unittest.TestCase):
    def test_direct_rounding_is_not_double_rounding(self):          # A-53
        self.assertEqual(nm.number_text(slot("74.851", 1)), "74.9%")
        self.assertEqual(nm.number_text(slot("74.85", 1)), "74.8%")
        self.assertEqual(nm.number_text(slot("74.849", 1)), "74.8%")

    def test_against_decimal_module(self):
        for n in range(0, 20001, 7):
            text = f"{n // 100}.{n % 100:02d}"
            for places in range(0, 4):
                want = str(Decimal(text).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN))
                got = nm.number_text(slot(text, places, "proportion" if n < 100 else "percent"))
                self.assertEqual(got.rstrip("%"), want, (text, places))

    def test_boundaries(self):                                      # A-53
        r = nm.FactValue(fact("4/10000", "proportion", "exact_ratio", ratio=[4, 10000]))
        self.assertEqual([c for c, _ in nm.compare_display(r, slot(ratio=[4, 10000], places=1))], ["numeric_boundary_misrepresented"])
        self.assertEqual(nm.number_text(slot(ratio=[4, 10000], places=2)), "0.04%")
        self.assertEqual(nm.compare_display(r, slot(ratio=[4, 10000], places=2)), [])
        r = nm.FactValue(fact("9999/10000", "proportion", "exact_ratio", ratio=[9999, 10000]))
        self.assertEqual(nm.number_text(slot(ratio=[9999, 10000], places=1)), "100.0%")
        self.assertEqual([c for c, _ in nm.compare_display(r, slot(ratio=[9999, 10000], places=1))], ["numeric_boundary_misrepresented"])
        self.assertEqual(nm.compare_display(r, slot(ratio=[9999, 10000], places=2)), [])
        one = nm.FactValue(fact("1/1", "proportion", "exact_ratio", ratio=[1, 1]))
        self.assertEqual(nm.compare_display(one, slot(ratio=[1, 1], places=0)), [])


class Resolution(unittest.TestCase):
    def test_rounded_value_precision_and_ambiguity(self):           # A-52, A-69
        f = fact("74.84")
        self.assertEqual(codes(f, slot("74.84", 2)), [])
        self.assertEqual(codes(f, slot("74.84", 1)), [])            # both ends of [74.835, 74.845] give 74.8
        self.assertEqual(codes(f, slot("74.84", 3)), ["numeric_precision_overstated"])
        self.assertEqual(codes(fact("74.85"), slot("74.85", 1)), ["numeric_display_ambiguous"])
        self.assertEqual(codes(fact("74.5"), slot("74.5", 0)), ["numeric_display_ambiguous"])
        self.assertEqual(codes(fact("74.8"), slot("74.8", 0)), [])  # [74.75, 74.85] -> 75 only
        self.assertEqual(codes(f, slot("74.8", 1)), ["numeric_value_mismatch"], "exact comparison before rounding")

    def test_reduced_digits_need_a_nearest_rounding(self):          # D-14
        for rounding in ("truncate", "unknown"):
            f = fact("74.84", rounding=rounding)
            self.assertEqual(codes(f, slot("74.84", 2)), [], "a faithful quotation is allowed")
            self.assertEqual(codes(f, slot("74.84", 1)), ["numeric_display_ambiguous"])

    def test_zero_point_seven(self):                                # A-69: not refused only because of the string
        by_hundredths = fact("0.7", "proportion", resolution_places=2)
        self.assertEqual(codes(by_hundredths, slot("70", 0)), [])
        self.assertEqual(codes(fact("0.7", "proportion"), slot("70", 0)), ["numeric_precision_overstated"])
        self.assertEqual(codes(fact("0.7", "proportion"), slot("0.7", 1, "proportion")), [])
        self.assertEqual(codes(fact("7/10", "proportion", "exact_ratio", ratio=[7, 10]), slot(ratio=[7, 10], places=0)), [])

    def test_exact_two_thirds_is_rounded_once_from_the_exact_value(self):
        f = fact("2/3", "proportion", "exact_ratio", ratio=[2, 3])
        self.assertEqual(nm.number_text(slot(ratio=[2, 3], places=1)), "66.7%")
        self.assertEqual(nm.compare_display(nm.FactValue(f), slot(ratio=[2, 3], places=1)), [])
        self.assertEqual(codes(f, slot("66.7", 1)), ["numeric_value_mismatch"])
        capped = dict(f, display_places_max=1)
        self.assertEqual(nm.value_problems(capped), [])
        self.assertEqual(codes(capped, slot(ratio=[2, 3], places=2)), ["numeric_precision_overstated"])

    def test_counts_are_not_a_ratio(self):                          # A-69, A-52
        f = fact("60/100", "proportion", "exact_ratio", ratio=[60, 100])
        counts = (60, 100)
        self.assertEqual(codes(f, slot(ratio=[60, 100], places=0), basis="observed_counts", counts=counts), [])
        self.assertEqual(codes(f, slot(ratio=[3, 5], places=0), basis="observed_counts", counts=counts), ["numeric_value_mismatch"])
        self.assertEqual(codes(f, slot("60", 0), basis="observed_counts", counts=counts), ["numeric_value_mismatch"])
        self.assertEqual(nm.number_text(slot(ratio=[60, 100], places=0)), "60%")
        self.assertEqual(codes(f, slot("0.6", 1, "proportion")), [], "a proportion decimal is the same quantity")
        self.assertEqual(codes(f, slot("0.6", 1, "percent")), ["numeric_value_mismatch"], "0.6 percent is not 60 percent")

    def test_counts_consistency(self):
        rounded = nm.FactValue(fact("74.84", "percent"))
        self.assertTrue(nm.counts_consistent(rounded, dict(numerator=7484, denominator=10000)))
        self.assertTrue(nm.counts_consistent(rounded, dict(numerator=7480, denominator=10000)) is False)
        self.assertFalse(nm.counts_consistent(nm.FactValue(fact("1/3", "proportion", "exact_ratio", ratio=[1, 3])), dict(numerator=1, denominator=4)))
        self.assertTrue(nm.counts_problems(dict(numerator=5, denominator=4), None))
        self.assertTrue(nm.counts_problems(None, 0))


if __name__ == "__main__":
    unittest.main()
