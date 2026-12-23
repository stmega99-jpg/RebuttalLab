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
    """Reasons (code, subject, detail) about the document element's text against the claim texts (claim id -> text).
    `claim_texts` has only claims whose text could be determined; the caller decides whether the check runs at all."""
    out = []

    def r(code, detail):
        out.append(dict(code=code, subject=subject, detail=detail))
    content = doc_element["content"]
    text = content.get("text")
    spans = content.get("claim_spans")
    if not isinstance(text, str):
        if claim_texts:
            r("document_claim_text_missing", "the document has no text")
        return out
    if spans is None:
        if claim_texts:
            r("document_claim_text_missing", "the document has no claim_spans")
        return out
    if not isinstance(spans, list) or len(spans) > MAX_SPANS:
        r("document_span_invalid", "claim_spans must be a list of at most %d spans" % MAX_SPANS)
        return out
    valid, seen, unusable = [], set(), set()
    for i, s in enumerate(spans):
        ok = (isinstance(s, dict) and set(s) == {"claim_id", "start", "end", "text_digest"} and isinstance(s["claim_id"], str)
              and all(isinstance(s[k], int) and not isinstance(s[k], bool) for k in ("start", "end"))
              and isinstance(s["text_digest"], str) and 0 <= s["start"] < s["end"] <= len(text))
        if not ok:
            r("document_span_invalid", f"span {i} is malformed or outside the text")
            if isinstance(s, dict) and isinstance(s.get("claim_id"), str):
                unusable.add(s["claim_id"])
            else:
                unusable.add(None)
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
    for a, b in zip(ordered, ordered[1:]):
        if a["end"] > b["start"]:
            r("document_span_invalid", f"spans of {a['claim_id'][:64]} and {b['claim_id'][:64]} overlap")
    for cid, claim_text in sorted(claim_texts.items()):
        span = next((s for s in valid if s["claim_id"] == cid), None)
        if span is None and cid in unusable:
            continue                                          # its span was reported as invalid; its text is not compared
        if span is None:
            r("document_claim_text_missing", f"claim {cid} has no span in the document")
        elif text[span["start"]:span["end"]] != claim_text:
            r("document_claim_text_missing", f"the text of claim {cid} in the document differs from the claim's sentence")
    for s in valid:
        if s["claim_id"] not in claim_texts:
            r("document_span_invalid", f"span for {s['claim_id'][:64]}, which is not a claim whose text is known")
    if unusable or any(a["end"] > b["start"] for a, b in zip(ordered, ordered[1:])):
        return out                                            # the structure itself is broken: what is outside it is not judged
    cursor, outside = 0, []
    for s in ordered:
        outside.append(text[cursor:max(cursor, s["start"])])
        cursor = max(cursor, s["end"])
    outside.append(text[cursor:])
    if any(piece.strip() for piece in outside):
        r("document_unclaimed_text", "text outside the claim spans is not whitespace")
    return out
