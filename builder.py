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
# Closed slot types (section 2.4, PR #3 fix B-2). Nothing a person writes in builder/*.json is
# placed in a sentence as free text: entities are identifiers, metrics and units are keys of the
# tables below, locations follow a fixed pattern, and every displayed word comes from these tables.

ENTITY = re.compile(r"[a-z][a-z0-9_-]{0,31}")
CONDITION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
CONDITION_KEYS = ("dataset", "split", "setting")
# metric key -> (display words, kind, allowed units)
METRICS = {
    "accuracy": ("accuracy", "proportion", ("%", "fraction")),
    "error_rate": ("error rate", "proportion", ("%", "fraction")),
    "precision": ("precision", "proportion", ("%", "fraction")),
    "recall": ("recall", "proportion", ("%", "fraction")),
    "f1": ("F1 score", "score", ("", "%")),
    "auc": ("AUC", "score", ("",)),
    "bleu": ("BLEU", "score", ("",)),
    "latency_ms": ("latency", "quantity", ("ms",)),
}
UNITS = {"%": "%", "fraction": "", "": "", "ms": " ms"}
RESULTS_FORMAT = "rebuttallab-results-1"


def _entity(value):
    _require(isinstance(value, str) and ENTITY.fullmatch(value), "invalid_slot")
    return value


def _metric(value):
    _require(value in METRICS, "invalid_slot")
    return value


def _conditions(row):
    out = {}
    for key in CONDITION_KEYS:
        if key in row:
            _require(isinstance(row[key], str) and CONDITION.fullmatch(row[key]), "invalid_results_file")
            out[key] = row[key]
    return out


def _count(row):
    """[events, total] for a proportion, or None."""
    count = row.get("count")
    if count is None:
        return None
    _require(isinstance(count, list) and len(count) == 2 and all(type(x) is int for x in count)
             and 0 <= count[0] <= count[1] and count[1] > 0, "invalid_results_file")
    return count


def results_table(data):
    """Rows of a registered results file. The file, not the builder's specification, says which
    entity, metric, unit, conditions and value each row is (PR #3 fix B-1)."""
    _require(isinstance(data, dict) and data.get("format") == RESULTS_FORMAT
             and isinstance(data.get("results"), list), "invalid_results_file")
    rows, seen = [], set()
    for row in data["results"]:
        _require(isinstance(row, dict), "invalid_results_file")
        entity, metric = _entity(row.get("entity")), _metric(row.get("metric"))
        unit = row.get("unit", "")
        _require(unit in METRICS[metric][2], "invalid_results_file")
        raw = row.get("value")
        _require(not isinstance(raw, bool) and isinstance(raw, (int, float, str)), "invalid_results_file")
        conditions = _conditions(row)
        key = (entity, metric, canonical(conditions).decode())
        _require(key not in seen, "invalid_results_file")
        seen.add(key)
        count = _count(row)
        value = _decimal(raw)
        if count is not None:
            _require(METRICS[metric][1] == "proportion", "invalid_results_file")
            rate = Decimal(count[0]) / Decimal(count[1]) * (100 if unit == "%" else 1)
            # The stated value must be the count's rate (to the stated digits).
            _require(abs(rate - value) <= Decimal(10) ** value.as_tuple().exponent, "invalid_results_file")
        rows.append(dict(entity=entity, metric=metric, unit=unit, value=str(value), count=count,
                         conditions=conditions, precision=str(row.get("precision", "0.1"))))
    return rows


def _select(rows, wanted):
    """The rows a specification asks for, matched by (entity, metric) in the file's own table."""
    out = []
    for item in wanted:
        _require(isinstance(item, dict), "invalid_evidence")
        entity, metric = _entity(item.get("entity")), _metric(item.get("metric"))
        found = [r for r in rows if r["entity"] == entity and r["metric"] == metric]
        _require(len(found) == 1, "value_not_found")
        out.append(found[0])
    return out


# ---------------------------------------------------------------------------------------------
# Evidence (section 2.1). Values always come from the case's files, never from the person's text.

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
        # A file URI quotes "#", "%" and spaces in the path (PR #3 fix B-4).
        db = sqlite3.connect(budget.resolve().as_uri() + "?mode=ro", uri=True)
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


def _registered_output(run, run_id, output):
    import execution_record
    record = execution_record.assess(run).get(run_id)
    _require(record is not None and record["status"] == "registered" and output in record["outputs"],
             "no_registered_run")
    return record


def resolve(run, spec, case_evidence):
    """The evidence as it is now: {sha256, values, verification, conditions, ...}."""
    run = Path(run)
    _require(isinstance(spec, dict) and isinstance(spec.get("id"), str), "invalid_evidence")
    kind = spec.get("kind")
    out = {"id": spec["id"], "kind": kind, "values": []}
    if kind == "run_record":
        record = _registered_output(run, spec.get("run_id"), spec.get("output"))
        rows = results_table(json.loads((run/spec["output"]).read_bytes().decode("utf-8-sig")))
        out["values"] = [dict(r, locator=spec["output"]) for r in _select(rows, spec.get("select", []))]
        out.update(sha256=digest([record["record_sha256"], _file_sha(run, spec["output"]), spec.get("select")]),
                   verification="registered", run_id=spec["run_id"], output=spec["output"],
                   inputs=record["inputs"], output_sha256=_file_sha(run, spec["output"]))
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
        _require(isinstance(sid, str) and re.fullmatch(r"S\d+", sid), "invalid_evidence")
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
        # The source record (hashed in evidence.json, covered by the primary-source signature)
        # holds the value table; the finding or a passage must state each value (fix B-1/B-2).
        rows = results_table({"format": RESULTS_FORMAT, "results": record.get("values", [])})
        text = " ".join([str(source.get("finding", ""))] + [str(p) for p in record.get("passages", [])])
        values = []
        for row, item in zip(_select(rows, spec.get("select", [])), spec.get("select", [])):
            _require(re.search(r"(?<![\d.])" + re.escape(row["value"]) + r"(?![\d])", text), "value_not_in_source")
            locator = item.get("locator", "")
            _require(isinstance(locator, str) and LOCATION.fullmatch(locator), "invalid_location_label")
            values.append(dict(row, locator=locator))
        out["values"] = values
        searches = []
        for s in spec.get("searches", []):
            _require(isinstance(s, dict) and type(s.get("line")) is int and type(s.get("limit")) is int
                     and s.get("purpose") in ("support", "challenge"), "invalid_evidence")
            state, saved = scholar_outcome(run, s["line"], s["limit"])
            ids = [p["id"] for p in (saved or {}).get("result", {}).get("data", [])]
            searches.append(dict(line=s["line"], limit=s["limit"], purpose=s["purpose"], outcome=state,
                                 includes_source=bool(record.get("url")) and any(
                                     str(record.get("url", "")).endswith(i.split(":", 1)[-1]) for i in ids)))
        out.update(sha256=digest([record_sha, searches, verification, spec.get("select")]),
                   verification=verification, source=sid, public_id=str(record.get("url", "")), searches=searches)
    elif kind == "inference":
        # A stats_check result registered as an output of a run (fix B-3). Its link to the
        # compared values is checked by the template, not here.
        record = _registered_output(run, spec.get("run_id"), spec.get("output"))
        data = json.loads((run/spec["output"]).read_bytes().decode("utf-8-sig"))
        _require(isinstance(data.get("comparisons"), list), "inference_not_available")
        row = next((r for r in data["comparisons"] if isinstance(r, dict) and r.get("id") == spec.get("comparison")), None)
        _require(row is not None, "inference_not_available")
        tested = data.get("inference") not in (None, "withheld") and row.get("p_holm") is not None
        out.update(sha256=digest([record["record_sha256"], _file_sha(run, spec["output"])]), verification="registered",
                   run_id=spec["run_id"], inputs=record["inputs"], comparison=row.get("id"),
                   inference=dict(tested=tested, method=data.get("inference"), planned=data.get("planned_count"),
                                  scope=(data.get("scope") or {}).get("comparisons"), a=row.get("a"), b=row.get("b"),
                                  basis=row.get("basis"), p_holm=row.get("p_holm")))
    else:
        raise Refusal("invalid_evidence")
    return out


# ---------------------------------------------------------------------------------------------
# Display rules (section 3).

def display(value, precision):
    """The value rounded half-even to the evidence's precision, as a string."""
    return str(_decimal(value).quantize(_decimal(precision), rounding=ROUND_HALF_EVEN))


def _shown(v, precision=None):
    """Value, unit and count of a row, from the closed tables only."""
    text = display(v["value"], precision or v["precision"]) + UNITS[v["unit"]]
    if v.get("count"):
        text += f" ({v['count'][0]}/{v['count'][1]})"
    return text


def compare(a, b):
    """The aspects that a value pair alone determines (observed, display). Section 3.1."""
    va, vb = _decimal(a["value"]), _decimal(b["value"])
    observed = "higher" if va > vb else "lower" if va < vb else "equal"
    precision = max(_decimal(a["precision"]), _decimal(b["precision"]))
    same = display(a["value"], precision) == display(b["value"], precision)
    return dict(observed=observed, display="same_at_display" if same else "distinct", precision=str(precision))


# ---------------------------------------------------------------------------------------------
# Templates (section 2.4). Each is a pure function of (slots, resolved evidence, request text).

def _a(word):
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def public_identifier(url):
    """The identifier a reader can look up, not a link ("doi:10.x/y", "arXiv:2507.23158v2")."""
    m = re.match(r"https://(?:dx\.)?doi\.org/(10\.\d{4,9}/[A-Za-z0-9._;()/:-]+)$", url or "")
    if m:
        return "doi:" + m.group(1)
    m = re.match(r"https://arxiv\.org/(?:abs|html|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?)$", url or "")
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
    _require(type(index) is int and 0 <= index < len(values), "invalid_slot")
    return ev[ref["evidence"]], values[index]


def _scope_check(claim, *values):
    scope = claim.get("scope") or {}
    _require(isinstance(scope, dict) and set(scope) <= set(CONDITION_KEYS), "scope_mismatch")
    for v in values:
        for key, value in scope.items():
            _require(v["conditions"].get(key) == value, "scope_mismatch")
    if len(values) > 1:
        _require(all(v["conditions"] == values[0]["conditions"] for v in values[1:]), "scope_mismatch")


def _number(e, v, shown):
    return dict(evidence=e["id"], entity=v["entity"], metric=v["metric"], unit=v["unit"], value=v["value"],
                count=v.get("count"), conditions=v["conditions"], shown=shown)


def t_done_value(claim, ev, request):
    e, v = _value(claim["slots"], ev, "value")
    _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _scope_check(claim, v)
    shown = _shown(v)
    return (f"In response to {_quote(request)}, we ran the analysis; the {METRICS[v['metric']][0]} of "
            f"{v['entity']} was {shown}."), [_number(e, v, shown)], None


def _inference_matches(info, e_inf, ea, a, eb, b):
    """The test must be about exactly these two rows (fix B-3): same counts in the same order, a
    proportion metric, the same conditions, a planned comparison, and a run that read the results
    file these values come from."""
    _require(METRICS[a["metric"]][1] == "proportion" and a["count"] and b["count"], "inference_mismatch")
    _require(info["a"] == a["count"] and info["b"] == b["count"], "inference_mismatch")
    _require(info["scope"] is None or e_inf["comparison"] in info["scope"], "inference_mismatch")
    _require(ea["id"] == eb["id"] or (ea["output"] == eb["output"] and ea["output_sha256"] == eb["output_sha256"]),
             "inference_mismatch")
    same_run = e_inf["run_id"] == ea["run_id"]
    _require(same_run or ea["output"] in e_inf["inputs"], "inference_mismatch")
    if not same_run:
        import execution_record
        # The stats run read the results file as it is now.
        records = {r["run_id"]: r for r in execution_record.load(Path(e_inf["_run"]))}
        artifact = [f for f in records[e_inf["run_id"]]["inputs"] if f["name"] == ea["output"]]
        _require(artifact and artifact[0]["sha256"] == ea["output_sha256"], "inference_mismatch")


def t_done_comparison(claim, ev, request):
    ea, a = _value(claim["slots"], ev, "subject")
    eb, b = _value(claim["slots"], ev, "object")
    for e in (ea, eb):
        _require(e["kind"] == "run_record" and e["verification"] == "registered", "no_registered_run")
    _require(a["metric"] == b["metric"] and a["unit"] == b["unit"], "incomparable_metrics")
    _require((a["entity"], a["conditions"]) != (b["entity"], b["conditions"]), "invalid_slot")
    _scope_check(claim, a, b)
    c = compare(a, b)
    sa, sb = _shown(a, c["precision"]), _shown(b, c["precision"])
    metric = METRICS[a["metric"]][0]
    if c["display"] == "same_at_display":
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} and {b['entity']} "
                f"both had {_a(metric)} of {display(a['value'], c['precision']) + UNITS[a['unit']]} at the "
                f"reported precision.")
    else:
        text = (f"In response to {_quote(request)}, we ran the analysis; {a['entity']} had a "
                f"{c['observed']} observed {metric} than {b['entity']} ({sa} vs {sb}).")
    inference = None
    ref = claim["slots"].get("inference")
    if ref is not None:
        _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
        e = ev[ref["evidence"]]
        _require(e["kind"] == "inference", "inference_not_available")
        info = e["inference"]
        _inference_matches(info, e, ea, a, eb, b)
        if info["tested"]:
            adjusted = _decimal(info["p_holm"])
            planned = info["planned"]
            _require(type(planned) is int and planned > 0, "inference_mismatch")
            text += (f" The adjusted two-sided test (Holm over {planned} planned comparison"
                     f"{'s' if planned != 1 else ''}) gave p = {float(adjusted):.3g}")
            text += ("." if adjusted < ALPHA else "; it did not reach significance at α = 0.05.")
        inference = dict(evidence=e["id"], comparison=e["comparison"], tested=info["tested"],
                         p_holm=info["p_holm"], planned=info["planned"], a=info["a"], b=info["b"])
    return text, [_number(ea, a, sa), _number(eb, b, sb)], dict(
        subject=a["entity"], object=b["entity"], metric=a["metric"], observed=c["observed"],
        display=c["display"], inference=inference)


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
    _scope_check(claim, v)
    shown = _shown(v)
    text = (f"Regarding {_quote(request)}, [{e['source']}] ({public_identifier(e['public_id'])}) reports "
            f"{_a(METRICS[v['metric']][0])} of {shown} for {v['entity']} ({v['locator']}).")
    if any(s["outcome"] == "succeeded_empty" for s in challenge):
        text += (" A recorded search for contradicting work returned no candidates; this does not show that "
                 "no such work exists.")
    if any(s["outcome"] == "partial" for s in support + challenge):
        text += " The recorded searches returned partial result lists and are not exhaustive."
    return text, [_number(e, v, shown)], None


def t_literature_candidate(claim, ev, request):
    ref = claim["slots"].get("source")
    _require(isinstance(ref, dict) and ref.get("evidence") in ev, "invalid_slot")
    e = ev[ref["evidence"]]
    _require(e["kind"] == "source_record", "invalid_slot")
    _require(any(s["outcome"] in ("succeeded_with_results", "partial") and s["includes_source"]
                 for s in e["searches"]), "search_not_usable")
    return (f"Regarding {_quote(request)}, a recorded search identified [{e['source']}] "
            f"({public_identifier(e['public_id'])}) as a candidate source; it has not been checked against "
            "the original text."), [], None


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
    for item in ev.values():
        item["_run"] = str(run)
    request = request_text(run, reviews, claim)
    text, numbers, comparison = function(claim, ev, request)
    _require(isinstance(claim.get("scope") or {}, dict), "scope_mismatch")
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
            key = (n["entity"], n["metric"], n["unit"], canonical(n["conditions"]).decode())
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
                pattern = re.escape(n["entity"]) + r"[^.]{0,40}?" + re.escape(METRICS[n["metric"]][0]) + \
                    r"[^.\d]{0,20}?(\d+(?:\.\d+)?)"
                for m in re.finditer(pattern, paragraph, re.I):
                    if _decimal(m.group(1)) != _decimal(n["value"]) and not n["shown"].startswith(m.group(1)):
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
