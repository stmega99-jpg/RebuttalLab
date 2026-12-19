"""Machine-generated review candidates and the operator's per-item decisions (v2.2).

Candidates are rebuilt from the source files on every check. A person records a decision for
one candidate ID at a time in decisions.json. A decision is bound to the digest of the exact
context it was made on; when the text, version or position context changes, the candidate gets
a new ID and the old decision no longer applies. There is no way to approve items in bulk.
"""
import hashlib
import json
import os
import re
from pathlib import Path

FORMAT = "rebuttallab-decisions-2.2"
FILE = "decisions.json"
FOLDER = "review"
# kind -> allowed decisions. Each decision needs a reason; "reject"-like values block.
ALLOWED = {
    "name_hold": {"third_party_citation": "clear", "abbreviation_not_identifying": "clear",
                  "not_identifying": "clear", "identifying": "reject"},
    # A number whose value is in the evidence but whose target the text does not state.
    "quantity": {"confirmed": "clear", "incorrect": "reject"},
    # A name in the answer that the evidence calls something else ("ours" -> "group b").
    "alias": {"same": "clear", "different": "reject"},
    # A reviewer request the machine could not link to a substantive answer sentence.
    "request": {"answered": "clear", "declined": "clear", "not_applicable": "clear",
                "unresolved": "reject"},
    # A sentence that reports executed work or a new result.
    "completion": {"supported": "clear", "not_done": "reject"},
    # A manuscript revision whose display in the submitted version is not machine-verified.
    "render": {"visible_confirmed": "clear", "not_visible": "reject"},
    # A comparison whose direction depends on the metric (better/worse) or on a mapping.
    "direction": {"confirmed": "clear", "reversed": "reject"},
    # A bibliographic record whose "no retraction" result is undated or past its allowed age.
    # A person rechecks the publisher or index page and records the date of that check.
    "metadata": {"rechecked_not_retracted": "clear", "retracted_or_notice": "reject"},
    # r1: a sentence that names evidence entities and reads as a comparison, but whose subject,
    # object or direction the rules could not parse. A person writes down what it says ("read");
    # the tool then compares that reading with the evidence values, so a reversed claim still fails.
    "comparison": {"read": "clear", "not_a_comparison": "clear", "incorrect": "reject"},
    # r1: a sentence with a cue of a result claim that no specific rule classified.
    "claim": {"supported": "clear", "existing_content": "clear", "not_a_claim": "clear",
              "unsupported": "reject"},
}
# Fields a person fills for a clearing decision. A missing or empty field makes it invalid.
FIELDS = {
    "name_hold": (),
    "quantity": ("entity", "unit", "evidence"),
    "alias": ("evidence_entity",),
    "request": ("answer_quote",),
    "completion": ("stage",),
    "render": ("checked_in",),
    "direction": ("evidence_quote",),
    "metadata": ("checked_on", "checked_where"),
    "comparison": (),
    "claim": (),
}
# Fields needed per decision for the r1 kinds (in addition to the reason).
DECISION_FIELDS = {
    ("comparison", "read"): ("subject", "relation", "object"),
    ("claim", "supported"): ("basis",),
    ("claim", "existing_content"): ("location",),
}
RELATIONS = ("higher", "lower", "equal")
STAGES = ("execution", "result", "interpretation", "edit")
ID = re.compile(r"[A-Z]{1,3}-[0-9a-f]{16}")


class LedgerError(ValueError):
    pass


def digest(value):
    if not isinstance(value, (bytes, bytearray)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(value).hexdigest()


def candidate_id(prefix, payload):
    return prefix + "-" + digest(payload)[:16]


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise LedgerError("duplicate_decision_key")
    return obj


def load(run):
    """Return {id: decision}. A missing file means no decisions."""
    path = Path(run)/FILE
    if not path.exists():
        return {}
    if not path.is_file() or path.is_symlink():
        raise LedgerError("invalid_decisions_file")
    try:
        data = json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=_unique)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise LedgerError("invalid_decisions_file") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT or set(data) - {"format", "items"}:
        raise LedgerError("invalid_decisions_file")
    items = data.get("items", {})
    if not isinstance(items, dict):
        raise LedgerError("invalid_decisions_file")
    for key, item in items.items():
        if not ID.fullmatch(key) or not isinstance(item, dict):
            raise LedgerError("invalid_decision_id")
        if not set(item) <= {"kind", "decision", "reason", "digest", "note", "fields"}:
            raise LedgerError("invalid_decision_field")
        if not all(isinstance(item.get(k, ""), str) for k in ("kind", "decision", "reason", "digest", "note")):
            raise LedgerError("invalid_decision_field")
    return items


def resolve(candidate, decisions):
    """Return (state, decision) where state is pending, cleared, rejected or invalid."""
    item = decisions.get(candidate["id"])
    if item is None or not item.get("decision", "").strip():
        return "pending", None
    allowed = ALLOWED.get(candidate["kind"], {})
    if (item.get("kind") != candidate["kind"] or item.get("digest") != candidate["digest"]
            or item["decision"] not in allowed):
        return "invalid", item
    if allowed[item["decision"]] == "reject":
        return "rejected", item  # a rejection counts even without a written reason
    if not item.get("reason", "").strip():
        return "invalid", item  # clearing a hold needs a reason
    if not fields_valid(candidate, item):
        return "invalid", item
    return "cleared", item


def _text(fields, name):
    value = fields.get(name, "")
    return value.strip() if isinstance(value, str) else ""


def fields_valid(candidate, item):
    """Check the fields a clearing decision needs. Content checks against the source files
    (for example that a quote is in the answer) are done by the caller through ``check``."""
    kind = candidate["kind"]
    fields = item.get("fields", {})
    if not isinstance(fields, dict):
        return False
    if kind == "request" and item["decision"] == "not_applicable":
        return True  # the reason says why the request does not apply
    if not all(_text(fields, name) for name in FIELDS.get(kind, ())):
        return False
    if kind == "alias" and _text(fields, "evidence_entity") not in candidate.get("options", ()):
        return False
    if not all(_text(fields, name) for name in DECISION_FIELDS.get((kind, item["decision"]), ())):
        return False
    if kind == "comparison" and item["decision"] == "read" and not (
            _text(fields, "subject") in candidate.get("options", ()) and
            _text(fields, "object") in candidate.get("options", ()) and
            _text(fields, "subject") != _text(fields, "object") and
            _text(fields, "relation") in RELATIONS):
        return False
    if kind == "completion":
        stage = _text(fields, "stage")
        run = all(_text(fields, n) for n in ("run_id", "inputs", "outputs", "version"))
        manual = all(_text(fields, n) for n in ("substitute", "scope"))
        if stage not in STAGES or not (run or manual):
            return False
        # r4: an entry that says nothing ("x", "n/a", "same") never counts as a record or a basis.
        import execution_record as record
        if run:
            values = [_text(fields, n) for n in ("run_id", "inputs", "outputs", "version")]
            if any(record.vacuous(v) for v in values):
                return False
            if any(record.same_text(a, b) for i, a in enumerate(values) for b in values[i + 1:]):
                return False
        elif record.vacuous(_text(fields, "substitute"), 8) or record.vacuous(_text(fields, "scope"), 4) \
                or record.same_text(_text(fields, "substitute"), _text(fields, "scope")):
            return False
    check = candidate.get("check")
    return check(fields, item) if check else True


def stale(decisions, candidates):
    """Decision IDs that no longer match a current candidate."""
    current = {c["id"] for c in candidates}
    return sorted(k for k in decisions if k not in current)


def _write_atomic(path, text):
    tmp = path.with_name("." + path.name + ".tmp-" + os.urandom(4).hex())
    with tmp.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, path)


def merge_template(run, candidates, counts=None):
    """Add pending entries for new candidates. A person's entries are never changed or removed;
    the only change to an existing entry is filling its empty fields while its decision is still
    empty, from the candidate's pre-filled values (never the decision or the reason)."""
    run = Path(run)
    path = run/FILE
    if path.exists():
        load(run)  # validate
        data = json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=_unique)
    else:
        data = {"format": FORMAT, "items": {}}
    data.setdefault("items", {})
    added = filled = 0
    for candidate in candidates:
        template = template_fields(candidate)
        entry = data["items"].get(candidate["id"])
        if entry is None:
            entry = {"kind": candidate["kind"], "decision": "", "reason": "",
                     "digest": candidate["digest"]}
            if candidate.get("note"):
                entry["note"] = candidate["note"]
            if template:
                entry["fields"] = template
            if candidate.get("reuse_from") and any(template.values()):
                entry["note"] = reuse_note(candidate)
                filled += 1
            data["items"][candidate["id"]] = entry
            added += 1
        elif not entry.get("decision", "").strip() and any(template.values()):
            fields = entry.setdefault("fields", {})
            if not isinstance(fields, dict):
                continue
            new = {k: v for k, v in template.items()
                   if v and not (isinstance(fields.get(k), str) and fields[k].strip())}
            if new:
                fields.update(new)
                if candidate.get("reuse_from"):
                    entry["note"] = reuse_note(candidate)
                filled += 1
    if added or filled or not path.exists():
        _write_atomic(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    if counts is not None:
        counts["prefilled"] = filled
    return added


def reuse_note(candidate):
    return ((candidate.get("note") or "") + "（記入欄の一部を " + ", ".join(candidate["reuse_from"]) +
            " から引き継ぎました。内容を確かめてから判断と理由を記入してください）")


def template_fields(candidate):
    kind = candidate["kind"]
    names = list(FIELDS.get(kind, ()))
    if kind == "completion":
        names += ["run_id", "inputs", "outputs", "version", "record_sha256", "substitute", "scope"]
    if kind == "comparison":
        names += ["subject", "relation", "object"]
    if kind == "claim":
        names += ["basis", "location"]
    fields = dict.fromkeys(names, "")
    fields.update({k: v for k, v in candidate.get("prefill", {}).items() if k in fields})
    return fields


def write_if_changed(path, text):
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(mode=0o700, exist_ok=True)
    _write_atomic(path, text)
    return True
