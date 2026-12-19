"""Claim-level checks for Rebuttal Lab v2.2 (P1-A).

Pure text functions with no file access:

* quantities bound to a target (entity) and compared with the cited evidence (I-10),
* the direction of comparisons against local results or a cited finding (I-16),
* which reviewer requests an answer covers (I-13),
* sentences that report execution or results of new work (I-14).

All positions are 0-based, end-exclusive offsets in Unicode code points of the text passed in.
Nothing here decides a verdict. The caller turns the returned statuses into reason codes.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
import re
import unicodedata


def norm(text):
    """NFKC plus a plain minus sign. Keeps the length of ordinary text stable for offsets."""
    return unicodedata.normalize("NFKC", text).replace("\u2212", "-")


# ---------------------------------------------------------------------------------------------
# Entities (targets of a number or a comparison)

KINDS = {"group": "group", "groups": "group", "condition": "condition", "arm": "arm",
         "method": "method", "model": "model", "setting": "setting", "variant": "variant",
         "system": "system", "cohort": "cohort", "approach": "method", "version": "variant"}
LABEL = r"(?:[A-Za-z0-9](?![\w-])|[A-Z][A-Za-z0-9]*\d[\w-]*)"
KIND_EN = re.compile(r"(?i:\b(" + "|".join(KINDS) + r"))\s+(" + LABEL + r")")
KIND_JA = [
    (re.compile(r"(?<![A-Za-z0-9])([A-Za-z0-9])\s*群"), "group"),
    (re.compile(r"(?:群|グループ)\s*([A-Za-z0-9])(?![A-Za-z0-9])"), "group"),
    (re.compile(r"(?:手法|方式)\s*([A-Za-z0-9])(?![A-Za-z0-9])"), "method"),
    (re.compile(r"モデル\s*([A-Za-z0-9])(?![A-Za-z0-9])"), "model"),
    (re.compile(r"条件\s*([A-Za-z0-9])(?![A-Za-z0-9])"), "condition"),
]
# A single capital letter used as a name in Japanese prose ("Aの方が高い", "AはBより").
# r2 (re-audit I-16): also a letter that owns a noun or takes an object or case particle
# ("Aの成功率", "Bを上回った", "Bに及ばない", "Aも"), so "Aの成功率はBよりも低い" names both groups.
BARE_JA = re.compile(r"(?<![A-Za-z0-9])([A-Z])(?=\s*(?:の|は|が|と|より|に|を|も|で(?:は|の)))")
# r1 (re-audit I-16): a bare capital letter in English names a group when it is possessive
# ("B's rate"), follows than/vs/of, or is the subject of a reporting verb ("B trailed A").
# "I" and the sentence-initial article "A" before a lower-case noun are never labels.
BARE_EN = re.compile(
    r"(?<![A-Za-z0-9'’])([A-HJ-Z])(?=['’]s\b)"
    r"|\b(?:than|versus|vs\.?|of|over|to|and|behind|below|above)\s([A-HJ-Z])(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9'’])([A-HJ-Z])(?=\s+(?:was|were|had|has|is|scored|showed|achieved|reached|performed|"
    r"trailed|lagged|exceeded|outperformed|underperformed|beat|fell|ranked|remained)\b)")
ROLES = [
    ("ours", re.compile(r"\b(?:ours|our (?:proposed )?(?:method|model|approach|system|framework|"
                        r"algorithm|technique)|(?:the )?proposed (?:method|model|approach|system|"
                        r"framework)|(?:the )?proposed)\b|提案手法|提案モデル|提案法|本手法", re.I)),
    ("baseline", re.compile(r"\b(?:the )?baselines?\b|従来手法|従来法|ベースライン|比較手法", re.I)),
    ("control", re.compile(r"\b(?:the )?control(?: group| condition| arm)?\b|対照群|統制群", re.I)),
    ("treatment", re.compile(r"\b(?:the )?treatment(?: group| condition| arm)?\b|介入群|処置群|実験群",
                             re.I)),
]
# Words that point at something the evidence never names. Never mapped automatically.
UNRESOLVED = re.compile(r"\bour (?:condition|group|arm|setting|variant|version|data|sample|cohort)\b"
                        r"|\bthe (?:new|modified|full|revised|alternative) (?:condition|version|"
                        r"variant|setting|group)\b|我々の条件|本条件|新条件", re.I)
NAME = re.compile(r"\b(?:[A-Z][a-z]*[A-Z0-9][\w.-]*[\w]|[A-Z]{2,}[\w-]*)\b")
NOT_NAMES = {"DOI", "URL", "AC", "PDF", "ID", "OK", "TABLE", "FIG", "API", "CI", "SD", "SE"}


def _drop_overlaps(items):
    items.sort(key=lambda m: (m["start"], -(m["end"] - m["start"])))
    kept, end = [], -1
    for item in items:
        if item["start"] >= end:
            kept.append(item)
            end = item["end"]
    return kept


def entities(text, names=frozenset()):
    """Return mentions [{id, label, start, end}] in order. ``names`` are shared model names."""
    found = []
    for m in KIND_EN.finditer(text):
        kind = KINDS[m[1].lower()]
        found.append(dict(id=f"{kind}:{m[2].lower()}", label=m[2].lower(), start=m.start(), end=m.end()))
    for pattern, kind in KIND_JA:
        for m in pattern.finditer(text):
            found.append(dict(id=f"{kind}:{m[1].lower()}", label=m[1].lower(), start=m.start(),
                              end=m.end()))
    for role, pattern in ROLES:
        for m in pattern.finditer(text):
            found.append(dict(id=role, label="", start=m.start(), end=m.end()))
    for m in UNRESOLVED.finditer(text):
        found.append(dict(id="unresolved:" + m[0].lower(), label="", start=m.start(), end=m.end()))
    for m in NAME.finditer(text):
        if m[0] in names and m[0].upper() not in NOT_NAMES:
            found.append(dict(id="name:" + m[0].lower(), label="", start=m.start(), end=m.end()))
    for m in BARE_JA.finditer(text):
        found.append(dict(id="label:" + m[1].lower(), label=m[1].lower(), start=m.start(), end=m.end()))
    for m in BARE_EN.finditer(text):
        group = 1 if m[1] else 2 if m[2] else 3
        letter, start, end = m[group], m.start(group), m.end(group)
        if letter == "A" and group == 3 and re.fullmatch(r"(?:.*[.!?:])?\s*", text[:start], re.S) \
                and not re.match(r"\s+(?:was|were|had|has|is)\b", text[end:]):
            continue  # sentence-initial article
        found.append(dict(id="label:" + letter.lower(), label=letter.lower(), start=start, end=end))
    return _drop_overlaps(found)


def shared_names(*texts):
    sets = [{m[0] for m in NAME.finditer(t) if m[0].upper() not in NOT_NAMES} for t in texts]
    return frozenset(set.intersection(*sets)) if sets else frozenset()


def resolve_entity(entity_id, evidence_ids, aliases=None):
    """Map an answer entity to one evidence entity, or None. Aliases come from confirmed decisions."""
    aliases = aliases or {}
    if entity_id in aliases:
        return aliases[entity_id]
    if entity_id.startswith("unresolved:"):
        return None
    if entity_id in evidence_ids:
        return entity_id
    if entity_id.startswith("label:"):
        label = entity_id.split(":", 1)[1]
        same = [e for e in evidence_ids if e.split(":", 1)[-1] == label and ":" in e]
        return same[0] if len(same) == 1 else None
    return None


# ---------------------------------------------------------------------------------------------
# Quantities

PERCENT = r"(?:%|percent\b|per cent\b|パーセント)"
POINTS = r"(?:percentage points?\b|points?\b|pp\b|ポイント|ﾎﾟｲﾝﾄ)"
QUANTITY = re.compile(r"(?<![A-Za-z0-9_.])([-+]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+))(?![A-Za-z0-9_.]*\d)\s*(?:(" + PERCENT +
                      r")|(" + POINTS + r"))?", re.I)
COUNT = re.compile(r"(?<![A-Za-z0-9_.])(\d+)\s*(?:/|out of|of)\s*(\d+)(?![A-Za-z0-9_.]*\d)|(?<![A-Za-z0-9_.])(\d+)\s*件中\s*(\d+)\s*件?",
                   re.I)
NOISE = re.compile(r"\[S\d+\]|\bdoi:\s*\S+|https?://\S+|\b(?:19|20)\d{2}[a-z]?\)|\((?:19|20)\d{2}[a-z]?(?=[),;])",
                   re.I)
STRUCT = re.compile(r"(?<!\w)(?:section|sec\.|table|figure|fig\.|reviewer|line|appendix|equation|"
                    r"footnote|comparison|§)[ \t]+(?:[A-Z]\.?)?\d+(?:\.\d+)*[a-z]?", re.I)
CLAUSE = re.compile(r"[;；,，、]|\b(?:and|while|whereas|but|versus|vs\.?|compared (?:with|to))\b"
                    r"|一方(?:で)?|に対し(?:て)?|が、", re.I)
RESPECTIVELY = re.compile(r"\brespectively\b|それぞれ", re.I)


def _blank(text, spans):
    chars = list(text)
    for start, end in spans:
        for i in range(start, end):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def _decimal(token):
    try:
        return Decimal(token.replace(",", ""))
    except InvalidOperation:
        return None


def _places(token):
    token = token.replace(",", "")
    return len(token.split(".", 1)[1]) if "." in token else 0


def quantities(text):
    """Numbers with unit, decimal places and attached counts. Labels and identifiers are blanked."""
    text = norm(text)
    blank = [m.span() for m in NOISE.finditer(text)] + [m.span() for m in STRUCT.finditer(text)]
    blank += [(m.start(2), m.end(2)) for m in KIND_EN.finditer(text)]
    for pattern, _ in KIND_JA:
        blank += [m.span(1) for m in pattern.finditer(text)]
    plain = _blank(text, blank)
    counts = []
    for m in COUNT.finditer(plain):
        num, den = (m[1], m[2]) if m[1] else (m[4], m[3])
        counts.append(dict(num=int(num), den=int(den), start=m.start(), end=m.end()))
    taken = [(c["start"], c["end"]) for c in counts]
    found = []
    for m in QUANTITY.finditer(plain):
        if any(s <= m.start(1) < e for s, e in taken):
            continue
        value = _decimal(m[1])
        if value is None:
            continue
        unit = "%" if m[2] else ("pt" if m[3] else "")
        found.append(dict(value=value, unit=unit, places=_places(m[1]), text=m[0].strip(),
                          start=m.start(), end=m.start() + len(m[0].rstrip()), count=None))
    for c in counts:
        value = Decimal(c["num"]) / Decimal(c["den"]) if c["den"] else None
        found.append(dict(value=value, unit="ratio", places=None, text=plain[c["start"]:c["end"]],
                          start=c["start"], end=c["end"], count=(c["num"], c["den"])))
    found.sort(key=lambda q: q["start"])
    return found, plain


def _clauses(text):
    bounds, last = [], 0
    for m in CLAUSE.finditer(text):
        bounds.append((last, m.start()))
        last = m.end()
    bounds.append((last, len(text)))
    sentence_ends = [m.end() for m in re.finditer(r"[.!?。！？](?=\s|$)", text)]
    result = []
    for start, end in bounds:
        cuts = [start] + [p for p in sentence_ends if start < p < end] + [end]
        result.extend(zip(cuts, cuts[1:]))
    return result


def facts(text, names=frozenset()):
    """Bind each number to one entity: same clause first, then ``respectively`` pairing.

    A percentage and a count in the same clause describe one value; the count is kept as its
    denominator. Returns [{entity or None, value, unit, places, count, start, end, text}].
    """
    text = norm(text)
    found, plain = quantities(text)
    mentions = entities(text, names)
    result = []
    for start, end in _clauses(plain):
        local = [q for q in found if start <= q["start"] < end]
        if not local:
            continue
        counts = [q for q in local if q["count"]]
        shares = [q for q in local if not q["count"]]
        if (len(counts) == 1 and len(shares) == 1 and shares[0]["unit"] in ("%", "")
                and _describes(shares[0], counts[0])):
            shares[0]["count"] = counts[0]["count"]
            local = shares
        who = [e for e in mentions if start <= e["start"] < end]
        for q in local:
            before = [e for e in who if e["end"] <= q["start"]]
            after = [e for e in who if e["start"] >= q["end"]]
            chosen = before[-1] if before else (after[0] if len(who) == 1 else None)
            result.append(dict(q, entity=chosen["id"] if chosen else None))
    # "X and Y reached 40% and 30%, respectively": pair in order within the sentence.
    for sentence in re.finditer(r"[^.!?。！？]+[.!?。！？]?", plain):
        if not RESPECTIVELY.search(sentence[0]):
            continue
        s, e = sentence.span()
        who = [m for m in mentions if s <= m["start"] < e]
        nums = [r for r in result if s <= r["start"] < e]
        if len(who) >= 2 and len(who) == len(nums):
            for m, r in zip(who, nums):
                r["entity"] = m["id"]
    return result


def _forms(value, unit, places):
    if value is None:
        return []
    forms = [(value, unit, places)]
    if unit == "%":
        forms.append((value / 100, "", None if places is None else places + 2))
    elif unit == "" and Decimal(0) <= value <= Decimal(1):
        forms.append((value * 100, "%", None if places is None else max(places - 2, 0)))
    elif unit == "ratio":
        forms.append((value, "", None))
        forms.append((value * 100, "%", None))
    return forms


def _close(answer, places, evidence):
    """Equal, or the evidence rounds (half to even) to the answer at the answer's precision."""
    if answer == evidence:
        return True
    if places is None:
        return False
    step = Decimal(1).scaleb(-places)
    exponent = evidence.as_tuple().exponent
    if isinstance(exponent, int) and -exponent <= places:
        return False  # the evidence is not more precise; rounding cannot explain a difference
    return evidence.quantize(step, rounding=ROUND_HALF_EVEN) == answer


def _describes(share, count):
    """A share and a count are one value only when the count gives that share (30% is not 4 of 10)."""
    num, den = count["count"]
    if not den:
        return False
    ratio = Decimal(num) / Decimal(den)
    value = ratio * 100 if share["unit"] == "%" else ratio
    places = share["places"] if share["places"] is not None else 0
    return _close(share["value"], places, value) or value == share["value"]


def equivalent(a, b):
    """True when answer fact ``a`` states the same quantity as evidence fact ``b``."""
    for av, au, ap in _forms(a["value"], a["unit"], a["places"]):
        for bv, bu, _ in _forms(b["value"], b["unit"], b["places"]):
            if au == bu and (au != "ratio" or a["count"] == b["count"]) and _close(av, ap, bv):
                return True
    return False


def same_digits(a, b):
    return a["value"] is not None and b["value"] is not None and a["value"] == b["value"]


def number_supported(value, percent, evidence_numbers):
    """For the v2.1 bag-of-numbers check: (Decimal, is_percent) against a set of such pairs."""
    exp = value.as_tuple().exponent
    places = -exp if isinstance(exp, int) and exp < 0 else 0
    a = dict(value=value, unit="%" if percent else "", places=places, count=None)
    for v, p in evidence_numbers:
        exp = v.as_tuple().exponent
        b = dict(value=v, unit="%" if p else "", places=-exp if isinstance(exp, int) and exp < 0 else 0,
                 count=None)
        if equivalent(a, b):
            return True
    return False


def compare(answer, evidence, aliases=None):
    """Compare every number in ``answer`` with the facts in ``evidence``.

    Status per number: matched, target_mismatch, count_mismatch, unit_mismatch, mismatch,
    alias_unconfirmed or unbound. Only ``matched`` counts as confirmed by the machine.
    """
    names = shared_names(norm(answer), norm(evidence))
    told = facts(evidence, names)
    known = {f["entity"] for f in told if f["entity"]}
    rows = []
    for fact in facts(answer, names):
        target = resolve_entity(fact["entity"], known, aliases) if fact["entity"] else None
        same_value = [f for f in told if equivalent(fact, f)]
        row = dict(entity=fact["entity"], evidence_entity=target, value=fact["text"],
                   start=fact["start"], end=fact["end"])
        if fact["entity"] and target is None:
            # Never guessed: the person maps the name (or the value is simply not there).
            row["status"] = "alias_unconfirmed" if same_value or not told else "mismatch"
            if same_value or any(f["entity"] is None for f in told):
                row["status"] = "alias_unconfirmed"
        elif target is None:
            row["status"] = "unbound" if same_value else "mismatch"
        else:
            mine = [f for f in told if f["entity"] == target]
            hit = [f for f in mine if equivalent(fact, f)]
            if hit:
                bad = [f for f in hit if fact["count"] and f["count"] and fact["count"] != f["count"]]
                row["status"] = "count_mismatch" if bad and len(bad) == len(hit) else "matched"
            elif any(f["entity"] and f["entity"] != target for f in same_value):
                row["status"] = "target_mismatch"
            elif any(same_digits(fact, f) for f in mine):
                row["status"] = "unit_mismatch"
            elif same_value:
                row["status"] = "unbound"  # the value exists only without a stated target
            else:
                row["status"] = "mismatch"
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------------------------
# Direction of comparisons (I-16)

UP = (r"higher|greater|larger|more|better|increased|outperform(?:s|ed)?|exceed(?:s|ed)?|"
      r"surpass(?:es|ed)?|superior|above|ahead|beat|beats|outpac(?:es|ed)|top(?:s|ped)")
# r1 (re-audit I-16): "trailed", "lagged", "below", "behind", "fell short" say the subject is lower.
DOWN = (r"lower|smaller|fewer|less|worse|decreased|underperform(?:s|ed)?|inferior|below|behind|"
        r"trail(?:s|ed)?|lag(?:s|ged)?|short")
UNRANKED = re.compile(r"\b(?:better|worse|outperform(?:s|ed)?|underperform(?:s|ed)?|superior|inferior)\b",
                      re.I)
COMPARATIVE = re.compile(
    r"\b(?:was|were|is|are|had|has|have|showed|shows|produced|produces|achieved|achieves|yielded|"
    r"yields|reached|scored|performed|performs|gave|gives|obtained|fell|falls|remained|remains|ranked|"
    r"stayed|came)\b[^.;]{0,40}?\b(" + UP + "|" + DOWN +
    r")\b|\b(" + UP + "|" + DOWN + r")\b(?=[^.;]{0,40}\bthan\b)|\b(outperform(?:s|ed)?|exceed(?:s|ed)?|"
    r"surpass(?:es|ed)?|underperform(?:s|ed)?|trail(?:s|ed)?|lag(?:s|ged)?|beat(?:s)?|outpac(?:es|ed)|"
    r"top(?:s|ped))\b"
    r"|(の方が|より(?:も)?|に比べ(?:て)?|と比べ(?:て)?|と比較して)[^。]{0,20}?(高|多|大き|低|少な|小さ|優れ|劣)"
    r"|(上回|下回|凌|しの(?=[いがぎぐげご]))", re.I)
# r3 (re-audit r2 counterexample 1): 凌ぐ / しのぐ say the subject is higher than the noun marked by を.
JA_UP = ("高", "多", "大き", "優れ", "上回", "凌", "しの")


def _polarity(word):
    word = word.lower()
    if any(word.startswith(w) for w in JA_UP):
        return 1
    if word[:1] in "低少小劣下":
        return -1
    return 1 if re.fullmatch(UP, word, re.I) else -1


def comparisons(text, names=frozenset()):
    """Comparison statements: [{subject, object, polarity, ranked, start, end}]."""
    text = norm(text)
    mentions = entities(text, names)
    found = []
    for sentence in re.finditer(r"[^.!?。！？\n]+[.!?。！？]?", text):
        s, e = sentence.span()
        body = sentence[0]
        m = COMPARATIVE.search(body)
        if not m:
            continue
        word = m[1] or m[2] or m[3] or m[5] or m[6]
        who = [x for x in mentions if s <= x["start"] < e]
        pos = s + m.start()
        subject = obj = None
        than = re.search(r"\bthan\b", body[m.start():], re.I)
        yori = re.search(r"([A-Za-z0-9]|群|法|手法|ン)\s*(?:より(?:も)?|に比べ(?:て)?|と比べ(?:て)?|と比較して)",
                         body)
        before = [x for x in who if x["end"] <= pos]
        after = [x for x in who if x["start"] >= s + m.end()]
        inside = [x for x in who if pos <= x["start"] < s + m.end()]
        if than:
            tpos = s + m.start() + than.end()
            obj = next((x for x in who if x["start"] >= tpos), None)
            subject = (before[-1] if before else None)
        elif m[6] and len(before) >= 2 and any(re.match(r"\s*を", text[x["end"]:]) for x in before):
            # v2.2 final: "群Aは群Bを下回った" — the noun marked by を is what is exceeded or
            # undercut; the subject is the other one, not simply the nearest noun.
            obj = next(x for x in reversed(before) if re.match(r"\s*を", text[x["end"]:]))
            subject = next((x for x in reversed(before) if x["id"] != obj["id"]), None)
        elif yori and len(who) >= 2:
            ypos = s + yori.end()
            obj = max((x for x in who if x["end"] <= ypos), key=lambda x: x["end"], default=None)
            subject = next((x for x in who if x is not obj), None)
        else:
            near = re.match(r"\s*(?:in|for|with|under|among)\s+", body[m.end():], re.I)
            if near and after:
                subject = after[0]
            elif before:
                subject = before[-1]
            elif inside:
                subject = inside[0]
            obj = next((x for x in who if subject and x["id"] != subject["id"]), None)
        # r2 (re-audit I-16): the side marked as the standard of comparison ("Bより", "Bの成功率
        # よりも", "than B", "compared with B") is the object and never the subject. The subject is
        # the other side; when the sentence names no other side, or several, it stays unknown and
        # a person reads the sentence. It is never filled in as "the other group".
        marked = {x["id"] for x in who if _object_marked(text, x)}
        if marked:
            if len(marked) == 1:
                obj = next(x for x in who if x["id"] in marked)
                others = []
                for x in who:
                    if x["id"] not in marked and x["id"] not in [o["id"] for o in others]:
                        others.append(x)
                if subject is not None and subject["id"] not in marked:
                    pass  # the rule's own choice is a side that is not the standard
                elif len(others) == 1:
                    subject = others[0]
                else:
                    subject = None
                if subject is not None and len(others) > 1:
                    topic = [x for x in others if _topic_marked(text, x)]
                    subject = topic[0] if len({x["id"] for x in topic}) == 1 else None
            else:
                subject = obj = None
        found.append(dict(subject=subject["id"] if subject else None, object=obj["id"] if obj else None,
                          polarity=_polarity(word), ranked=not UNRANKED.fullmatch(word),
                          start=s, end=e, word=word, standard=bool(marked)))
    return found


# r2: phrases that mark the standard of a comparison. Japanese allows a possessive noun between
# the name and the marker ("Bの成功率よりも"); English allows "that of" / "the rate in".
_JA_STANDARD = re.compile(r"\s*(?:の[^\s、。，,はがをにでとも]{1,12})?\s*(?:より(?:も)?|に比べ(?:て|ると)?|と比べ(?:て|ると)?|"
                          r"と比較(?:して|すると)?|に対して|を(?=[^。]{0,24}(?:上回|下回|超え|しの|凌)))")
_EN_STANDARD = re.compile(r"\b(?:than|compared (?:with|to)|relative to|versus|vs\.?|in comparison (?:with|to))\s+"
                          r"(?:(?:that|those)\s+(?:of|in|for)\s+|the\s+[\w-]+(?:\s+[\w-]+)?\s+(?:of|in|for)\s+)?$",
                          re.I)
_JA_TOPIC = re.compile(r"\s*(?:の[^\s、。，,はがをにでとも]{1,12})?\s*(?:は|が|で(?:は)?)")


def _object_marked(text, mention):
    return bool(_JA_STANDARD.match(text, mention["end"]) or _EN_STANDARD.search(text[:mention["start"]]))


def _topic_marked(text, mention):
    return bool(_JA_TOPIC.match(text, mention["end"]))


def direction(text, evidence_values, aliases=None, names=frozenset()):
    """Check each comparison against {entity: Decimal}. Status: consistent, reversed, unresolved."""
    known = set(evidence_values)
    rows = []
    for c in comparisons(text, names):
        subject = resolve_entity(c["subject"], known, aliases) if c["subject"] else None
        obj = resolve_entity(c["object"], known, aliases) if c["object"] else None
        if subject and not obj and len(known) == 2:
            obj = next(e for e in known if e != subject)
        row = dict(c, evidence_subject=subject, evidence_object=obj)
        if not subject or not obj or subject == obj:
            row["status"] = "unresolved"
        elif not c["ranked"]:
            row["status"] = "unresolved"  # better/worse depends on the metric's desired direction
        else:
            a, b = evidence_values[subject], evidence_values[obj]
            ok = a > b if c["polarity"] > 0 else a < b
            row["status"] = "consistent" if ok else "reversed"
        rows.append(row)
    return rows


def evidence_values(text):
    """One value per entity from rendered results or a finding; entities with several values drop out."""
    values = {}
    for f in facts(text):
        if not f["entity"] or f["value"] is None:
            continue
        v = f["value"] / 100 if f["unit"] == "%" else f["value"]
        values.setdefault(f["entity"], set()).add(v)
    return {k: next(iter(v)) for k, v in values.items() if len(v) == 1}


# ---------------------------------------------------------------------------------------------
# Requests (I-13)

# v2.2 final: a Japanese sentence after an English one ("Please report X. Zも追加してください。")
# starts a new sentence too, so its request is counted on its own.
SENTENCE = re.compile(r"(?<=[.?!])\s+(?=[\"'(\[A-Z0-9\u3040-\u30ff\u4e00-\u9fff])|(?<=[。？！?!])\s*|\n\s*\n|\n(?=\s*(?:[-*•]|\d+[.)])\s)")
REQUEST = re.compile(
    r"\?|？|\b(?:please|kindly|could you|can you|would you|would like|i'd like|should|must|need(?:s)? to|"
    r"it would be (?:good|helpful|better|useful|nice|interesting|important)|i (?:suggest|recommend|"
    r"encourage|wonder|ask)|why|how (?:do|does|did|is|are|was|were|would|can)|whether)\b"
    r"|^\s*(?:[-*•]|\d+[.)])?\s*(?:also\s+)?(?:clarify|explain|provide|report|discuss|compare|justify|"
    r"include|add|show|address|specify|evaluate|elaborate|describe|consider|cite|define|"
    # r2 (re-audit I-13): more request verbs, so "and state the license" is a request of its own.
    r"state|give|indicate|mention|summari[sz]e|outline|quantify|motivate|analy[sz]e|detail)(?![\w-])"
    r"|ください|下さい|してほしい|して欲しい|べき|必要があ|求め|願い|検討|なぜ|どのよう|いただけ", re.I)
CONCERN = re.compile(
    r"\b(?:unclear|not clear|lacks?|lacking|is missing|are missing|missing|insufficient|limited|"
    r"not convinc\w*|unconvinc\w*|concern\w*|weakness\w*|problem\w*|questionable|overclaim\w*|"
    r"not (?:supported|justified)|unsupported|confus\w*|inconsistent)\b"
    r"|不明確|不明|不十分|欠け|欠如|懸念|問題|疑問|曖昧|分かりにく|わかりにく", re.I)
PRAISE = re.compile(r"\b(?:well[- ]written|interesting|novel|strong|clearly written|nice|good|excellent|"
                    r"important|enjoyed|commend\w*|solid|thorough)\b|興味深|評価でき|優れ|明快|よく書け|"
                    r"有意義|丁寧", re.I)
COURTESY = re.compile(
    r"^\s*(?:thank(?:s| you)\b|we (?:sincerely |greatly |really )?(?:thank|appreciate)\b|we are "
    r"(?:very )?grateful|we appreciate\b|(?:this is a |a )?(?:good|great|"
    r"fair|valid|excellent|helpful) (?:point|question|suggestion|comment)\b|"
    r"we (?:fully |completely |entirely )?agree(?: with (?:the|this) reviewer(?:'s (?:point|comment))?)?[.!]?$|"
    r"ありがとうございま|ご指摘(?:いただき|を)?(?:誠に)?ありがとう|貴重な|感謝(?:いたします|します|申し上げ)|"
    r"ご意見(?:を)?(?:いただき)?ありがとう|ご質問(?:を)?(?:いただき)?ありがとう|ご提案(?:を)?(?:いただき)?ありがとう)",
    re.I)
BACKGROUND = re.compile(
    r"^\s*(?:the reviewer|reviewer \d+|you)\s+(?:(?:rightly|correctly|also|further|kindly|helpfully)\s+)?"
    r"(?:asks?|asked|requests?|requested|"
    r"suggests?|suggested|notes?|noted|points? out|pointed out|mentions?|mentioned|raises?|raised|"
    r"is concerned|was concerned|comments?|commented|wonders?|wondered)\b"
    r"|^\s*(?:査読者|レビュアー|評者)[^。]{0,30}(?:指摘|質問|要望|提案)(?:され|して|いただ)", re.I)
DECLINE = re.compile(r"\b(?:we (?:respectfully )?(?:disagree|decline|did not|do not|cannot|could not|will not|"
                     r"won't|can't)|beyond the scope|out of scope|not feasible|not possible|not applicable)\b"
                     r"|範囲外|対象外|行わない|行いません|困難|できません|しません", re.I)
REASON = re.compile(r"\b(?:because|since|as|due to|given that|owing to|so that)\b|ため|ので|から|による", re.I)
STOP = set("""a an the and or of to in on for with by at from as is are was were be been being this that
these those it its their there here we our you your i me my they them he she his her not no do does did
also more most less some any all each such than then so very can could would should will may might must
please kindly authors author paper manuscript work study reviewer comment like see would want need
provide clarify explain discuss report show add include describe address specify evaluate elaborate
consider justify compare define cite about into what why how which whether if when where who whom
state give indicate mention summarize summarise outline quantify motivate analyze analyse detail distinguish""".split())


def sentences(text):
    """Split into stripped sentence strings that appear in order in ``text``."""
    return [p.strip() for p in SENTENCE.split(text) if p and p.strip()]


def classify_sentence(sentence):
    if REQUEST.search(sentence):
        return "request"
    if CONCERN.search(sentence):
        return "concern"
    if PRAISE.search(sentence):
        return "praise"
    return "statement"


def request_items(comment):
    """Group a comment into items that each need an answer.

    Every request or concern sentence starts an item; neighbouring statements attach to it.
    Returns [(text, kind)] where kind is request, concern, praise or general.
    """
    parts = sentences(comment)
    if not parts:
        return []
    kinds = [classify_sentence(p) for p in parts]
    asks = [i for i, k in enumerate(kinds) if k in ("request", "concern")]
    if not asks:
        kind = "praise" if all(k == "praise" for k in kinds) or (
            "praise" in kinds and all(k in ("praise", "statement") for k in kinds)
            and not any(len(p.split()) > 25 for p in parts)) else "general"
        return [(_span(comment, parts[0], parts[-1]), kind)]
    items = []
    starts = [0] + asks[1:]
    for n, first in enumerate(starts):
        last = (starts[n + 1] - 1) if n + 1 < len(starts) else len(parts) - 1
        # A concern followed directly by the request that resolves it is one item.
        items.append([first, last])
    merged = []
    for first, last in items:
        if merged and kinds[merged[-1][1]] == "concern" and kinds[first] == "request" and \
                merged[-1][1] == first - 1 and all(kinds[i] != "request" for i in range(merged[-1][0], first)):
            merged[-1][1] = last
        else:
            merged.append([first, last])
    return [(_span(comment, parts[a], parts[b], parts[:a]),
             "request" if any(kinds[i] == "request" for i in range(a, b + 1)) else "concern")
            for a, b in merged]


def _span(text, first, last, before=()):
    cursor = 0
    for p in before:
        cursor = text.index(p, cursor) + len(p)
    start = text.index(first, cursor)
    end = text.index(last, start) + len(last)
    return text[start:end]


def keywords(text):
    text = norm(text)
    words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9-]*", text)
             if (len(w) >= 3 or re.fullmatch(r"[A-Za-z]+\d+", w)) and w.lower() not in STOP}
    # A single capital letter names something ("method X"); "A" is not the article here.
    for m in re.finditer(r"(?<![A-Za-z0-9'])([A-Z])(?![A-Za-z0-9'])", text):
        if m[1] == "I" or (m[1] == "A" and re.fullmatch(r"(?:.*[.!?:])?\s*", text[:m.start()], re.S)
                             and re.match(r"\s+[a-z]", text[m.end():])):
            continue  # the pronoun, or the article at the start of a sentence
        words.add("letter:" + m[1])
    words |= {w.lower().rstrip("s") for w in words if len(w) > 4}
    words |= {_stem(w) for w in words if not w.startswith("letter:")}  # r1: sampling ~ sampled
    for run in re.findall(r"[\u30a0-\u30ff\u4e00-\u9fff]{2,}", text):
        words |= {run[i:i + 2] for i in range(len(run) - 1)} - JA_STOP
    return words


# r1: request verbs that say what kind of answer is wanted, not what it is about.
JA_STOP = {"説明", "報告", "追加", "議論", "検討", "記載", "明記", "提示", "記述", "追記", "修正",
           "考察", "確認", "明確", "対応", "指摘", "回答", "本文", "論文", "著者", "ださ"}


_LEMMA = {"choice": "choos", "choices": "choos", "chose": "choos", "chosen": "choos", "choose": "choos",
          "choosing": "choos", "chooses": "choos"}


def _stem(word):
    if word in _LEMMA:
        return _LEMMA[word]
    for suffix in ("ations", "ation", "ings", "ing", "edly", "ed", "es", "s", "ly"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[:-len(suffix)]
    return word


def answer_sentences(answer):
    """[(sentence, role)] where role is courtesy, background, decline, or answer."""
    rows = []
    for s in sentences(re.sub(r"\[S\d+\]", " ", answer)):
        if not re.search(r"[^\W\d_]", s):
            continue
        if COURTESY.search(s) and not re.search(r"\b(?:we|i)\s+(?:have|now|added|revised|will|ran|report)",
                                                re.sub(r"^\s*thank[^.,;]*[,;]", "", s, flags=re.I), re.I):
            rows.append((s, "courtesy"))
        elif BACKGROUND.search(s):
            rows.append((s, "background"))
        elif DECLINE.search(s):
            rows.append((s, "decline"))
        else:
            rows.append((s, "answer"))
    return rows


def request_coverage(comment, answer, quotes=None):
    items = request_items(comment)
    return items, cover(items, answer, quotes)


def role_of(quote, answer):
    """Role of the answer sentences a quote lies in (courtesy, background, decline, answer)."""
    roles = [r for s, r in answer_sentences(answer) if quote in s or s in quote]
    return roles


def cover(items, answer, quotes=None, declared=None):
    """Status per item: answered, declined, decline_without_reason, courtesy_only, unresolved, praise.

    ``quotes`` maps an item index to the answer quote the author linked (verified by the caller).
    ``declared`` maps an item index to declined or not_applicable (the reason is checked by the
    caller). A quote that is courtesy or background never answers anything.
    """
    declared = declared or {}
    comment_words = set().union(*(keywords(t) for t, _ in items)) if items else set()
    comment_text = " ".join(t for t, _ in items)
    rows = answer_sentences(answer)
    substantive = [(s, r) for s, r in rows if r in ("answer", "decline")]
    quotes = quotes or {}
    result = []
    for i, (text, kind) in enumerate(items):
        if kind == "praise":
            result.append(dict(item=i, kind=kind, status="praise"))
            continue
        linked = quotes.get(i)
        if linked is not None:
            roles = [r for s, r in rows if s in linked or linked in s]
            if roles and all(r in ("courtesy", "background") for r in roles):
                status = "courtesy_only"
            elif declared.get(i) in ("declined", "not_applicable"):
                status = declared[i]
            elif any(r == "decline" for r in roles):
                status = "declined" if REASON.search(linked) else "decline_without_reason"
            else:
                status = "answered"
            result.append(dict(item=i, kind=kind, status=status, linked=True))
            continue
        if declared.get(i):
            result.append(dict(item=i, kind=kind, status="unresolved"))  # a decline must be stated
            continue
        if not substantive:
            # r2 (re-audit): a comment that asks nothing and finds no fault ("The writing is lucid.")
            # is answered by thanks, even when its wording is not in the praise list. A comment
            # with a limiting or negative word ("only one dataset") still needs a real answer.
            if rows and kind == "general" and not LIMITING.search(text) and EVALUATIVE.search(text):
                result.append(dict(item=i, kind=kind, status="acknowledged"))
            else:
                result.append(dict(item=i, kind=kind, status="courtesy_only" if rows else "unresolved"))
            continue
        # r1 (re-audit I-13): every request is matched on its own, also when it is the only one.
        # A comment with one request used to accept any substantive sentence as its answer, so
        # "We sampled randomly." answered "explain sampling and justify the threshold".
        # A comment with no request or concern sentence ("general") names nothing to match, so any
        # substantive sentence answers it, as before.
        wanted = keywords(text)
        pool = [(s, r) for s, r in substantive if wanted & keywords(s)]
        if kind == "general" and sum(1 for _, k in items if k != "praise") == 1:
            result.append(dict(item=i, kind=kind, status="answered"))
            continue
        if not pool:
            result.append(dict(item=i, kind=kind, status="unresolved", why="no_matching_sentence",
                               missing=[text]))
            continue
        if all(r == "decline" for _, r in pool):
            reason = any(REASON.search(s) for s, _ in pool)
            result.append(dict(item=i, kind=kind, status="declined" if reason else "decline_without_reason"))
            continue
        if kind == "general":
            result.append(dict(item=i, kind=kind, status="answered"))
            continue
        # r2 (re-audit I-13): a shared word is not an answer. Each object a request lists needs its
        # own answer sentence, the sentence must say something the comment does not (a repeat of
        # the reviewer's words is not an answer), and a request for a reason needs a reason.
        answers = [s for s, r in pool if r == "answer"]
        split, parts = facet_split(text)
        missing = [f for f in parts if not any(keywords(f) & keywords(s) and _says_more(s, comment_words, comment_text)
                                               for s in answers)]
        if missing:
            why = "repetition_only" if len(missing) == len(parts) and any(
                keywords(f) & keywords(s) for f in parts for s in answers) else \
                "split_uncertain" if split == "uncertain" else "object_unanswered"
            result.append(dict(item=i, kind=kind, status="unresolved", why=why, missing=missing,
                               facets=parts))
        elif REASON_ASK.search(text) and not any(REASON_GIVEN.search(s) for s in answers
                                                  if keywords(text) & keywords(s)):
            result.append(dict(item=i, kind=kind, status="unresolved", why="reason_missing",
                               missing=[text], facets=parts))
        else:
            result.append(dict(item=i, kind=kind, status="answered", facets=parts))
    return result


# r2 (re-audit I-13) -------------------------------------------------------------------------
# A positive evaluation in a shape, not a word list: "is lucid", "is well organized", "a pleasure".
EVALUATIVE = re.compile(
    r"\b(?:is|are|was|were|reads|seems?|looks?)\s+(?:(?:very|well|highly|quite|really|remarkably|"
    r"particularly|exceptionally|generally|overall)\s+)*[a-z]+(?:ly|ed|ful|ous|ive|ble|ic|id|ent|ant|ing|"
    r"ar|ise|ize|al|ite|ne|ct)\b"
    r"|\b(?:pleasure|enjoy\w*|appreciat\w*|impress\w*|compelling|elegant|commend\w*|congratulat\w*|"
    r"valuable|useful|insightful|convincing|clear|clean|neat|rigorous|careful|timely|welcome)\b"
    r"|やすい|良い|よい|素晴らし|見事|丁寧|明快|明確|わかりやす|分かりやす|興味深|面白|価値|有用|意義|評価でき|感銘",
    re.I)
LIMITING = re.compile(
    r"\b(?:only|just|merely|single|small|few|little|limited|narrow|outdated|old|weak|lacks?|lacking|"
    r"without|no|not|none|never|missing|however|but|although|though|yet|unclear|unfortunately|"
    r"difficult|hard|could|would|should|might|may|whereas|rather|too|overly|less|fail\w*)\b"
    r"|のみ|だけ|限ら|少な|古い|狭|弱|しかし|ただし|ない|ず|難し|にく|欠|不足|残念|べき|ほうが|方が", re.I)
REASON_ASK = re.compile(r"\b(?:why|justif\w*|rationale|reasons?|reasoning|motivat\w*)\b|なぜ|理由|根拠|妥当性",
                        re.I)
REASON_GIVEN = re.compile(
    r"\b(?:because|since|due to|given that|owing to|so that|in order to|follows?|followed|following|"
    r"based on|chosen|chose|selected|determined|motivated|according to|in line with|consistent with|"
    r"to (?:match|follow|avoid|ensure|keep|reduce|allow|balance|maximi[sz]e|minimi[sz]e))\b"
    r"|ため|ので|から|に基づ|に従|に倣|選ん|選び|選定|決め|定め|設定し|理由は|根拠は|による", re.I)
_EXAMPLES = re.compile(r"\b(?:such as|e\.g\.|for example|for instance|including|like)\b|など|例えば", re.I)
_RELATION = re.compile(r"\b(?:between|both|whether|either|difference|differences|trade-?offs?|relationship|"
                       r"correlation|interaction|ratio)\b|の違い|の差|の関係|間の|両方|か否か|かどうか", re.I)
_EN_LIST = re.compile(r"\s*,\s*(?:and|or)\s+|\s*,\s+|\s+(?:and|or|as well as|along with)\s+", re.I)
_JA_LIST = re.compile(r"(?<=[\u30a0-\u30ff\u4e00-\u9fffA-Za-z0-9])と\s*[、，]|、|，|および|及び|ならびに|並びに"
                      # r3 (re-audit r2 counterexample 3): "ファイル形式と、保存期間を" lists two nouns.
                      # "データ形式とライセンスを明記" lists two nouns joined by と before を or について.
                      r"|(?<=[\u30a0-\u30ff\u4e00-\u9fffA-Za-z0-9])と(?=(?:その|それらの|それぞれの|各|この)?"
                      r"[\u30a0-\u30ff\u4e00-\u9fffA-Za-z0-9]"
                      r"[^。、と]*?(?:を|について|に関して))")
_SUBORDINATE = re.compile(r"^(?:since|because|as|which|that|so|if|when|while|where|to|for|given|"
                          r"otherwise|then|e\.g\.|i\.e\.)\b", re.I)


def facets(unit):
    """The objects one request lists, each to be answered: "report precision, recall and F1" has
    three. A request that relates things ("the difference between X and Y"), gives examples
    ("such as X and Y") or has no list stays one facet. Pieces with no content word join the
    piece before them, so a split never creates an empty requirement. A split the rules are not
    sure of (see facet_split) is reported here as one facet."""
    state, pieces = facet_split(unit)
    return pieces if state == "list" else [unit.strip()]


def facet_split(unit):
    """r3 (re-audit r2 counterexample 3): the split in three states.

    ("list", pieces): the request lists objects and each needs its own answer.
    ("single", [text]): nothing to split.
    ("uncertain", pieces): the request has separators but the rules cannot tell a list from a
    sequence ("表を見直し、誤りがあれば修正"). Each candidate piece must then be answered, and a
    request that is not answered piece by piece waits for a person with the pieces' places,
    instead of being matched as one request."""
    text = unit.strip()
    head = _EXAMPLES.split(text, 1)[0]
    if _RELATION.search(head):
        return "single", [text]
    uncertain = False
    if JA_CHAR_RE.search(head) and not re.search(r"[A-Za-z]{3,}", head):
        raw = [p for p in _JA_LIST.split(head)]
        # Only noun phrases are listed; "表を見直し、誤りがあれば修正" is a sequence, not a list.
        uncertain = any(p and not re.search(r"[\u30a0-\u30ff\u4e00-\u9fffA-Za-z0-9]$", p.strip())
                        for p in raw[:-1])
    else:
        commas = len(re.findall(r",", head))
        raw = _EN_LIST.split(head)
        if commas and not re.search(r",\s*(?:and|or)\s", head, re.I) and \
                any(len(p.split()) > 4 for p in head.split(",")[1:]):
            raw = re.split(r"\s+(?:and|or|as well as|along with)\s+", head, flags=re.I)  # a clause, not a list
    pieces = []
    for p in (x.strip() for x in raw if x and x.strip()):
        # r3: in an uncertain split a piece with no content word is kept as its own requirement
        # (it waits for a person) instead of being folded into the piece before it.
        if pieces and (_SUBORDINATE.match(p) or not _content(p) and (not uncertain or _connective(p))):
            pieces[-1] = pieces[-1] + " " + p
        else:
            pieces.append(p)
    if pieces and not _content(pieces[0]) and (not uncertain or _connective(pieces[0])) and len(pieces) > 1:
        pieces[1] = pieces[0] + " " + pieces[1]
        pieces.pop(0)
    if len(pieces) < 2:
        return "single", [text]
    return ("uncertain" if uncertain else "list"), pieces


def _connective(piece):
    """A piece with no kanji, katakana, letter or digit ("また", "さらに"): a joining word, never a
    requirement of its own."""
    return not re.search(r"[\u30a0-\u30ff\u4e00-\u9fffA-Za-z0-9]", piece)


# r3: kanji that only say what kind of answer is wanted (教えて, 示して, 説明, 記載, 修正 ...).
_JA_ASK_KANJI = set("教示説明記述書載加追修正確認願答報告")


def _content(piece):
    if keywords(piece) or re.search(r"\b(?![Ii]\b)[A-Za-z]\w*\d\w*|\b[A-Z]{2,}\b", piece):
        return True
    # r3 (evaluation run 1, Q07): a one-kanji object ("その版を教えて") is content; it has no
    # two-character keyword, so its answer cannot be matched and waits for a person.
    return any(ch not in _JA_ASK_KANJI for ch in re.findall(r"[\u30a0-\u30ff\u4e00-\u9fff]", piece))


JA_CHAR_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def _says_more(sentence, comment_words, comment=""):
    """True when the answer sentence has a content word, a number or a pointer to a place in the
    paper ("Table 3", "3節") that the comment does not have."""
    if keywords(sentence) - comment_words - ANSWER_STOP:
        return True
    numbers = set(re.findall(r"\d+(?:\.\d+)?", norm(sentence))) - set(re.findall(r"\d+(?:\.\d+)?", norm(comment)))
    return bool(numbers)


ANSWER_STOP = {"now", "revised", "revision", "added", "addressed", "clarified", "updated", "manuscript",
               "paper", "section", "thank", "thanks", "reviewer", "point", "agree", "agreed", "note",
               "noted", "indeed", "accordingly", "respond", "response", "describe", "described",
               "explained", "stated", "provided", "reported", "discussed", "mentioned", "included",
               "addres", "clarifi", "updat", "includ", "describ", "explain", "provid", "report",
               "discuss", "mention", "detail", "details", "detailed"}


# ---------------------------------------------------------------------------------------------
# Execution and result claims (I-14)

FUTURE = re.compile(r"\b(?:will|would|shall|plan(?:s|ned)? to|intend(?:s|ed)? to|going to|aim to|"
                    r"could|can|may|might|propose to|in future work|in the camera-ready)\b"
                    r"|予定|つもり|今後|したい|します(?:。|$)|する(?:。|$)|検討します", re.I)
WORK = r"(?:experiments?|ablations?|analys[ie]s|evaluations?|runs?|re-?runs?|tests?|studies|study|" \
       r"simulations?|benchmarks?|replications?|re-?training|trials?|comparisons?|measurements?)"
RESULT = re.compile(
    r"\b(?:running|re-?running|repeating|performing|conducting|adding)\b[^.]{0,60}\b(?:revealed|showed|"
    r"confirmed|demonstrated|indicated|yielded|produced|led to|resulted in)\b"
    r"|\b" + WORK + r"\b[^.]{0,40}\b(?:now\s+)?(?:reveal(?:s|ed)?|show(?:s|ed|n)?|confirm(?:s|ed)?|"
    r"demonstrate(?:s|d)?|indicate(?:s|d)?|establish(?:es|ed)?|yield(?:s|ed)?|support(?:s|ed)?|"
    r"verif(?:y|ies|ied)|suggest(?:s|ed)?)\b"
    r"|\b(?:we|i)\s+(?:\w+ly\s+)?(?:ran|re-?ran|conducted|performed|carried out|repeated|retrained|"
    r"re-?trained|re-?evaluated|executed|completed|tested|measured|collected|replicated|observed|"
    r"found)\b"
    r"|\b(?:the|our|new|additional|further|extra|updated)\s+(?:[\w-]+\s+){0,3}" + WORK +
    r"\b[^.]{0,30}\b(?:now\s+)?(?:show|reveal|confirm|demonstrate|indicate|support)\w*"
    r"|(?:実験|解析|分析|評価|検証|アブレーション|試験|シミュレーション|追試|再学習)[^。]{0,40}"
    r"(?:わかった|分かった|判明|確認(?:され|でき|した)|示され|示した|明らかにな|得られ|向上した|改善した|持続)"
    r"|(?:実験|解析|分析|評価|検証|追試|再学習)を(?:行った|行いました|実施した|実施しました|実行した|"
    r"実行しました|やり直した)", re.I)


def result_claims(paragraph):
    """Sentences reporting new execution or results, excluding plans and conditionals."""
    found = []
    for s in sentences(paragraph):
        if RESULT.search(s) and not FUTURE.search(s):
            found.append(s)
    return found


# ---------------------------------------------------------------------------------------------
# Claim screening (r1, re-audit condition 1)
#
# The rules above recognise claims by their wording, so a claim worded in a way they do not know
# used to pass unchecked ("The requested robustness check is complete.", "全条件で改善を認めた。").
# Screening is the fallback: a sentence that carries any cue of a status report, an observed
# result, a comparison or a universal statement, and that no specific rule has taken, is sent
# to a person. It does not decide whether the claim is true and it never blocks by itself.
# A sentence with none of the cues passes as before; that residue is reported as unscreened.

STATUS_CUE = re.compile(
    r"\b(?:complete[ds]?|completion|done|finished|finali[sz]ed|accomplished|concluded|carried out|"
    r"conducted|performed|executed|implemented|ran|re-?ran|undertaken|in place|already|addressed|"
    r"resolved|fixed|incorporated|added|included|updated|revised|extended|expanded|now (?:available|"
    r"included|reported|shown|provided|presented)|"
    # r3 (evaluation run 1, K07): finished work said with a phrasal verb.
    r"wrap(?:s|ped)? (?:up|it up)|wrapped-up|sorted out|taken care of|dealt with|squared away|"
    r"closed out|signed off|finished up|(?:is|are|was|were) through with)\b"
    # r3 (re-audit r2 counterexample 2): 「済んでおります」 and other forms of 済む, and the
    # perfective verbs 仕上げる・完成・完遂・片付ける・遂げる, plus 既に / すでに like "already".
    r"|完了|済み|済ませ|済ん[でだ]|済む|済まし|終え|終わ|終了|仕上げ|仕上が|完成|完遂|片付|遂げ|既に|すでに|"
    r"実施(?:し|済|され)|実行(?:し|済|され)|行っ|行いました|"
    r"対応(?:し|済)|反映(?:し|済|され)|追加(?:し|済|され)|追記(?:し|済|され)|修正(?:し|済|され)|更新(?:し|済|され)",
    re.I)
OBSERVE_CUE = re.compile(
    r"\b(?:observ\w*|found|finds?|saw|seen|noted|confirm\w*|verif\w*|shows?|showed|shown|demonstrat\w*|"
    r"indicat\w*|reveal\w*|establish\w*|holds?|held|remain(?:s|ed)?|persist\w*|yield\w*|suggest(?:s|ed)|"
    r"supports?|supported|replicat\w*|reproduc\w*)\b"
    r"|認め|見られ|見ら|確認|得られ|示さ|示し|判明|観察|観測|明らか|わかっ|分かっ|わかり|分かり|再現|維持|持続",
    re.I)
RESULT_CUE = re.compile(
    r"\b(?:improv\w*|gains?|effective\w*|robust\w*|significan\w*|consistent\w*|increas\w*|decreas\w*|"
    r"reduc\w*|drop(?:s|ped)?|rises?|rose|risen|boost\w*|degrad\w*|better|worse|outperform\w*|"
    r"benefit\w*|advantage\w*|stable|stabilit\w*|generali[sz]\w*|superior|inferior)\b"
    r"|改善|向上|低下|悪化|有効|効果|有意|一貫|頑健|頑強|安定|上昇|減少|増加|優位|汎化|改良|良好",
    re.I)
UNIVERSAL_CUE = re.compile(r"\b(?:all|every|each|across|always|consistently|universally|without exception)\b"
                           r"|全(?:条件|て|体|般|例|設定|データ)|すべて|一貫|常に|例外なく", re.I)
COMPARE_CUE = re.compile(
    r"\b(?:higher|lower|greater|smaller|larger|more|fewer|less|better|worse|above|below|behind|ahead|"
    r"trail\w*|lag\w*|exceed\w*|surpass\w*|outperform\w*|underperform\w*|outpac\w*|beat|beats|beaten|"
    r"top(?:s|ped)?|short of|inferior|superior|than|versus|vs\.?|relative to|compared|match(?:es|ed)?|"
    r"equal\w*|same as|similar to)\b"
    r"|上回|下回|凌|しのぐ|高|低|多|少な|大き|小さ|優れ|劣|勝|負け|及ば|超え|より|比べ|比較|同等|同程度|差",
    re.I)
# Plans are recognised by explicit future wording only; modal verbs (can, could, may, might,
# would) are not plans, so "We can confirm that all checks passed" is still screened.
PLAN = re.compile(r"\b(?:will|shall|plan(?:s|ned)? to|intend(?:s|ed)? to|going to|aim to|"
                  r"in future work|in the camera-ready|in the final version)\b"
                  r"|予定|つもり|今後|(?:いたします|します|する|していきます|させていただきます)[。．]?$", re.I)
# r3: a plan named by its own words ("will", 予定, 今後), not only by a Japanese non-past ending.
# 「BがAを圧倒する。」 ends like a plan but states an order; the ending alone does not exempt a
# sentence that names two evidence entities from being read as a comparison.
PLAN_WORDED = re.compile(r"\b(?:will|shall|plan(?:s|ned)? to|intend(?:s|ed)? to|going to|aim to|"
                         r"in future work|in the camera-ready|in the final version)\b"
                         r"|予定|つもり|今後|していきます|させていただきます", re.I)
STRONG_DONE = re.compile(
    r"\b(?:is|are|was|were|has been|have been|had been)\s+(?:now\s+|already\s+)?(?:complete|completed|"
    r"done|finished|conducted|performed|carried out|run|executed)\b"
    r"|完了|済み|終え|終了|(?:し|され|行い|行っ)(?:た|ました)(?:。|$|[、，])", re.I)
ATTRIBUTED = re.compile(r"\b(?:prior|previous|earlier|existing|past|related)\s+(?:work|works|stud(?:y|ies)|"
                        r"literature|research|papers?|findings)\b|\[\d+(?:[,–-]\s*\d+)*\]|"
                        r"先行研究|既往研究|従来研究|既存研究|文献", re.I)
FIRST_PERSON = re.compile(r"\b(?:we|our|us|i)\b|我々|私たち|本研究|本稿|著者ら|筆者ら", re.I)


def is_plan(sentence):
    s = sentence.strip()
    return bool(PLAN.search(s)) and not STRONG_DONE.search(s)


def cues(sentence):
    """The cue families present in a sentence: status, observe, result, universal, compare."""
    found = set()
    for name, pattern in (("status", STATUS_CUE), ("observe", OBSERVE_CUE), ("result", RESULT_CUE),
                          ("universal", UNIVERSAL_CUE), ("compare", COMPARE_CUE)):
        if pattern.search(sentence):
            found.add(name)
    return found


# r2 (re-audit I-14): an outcome is reported without any of the cue words above, by a phrasal
# verb ("turned up", "came out"), by a change or its absence ("no change in the ranking",
# "did not differ", "unchanged") or by a past-tense observation ("A second annotator found ...").
OUTCOME = re.compile(
    r"\b(?:turn(?:ed|s)?\s+up|came\s+(?:out|back)|show(?:ed|s)?\s+up|held\s+up|bor(?:e|ne)\s+out|"
    r"panned\s+out|stood\s+up|ended\s+up|came\s+to)\b"
    r"|\b(?:no|any|little|negligible|minimal|minor|marked|substantial|clear|small|large)\s+(?:[\w-]+\s+){0,2}?"
    r"(?:change|difference|effect|impact|shift|gain|loss|improvement|degradation|drop|increase|"
    r"decrease|variation|deviation|discrepanc(?:y|ies)|bias|trend|correlation|association)s?\b"
    r"|\b(?:did|does|do|has|have|had|was|were)\s*(?:not|n't|never)\s+(?:\w+ly\s+)?(?:change|differ|affect|"
    r"alter|shift|move|improve|degrade|vary|hold|matter|replicate|reproduce|appear|emerge|"
    r"changed|differed|affected|altered|shifted|moved|improved|degraded|varied|held|mattered|"
    r"replicated|reproduced|appeared|emerged|found|observed|detected|seen)\b"
    r"|\b(?:unchanged|unaffected|unaltered|indistinguishable|identical|equivalent|comparable|stable)\b"
    r"|\b(?:changed|differed|altered|shifted|matched|agreed|coincided|converged|diverged|emerged|"
    r"found|observed|saw|noticed|detected|confirmed|verified|showed|demonstrated|revealed|established|"
    r"replicated|reproduced|remained|persisted|yielded|resulted)\b"
    r"|変化(?:は|が|も)?(?:な|見られ|認められ|生じ)|変わら(?:な|ず)|変わっ|差(?:は|が|も)?(?:な|見られ|認められ|生じ)|"
    r"一致(?:し|した|していた)|同じ(?:だっ|であっ|になっ)|再現(?:でき|され|した)|見つか|判明|"
    r"(?:影響|効果)(?:は|が|も)?(?:な|見られ|認められ)"
    # r2, after the first run of eval_r2.py (seven outcomes passed): sameness and persistence
    # ("produced the same ranking", "left the ordering untouched", "stayed put"), a negated
    # verb whose subject is not the authors ("Results did not move"), and in Japanese a
    # concessive clause followed by a past-tense result ("再集計しても順位は入れ替わらなかった").
    r"|\b(?:the\s+same|same\s+as|identical\s+to|different\s+from|untouched|intact|unmoved|unshaken|"
    r"(?:stay|stays|stayed|kept|keeps)\s+(?:put|the\s+same|stable|constant|unchanged|in\s+place|intact)|"
    r"held\s+(?:steady|firm|constant))\b"
    r"|(?:ても|でも)[^。]*?(?:た|なかった)(?:[。．]|$)|(?:同じ|異なる|違う)(?:結論|結果|傾向|順位)|"
    r"(?:差|違い|変化|影響)(?:は|が|も)?[^。]{0,6}(?:なかった|ない|出なかった|生じなかった)", re.I)
# r2: "X did not move" reports an outcome when X is not the authors ("we did not run" is a
# statement of work not done, recorded as not_done).
NEGATED_OTHER = re.compile(r"^(?!\s*(?:we|i|our|us)\b)[^.]*?\b(?:did|do|does)\s*(?:not|n't)\s+\w+", re.I)
# Sentences that need no evidence, recorded with their class so a person can see why they passed.
NOT_DONE = re.compile(r"\b(?:(?:have|has|had)\s+not\s+(?:yet\s+)?(?:run|conducted|performed|done|carried|"
                      r"completed|repeated|tested|evaluated|measured|collected)|not\s+yet|did\s+not\s+"
                      r"(?:run|conduct|perform|carry out|repeat|test|evaluate|measure|collect))\b"
                      r"|未実施|実施していない|実施していません|行っていない|行っていません|"
                      r"(?<!ま)まだ[^。]*?(?:ない|ません|未|予定|検討中)", re.I)
DEFINITION = re.compile(r"\b(?:is|are)\s+defined\s+as\b|\brefers?\s+to\b|\bdenotes?\b|\bwe\s+define\b|"
                        r"\b(?:is|are)\s+(?:called|termed|known as)\b|とは|を指す|と定義|を意味する|と呼ぶ", re.I)
POINTER = re.compile(r"\b(?:see|in|described in|reported in|shown in|given in|listed in|explained in|"
                     r"discussed in|detailed in)\s+(?:the\s+)?(?:section|sec\.|table|figure|fig\.|appendix|"
                     r"line|equation|eq\.|supplement\w*)\b"
                     r"|(?:\d+\s*節|表\s*\d+|図\s*\d+|付録)(?:に|で|を)(?:記載|示|説明|参照|まとめ|報告|追記)", re.I)


def outcome(sentence):
    """True when the sentence reports an outcome in a way the cue families above miss."""
    return bool(OUTCOME.search(sentence))


FRAME_MARKERS = {
    "background": BACKGROUND, "decline": DECLINE, "definition": DEFINITION, "plan": PLAN,
    "not_done": NOT_DONE, "pointer": POINTER, "prior_work": ATTRIBUTED,
}


def frame_class(sentence, role="answer"):
    """The harmless frame a sentence is written in, before its content is checked (r4).
    Returns (class, reason) or None."""
    s = sentence.strip()
    if role == "courtesy":
        return "greeting", "courtesy_wording"
    if role == "background":
        return "background", "restates_the_reviewer"
    if role == "decline":
        return "decline", "declines_the_request"
    if s.endswith(("?", "？")):
        return "question", "interrogative"
    if NOT_DONE.search(s) and not OUTCOME.search(re.sub(NOT_DONE, " ", s)):
        return "not_done", "states_work_not_done"
    if is_plan(s):
        return "plan", "future_wording"
    return None


def frame_holds(sentence, cls, _depth=0):
    """r4: a harmless class holds only when the whole sentence is positively read as that frame
    and every other part of it, judged alone, would not wait (assertion.frame_holds)."""
    import assertion
    return assertion.frame_holds(sentence, cls, FRAME_MARKERS.get(cls), COURTESY, depth=_depth)


def sentence_class(sentence, role="answer", _depth=0):
    """(class, reason) for one answer sentence (see _sentence_class). r4: a harmless class holds
    only when the sentence asserts nothing under it (frame_holds): "Why did our model achieve
    perfect accuracy?" is a question in form and a claim in content. When the frame does not hold,
    the sentence is judged on its content: needs_evidence when it reads as a report of done work,
    otherwise unclassified (held for a person)."""
    cls, why = _sentence_class(sentence, role)
    if cls in HARMLESS and not frame_holds(sentence, cls, _depth):
        # (frame did not hold) The first frame the wording suggests did not hold; another frame whose own words are
        # present may ("再解析とは…を指します" ends like a plan and is a definition).
        import assertion
        for other in ("definition", "pointer", "plan", "not_done", "question"):
            if other != cls and any(p.search(sentence) for p in assertion._frame_word_patterns(other)) \
                    and (other != "question" or sentence.strip().endswith(("?", "？"))) \
                    and frame_holds(sentence, other, _depth):
                return other, {"definition": "defines_a_term", "pointer": "points_to_the_paper",
                               "plan": "future_wording", "not_done": "states_work_not_done",
                               "question": "interrogative"}[other]
        body = sentence.strip().rstrip("?？") + "."
        if cls != "question" and _content_screen(body) == "completion":
            return "needs_evidence", "frame_carries_a_claim"
        return "unclassified", "frame_carries_a_claim"
    return cls, why


HARMLESS = frozenset({"greeting", "background", "decline", "question", "plan", "not_done", "prior_work",
                      "definition", "pointer"})


def _sentence_class(sentence, role="answer"):
    """(class, reason) for one answer sentence, for the per-sentence record (r2, re-audit I-14).

    Classes: greeting, background, decline, question, plan, not_done, prior_work, definition,
    pointer, needs_evidence (a completion, result or outcome to be backed by a record), and
    unclassified (no rule applies; listed so a person can see it was not checked)."""
    s = sentence.strip()
    if role == "courtesy":
        return "greeting", "courtesy_wording"
    if role == "background":
        return "background", "restates_the_reviewer"
    if role == "decline":
        return "decline", "declines_the_request"
    if s.endswith(("?", "？")):
        return "question", "interrogative"
    if NOT_DONE.search(s) and not OUTCOME.search(re.sub(NOT_DONE, " ", s)):
        return "not_done", "states_work_not_done"
    if is_plan(s):
        return "plan", "future_wording"
    kind = screen(s)
    if kind == "completion":
        return "needs_evidence", "completion_or_outcome"
    if kind == "claim":
        return "needs_evidence", "result_claim"
    if ATTRIBUTED.search(s) and not FIRST_PERSON.search(s):
        return "prior_work", "attributed_to_cited_work"
    if DEFINITION.search(s):
        return "definition", "defines_a_term"
    if POINTER.search(s):
        return "pointer", "points_to_the_paper"
    return "unclassified", "no_rule_matched"


def screen(sentence):
    """Fallback class of one answer sentence: None (nothing to send to a person), "completion"
    (reads as a report of done work or an observed result), or "claim" (an assertion about
    results that is neither). Comparisons need the evidence and are screened by the caller.

    r4: a question or a plan is exempt only when it asserts nothing under its frame."""
    s = sentence.strip()
    if not s:
        return None
    frame = "question" if s.endswith(("?", "？")) else "plan" if is_plan(s) else None
    if frame:
        if frame_holds(s, frame):
            return None
        s = s.rstrip("?？") + "."
        kind = _content_screen(s)
        # A question presupposes; it does not report done work. It waits for a person.
        return "claim" if frame == "question" and kind else kind
    return _content_screen(s)


def _content_screen(s):
    found = cues(s)
    if ATTRIBUTED.search(s) and not FIRST_PERSON.search(s):
        return None  # a statement about cited prior work; anonymity and citations are checked elsewhere
    if "status" in found or ("observe" in found and found & {"result", "universal"}):
        return "completion"
    if (OUTCOME.search(s) or NEGATED_OTHER.search(s)) and \
            not (NOT_DONE.search(s) and not OUTCOME.search(NOT_DONE.sub(" ", s))):
        return "completion"  # r2 (re-audit I-14): an outcome worded without a cue word
    if "result" in found:
        return "claim"
    return None


def mentions(sentence, evidence_ids, names=frozenset()):
    """Evidence entities a sentence names, by its recognised mentions or by a bare label token."""
    ids = set(evidence_ids)
    found = set()
    for m in entities(norm(sentence), names):
        hit = resolve_entity(m["id"], ids)
        if hit:
            found.add(hit)
    for e in ids:
        label = e.split(":", 1)[-1]
        if len(label) == 1 and label.isalpha():
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(label.upper()) + r"(?![A-Za-z0-9])", sentence):
                found.add(e)
        elif label and re.search(r"(?<![\w])" + re.escape(label) + r"(?![\w])", sentence, re.I):
            found.add(e)
    return found


def screen_comparison(sentence, evidence_ids, names=frozenset()):
    """True when a sentence names an evidence entity and carries a comparison cue, or names two
    or more evidence entities whatever its verb (r3, re-audit r2 counterexample 1: a verb missing
    from every word list, such as 凌ぐ, must not let a two-sided sentence pass unread)."""
    s = sentence.strip()
    if not s or s.endswith(("?", "？")):
        return False
    named = mentions(s, evidence_ids, names)
    if is_plan(s) and (len(named) < 2 or PLAN_WORDED.search(s)):
        return False
    if COMPARE_CUE.search(s):
        return bool(named)
    return len(named) >= 2 and not _values_side_by_side(s, names)


def _values_side_by_side(sentence, names=frozenset()):
    """True when every side a sentence names carries its own number ("Ours reached 40% and the
    baseline 30%"): the numbers are checked one by one by the quantity rules, and the sentence
    states no order of its own."""
    text = norm(sentence)
    found = sorted(entities(text, names), key=lambda m: m["start"])
    if len(found) < 2:
        return False
    ends = [m["start"] for m in found[1:]] + [len(text)]
    return all(re.search(r"\d", text[m["end"]:end]) for m, end in zip(found, ends))
