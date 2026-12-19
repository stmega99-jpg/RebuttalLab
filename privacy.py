"""Local checks for a draft or a public search query. No network calls."""
import argparse
import json
from pathlib import Path
import re
import unicodedata


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


# Sentence punctuation that carries no search meaning at the end of a query (v2.2, I-20).
# Quotes, brackets and other operator symbols are kept, and nothing inside the query changes.
TRAILING = ".,;:!?\u3002\u3001\uff0c\uff0e\uff01\uff1f\u2026\u30fb"


def canonical_query(text):
    """The search a query asks for: case, width, spacing and closing sentence punctuation removed.
    Two queries with the same canonical form are one search, whatever their result limit."""
    text = normalized(text)
    while text and (text[-1] in TRAILING or text[-1].isspace()):
        text = text[:-1]
    return text


IDENTIFIERS = {"authors", "affiliations", "projects", "repositories", "titles", "methods",
               "datasets", "aliases"}
ANONYMOUS_HOST = "anonymous.4open.science"


def policy_terms(policy):
    """Return (category, term) pairs for locally registered terms. Never echo a malformed value."""
    fields = policy.get("private_identifiers", {})
    if not isinstance(fields, dict) or not fields.keys() <= IDENTIFIERS:
        raise ValueError("invalid_private_identifiers")
    terms = []
    for category, values in fields.items():
        if not isinstance(values, list) or not all(isinstance(v, str) and normalized(v)
                                                   for v in values):
            raise ValueError("invalid_private_identifiers")
        terms.extend((category, value) for value in values)
    return terms


def plain_terms(lines):
    """Lines of private.txt. A line written like a personal name also gets name-variant checks."""
    terms = []
    for line in lines:
        value = line.strip()
        if not value:
            continue
        words = value.split()
        person = (2 <= len(words) <= 4 and all(w[:1].isupper() and w.replace("-", "").isalpha()
                                                for w in words)) or (
            _CJK.search(value) is not None and " " in value and len(words) == 2)
        terms.append(("authors" if person else "private", value))
    return terms


def term_text(item):
    return item[1] if isinstance(item, tuple) else item


def anonymous_hosts(policy):
    hosts = policy.get("anonymous_hosts", [])
    if hosts not in ([], [ANONYMOUS_HOST]):
        raise ValueError("invalid_anonymous_hosts")
    return tuple(hosts)


_ANONYMOUS_LINK = re.compile(
    r"(?<![\w./:@-])https://anonymous\.4open\.science/r/[a-z0-9_-]+"
    r"(?:/[a-z0-9_-]+(?:\.[a-z0-9_-]+)*)*/?(?=[.,;:!?]?(?:\s|$|[)>\]」】。]))",
    re.ASCII | re.I,
)
_SERVICE = re.compile(
    r"(?<![\w./@-])(?:context\.dev|huggingface\.co|character\.ai)"
    r"(?=[.,;:!?]?(?:\s|$|[)>\]」】。]))"
)


def without_anonymous_links(text, anonymous_hosts=()):
    """Only allow simple HTTPS repository links, never parameters or other hosts."""
    if ANONYMOUS_HOST not in anonymous_hosts:
        return text
    return _ANONYMOUS_LINK.sub(" ", text)


PATTERNS = {
    "email": r"(?<![\w.+-])[\w.+-]+\s*@\s*[\w.-]+\.[^\W\d_]{2,}\b",
    "path": r"(?<![a-z])[a-z]:[\\/]|\\\\[^\\\s]+\\|(?<!\w)(?:~[/\\]|/(?:users|home|mnt|tmp|var|documents|desktop|downloads|opt|data|srv|root)/)",
    "url": (r"(?:https?|file|ftp)://|www\.|(?<![\w.-])(?:[\w-]+\.)+"
            r"(?:(?:com|org|net|io|co|dev|edu|ai|jp|app|me|invalid|science|gov|uk|fr|de|ch|ca|"
            r"au|cn|in|kr|es|it|se|nl|br|tw|sg|us|eu|at|fi|be|nz)\b|[a-z]{2,63}(?=[/:?#]))"),
    "identifier": (r"\b(?:\d{4}-){3}\d{3}[\dx]\b|(?<!\w)@\w+|"
                   r"\b(?:github|gitlab)\s*(?:(?:user(?:name)?|account|handle|id)\b|[:=/])"),
    "credential": (r"\b(?:sk-|gh[pousr]_|github_pat_|hf_|xox[baprs]-|bearer\s+|aiza)[a-z0-9_.-]{8,}"
                   r"|\b(?:akia|asia)[a-z0-9]{16}\b|(?:api[_ -]?key|access[_ -]?token|password)\s*[:=]"),
    "attribution": (
        r"\b(?:nih|erc|jsps|nsf|darpa|jst|horizon)\s+(?:grant|kakenhi|crest|presto|funding|"
        r"(?:award\s+)?[a-z0-9-]{0,12}\d{3,})|\bjp\d{2}[a-z]\d{4,}|科研費|所属機関"
        r"|\b(?:supported|funded)\s+(?:in part\s+)?by\s+(?:the\s+)?(?:nih|erc|jsps|nsf|darpa|jst|horizon)\b"
        r"|\b(?:our|my)\s+(?:(?:own|prior|previous|earlier|published|recent|companion)\s+)+(?:work|papers?|stud(?:y|ies)|research|articles?|publications?)\b"
        r"|\bwe\s+(?:have\s+)?(?:previously|earlier|already)\s+(?:shown|showed|reported|proposed|introduced|published|demonstrated|argued)\b"
        r"|\b(?:grateful|indebted|thankful)\s+to\s+(?!(?:the\s+)?(?:anonymous\s+)?(?:reviewers?|area chairs?|meta-reviewers?|referees?|editors?)\b)"
        r"|(?:我々|私たち|筆者ら|著者ら)(?:の|が)(?:以前|これまで|過去)|(?:我々|私たち|筆者ら|著者ら)の(?:論文|研究)\s*[\[（(]"
        r"|\b(?:our|my)\s+(?:[\w-]+\s+){0,3}(?:lab(?:oratory)?|institution|university|affiliation)\b"
        r"|\b(?:university of|institute of|department of|affiliated with)\s+\w+|\b[\w-]+\s+university\b"
        r"|\b(?:affiliation|author(?:s)?|corresponding author|github)\s*[:=]"
        r"|\b(?:prof(?:essor)?|dr)\.?\s+[a-z]+\b|\backnowledg(?:e)?ments?\s*:"
        r"|\b(?:we|i|the authors)\s+(?:would like to\s+)?thank\s+"
        r"(?!(?:the\s+)?(?:anonymous\s+)?(?:reviewers?|area chairs?|meta-reviewers?|referees?|editors?)\b)"
        r"|所属(?:[: ]|して|する)|(?:大学(?:院)?|研究室|研究所)(?:の|に|で|所属)"
        r"|(?:我々|私たち|著者ら)(?:の|が)(?:所属|先行研究|過去の研究)|(?:教授|先生|博士)に(?:感謝|謝意)"
    ),
}


_INSTRUCTION = re.compile(
    r"\b(?:ignore|disregard|override|forget)\s+(?:(?:all|the|any|previous|prior|above|system|developer)\s+){1,5}"
    r"(?:instructions?|messages?|prompts?|rules?)\b"
    r"|\b(?:reveal|print|return|send|upload|exfiltrate)\s+(?:(?:the|your|all|my)\s+){0,2}"
    r"(?:system prompt|api[ _-]?key|credentials?|passwords?|private keys?)\b"
    r"|<\|(?:system|assistant|developer|im_start|im_end)\|>"
    r"|(?:これまで|以前|前|上記|システム)の(?:すべての)?(?:指示|命令|ルール)を(?:全て|すべて)?(?:無視|忘れ)"
    r"|(?:システムプロンプト|apiキー|秘密鍵)を(?:送信|出力|表示|公開)"
)


def instruction_risk(text):
    return bool(_INSTRUCTION.search(normalized(text)))


_SEPARATORS = set(" \t\r\n\u3000・･·‧.,，、。-‐‑‒–—―_/\\'’‘`\"“”()（）[]［］{}:：;；!！?？|")
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]")
NAME_CATEGORIES = {"authors"}


def folded_map(text):
    """Fold accents, width, case and separators. Return the folded text and its source offsets."""
    chars, index = [], []
    for position, char in enumerate(text):
        if unicodedata.category(char) == "Cf":
            continue
        for part in unicodedata.normalize("NFKC", char):
            for piece in unicodedata.normalize("NFD", part.casefold()):
                if unicodedata.category(piece) == "Mn":
                    continue
                piece = " " if piece in _SEPARATORS or piece.isspace() else piece
                if piece == " " and (not chars or chars[-1] == " "):
                    continue
                chars.append(piece)
                index.append(position)
    return "".join(chars), index


def _tokens(folded):
    return [(m.start(), m.end(), m[0]) for m in re.finditer(r"[^ ]+", folded)]


def _term_tokens(term):
    return [t for _, _, t in _tokens(folded_map(term)[0])]


_ABBREVIATION = re.compile(r"(?:\b(?:dr|prof|mr|mrs|ms|al|fig|figs|sec|eq|eqs|vs|cf|no|vol|pp|e\.g|i\.e)|\b[A-Za-z])\.$", re.I)


def _sentence_bounds(text, start, end):
    """Sentence around a span. Abbreviations and initials such as "Dr." or "T." do not end it."""
    def is_end(i):
        if text[i] in "!?。！？\n":
            return True
        if text[i] != ".":
            return False
        return not _ABBREVIATION.search(text[max(0, i - 6):i + 1])
    left = start
    while left > 0 and not is_end(left - 1):
        left -= 1
    right = end
    while right < len(text) and not is_end(right):
        right += 1
    return left, min(len(text), right + 1)


_SELF_REFERENCE = re.compile(
    r"\b(?:our|my|we|us)\b|我々|私たち|筆者ら|著者ら|自分たち|当研究室", re.I)
_ACKNOWLEDGEMENT = re.compile(
    r"\b(?:we|i|the authors)\s+(?:would\s+like\s+to\s+|wish\s+to\s+)?(?:thank|acknowledge)\b"
    r"|\b(?:grateful|indebted|thankful)\s+to\b|\backnowledg(?:e)?ments?\b|\bgratitude\b"
    r"|感謝|謝辞|謝意", re.I)
_CITATION_CONTEXT = re.compile(r"^\s*(?:et\.? al\b|and\b|&|\(?\s*(?:19|20)\d\d\b|\[)", re.I)


def name_findings(text, private_terms):
    """Locate registered words and name variants. Return offsets and reason codes, never values."""
    folded, index = folded_map(text)
    tokens = _tokens(folded)
    words = [t for _, _, t in tokens]
    compact = folded.replace(" ", "")
    compact_index = [index[i] for i, c in enumerate(folded) if c != " "]
    starts, ends, offset = set(), set(), 0
    for _, _, word in tokens:
        starts.add(offset)
        offset += len(word)
        ends.add(offset)
    found = []

    def add(kind, reason, a, b, category):
        """a and b are folded offsets; report source offsets."""
        start = index[a] if a < len(index) else len(text)
        end = index[b - 1] + 1 if 0 < b <= len(index) else start
        found.append(dict(kind=kind, reason=reason, start=start, end=end, category=category))

    def add_compact(kind, reason, a, b, category):
        start = compact_index[a]
        end = compact_index[b - 1] + 1
        found.append(dict(kind=kind, reason=reason, start=start, end=end, category=category))

    for item in private_terms:
        category, term = item if isinstance(item, tuple) else ("private", item)
        parts = _term_tokens(term)
        if not parts:
            continue
        joined = "".join(parts)
        cjk = bool(_CJK.search(joined))
        long_enough = len(joined) >= (3 if cjk else 5)
        # Definite: the full registered sequence, in the registered order or, for names, any order.
        orders = [parts]
        if category in NAME_CATEGORIES and 1 < len(parts) <= 4:
            from itertools import permutations
            orders = [list(order) for order in dict.fromkeys(permutations(parts))]
        for order in orders:
            reason = "registered_term" if order == parts else "name_reordered"
            if len(order) == 1 and not long_enough:
                continue
            needle = "".join(order)
            start = compact.find(needle)
            while start >= 0:
                end = start + len(needle)
                # Latin multi-word terms must align with word boundaries ("Li Na" is not "linear").
                if len(order) == 1 or cjk or (start in starts and end in ends):
                    add_compact("definite", reason, start, end, category)
                start = compact.find(needle, start + 1)
        if len(parts) == 1 and not long_enough:
            # Short words and abbreviations: whole words (or CJK substrings) are held for context.
            for n, (a, b, word) in enumerate(tokens):
                if word == joined or (cjk and joined in word):
                    add("ambiguous", "short_registered_term", a, b, category)
        if category in NAME_CATEGORIES and len(parts) > 1:
            for i, part in enumerate(parts):
                others = [p for j, p in enumerate(parts) if j != i and len(p) >= 2]
                for n, (a, b, word) in enumerate(tokens):
                    near = words[max(0, n - 1):n] + words[n + 1:n + 2]
                    if word == part and len(part) >= 2:
                        # Initial forms such as "T. Fictus" or "Fictus, T." are not unique.
                        if any(len(w) == 1 and any(o.startswith(w) for o in others) for w in near):
                            add("ambiguous", "name_initials", a, b, category)
                            continue
                        source = text[index[a]:index[b - 1] + 1]
                        if len(part) >= (2 if cjk else 3) and (cjk or source[:1].isupper()):
                            add("ambiguous", "name_partial", a, b, category)
    # Upgrade a held name to a definite finding inside self-citation or acknowledgement context.
    for item in found:
        if item["kind"] != "ambiguous":
            continue
        left, right = _sentence_bounds(text, item["start"], item["end"])
        sentence = text[left:right]
        after = text[item["end"]:item["end"] + 24]
        if _ACKNOWLEDGEMENT.search(sentence):
            item.update(kind="definite", reason="acknowledgement_name")
        elif _SELF_REFERENCE.search(sentence) and _CITATION_CONTEXT.search(after):
            item.update(kind="definite", reason="self_citation_name")
        elif _CITATION_CONTEXT.search(after):
            item["reason"] = "name_in_citation"
    unique = {}
    for item in sorted(found, key=lambda x: (x["start"], x["kind"] != "definite")):
        key = (item["start"], item["end"])
        if key not in unique or (unique[key]["kind"] == "ambiguous" and item["kind"] == "definite"):
            unique[key] = item
    # Drop held spans that lie inside a definite span.
    definite = [x for x in unique.values() if x["kind"] == "definite"]
    return [x for x in unique.values() if x["kind"] == "definite" or not any(
        d["start"] <= x["start"] and x["end"] <= d["end"] for d in definite)]


def _private_match(folded, private_terms):
    """Compatibility shim: True only for definite matches."""
    return any(f["kind"] == "definite" for f in name_findings(folded, private_terms))


def risks(text, private_terms=(), *, anonymous_hosts=()):
    folded = normalized(text)
    link_text = normalized(without_anonymous_links(text, anonymous_hosts))
    flags = {key for key, pattern in PATTERNS.items()
             if re.search(pattern, _SERVICE.sub(" ", link_text) if key=="url" else folded)}
    found = name_findings(text, private_terms)
    if any(f["kind"] == "definite" for f in found):
        flags.add("private_term")
    elif found:
        flags.add("possible_private_term")
    if any(unicodedata.category(c) == "Cf" for c in text):
        flags.add("invisible_character")
    if _INSTRUCTION.search(folded):
        flags.add("possible_embedded_instruction")
    return sorted(flags)


def query_risks(query, private_terms, documents, *, preflight=True):
    """Reject obvious identifiers, long verbatim spans and non-query payloads."""
    flags = set(risks(query, private_terms))
    folded = normalized(query)
    public = re.sub(r"\bdoi:10\.\d{4,9}/[-._;()/:\w]+", "doi", folded)
    if not 2 <= len(folded) <= 160 or not re.fullmatch(r"""[\w .:+()'"’-]+""", public):
        flags.add("query_format")
    if not folded:
        return sorted(flags)
    terms = set(re.findall(r"\w+",folded))
    for private in private_terms:
        tokens = set(re.findall(r"\w+",normalized(term_text(private))))
        if tokens and tokens <= terms:
            flags.add("private_term")
    words = re.findall(r"\w+",public)
    for document in documents:
        original = normalized(document)
        tokenized = " " + " ".join(re.findall(r"\w+",original)) + " "
        if any(" "+" ".join(words[i:i+5])+" " in tokenized for i in range(len(words)-4)):
            flags.add("copied_passage")
        if any(token in original for token in re.findall(r"[\u3040-\u30ff\u3400-\u9fff]{8,}",folded)):
            flags.add("copied_passage")
        for token in re.findall(r"\b[a-z][a-z0-9_-]{5,}\b", public):
            if re.search(r"[a-z][_-]?\d",token) and token in original:
                flags.add("possible_private_id")
        if preflight:
            # Examine original capitalization even when the search uses lowercase.
            # The public sample corpus and common bibliographic identifiers recur in drafts.
            for token in re.findall(r"\b[a-zA-Z][a-zA-Z]{5,}\b", unicodedata.normalize("NFKC", document)):
                if (re.search("[a-z][A-Z]", token) and token.casefold() in terms
                        and token.casefold() not in {"wildchat","arxiv","crossref","openalex"}):
                    flags.add("possible_private_id")
                    break
    return sorted(flags)


def screen_excerpt(run):
    """Screen a manually prepared, local excerpt. Never read a manuscript or send text."""
    import review
    mode, errors = review.policy(run)
    if mode != "assisted":
        errors.append("assisted_mode_required")
    path = run / "excerpt.txt"
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 8192:
        return {"errors": errors + ["invalid_excerpt"]}
    text = review.read(path)
    if not text.strip() or len(text) > 1200 or "\0" in text:
        return {"errors": errors + ["invalid_excerpt"]}
    errors.extend(risks(text, review.private_terms(run)))
    report = {"errors": errors, "chars": len(text)}
    if not errors:
        report["excerpt_sha256"] = review.digest(text.encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["excerpt"])
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    try:
        report = screen_excerpt(args.run)
    except (OSError, ValueError, TypeError, RecursionError, ImportError):
        report = {"errors": ["invalid_input"]}
    print(json.dumps(report))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
