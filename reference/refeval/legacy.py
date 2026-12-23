"""Inputs of schema refeval-input/1 (P1a): viewable and migratable, never submittable.

`view` is the frozen P1a evaluator (refeval.p1a, commit ba88e28) and returns its result unchanged. `evaluate_v1` is what the
public entry point returns for such an input: the P1a view plus the block reason legacy_input_not_submittable. There is no
fallback: a v1 input can neither be ready nor stand in for a v2 input (SPEC section 12).
"""
from . import vocab
from .p1a import evaluate as _p1a


def view(frozen):
    """The P1a result (refeval-result/1) of a v1 input. Pure."""
    return _p1a.evaluate(frozen)


def evaluate_v1(frozen):
    old = view(frozen)
    reasons = [dict(r) for r in old["reasons"]] + [dict(
        code="legacy_input_not_submittable", subject=None, severity=vocab.BLOCK,
        detail="refeval-input/1 can be viewed and migrated, not submitted; build a refeval-input/2 input")]
    reasons.sort(key=lambda r: (r["code"], r["subject"] or "", r["detail"]))
    return dict(result_schema=vocab.SCHEMA_RESULT, evaluator_version=vocab.EVALUATOR_VERSION, input_digest=old["input_digest"],
                submission="blocked", reasons=reasons, reason_codes=sorted({r["code"] for r in reasons}),
                legacy_view=old, approvals={}, signatures={}, requirements=[], claims={}, history_to_record=[],
                not_evaluated=["everything: a refeval-input/1 input is not evaluated for submission"])
