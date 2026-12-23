"""Closed templates and the independent re-rendering. Numbers are exact (Fraction) and rounded half-to-even.

No float is created at any point: decimal strings and integer ratios are the only number forms.
"""
import re
from fractions import Fraction

from . import vocab

_DECIMAL = re.compile(r"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?")
_ENTITY = re.compile(r"[a-z][a-z0-9_-]{0,31}")
_DATASET = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
MAX_PLACES = 6


class RenderError(Exception):
    def __init__(self, code, detail):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail = code, detail


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def to_fraction(number):
    """The exact value of a number slot ({'decimal': '74.84'} or {'ratio': [n, d]}), times 100 when percent."""
    forms = [k for k in ("decimal", "ratio") if k in number]
    if len(forms) != 1:
        raise RenderError("template_slot_invalid", "number needs exactly one of decimal or ratio")
    if forms[0] == "decimal":
        m = _DECIMAL.fullmatch(number["decimal"]) if isinstance(number["decimal"], str) else None
        if not m:
            raise RenderError("template_slot_invalid", "decimal is not a plain decimal string")
        sign, whole, frac = m.group(1), m.group(2), m.group(3) or ""
        value = Fraction(int(whole + frac), 10 ** len(frac))
        value = -value if sign else value
    else:
        pair = number["ratio"]
        if not (isinstance(pair, list) and len(pair) == 2 and all(_is_int(x) for x in pair) and pair[1] > 0):
            raise RenderError("template_slot_invalid", "ratio needs [numerator, positive denominator] integers")
        value = Fraction(pair[0], pair[1])
    return value * 100 if number.get("percent") is True else value


def round_half_even(value, places):
    """The integer round(value * 10**places) with ties to the even integer, by integer arithmetic only."""
    scaled = value * (10 ** places)
    quotient, remainder = divmod(scaled.numerator, scaled.denominator)      # floor division, remainder >= 0
    twice = 2 * remainder
    if twice > scaled.denominator or (twice == scaled.denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


def format_scaled(scaled, places):
    digits = str(abs(scaled)).rjust(places + 1, "0")
    text = digits if places == 0 else digits[:-places] + "." + digits[-places:]
    return ("-" if scaled < 0 else "") + text


def number_text(number):
    if not isinstance(number, dict):
        raise RenderError("template_slot_invalid", "number slot must be an object")
    extra = set(number) - {"decimal", "ratio", "places", "percent"}
    if extra:
        raise RenderError("template_slot_invalid", "unknown number keys " + ",".join(sorted(extra)))
    places = number.get("places")
    if not (_is_int(places) and 0 <= places <= MAX_PLACES):
        raise RenderError("template_slot_invalid", f"places must be an integer from 0 to {MAX_PLACES}")
    if "percent" in number and not isinstance(number["percent"], bool):
        raise RenderError("template_slot_invalid", "percent must be a boolean")
    text = format_scaled(round_half_even(to_fraction(number), places), places)
    return text + ("%" if number.get("percent") is True else "")


def _slot_text(name, spec, value):
    kind = spec[0]
    if kind == "number":
        return number_text(value)
    if not isinstance(value, str):
        raise RenderError("template_slot_invalid", f"{name} must be a string")
    if kind == "choice" and value in spec[1]:
        return value
    if kind == "entity" and _ENTITY.fullmatch(value):
        return value
    if kind == "dataset" and _DATASET.fullmatch(value):
        return value
    raise RenderError("template_slot_invalid", f"{name} is outside its closed vocabulary")


def render(template_id, slots):
    """Text of the template for the slots, or RenderError. Incomplete or unknown templates are never rendered."""
    template = vocab.TEMPLATES.get(template_id)
    if template is None:
        raise RenderError("unsupported_template", str(template_id)[:64])
    if not template["complete"]:
        raise RenderError("template_incomplete", template_id)
    if not isinstance(slots, dict) or set(slots) != set(template["slots"]):
        raise RenderError("template_slot_invalid", "slots must be exactly " + ",".join(sorted(template["slots"])))
    values = {name: _slot_text(name, spec, slots[name]) for name, spec in template["slots"].items()}
    return template["pattern"].format(**values)
