"""Outer frame of a scientific claim: seven attributes, applicability, and the three kinds of holes.

Not here (P1b): the content rules R1..R14. A claim that needs a rule is refused as unsupported, never accepted.
"""
from . import vocab
from .render import RenderError, render


def reason(code, subject, detail):
    return dict(code=code, subject=subject, detail=detail)


SCIENTIFIC_TYPES = frozenset(vocab.CLAIM_TYPES) - {"procedural_report"}


def claim_text(claim, elements):
    """The sentence a claim contributes to the document: the independent rendering, or (free text) the text of its C element.
    None when it cannot be determined (an unusable rendering)."""
    rendering = claim.get("rendering")
    if rendering is None:
        element = elements.get(claim["element_id"])
        text = None if element is None else element["content"].get("text")
        return text if isinstance(text, str) else None
    try:
        return render(rendering["template_id"], rendering["slots"])
    except RenderError:
        return None


def applicable(name, claim_types):
    return any(t in vocab.APPLIES_TO[name] for t in claim_types)


def evaluate_claim(claim, elements):
    """(reasons, judgments_needed). `elements` maps id -> element. Pure."""
    cid = claim["claim_id"]
    out, judgments = [], set()
    element = elements.get(claim["element_id"])
    if element is None or element["kind"] != "C":
        out.append(reason("structural_conflict", cid, "claim element is missing or not of kind C"))
    for ref in claim["cites"]:
        if ref not in elements:
            out.append(reason("structural_conflict", cid, f"cited element {ref} does not exist"))
    types = list(dict.fromkeys(claim["claim_types"]))
    unknown_types = [t for t in types if t not in vocab.CLAIM_TYPES]
    for t in unknown_types:
        out.append(reason("unsupported_claim_type", cid, str(t)[:64]))
    types = [t for t in types if t in vocab.CLAIM_TYPES]

    needed = set(claim["rules_required"])
    for t in types:
        needed.update(vocab.RULES_NEEDED[t])
    for rule in sorted(needed):
        if rule not in vocab.RULE_IDS:
            out.append(reason("unknown_rule", cid, rule[:32] or "empty"))
        elif rule not in vocab.IMPLEMENTED_RULES:
            out.append(reason("unsupported_rule_required", cid, rule))

    if types:
        attrs = claim["attributes"]
        mode = attrs["inference_mode"]
        mode_value = mode.get("value") if mode["declaration"] == "declared" else None
        for name in vocab.ATTRIBUTES:
            attr = attrs[name]
            base = applicable(name, types)
            if name == "multiplicity" and base:
                if mode_value is None:
                    continue          # applicability not decidable until inference_mode is declared (its own hole is reported)
                base = mode_value == "hypothesis_test"
            state = attr["declaration"]
            if base:
                if state == "not_applicable":
                    out.append(reason("structural_conflict", cid, f"{name} is declared not_applicable but applies"))
                elif state == "unknown":
                    out.append(reason("missing_information", cid, name))
                else:
                    if attr.get("value") not in vocab.ATTRIBUTE_VALUES[name]:
                        out.append(reason("structural_conflict", cid, f"{name} has no value in its closed vocabulary"))
                    elif attr.get("needs_judgment") is True:
                        judgments.add(name)
            elif state == "declared":
                out.append(reason("structural_conflict", cid, f"{name} is declared but does not apply"))
        basis = attrs["evidence_basis"]
        if "literature_report" in types and basis["declaration"] == "declared" and basis.get("value") == "own_experiment":
            out.append(reason("structural_conflict", cid, "a literature report cannot rest on own experiment only"))

    rendering = claim.get("rendering")
    free_class = claim.get("free_text_class")
    if rendering is None:
        judgments.add("rendering")                         # free text: a person has to judge it
        if any(t in SCIENTIFIC_TYPES or t not in vocab.CLAIM_TYPES for t in types) or not types:
            out.append(reason("unsupported_free_text", cid, "a scientific claim has no free text: it needs a template"))
        elif free_class in vocab.FREE_TEXT_CLASSES:
            judgments.add("free_text_class")               # the class of a procedural sentence is a person's judgement as well
        else:
            out.append(reason("unsupported_free_text", cid, "a procedural free text needs a free_text_class"))
    else:
        if free_class is not None:
            out.append(reason("claim_template_mismatch", cid, "a free-text class belongs to a claim without a rendering"))
        allowed = {"value_statement": lambda ts: bool({"descriptive_estimate", "literature_report"} & set(ts)),
                   "plan_statement": lambda ts: bool(ts) and set(ts) == {"procedural_report"}}.get(rendering["template_id"])
        if allowed is not None and not allowed(types):
            out.append(reason("claim_template_mismatch", cid, f"template {rendering['template_id']} does not fit claim types "
                                                              f"{','.join(types) or 'none'}"))
        try:
            text = render(rendering["template_id"], rendering["slots"])
        except RenderError as exc:
            out.append(reason(exc.code, cid, exc.detail))
        else:
            if text != rendering["text"] or (element is not None and element["content"].get("text") != text):
                out.append(reason("render_mismatch", cid, "declared text differs from the independent rendering"))
    return out, judgments          # judgments: what a person must judge; evaluate.py checks them against approvals
