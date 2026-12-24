"""Closed, strict schema of the frozen input. Unknown keys, floats, wrong types and pre-judged flags are problems."""
import re

from . import facts as facts_module
from . import vocab

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
HEX = re.compile(r"[0-9a-f]{64}")
_ID = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
# bound ids: an element id, or a pseudo id that binds something that is not an element: claim:<claim>, inventory:<document>,
# policy:<document>, joint:<joint condition>, edge:<from>><to> (one dependency edge). Which pseudo ids an approval may carry is
# decided per approval kind and subject (approval.pseudo_allowed).
BOUND_ID = re.compile(rf"(?:(?:claim|inventory|policy|joint|authors|numeric|evidence_set|rules):)?{_ID}|edge:{_ID}>{_ID}")
MAX_STR = 4000


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _json(v, path, out, depth=0):
    if depth > 16:
        out.append(f"{path}: too_deep")
    elif v is None or isinstance(v, (str, bool)) or _int(v):
        return
    elif isinstance(v, float):
        out.append(f"{path}: float_not_allowed")
    elif isinstance(v, list):
        for i, x in enumerate(v):
            _json(x, f"{path}[{i}]", out, depth + 1)
    elif isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                out.append(f"{path}: non_string_key")
            else:
                if k in vocab.FORBIDDEN_FLAGS:        # a machine key that names a judgement; free text VALUES are not keys
                    out.append(f"{path}.{k}: precomputed_flag_not_trusted")
                _json(x, f"{path}.{k}", out, depth + 1)
    else:
        out.append(f"{path}: type_not_allowed")


def obj(req, opt=None):
    return ("obj", req, opt or {})


ID_N, STR_N, BOOL_N, HEX_N, JSON_N, BID_N = ("id",), ("str",), ("bool",), ("hex",), ("json",), ("bid",)
def INT(minimum=0): return ("int", minimum)
def ENUM(*values): return ("enum", tuple(values))
def LIST(node, minimum=0): return ("list", node, minimum)
def NULLABLE(node): return ("null", node)

DEP = obj(dict(id=ID_N, version=INT(1), digest=HEX_N))
BOUND = obj(dict(id=BID_N, version=INT(1), digest=HEX_N))
ELEMENT = obj(
    dict(id=ID_N, kind=ENUM(*vocab.KINDS), version=INT(1), content=("jobj",), content_digest=HEX_N, depends_on=LIST(DEP)),
    dict(requires_approval=BOOL_N, draft_digest=NULLABLE(HEX_N),
         lineage=LIST(obj(dict(version=INT(1), digest=HEX_N), dict(facts=LIST(obj(dict(fact_id=ID_N, fact_digest=HEX_N))))))))
ATTRIBUTE = obj(dict(declaration=ENUM(*vocab.ATTRIBUTE_STATES)), dict(value=STR_N, basis=STR_N, needs_judgment=BOOL_N))
CLAIM = obj(
    dict(claim_id=ID_N, element_id=ID_N, claim_types=LIST(STR_N, 1), rules_required=LIST(STR_N), cites=LIST(ID_N),
         attributes=obj({name: ATTRIBUTE for name in vocab.ATTRIBUTES})),
    dict(rendering=NULLABLE(obj(dict(template_id=STR_N, slots=("jobj",), text=STR_N))),
         numeric_bindings=LIST(obj(dict(slot=STR_N, source=obj(dict(element_id=ID_N, fact_id=ID_N, version=INT(1), fact_digest=HEX_N)),
                                        scale_conversion=STR_N, basis=STR_N))),
         free_text_class=STR_N))
JOINT = obj(dict(id=ID_N, members=LIST(ID_N, 1), rule=STR_N, params=("jobj",), requires_approval=BOOL_N,
                 min_changed_members=INT(1)))
TARGET = obj(dict(venue=ID_N, submission_version=ID_N))
APPROVAL = obj(
    dict(approval_id=ID_N, case_id=ID_N, target=TARGET, kind=ENUM(*vocab.APPROVAL_KINDS), subject=ID_N,
         level=ENUM(*vocab.LEVEL_RANK), approver=ID_N, granted_at=INT(0), rules_version=STR_N, spec_version=INT(1),
         bound=LIST(BOUND), signature_id=NULLABLE(ID_N)),
    dict(expires_at=NULLABLE(INT(0)), judgment_for=LIST(STR_N)))
SIGNATURE = obj(dict(signature_id=ID_N, signer=ID_N, signed_digest=HEX_N, spec_version=INT(1),
                     verification=ENUM(*vocab.VERIFICATIONS)), dict(verifier_ref=STR_N))
JUDGEMENT = obj(dict(judgement_id=ID_N, approval_id=ID_N, element_id=BID_N, from_digest=NULLABLE(HEX_N),
                     to_digest=NULLABLE(HEX_N), outcome=ENUM(*vocab.OUTCOMES), judged_by=ID_N,
                     level=ENUM(*vocab.LEVEL_RANK), at=INT(0)))
REVOCATION = obj(dict(record_id=ID_N, approval_id=ID_N, kind=ENUM(*vocab.REVOCATION_KINDS), by=ID_N, at=INT(0)))
WARNING = obj(dict(warning_id=ID_N, severity=ENUM(*vocab.WARNING_SEVERITIES), raised_at=INT(0),
                   resolved_at=NULLABLE(INT(0)), resolved_by=NULLABLE(ID_N)), dict(element_id=ID_N))
FACT_REF = obj(dict(element_id=ID_N, fact_id=ID_N, version=INT(1), fact_digest=HEX_N))
CORE = obj(dict(entity=STR_N, metric=STR_N, dataset=STR_N, split=STR_N))
REGISTER_ENTRY = obj(dict(element_id=ID_N, fact_id=ID_N, version=INT(1), fact_digest=HEX_N, identity_digest=HEX_N, value_digest=HEX_N, core=CORE))
RESOLUTION = obj(dict(resolution_id=ID_N, kind=ENUM(*vocab.RESOLUTION_KINDS), reason=ENUM(*vocab.RESOLUTION_REASONS), target=FACT_REF,
                      corrected_to=NULLABLE(FACT_REF), recorded_by=ID_N, at=INT(0)))
INVENTORY = obj(dict(name=STR_N, element_id=ID_N, digest=HEX_N))
INPUT = obj(
    dict(schema=STR_N, case_id=ID_N, target=TARGET, authors=LIST(ID_N, 1), mode=ENUM(*vocab.MODES), evaluation_time=INT(0),
         rules=obj(dict(rules_version=STR_N, min_spec_version=INT(1), trusted_min_spec_version=INT(1),
                        trusted_min_rules_version=STR_N)), elements=LIST(ELEMENT),
         document=obj(dict(element_id=ID_N, includes=LIST(ID_N))), claims=LIST(CLAIM), approvals=LIST(APPROVAL),
         signatures=LIST(SIGNATURE), artifact_inventory=LIST(INVENTORY), trusted_evidence_register=LIST(REGISTER_ENTRY)),
    dict(joint_conditions=LIST(JOINT), impact_judgements=LIST(JUDGEMENT), revocation_history=LIST(REVOCATION),
         warnings=LIST(WARNING), evidence_resolutions=LIST(RESOLUTION)))


def _check(node, v, path, out):
    kind = node[0]
    if kind == "null":
        if v is not None:
            _check(node[1], v, path, out)
    elif kind == "obj":
        if not isinstance(v, dict):
            out.append(f"{path}: expected_object")
            return
        _, req, opt = node
        for key in v:
            if not isinstance(key, str):
                out.append(f"{path}: non_string_key")
            elif key in vocab.FORBIDDEN_FLAGS:
                out.append(f"{path}.{key}: precomputed_flag_not_trusted")
            elif key not in req and key not in opt:
                out.append(f"{path}.{key}: unknown_key")
        for key, sub in req.items():
            if key not in v:
                out.append(f"{path}.{key}: missing_key")
            else:
                _check(sub, v[key], f"{path}.{key}", out)
        for key, sub in opt.items():
            if key in v:
                _check(sub, v[key], f"{path}.{key}", out)
    elif kind == "list":
        if not isinstance(v, list):
            out.append(f"{path}: expected_list")
            return
        if len(v) < node[2]:
            out.append(f"{path}: too_short")
        for i, x in enumerate(v):
            _check(node[1], x, f"{path}[{i}]", out)
    elif kind == "id":
        if not (isinstance(v, str) and ID.fullmatch(v)):
            out.append(f"{path}: bad_id")
    elif kind == "bid":
        if not (isinstance(v, str) and BOUND_ID.fullmatch(v)):
            out.append(f"{path}: bad_id")
    elif kind == "str":
        if not (isinstance(v, str) and 0 < len(v) <= MAX_STR):
            out.append(f"{path}: bad_string")
    elif kind == "hex":
        if not (isinstance(v, str) and HEX.fullmatch(v)):
            out.append(f"{path}: bad_digest")
    elif kind == "bool":
        if not isinstance(v, bool):
            out.append(f"{path}: expected_bool")
    elif kind == "int":
        if not _int(v):
            out.append(f"{path}: expected_int")
        elif v < node[1]:
            out.append(f"{path}: below_minimum")
    elif kind == "enum":
        if v not in node[1] or not isinstance(v, str):
            out.append(f"{path}: not_in_vocabulary")
    elif kind == "jobj":
        if not isinstance(v, dict):
            out.append(f"{path}: expected_object")
        else:
            _json(v, path, out)
    elif kind == "json":
        _json(v, path, out)


MAX_NODES = 200_000          # JSON values in one input (input size limit, checked before anything is computed)
MAX_LIST = {"elements": 500, "claims": 200, "approvals": 1000, "signatures": 1000, "trusted_evidence_register": 2000,
            "evidence_resolutions": 500, "impact_judgements": 2000, "revocation_history": 1000, "joint_conditions": 200,
            "artifact_inventory": 200}
MAX_TOTAL_FACTS = facts_module.MAX_FACTS_TOTAL


def size_problems(frozen):
    """Cheap, iterative limits applied BEFORE any exact arithmetic or comparison: depth, number of values, list lengths."""
    nodes, stack = 0, [(frozen, 0)]
    while stack:
        v, depth = stack.pop()
        nodes += 1
        if depth > 16:
            return ["$: too_deep"]
        if nodes > MAX_NODES:
            return ["$: input_too_large"]
        if isinstance(v, dict):
            stack.extend((x, depth + 1) for x in v.values())
        elif isinstance(v, list):
            stack.extend((x, depth + 1) for x in v)
    if isinstance(frozen, dict):
        for key, limit in MAX_LIST.items():
            if isinstance(frozen.get(key), list) and len(frozen[key]) > limit:
                return [f"$.{key}: too_many_items"]
    return []


def problems(frozen):
    """Sorted list of 'path: problem' strings; empty when the frozen input has the closed shape."""
    big = size_problems(frozen)
    if big:
        return big
    out = []
    _check(INPUT, frozen, "$", out)
    if not out:
        total = 0
        for e in frozen["elements"]:
            if e["kind"] in ("E", "S"):
                found = facts_module.content_problems(e["kind"], e["content"])
                out += [f"$.elements[{e['id']}].{p}" for p in found]
                total += len(e["content"].get("facts", [])) if isinstance(e["content"].get("facts"), list) else 0
        if total > MAX_TOTAL_FACTS:
            out.append("$.elements: too_many_facts")
    return sorted(set(out))
