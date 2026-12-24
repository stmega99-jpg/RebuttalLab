"""The final text and the claims it states (SPEC 13.9): structure, not substring search.

`D.content.claim_spans` lists, for every claim, where its sentence stands in the document text: {claim_id, start, end,
text_digest}, positions in Unicode code points. The evaluator re-renders every claim and requires the span to hold exactly that
text. Whatever stands outside the spans must be whitespace (otherwise `document_unclaimed_text`, a hold: a draft may carry notes;
a submission may not carry unchecked sentences). No number is looked for in free text.
"""
from .canon import digest

MAX_SPANS = 200


def span_digest(text):
    return digest({"text": text})


def check_document(doc_element, claim_texts, subject):
    """(reasons, record) about the document element's text against the claim sentences (claim id -> sentence, or None when the
    sentence cannot be determined). The structure of the text is checked in every case, also when there is no claim:

    * text that is not a string                        -> document_span_invalid
    * claim_spans absent, null or not a list           -> document_span_invalid, unless the text is empty or only white space
      (an empty document needs no structure; a draft note belongs in another key such as `note`)
    * claim_spans an empty list                        -> text outside the spans (all of it): document_unclaimed_text when it is not blank
    * a span that is malformed, out of range, repeated, overlapping or with a wrong digest -> document_span_invalid
    * a claim without a span, or a span whose text is not the claim's sentence -> document_claim_text_missing (for a claim whose
      sentence cannot be determined the comparison is not made and the record says so)."""
    out = []

    def r(code, detail):
        out.append(dict(code=code, subject=subject, detail=detail))
    content = doc_element["content"]
    text = content.get("text")
    spans = content.get("claim_spans", _MISSING)
    undetermined = sorted(c for c, t in claim_texts.items() if t is None)
    known = {c: t for c, t in claim_texts.items() if t is not None}
    record = "evaluated" if not undetermined else "evaluated; sentence comparison not evaluated for " + ", ".join(undetermined[:5]) + \
        " (the sentence cannot be determined)"
    if "text" in content and not isinstance(text, str):
        r("document_span_invalid", "the document text is not a string")
        return out, record
    if not isinstance(text, str):
        if claim_texts:
            r("document_claim_text_missing", "the document has no text")
        return out, record
    blank = not text.strip()
    if spans is _MISSING or spans is None or not isinstance(spans, list):
        how = "absent" if spans is _MISSING else "null" if spans is None else "not a list"
        if not blank or known:
            r("document_span_invalid", f"claim_spans is {how}, but the document has text or claims")
        return out, record
    if len(spans) > MAX_SPANS:
        r("document_span_invalid", "claim_spans may have at most %d spans" % MAX_SPANS)
        return out, record
    valid, seen, unusable = [], set(), set()
    for i, s in enumerate(spans):
        ok = (isinstance(s, dict) and set(s) == {"claim_id", "start", "end", "text_digest"} and isinstance(s["claim_id"], str)
              and all(isinstance(s[k], int) and not isinstance(s[k], bool) for k in ("start", "end"))
              and isinstance(s["text_digest"], str) and 0 <= s["start"] < s["end"] <= len(text))
        if not ok:
            r("document_span_invalid", f"span {i} is malformed or outside the text")
            unusable.add(s.get("claim_id") if isinstance(s, dict) and isinstance(s.get("claim_id"), str) else None)
            continue
        if s["claim_id"] in seen:
            r("document_span_invalid", f"two spans for claim {s['claim_id'][:64]}")
            unusable.add(s["claim_id"])
            continue
        seen.add(s["claim_id"])
        if span_digest(text[s["start"]:s["end"]]) != s["text_digest"]:
            r("document_span_invalid", f"span of {s['claim_id'][:64]}: the digest does not match the text it covers")
            unusable.add(s["claim_id"])
            continue
        valid.append(s)
    ordered = sorted(valid, key=lambda s: (s["start"], s["end"]))
    overlapping = False
    for a, b in zip(ordered, ordered[1:]):
        if a["end"] > b["start"]:
            overlapping = True
            r("document_span_invalid", f"spans of {a['claim_id'][:64]} and {b['claim_id'][:64]} overlap")
    for cid, claim_text in sorted(known.items()):
        span = next((s for s in valid if s["claim_id"] == cid), None)
        if span is None and cid in unusable:
            continue                                          # its span was reported as invalid; its text is not compared
        if span is None:
            r("document_claim_text_missing", f"claim {cid} has no span in the document")
        elif text[span["start"]:span["end"]] != claim_text:
            r("document_claim_text_missing", f"the text of claim {cid} in the document differs from the claim's sentence")
    for s in valid:
        if s["claim_id"] not in claim_texts:
            r("document_span_invalid", f"span for {s['claim_id'][:64]}, which is not a claim of this case")
    if unusable or overlapping:
        return out, record                                    # the structure itself is broken: what is outside it is not judged
    cursor, outside = 0, []
    for s in ordered:
        outside.append(text[cursor:max(cursor, s["start"])])
        cursor = max(cursor, s["end"])
    outside.append(text[cursor:])
    if any(piece.strip() for piece in outside):
        r("document_unclaimed_text", "text outside the claim spans is not whitespace")
    return out, record


_MISSING = object()
