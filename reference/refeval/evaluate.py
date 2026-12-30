import json
"""The reference evaluator: evaluate(frozen_input) -> result.

A pure function of its argument: no clock, no network, no file access, no randomness, no input mutation.
The whole state is re-evaluated every time. Stop reasons are a set; the submission state is derived from the set only:
blocked if any reason is of severity 'block', else draft_only if any reason is 'hold', else ready.
"""
from types import SimpleNamespace

from . import approval as ap
from . import document, evidence, facts as factlib, legacy, science, vocab
from .canon import (authors_digest, claim_digest, digest, element_digest, inventory_digest, joint_digest, numeric_digest,
                    policy_digest, rules_digest, same_json)
from .schema import problems as schema_problems

NOT_EVALUATED = (
    "content rules R1..R14 (P1b-2): claims that need them are refused as unsupported_rule_required",
    "recomputation of a mean of runs with different or unknown numbers of items, of a weighted mean and of a median of values that are not single numbers (held)",
    "checks of a statistic against the original publication itself (only the recorded check is compared)",
    "scientific correctness, reproducibility, strength or causal meaning of any number",
    "cryptographic signature verification (abstract input from the outside verifier)",
    "field-level relevance of a change (any change of a bound element counts as a change)",
    "semantics of T elements beyond schema, digest and dependency checks",
    "finite-model exhaustive checking and property-based testing")


def _reason(code, subject=None, detail=""):
    return dict(code=code, subject=subject, detail=detail)


def _finish(frozen, reasons, approvals=None, signatures=None, requirements=None, claims=None, history=None, gate=(), checks=None):
    unique = {}
    for r in reasons:
        unique[(r["code"], r["subject"] or "", r["detail"])] = r
    ordered = [unique[k] for k in sorted(unique)]
    if gate:
        ordered.append(dict(code="p1b1_checks_incomplete", subject=None, detail="required v2 checks not implemented: " + ",".join(gate)))
    for r in ordered:
        r["severity"] = vocab.REASONS[r["code"]][0]
    status = {cid: check_status(cid, c, ordered, checks) for cid, c in (claims or {}).items() if isinstance(c, dict) and isinstance(c.get("checks"), dict)}
    # A-108, A-129: every required check that is unknown keeps a stop reason OF ITS OWN, whatever other reasons the case has (approvals,
    # other checks, other claims): when the check has no reason of its own (it did not run), required_check_unknown names the claim and
    # the check. A check that already has its own hold or block reason gets no second one.
    for cid, st in sorted(status.items()):
        for name, state in sorted(st.items()):
            if state != "unknown" or name in ("register", "document"):
                continue
            own = [r for r in ordered if r["code"] in vocab.CHECK_REASONS[name] and r["subject"] == cid]
            # A-137: only a reason of the same claim that DIRECTLY explains why this check could not run (vocab.DIRECT_CAUSES: the bound
            # fact is missing or retired, the sentence cannot be rendered, the numbers cannot be compared) stands for it. Any other reason
            # of the claim is an independent finding about another check: this check keeps its own named reason beside it. Approvals,
            # signatures and other claims never explain it.
            cause = [r for r in ordered if r["subject"] == cid and r["code"] in vocab.DIRECT_CAUSES.get(name, ())]
            if not own and not cause:
                ordered.append(dict(code="required_check_unknown", subject=cid, detail=f"the {name} check could not be established",
                                    severity=vocab.REASONS["required_check_unknown"][0], refs=dict(check=name)))
    for name in ("register", "document"):
        unknown = [cid for cid, st in status.items() if st.get(name) == "unknown"]
        explained = lambda cid: any(r["subject"] == cid and vocab.REASONS[r["code"]][1] in CAUSE_FAMILIES for r in ordered)
        if unknown and not any(r["code"] in vocab.CHECK_REASONS[name] for r in ordered) and not all(explained(c) for c in unknown):
            ordered.append(dict(code="required_check_unknown", subject=None, detail=f"the {name} check could not be established",
                                severity=vocab.REASONS["required_check_unknown"][0], refs=dict(check=name)))
    for cid, st in status.items():
        claims[cid]["check_status"] = st
    severities = {r["severity"] for r in ordered}
    state = "blocked" if vocab.BLOCK in severities else "draft_only" if vocab.HOLD in severities else "ready"
    try:
        input_digest = digest(frozen)
    except (TypeError, ValueError, RecursionError):      # not canonical JSON, or nested beyond what can be digested
        input_digest = None
    return dict(result_schema=vocab.SCHEMA_RESULT, evaluator_version=vocab.EVALUATOR_VERSION, input_digest=input_digest,
                submission=state, reasons=ordered, reason_codes=sorted({r["code"] for r in ordered}),
                approvals=approvals or {}, signatures=signatures or {}, requirements=requirements or [],
                claims=claims or {}, history_to_record=history or [], not_evaluated=list(NOT_EVALUATED), checks=checks or {},
                evaluation_scope=json.loads(json.dumps(vocab.EVALUATION_SCOPE)))


CAUSE_FAMILIES = ("numeric", "template", "evidence", "document", "science")


def check_status(cid, claim, reasons, case_checks=None):
    """A-108, A-118: pass, fail, unknown or not_applicable for every check of one claim, from what REALLY ran. The per-claim records are
    claims.<id>.checks; the case-wide checks (register, document) are the records in the result's `checks`. A check with no record did
    not run: unknown, never pass. A block reason of the check gives fail (also when the check could not run because its input is
    broken: a structural contradiction), a hold reason or a check that did not run gives unknown, a record that says the check does
    not apply gives not_applicable, and only a check that ran with no reason of its own gives pass. Approvals, signatures and judgements
    do not enter."""
    out = {}
    records = claim["checks"]
    case_checks = case_checks or {}
    for name, codes in vocab.CHECK_REASONS.items():
        case_wide = name in ("register", "document")
        mine = [r for r in reasons if r["code"] in codes and (case_wide or r["subject"] == cid)]
        if name == "register":                          # A-128: the lineage that contradicts the register (not a general lineage defect)
            mine += [r for r in reasons if r["code"] == "lineage_inconsistent" and (r.get("refs") or {}).get("register")]
        rec = case_checks.get(name) if case_wide else records.get(name)
        if not case_wide and rec is None:
            continue                                   # a check this kind of claim does not have (no value statement)
        if isinstance(rec, str) and rec in vocab.NOT_APPLICABLE_RECORDS:
            out[name] = "not_applicable"
        elif any(r["severity"] == vocab.BLOCK for r in mine):
            out[name] = "fail"
        elif rec is None or mine or not isinstance(rec, str) or rec.startswith("not_evaluated"):
            out[name] = "unknown"
        elif name == "document" and rec.startswith("evaluated; sentence comparison not evaluated for ") and \
                cid in rec[len("evaluated; sentence comparison not evaluated for "):].split(" (")[0].split(", "):
            out[name] = "unknown"
        else:
            out[name] = "pass"
    return out


def evaluate(frozen):
    if isinstance(frozen, dict) and frozen.get("schema") == vocab.SCHEMA_INPUT_V1:
        try:
            return legacy.evaluate_v1(frozen)
        except Exception as exc:  # noqa: BLE001
            return _finish(frozen, [_reason("evaluator_error", None, type(exc).__name__),
                                    _reason("legacy_input_not_submittable", None, "refeval-input/1")])
    if isinstance(frozen, dict) and frozen.get("schema") in vocab.SCHEMA_INPUT_SUPERSEDED:
        return _finish(frozen, [_reason("input_schema_superseded", None, f"{frozen['schema']} is the P1b-1 input of an earlier revision; "
                                        f"it is identified, not evaluated: migrate it (legacy.migrate_v2_to_v3) to {vocab.SCHEMA_INPUT}")],
                       checks=dict(format="superseded:" + frozen["schema"]))
    try:
        return _evaluate(frozen)
    except Exception as exc:  # noqa: BLE001 - an evaluator fault must never become ready
        return _finish(frozen, [_reason("evaluator_error", None, type(exc).__name__)])


def _rules_number(name):
    """The number of a rules version name 'ref-rules-<n>' (None for any other name)."""
    head = "ref-rules-"
    tail = name[len(head):] if isinstance(name, str) and name.startswith(head) else ""
    return int(tail) if tail.isdigit() and len(tail) <= 6 else None


def _duplicates(items, key):
    seen, dup = set(), set()
    for item in items:
        (dup if item[key] in seen else seen).add(item[key])
    return sorted(dup)


def _evaluate(frozen):
    if isinstance(frozen, dict) and frozen.get("schema") != vocab.SCHEMA_INPUT:
        return _finish(frozen, [_reason("unsupported_schema_version", None, str(frozen.get("schema"))[:64])])
    found = schema_problems(frozen)
    if found:
        return _finish(frozen, [_reason("input_invalid", None, p) for p in found[:20]])
    if frozen["rules"]["rules_version"] not in vocab.SUPPORTED_RULES_VERSIONS:
        return _finish(frozen, [_reason("rules_version_unsupported", None, frozen["rules"]["rules_version"][:64])])
    trusted_rules = _rules_number(frozen["rules"]["trusted_min_rules_version"])
    if trusted_rules is None:
        return _finish(frozen, [_reason("input_invalid", None, "$.rules.trusted_min_rules_version: bad_rules_version")])
    gate = tuple(c for c in vocab.V2_REQUIRED_CHECKS if c not in vocab.IMPLEMENTED_V2_CHECKS)

    now, authors = frozen["evaluation_time"], set(frozen["authors"])
    authors_cf = {a.casefold() for a in authors}
    elements = {e["id"]: e for e in frozen["elements"]}
    claims = {c["claim_id"]: c for c in frozen["claims"]}
    joints = {j["id"]: j for j in frozen.get("joint_conditions", [])}
    approvals = {a["approval_id"]: a for a in frozen["approvals"]}
    signatures = {s["signature_id"]: s for s in frozen["signatures"]}
    judgements = frozen.get("impact_judgements", [])
    revocations = frozen.get("revocation_history", [])
    warnings = frozen.get("warnings", [])

    # ---- cross-reference and chronology checks: a malformed history is an invalid input, not a judgement
    bad = []
    for label, items, key in (("elements", frozen["elements"], "id"), ("claims", frozen["claims"], "claim_id"),
                              ("joint_conditions", frozen.get("joint_conditions", []), "id"),
                              ("approvals", frozen["approvals"], "approval_id"),
                              ("signatures", frozen["signatures"], "signature_id"),
                              ("impact_judgements", judgements, "judgement_id"),
                              ("revocation_history", revocations, "record_id"),
                              ("warnings", warnings, "warning_id"),
                              ("evidence_resolutions", frozen.get("evidence_resolutions", []), "resolution_id"),
                              ("artifact_inventory", frozen["artifact_inventory"], "name")):
        bad += [f"{label}: duplicate {key} {d}" for d in _duplicates(items, key)]
    for a in approvals.values():
        for b in a["bound"]:
            if not ap.pseudo_allowed(a, b["id"]):
                bad.append(f"approval {a['approval_id']}: bound id {b['id']} is not allowed for a {a['kind']} approval of {a['subject']}")
            elif ap.is_pseudo(b["id"]) and b["version"] != ap.PSEUDO_VERSION:
                bad.append(f"approval {a['approval_id']}: bound id {b['id']} is a pseudo id and must have version {ap.PSEUDO_VERSION}")
        if a["granted_at"] > now:
            bad.append(f"approval {a['approval_id']}: granted_at is after evaluation_time")
        if a["signature_id"] is not None and a["signature_id"] not in signatures:
            bad.append(f"approval {a['approval_id']}: unknown signature_id")
    for j in judgements:
        parent = approvals.get(j["approval_id"])
        if parent is None:
            bad.append(f"judgement {j['judgement_id']}: unknown approval_id")
        elif not ap.pseudo_allowed(parent, j["element_id"]):
            bad.append(f"judgement {j['judgement_id']}: item {j['element_id']} is not allowed for a {parent['kind']} approval of {parent['subject']}")
        elif not parent["granted_at"] <= j["at"] <= now:
            bad.append(f"judgement {j['judgement_id']}: at is outside the approval's life")
    for r in revocations:
        parent = approvals.get(r["approval_id"])
        if parent is None:
            bad.append(f"revocation {r['record_id']}: unknown approval_id")
        elif r["kind"] == "invalidated_by_combined_change" and parent["kind"] != "joint":
            bad.append(f"revocation {r['record_id']}: a combined-change invalidation belongs to a joint approval")
        elif not parent["granted_at"] <= r["at"] <= now:
            bad.append(f"revocation {r['record_id']}: at is outside the approval's life")
    for w in warnings:
        if w["raised_at"] > now:
            bad.append(f"warning {w['warning_id']}: raised_at is after evaluation_time")
        if (w["resolved_at"] is None) != (w["resolved_by"] is None):
            bad.append(f"warning {w['warning_id']}: resolved_at and resolved_by go together")
        elif w["resolved_at"] is not None and not w["raised_at"] <= w["resolved_at"] <= now:
            bad.append(f"warning {w['warning_id']}: resolved_at is outside raised_at..evaluation_time")
    def unique(label, values):
        bad.extend(f"{label}: duplicate value {d}" for d in sorted({v for v in values if values.count(v) > 1}))
    unique("authors", frozen["authors"])
    unique("authors (case folded)", [a.casefold() for a in frozen["authors"]])
    unique("document.includes", frozen["document"]["includes"])
    for e in frozen["elements"]:
        unique(f"element {e['id']}.depends_on", [d["id"] for d in e["depends_on"]])
    for c in frozen["claims"]:
        unique(f"claim {c['claim_id']}.numeric_bindings slots", [b["slot"] for b in c.get("numeric_bindings", [])])
        for field in ("claim_types", "rules_required", "cites"):
            unique(f"claim {c['claim_id']}.{field}", c[field])
    for j in frozen.get("joint_conditions", []):
        unique(f"joint {j['id']}.members", j["members"])
        if j["min_changed_members"] > len(j["members"]):
            bad.append(f"joint {j['id']}: min_changed_members exceeds the number of members")
    for a in frozen["approvals"]:
        unique(f"approval {a['approval_id']}.bound", [b["id"] for b in a["bound"]])
        unique(f"approval {a['approval_id']}.judgment_for", a.get("judgment_for", []))
    if bad:
        return _finish(frozen, [_reason("input_invalid", None, p) for p in sorted(bad)[:20]])

    reasons = []
    for item in list(approvals.values()) + list(signatures.values()):
        if item["spec_version"] > vocab.MAX_SPEC_VERSION:
            reasons.append(_reason("unsupported_spec_version", item.get("approval_id") or item.get("signature_id"),
                                   str(item["spec_version"])))

    # ---- elements: recompute digests, lineage, dependencies, drafts
    real = {}
    for eid, e in sorted(elements.items()):
        real[eid] = element_digest(e["kind"], e["content"])
        if real[eid] != e["content_digest"]:
            reasons.append(_reason("content_digest_mismatch", eid, "declared digest differs from the recomputed one"))
        versions = [x["version"] for x in e.get("lineage", [])]
        if versions != sorted(set(versions)) or any(v > e["version"] for v in versions) or any(
                x["version"] == e["version"] and x["digest"] != real[eid] for x in e.get("lineage", [])):
            reasons.append(_reason("lineage_inconsistent", eid, "lineage is not increasing or disagrees with the current version"))
        if e.get("draft_digest") not in (None, real[eid]):
            reasons.append(_reason("uncommitted_draft_edit", eid, "a draft differs from the committed version"))
    for eid, e in sorted(elements.items()):
        for d in e["depends_on"]:
            target = elements.get(d["id"])
            if target is None:
                reasons.append(_reason("dependency_missing", eid, f"depends on unknown {d['id']}"))
            elif d["version"] > target["version"]:
                reasons.append(_reason("dependency_version_unknown", eid, f"{d['id']} has no version {d['version']}"))
            elif d["version"] == target["version"]:
                pass                       # a contradiction about this version is reported by the version registry below
            else:
                past = {x["version"]: x["digest"] for x in target.get("lineage", [])}
                if d["version"] < target["version"] and d["version"] in past and past[d["version"]] != d["digest"]:
                    reasons.append(_reason("lineage_inconsistent", eid, f"{d['id']} version {d['version']} has another digest in its lineage"))
                if d["digest"] != real[d["id"]]:
                    reasons.append(_reason("dependency_stale", eid, f"derived from an older {d['id']}"))
    # ---- claims (their needs are derived here; they are part of the approval policy below)
    judgments_needed = {}
    for cid, claim in sorted(claims.items()):
        found, needed = science.evaluate_claim(claim, elements)
        reasons += found
        judgments_needed[cid] = needed
    claim_needs = [(cid, frozen["mode"] == "independent" or bool(judgments_needed[cid]), judgments_needed[cid]) for cid in claims]
    all_facts = factlib.collect(elements)
    resolutions = frozen.get("evidence_resolutions", [])
    register_rows, register_conflicts, register = evidence.trusted_register(frozen["trusted_evidence_register"])
    fact_by_ref = {(f.eid, f.id): f for f in all_facts}
    for cid, claim in claims.items():
        real["claim:" + cid] = claim_digest(claim)
        bound = [None if (f := fact_by_ref.get((b["source"]["element_id"], b["source"]["fact_id"]))) is None else f.digest
                 for b in claim.get("numeric_bindings", [])]
        real["numeric:" + cid] = numeric_digest(claim, bound)
        real["evidence_set:" + cid] = evidence.set_digest(evidence.claim_core(claim, fact_by_ref), all_facts, register, resolutions)
    found, excluded, retired, unverified, constraining = evidence.check_registry(all_facts, register_rows, register_conflicts, resolutions, elements, now)
    register_check = "evaluated"
    reasons += found
    numctx = SimpleNamespace(elements=elements, fact_by_ref=fact_by_ref, register_rows=register_rows, constraining=constraining, excluded=excluded, retired=retired, now=now, authors_cf=authors_cf, independent=frozen["mode"] == "independent",
                             closure=lambda ref: ap.closure(ref, SimpleNamespace(elements=elements)))
    check_records = {}
    for cid, claim in sorted(claims.items()):
        found, check_records[cid] = evidence.check_claim_numbers(claim, numctx)
        reasons += found
    competition_cache = {}
    for cid, claim in sorted(claims.items()):
        reasons += evidence.check_competition(claim, all_facts, excluded, check_records.setdefault(cid, {}), competition_cache, retired, unverified)
    real["rules:" + frozen["case_id"]] = rules_digest(frozen["rules"]["rules_version"], vocab.NUMERIC_RULES_VERSION,
                                                      vocab.EVALUATOR_VERSION)
    real["inventory:" + frozen["document"]["element_id"]] = inventory_digest(frozen["artifact_inventory"])
    real["policy:" + frozen["document"]["element_id"]] = policy_digest(
        frozen["mode"], frozen["rules"]["min_spec_version"], frozen["elements"], list(joints.values()),
        frozen["rules"]["rules_version"], claim_needs)
    real["authors:" + frozen["case_id"]] = authors_digest(frozen["authors"])
    if _rules_number(frozen["rules"]["rules_version"]) < trusted_rules:
        reasons.append(_reason("rules_version_below_trusted", None, f"{frozen['rules']['rules_version']} is below the trusted minimum "
                                                                    f"{frozen['rules']['trusted_min_rules_version']}"))
    if frozen["rules"]["min_spec_version"] < frozen["rules"]["trusted_min_spec_version"]:
        reasons.append(_reason("min_spec_below_trusted", None,
                               f"min_spec_version {frozen['rules']['min_spec_version']} is below the trusted minimum "
                               f"{frozen['rules']['trusted_min_spec_version']}"))
    for jid, j in joints.items():
        real["joint:" + jid] = joint_digest(j, frozen["rules"]["rules_version"])
    state = {}

    def visit(eid, path):
        if state.get(eid) == "done" or eid not in elements:
            return
        if eid in path:
            reasons.append(_reason("dependency_cycle", eid, "dependency cycle"))
            return
        for d in elements[eid]["depends_on"]:
            visit(d["id"], path | {eid})
        state[eid] = "done"
    for eid in sorted(elements):
        visit(eid, frozenset())

    # ---- the final text and the claims it states: the structure of the text is checked whatever the claims are; only the
    # comparison of one claim's sentence with its span waits for a sentence that can be determined
    doc = frozen["document"]
    texts = {cid: science.claim_text(c, elements) for cid, c in claims.items()}
    document_check = "not_evaluated: the document element is missing or not of kind D"
    if doc["element_id"] in elements and elements[doc["element_id"]]["kind"] == "D":
        found, document_check = document.check_document(elements[doc["element_id"]], texts, doc["element_id"])
        reasons += found
    # ---- document and artifact inventory
    doc_ids = {doc["element_id"], *doc["includes"]}
    for ref in sorted(doc_ids):
        if ref not in elements:
            reasons.append(_reason("document_reference_invalid", ref, "unknown element"))
    if doc["element_id"] in elements and elements[doc["element_id"]]["kind"] != "D":
        reasons.append(_reason("document_reference_invalid", doc["element_id"], "document element is not of kind D"))
    listed = set()
    for entry in frozen["artifact_inventory"]:
        listed.add(entry["element_id"])
        if entry["element_id"] not in doc_ids or entry["element_id"] not in elements:
            reasons.append(_reason("artifact_not_in_document", entry["name"], entry["element_id"]))
        elif entry["digest"] != real[entry["element_id"]]:
            reasons.append(_reason("artifact_digest_mismatch", entry["name"], entry["element_id"]))
    if doc["element_id"] not in listed:
        reasons.append(_reason("artifact_missing_from_inventory", doc["element_id"], "the document is not in the inventory"))

    # ---- joint conditions (mechanical part)
    for jid, j in sorted(joints.items()):
        missing = [m for m in j["members"] if m not in elements]
        for m in missing:
            reasons.append(_reason("joint_member_missing", jid, m))
        params, members = j["params"], j["members"]
        resolvers = params.get("resolvers", {})
        rest = {k: v for k, v in params.items() if k != "resolvers"}
        ok_resolvers = (isinstance(resolvers, dict) and set(resolvers) <= set(members)
                        and all(isinstance(v, str) for v in resolvers.values()))

        def read(member, field):
            """The value a joint condition compares: from the member's fact when a resolver names one, else from its content."""
            if member in resolvers:
                f = fact_by_ref.get((member, resolvers[member]))
                return _ABSENT if f is None else f.d.get(field, _ABSENT)
            return elements[member]["content"].get(field, _ABSENT)
        if not ok_resolvers:
            reasons.append(_reason("unsupported_joint_rule", jid, "resolvers must map members to fact ids"))
        elif j["rule"] == "equal_field" and isinstance(rest.get("field"), str) and set(rest) == {"field"}:
            if not missing:
                values = [read(m, rest["field"]) for m in members]
                if any(v is _ABSENT for v in values) or not all(same_json(v, values[0]) for v in values[1:]):
                    reasons.append(_reason("joint_condition_violated", jid, "members disagree on " + rest["field"]))
        elif (j["rule"] == "declared_in" and len(members) == 2 and set(rest) == {"field", "list_field"}
              and all(isinstance(rest[k], str) for k in rest)):
            if not missing:
                value = read(members[0], rest["field"])
                allowed = read(members[1], rest["list_field"])
                if not isinstance(allowed, list) or value is _ABSENT or not any(same_json(value, a) for a in allowed):
                    reasons.append(_reason("joint_condition_violated", jid, "value is not among the declared ones"))
        else:
            reasons.append(_reason("unsupported_joint_rule", jid, str(j["rule"])[:64]))


    # ---- every C element the document stands on has exactly one claim record, and no C element has two
    record_time = {}
    for cid, claim in claims.items():                         # A-98: the check records and resolutions an approval covers, with where each is held
        rows = []
        b = next((x for x in claim.get("numeric_bindings", []) if x["slot"] == "value"), None)
        f = None if b is None else fact_by_ref.get((b["source"]["element_id"], b["source"]["fact_id"]))
        if f is not None and f.kind == "S" and f.d["source_check"]["check_state"] == "checked":
            check = elements.get(f.d["source_check"]["check_element"])
            rec = check["content"].get("check") if check is not None else None
            if isinstance(rec, dict) and isinstance(rec.get("checked_at"), int) and not isinstance(rec.get("checked_at"), bool):
                rows.append((rec["checked_at"], f.d["source_check"]["check_element"]))
        core = evidence.claim_core(claim, fact_by_ref)
        for x in evidence.resolution_rows(core, register, resolutions):
            rows.append((x["at"], "evidence_set:" + cid))
        record_time[cid] = sorted(rows)
    ctx = ap.Context(case_id=frozen["case_id"], record_time=record_time, target=frozen["target"], authors=authors, authors_cf=authors_cf, now=now, elements=elements,
                     digest=real, claims=claims, joints=joints, document=doc, judgements=judgements,
                     revocations=revocations, signatures=signatures, rules_version=frozen["rules"]["rules_version"],
                     min_spec=frozen["rules"]["min_spec_version"])
    described = [c["element_id"] for c in claims.values()]
    for eid in sorted({x for x in described if described.count(x) > 1}):
        reasons.append(_reason("structural_conflict", eid, "two claim records describe the same C element"))
    for eid in sorted(ap.document_nodes(ctx)):
        if elements[eid]["kind"] == "C" and eid not in described:
            reasons.append(_reason("structural_conflict", eid, "a C element of the document has no claim record"))

    # ---- approvals, signatures
    records = {aid: ap.evaluate(a, ctx) for aid, a in sorted(approvals.items())}
    # ---- the version registry: one (element id, version) has one content
    # Every explicit statement about the content of a version is collected: the element itself (current version), its lineage,
    # the dependency records, and what the approvals of this case are bound to. Two different contents for one version are a
    # contradiction, wherever they come from and whatever the current version is. A version that is merely not mentioned
    # (missing history) is not a contradiction. Pseudo ids are not elements and have no versions (SPEC section 3.1).
    registry = {}

    def note(element_id, version, content_digest, source):
        registry.setdefault((element_id, version), {}).setdefault(content_digest, set()).add(source)
    for eid, e in elements.items():
        note(eid, e["version"], real[eid], "element")
        for x in e.get("lineage", []):
            note(eid, x["version"], x["digest"], "lineage")
        for d in e["depends_on"]:
            note(d["id"], d["version"], d["digest"], f"dependency of {eid}")
    for aid, a in approvals.items():
        if a["case_id"] == frozen["case_id"]:
            for b in a["bound"]:
                if not ap.is_pseudo(b["id"]):
                    note(b["id"], b["version"], b["digest"], f"approval {aid}")
    for (eid, version), contents in sorted(registry.items()):
        if len(contents) > 1:
            sources = sorted(src for srcs in contents.values() for src in srcs)
            code = "lineage_inconsistent" if "lineage" in sources else "version_content_conflict"
            reasons.append(_reason(code, eid, f"version {version} has {len(contents)} different contents ({', '.join(sources)})"))
    for sid, s in sorted(signatures.items()):
        if s["verification"] == "failed":
            reasons.append(_reason("signature_not_authentic", sid, "the outside verifier rejected it"))
    for aid, rec in records.items():
        if rec["validity"] == "foreign_case":
            reasons.append(_reason("approval_foreign_case", aid, "approval belongs to another case"))

    # ---- requirements: who must have approved what
    mode_level = "independent" if frozen["mode"] == "independent" else "self"
    needs = [("document", doc["element_id"])]
    for cid in sorted(claims):
        if frozen["mode"] == "independent" or judgments_needed[cid]:
            needs.append(("claim", cid))
    needs += [("element", eid) for eid, e in sorted(elements.items()) if e.get("requires_approval") is True]
    needs += [("joint", jid) for jid, j in sorted(joints.items()) if j["requires_approval"]]
    requirements, satisfied_claims, excluded_by = [], {}, {}
    for kind, subject in needs:
        candidates = [aid for aid, a in sorted(approvals.items())
                      if a["kind"] == kind and a["subject"] == subject and records[aid]["validity"] != "foreign_case"]
        failing, good = {}, []
        for aid in candidates:
            codes = list(records[aid]["problems"])
            if vocab.LEVEL_RANK[approvals[aid]["level"]] < vocab.LEVEL_RANK[mode_level]:
                codes.append("approval_level_insufficient")
            if codes:
                failing[aid] = codes
            else:
                good.append(aid)
        winner = good[0] if good else None
        if winner is None:
            if not candidates:
                reasons.append(_reason("approval_missing", f"{kind}:{subject}", "no approval recorded"))
            for aid, codes in failing.items():
                reasons += [_reason(c, f"{kind}:{subject}", aid) for c in codes]
        elif kind == "claim":
            satisfied_claims[subject] = good
        requirements.append(dict(requirement_id=f"{kind}:{subject}", kind=kind, subject=subject, min_level=mode_level,
                                 satisfied_by=winner, sound_approvals=good))
        excluded_by[(kind, subject)] = failing

    claim_out = {}
    for cid, needed in sorted(judgments_needed.items()):
        # the judgements of all sound approvals of the claim add up (each is a person's own judgement)
        sound = satisfied_claims.get(cid, [])
        covered = set().union(*(approvals[a].get("judgment_for", []) for a in sound))
        for name in sorted(needed - covered):
            reasons.append(_reason("human_judgment_required", cid, name))
        # who provided each judgement, and who claimed to but does not count (and why)
        claim_out[cid] = dict(
            checks=check_records.get(cid, {}),
            judgments_needed=sorted(needed), judgments_covered=sorted(needed & covered), sound_approvals=list(sound),
            judgment_providers={n: sorted(a for a in sound if n in approvals[a].get("judgment_for", [])) for n in sorted(needed)},
            judgment_excluded={n: {a: sorted(codes) for a, codes in sorted(excluded_by.get(("claim", cid), {}).items())
                                   if n in approvals[a].get("judgment_for", [])} for n in sorted(needed)})

    # ---- warnings
    for w in warnings:
        if w["severity"] == "critical" and w["resolved_at"] is None:
            after = any(a["granted_at"] < w["raised_at"] for a in approvals.values())
            reasons.append(_reason("critical_warning_open", w["warning_id"],
                                   "raised after an approval was given" if after else "unresolved"))

    sig_out = {sid: dict(authenticity={"verified": "authentic", "failed": "not_authentic", "not_checked": "unverified"}[s["verification"]],
                         applicability={aid: records[aid]["signature"]["applicability"]
                                        for aid, a in sorted(approvals.items()) if a["signature_id"] == sid})
               for sid, s in sorted(signatures.items())}
    history = [dict(approval_id=aid, kind="invalidated_by_combined_change")
               for aid, rec in sorted(records.items()) if rec["invalidation_basis"] == "current_state"]
    return _finish(frozen, reasons, records, sig_out, requirements, claim_out, history, gate, dict(document=document_check, register=register_check))


_ABSENT = object()
