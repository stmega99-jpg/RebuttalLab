"""Structured answer builder (r5 prototype; specification: BUILDER-SPEC.md).

Sentences are generated from verified evidence through closed English templates, next to the
free-text answer and its checks. A generated paragraph is bound to its claim, its template and
the digests of its evidence. When any of these changes, or the paragraph is edited by hand, the
binding fails and the paragraph is checked as free text again.

Files (all inside the case folder, written by a person or by this tool, never by Scholar code):
  builder/evidence.json   the person's evidence specifications (Evidence, section 2.1)
  builder/claims.json     the person's claims (Claim, section 2.2)
  builder/rendered.json   generated sentences and their bindings (Rendered, section 2.3)
  builder/refusals.json   requests the builder did not generate, with reasons (section 7)

What a valid binding shows: the sentence is exactly what the template makes from the evidence as it
is now; its numbers, units, entities and comparison words come from the evidence. What it does not
show: that the experiment took place, that a source is right, or that the work is scientifically
valid (r4 limits apply). Standard library only.

usage: python builder.py render RUN [--insert]     python builder.py check RUN
"""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

RULES = "rebuttallab-builder-r5.0-prototype"
FOLDER = "builder"
FILES = ("evidence.json", "claims.json", "rendered.json")
STATES = ("done", "planned", "existing", "literature")
ACTIONS = ("add", "report", "run", "clarify", "revise", "release", "discuss")
LOCATION = re.compile(r"(?:Section|Table|Figure|Appendix)\s+[A-Z]?\d+(?:\.\d+)*|Appendix\s+[A-Z]")
ALPHA = Decimal("0.05")
SEARCH_STATES = ("not_run", "budget_exhausted", "transport_failed", "partial", "succeeded_with_results",
                 "succeeded_empty")


class Refusal(ValueError):
    """Message is a reason code from BUILDER-SPEC.md section 7."""


def _require(condition, code):
    if not condition:
        raise Refusal(code)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(obj if isinstance(obj, bytes) else canonical(obj)).hexdigest()


def _file_sha(run, name):
    import execution_record
    sha, _ = execution_record.hash_file(run, name)
    return sha


def _read_json(path, default):
    if not path.exists():
        return default
    if not path.is_file() or path.is_symlink():
        raise Refusal("invalid_builder_file")
    try:
        return json.loads(path.read_bytes().decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise Refusal("invalid_builder_file") from None


def _write_json(path, obj):
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp-" + os.urandom(4).hex())
    with tmp.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise Refusal("invalid_value") from None
    _require(number.is_finite(), "invalid_value")
    return number


# ---------------------------------------------------------------------------------------------
# Evidence (section 2.1). Values always come from the case's files, never from the person's text.

def _pointer(data, pointer):
    node = data
    for part in [p for p in pointer.split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list) and part.isdigit():
            node = node[int(part)]
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            raise Refusal("value_not_found")
    return node


def scholar_outcome(run, line, limit):
    """One of SEARCH_STATES for a saved or attempted search (section 4.4). Read only."""
    import sqlite3
    import scholar
    try:
        _, key, path = scholar.prepare(run, line, limit)
    except Exception:
        return "not_run", None
    if path.exists():
        record = scholar.load(path, key, limit)
        papers = record["result"]["data"]
        if not papers:
            return "succeeded_empty", record
        if record["result"]["has_more"] or len(papers) >= limit:
            return "partial", record
        return "succeeded_with_results", record
    budget = Path(run)/"scholar"/scholar.BUDGET_FILE
    if budget.exists() and not budget.is_symlink():
        db = sqlite3.connect(f"file:{budget}?mode=ro", uri=True)
        try:
            states = [s for (s,) in db.execute("SELECT state FROM entries WHERE request_sha256=?", (key,))]
            approved = db.execute("SELECT approved FROM limits ORDER BY id DESC LIMIT 1").fetchone()
            summary = scholar.summary(db)
        finally:
            db.close()
        if states:
            return "transport_failed", None       # reserved or unknown, and no saved result
        if approved is not None and summary["committed"] >= approved[0]:
            return "budget_exhausted", None
    return "not_run", None


def resolve(run, spec, case_evidence):
    """The evidence as it is now: {sha256, values, verification, conditions, ...}."""
    run = Path(run)
    _require(isinstance(spec, dict) and isinstance(spec.get("id"), str), "invalid_evidence")
    kind = spec.get("kind")
    out = {"id": spec["id"], "kind": kind, "conditions": dict(spec.get("conditions") or {}),
           "metric_direction": spec.get("metric_direction", "none"), "values": []}
    _require(all(isinstance(k, str) and isinstance(v, str) for k, v in out["conditions"].items()), "invalid_evidence")
    if kind == "run_record":
        import execution_record
        records = execution_record.assess(run)
        record = records.get(spec.get("run_id"))
        _require(record is not None and record["status"] == "registered", "no_registered_run")
        _require(spec.get("output") in record["outputs"], "no_registered_run")
        data = json.loads((run/spec["output"]).read_bytes().decode("utf-8-sig"))
        for v in spec.get("values", []):
            raw = _pointer(data, v["pointer"])
            _require(not isinstance(raw, bool) and isinstance(raw, (int, float, str)), "invalid_value")
            out["values"].append(dict(entity=v["entity"], metric=v["metric"], unit=v.get("unit", ""),
                                      value=str(_decimal(raw)), precision=v.get("precision", "0.1"),
                                      locator=spec["output"] + "#" + v["pointer"]))
        out["sha256"] = digest([record["record_sha256"], _file_sha(run, spec["output"])])
        out["verification"] = "registered"
    elif kind == "manuscript_span":
        name, start, end = spec.get("file"), spec.get("start"), spec.get("end")
        _require(isinstance(start, int) and isinstance(end, int) and 0 <= start < end, "invalid_evidence")
        text = (run/name).read_text(encoding="utf-8") if name and (run/name).is_file() else None
        _require(text is not None and end <= len(text), "location_missing")
        span = text[start:end]
        _require(digest(span.encode()) == spec.get("text_sha256"), "location_changed")
        label = spec.get("label", "")
        _require(isinstance(label, str) and LOCATION.fullmatch(label), "invalid_location_label")
        out.update(sha256=digest(span.encode()), verification="located", label=label)
    elif kind == "source_record":
        sid = spec.get("source")
        source = (case_evidence.get("sources") or {}).get(sid)
        _require(isinstance(source, dict), "source_not_found")
        record_file = run/f"{sid}.source.json"
        _require(record_file.is_file(), "source_not_found")
        import review
        record_sha = review.digest(review.read(record_file).encode())
        _require(record_sha == source.get("record_sha256"), "source_record_changed")
        record = review.parse(review.read(record_file))
        verification = "candidate"
        if source.get("verified") is True:
            verification = "metadata_matched"
            check = spec.get("primary_check") or {}
            import execution_record
            if all(isinstance(check.get(k), str) and not execution_record.vacuous(check[k], 4)
                   for k in ("checked_on", "locator")):
                verification = "primary_verified"
        text = " ".join([str(source.get("finding", ""))] + [str(p) for p in record.get("passages", [])])
        for v in spec.get("values", []):
            value = str(_decimal(v["value"]))
            _require(re.search(r"(?<![\d.])" + re.escape(value) + r"(?![\d])", text), "value_not_in_source")
            out["values"].append(dict(entity=v["entity"], metric=v["metric"], unit=v.get("unit", ""),
                                      value=value, precision=v.get("precision", "0.1"),
                                      locator=v.get("locator", source.get("locator", ""))))
        searches = []
        for s in spec.get("searches", []):
            state, saved = scholar_outcome(run, s["line"], s["limit"])
            ids = [p["id"] for p in (saved or {}).get("result", {}).get("data", [])]
            searches.append(dict(line=s["line"], limit=s["limit"], purpose=s["purpose"], outcome=state,
                                 includes_source=bool(record.get("url")) and any(
                                     str(record.get("url", "")).endswith(i.split(":", 1)[-1]) for i in ids)))
        out.update(sha256=digest([record_sha, searches, verification]), verification=verification,
                   source=sid, public_id=str(record.get("url", "")), searches=searches)
    elif kind == "inference":
        sid = spec.get("source")
        source = (case_evidence.get("sources") or {}).get(sid)
        _require(isinstance(source, dict) and isinstance(source.get("file"), str), "inference_not_available")
        sha = _file_sha(run, source["file"])
        _require(sha == source.get("sha256"), "inference_not_available")
        data = json.loads((run/source["file"]).read_bytes().decode("utf-8-sig"))
        row = next((r for r in data.get("comparisons", []) if r.get("id") == spec.get("comparison")), None)
        _require(row is not None, "inference_not_available")
        tested = data.get("inference") not in (None, "withheld") and row.get("p_holm") is not None
        out.update(sha256=sha, verification="result_file", inference=dict(
            tested=tested, method=data.get("inference"), planned=data.get("planned_count"),
            p=row.get("p_fisher_two_sided") or row.get("p_mcnemar_exact"), p_holm=row.get("p_holm")))
    else:
        raise Refusal("invalid_evidence")
    return out


# ---------------------------------------------------------------------------------------------
# Display rules (section 3).

def display(value, precision):
    """The value rounded half-even to the evidence's precision, as a string."""
    return str(_decimal(value).quantize(_decimal(precision), rounding=ROUND_HALF_EVEN))


def _with_unit(text, unit):
    return text + ("%" if unit == "%" else (" " + unit if unit else ""))


def compare(a, b):
    """The five aspects that a value pair alone determines (observed, display). Section 3.1."""
    va, vb = _decimal(a["value"]), _decimal(b["value"])
    observed = "higher" if va > vb else "lower" if va < vb else "equal"
    precision = max(_decimal(a["precision"]), _decimal(b["precision"]))
    same = display(a["value"], precision) == display(b["value"], precision)
    return dict(observed=observed, display="same_at_display" if same else "distinct",
                shown=(display(a["value"], precision), display(b["value"], precision)))


# ---------------------------------------------------------------------------------------------
# Templates (section 2.4). Each is a pure function of (slots, resolved evidence, request text).

def _a(word):
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def public_identifier(url):
    """The identifier a reader can look up, not a link ("doi:10.x/y", "arXiv:2507.23158v2")."""
    m = re.match(r"https://(?:dx\.)?doi\.org/(10\.\d{4,9}/\S+)$", url or "")
    if m:
        return "doi:" + m.group(1)
    m = re.match(r"https://arxiv\.org/(?:abs|html|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?)", url or "")
    if m:
        return "arXiv:" + m.group(1)
    raise Refusal("no_public_identifier")


def _quote(request):
    return 'the request for "' + request + '"'


def _value(slots, ev, name):
    ref = slots.get(name)
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    values = ev[ref["evidence"]]["values"]
    index = ref.get("index", 0)
    _require(isinstance(index, int) and 0 <= index < len(values), "invalid_slot")
    return ev[ref["evidence"]], values[index]


def _scope_check(claim, *evidence):
    scope = claim.get("scope") or {}
    for e in evidence:
        for key, value in scope.items():
            _require(e["conditions"].get(key) == value, "scope_mismatch")
    if len(evidence) > 1:
        first = evidence[0]["conditions"]
        _require(all(e["conditions"] == first for e in evidence[1:]), "scope_mismatch")


def t_done_value(claim, ev, request):
    e, v = _value(claim["slots"], ev, "value")
    _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _scope_check(claim, e)
    shown = _with_unit(display(v["value"], v["precision"]), v["unit"])
    return (f"In response to {_quote(request)}, we ran the analysis; the {v['metric']} of {v['entity']} "
            f"was {shown}."), [dict(evidence=e["id"], entity=v["entity"], metric=v["metric"], unit=v["unit"],
                                    value=v["value"], shown=shown)], None


def t_done_comparison(claim, ev, request):
    ea, a = _value(claim["slots"], ev, "subject")
    eb, b = _value(claim["slots"], ev, "object")
    for e in (ea, eb):
        _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _require(a["metric"] == b["metric"] and a["unit"] == b["unit"], "incomparable_metrics")
    _scope_check(claim, ea, eb)
    c = compare(a, b)
    sa, sb = (_with_unit(x, a["unit"]) for x in c["shown"])
    if c["display"] == "same_at_display":
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} and {b['entity']} "
                f"both had {_a(a['metric'])} of {sa} at the reported precision.")
    else:
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} had a "
                f"{c['observed']} observed {a['metric']} than {b['entity']} ({sa} vs {sb}).")
    inference = None
    ref = claim["slots"].get("inference")
    if ref is not None:
        _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
        e = ev[ref["evidence"]]
        _require(e["kind"] == "inference", "inference_not_available")
        info = e["inference"]
        if info["tested"]:
            adjusted = _decimal(info["p_holm"])
            text += (f" The adjusted two-sided test (Holm over {info['planned']} planned comparison"
                     f"{'s' if info['planned'] != 1 else ''}) gave p = {float(adjusted):.3g}")
            text += ("." if adjusted < ALPHA else "; it did not reach significance at α = 0.05.")
        inference = dict(evidence=e["id"], **info)
    numbers = [dict(evidence=ea["id"], entity=a["entity"], metric=a["metric"], unit=a["unit"], value=a["value"],
                    shown=sa),
               dict(evidence=eb["id"], entity=b["entity"], metric=b["metric"], unit=b["unit"], value=b["value"],
                    shown=sb)]
    return text, numbers, dict(subject=a["entity"], object=b["entity"], metric=a["metric"], **{
        k: c[k] for k in ("observed", "display")}, inference=inference)


def t_planned_action(claim, ev, request):
    action = claim["slots"].get("action")
    _require(action in ACTIONS, "invalid_slot")
    return f"In response to {_quote(request)}, we will {action} this in the revision.", [], None


def t_existing_pointer(claim, ev, request):
    ref = claim["slots"].get("location")
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    e = ev[ref["evidence"]]
    _require(e["kind"] == "manuscript_span", "location_missing")
    return f"Regarding {_quote(request)}, {e['label']} of the manuscript addresses this point.", [], None


def _search(e, purpose):
    return [s for s in e["searches"] if s["purpose"] == purpose]


def t_literature_value(claim, ev, request):
    e, v = _value(claim["slots"], ev, "value")
    _require(e["kind"] == "source_record", "invalid_slot")
    _require(e["verification"] == "primary_verified", "source_not_primary_verified")
    support, challenge = _search(e, "support"), _search(e, "challenge")
    _require(support and challenge, "search_not_usable")
    for s in support + challenge:
        _require(s["outcome"] not in ("not_run", "budget_exhausted", "transport_failed"), "search_not_usable")
    _require(any(s["includes_source"] for s in support), "search_not_usable")
    _scope_check(claim, e)
    shown = _with_unit(display(v["value"], v["precision"]), v["unit"])
    text = (f"Regarding {_quote(request)}, [{e['source']}] ({public_identifier(e['public_id'])}) reports "
            f"{_a(v['metric'])} of {shown} for {v['entity']} ({v['locator']}).")
    if any(s["outcome"] == "succeeded_empty" for s in challenge):
        text += (" A recorded search for contradicting work returned no candidates; this does not show that "
                 "no such work exists.")
    if any(s["outcome"] == "partial" for s in support + challenge):
        text += " The recorded searches returned partial result lists and are not exhaustive."
    return text, [dict(evidence=e["id"], entity=v["entity"], metric=v["metric"], unit=v["unit"],
                       value=v["value"], shown=shown)], None


def t_literature_candidate(claim, ev, request):
    ref = claim["slots"].get("source")
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    e = ev[ref["evidence"]]
    _require(e["kind"] == "source_record", "invalid_slot")
    _require(any(s["outcome"] in ("succeeded_with_results", "partial") and s["includes_source"]
                 for s in e["searches"]), "search_not_usable")
    return (f"Regarding {_quote(request)}, a recorded search identified [{e['source']}] "
            f"({public_identifier(e['public_id'])}) as a "
            "candidate source; it has not been checked against the original text."), [], None


TEMPLATES = {
    "done.value": ("done", t_done_value),
    "done.comparison": ("done", t_done_comparison),
    "planned.action": ("planned", t_planned_action),
    "existing.pointer": ("existing", t_existing_pointer),
    "literature.value": ("literature", t_literature_value),
    "literature.candidate": ("literature", t_literature_candidate),
}


def template_sha(template_id):
    import inspect
    return digest([template_id, inspect.getsource(TEMPLATES[template_id][1])])


# ---------------------------------------------------------------------------------------------
# Request text (section 5.1): untrusted reviewer text, quoted, screened, never a claim.

def request_text(run, reviews, claim):
    import privacy
    import review
    import untrusted
    issue, span = claim.get("issue"), claim.get("request")
    _require(issue in reviews, "invalid_claim")
    _require(isinstance(span, list) and len(span) == 2 and all(isinstance(x, int) for x in span)
             and 0 <= span[0] < span[1] <= len(reviews[issue]), "invalid_claim")
    text = untrusted.clean(reviews[issue][span[0]:span[1]], 160)
    text = text.strip().rstrip(".?!").replace('"', "'")
    _require(text and re.search(r"[A-Za-z]", text), "invalid_claim")
    private = review.private_terms(Path(run))
    _require(not privacy.risks(text, private) and not untrusted.flags(text), "request_text_failed_screening")
    _require(not re.search(r"\d", text), "request_text_has_number")
    return text


# ---------------------------------------------------------------------------------------------
# Generation and validation.

def _load(run):
    folder = Path(run)/FOLDER
    return (_read_json(folder/"evidence.json", []), _read_json(folder/"claims.json", []),
            _read_json(folder/"rendered.json", {}))


def generate(run, claim, specs, reviews, case_evidence):
    """(Rendered record) or raise Refusal. Pure in the files it reads."""
    _require(isinstance(claim, dict) and isinstance(claim.get("id"), str), "invalid_claim")
    template_id = claim.get("template")
    _require(template_id in TEMPLATES, "no_template")
    state, function = TEMPLATES[template_id]
    _require(claim.get("state") == state, "no_template")
    _require(isinstance(claim.get("slots"), dict), "invalid_slot")
    wanted = sorted({ref["evidence"] for ref in claim["slots"].values()
                     if isinstance(ref, dict) and "evidence" in ref})
    by_id = {s.get("id"): s for s in specs if isinstance(s, dict)}
    _require(all(w in by_id for w in wanted), "invalid_slot")
    ev = {w: resolve(run, by_id[w], case_evidence) for w in wanted}
    request = request_text(run, reviews, claim)
    text, numbers, comparison = function(claim, ev, request)
    return dict(claim_id=claim["id"], issue=claim["issue"], state=state, template=template_id, text=text,
                text_sha256=digest(text.encode()), template_sha256=template_sha(template_id),
                claim_sha256=digest(claim), evidence_sha256s={k: v["sha256"] for k, v in ev.items()},
                numbers=numbers, comparison=comparison, scope=claim.get("scope") or {},
                request=claim["request"], rules_version=RULES)


def contradictions(records):
    """Codes for generated sentences that disagree with each other (section 6)."""
    codes, seen, requests = [], {}, {}
    for r in records:
        for n in r["numbers"]:
            key = (n["entity"], n["metric"], n["unit"], canonical(r["scope"]).decode())
            if key in seen and seen[key] != n["value"]:
                codes.append(r["issue"] + ":generated_contradiction")
            seen.setdefault(key, n["value"])
        req = (r["issue"], tuple(r["request"]))
        requests.setdefault(req, set()).add(r["state"])
    for (issue, _), states in requests.items():
        if {"planned", "done"} <= states:
            codes.append(issue + ":generated_contradiction")
    return sorted(set(codes))


def _paragraphs(answer):
    import review
    return [p.strip() for p in review.PARAGRAPH.split(answer) if p.strip()]


def free_text_conflicts(records, answers, generated):
    """A free-text paragraph that names a generated entity with another number for the same metric."""
    codes = []
    for r in records:
        for n in r["numbers"]:
            for paragraph in _paragraphs(answers.get(r["issue"], "")):
                if paragraph in generated.get(r["issue"], {}):
                    continue
                pattern = re.escape(n["entity"]) + r"[^.]{0,40}?" + re.escape(n["metric"]) + \
                    r"[^.\d]{0,20}?(\d+(?:\.\d+)?)"
                for m in re.finditer(pattern, paragraph, re.I):
                    if _decimal(m.group(1)) != _decimal(n["value"]) and m.group(1) != n["shown"].rstrip("% "):
                        codes.append(r["issue"] + ":generated_contradiction")
    return sorted(set(codes))


def validate(run, reviews, answers, case_evidence):
    """({issue: {paragraph: claim_id}}, codes, records) for the bindings that hold now.

    A binding holds when re-generating the claim from the current files gives exactly the stored
    record and the stored text is one paragraph of the issue's answer. Otherwise the paragraph is
    free text again (it is not in the returned map) and a code says why."""
    run = Path(run)
    if not (run/FOLDER).exists():
        return {}, [], []
    specs, claim_list, rendered = _load(run)
    claims_by_id = {c.get("id"): c for c in claim_list if isinstance(c, dict)}
    valid, codes, records = {}, [], []
    for claim_id, stored in sorted(rendered.items()):
        issue = stored.get("issue")
        claim = claims_by_id.get(claim_id)
        try:
            _require(claim is not None, "claim_missing")
            fresh = generate(run, claim, specs, reviews, case_evidence)
        except Refusal:
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        except (OSError, KeyError, TypeError, ValueError):
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        if fresh != stored:
            codes.append(f"{issue}:generated_evidence_changed")
            continue
        paragraphs = _paragraphs(answers.get(issue, ""))
        if paragraphs.count(stored["text"]) != 1:
            codes.append(f"{issue}:generated_text_edited")
            continue
        valid.setdefault(issue, {})[stored["text"]] = claim_id
        records.append(stored)
    codes += contradictions(records) + free_text_conflicts(records, answers, valid)
    return valid, sorted(set(codes)), records


def render(run, insert=False):
    """Generate every claim; write rendered.json and refusals.json; optionally append each new
    paragraph to its issue in response.md. Returns a summary."""
    import review
    run = Path(run)
    specs, claim_list, _ = _load(run)
    reviews = review.sections(review.read(run/"reviews.md"))
    case_evidence = review.parse(review.read(run/"evidence.json"))
    rendered, refusals = {}, []
    for claim in claim_list:
        try:
            record = generate(run, claim, specs, reviews, case_evidence)
            rendered[record["claim_id"]] = record
        except Refusal as exc:
            refusals.append(dict(claim=claim.get("id") if isinstance(claim, dict) else None,
                                 issue=claim.get("issue") if isinstance(claim, dict) else None,
                                 template=claim.get("template") if isinstance(claim, dict) else None,
                                 reason=str(exc)))
    bad = contradictions(list(rendered.values()))
    for code in bad:
        issue = code.split(":", 1)[0]
        for cid in [c for c, r in rendered.items() if r["issue"] == issue]:
            refusals.append(dict(claim=cid, issue=issue, template=rendered[cid]["template"], reason="contradiction"))
            del rendered[cid]
    _write_json(run/FOLDER/"rendered.json", rendered)
    _write_json(run/FOLDER/"refusals.json", refusals)
    if insert and rendered:
        draft = review.read(run/"response.md")
        answers = review.sections(draft)
        for record in rendered.values():
            if record["text"] in _paragraphs(answers.get(record["issue"], "")):
                continue
            draft = _append(draft, record["issue"], record["text"])
            answers = review.sections(draft)
        (run/"response.md").write_text(draft, encoding="utf-8", newline="\n")
    return dict(rendered=sorted(rendered), refusals=refusals)


def _append(draft, issue, text):
    """The draft with the paragraph added at the end of the issue's answer."""
    import review
    answers = review.sections(draft)
    answers[issue] = (answers.get(issue, "").rstrip() + "\n\n" + text).strip()
    return "".join(f"## {k}\n\n{v.strip()}\n\n" for k, v in answers.items()).rstrip("\n") + "\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = cli.add_subparsers(dest="action", required=True)
    r = sub.add_parser("render")
    r.add_argument("run", type=Path)
    r.add_argument("--insert", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("run", type=Path)
    args = cli.parse_args(argv)
    import review
    try:
        if args.action == "render":
            result = render(args.run, args.insert)
        else:
            reviews = review.sections(review.read(args.run/"reviews.md"))
            answers = review.sections(review.read(args.run/"response.md"))
            valid, codes, _ = validate(args.run, reviews, answers, review.parse(review.read(args.run/"evidence.json")))
            result = dict(valid={k: sorted(v.values()) for k, v in valid.items()}, codes=codes)
    except (Refusal, review.Invalid) as exc:
        print(json.dumps({"errors": [str(exc)]}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
