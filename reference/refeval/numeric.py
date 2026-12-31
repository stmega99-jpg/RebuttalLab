"""Exact numbers of P1b-1 (ref-numeric-11): fact values, display slots, comparison. Pure; no float anywhere.

Every quantity is a Fraction in PROPORTION units (74.84 percent is 1871/2500). A fact value is either exact
(exact_decimal, exact_ratio) or a printed, rounded value with a resolution. The comparison of a displayed number with a fact
is done on the exact values BEFORE any rounding (V1 against V2); the displayed text is then rounded once from the exact
slot value. This module decides nothing about approvals, evidence sets or documents.
"""
import re
from fractions import Fraction

from .render import RenderError, format_scaled, round_half_even

NUMERIC_VERSION = "ref-numeric-11"
MAX_PLACES = 6
MAX_DIGITS = 16                  # characters of a decimal string (input size limit; checked before any Fraction is built)
MAX_INT = 10 ** 12               # numerators, denominators and counts
_DEC = re.compile(r"(0|[1-9][0-9]{0,9})(?:\.([0-9]{1,6}))?")
SCALES = ("percent", "proportion")
EXACTNESS = ("exact_decimal", "exact_ratio", "rounded")
ROUNDINGS = ("nearest_even", "nearest_away", "nearest_unspecified", "truncate", "unknown")
NEAREST = ("nearest_even", "nearest_away", "nearest_unspecified")
DISPLAY_UNITS = ("percent", "proportion")
CONVERSIONS = ("identity", "percent_to_proportion", "proportion_to_percent")


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def parse_decimal(text):
    """(Fraction, places) of a plain non-negative decimal string, or None. Bounded before any arithmetic."""
    if not isinstance(text, str) or len(text) > MAX_DIGITS:
        return None
    m = _DEC.fullmatch(text)
    if not m:
        return None
    frac = m.group(2) or ""
    return Fraction(int(m.group(1) + frac), 10 ** len(frac)), len(frac)


def value_problems(value):
    """Structural problems of a fact value object (empty list when well-formed)."""
    if not isinstance(value, dict):
        return ["value: expected_object"]
    out = []
    allowed = {"original_string", "scale", "exactness", "ratio", "rounding", "resolution_places", "display_places_max"}
    out += [f"value.{k}: unknown_key" for k in sorted(set(value) - allowed)]
    scale, exactness = value.get("scale"), value.get("exactness")
    if scale not in SCALES:
        out.append("value.scale: not_in_vocabulary")
    if exactness not in EXACTNESS:
        out.append("value.exactness: not_in_vocabulary")
        return out
    parsed = parse_decimal(value.get("original_string")) if exactness != "exact_ratio" else None
    if exactness == "exact_ratio":
        r = value.get("ratio")
        if not (isinstance(r, list) and len(r) == 2 and all(_int(x) for x in r) and 0 <= r[0] <= r[1] <= MAX_INT and 1 <= r[1]):
            out.append("value.ratio: bad_ratio")
        elif value.get("original_string") != f"{r[0]}/{r[1]}":
            out.append("value.original_string: must_be_numerator_slash_denominator")
        if set(value) & {"rounding", "resolution_places"}:
            out.append("value: rounding_fields_on_exact_value")
    else:
        if parsed is None:
            out.append("value.original_string: not_a_plain_decimal")
        if "ratio" in value:
            out.append("value.ratio: only_for_exact_ratio")
        if exactness == "exact_decimal" and set(value) & {"rounding", "resolution_places"}:
            out.append("value: rounding_fields_on_exact_value")
        if exactness == "rounded":
            if value.get("rounding") not in ROUNDINGS:
                out.append("value.rounding: not_in_vocabulary")
            rp = value.get("resolution_places")
            if "resolution_places" in value and not (_int(rp) and parsed is not None and rp == parsed[1]):
                # a printed value has the resolution of its printed digits; a finer resolution is a claim about the
                # measurement that the notation cannot carry (give the exact value or the observed counts instead)
                out.append("value.resolution_places: must equal the number of printed decimals")
    if parsed is not None and scale == "proportion" and parsed[0] > 1:
        out.append("value: proportion_above_one")
    if parsed is not None and scale == "percent" and parsed[0] > 100:
        out.append("value: percent_above_hundred")
    dpm = value.get("display_places_max")
    if "display_places_max" in value and not (_int(dpm) and 0 <= dpm <= MAX_PLACES):
        out.append("value.display_places_max: bad_places")
    return out


class Interval:
    """The true values that print as a reported value, with the ends included or not (a tie at an end is decided by the rounding
    rule of the source). Closed ends are conservative; an open end is exact for the rule."""

    def __init__(self, lo, lo_in, hi, hi_in):
        self.lo, self.lo_in, self.hi, self.hi_in = lo, lo_in, hi, hi_in

    def contains(self, x):
        return (self.lo < x or (self.lo == x and self.lo_in)) and (x < self.hi or (x == self.hi and self.hi_in))

    def intersection(self, other):
        """The Interval of the values in both, or None when there is none."""
        if (self.lo, not self.lo_in) > (other.lo, not other.lo_in):
            lo, lo_in = self.lo, self.lo_in
        elif (self.lo, not self.lo_in) < (other.lo, not other.lo_in):
            lo, lo_in = other.lo, other.lo_in
        else:
            lo, lo_in = self.lo, self.lo_in and other.lo_in
        if (self.hi, self.hi_in) < (other.hi, other.hi_in):
            hi, hi_in = self.hi, self.hi_in
        elif (self.hi, self.hi_in) > (other.hi, other.hi_in):
            hi, hi_in = other.hi, other.hi_in
        else:
            hi, hi_in = self.hi, self.hi_in and other.hi_in
        if lo < hi or (lo == hi and lo_in and hi_in):
            return Interval(lo, lo_in, hi, hi_in)
        return None

    def intersects(self, other):
        return self.intersection(other) is not None

    def certainly_less(self, other):
        """Every value of this is smaller than every value of the other: this ends before the other starts, or they touch at an end that
        at least one of them does not contain. (Two closed ends that meet share a value: then neither is certainly smaller.)"""
        return self.hi < other.lo or (self.hi == other.lo and not (self.hi_in and other.lo_in))

    def certainly_at_most(self, other):
        """No value of this is larger than a value of the other (touching ends are allowed)."""
        return self.hi <= other.lo

    def is_point(self):
        return self.lo == self.hi

    @staticmethod
    def hull(intervals):
        """The smallest Interval that holds all of them (an end is included when any interval holding that end value includes it)."""
        lo = min(i.lo for i in intervals)
        hi = max(i.hi for i in intervals)
        return Interval(lo, any(i.lo == lo and i.lo_in for i in intervals), hi, any(i.hi == hi and i.hi_in for i in intervals))


class FactValue:
    """The exact meaning of a well-formed fact value (see value_problems)."""

    def __init__(self, value):
        self.scale, self.exactness = value["scale"], value["exactness"]
        self.rounding = value.get("rounding")
        div = 100 if self.scale == "percent" else 1
        if self.exactness == "exact_ratio":
            n, d = value["ratio"]
            self.exact = Fraction(n, d)
            self.places = None                         # prop-scale places of the resolution; None = exact
        else:
            number, digits = parse_decimal(value["original_string"])
            self.exact = number / div
            self.places = None if self.exactness == "exact_decimal" else digits + (2 if self.scale == "percent" else 0)
        self.display_places_max = value.get("display_places_max")

    @property
    def step(self):
        return None if self.places is None else Fraction(1, 10 ** self.places)

    def interval(self):
        """The Interval of true values that print as this value under its rounding rule (a point for an exact value).
        nearest_even: the ends belong to it only when the reported last digit is even; nearest_away: the lower end belongs,
        the upper does not; nearest_unspecified (the tie rule is not known): both ends, conservatively; truncate: [v, v+step);
        unknown (no rounding rule at all): [v-step, v+step], conservatively."""
        if self.exactness != "rounded":
            return Interval(self.exact, True, self.exact, True)
        v, step = self.exact, self.step
        if self.rounding in ("nearest_even", "nearest_away", "nearest_unspecified"):
            half = step / 2
            n = int(v / step)
            ends = {"nearest_even": n % 2 == 0, "nearest_away": None, "nearest_unspecified": True}[self.rounding]
            if ends is None:
                return Interval(v - half, True, v + half, False)
            return Interval(v - half, ends, v + half, ends)
        if self.rounding == "truncate":
            return Interval(v, True, v + step, False)
        return Interval(v - step, True, v + step, True)

    @property
    def nearest(self):
        return self.exactness == "rounded" and self.rounding in NEAREST


def interval_of(fv):
    return fv.interval()


def number_problems(number):
    """Structural problems of a v2 number slot {decimal|ratio, places, display_unit}."""
    if not isinstance(number, dict):
        return ["number slot must be an object"]
    out = []
    extra = set(number) - {"decimal", "ratio", "places", "display_unit", "percent"}      # percent has its own message below
    if extra:
        out.append("unknown number keys " + ",".join(sorted(extra)))
    if "percent" in number:
        out.append("percent is not accepted in refeval-input/3; use display_unit")
    if number.get("display_unit") not in DISPLAY_UNITS:
        out.append("display_unit must be one of " + ",".join(DISPLAY_UNITS))
    places = number.get("places")
    if not (_int(places) and 0 <= places <= MAX_PLACES):
        out.append(f"places must be an integer from 0 to {MAX_PLACES}")
    forms = [k for k in ("decimal", "ratio") if k in number]
    if len(forms) != 1:
        out.append("number needs exactly one of decimal or ratio")
    elif forms[0] == "decimal":
        if parse_decimal(number["decimal"]) is None:
            out.append("decimal is not a plain decimal string")
    else:
        r = number["ratio"]
        if not (isinstance(r, list) and len(r) == 2 and all(_int(x) for x in r) and 0 <= r[0] <= MAX_INT and 1 <= r[1] <= MAX_INT):
            out.append("ratio needs [numerator, positive denominator] integers")
    return out


def slot_proportion(number):
    """(exact proportion, displayed places in proportion scale) of a VALID number slot. A decimal is a number in the display
    unit; a ratio is always a proportion (60/100 with display_unit percent is shown as 60%)."""
    percent = number["display_unit"] == "percent"
    if "decimal" in number:
        value = parse_decimal(number["decimal"])[0] / (100 if percent else 1)
    else:
        value = Fraction(number["ratio"][0], number["ratio"][1])
    return value, number["places"] + (2 if percent else 0)


def number_text(number):
    """Text of a v2 number slot: the exact value rounded ONCE (ties to even) to `places` in the display unit."""
    bad = number_problems(number)
    if bad:
        raise RenderError("template_slot_invalid", bad[0])
    prop, _ = slot_proportion(number)
    shown = prop * (100 if number["display_unit"] == "percent" else 1)
    text = format_scaled(round_half_even(shown, number["places"]), number["places"])
    return text + ("%" if number["display_unit"] == "percent" else "")


def _shown(prop, number):
    return round_half_even(prop * (100 if number["display_unit"] == "percent" else 1), number["places"])


def conversion_needed(fact_scale, display_unit):
    return "identity" if fact_scale == display_unit else f"{fact_scale}_to_{display_unit}"


def compare_display(fv, number, basis="value", counts=None):
    """Reasons (code, detail) of one displayed number against one fact value. Order of the checks is fixed."""
    prop, pd = slot_proportion(number)
    out = []
    if basis == "observed_counts":
        raw = number.get("ratio")
        if raw is None or raw != [counts[0], counts[1]]:
            out.append(("numeric_value_mismatch", "a ratio slot bound to observed_counts must be exactly [numerator, denominator]"))
            return out
    elif prop != fv.exact:
        return [("numeric_value_mismatch", "the exact displayed value differs from the exact fact value")]
    if basis == "observed_counts":
        pass                                         # the counts are exact: the displayed value is the exact count ratio
    elif fv.exactness == "rounded":
        if pd > fv.places:
            out.append(("numeric_precision_overstated", f"{pd} places in proportion scale against a resolution of {fv.places}"))
        elif pd < fv.places:
            iv = fv.interval()
            if not fv.nearest or _shown(iv.lo, number) != _shown(iv.hi, number) or _shown(iv.lo, number) != _shown(prop, number):
                out.append(("numeric_display_ambiguous", "the reduced display is not the same over the interval of possible values"))
    if fv.display_places_max is not None and number["places"] > fv.display_places_max:      # a cap of the fact, whatever its kind
        out.append(("numeric_precision_overstated", f"more than {fv.display_places_max} display places"))
    shown = _shown(prop, number)
    if prop != 0 and shown == 0:
        out.append(("numeric_boundary_misrepresented", "a non-zero value is displayed as zero"))
    full = 100 * 10 ** number["places"] if number["display_unit"] == "percent" else 10 ** number["places"]
    if prop != 1 and shown == full:
        out.append(("numeric_boundary_misrepresented", "a value below one is displayed as the maximum"))
    return out


def counts_problems(counts, n_eval):
    out = []
    if counts is not None:
        if not (isinstance(counts, dict) and set(counts) == {"numerator", "denominator"}
                and all(_int(v) for v in counts.values()) and 0 <= counts["numerator"] <= counts["denominator"] <= MAX_INT
                and counts["denominator"] >= 1):
            out.append("observed_counts: bad_counts")
    if n_eval is not None and not (_int(n_eval) and 1 <= n_eval <= MAX_INT):
        out.append("n_eval: bad_integer")
    return out


def counts_consistent(fv, counts):
    """Do the observed counts agree with the fact value? The exact count ratio is put through the SOURCE's rounding rule once and
    must give the reported value: an exact value must equal it; a rounded value must contain it in its Interval (nearest_even
    excludes the tie ends of an odd last digit, truncate is [v, v+step), an unknown rounding allows one step either way)."""
    return fv.interval().contains(Fraction(counts["numerator"], counts["denominator"]))


def success_range(iv, n):
    """The whole numbers k, 0 <= k <= n, with k/n in the Interval, as (lowest, highest) or None. The ONE implementation of whole successes
    (A-127): the ends of the Interval are turned into bounds of k with their inclusion (an open end excludes an exact hit), and only then
    clipped to 0..n, so an Interval that reaches below 0 or above 1 (0 %, 100 %) keeps its possible k. Arithmetic, no enumeration."""
    lo, hi = iv.lo * n, iv.hi * n
    k_lo = _ceil(lo) if iv.lo_in else lo.numerator // lo.denominator + 1
    k_hi = hi.numerator // hi.denominator if iv.hi_in else _ceil(hi) - 1
    k_lo, k_hi = max(k_lo, 0), min(k_hi, n)
    return (k_lo, k_hi) if k_lo <= k_hi else None


def successes_in(iv, n):
    """Is there a whole number of successes k, 0 <= k <= n, with k/n in the Interval?"""
    return success_range(iv, n) is not None


def refine_successes(iv, n):
    """The Interval the true share can have when it is k/n for a whole number k (A-93): the hull of the feasible k/n. A point when one k
    only is possible. The Interval itself when none is possible (an inconsistency of the record, reported by fact_consistency)."""
    ks = success_range(iv, n)
    if ks is None:
        return iv
    return Interval(Fraction(ks[0], n), True, Fraction(ks[1], n), True)


def successes_possible(fv, n):
    """Is there a whole number of successes out of n items that prints as this value?"""
    return successes_in(fv.interval(), n)


RATIO_SEARCH_LIMIT = 200000


def _simplest(lo, lo_in, hi, hi_in):
    """The fraction of smallest denominator in the Interval (0 <= lo; `hi` None is no upper end; the Interval is not empty): the integer
    when one is inside, else the continued-fraction step x = n + 1/y with y in the inverted Interval. The depth is that of the continued
    fraction of the ends (logarithmic in their size), no search over denominators."""
    n = lo.numerator // lo.denominator
    if lo_in and lo == n:
        return Fraction(n)
    c = n + 1
    if hi is None or c < hi or (c == hi and hi_in):
        return Fraction(c)
    y_lo, y_hi = 1 / (hi - n), (None if lo == n else 1 / (lo - n))
    return n + 1 / _simplest(y_lo, hi_in, y_hi, lo_in)


def _clip_unit(iv):
    """The part of the Interval inside 0..1 (ends included there), or None."""
    return iv.intersection(Interval(Fraction(0), True, Fraction(1), True))


def min_denominator(iv):
    """The smallest q >= 1 with a whole p, 0 <= p <= q, and p/q in the Interval (ends with their inclusion); None when there is none.
    Exact for any size of the numbers (A-131): a single point is decided by its reduced denominator, never by a search."""
    iv = _clip_unit(iv)
    return None if iv is None else _simplest(iv.lo, iv.lo_in, iv.hi, iv.hi_in).denominator


def ratio_possible(iv, max_den, centre=None):
    """A-125, A-131: is there p/q with 1 <= q <= max_den and 0 <= p <= q in the Interval? Always decided (min_denominator); `centre` is
    kept for the old call signature and is not needed."""
    q = min_denominator(iv)
    return q is not None and q <= max_den


def ratio_values(iv, max_den, cap=2):
    """The distinct values p/q (1 <= q <= max_den, 0 <= p <= q) in the Interval, sorted, when there are at most `cap` of them; else None.
    The smallest-denominator value is found exactly (min_denominator); its neighbours in the Farey sequence of order max_den follow by
    modular arithmetic, so no denominator is searched. An empty list: no such value."""
    clipped = _clip_unit(iv)
    if clipped is None:
        return []
    v = _simplest(clipped.lo, clipped.lo_in, clipped.hi, clipped.hi_in)
    if v.denominator > max_den:
        return []
    found = [v]
    for side in (-1, 1):
        cur = v
        while len(found) <= cap:
            nxt = _farey_neighbour(cur, max_den, side)
            if nxt is None or not (clipped.contains(nxt)):
                break
            found.append(nxt)
            cur = nxt
    found.sort()
    return found if len(found) <= cap else None


def _farey_neighbour(v, n, side):
    """The next (side 1) or previous (side -1) fraction after v in the Farey sequence of order n (all p/q in [0, 1], q <= n), or None."""
    a, b = v.numerator, v.denominator
    if side == 1 and v == 1 or side == -1 and v == 0:
        return None
    if b == 1:
        d = n
    else:
        d0 = (-pow(a, -1, b)) % b if side == 1 else pow(a, -1, b) % b
        if d0 == 0:
            d0 = b
        d = d0 + b * ((n - d0) // b) if n >= d0 else None
        if d is None:
            return None
    c = (1 + a * d) // b if side == 1 else (a * d - 1) // b
    return Fraction(c, d)


def _ceil(x):
    return -((-x.numerator) // x.denominator)
