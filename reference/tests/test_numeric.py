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
        self.assertTrue(nm.value_problems(fact("74.84", resolution_places=1)), "resolution must equal the printed digits")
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

    def test_zero_point_seven(self):                                # A-69, A-79: decided by the notation, not by the string alone
        printed = fact("0.7", "proportion")
        self.assertEqual(codes(printed, slot("70", 0)), ["numeric_precision_overstated"], "a printed tenth is not a whole percent")
        self.assertEqual(codes(printed, slot("0.7", 1, "proportion")), [])
        self.assertTrue(nm.value_problems(fact("0.7", "proportion", resolution_places=2)), "a finer resolution than the digits is not declarable")
        self.assertEqual(nm.value_problems(fact("0.7", "proportion", resolution_places=1)), [])
        self.assertEqual(codes(fact("0.70", "proportion"), slot("70", 0)), [], "a printed hundredth is a whole percent")
        self.assertEqual(codes(fact("7/10", "proportion", "exact_ratio", ratio=[7, 10]), slot(ratio=[7, 10], places=0)), [])

    def test_display_places_max_caps_every_kind_of_value(self):     # A-79
        for kind in (fact("74.84"), fact("74.84", exactness="exact_decimal"), fact("3/4", "proportion", "exact_ratio", ratio=[3, 4])):
            capped = dict(kind, display_places_max=0)
            number = slot(ratio=[3, 4], places=1) if kind["exactness"] == "exact_ratio" else slot("74.84", 1)
            self.assertIn("numeric_precision_overstated", codes(capped, number), kind)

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

    def test_the_interval_of_each_rounding_rule_and_its_ends(self):          # A-80: boundary just below, on, and just above
        from fractions import Fraction as F
        def inside(f, text):
            return nm.FactValue(f).interval().contains(F(text))
        half = F(1, 2000)                                                      # a half step of the third proportion place
        even, odd = fact("74.8"), fact("74.9")                                   # last digits 8 (even) and 9 (odd), percent, 3 places
        for f, end_in in ((even, True), (odd, False)):
            v = nm.FactValue(f).exact
            self.assertEqual(inside(f, v - half), end_in, "the tie ends belong to the even neighbour only")
            self.assertEqual(inside(f, v + half), end_in)
            self.assertTrue(inside(f, v - half + F(1, 10 ** 7)) and inside(f, v + half - F(1, 10 ** 7)))
            self.assertFalse(inside(f, v - half - F(1, 10 ** 7)) or inside(f, v + half + F(1, 10 ** 7)))
        away = fact("74.8", rounding="nearest_away")
        v = nm.FactValue(away).exact
        self.assertTrue(inside(away, v - half) and not inside(away, v + half), "away from zero: the lower tie end rounds up into it")
        loose = fact("74.8", rounding="nearest_unspecified")
        self.assertTrue(inside(loose, v - half) and inside(loose, v + half), "an unspecified tie rule: both ends, conservatively")
        trunc = fact("74.8", rounding="truncate")
        self.assertTrue(inside(trunc, v) and not inside(trunc, v + F(1, 1000)) and not inside(trunc, v - F(1, 10 ** 7)))
        unknown = fact("74.8", rounding="unknown")
        self.assertTrue(inside(unknown, v + F(1, 1000)) and inside(unknown, v - F(1, 1000)) and not inside(unknown, v + F(2, 1000)))
        self.assertNotEqual(nm.FactValue(trunc).interval().lo, nm.FactValue(unknown).interval().lo, "truncate is not an unknown rounding")

    def test_intervals_that_only_touch_at_an_end(self):
        a, b = nm.FactValue(fact("74.8")).interval(), nm.FactValue(fact("74.9")).interval()           # 74.8 even, 74.9 odd
        self.assertTrue(a.intersects(b) is False, "the shared end 74.85 belongs to 74.8 alone")
        c, d = nm.FactValue(fact("74.8", rounding="nearest_unspecified")).interval(), nm.FactValue(fact("74.9", rounding="nearest_unspecified")).interval()
        self.assertTrue(c.intersects(d))

    def test_counts_through_the_source_rounding_rule(self):                  # A-80: 7485/10000 and 7495/10000
        def ok(original, n, rounding="nearest_even"):
            return nm.counts_consistent(nm.FactValue(fact(original, rounding=rounding)), dict(numerator=n, denominator=10000))
        self.assertTrue(ok("74.8", 7485) and not ok("74.9", 7485))
        self.assertTrue(ok("75.0", 7495) and not ok("74.9", 7495))
        self.assertTrue(ok("74.9", 7485, "nearest_away") and not ok("74.8", 7485, "nearest_away"))
        self.assertTrue(ok("74.8", 7485, "nearest_unspecified") and ok("74.9", 7485, "nearest_unspecified"))
        self.assertTrue(ok("74.8", 7489, "truncate") and not ok("74.8", 7479, "truncate") and not ok("74.8", 7490, "truncate"))

    def test_whole_successes(self):                                          # A-75
        f = nm.FactValue(fact("74.84", exactness="exact_decimal"))
        self.assertFalse(nm.successes_possible(f, 100))
        self.assertTrue(nm.successes_possible(f, 10000) and nm.successes_possible(f, 2500) and not nm.successes_possible(f, 1000))
        r = nm.FactValue(fact("74.8"))
        self.assertTrue(nm.successes_possible(r, 1000) and not nm.successes_possible(r, 100))
        self.assertTrue(nm.successes_possible(nm.FactValue(fact("74.8")), 10 ** 12), "no enumeration of a huge n")

    def test_counts_consistency(self):
        rounded = nm.FactValue(fact("74.84", "percent"))
        self.assertTrue(nm.counts_consistent(rounded, dict(numerator=7484, denominator=10000)))
        self.assertTrue(nm.counts_consistent(rounded, dict(numerator=7480, denominator=10000)) is False)
        self.assertFalse(nm.counts_consistent(nm.FactValue(fact("1/3", "proportion", "exact_ratio", ratio=[1, 3])), dict(numerator=1, denominator=4)))
        self.assertTrue(nm.counts_problems(dict(numerator=5, denominator=4), None))
        self.assertTrue(nm.counts_problems(None, 0))


if __name__ == "__main__":
    unittest.main()
