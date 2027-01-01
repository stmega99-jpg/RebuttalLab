"""Sensitivity of the tests: each deliberate defect in a scratch copy of the evaluator must be caught.

A mutant counts as caught only when the child run really executed the tests and ended with assertion failures:
at least as many tests as the unmutated run, `FAILED (failures=N)` with N >= 1, an `AssertionError` in the output, and
no import error, syntax error, other error, or time-out. Anything else is reported as a different outcome and fails
the test, so a broken scratch copy can never be mistaken for a detection.

The mutations are listed by hand; they are not exhaustive and do not replace review.

Long runs (see tests/mutantlog.py):
  REFEVAL_MUTANT_TIMEOUT=<seconds>  time-out of one child run of a mutant; default 900; invalid or non-positive values raise ValueError.
  REFEVAL_MUTANT_LOG=<path>         optional JSON-lines progress/resume log (off by default). Detected mutants of a record with the same
                                    git SHA, source digests, mutant-table digest and baseline test count are not run again; records of
                                    any other identity are ignored and kept. A timeout is never a detection and is always re-run.
Every mutant prints one flushed progress line "[i/total] name: outcome (seconds)" to stderr.
"""
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from . import mutantlog
from .childenv import child_env, run_python

ROOT = Path(__file__).resolve().parent.parent
MODULES = ["tests.test_controls", "tests.test_states", "tests.test_render", "tests.test_invariants", "tests.test_audit_regressions",
           "tests.test_audit_round2", "tests.test_audit_round3", "tests.test_p1b1_controls", "tests.test_numeric", "tests.test_evidence",
           "tests.test_independent_checks", "tests.test_legacy_migration", "tests.test_p1b1_counterexample", "tests.test_p1b1_invariants",
           "tests.legacy.test_legacy", "tests.test_audit2", "tests.test_audit3",
           "tests.test_schema_versions", "tests.test_identity_oracle", "tests.test_numeric_oracle", "tests.test_scope", "tests.test_audit4", "tests.test_audit5", "tests.test_audit6",
           "tests.test_audit7", "tests.test_mean_oracle", "tests.test_common_oracle", "tests.test_audit8", "tests.test_audit9", "tests.test_audit10", "tests.test_audit11", "tests.test_audit12", "tests.test_audit13", "tests.test_wording168", "tests.test_a169"]
CODE = "import sys, unittest; sys.path.insert(0, '.'); unittest.main(module=None, argv=['x'] + %r)" % (MODULES,)

MUTANTS = [
    ("holds do not stop", "evaluate.py", '"draft_only" if vocab.HOLD in severities', '"draft_only" if False'),
    ("blocks do not block", "evaluate.py", '"blocked" if vocab.BLOCK in severities', '"blocked" if False'),
    ("rules are treated as implemented", "vocab.py", "IMPLEMENTED_RULES = frozenset()", "IMPLEMENTED_RULES = frozenset(RULE_IDS)"),
    ("foreign-case approvals pass silently", "evaluate.py", 'if rec["validity"] == "foreign_case":', "if False:"),
    ("withdrawal is ignored", "approval.py", 'if "withdrawn" in kinds:', "if False:"),
    ("explicit revocation is ignored", "approval.py", 'if "explicit_revocation" in kinds:', "if False:"),
    ("an author can give an independent approval", "approval.py",
     'if approval["level"] == "independent" and ctx.is_author(approval["approver"]):', "if False:"),
    ("declared digests are trusted", "evaluate.py", 'if real[eid] != e["content_digest"]:', "if False:"),
    ("unknown attribute is not missing information", "science.py", 'elif state == "unknown":', "elif False:"),
    ("an author may judge impact", "approval.py", ' and not (approval["level"] == "independent" and ctx.is_author(j["judged_by"]))', ""),
    ("an open critical warning is ignored", "evaluate.py", 'if w["severity"] == "critical" and w["resolved_at"] is None:', "if False:"),
    ("joint tolerance is removed", "approval.py", "if len(open_changes) < k:", "if False:"),
    ("combined change never invalidates", "approval.py",
     'return ("invalidated", changes, "combined_change") if k >= 2 else ("pending", changes, None)', 'return "pending", changes, None'),
    ("rounding goes to the odd neighbour", "render.py", "quotient % 2 == 1", "quotient % 2 == 0"),
    ("incomplete templates render", "render.py", 'if not template["complete"]:', "if False:"),
    ("pre-judged flags are not named at the top", "schema.py", "elif key in vocab.FORBIDDEN_FLAGS:", "elif False:"),
    ("signature applicability ignores the signed digest", "approval.py",
     'if sig["signed_digest"] != approval_core_digest(approval):', "if False:"),
    ("stale bindings do not stale the signature", "approval.py", 'if bind_status in ("pending", "invalidated"):', "if False:"),
    ("expiry is ignored", "approval.py", 'approval["expires_at"] <= ctx.now', "False"),
    ("every binding counts as changed", "approval.py", "        if frm != to:\n", "        if frm != to or True:\n"),
    ("an unused approval problem hides the others", "evaluate.py", "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes]",
     "reasons += [_reason(c, f\"{kind}:{subject}\", aid) for c in codes[:0]]"),
    # --- the audit findings A-24 .. A-34
    ("A-24: an own change can be judged away", "approval.py", "    if eid in own:\n        return \"pending\"\n", "    if False:\n        return \"pending\"\n"),
    ("A-25: the inventory is not bound", "approval.py", 'for prefix in ("inventory:", "policy:"):', 'for prefix in ("policy:",):'),
    ("A-26: an invalidation can be undone", "approval.py",
     'if any(j["approval_id"] == aid and j["outcome"] == "invalidates" for j in ctx.judgements):', "if False:"),
    ("A-27: citations drop out of the document", "approval.py", "        ids |= claim_nodes(claim, ctx)\n    return ids", "        pass\n    return ids"),
    ("A-27: a C element may lack its claim record", "evaluate.py", 'if elements[eid]["kind"] == "C" and eid not in described:', "if False:"),
    ("A-27: two claim records may describe one C element", "evaluate.py", "for eid in sorted({x for x in described if described.count(x) > 1}):",
     "for eid in []:"),
    ("A-28: a dependency version beyond the current one is accepted", "evaluate.py", 'elif d["version"] > target["version"]:', "elif False:"),
    ("A-28: a bound version beyond the current one is accepted", "approval.py", 'if item["version"] > element["version"]:', "if False:"),
    ("A-29: the joint definition is not bound", "approval.py", 'items["joint:" + subject] = ctx.digest["joint:" + subject]', "pass"),
    ("A-29: a threshold above the member count is accepted", "evaluate.py", 'if j["min_changed_members"] > len(j["members"]):', "if False:"),
    ("A-29: a changed definition is tolerated", "approval.py", "        if any(eid in own for eid, _ in open_changes):\n", "        if False:\n"),
    ("A-30: an empty author list is accepted", "schema.py", "authors=LIST(ID_N, 1)", "authors=LIST(ID_N)"),
    ("A-30: identifiers are matched by prefix", "schema.py", "and ID.fullmatch(v)", "and ID.match(v)"),
    ("A-30: author ids are compared case-sensitively", "approval.py", "return person.casefold() in self.authors_cf", "return person in self.authors"),
    ("A-31: repeated bound ids are accepted", "evaluate.py",
     "        unique(f\"approval {a['approval_id']}.bound\", [b[\"id\"] for b in a[\"bound\"]])", "        pass"),
    ("A-31: repeated includes are accepted", "evaluate.py", 'unique("document.includes", frozen["document"]["includes"])', "pass"),
    ("A-32: only the first sound approval counts for judgements", "evaluate.py",
     'covered = set().union(*(approvals[a].get("judgment_for", []) for a in sound))',
     'covered = set(approvals[sound[0]].get("judgment_for", [])) if sound else set()'),
    ("A-33: true equals 1 in joint conditions", "evaluate.py", "not all(same_json(v, values[0]) for v in values[1:])",
     "any(v != values[0] for v in values[1:])"),
    ("A-33: declared_in uses plain membership", "evaluate.py", "not any(same_json(value, a) for a in allowed)", "value not in allowed"),
    ("A-34: judgement keys inside content are accepted", "schema.py", "if k in vocab.FORBIDDEN_FLAGS:        # a machine key", "if False:        # a machine key"),
    # --- the second audit round A-36 .. A-43
    ("A-36: pseudo ids are not checked against the approval", "evaluate.py", 'if not ap.pseudo_allowed(a, b["id"]):', "if False:"),
    ("A-36: a pseudo id may carry any version", "evaluate.py", 'elif ap.is_pseudo(b["id"]) and b["version"] != ap.PSEUDO_VERSION:', "elif False:"),
    ("A-36: judgements may name any pseudo item", "evaluate.py", 'elif not ap.pseudo_allowed(parent, j["element_id"]):', "elif False:"),
    ("A-36: the inventory or policy of another document is accepted", "approval.py", 'return kind == "document" and rest == subject\n    if prefix == "joint":',
     'return kind == "document"\n    if prefix == "joint":'),
    ("A-37: edges are not bound", "approval.py", 'for eid in sorted(i for i in ids if i.startswith("edge:")):', "for eid in []:"),
    ("A-37: one moved element excuses every edge", "approval.py", 'if ends and all(state_of.get(x) == "covered" for x in ends):', "if moved:"),
    ("A-38: the policy is not part of the document approval", "approval.py", 'for prefix in ("inventory:", "policy:"):', 'for prefix in ("inventory:",):'),
    ("A-38: the policy can be judged away", "approval.py", 'own = {doc, "inventory:" + doc, "policy:" + doc}', 'own = {doc, "inventory:" + doc}'),
    ("A-38: required elements are not in the policy", "canon.py", '"elements_requiring_approval": sorted(e["id"] for e in elements if e.get("requires_approval") is True),',
     '"elements_requiring_approval": [],'),
    ("A-38: the operating mode is not in the policy", "canon.py", 'return digest({"mode": mode,', 'return digest({"mode": "fixed",'),
    ("A-39: a bound row at the current version is never contradictory", "approval.py", 'if item["version"] == element["version"]:', "if False:"),
    ("A-40: a joint approval may lack member rows", "approval.py",
     'if [m for m in ctx.joints[approval["subject"]]["members"] if m in ctx.elements and m not in bound]:', "if False:"),
    ("A-41: a recorded combined-change invalidation is ignored", "approval.py", 'if "invalidated_by_combined_change" in kinds:', "if False:"),
    ("A-41: the record to make an invalidation permanent is not offered", "evaluate.py", 'if rec["invalidation_basis"] == "current_state"]', "if False]"),
    ("A-42: the providers of a judgement are not recorded", "evaluate.py",
     'judgment_providers={n: sorted(a for a in sound if n in approvals[a].get("judgment_for", [])) for n in sorted(needed)},',
     'judgment_providers={n: [] for n in sorted(needed)},'),
    ("A-43: environment names are passed twice on Windows", "../tests/childenv.py", "if key(name) in wanted and key(name) not in seen:", "if key(name) in wanted:"),
    ("A-43: unneeded variables are inherited", "../tests/childenv.py", "if key(name) in wanted and key(name) not in seen:", "if True:"),
    # --- the third audit round A-44 .. A-48
    ("A-44: the claims' needs are not part of the policy", "canon.py", '"claims": sorted(', '"claims": [] and sorted('),
    ("A-44: the claim need is read as always false", "evaluate.py", 'claim_needs = [(cid, frozen["mode"] == "independent" or bool(judgments_needed[cid]), judgments_needed[cid]) for cid in claims]',
     'claim_needs = [(cid, False, set()) for cid in claims]'),
    ("A-45: the minimum format is not part of the policy", "canon.py", 'return digest({"mode": mode, "min_spec_version": min_spec_version,', 'return digest({"mode": mode, "min_spec_version": 0,'),
    ("A-45: the trusted minimum format is not enforced", "evaluate.py", 'if frozen["rules"]["min_spec_version"] < frozen["rules"]["trusted_min_spec_version"]:', "if False:"),
    ("A-46: independent approvals are not bound to the author set", "approval.py",
     'items["authors:" + approval["case_id"]] = ctx.digest["authors:" + approval["case_id"]]', "pass"),
    ("A-46: the author set can be judged away", "approval.py", 'own = own | {"authors:" + approval["case_id"]}', "own = own"),
    ("A-46: author sets are compared case-sensitively", "canon.py", "sorted({a.casefold() for a in authors})", "sorted(set(authors))"),
    ("A-46: authors repeated under another letter case are accepted", "evaluate.py",
     'unique("authors (case folded)", [a.casefold() for a in frozen["authors"]])', "pass"),
    ("A-47: the version registry reports nothing", "evaluate.py", "if len(contents) > 1:", "if False:"),
    ("A-47: approvals are not in the registry", "evaluate.py", 'note(b["id"], b["version"], b["digest"], f"approval {aid}")', "pass"),
    ("A-47: dependency records are not in the registry", "evaluate.py", 'note(d["id"], d["version"], d["digest"], f"dependency of {eid}")', "pass"),
    ("A-47: approvals of other cases are in the registry", "evaluate.py", 'if a["case_id"] == frozen["case_id"]:\n            for b in a["bound"]:', 'if True:\n            for b in a["bound"]:'),
    ("A-47: pseudo ids are in the registry", "evaluate.py", 'if not ap.is_pseudo(b["id"]):', "if True:"),
    ("A-48: the record converter copies the whole entry", "history.py",
     'return {"record_id": record_id, "approval_id": entry["approval_id"], "kind": entry["kind"], "by": by, "at": at}',
     'return {**entry, "record_id": record_id, "by": by, "at": at}'),
    ("A-48: the entry carries a note again", "evaluate.py", 'history = [dict(approval_id=aid, kind="invalidated_by_combined_change")',
     'history = [dict(approval_id=aid, kind="invalidated_by_combined_change", note="x")'),
    # --- P1b-1 (A-49 .. A-70): the mutants of the new checks; each must be caught by a new assertion failure
    ("A-49: the relevant set A is built from the citations", "evidence.py",
     'a = [f for f in relevant_facts(core, facts) if (f.eid, f.id) not in excluded]',
     'a = [f for f in relevant_facts(core, facts) if (f.eid, f.id) not in excluded and f.eid in set(claim["cites"])]'),
    ("A-49: a contradiction inside A is not reported", "evidence.py", 'if label == "CONFLICT":', "if False:"),
    ("A-50: unknown identity with other values is not held", "evidence.py", 'elif label == "UNKNOWN":', "elif False:"),
    ("A-50: the same observation is told apart by its id alone", "facts.py", 'if ra["run_id"] == rb["run_id"]:\n            return "unknown"',
     'if False:\n            return "unknown"'),
    ("A-52: observed counts are not compared with the value", "evidence.py", "elif not nm.counts_consistent(f.fv, counts):", "elif False:"),
    ("A-53: a non-zero value may be shown as zero", "numeric.py", "if prop != 0 and shown == 0:", "if False:"),
    ("A-53: a value below one may be shown as the maximum", "numeric.py", "if prop != 1 and shown == full:", "if False:"),
    ("A-53: the number is rounded twice", "numeric.py", 'text = format_scaled(round_half_even(shown, number["places"]), number["places"])',
     'text = format_scaled(round_half_even(Fraction(round_half_even(shown, number["places"] + 1), 10 ** (number["places"] + 1)), number["places"]), number["places"])'),
    ("A-53: an ambiguous reduced display passes", "numeric.py", 'out.append(("numeric_display_ambiguous", "the reduced display is not the same over the interval of possible values"))', "pass"),
    ("A-69: a display finer than the resolution passes", "numeric.py", "if pd > fv.places:", "if False:"),
    ("A-69: the exact comparison is made after rounding", "numeric.py", "    elif prop != fv.exact:\n", "    elif _shown(prop, number) != _shown(fv.exact, number):\n"),
    ("A-69: observed counts are compared as a reduced ratio", "numeric.py", "if raw is None or raw != [counts[0], counts[1]]:", "if raw is None or Fraction(raw[0], raw[1]) != Fraction(*counts):"),
    ("A-54: the document claim text is found by containment", "document.py",
     'elif text[span["start"]:span["end"]] != claim_text:', 'elif claim_text not in text:'),
    ("A-54: text outside the spans is not held", "document.py", "if any(piece.strip() for piece in outside):", "if False:"),
    ("A-54: the span digest is not checked", "document.py", 'if span_digest(text[s["start"]:s["end"]]) != s["text_digest"]:', "if False:"),
    ("A-54: overlapping spans are accepted", "document.py", 'if a["end"] > b["start"]:', "if False:"),
    ("A-55: a scientific free text is accepted", "science.py", "if any(t in SCIENTIFIC_TYPES or t not in vocab.CLAIM_TYPES for t in types) or not types:", "if False:"),
    ("A-55: a template for the wrong claim type is accepted", "science.py", "if allowed is not None and not allowed(types):", "if False:"),
    ("A-62, A-91: the old percent flag is accepted", "numeric.py", 'if "percent" in number:', "if False:"),
    ("A-57: a check record outside the citations is accepted", "evidence.py", 'or sc["check_element"] not in reach:', "or False:"),
    ("A-57: an author may check in an independent case", "evidence.py", 'if ctx.independent and str(rec["checked_by"]).casefold() in ctx.authors_cf:', "if False:"),
    ("A-57: the outcome of the check is ignored", "evidence.py", 'elif rec["outcome"] != "agrees":', "elif False:"),
    ("A-57: the check is not compared with the fact", "evidence.py",
     'if rec["fact"] != dict(element_id=f.eid, fact_id=f.id, fact_digest=f.digest) or sc["checked_version"] != check["version"]:', "if False:"),
    ("A-57: the source of the check is not compared", "evidence.py", 'if rec["source"] != {k: src[k] for k in ("study_id", "source_version", "locator")} or rec["checked_by"] != sc["checked_by"]:', "if False:"),
    ("A-58: a changed fact is compared as if it were the bound one", "evidence.py", 'elif src["fact_digest"] != f.digest:', "elif False:"),
    ("A-57: the source mode is not compared with the claim types", "evidence.py", "if allowed_kinds and f.kind not in allowed_kinds:", "if False:"),
    ("A-64: a fact without a register row is accepted", "evidence.py", "        if row is None:\n", "        if False:\n"),
    ('A-64: a retired fact id may be used again', 'evidence.py', '        if reused:\n            out.append(_r("evidence_resolution_invalid", key[0], f"the retired fact', '        if False:\n            out.append(_r("evidence_resolution_invalid", key[0], f"the retired fact'),
    ("A-64: the resolutions are not part of the evidence set", "canon.py", '"resolutions": sorted(', '"resolutions": [] and sorted('),
    ("A-64: the evidence set of a claim approval can be judged away", "approval.py", 'own = {claim["element_id"], "claim:" + subject} | numeric', 'own = {claim["element_id"], "claim:" + subject}'),
    ("A-64: the evidence set of the document approval can be judged away", "approval.py", 'own = {doc, "inventory:" + doc, "policy:" + doc} | numeric', 'own = {doc, "inventory:" + doc, "policy:" + doc}'),
    ("A-65: a duplicate registration counts as another run", "evidence.py", 'and factlib.observation_relation(bound, g) == "distinct"]\n    selection = ', 'and factlib.observation_relation(bound, g) != "unknown"]\n    selection = '),
    ("A-66: a selection need is not noticed", "evidence.py", "    elif differing:                                           # no selection disclosed", "    elif False:"),
    ('A-66: the only result may have company', 'evidence.py', '        elif state == "excess":\n            out.append(_r("numeric_selection_conflict", cid, f"declared the only result', '        elif False:\n            out.append(_r("numeric_selection_conflict", cid, f"declared the only result'),
    ('A-66: more runs than k are accepted', 'evidence.py', 'if state == "excess":\n        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the sentence says', 'if False:\n        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the sentence says'),
    ('A-66: fewer runs than k are accepted', 'evidence.py', '    elif state == "fewer":\n        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} run(s) of the {k}', '    elif False:\n        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} run(s) of the {k}'),
    ("A-66: a preselection lifts the hold", "evidence.py", '        if differing or ent or (others and jointly_differ(bound, others, values)):\n            out.append(_r("numeric_selection_undisclosed", cid, "a preselection', '        if False:\n            out.append(_r("numeric_selection_undisclosed", cid, "a preselection'),
    ("A-68: a changed fact is compared with the old binding", "evidence.py", "if not sentence_ok or not version_ok:", "if not sentence_ok:"),
    ("A-70: a v1 input may be ready", "legacy.py", 'submission="blocked", reasons=reasons,', 'submission=old["submission"], reasons=reasons,'),
    ("A-70: a migration of the current shape carries the old approvals", "legacy.py",
     'out["approvals"], out["signatures"], out["impact_judgements"], out["revocation_history"] = [], [], [], []\n    return dict(migrated=out, migration_gaps=gaps, dropped=dropped)\n\n\n# The shape', "pass\n    return dict(migrated=out, migration_gaps=gaps, dropped=dropped)\n\n\n# The shape"),
    ("A-70: a migration of an older shape carries the old approvals", "legacy.py",
     'gaps.pop(0)\n    dropped = {k: len(out.get(k, [])) for k in ("approvals", "signatures", "impact_judgements", "revocation_history")}\n    out["approvals"], out["signatures"], out["impact_judgements"], out["revocation_history"] = [], [], [], []',
     'gaps.pop(0)\n    dropped = {k: len(out.get(k, [])) for k in ("approvals", "signatures", "impact_judgements", "revocation_history")}\n    pass'),
    ("A-70: a migration reads the percent flag", "legacy.py", 'value = {k: v for k, v in r["slots"]["value"].items() if k != "percent"}', 'value = dict(r["slots"]["value"])'),
    ("A-58: the rules binding is dropped from approvals", "approval.py", 'items[rules_id] = ctx.digest[rules_id]', "pass"),
    ("A-58: the trusted minimum rules version is not enforced", "evaluate.py", 'if _rules_number(frozen["rules"]["rules_version"]) < trusted_rules:', "if False:"),
    ("D-10: an input of any size is evaluated", "schema.py", "if nodes > MAX_NODES:", "if False:"),
    ("D-10: a list of any length is evaluated", "schema.py", 'if isinstance(frozen.get(key), list) and len(frozen[key]) > limit:', "if False:"),
    ("A-52: reserved flat keys are accepted in evidence content", "facts.py", "for k in sorted(set(content) & RESERVED_CONTENT_KEYS)]", "for k in sorted(set(content) & set())]"),
    ("A-52: the verification record changes the fact digest", "facts.py", 'return digest({k: v for k, v in fact.items() if k != "verification"})', "return digest(fact)"),
    # --- the first independent audit (A-71 .. A-81): mutants of the repaired checks and the re-aimed ones
    ("A-50: two reported values of one observation are always compatible", "facts.py",
     '("CONFLICT", "the reported values of one observation cannot be one value")', '("COMPATIBLE", "x")'),
    ("A-51: the conditions are not part of the measure", "facts.py", "tuple(self.cond(k) for k in CONDITION_KEYS)", "()"),
    ("A-52: n_eval is not compared with the denominator of the counts", "evidence.py",
     'if n is not None and kind == SINGLE_PROPORTION and n != counts["denominator"]:', "if False:"),
    ("A-58: a past version needs no consistent lineage and register row", "evidence.py",
     'if recorded != [src["fact_digest"]] or registered is None or registered["fact_digest"] != src["fact_digest"]:', "if False:"),
    ("A-73: the register row of a past version is not consulted", "evidence.py",
     ' or registered is None or registered["fact_digest"] != src["fact_digest"]:', ":"),
    ('A-64: a changed identity or value needs no record', 'evidence.py', 'if differs and node(r) not in valid:', 'if False:'),
    ("A-64: a cycle of corrections is accepted", "evidence.py", "            if cur in trail:", "            if False:"),
    ("A-73: two resolutions of one row are both applied", "evidence.py", "        if len(group) > 1:", "        if False:"),
    ("A-73: an invalid resolution is applied", "evidence.py",
     'if g[0]["resolution_id"] not in bad and n[0] != "?"}', 'if n[0] != "?"}'),
    ("A-73: a resolution id may be used twice", "evaluate.py", '("evidence_resolutions", frozen.get("evidence_resolutions", []), "resolution_id"),', ""),
    ("A-66: a value below another run may be called the best", "evidence.py", "            if biv.certainly_less(iv):", "            if False:"),
    ('A-67: an undisplayed condition goes unreviewed', 'evidence.py', 'if g.what == bound.what and hidden and (_differs(bound, g, values) or joint_with(bound, required, g, values)', 'if False and (_differs(bound, g, values) or joint_with(bound, required, g, values)'),
    ("A-68: a broken sentence hides the literature check", "evidence.py", "lit = check_literature(claim, f, ctx)", "lit = check_literature(claim, f, ctx) if sentence_ok else []"),
    ("A-68: an unusable sentence is compared anyway", "evidence.py", "sentence_ok = sentence_problem is None", "sentence_ok = True"),
    ("A-71: a document without a claim is not checked", "evaluate.py",
     'if doc["element_id"] in elements and elements[doc["element_id"]]["kind"] == "D":', 'if claims and doc["element_id"] in elements and elements[doc["element_id"]]["kind"] == "D":'),
    ("A-71: text without claim_spans passes when there is no claim", "document.py", "if not blank or known:", "if known:"),
    ("A-71: a document text that is not a string passes", "document.py", 'if "text" in content and not isinstance(text, str):', "if False:"),
    ("A-81: the document is not checked while a sentence is unusable", "evaluate.py",
     'found, document_check = document.check_document(elements[doc["element_id"]], texts, doc["element_id"])',
     'found, document_check = ([], "skipped") if None in texts.values() else document.check_document(elements[doc["element_id"]], texts, doc["element_id"])'),
    ("A-81: the source role is not compared while the sentence is unusable", "evidence.py", "elif isinstance(role, str) and role in ROLE_SOURCE:", "elif isinstance(role, str) and role in ROLE_SOURCE and sentence_ok:"),
    ("A-72: a version rolled back behind the register is accepted", "evidence.py", 'if eid in elements and elements[eid]["version"] < version:', "if False:"),
    ('A-72: a change of the value alone needs no record', 'evidence.py', 'return (row["element_id"], row["fact_id"], row["identity_digest"], row["value_digest"], json.dumps(row["core"], sort_keys=True))', 'return (row["element_id"], row["fact_id"], row["identity_digest"], json.dumps(row["core"], sort_keys=True))'),
    ('A-72: a correction to a retired fact is accepted', 'evidence.py', 'terminal[n] = "retired" if cur in valid else "active" if cur in live else "unresolved"', 'terminal[n] = "active" if cur in valid or cur in live else "unresolved"'),
    ("A-73: a fact listed twice in a lineage row is accepted", "evidence.py", "for dup in sorted({i for i in ids if ids.count(i) > 1}):", "for dup in []:"),
    ("A-73: the lineage may disagree with the register", "evidence.py", 'if row is not None and row["fact_digest"] != y["fact_digest"]:', "if False:"),
    ("A-74: a secondary source may be quoted as an original report", "evidence.py",
     'if f.kind != want_kind or (want_source is not None and d["source"]["source_kind"] != want_source):', "if f.kind != want_kind:"),
    ("A-74: evidence_basis is not compared with the kind of the fact", "evidence.py", 'if (basis_value == "own_experiment") != (f.kind == "E"):', "if False:"),
    ("A-74: a cited primary fact may be anything", "evidence.py",
     'if target is None or target.kind != "S" or target.d["source"]["source_kind"] != "primary_text":', "if False:"),
    ("A-75: no whole number of successes is needed", "evidence.py",
     'elif n is not None and kind == SINGLE_PROPORTION and d["aggregation"] == "single" and not nm.successes_possible(f.fv, n):', "elif False:"),
    ("A-75: positives may exceed the evaluated items", "evidence.py", 'elif n is not None and kind in COUNTS_METRICS and counts["denominator"] > n:', "elif False:"),
    ("A-76: a metric may have any variant", "facts.py", 'elif fact["metric"] in vocab.METRICS and fact["metric_variant"] not in VARIANTS_OF[fact["metric"]]:', "elif False:"),
    ("A-76: a binary variant needs no positive class", "facts.py", 'if not _id(fact["positive_class"]):', "if False:"),
    ("A-76: a state word is a valid identifier", "facts.py", ' and re.sub(r"[-_.]", "", v["id"]).casefold() not in STATE_WORDS', ""),
    ("A-76: the positive class is not compared with the sentence", "evidence.py", '("positive_class", "positive_class"), ', ""),
    ('A-77: a duplicate registration is a run of its own', 'evidence.py', 'return components(members, ("same",), relation)', 'return components(members, (), relation)'),
    ("A-77: one run is a selection", "render.py", "if k is not None and k < 2:", "if False:"),
    ('A-78: fewer constituent runs than k are accepted', 'evidence.py', '    elif state == "fewer":\n        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} of the {k} constituent', '    elif False:\n        out.append(_r("numeric_selection_undisclosed", cid, f"only {n} of the {k} constituent'),
    ('A-78: more constituent runs than k are accepted', 'evidence.py', 'if state == "excess":\n        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the statistic says', 'if False:\n        out.append(_r("numeric_selection_conflict", cid, f"at least {n} distinct runs of the group are registered, the statistic says'),
    ("A-78: a maximum or minimum need not be one", "evidence.py", "if any(sign(biv, iv) for iv, _ in ivs) or all(sign(iv, biv) for iv, _ in ivs):", "if False:"),
    ("A-78: a mean may lie outside its runs", "evidence.py", "if all(biv.certainly_less(iv) for iv, _ in ivs) or all(iv.certainly_less(biv) for iv, _ in ivs):", "if False:"),
    ('A-78: the constituent runs may come from another protocol', 'evidence.py', '            and (g.d["run"]["protocol_id"] == protocol if bound.kind == "E" else same_source(bound, g))]', '            and (True if bound.kind == "E" else same_source(bound, g))]'),
    ("A-79: a finer resolution may be declared", "numeric.py", 'if "resolution_places" in value and not (_int(rp) and parsed is not None and rp == parsed[1]):', "if False:"),
    ("A-79: display_places_max does not apply to rounded values", "numeric.py", 'if fv.display_places_max is not None and number["places"] > fv.display_places_max:', "if False:"),
    ("A-80: nearest_even includes its tie ends always", "numeric.py", '"nearest_even": n % 2 == 0,', '"nearest_even": True,'),
    ("A-80: a truncated value has a half-step interval", "numeric.py", "return Interval(v, True, v + step, False)", "return Interval(v - step / 2, True, v + step / 2, True)"),
    ("A-80: an unknown rounding has a half-step interval", "numeric.py", "return Interval(v - step, True, v + step, True)", "return Interval(v - step / 2, True, v + step / 2, True)"),
    ("A-80: overlapping intervals of an unknown identity are the same value", "evidence.py", "if not factlib.same_value(f, g):", "if not factlib.overlap(f, g):"),
    ("A-80: counts are checked against the closed hull of the interval", "numeric.py",
     'return fv.interval().contains(Fraction(counts["numerator"], counts["denominator"]))',
     'iv = fv.interval()\n    return iv.lo <= Fraction(counts["numerator"], counts["denominator"]) <= iv.hi'),
    # --- the second independent audit (A-83 .. A-91)
    ("A-83: two values that touch at an end owned by one of them are unordered", "numeric.py",
     "return self.hi < other.lo or (self.hi == other.lo and not (self.hi_in and other.lo_in))", "return self.hi < other.lo"),
    ("A-83: values that touch are not ordered at most", "numeric.py", "return self.hi <= other.lo", "return self.hi < other.lo"),
    ('A-85: the records of one observation are not intersected', 'facts.py', 'iv = own if iv is None else iv.intersection(own)', 'iv = own if iv is None else iv'),
    ("A-86: a value recomputed from counts is an original report", "evidence.py", 'if b["basis"] == "observed_counts" and f.kind == "S":', "if False:"),
    ("A-87: the cited primary may be another version", "evidence.py", 'elif (target.version, target.digest) != (cp["version"], cp["fact_digest"]):', "elif False:"),
    ("A-87: the cited primary may be retired", "evidence.py", "elif (target.eid, target.id) in ctx.retired:", "elif False:"),
    ("A-87: the cited primary need not be cited", "evidence.py", "elif target.eid not in reach:", "elif False:"),
    ("A-87: the cited primary may measure something else", "evidence.py", "elif target.what != f.what or any(target.cond(k) != f.cond(k) for k in factlib.CONDITION_KEYS):", "elif False:"),
    ("A-87: a check may be dated after the evaluation", "evidence.py", 'if rec["checked_at"] > ctx.now:', "if False:"),
    ("A-87: a check record needs no date", "evidence.py", 'RECORD_KEYS = {"fact", "source", "checked_by", "checked_at", "outcome"}', 'RECORD_KEYS = {"fact", "source", "checked_by", "outcome"}'),
    ("A-88: a register key listed twice is trusted", "evidence.py", "rows = {k: g[0] for k, g in groups.items() if len(g) == 1}", "rows = {k: g[0] for k, g in groups.items()}"),
    ("A-89: a correction need not name the successor", "evidence.py",
     'elif nxt is not None and cn != nxt:', "elif False:"),
    ('A-89: a correction may name a fact that does not carry on', 'evidence.py', '                elif nxt is None and (cn[0], cn[1]) == (tn[0], tn[1]):', '                elif False:'),
    ("A-89: the observation record is not part of the identity", "facts.py", '"observation": self.d["run" if self.kind == "E" else "source"]})', '"observation": list(self.obs)})'),
    ('A-90: the counts do not constrain the true value', 'facts.py', '            own = own.intersection(nm.Interval(p, True, p, True))\n', '            own = own\n'),
    ("A-90: the counts are not the value of a record", "facts.py", "return self.fv.exact if p is None else p", "return self.fv.exact"),
    ("A-90: n_eval of one record does not constrain the other", "facts.py",
     'if den is not None and _single_proportion(y) and y.eval_denominator() is None and not nm.successes_in(y.fv.interval(), den):', "if False:"),
    ("A-91: the depth of the input as a whole is not limited", "schema.py", 'return ["$: too_deep"]', "return []"),
    ('A-93: the printed interval is not narrowed to whole successes', 'facts.py', 'hull = nm.Interval(Fraction(ks[0], den), True, Fraction(ks[1], den), True)', 'hull = iv'),
    ('A-93: touching ends are certainly ordered', 'numeric.py', 'return self.hi <= other.lo', 'return self.hi < other.lo + 1'),
    ("A-93: a fact's true value ignores the number of items", 'facts.py', '    if all(_single_proportion(f) for f in records):\n', '    if False:\n'),
    ('A-93: runs of one observation do not share the number of items', 'facts.py', '    ks = _k_range(iv, den)\n', '    ks = _k_range(iv, den) if len(records) == 1 else (0, den)\n'),
    ('A-93: equal printed values are a tie', 'evidence.py', 'elif iv.certainly_at_most(biv):', 'elif iv.certainly_at_most(biv) or iv.intersects(biv):'),
    ('A-94: records of unknown identity join one run', 'evidence.py', 'return components(members, ("same",), relation)', 'return components(members, ("same", "unknown"), relation)'),
    ('A-94: classes of unknown identity count as exact', 'evidence.py', 'return ("ok", k) if lower == upper == k else ("ambiguous", (lower, upper))', 'return ("ok", k) if upper == k else ("ambiguous", (lower, upper))'),
    ('A-94: a proven clique of distinct runs above k is not refused', 'evidence.py', '    if lower > k:', '    if False:'),
    ('A-94: fewer classes than k are not reported', 'evidence.py', '    if upper < k:', '    if False:'),
    ('A-94: an only result with unknown-identity others is accepted', 'evidence.py', '        elif state == "ambiguous":\n            out.append(_r("numeric_selection_undisclosed", cid, "declared the only result', '        elif False:\n            out.append(_r("numeric_selection_undisclosed", cid, "declared the only result'),
    ('A-95: n_eval is not the number of items of a record without counts', 'facts.py', 'return c["denominator"] if c is not None else self.d["n_eval"]', 'return c["denominator"] if c is not None else None'),
    ('A-96: a citation may count other runs than its primary', 'evidence.py', 'if f.k != target.k:', 'if False:'),
    ('A-96: a local group_id is taken for a shared group', 'evidence.py', '                else:\n                    out.append(_r("numeric_source_unverified", cid, "a group_id is a local name', '                elif False:\n                    out.append(_r("numeric_source_unverified", cid, "a group_id is a local name'),
    ('A-96: a citation of itself is accepted', 'evidence.py', 'if tuple(f.d["source"][k] for k in ("study_id", "source_version", "locator")) == tuple(', 'if False and tuple(f.d["source"][k] for k in ("study_id", "source_version", "locator")) == tuple('),
    ('A-97: a note-only version is a new node', 'evidence.py', 'if not nodes or nodes[-1][:-1] != content(r):', 'if True:'),
    ('A-97: a correction may skip a version', 'evidence.py', 'elif nxt is not None and cn != nxt:', 'elif nxt is not None and cn[:2] != nxt[:2]:'),
    ('A-97: a retired fact stays retired only in its own version', 'evidence.py', 'reused = [i for i, n in enumerate(seq[:-1])', 'reused = [] and [i for i, n in enumerate(seq[:-1])'),
    ('A-97: the members of a correction cycle stay valid', 'evidence.py', '            if cur in trail:\n', '            if False:\n'),
    ('A-98: an approval may predate the record it covers', 'approval.py', '        if t > approval["granted_at"]:', '        if False:'),
    ('A-98: the same time predates the record', 'approval.py', '        if t > approval["granted_at"]:', '        if t >= approval["granted_at"]:'),
    ('A-98: a claim approval covers the records of every claim', 'approval.py', 'return list(rows.get(approval["subject"], []))', 'return sorted(r for v in rows.values() for r in v)'),
    ('A-98: the resolutions have no time', 'evaluate.py', '        for x in evidence.resolution_rows(core, register, resolutions):\n', '        for x in []:\n'),
    ('A-98: the check record has no time', 'evaluate.py', 'rows.append((rec["checked_at"], f.d["source_check"]["check_element"]))', 'pass'),
    ('A-99: an input of the earlier schema is evaluated', 'evaluate.py', 'if isinstance(frozen, dict) and frozen.get("schema") in vocab.SCHEMA_INPUT_SUPERSEDED:', 'if False:'),
    ('A-99: a migration needs no named origin', 'legacy.py', '    if origin is None:\n', '    if False:\n'),
    ('A-99: a migration guesses an unknown origin', 'legacy.py', '    if origin not in SHAPE_OF_ORIGIN:\n', '    origin = origin if origin in SHAPE_OF_ORIGIN else "c8bd0da"\n    if origin not in SHAPE_OF_ORIGIN:\n'),
    ('DOTS: the lower bound of runs is a greedy pass in one order', 'evidence.py', '        return sum(max(1, _max_matching([(r.d["run"]["run_id"], r.d["run"]["seed"]) for r in rs if r.d["run"]["seed"] is not None]))\n                   for rs in by_protocol.values())\n', '        reps_, chosen = [c[0] for c in classes], []\n        for r in reps_:\n            if all(factlib.observation_relation(r, x) == "distinct" for x in chosen):\n                chosen.append(r)\n        return len(chosen)\n'),
    ('DOTS: an augmenting path is not followed', 'evidence.py', 'if right not in owner or augment(owner[right], seen):', 'if right not in owner:'),
    ('DOTS: a same closure with a distinct pair is not refused', 'evidence.py', '    if pairs:\n        return "contradiction", pairs', '    if False:\n        return "contradiction", pairs'),
    ('DOTS: a correction ending in a retired fact resolves what it corrects', 'evidence.py', '        if terminal[n] != "active":\n', '        if False:\n'),
    ('DOTS: a correction to another observation removes the original', 'evidence.py', '                elif nxt is None and cn[2] != tn[2]:', '                elif False:'),
    ('DOTS: X, Y, X is one node', 'evidence.py', 'nodes.append(content(r) + (len(nodes),))', 'nodes.append(content(r) + (0,))'),
    ('DOTS: the same time is ordered by any binding', 'approval.py', 'if t == approval["granted_at"] and not (holder in bound and holder in ctx.digest and bound[holder].get("digest") == ctx.digest[holder]):', 'if False:'),
    ('A-101: the records of one observation are checked pair by pair only', 'evidence.py', '            if fe.empty and len(cls) > 1:', '            if False:'),
    ('A-101: whole successes are not required of the intersection', 'facts.py', '    ks = _k_range(iv, den)\n', '    ks = _k_range(iv, den) or (0, den)\n'),
    ('A-101: an open end of an interval is a possible value', 'numeric.py', '    k_lo = _ceil(lo) if iv.lo_in else lo.numerator // lo.denominator + 1', '    k_lo = _ceil(lo)'),
    ('A-102: n_eval of another record does not bound the positives', 'facts.py', 'if cdens and nevals and next(iter(cdens)) > next(iter(nevals)):', 'if False:'),
    ('A-103: different samples need no explanation', 'evidence.py', '    if len(dens) > 1:\n        return [_r("numeric_sample_size_differs"', '    if False:\n        return [_r("numeric_sample_size_differs"'),
    ('A-104: a mean is not recomputed from exact runs', 'evidence.py', '            stat = sum(values) / k', '            stat = reported.lo'),
    ('A-104: a median is not recomputed from exact runs', 'evidence.py', 'stat = values[k // 2] if k % 2 else (values[k // 2 - 1] + values[k // 2]) / 2', 'stat = reported.lo'),
    ('A-104: the mean uses the 1/n lattice of one run', 'evidence.py', '        total = k * n\n', '        total = n\n'),
    ('A-104: an undecided mean is accepted', 'evidence.py', '                elif verdict != "confirmed":', '                elif False:'),
    ('A-105: an end of an unknown rounding implementation is not held', 'evidence.py', '            elif not fe.empty and fe.boundary:', '            elif False:'),
    ('A-105: the ends of 0 and 100 are boundary cases', 'facts.py', '    return all(v in ends and 0 < v < 1 for v in values)', '    return all(v in ends or v in (0, 1) for v in values)'),
    ('A-106: a citation may be more precise than its primary', 'evidence.py', 'if theirs is not None and (mine is None or mine < theirs):', 'if False:'),
    ('A-106: the citation and its primary are not satisfied together', 'evidence.py', 'if joint is not None and joint.empty and problem is None:', 'if False:'),
    ('A-111: a related record is not checked on its own', 'evidence.py', '    out += related_consistency(cid, a, b, cache)\n', '    pass\n'),
    ('A-111: the counts replace the printed value of their record', 'facts.py', '        own = f.fv.interval()\n        p = f.count_point()\n', '        p = f.count_point()\n        own = f.fv.interval() if p is None else nm.Interval(p, True, p, True)\n'),
    ('A-112: the statistic is checked against the bound record only', 'evidence.py', '        biv = bound.interval() if agg.empty else agg.interval\n', '        biv = bound.interval()\n'),
    ('A-112: the aggregate class is the bound record only', 'evidence.py', '    return [g for g in a if g is bound or (g.family == bound.family and g.measure == bound.measure\n', '    return [g for g in a if g is bound or False and (g.family == bound.family and g.measure == bound.measure\n'),
    ('A-113: the cited primary is the named record only', 'evidence.py', '            primaries = [g for g in pool if g is target or (', '            primaries = [g for g in pool if g is target or False and ('),
    ('A-114: the boundary needs a lattice', 'facts.py', '        elif den is not None and ks is not None and ks[1] - ks[0] <= 1:\n            self.values', '        elif False:\n            self.values'),
    ('A-114: the boundary ignores a point value', 'facts.py', '        elif self.point is not None:\n            self.values = (self.point,)\n', '        elif False:\n            self.values = (self.point,)\n'),
    ('A-114: a recomputed statistic on an end is not held', 'evidence.py', '                if verdict == "confirmed" and factlib.boundary_only(values, own):', '                if False:'),
    ('A-115: a precision denominator is taken for the evaluated items', 'facts.py', '        items = next(iter(nevals)) if nevals else None\n        if den is None and items is not None:', '        items = den if den is not None else (next(iter(nevals)) if nevals else None)\n        if den is None and items is not None:'),
    ('A-115: the sample size is the metric denominator', 'evidence.py', '    dens = sorted({factlib.feasible(c).items for c in classes} - {None})', '    dens = sorted({factlib.feasible(c).den for c in classes} - {None})'),
    ('A-116: a correction must name a current version', 'evidence.py', '                elif nxt is None and (cn[0], cn[1]) == (tn[0], tn[1]):', '                elif nxt is None and ((cn[0], cn[1]) == (tn[0], tn[1]) or cn not in live):'),
    ('A-117: a run of unknown seed is no run', 'evidence.py', '        return sum(max(1, _max_matching(', '        return sum(max(0, _max_matching('),
    ('A-118: the case-wide checks pass without a record', 'evaluate.py', '        rec = case_checks.get(name) if case_wide else records.get(name)\n', '        rec = "evaluated" if case_wide else records.get(name)\n'),
    ('A-118: a check that did not run is a pass', 'evaluate.py', '        elif rec is None or mine or not isinstance(rec, str) or rec.startswith("not_evaluated"):', '        elif rec is None or mine or not isinstance(rec, str):'),
    ('A-119: an aggregate observation may have two numbers of runs', 'facts.py', '    if len({f.k for f in records}) > 1:\n', '    if False:\n'),
    ('A-119: the sentence does not say registered runs', 'render.py', '    own = role == "own_experiment"\n', '    own = False\n'),
    # A-130 (fifth audit): back from the diagnostic-only list: a cited primary of another split is not in A, so nothing else checks it
    ('A-96: a cited primary is not checked on its own', 'evidence.py', '                out += [dict(r, subject=cid, detail="cited primary: " + r["detail"]) for r in fact_consistency(g, cid)]', '                pass'),
    ('A-120: a literature group crosses sources', 'evidence.py', '    return (sx["study_id"], sx["source_version"]) == (sy["study_id"], sy["source_version"])', '    return True'),
    ('A-120: a literature only result or preselection is accepted', 'evidence.py', '    elif bound.kind == "S" and selection in ("only_result", "preselected_run"):', '    elif False:'),
    ('A-121: a true value is compared by the bound record only', 'evidence.py', '    values = observation_values(a)\n', '    values = {}\n'),
    ('A-121: two lattices meet wherever their hulls meet', 'facts.py', '    if ks is None:\n        return False\n    if not bounds or g <= min(bounds):', '    if False:\n        return False\n    if not bounds or g <= min(bounds):'),
    ('A-122: the joint boundary of a citation and its primary is ignored', 'evidence.py', '            elif joint is not None and joint.boundary and problem is None:', '            elif False:'),
    ('A-123: counts make the printed resolution of a source finer', 'facts.py', '    if f.fv.exactness != "rounded":\n        return None\n    return f.fv.step', '    if f.fv.exactness != "rounded" or f.d["observed_counts"] is not None:\n        return None\n    return f.fv.step'),
    ('A-124: a correction path may reach another observation', 'evidence.py', '        if crossed and cur[2] != n[2] and cur not in trail:', '        if False:'),
    ('A-125: n_eval is not a bound of the precision denominator', 'evidence.py', '        if not nm.ratio_possible(f.fv.interval(), n):\n            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: no ratio', '        if False:\n            out.append(_r("numeric_fact_inconsistent", claim_id, f"{f.eid}/{f.id}: no ratio'),
    ('A-125: the smallest denominator ignores the open ends', 'numeric.py', '    if hi is None or c < hi or (c == hi and hi_in):', '    if hi is None or c <= hi:'),
    ('A-126: a 0 or 100 display of an own measured value is not checked', 'evidence.py', '        if not fe.empty and shown == 0 and fe.interval.lo > 0:', '        if False:'),
    ('A-127: the success range is clipped before the ends are used', 'numeric.py', '    k_lo, k_hi = max(k_lo, 0), min(k_hi, n)\n    return (k_lo, k_hi) if k_lo <= k_hi else None', '    k_lo, k_hi = max(k_lo, 0), min(k_hi, n, k_lo + 1)\n    return (k_lo, k_hi) if k_lo <= k_hi else None'),
    ('A-128: a lineage that contradicts the register is a register pass', 'evaluate.py', '            mine += [r for r in reasons if r["code"] == "lineage_inconsistent" and (r.get("refs") or {}).get("register")]', '            pass'),
    ('A-129: a required unknown check is hidden by other reasons', 'evaluate.py', '            if not own and not cause:\n', '            if not own and not cause and not ordered:\n'),
    # sixth audit (A-131 .. A-137)
    ('A-131: a ratio is possible whatever its denominator', 'numeric.py', '    return q is not None and q <= max_den', '    return q is not None'),
    ('A-131: a point ratio is decided by the integer search limit', 'numeric.py', '    v = _simplest(clipped.lo, clipped.lo_in, clipped.hi, clipped.hi_in)\n    if v.denominator > max_den:', '    v = _simplest(clipped.lo, clipped.lo_in, clipped.hi, clipped.hi_in)\n    if v.denominator > max_den and max_den < RATIO_SEARCH_LIMIT:'),
    ('A-131: an undecided citation is a pass', 'evidence.py', '        elif _equal(f, target) is None:', '        elif False:'),
    ('A-131: an undecided pair is taken as different', 'evidence.py', '    return _equal(a, b, values) is not True', '    return _equal(a, b, values) is False'),
    ('A-131: an undecided comparison is a pass for the same value', 'evidence.py', '                    elif _equal(f, g, values) is not True:', '                    elif _equal(f, g, values) is False:'),
    ('A-132: a free denominator is not a constraint of the comparison', 'facts.py', '        return True if not bounds else (min_den := nm.min_denominator(common)) is not None and min_den <= min(bounds)', '        return True'),
    ('A-132: the at most two values of a ratio are not compared', 'facts.py', '    listed = [fe for fe in fes if fe.values is not None and not fe.lattice]', '    listed = []'),
    ('A-132: the values of a ratio of a free denominator are not narrowed', 'facts.py', '            exact_values = nm.ratio_values(interval, ratio_n)', '            exact_values = None'),
    ('A-132: a value is held with any denominator', 'facts.py', '    return fe.ratio_n is None or v.denominator <= fe.ratio_n', '    return True'),
    ('A-132: a lattice and a ratio meet wherever the lattice does', 'facts.py', '    if not bounds or g <= min(bounds):', '    if True:'),
    ('A-132: the ratio set does not keep its bound', 'facts.py', '            return Feasible(interval=iv, items=items, records=records, ratio_n=items)', '            return Feasible(interval=iv, items=items, records=records)'),
    ('A-132: the Farey neighbour is taken above only', 'numeric.py', '    for side in (-1, 1):\n        cur = v', '    for side in (1,):\n        cur = v'),
    ('A-133: the same printed value of two unknown observations is one observation', 'evidence.py', '                    elif _equal(f, g, values) is not True:', '                    elif False:'),
    ('A-134: the 0 or 100 display ignores the values of the constituent runs', 'evidence.py', '        fe = aggregate_feasible(factlib.feasible(records), records, pool)', '        fe = factlib.feasible(records)'),
    ('A-134: an aggregate is narrowed without the exact number of runs', 'evidence.py', '    if not classes or run_count(classes, rep.k)[0] != "ok":\n        return "none", fe\n    runs = ', '    if not classes:\n        return "none", fe\n    runs = '),
    ('A-134: the recomputed values are not kept', 'evidence.py', '    return "narrowed", factlib.Feasible(interval=fe.interval, items=fe.items, records=cls, given_values=vals)', '    return "none", fe'),
    ('A-134: the median is narrowed like the mean only', 'evidence.py', '    if fe.empty or rep.kind != "E" or rep.d["aggregation"] not in ("mean", "median", "max", "min") or rep.group_id is None or rep.k is None:\n        return "none", fe', '    if fe.empty or rep.kind != "E" or rep.d["aggregation"] not in ("mean", "max", "min") or rep.group_id is None or rep.k is None:\n        return "none", fe'),
    ('A-135: the later checks compare the printed aggregate only', 'evidence.py', '            fe = aggregate_feasible(factlib.feasible(cls), cls, a)', '            fe = factlib.feasible(cls)'),
    ('A-135: a set of given values keeps the printed interval', 'facts.py', '            interval = self.interval = nm.Interval(min(given_values), True, max(given_values), True)', '            pass'),
    ('A-136: the omission line has a code of its own', 'evidence.py', '        out.append(_r(code, cid, f"... and {len(targets)} more related record finding(s) of {code}", more=len(targets), targets=len(set(targets))))', '        out.append(_r("numeric_fact_inconsistent", cid, f"... and {len(targets)} more related record finding(s) of {code}", more=len(targets), targets=len(set(targets))))'),
    ('A-136: the cap counts all codes together', 'evidence.py', '        n = seen[r["code"]] = seen.get(r["code"], 0) + 1', '        n = seen[r["code"]] = len(out) + 1'),
    ('A-136: the omitted findings are not counted', 'evidence.py', '            omitted.setdefault(r["code"], []).append(tuple(r.get("refs", {}).get("fact", ())))', '            omitted.setdefault(r["code"], []).append(())'),
    ('A-136: the omission line is dropped', 'evidence.py', '    for code in sorted(omitted):\n        targets = omitted[code]', '    for code in sorted(omitted)[:0]:\n        targets = omitted[code]'),
    ('A-137: every reason of the claim explains an unknown check', 'evaluate.py', '            cause = [r for r in ordered if r["subject"] == cid and r["code"] in vocab.DIRECT_CAUSES.get(name, ())]', '            cause = [r for r in ordered if r["subject"] == cid and vocab.REASONS[r["code"]][1] in CAUSE_FAMILIES]'),
    ('A-137: a retired source does not explain an unknown check', 'vocab.py', '_SOURCE_CAUSES = ("numeric_source_not_found", "numeric_binding_missing", "numeric_source_retired")', '_SOURCE_CAUSES = ("numeric_source_not_found", "numeric_binding_missing")'),
    ('A-137: an unrenderable sentence does not explain an unknown check', 'vocab.py', '_TEMPLATE_CAUSES = ("unsupported_template", "template_incomplete", "template_slot_invalid", "render_mismatch", "claim_template_mismatch",\n                    "unsupported_free_text")', '_TEMPLATE_CAUSES = ()'),
    ('A-131: the smallest denominator takes an open lower end', 'numeric.py', '    if lo_in and lo == n:\n        return Fraction(n)', '    if lo == n:\n        return Fraction(n)'),
    ('A-138: the mean constraint is kept only for at most two candidate values', 'evidence.py', '    if lat is not None:\n        # A-138', '    if lat is not None and lat[2] - lat[1] <= 1:\n        # A-138'),
    ('A-138: the mean constraint is kept only for at most two runs', 'evidence.py', '    if lat is not None:\n        # A-138', '    if lat is not None and len(runs) <= 2:\n        # A-138'),
    ('A-138: the lattice of a mean is widened to its range', 'evidence.py', 'return "narrowed", factlib.Feasible(interval=hull, den=total, ks=ks, items=fe.items, records=cls)', 'return "narrowed", factlib.Feasible(interval=hull, items=fe.items, records=cls)'),
    ('A-138: the lattice of a mean has the denominator of one run', 'evidence.py', '    return len(runs) * runs[0].den, sum(r.ks[0] for r in runs), sum(r.ks[1] for r in runs)', '    return runs[0].den, sum(r.ks[0] for r in runs), sum(r.ks[1] for r in runs)'),
    ('A-138: the highest sum of a mean is the highest run only', 'evidence.py', 'sum(r.ks[1] for r in runs)\n\n\ndef components', 'max(r.ks[1] for r in runs)\n\n\ndef components'),
    ('A-138: the lowest sum of a mean is the lowest run only', 'evidence.py', 'len(runs) * runs[0].den, sum(r.ks[0] for r in runs), sum(', 'len(runs) * runs[0].den, min(r.ks[0] for r in runs), sum('),
    ('A-138: the lattice of a mean ignores the reported constraint', 'evidence.py', '        ks = (max(lo_sum, kr[0]), min(hi_sum, kr[1]))', '        ks = (lo_sum, hi_sum)'),
    ('A-138: a reported constraint outside the sums does not fall back', 'evidence.py', '        if kr is None or kr[1] < lo_sum or kr[0] > hi_sum:\n            return "impossible", None', '        if kr is None:\n            return "none", fe'),
    ('A-138: the means of runs over different numbers of items are lattices', 'evidence.py', ' or len({r.den for r in runs}) != 1:', ':'),
    ('A-138: a median is a lattice of its runs', 'evidence.py', 'if aggregation != "mean" or not runs', 'if aggregation not in ("mean", "median") or not runs'),
    ('A-138: a run without a lattice takes part in the mean lattice', 'evidence.py', 'any(r.empty or not r.lattice for r in runs)', 'any(r.empty for r in runs)'),
    ('A-139: the hull of a mean is the reported interval', 'evidence.py', '        hull = nm.Interval(Fraction(ks[0], total), True, Fraction(ks[1], total), True)', '        hull = fe.interval'),
    ('A-140: the common value of the competing observations is not asked', 'evidence.py', '    return factlib.can_all_equal(fes) is not True', '    return False'),
    ('A-140: the competing observations are compared with the bound one only', 'evidence.py', '    return factlib.can_all_equal(fes) is not True', '    return any(factlib.can_be_equal(fes[0], f) is not True for f in fes[1:])'),
    ('A-140: an undecided common value is a pass', 'evidence.py', '    return factlib.can_all_equal(fes) is not True', '    return factlib.can_all_equal(fes) is False'),
    ('A-140: the intersection of the intervals is of the first and the last observation', 'facts.py', '        common = common.intersection(fe.interval) if common is not None else None', '        common = fes[0].interval.intersection(fe.interval)'),
    ('A-140: the common lattice uses the first two denominators', 'facts.py', '    g = math.gcd(*lattices)\n    ks = nm.success_range(common, g)', '    g = math.gcd(*lattices[:2])\n    ks = nm.success_range(common, g)'),
    ('A-140: a listed value must be held by one observation only', 'facts.py', 'return any(all(can_hold(fe, v) for fe in fes) for v in listed[0].values if common.contains(v))', 'return any(can_hold(listed[0], v) for v in listed[0].values if common.contains(v))'),
    ('A-140: a ratio bound is the largest, not the smallest', 'facts.py', '    limit = min(bounds)', '    limit = max(bounds)'),
    ('A-140: an empty observation takes part in the common value', 'facts.py', '    fes = [f for f in fes if not f.empty]\n    if len(fes) < 2:', '    if len(fes) < 2 or any(f.empty for f in fes):'),
    ('A-140: three observations are not compared jointly', 'facts.py', '    if len(fes) < 2:\n        return True\n    common = fes[0]', '    if len(fes) < 2 or len(fes) > 2:\n        return True\n    common = fes[0]'),
    ('A-140: no selection is not tested for a common value', 'evidence.py', '    elif others and jointly_differ(bound, others, values):    # A-140: each meets', '    elif False:    # A-140: each meets'),
    ('A-140: a preselection lifts the hold for a set without a common value', 'evidence.py', '        if differing or ent or (others and jointly_differ(bound, others, values)):\n            out.append(_r("numeric_selection_undisclosed", cid, "a preselection', '        if differing:\n            out.append(_r("numeric_selection_undisclosed", cid, "a preselection'),
    ('A-140: a literature record without a common value is not a competitor', 'evidence.py', '        if not differing and others and jointly_differ(bound, others, values):\n            out.append(_r("numeric_competing_candidate", cid, f"{len(others)} other observation(s) cannot', '        if False:\n            out.append(_r("numeric_competing_candidate", cid, f"{len(others)} other observation(s) cannot'),
    ('A-140: a best of runs without a group does not test a common value', 'evidence.py', '        if not differing and others and jointly_differ(bound, others, values):         # A-140', '        if False:         # A-140'),
    ('A-140: the observations outside the group of a best of runs need no common value', 'evidence.py', '    if not outside and rest and jointly_differ(bound, rest, values):', '    if False:'),
    ('A-140: the runs of the group of a best of runs must share one value', 'evidence.py', '    rest = [g for g in others if id(g) not in in_group]', '    rest = list(others)'),
    ('A-140: the other statistics of a group statistic need no common value', 'evidence.py', '    if not differing and others and jointly_differ(bound, others, observed):        # A-140', '    if False:        # A-140'),
    ('A-141: a run id has priority over the protocol', 'facts.py', '        if ra["protocol_id"] != rb["protocol_id"]:\n            return "distinct"                                 # A-141', '        if ra["protocol_id"] != rb["protocol_id"] and ra["run_id"] != rb["run_id"]:\n            return "distinct"                                 # A-141'),
    ('A-141: the lower bound of runs is the largest per-protocol bound', 'evidence.py', '        return sum(max(1, _max_matching([(r.d["run"]["run_id"]', '        return max(max(1, _max_matching([(r.d["run"]["run_id"]'),
    ('A-141: the lower bound of runs is one matching over all protocols', 'evidence.py', '            by_protocol.setdefault(c[0].d["run"]["protocol_id"], []).append(c[0])', '            by_protocol.setdefault(0, []).append(c[0])'),
    ('A-141: the lower bound of runs counts a protocol once', 'evidence.py', '                   for rs in by_protocol.values())', '                   for rs in by_protocol.values()) if False else len(by_protocol)'),
    # eighth audit (A-142 .. A-149)
    ('A-146: every retirement removes the record from the relevant set', 'evidence.py', '        if compatible or (f.kind == "S" and reason == "withdrawn_by_source"):', '        if True:'),
    ('A-146: a retirement of a self-experiment record as withdrawn by the source is accepted', 'evidence.py', '(f.kind == "S" and reason == "withdrawn_by_source")', 'reason == "withdrawn_by_source"'),
    ('A-146: a literature source withdrawn by its source stays in the set', 'evidence.py', 'if compatible or (f.kind == "S" and reason == "withdrawn_by_source"):', 'if compatible:'),
    ('A-146: a record retired too can confirm a duplicate', 'evidence.py', 'peers = [g for g in facts if g is not f and (g.eid, g.id) not in retired and g.family', 'peers = [g for g in facts if g is not f and g.family'),
    ('A-146: an unknown identity confirms a duplicate', 'evidence.py', '        if compatible or (f.kind', '        if compatible or "unknown" in relations or (f.kind'),
    ('A-146: a retired bound fact is bound again when it stays in the set', 'evidence.py', '                                         and (f.eid, f.id) not in retired), None)', '                                         ), None)'),
    ('A-146: a same-observation record with an incompatible value is removed as a duplicate', 'evidence.py', 'whole = factlib.feasible(live), factlib.feasible(live + [f])', 'whole = factlib.feasible(live), factlib.feasible(live)'),
    ('A-146: a same-observation record with a conflicting value counts as compatible', 'evidence.py', '_shape(whole) != _shape(with_live)', '_shape(whole) != _shape(with_live) and whole.den is None'),
    ('A-146: a duplicate registration of a distinct run is not reported', 'evidence.py', 'if reason == "duplicate_registration" and relations and all(r == "distinct" for r in relations):', 'if False:'),
    ('A-150: a retired record that is no longer a current fact is not looked at', 'evidence.py', '        if x["kind"] != "retired" or n in current_nodes or ((n[0], n[1]) in present and (n[0], n[1]) not in shielded):', '        if True:'),
    ('A-150: the retirement of an absent record is held for every core key', 'evidence.py', '        if u["core"] == core_dict(core):', '        if True:'),
    ('A-150: the retirement of an absent record is held for no claim', 'evidence.py', '        if u["core"] == core_dict(core):', '        if False:'),
    ('A-150: an absent record is never a true duplicate by its digests', 'evidence.py', '        if (n[4], n[2], n[3]) in live_digests:', '        if False:'),
    ('A-150: an absent record of the same observation with another value is a duplicate', 'evidence.py', '        if (n[4], n[2], n[3]) in live_digests:', '        if (n[4], n[2]) in {k[:2] for k in live_digests}:'),
    ('A-156: the current element kind S certifies a vanished record withdrawn by its source (the A-150 behaviour)', 'evidence.py', '        unverified.append(dict(eid=n[0]', '        if x.get("reason") == "withdrawn_by_source" and elements.get(n[0], {}).get("kind") == "S":\n            continue\n        unverified.append(dict(eid=n[0]'),
    ('A-156: the current kind of the element, E or S, certifies a vanished record withdrawn by its source', 'evidence.py', '        unverified.append(dict(eid=n[0]', '        if x.get("reason") == "withdrawn_by_source" and elements.get(n[0], {}).get("kind") in ("E", "S"):\n            continue\n        unverified.append(dict(eid=n[0]'),
    ('A-156: the current element kind S certifies a vanished record whatever the reason of its retirement', 'evidence.py', '        unverified.append(dict(eid=n[0]', '        if elements.get(n[0], {}).get("kind") == "S":\n            continue\n        unverified.append(dict(eid=n[0]'),
    ('A-150: the retirement of a record that is still a current fact is held as an absent one', 'evidence.py', '((n[0], n[1]) in present and', '((n[0], n[1]) in set() and'),
    ('A-142: an unknown identity hides the conflict of two other observations', 'evidence.py', '    skipped = set(skip)\n    return [g for g', '    skipped = set(skip)\n    return [] and [g for g'),
    ('A-142: no conflict is recorded between two other observations', 'evidence.py', 'if factlib.observation_relation(x, y) == "distinct" and _differs(x, y, values):', 'if False:'),
    ('A-142: the none selection ignores the entangled records', 'evidence.py', '    elif ent:                                                 # A-142', '    elif False:                                               # A-142'),
    ('A-142: a preselected run ignores the entangled records', 'evidence.py', 'if differing or ent or (others and jointly_differ(bound, others, values)):', 'if differing or (others and jointly_differ(bound, others, values)):'),
    ('A-145: the hidden condition is compared with the bound record only', 'evidence.py', '(_differs(bound, g, values) or joint_with(bound, required, g, values)', '(_differs(bound, g, values) or False'),
    ('A-145: the set that must agree is never asked with the other condition', 'evidence.py', '    return factlib.can_all_equal(fes) is True and factlib.can_all_equal(fes + [fe(g)]) is not True', '    return False'),
    ('A-145: the set that must agree is the bound record only', 'evidence.py', '    fes = [fe(x) for x in [bound] + list(others)]\n    return factlib.can_all_equal(fes) is True', '    fes = [fe(x) for x in [bound]]\n    return factlib.can_all_equal(fes) is True'),
    ('A-143: an impossible aggregate is not reported when it is not bound', 'evidence.py', '            if aggregate_state(factlib.feasible(cls), cls, a)[0] == "impossible":', '            if False:'),
    ('A-143: an empty intersection of the recomputed and the reported value keeps the coarse value silently', 'evidence.py', '            return "impossible", None\n        ks = (max(lo_sum', '            return "none", fe\n        ks = (max(lo_sum'),
    ('A-143: a recomputed mean or median that is impossible is undecided', 'evidence.py', '        return ("impossible", None) if verdict == "impossible" else ("none", fe)', '        return "none", fe'),
    ('A-143: an aggregate with missing constituents is a contradiction', 'evidence.py', '    if not classes or run_count(classes, rep.k)[0] != "ok":\n        return "none", fe', '    if not classes:\n        return "none", fe'),
    ('A-144: the exact maximum or minimum of the runs is not recomputed', 'evidence.py', '    if rep.d["aggregation"] in ("max", "min"):\n        # A-144', '    if False:\n        # A-144'),
    ('A-144: the exact extreme is not narrowed to a point', 'evidence.py', 'records=cls, given_values=[stat])', 'records=cls)'),
    ('A-147: best_of_runs runs on a bound aggregate', 'evidence.py', '    if selection == "best_of_runs" and bound.d["aggregation"] != "single":\n', '    if False:\n'),
    ('A-147: a group statistic runs on a bound single run', 'evidence.py', '    elif selection == "group_statistic" and (bound.d["aggregation"] == "single" or', '    elif False and (bound.d["aggregation"] == "single" or'),
    ('A-147: a method that does not fit is reported as not evaluated but still run', 'evidence.py', '    if misfit is not None:\n        record["selection"] = "not_evaluated: " + misfit\n    elif bound.kind', '    if misfit is not None:\n        record["selection"] = "not_evaluated: " + misfit\n    if bound.kind'),
    ('A-148: the first record of a contradictory observation stands for its rank', 'evidence.py', 'if len(cls) == 1 else (None, None)', 'if True else (None, None)'),
    ('A-148: a run without a rank is not reported', 'evidence.py', '        if unranked:\n', '        if False:\n'),
    ('A-148: the records of an unranked run are listed in the order of the facts', 'evidence.py', '            names = sorted([g.eid, g.id, g.version] for g in c)\n', '            names = [[g.eid, g.id, g.version] for g in c]\n'),
    ('A-148: the constituent runs are compared although one has no rank', 'evidence.py', '        if any(iv is None for iv, _ in ivs):\n', '        if False:\n'),
    ('A-148: the references of a statistic are listed in the order of the facts', 'evidence.py', 'refs = dict(facts=sorted([g.eid, g.id, g.version] for g in cands))', 'refs = dict(facts=[[g.eid, g.id, g.version] for g in cands])'),
    ('A-151: a whole same observation without a value does not keep the retired record', 'evidence.py', 'if whole.empty or (not with_live.empty and', 'if (not with_live.empty and not whole.empty and'),
    ('A-152: a retirement that narrows the live records is accepted', 'evidence.py', '_shape(whole) != _shape(with_live)', 'False'),
    ('A-153: a retired primary kept in A for the competition is a usable primary', 'evidence.py', 'elif (target.eid, target.id) in ctx.retired:', 'elif (target.eid, target.id) in ctx.excluded:'),
    ('A-153: the usable records of a cited primary include the retired ones kept in A', 'evidence.py', 'pool = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.retired]', 'pool = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) not in ctx.excluded]'),
    ('A-153: the evaluator hands the kept set as the retired set of the literature check', 'evaluate.py', 'excluded=excluded, retired=retired, now=now,', 'excluded=excluded, retired=excluded, now=now,'),
    ('A-154: a conflict between two records of other conditions is never asked (nor as a set)', 'evidence.py', '                                                or (cross_fail and id(g) in cross_ids)\n                                                or any(h is not g and another(g, h) and _equal(g, h, values) is False', '                                                or any(h is not g and another(g, h) and False'),
    ('A-154: the records of other conditions that could conflict are never collected (nor as a set)', 'evidence.py', '                                                or (cross_fail and id(g) in cross_ids)\n                                                or any(h is not g and another(g, h) and _equal(g, h, values) is False\n                                                       for h in shown_apart)):', '                                                or any(False for h in [])):'),
    ('A-154: a conflict with a record that is not different from the bound one in an unshown condition counts', 'evidence.py', 'and g.what == bound.what and hidden_of[id(g)] and not clear(g)]', 'and g.what == bound.what and not clear(g)]'),
    ('A-155: an earlier retired node of an ID whose present record is retired too is not looked at', 'evidence.py', '(n[0], n[1]) not in shielded):', 'True):'),
    ('A-155: the retirement of the present record excuses the reuse of a retired ID', 'evidence.py', '        if reused:\n', '        if reused and not (now_fact is not None and fact_node(now_fact) in valid):\n'),
    ('A-155: a retired node that is a current fact is held as an absent one', 'evidence.py', 'or n in current_nodes or ((n[0]', 'or ((n[0]'),
    ('A-155: no present record shields an earlier retired node of its ID, a live one included', 'evidence.py', 'if fact_node(f) in valid and valid[fact_node(f)]["kind"] == "retired"}\n    for n, x in', 'if False}\n    for n, x in'),
    ('A-142: the group runs are not left out of the entangled records of the best_of_runs check', 'evidence.py', '        ent = entangled_of(in_group)', '        ent = entangled_of()'),
    ('A-102: two n_eval of one observation are accepted', 'facts.py', '        if len(nevals) > 1:\n            return Feasible(True, f"the records of the observation give {sorted(nevals)} evaluated items")\n        if any(', '        if False:\n            return Feasible(True, f"the records of the observation give {sorted(nevals)} evaluated items")\n        if any('),
    ('A-157: the retirement candidates of one observation are judged one by one, not together with the live records', 'evidence.py', '            if compatible and mates:', '            if False and mates:'),
    ('A-157: the n_eval a retired record carries is lost against the n_eval of another observation', 'evidence.py', '            if compatible and not with_live.empty and with_live.items is None and joint.items is not None:', '            if False:'),
    ('A-161: the other observations of the n_eval comparison leave out the retired records (several retirements drop the counts)', 'evidence.py', '                pool = [g for g in facts if g is not f and g.family == f.family and list(g.core) == list(f.core) and g.measure == f.measure]', '                pool = [g for g in facts if g is not f and (g.eid, g.id) not in retired and g.family == f.family and list(g.core) == list(f.core) and g.measure == f.measure]'),
    ('A-158: a retired record that puts the value on an end of a nearest_unspecified interval is retired without the boundary check', 'evidence.py', '            if compatible and not with_live.empty and not with_live.boundary and (whole.boundary or joint.boundary):', '            if False:'),
    ('A-158: the boundary of the retirement candidates taken together is not looked at', 'evidence.py', 'and (whole.boundary or joint.boundary):', 'and whole.boundary:'),
    ('A-169: joint.items replaced by whole.items (the evaluated items of the retirement candidates taken together are not those of one record)', 'evidence.py', 'with_live.items is None and joint.items is not None:', 'with_live.items is None and whole.items is not None:'),
    ('A-162: the boundary the recomputed aggregate finds on a retired record is dropped by the retirement', 'evidence.py', '            if aggregate_feasible(joint, live + [f] + mates, pool_all).boundary and not aggregate_feasible(with_live, live, pool_now).boundary:', '            if False:'),
    ('A-162: the recomputed aggregate of the retirement candidates is judged without the registered runs', 'evidence.py', '            pool_all = pool_now + [g for g in [f] + mates if (g.eid, g.id) not in ids]', '            pool_all = [f] + mates'),
    ('A-165: the constituent runs of the aggregate leave out every retired record, also the ones that stay in A', 'evidence.py', '        pool_now = [g for g in facts if (g.eid, g.id) not in excluded]', '        pool_now = [g for g in facts if (g.eid, g.id) not in retired]'),
    ('A-166: the joint constraints of a citation and its cited primary leave out the retired records of the same observation', 'evidence.py', '            kept = [g for g in ctx.fact_by_ref.values() if (g.eid, g.id) in ctx.constraining and _fits_own(g)]', '            kept = []'),
    ('A-166: a retired literature record withdrawn by its source still constrains the observation', 'evidence.py', '                    and not (f.kind == "S" and valid[fact_node(f)].get("reason") == "withdrawn_by_source")}', '                    }'),
    ('A-166: a formally corrected record still constrains the observation like a retirement', 'evidence.py', 'if (f.eid, f.id) in retired and valid[fact_node(f)]["kind"] == "retired"\n', 'if (f.eid, f.id) in retired\n'),
    ('A-167: a conflict between a record of unknown identity and a record of another condition is not looked for', 'evidence.py', 'or joint_with(bound, required, g, values) or unknown_conflict(g)\n', 'or joint_with(bound, required, g, values)\n'),
    ('A-167: the runs of a disclosed group count as records of unknown identity next to the condition conflict', 'evidence.py', 'h.measure == bound.measure and id(h) not in in_group\n', 'h.measure == bound.measure\n'),
    ('A-167: only records of known distinct identity are looked at next to the condition conflict', 'evidence.py', '                   and factlib.observation_relation(bound, h) == "unknown"]\n', '                   and factlib.observation_relation(bound, h) == "distinct"]\n'),
    ('A-168: a condition the sentence states and the record does not confirm is called unshown', 'evidence.py', 'unshown = [c for c in hidden if c not in stated]\n', 'unshown = list(hidden)\n'),
    ('A-168: a condition the sentence states and the record does not confirm is not told at all', 'evidence.py', 'unconfirmed = [c for c in hidden if c in stated]\n', 'unconfirmed = []\n'),
    ('A-168: the hold of a vanished retired record drops the literature guidance', 'evidence.py', 'keep the "\n                          "original literature record there)', 'keep the "\n                          "original record there)'),
    ('A-170: an aggregate that is not bound never reports its rounding boundary', 'evidence.py', '            elif aggregate_boundary(cls, a):', '            elif False:'),
    ('A-170: the boundary of the recomputed mean or median of an aggregate is not looked for', 'evidence.py', '    return verdict == "confirmed" and factlib.boundary_only(values, cls)', '    return False'),
    ('A-170: the boundary of a maximum or minimum of registered runs is not looked for', 'evidence.py', '        return fe.interval.contains(stat) and factlib.boundary_only((stat,), cls)', '        return False'),
    ('A-170: the boundary of an aggregate is looked for without the registered number of constituent runs', 'evidence.py', '    if not classes or run_count(classes, rep.k)[0] != "ok":\n        return False', '    if not classes:\n        return False'),
    ('A-170: the boundary of the bound aggregate is reported a second time by the related-set check', 'evidence.py', 'for cls, agg in rounded if not_checked_here(cls)])', 'for cls, agg in rounded])'),
    ('A-171: the cited primary of another record of the same observation is never looked for', 'evidence.py', '        named[(t.eid, t.id)] = t\n', '        pass\n'),
    ('A-171: the records of the observation that are only retired do not name a primary', 'evidence.py', '    mates = [g for g in usable + standing if g is not f and g.kind == "S"', '    mates = [g for g in usable if g is not f and g.kind == "S"'),
    ('A-171: a record withdrawn by its source or formally corrected still names a primary', 'evidence.py', '(g.eid, g.id) in ctx.constraining and fits_alone(g)]', '(g.eid, g.id) in ctx.retired and fits_alone(g)]'),
    ('A-171: a retired primary named by another record is used', 'evidence.py', 'or (t.eid, t.id) in ctx.retired or t.eid not in reach or t.what != f.what', 'or t.eid not in reach or t.what != f.what'),
    ('A-171: a primary named by another record that is not cited is used', 'evidence.py', '(t.eid, t.id) in ctx.retired or t.eid not in reach or t.what', '(t.eid, t.id) in ctx.retired or t.what'),
    ('A-171: a primary named by another record that measures something else is used', 'evidence.py', 'or t.what != f.what or any(t.cond(k) != f.cond(k) for k in factlib.CONDITION_KEYS)\n                or _equal(f, t) is None):', '\n                or _equal(f, t) is None):'),
    ('A-171: the contradiction with the primary named by another record is not reported', 'evidence.py', '        if joint.empty:\n            if base and', '        if joint.empty and False:\n            if base and'),
    ('A-171: the rounding boundary with the primary named by another record is not reported', 'evidence.py', '        elif joint.boundary and not factlib.feasible(citations + [g for g in base', '        elif False and not factlib.feasible(citations + [g for g in base'),
    ("A-171: the primary named by another record is looked for without the citation's own mates (its observation is just the bound record)", 'evidence.py', '    citations = [g for g in usable + standing if g is f or one_observation(f, g)]\n    citations = list(dict.fromkeys(citations))', '    citations = [f]'),
    ('A-171: the printing of the primary named by another record limits the bound record', 'evidence.py', '        elif joint.boundary and not factlib.feasible(citations + [g for g in base', '        mine, finer = factlib.resolution_step(f), factlib.resolution_step(t)\n        if finer is not None and (mine is None or mine < finer):\n            out.append(_r("numeric_source_unverified", cid, "finer than the primary named by another record", cited=cited, fact=[f.eid, f.id]))\n        elif joint.boundary and not factlib.feasible(citations + [g for g in base'),
    ('A-172: the set of the records of other conditions is not taken together with the set that must agree', 'evidence.py', '                                                or (cross_fail and id(g) in cross_ids)', ''),
    ('A-172: a record of unknown identity is taken as a known other observation of the set', 'evidence.py', 'and id(g) not in in_group and factlib.observation_relation(bound, g) == "distinct"]', 'and id(g) not in in_group]'),
    ('A-172: a record of a condition the sentence clearly names otherwise is part of the set', 'evidence.py', 'g.what == bound.what and hidden_of.get(id(g)) and not clear(g)\n', 'g.what == bound.what and hidden_of.get(id(g))\n'),
    ('A-172: only the first record of another condition is taken with the set', 'evidence.py', 'base + [fe(g) for g in cross]) is not True', 'base + [fe(g) for g in cross[:1]]) is not True'),
    ('A-172: the set is checked even when the records that must agree cannot agree on their own', 'evidence.py', 'return bool(cross) and factlib.can_all_equal(base) is True and', 'return bool(cross) and'),
    ('A-173: a record replaced by a formal correction stays another observation of the comparison of the evaluated items', 'evidence.py', ' and not withdrawn(g) and not replaced_by_correction(g)]', ' and not withdrawn(g)]'),
    ('A-173: an ordinary retirement is taken as a record replaced by a formal correction', 'evidence.py', 'valid[n]["kind"] == "corrected" and terminal.get(n) == "active"', 'valid[n]["kind"] in ("corrected", "retired")'),
    ('A-173: a literature record withdrawn by its source is a candidate of the retirement of a mate', 'evidence.py', '                     and not withdrawn(g)\n', ''),
    ('A-173: an experiment record retired as withdrawn_by_source is taken as withdrawn by its source', 'evidence.py', 'return g.kind == "S" and (g.eid, g.id) in retired', 'return (g.eid, g.id) in retired'),
    ('A-173: every retirement of a literature record is taken as a withdrawal by its source', 'evidence.py', ' and valid[fact_node(g)].get("reason") == "withdrawn_by_source"\n', '\n'),
    ('A-174: the relation of observations is asked across different measurement conditions (the conflict with an unknown-identity record of the bound measure)', 'evidence.py', 'and another(g, h) for h in unknown_ids)', 'and factlib.observation_relation(g, h) == "distinct" for h in unknown_ids)'),
    ('A-174: the relation of observations is asked across different measurement conditions (two records of other conditions)', 'evidence.py', 'any(h is not g and another(g, h) and _equal(g, h, values) is False', 'any(h is not g and factlib.observation_relation(g, h) == "distinct" and _equal(g, h, values) is False'),
    ('A-174: only an observation that is not `same` is another one across conditions (the run, the seed and the protocol of the record of another condition)', 'evidence.py', 'another = lambda g, h: g.measure != h.measure or factlib.observation_relation(g, h) == "distinct"', 'another = lambda g, h: factlib.observation_relation(g, h) != "same"'),
    ('A-174: records of other conditions are other observations, but a distinct pair of one measure is no longer one', 'evidence.py', 'another = lambda g, h: g.measure != h.measure or factlib.observation_relation(g, h) == "distinct"', 'another = lambda g, h: g.measure != h.measure'),
    ('A-160: the reuse of a retired ID is looked for only while the fact is still a current fact', 'evidence.py', '        if reused:\n', '        if reused and now_fact is not None:\n'),
    ('A-160: the last retired node of the history counts as reused (a retirement with no later node)', 'evidence.py', 'enumerate(seq[:-1])', 'enumerate(seq)'),
    ('A-160: an unregistered current version is never added to the nodes of the history (the reuse after a retirement is missed)', 'evidence.py', '            seq.append(fact_node(now_fact))\n', '            pass\n'),
    ('A-163: a stated condition that another record leaves unknown or not applicable is exempt from the unreviewed conditions', 'evidence.py', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or c in stated)', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and c not in qualifiers'),
    ('A-163: a stated condition that another record leaves not applicable is exempt', 'evidence.py', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or c in stated)', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or (c in stated and g.cond(c)[0] != "not_applicable"))'),
    ('A-163: a stated condition that another record leaves unknown is exempt', 'evidence.py', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or c in stated)', 'unreviewed = lambda g, c: g.cond(c) != bound.cond(c) and (c not in qualifiers or (c in stated and g.cond(c)[0] != "unknown"))'),
    ('A-159: a condition the sentence states never makes a record clearly different', 'evidence.py', 'clear = lambda g: any(', 'clear = lambda g: False and any('),
    ('A-159: a record clearly other than the stated condition is reported for another unshown condition', 'evidence.py', 'if g is bound or g.family != bound.family or clear(g):', 'if g is bound or g.family != bound.family:'),
    ('A-159: a record clearly other than the stated condition still conflicts with the other records of other conditions', 'evidence.py', 'hidden_of[id(g)] and not clear(g)]', 'hidden_of[id(g)]]'),
    ('A-159: an unknown or inapplicable condition is a clear difference', 'evidence.py', 'g.cond(c)[0] == "value" and g.cond(c) != bound.cond(c) for c in stated', 'g.cond(c) != bound.cond(c) for c in stated'),
    ('A-159: only a stated dataset_version makes a record clearly different', 'evidence.py', 'stated = [c for c in qualifiers if c in factlib.CONDITION_KEYS and', 'stated = [c for c in qualifiers if c == "dataset_version" and'),
    ('A-159: a stated time_id does not make a record clearly different', 'evidence.py', 'stated = [c for c in qualifiers if c in factlib.CONDITION_KEYS and', 'stated = [c for c in qualifiers if c in factlib.CONDITION_KEYS and c != "time_id" and'),
    ('A-154: the records of other conditions are collected without the setting', 'evidence.py', 'hidden_of[id(g)] = [c for c in factlib.CONDITION_KEYS if unreviewed(g, c)', 'hidden_of[id(g)] = [c for c in factlib.CONDITION_KEYS if c != "setting" and unreviewed(g, c)'),
    ('A-154: the records of other conditions are collected without the time_id', 'evidence.py', 'hidden_of[id(g)] = [c for c in factlib.CONDITION_KEYS if unreviewed(g, c)', 'hidden_of[id(g)] = [c for c in factlib.CONDITION_KEYS if c != "time_id" and unreviewed(g, c)'),
    ('A-169: the aggregate check of a retirement is run for no kind-E aggregation but a mean', 'evidence.py', 'f.kind == "E" and f.d["aggregation"] in ("mean", "median", "min", "max"):', 'f.kind == "E" and f.d["aggregation"] == "mean":'),
    ('A-169: the aggregate check of a retirement is never run (the deferral is dropped)', 'evidence.py', 'f.kind == "E" and f.d["aggregation"] in ("mean", "median", "min", "max"):', 'False:'),
    ('A-166: a retired record that does not fit its own mates still constrains the observation of the citation and the primary', 'evidence.py', '(g.eid, g.id) in ctx.constraining and _fits_own(g)]', '(g.eid, g.id) in ctx.constraining]'),
]


# Mutants judged on FROZEN inputs: the inputs (approvals, signatures, registers, digests) are built by the unmutated tree; only the
# evaluator is mutated. A mutation of a function the fixtures also use (a digest, the signature core, a binding) is then seen, not followed.
# Mutants that the third audit found to change no stop reason because a second, deliberately kept rule gives the SAME code for the
# same inputs (the pair rule and the rule over the whole observation, A-101): they differ only in the diagnostics. They are not run as
# detections; they are listed here, counted separately ("diagnostic only") and must stay out of MUTANTS (tests below).
DIAGNOSTIC_ONLY = [
    # A-111 (fourth audit): the members are in the relevant set A, so related_consistency reports the same numeric_fact_inconsistent
    ("A-84: the members of a best_of selection are not checked on their own", "evidence.py",
     "    out += member_consistency(cid, cands, cache)\n    if bound.group_id is None:", "    if bound.group_id is None:"),
    ("A-84: the members of a group statistic are not checked on their own", "evidence.py",
     "    out += member_consistency(cid, cands, cache)\n    classes = observation_classes(cands)\n    k = bound.k", "    classes = observation_classes(cands)\n    k = bound.k"),
    ("A-87: the cited primary may have another value", "evidence.py", "        elif _equal(f, target) is False:", "        elif False:"),
    # A-133 (sixth audit): the observation values only add a second finding of the same code for a pair whose records conflict alone
    ('A-133: the unknown identity is judged without the values of the observations', 'evidence.py', '    values = observation_values(a) if any(len(g) > 1 for g in by_measure.values()) else {}', '    values = {}'),
    ('A-95: one observation may have two numbers of items', 'facts.py', 'if da is not None and db is not None and da != db:\n        return', 'if False:\n        return'),
    ('A-96: a citation may count other items than its primary', 'evidence.py', 'if da is not None and db is not None and da != db:\n                out.append(', 'if False:\n                out.append('),
]


FROZEN_MUTANTS = [
    ("frozen: the signed core includes the signature reference", "canon.py", 'core = {k: v for k, v in approval.items() if k != "signature_id"}', "core = dict(approval)"),
    ("frozen: the signed core keeps the order of the bound rows", "canon.py", 'core["bound"] = sorted(core["bound"], key=lambda b: (b["id"], b["version"], b["digest"]))', "pass"),
    ("frozen: the rules binding is dropped from the expected items", "approval.py", "items[rules_id] = ctx.digest[rules_id]", "pass"),
    ("frozen: the numeric bindings are not part of numeric:", "canon.py", '"numeric_bindings": rows,', '"numeric_bindings": [],'),
    ("frozen: the register rows are not part of the evidence set", "canon.py", '"register": sorted(', '"register": [] and sorted('),
    ("frozen: the facts are not part of the evidence set", "canon.py", '"facts": sorted([f.eid, f.id, f.digest] for f in facts),', '"facts": [],'),
    ("frozen: the span digest is not checked", "document.py", 'if span_digest(text[s["start"]:s["end"]]) != s["text_digest"]:', "if False:"),
    ("frozen: a claim without a span passes", "document.py", 'if span is None:\n            r("document_claim_text_missing"', 'if False:\n            r("document_claim_text_missing"'),
    ("frozen: the inventory is not part of the policy", "approval.py", 'for prefix in ("inventory:", "policy:"):', 'for prefix in ("policy:",):'),
    ("frozen: the claim digest ignores the attributes", "canon.py", 'return digest({k: v for k, v in claim.items() if k not in ("rendering", "numeric_bindings", "free_text_class")})',
     'return digest({k: v for k, v in claim.items() if k not in ("rendering", "numeric_bindings", "free_text_class", "attributes")})'),
    ("frozen A-98: an approval may predate the record it covers", "approval.py", '            return "after"\n', '            pass\n'),
    ("frozen A-101: the records of one observation are not satisfied together", "evidence.py", "            if fe.empty and len(cls) > 1:", "            if False:"),
    ("frozen A-121: a true value is compared by the bound record only", "evidence.py", "    values = observation_values(a)\n", "    values = None\n"),
    ("frozen A-125: n_eval is not a bound of the precision denominator", "evidence.py", "        if not nm.ratio_possible(f.fv.interval(), n):\n            out.append(_r(\"numeric_fact_inconsistent\", claim_id, f\"{f.eid}/{f.id}: no ratio", "        if False:\n            out.append(_r(\"numeric_fact_inconsistent\", claim_id, f\"{f.eid}/{f.id}: no ratio"),
    ("frozen A-126: a 0 or 100 display of an own measured value is not checked", "evidence.py", "        elif not fe.empty and shown == 1 and fe.interval.hi < 1:", "        elif False:"),
    ('frozen A-133: the same printed value of two unknown observations is one observation', 'evidence.py', '                    elif _equal(f, g, values) is not True:', '                    elif False:'),
    ('frozen A-134: the 0 or 100 display ignores the values of the constituent runs', 'evidence.py', '        fe = aggregate_feasible(factlib.feasible(records), records, pool)', '        fe = factlib.feasible(records)'),
    ('frozen A-135: the later checks compare the printed aggregate only', 'evidence.py', '            fe = aggregate_feasible(factlib.feasible(cls), cls, a)', '            fe = factlib.feasible(cls)'),
    ('frozen A-137: every reason of the claim explains an unknown check', 'evaluate.py', '            cause = [r for r in ordered if r["subject"] == cid and r["code"] in vocab.DIRECT_CAUSES.get(name, ())]', '            cause = [r for r in ordered if r["subject"] == cid and vocab.REASONS[r["code"]][1] in CAUSE_FAMILIES]'),
    ('frozen A-131: a ratio is possible whatever its denominator', 'numeric.py', '    return q is not None and q <= max_den', '    return q is not None'),
    ('frozen A-132: the values of a ratio of a free denominator are not narrowed', 'facts.py', '            exact_values = nm.ratio_values(interval, ratio_n)', '            exact_values = None'),
    ('frozen A-138: the lattice of a mean is widened to its range', 'evidence.py', 'return "narrowed", factlib.Feasible(interval=hull, den=total, ks=ks, items=fe.items, records=cls)', 'return "narrowed", factlib.Feasible(interval=hull, items=fe.items, records=cls)'),
    ('frozen A-138: the mean constraint is kept only for at most two candidate values', 'evidence.py', '    if lat is not None:\n        # A-138', '    if lat is not None and lat[2] - lat[1] <= 1:\n        # A-138'),
    ('frozen A-140: the common value of the competing observations is not asked', 'evidence.py', '    return factlib.can_all_equal(fes) is not True', '    return False'),
    ('frozen A-140: the competing observations are compared with the bound one only', 'evidence.py', '    return factlib.can_all_equal(fes) is not True', '    return any(factlib.can_be_equal(fes[0], f) is not True for f in fes[1:])'),
    ('frozen A-141: a run id has priority over the protocol', 'facts.py', '        if ra["protocol_id"] != rb["protocol_id"]:\n            return "distinct"                                 # A-141', '        if ra["protocol_id"] != rb["protocol_id"] and ra["run_id"] != rb["run_id"]:\n            return "distinct"                                 # A-141'),
    ('frozen A-141: the lower bound of runs is the largest per-protocol bound', 'evidence.py', '        return sum(max(1, _max_matching([(r.d["run"]["run_id"]', '        return max(max(1, _max_matching([(r.d["run"]["run_id"]'),
    ('frozen A-138: the mean constraint is kept only for at most two runs', 'evidence.py', '    if lat is not None:\n        # A-138', '    if lat is not None and len(runs) <= 2:\n        # A-138'),
]


def run_frozen(target, path):
    # only the comparison of the pre-generated inputs runs in a mutated tree (A-100.3); the build and coverage test is a normal test
    code = "import sys, unittest; sys.path.insert(0, '.'); unittest.main(module=None, argv=['x', 'tests.test_frozen.FrozenInputs.test_a_frozen_set_of_inputs_gets_the_verdicts_it_was_frozen_with'])"
    return run_python(["-c", code], cwd=target, env=child_env(REFEVAL_STANDALONE_CHILD="1", REFEVAL_FROZEN=path), timeout=mutantlog.mutant_timeout())


def run(target):
    """(done, timed_out) of the test modules run in the scratch copy."""
    return run_python(["-c", CODE], cwd=target, env=child_env(REFEVAL_STANDALONE_CHILD="1"), timeout=mutantlog.mutant_timeout())


def failing_tests(text):
    """The set of tests (and subtests) that the child run reported as failed or erroneous."""
    return set(re.findall(r"^(?:FAIL|ERROR): (.*)$", text or "", re.M))


def tests_run(text):
    ran = re.search(r"^Ran (\d+) tests? in", text or "", re.M)
    return int(ran.group(1)) if ran else None


def outcome(done, timed_out, baseline_count, baseline_failures=frozenset()):
    """Classify a child run: 'passed', 'detected' (new assertion failures only) or why it cannot count as a detection."""
    if timed_out:
        return "timeout"
    text = done.stderr
    ran = tests_run(text)
    if ran is None or ran < baseline_count:
        return "did_not_run_the_tests"
    if re.search(r"SyntaxError|ImportError|ModuleNotFoundError|_FailedTest", text):
        return "import_or_syntax_error"
    if done.returncode == 0:
        return "passed"
    summary = re.search(r"^FAILED \((.*)\)\s*$", text, re.M)
    if not summary or not re.fullmatch(r"failures=[1-9][0-9]*", summary.group(1)):
        return "errors_or_unrecognised_summary"
    if "AssertionError" not in text or re.search(r"^ERROR: ", text, re.M):
        return "not_an_assertion_failure"
    if not failing_tests(text) - set(baseline_failures):
        return "no_new_failure"                     # everything that failed also fails without the mutation
    return "detected"


def scratch(tmp):
    target = Path(tmp) / "reference"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return target


class MutantTable(unittest.TestCase):
    """A-100.2: the table itself. One replacement is one defect: a (file, old, new) triple is listed once; a mutation point is unique in
    the tree; the diagnostic-only mutants are kept out of the detections. Frozen mutants may repeat a normal one on purpose (they run
    against frozen inputs instead of fixtures); that overlap is counted separately."""

    def test_no_replacement_is_listed_twice(self):
        triples = [(f, o, n) for _, f, o, n in MUTANTS]
        self.assertEqual(len(triples), len(set(triples)))
        frozen = [(f, o, n) for _, f, o, n in FROZEN_MUTANTS]
        self.assertEqual(len(frozen), len(set(frozen)))
        names = [m[0] for m in MUTANTS + FROZEN_MUTANTS + DIAGNOSTIC_ONLY]
        self.assertEqual(len(names), len(set(names)))

    def test_every_mutation_point_is_unique_in_the_tree(self):
        for name, filename, old, new in MUTANTS + FROZEN_MUTANTS:
            with self.subTest(mutant=name):
                self.assertEqual((ROOT / "refeval" / filename).read_text(encoding="utf-8").count(old), 1)

    def test_diagnostic_only_mutants_are_not_counted_as_detections(self):
        self.assertFalse({(f, o, n) for _, f, o, n in DIAGNOSTIC_ONLY} & {(f, o, n) for _, f, o, n in MUTANTS})


class Mutants(unittest.TestCase):
    baseline_count = None

    @classmethod
    def setUpClass(cls):
        import os
        cls.inside = bool(os.environ.get("REFEVAL_STANDALONE_CHILD"))
        if cls.inside:
            return
        with tempfile.TemporaryDirectory() as tmp:
            cls.first = run(scratch(tmp))
        done, timed_out = cls.first
        cls.baseline_count = tests_run(done.stderr) if done else None
        cls.baseline_failures = failing_tests(done.stderr) if done else set()
        cls.baseline_state = outcome(done, timed_out, 1)

    def test_the_unmutated_copy_passes_completely_and_ran_every_test(self):
        if self.inside:
            self.skipTest("inside a child run")
        done, timed_out = self.first
        self.assertFalse(timed_out)
        self.assertEqual(self.baseline_state, "passed", "failing without any mutation: %s" % sorted(self.baseline_failures))
        self.assertEqual(self.baseline_failures, set())
        expected = unittest.defaultTestLoader.loadTestsFromNames(MODULES).countTestCases()
        self.assertEqual(self.baseline_count, expected, "the child run executed every test of the listed modules")
        self.assertGreater(expected, 100)

    def test_the_outcome_classifier_does_not_count_broken_runs_as_detections(self):
        class Done:
            def __init__(self, returncode, stderr):
                self.returncode, self.stderr = returncode, stderr
        ok = "FAIL: test_a (m.C.test_a)\nAssertionError: boom\nRan 120 tests in 1s\n\nFAILED (failures=3)\n"
        self.assertEqual(outcome(Done(1, ok), False, 100), "detected")
        self.assertEqual(outcome(None, True, 100), "timeout")
        self.assertEqual(outcome(Done(1, "ImportError: x\nRan 4 tests in 0s\nFAILED (errors=4)\n"), False, 100), "did_not_run_the_tests")
        self.assertEqual(outcome(Done(1, ok.replace("Ran 120", "Ran 130") + "SyntaxError: x\n"), False, 100), "import_or_syntax_error")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (errors=2)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "Ran 120 tests in 1s\nFAILED (failures=2, errors=1)\nAssertionError\n"), False, 100), "errors_or_unrecognised_summary")
        self.assertEqual(outcome(Done(1, "ERROR: t (m.C.t)\nRan 120 tests in 1s\nFAILED (failures=2)\nAssertionError\n"), False, 100), "not_an_assertion_failure")
        self.assertEqual(outcome(Done(0, "Ran 120 tests in 1s\nOK\n"), False, 100), "passed")
        self.assertEqual(outcome(Done(1, "Ran 3 tests in 0s\nFAILED (failures=3)\nAssertionError\n"), False, 100), "did_not_run_the_tests")

    def test_a_failure_that_also_exists_without_the_mutation_is_not_a_detection(self):
        class Done:
            returncode = 1
            stderr = "FAIL: test_a (m.C.test_a)\nAssertionError: x\nRan 120 tests in 1s\n\nFAILED (failures=1)\n"
        self.assertEqual(outcome(Done, False, 100, baseline_failures={"test_a (m.C.test_a)"}), "no_new_failure")
        self.assertEqual(outcome(Done, False, 100, baseline_failures=set()), "detected")
        self.assertEqual(outcome(Done, False, 100, baseline_failures={"other (m.C.other)"}), "detected")

    def test_a_dirty_baseline_is_reported_by_the_classifier_as_a_baseline_failure_not_a_detection(self):
        """The unmutated copy classified with the same function must say 'passed'; a failing one never says 'detected' for
        a mutant that fails nothing more (see no_new_failure above) and test_every_mutant refuses to run on a dirty baseline."""
        class Dirty:
            returncode = 1
            stderr = "FAIL: t (m.C.t)\nAssertionError\nRan 120 tests in 1s\nFAILED (failures=1)\n"
        self.assertNotEqual(outcome(Dirty, False, 100, baseline_failures={"t (m.C.t)"}), "detected")
        self.assertNotEqual(outcome(Dirty, False, 100), "passed")

    def test_mutants_judged_on_frozen_inputs_are_caught(self):
        """The inputs are frozen by the unmutated tree; the mutated evaluator only judges them (A-91, A-92)."""
        if self.inside:
            self.skipTest("inside a child run")
        import concurrent.futures
        import os
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "frozen.json")
            done, timed_out = run_python(["-c", "import sys; sys.path.insert(0, '.'); from tests import frozen; print(frozen.build(sys.argv[1]))", path],
                                         cwd=str(ROOT), env=child_env(REFEVAL_STANDALONE_CHILD="1"), timeout=mutantlog.mutant_timeout())
            self.assertFalse(timed_out)
            self.assertEqual(done.returncode, 0, done.stderr[-1500:])
            with tempfile.TemporaryDirectory() as clean:
                base_done, base_out = run_frozen(scratch(clean), path)
            baseline = outcome(base_done, base_out, 1)
            self.assertEqual(baseline, "passed", base_done.stderr[-1500:] if base_done else "timeout")
            baseline_count = tests_run(base_done.stderr)

            def attempt(mutant):
                name, filename, old, new = mutant
                with tempfile.TemporaryDirectory() as work:
                    target = scratch(work)
                    file = (target / "refeval" / filename).resolve()
                    text = file.read_text(encoding="utf-8")
                    if text.count(old) != 1:
                        return name, None, "the mutation point must be unique (%d found)" % text.count(old)
                    file.write_text(text.replace(old, new), encoding="utf-8")
                    result, out = run_frozen(target, path)
                    return name, outcome(result, out, baseline_count), (result.stderr[-1200:] if result else "timeout")
            with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 1))) as pool:
                attempts = list(pool.map(attempt, FROZEN_MUTANTS))
        for name, state, detail in attempts:
            with self.subTest(mutant=name):
                self.assertEqual(state, "detected", detail)

    def test_every_mutant_is_caught_by_a_new_assertion_failure(self):
        if self.inside:
            self.skipTest("inside a child run")
        # the mutation results only count when the unmutated copy is completely clean
        self.assertEqual(self.baseline_state, "passed", "the unmutated copy is not clean; no mutation result is official: %s"
                         % sorted(self.baseline_failures))
        self.assertEqual(self.baseline_failures, set())
        import os

        def attempt(mutant):
            name, filename, old, new = mutant
            with tempfile.TemporaryDirectory() as tmp:
                target = scratch(tmp)
                path = (target / "refeval" / filename).resolve()
                text = path.read_text(encoding="utf-8")
                if text.count(old) != 1:
                    return name, None, "the mutation point must be unique (%d found)" % text.count(old)
                path.write_text(text.replace(old, new), encoding="utf-8")
                done, timed_out = run(target)
                return name, outcome(done, timed_out, self.baseline_count, self.baseline_failures), (done.stderr[-1500:] if done else "timeout")
        # the scratch copies are independent: they run side by side (the results do not depend on the order)
        ident = mutantlog.identity(ROOT, MUTANTS, self.baseline_count)
        attempts = mutantlog.run_all(MUTANTS, attempt, ident, os.environ.get(mutantlog.LOG_ENV) or None,
                                     workers=max(1, min(8, os.cpu_count() or 1)))
        results = {}
        for name, state, detail in attempts:
            with self.subTest(mutant=name):
                results[name] = state
                self.assertEqual(state, "detected", detail)
        self.assertEqual(sum(1 for v in results.values() if v == "detected"), len(MUTANTS))


if __name__ == "__main__":
    unittest.main()
