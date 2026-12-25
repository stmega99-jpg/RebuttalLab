"""Closed templates and the independent re-rendering (P1b-1). Numbers are exact (Fraction) and rounded half-to-even, once, from
the exact value (numeric.py). The value statement is assembled from a closed phrase table: the sentence says which variant,
aggregation, selection, source role and conditions the number belongs to; it states nothing about strength or causes.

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


VARIANT_PHRASE = {"standard": "", "balanced": "balanced ", "binary": "binary ", "micro": "micro-averaged ", "macro": "macro-averaged ",
                  "weighted": "weighted-averaged ", "per_class": "per-class "}
# A-119: the evaluator checks only the REGISTERED runs (it cannot know that every run was registered), so the sentence of an own experiment
# says "registered runs in the specified group"; a source's aggregate or selection is what the source reports (its runs are not
# registered here). The keys are the closed vocabularies; the phrase depends on whether the number is from an own experiment.
SELECTION_PHRASE = {"none": "", "only_result": " (the only registered run)", "best_of_runs": " (best of {k} registered runs in the specified group)",
                    "preselected_run": " (a run that the authors state was selected before the evaluation)", "group_statistic": ""}
AGGREGATION_PHRASE = {"single": "", "mean": " (mean over {k} registered runs in the specified group)",
                      "median": " (median over {k} registered runs in the specified group)",
                      "max": " (maximum over {k} registered runs in the specified group)",
                      "min": " (minimum over {k} registered runs in the specified group)"}
REPORTED_SELECTION_PHRASE = {"none": "", "only_result": " (the only run reported by the source)",
                             "best_of_runs": " (best of {k} runs reported by the source)",
                             "preselected_run": " (a run that the source states was selected before the evaluation)", "group_statistic": ""}
REPORTED_AGGREGATION_PHRASE = {"single": "", "mean": " (mean over {k} runs reported by the source)",
                               "median": " (median over {k} runs reported by the source)",
                               "max": " (maximum over {k} runs reported by the source)",
                               "min": " (minimum over {k} runs reported by the source)"}


def runs_phrase(aggregation, selection, k, role):
    """The phrase for the aggregate and the selection: registered runs for an own experiment, the source's runs otherwise."""
    own = role == "own_experiment"
    agg = (AGGREGATION_PHRASE if own else REPORTED_AGGREGATION_PHRASE)[aggregation]
    sel = (SELECTION_PHRASE if own else REPORTED_SELECTION_PHRASE)[selection]
    return (agg + sel).format(k=k)


ROLE_PHRASE = {"own_experiment": "", "original_report": " as reported in the original study",
               "secondary_report": " as cited from a secondary source", "author_summary": " as summarized by the authors of a source",
               "figure_reading": " as read from a figure of a source", "recomputed": " as recomputed from the original report"}
QUALIFIER_ORDER = (("dataset_version", "dataset version"), ("setting", "setting"), ("population_id", "population"),
                   ("time_id", "time"))
VALUE_REQUIRED = ("metric", "entity", "value", "dataset", "split")
VALUE_OPTIONAL = ("metric_variant", "class_name", "positive_class", "aggregation", "k", "selection", "source_role", "qualifiers")


def _opt_id(name, v):
    if not (isinstance(v, str) and _DATASET.fullmatch(v)):
        raise RenderError("template_slot_invalid", f"{name} must be an identifier")
    return v


def _value_statement(slots):
    from . import numeric
    extra = set(slots) - set(VALUE_REQUIRED) - set(VALUE_OPTIONAL)
    missing = set(VALUE_REQUIRED) - set(slots)
    if extra or missing:
        raise RenderError("template_slot_invalid", "slots must be " + ",".join(VALUE_REQUIRED) + " and only the optional "
                          + ",".join(VALUE_OPTIONAL))
    metric = _slot_text("metric", ("choice", vocab.METRICS), slots["metric"])
    entity = _slot_text("entity", ("entity",), slots["entity"])
    dataset = _slot_text("dataset", ("dataset",), slots["dataset"])
    split = _slot_text("split", ("choice", vocab.SPLITS), slots["split"])
    value = numeric.number_text(slots["value"])
    variant = slots.get("metric_variant", "standard")
    aggregation, selection = slots.get("aggregation", "single"), slots.get("selection", "none")
    role = slots.get("source_role", "own_experiment")
    for name, v, table in (("metric_variant", variant, VARIANT_PHRASE), ("aggregation", aggregation, AGGREGATION_PHRASE),
                           ("selection", selection, SELECTION_PHRASE), ("source_role", role, ROLE_PHRASE)):
        if not (isinstance(v, str) and v in table):
            raise RenderError("template_slot_invalid", f"{name} is outside its closed vocabulary")
    k = slots.get("k")
    if k is not None and not (_is_int(k) and 1 <= k <= 1000):
        raise RenderError("template_slot_invalid", "k must be an integer from 1 to 1000")
    cls, positive = slots.get("class_name"), slots.get("positive_class")
    if (variant == "per_class") != (cls is not None):
        raise RenderError("template_slot_invalid", "class_name goes with the per_class variant only")
    if (variant == "binary") != (positive is not None):
        raise RenderError("template_slot_invalid", "positive_class goes with the binary variant only")
    needs_k = aggregation != "single" or selection == "best_of_runs"
    if needs_k != (k is not None):
        raise RenderError("template_slot_invalid", "k is required for an aggregate or best_of_runs, and for nothing else")
    if k is not None and k < 2:
        raise RenderError("template_slot_invalid", "k is at least 2: one run is not a selection or an aggregate")
    if (aggregation != "single") != (selection == "group_statistic"):
        raise RenderError("template_slot_invalid", "an aggregate needs selection group_statistic, and only an aggregate")
    quals = slots.get("qualifiers", {})
    if not isinstance(quals, dict) or set(quals) - {key for key, _ in QUALIFIER_ORDER}:
        raise RenderError("template_slot_invalid", "qualifiers must be an object with dataset_version, setting, population_id, time_id")
    qtext = ", ".join(f"{label}: {_opt_id(key, quals[key])}" for key, label in QUALIFIER_ORDER if key in quals)
    text = (f"The {VARIANT_PHRASE[variant]}{metric}{'' if cls is None else ' for class ' + _opt_id('class_name', cls)}"
            f"{'' if positive is None else ' for positive class ' + _opt_id('positive_class', positive)} "
            f"of {entity} was {value} on the {dataset} {split} split")
    text += f" ({qtext})" if qtext else ""
    text += runs_phrase(aggregation, selection, k, role)
    return text + ROLE_PHRASE[role] + "."


def _slot_text(name, spec, value):
    kind = spec[0]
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
    if not isinstance(slots, dict):
        raise RenderError("template_slot_invalid", "slots must be an object")
    if template_id == "value_statement":
        return _value_statement(slots)
    if set(slots) != set(template["slots"]):
        raise RenderError("template_slot_invalid", "slots must be exactly " + ",".join(sorted(template["slots"])))
    values = {name: _slot_text(name, spec, slots[name]) for name, spec in template["slots"].items()}
    return template["pattern"].format(**values)
