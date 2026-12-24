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
        detail="refeval-input/1 can be viewed and migrated, not submitted; build a refeval-input/3 input")]
    reasons.sort(key=lambda r: (r["code"], r["subject"] or "", r["detail"]))
    return dict(result_schema=vocab.SCHEMA_RESULT, evaluator_version=vocab.EVALUATOR_VERSION, input_digest=old["input_digest"],
                submission="blocked", reasons=reasons, reason_codes=sorted({r["code"] for r in reasons}),
                legacy_view=old, approvals={}, signatures={}, requirements=[], claims={}, history_to_record=[],
                not_evaluated=["everything: a refeval-input/1 input is not evaluated for submission"])


RESERVED_FLAT_KEYS = ("metric", "dataset", "split", "value", "entity", "scale", "unit", "setting", "population_id", "time_id")


def migrate_v1_to_v2(frozen, supplied=None):
    """A draft refeval-input/3 from a refeval-input/1 input, and the list of what the migration could not know.

    Nothing is inferred. Facts, display units, bindings, free-text classes, document spans, the trusted register and the trusted
    minimum rules version come from `supplied` or stay a named gap. Approvals, signatures, impact judgements and revocations of
    the old form are NOT carried over (an old approval never becomes a new one): they are counted in `dropped`. The result is a
    draft for a person to complete and approve again; it is not evaluated here and is never ready on its own. Pure."""
    import copy
    supplied = supplied or {}
    if not (isinstance(frozen, dict) and frozen.get("schema") == vocab.SCHEMA_INPUT_V1):
        return dict(migrated=None, migration_gaps=[dict(item="input", need="a refeval-input/1 input")], dropped={})
    out, gaps = copy.deepcopy(frozen), []
    elements = {e["id"]: e for e in out.get("elements", []) if isinstance(e, dict) and "id" in e}

    def gap(item, need):
        gaps.append(dict(item=item, need=need))
    out["schema"] = vocab.SCHEMA_INPUT
    rules = out.get("rules", {})
    trusted = supplied.get("trusted_min_rules_version")
    if trusted is None:
        gap("rules.trusted_min_rules_version", "the trusted minimum rules version comes from outside the input")
    out["rules"] = dict(rules, rules_version="ref-rules-2", trusted_min_rules_version=trusted or "ref-rules-2")
    for eid, e in sorted(elements.items()):
        if e.get("kind") not in ("E", "S"):
            continue
        content = e.get("content", {})
        given = supplied.get("facts", {}).get(eid)
        flat = sorted(set(content) & set(RESERVED_FLAT_KEYS))
        if given is not None:
            e["content"] = dict({k: v for k, v in content.items() if k not in RESERVED_FLAT_KEYS}, facts=copy.deepcopy(given))
        elif flat:
            gap(f"elements.{eid}.content", f"structured facts for the flat keys {','.join(flat) or '(none)'}; a value is never read from them")
            e["content"] = {k: v for k, v in content.items() if k not in RESERVED_FLAT_KEYS}
        e["content_digest"] = None                              # recomputed when the draft is completed
    for claim in out.get("claims", []):
        cid = claim.get("claim_id")
        r = claim.get("rendering")
        if isinstance(r, dict) and isinstance(r.get("slots"), dict) and isinstance(r["slots"].get("value"), dict):
            unit = supplied.get("display_units", {}).get(cid)
            value = {k: v for k, v in r["slots"]["value"].items() if k != "percent"}
            if unit is None:
                gap(f"claims.{cid}.rendering.slots.value", "display_unit (percent or proportion): the old percent flag is not read")
            else:
                value["display_unit"] = unit
            r["slots"]["value"] = value
        if cid in supplied.get("bindings", {}):
            claim["numeric_bindings"] = copy.deepcopy(supplied["bindings"][cid])
        elif isinstance(r, dict) and r.get("template_id") == "value_statement":
            gap(f"claims.{cid}.numeric_bindings", "the fact each displayed number comes from")
        if r is None and cid in supplied.get("free_text_classes", {}):
            claim["free_text_class"] = supplied["free_text_classes"][cid]
        elif r is None:
            gap(f"claims.{cid}.free_text_class", "a person's classification of the free text")
    doc_id = out.get("document", {}).get("element_id")
    if doc_id in elements:
        if doc_id in supplied.get("claim_spans", {}):
            elements[doc_id]["content"] = dict(elements[doc_id].get("content", {}), claim_spans=copy.deepcopy(supplied["claim_spans"][doc_id]))
            elements[doc_id]["content_digest"] = None
        else:
            gap(f"elements.{doc_id}.content.claim_spans", "where each claim sentence stands in the final text")
    if "trusted_evidence_register" in supplied:
        out["trusted_evidence_register"] = copy.deepcopy(supplied["trusted_evidence_register"])
    else:
        out["trusted_evidence_register"] = []
        gap("trusted_evidence_register", "the trusted register comes from outside the input")
    out["evidence_resolutions"] = copy.deepcopy(supplied.get("evidence_resolutions", []))
    dropped = {k: len(out.get(k, [])) for k in ("approvals", "signatures", "impact_judgements", "revocation_history")}
    out["approvals"], out["signatures"], out["impact_judgements"], out["revocation_history"] = [], [], [], []
    return dict(migrated=out, migration_gaps=gaps, dropped=dropped)


# The shape of the earlier /2 inputs depends on the commit that built them: they all say refeval-input/2 and mean different things
# (the register rows, the identity digest, cited_primary and the check record changed between them). Nothing in the input says which; the
# caller has to name the origin, and a /2 input of an unknown or unhandled origin is not guessed at.
SHAPE_OF_ORIGIN = {"c8bd0da": "current", "5a23fb0": "older", "110b371": "older"}


def migrate_v2_to_v3(frozen, supplied=None):
    """A draft refeval-input/3 from a refeval-input/2 input, and what could not be done. Nothing is inferred.

    * `supplied["origin_commit"]` names the commit that built the input. Without it: no migration (the gap says so).
    * an input of an unknown origin: no migration.
    * origin c8bd0da (the same shape as /3): the input is copied with the new schema name. Approvals, signatures, impact judgements and
      revocations are NOT carried over: an approval binds rules:<case>, whose digest contains the numeric rules version, and was given
      under other rules; it is never reused as an approval under the new ones (`dropped` counts them).
    * an older origin (5a23fb0, 110b371): the shape differs (register rows, identity digest, cited_primary with version and digest, check
      records with checked_at). Those parts cannot be derived: they are named gaps, the register comes from `supplied` or stays empty.
    Pure; the result is a draft for a person to complete and approve again."""
    import copy
    supplied = supplied or {}
    if not (isinstance(frozen, dict) and frozen.get("schema") in vocab.SCHEMA_INPUT_SUPERSEDED):
        return dict(migrated=None, migration_gaps=[dict(item="input", need="a refeval-input/2 input")], dropped={})
    origin = supplied.get("origin_commit")
    if origin is None:
        return dict(migrated=None, migration_gaps=[dict(item="origin_commit", need="the commit that built this refeval-input/2 input: its shape is not "
                                                                                       "recorded in it and is not guessed")], dropped={})
    if origin not in SHAPE_OF_ORIGIN:
        return dict(migrated=None, migration_gaps=[dict(item="origin_commit", need=f"{str(origin)[:40]!r} is not an origin this migration handles")], dropped={})
    out, gaps = copy.deepcopy(frozen), []
    out["schema"] = vocab.SCHEMA_INPUT
    if SHAPE_OF_ORIGIN[origin] == "older":
        gaps.append(dict(item="trusted_evidence_register", need="rows with identity_digest, value_digest and core in the current definition"))
        gaps.append(dict(item="source.cited_primary", need="references with version and fact_digest"))
        gaps.append(dict(item="check records", need="checked_at"))
        out["trusted_evidence_register"] = copy.deepcopy(supplied.get("trusted_evidence_register", []))
        if "trusted_evidence_register" in supplied:
            gaps.pop(0)
    dropped = {k: len(out.get(k, [])) for k in ("approvals", "signatures", "impact_judgements", "revocation_history")}
    out["approvals"], out["signatures"], out["impact_judgements"], out["revocation_history"] = [], [], [], []
    return dict(migrated=out, migration_gaps=gaps, dropped=dropped)
