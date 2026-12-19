"""Read a small, explicit subset of LaTeX and BibTeX without running TeX."""
from collections import Counter
from difflib import unified_diff
from hashlib import sha256
import json
import re


FILES = ("original.tex", "revised.tex", "references.bib", "changes.json")
ISSUE = re.compile(r"(?:R[1-9][0-9]*|AC|Meta)\.[WQ]?[1-9][0-9]*")
KEY = re.compile(r"[\w.:/+@-]+")
EDITORIAL = re.compile(
    r"We (?:have )?(?:revised|updated|clarified|corrected|reworded|changed|edited|added) "
    r"(?:the |a |an )?(?:manuscript|text|wording|sentence|paragraph|abstract|introduction|"
    r"definition|description|explanation|limitation|limitations|discussion|conclusion|"
    r"methods section|limitations section|figure caption|table caption|citation|reference)\.",
    re.I,
)
CITATION = r"(?i:(?:(?:paren|text|auto|smart|super|foot|footfull|full|vol|p|f|s|t)?cite)s?|cite(?:p|t|alp|alt|author|year|yearpar|num|title|url|date))"
COMMAND = re.compile(
    r"\\(?P<name>"+CITATION+r"|"
    r"footcite|nocite|bibitem|label|ref|pageref|eqref|autoref|[cC]ref|nameref|"
    r"begin|end|caption|section|subsection|include|input)\b\*?"
)
ARGUMENT = re.compile(r"(?:\s*\[[^\[\]]*\]){0,2}\s*\{([^{}]*)\}")
INCLUDE = re.compile(r"\\(?:include|input)\b\s*\{([^{}]*)\}")
MASK = re.compile(
    r"\\(?:%|\\)|%[^\n]*"
    r"|\\verb\*?(?P<delim>[^a-zA-Z\s])[^\n]*?(?P=delim)"
    r"|\\begin\{(?P<env>verbatim\*?|Verbatim|lstlisting|minted|comment)\}"
    r".*?(?:\\end\{(?P=env)\}|\Z)"
    r"|\\iffalse\b.*?(?:\\fi\b|\Z)", re.S,
)


def _visible(tex):
    """Blank excluded fragments without changing their source line numbers."""
    def replace(match):
        value = match.group()
        if value == r"\%":
            return value
        return re.sub(r"[^\n]", " ", value)
    return MASK.sub(replace, tex)


def _body(tex):
    """Limit editorial evidence to source between literal document delimiters."""
    visible = _visible(tex)
    start = re.search(r"\\begin\s*\{document\}", visible)
    if start:
        visible = visible[start.end():]
    return re.split(r"\\end\s*\{document\}", visible, maxsplit=1)[0]


def expand(run, text, fingerprints, documents=None):
    """Expand only literal local TeX input, without evaluating any TeX commands."""
    from replay import member
    remaining=16*1024*1024
    count=0
    def visit(value, stack):
        nonlocal remaining,count
        if len(stack)>16:
            raise ValueError
        parts=[]
        last=0
        visible=re.split(r"\\end\s*\{document\}",_visible(value),maxsplit=1)[0]
        for match in INCLUDE.finditer(visible):
            name=match[1].strip()
            if not name or name.split("/")[-1] in ("",".",".."):
                raise ValueError
            if not name.endswith(".tex"):
                name+=".tex"
            if name.casefold() in FILES or not re.fullmatch(r"[\w./ -]+\.tex",name):
                raise ValueError
            try:
                path=member(run,name,{".tex"})
            except ValueError:
                # A missing literal fragment is reported by _check_tex.
                if "/" not in name and name not in (".tex","..tex") and not (
                        (run/name).exists() or (run/name).is_symlink()):
                    continue
                raise
            count+=1
            if count>256 or path in stack or path.stat().st_size>remaining:
                raise ValueError
            raw=path.read_bytes()
            remaining-=len(raw)
            sha=sha256(raw).hexdigest()
            if remaining<0 or fingerprints.setdefault(name,sha)!=sha:
                raise ValueError
            fragment=raw.decode("utf16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig")
            fragment=fragment.replace("\r\n","\n").replace("\r","\n")
            if "\x00" in fragment:
                raise ValueError
            if documents is not None:
                documents.append(fragment)
            parts.extend([value[last:match.start()],"\n",visit(fragment,stack+(path,)),"\n"])
            last=match.end()
        parts.append(value[last:])
        return "".join(parts)
    return visit(text,())


def _bib_keys(text, errors):
    """Skip entire balanced records, including multiline nested titles."""
    pos = 0
    keys = Counter()
    start = re.compile(r"(?m)(?:^|(?<=[})]))[ \t]*@([a-zA-Z]+)\s*([{(])")
    while match := start.search(text, pos):
        kind, opening = match.groups()
        pos = match.end()
        if kind.casefold() not in ("comment", "string", "preamble"):
            key = re.match(r"\s*([^,\s{}()]+)\s*,", text[pos:pos+1024])
            if not key or not KEY.fullmatch(key[1]):
                errors.append("bib:malformed_key")
            else:
                keys[key[1]] += 1
        quoted = False
        depth = 0
        while pos < len(text):
            char = text[pos]
            pos += 1
            if char == "\\":
                pos += 1
            elif char == '"' and depth == 0:
                quoted = not quoted
            elif char == "{":
                depth += 1
            elif char == "}" and depth:
                depth -= 1
            elif not depth and not quoted and char == ("}" if opening == "{" else ")"):
                break
        else:
            errors.append("bib:unclosed_entry")
            break
    return keys


def _check_tex(tex, bib, report):
    errors, warnings = report["errors"], report["warnings"]
    refs, cites = set(), set()
    labels = Counter()
    entries = _bib_keys(bib, errors)
    counts = Counter()
    floats = []
    cite_all = False
    for match in COMMAND.finditer(tex):
        name = match["name"]
        if name in ("section", "subsection"):
            counts[name] += 1
            continue
        if name in ("include", "input"):
            warnings.append("tex:external_file_not_read")
            continue
        if name == "caption":
            if floats:
                floats[-1]["caption"] = True
            continue
        start = match.end()
        multi = name.lower().endswith("cites")
        if multi:
            start = re.compile(r"(?:\s*\([^()]*\)){0,2}").match(tex,start).end()
        argument = ARGUMENT.match(tex,start)
        if not argument:
            errors.append("tex:unsupported_argument")
            continue
        raw = argument[1].strip()
        if name in ("begin", "end"):
            kind = raw.rstrip("*")
            if kind in ("figure", "table"):
                if name == "begin":
                    floats.append({"kind":kind, "label":False, "caption":False})
                    counts[kind] += 1
                elif not floats or floats[-1]["kind"] != kind:
                    errors.append("tex:float_mismatch")
                else:
                    current = floats.pop()
                    for field in ("label", "caption"):
                        if not current[field]:
                            warnings.append(f"tex:{kind}_without_{field}")
            continue
        if name == "nocite" and raw == "*":
            cite_all = True
            continue
        keys = [item.strip() for item in raw.split(",")]
        if not all(KEY.fullmatch(key) for key in keys) or (
                name in ("label","bibitem") and len(keys) != 1):
            errors.append("tex:invalid_reference_key")
            continue
        if name == "label":
            labels[raw] += 1
            if floats:
                current = floats[-1]
                current["label"] = True
                if not current["caption"]:
                    warnings.append("tex:label_before_caption")
                if (raw.startswith("fig:") and current["kind"] == "table" or
                        raw.startswith("tab:") and current["kind"] == "figure"):
                    warnings.append("tex:float_label_prefix")
        elif name == "bibitem":
            entries[raw] += 1
        elif name.endswith("ref"):
            refs.update(keys)
        else:
            while multi:
                argument = ARGUMENT.match(tex,argument.end())
                if not argument:
                    break
                extra=[key.strip() for key in argument[1].split(",")]
                if not all(KEY.fullmatch(key) for key in extra):
                    errors.append("tex:invalid_reference_key")
                keys.extend(extra)
            if len(keys) != len(set(keys)):
                warnings.append("tex:repeated_citation_in_command")
            cites.update(keys)
    if floats:
        errors.append("tex:unclosed_float")
    counts.update(citations=len(cites), bibliography=len(entries), labels=len(labels),
                  references=len(refs), missing_citations=len(cites-entries.keys()),
                  missing_references=len(refs-labels.keys()),
                  unused_bibliography=0 if cite_all else len(entries.keys()-cites),
                  unused_labels=len(labels.keys()-refs))
    for key, scope, collection in (("citation","bib",entries),("label","tex",labels)):
        if any(n > 1 for n in collection.values()):
            errors.append(f"{scope}:duplicate_{key}")
    for key in ("missing_citations","missing_references"):
        if counts[key]:
            errors.append("tex:"+key)
    for key in ("unused_bibliography","unused_labels"):
        if counts[key]:
            warnings.append("tex:"+key)
    report["counts"] = dict(counts)


def _group_end(tex, start):
    """Index just after the brace group that opens at ``start`` (or the end of the text)."""
    depth = 0
    i = start
    while i < len(tex):
        ch = tex[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(tex)


def _enclosing_end(tex, pos):
    """End of the brace group that contains ``pos``; the end of the text at top level."""
    depth = 0
    i = pos
    while i < len(tex):
        ch = tex[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            if depth == 0:
                return i
            depth -= 1
        i += 1
    return len(tex)


WHITE = re.compile(r"\s*white\s*|\s*(?:1(?:\.0*)?|255)\s*(?:,\s*(?:1(?:\.0*)?|255)\s*){0,3}", re.I)
FALSE_IF = re.compile(r"\\if(?:false\b|\s*0(?!\d)|num\s*0\s*=\s*1(?!\d))")
IF_TOKEN = re.compile(r"(?<!\\newif)\\(if[a-zA-Z@]*|else|fi)(?![a-zA-Z@])")
DEFINITION = re.compile(r"\\(?:(?:re)?newcommand|providecommand|DeclareRobustCommand)\*?\s*\{?\s*\\([a-zA-Z@]+)\s*\}?"
                        r"\s*(?:\[\d\])?\s*(?:\[[^\]]*\])?\s*(?=\{)"
                        r"|\\[gex]?def\s*\\([a-zA-Z@]+)[^{]*(?=\{)")


def hidden_spans(tex):
    """Static view of source that a reader may never see. No TeX is run.

    Returns (start, end, kind) with kind ``not_rendered`` (false conditionals, unused macro
    bodies), ``invisible`` (white text, phantom, zero scaling) or ``uncertain`` (other
    conditionals and bodies of macros that are used: only the compiled document can tell).
    """
    spans = []
    stack = []
    for m in IF_TOKEN.finditer(tex):
        word = m.group(1)
        if word.startswith("if") and word != "ifthenelse":
            stack.append([m.start(), bool(FALSE_IF.match(tex, m.start())), None])
        elif word == "else" and stack:
            stack[-1][2] = m.start()
        elif word == "fi" and stack:
            start, false, middle = stack.pop()
            if false:
                spans.append((start, middle if middle is not None else m.end(), "not_rendered"))
            else:
                spans.append((start, m.end(), "uncertain"))
    for start, false, _ in stack:
        spans.append((start, len(tex), "not_rendered" if false else "uncertain"))
    for m in re.finditer(r"\\ifthenelse\b", tex):
        end = m.end()
        for _ in range(3):
            brace = tex.find("{", end)
            if brace < 0:
                break
            end = _group_end(tex, brace)
        spans.append((m.start(), end, "uncertain"))
    defined_white = {m[1].lower() for m in re.finditer(
        r"\\definecolor\s*\{([^{}]+)\}\s*\{[^{}]*\}\s*\{([^{}]*)\}", tex) if WHITE.fullmatch(m[2])}
    def white(value):
        return bool(WHITE.fullmatch(value)) or value.strip().lower() in defined_white
    definitions = []
    for m in DEFINITION.finditer(tex):
        name = m.group(1) or m.group(2)
        end = _group_end(tex, m.end())
        definitions.append((m.start(), end, name))
    for start, end, name in definitions:
        used = any(not (s <= u.start() < e) for u in re.finditer(r"\\" + re.escape(name) + r"(?![a-zA-Z@])", tex)
                   for s, e, _ in [(start, end, None)])
        spans.append((start, end, "uncertain" if used else "not_rendered"))
    for m in re.finditer(r"\\[hv]?phantom\s*(?=\{)", tex):
        spans.append((m.start(), _group_end(tex, m.end()), "invisible"))
    for m in re.finditer(r"\\textcolor\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}\s*(?=\{)", tex):
        if white(m[1]):
            spans.append((m.start(), _group_end(tex, m.end()), "invisible"))
    for m in re.finditer(r"\\color\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}", tex):
        if white(m[1]):
            spans.append((m.start(), _enclosing_end(tex, m.end()), "invisible"))
    for m in re.finditer(r"\\(?:scalebox\s*\{\s*0*(?:\.0*)?\s*\}|resizebox\s*\{\s*0*(?:\.0*)?\s*"
                         r"(?:pt|cm|mm|in|em|ex)?\s*\}\s*\{[^{}]*\})\s*(?=\{)", tex):
        spans.append((m.start(), _group_end(tex, m.end()), "invisible"))
    return spans


def _without(tex, spans, kinds):
    chars = list(tex)
    for start, end, kind in spans:
        if kind in kinds:
            for i in range(start, end):
                if chars[i] != "\n":
                    chars[i] = " "
    return "".join(chars)


def plain_text(tex):
    """Rough reading text of a TeX fragment, for matching against text from a PDF."""
    text = re.sub(r"\\(?:cite\w*|ref|label|eqref|autoref|cref|Cref)\*?\s*(?:\[[^\]]*\])*\s*\{[^{}]*\}", " ", tex)
    text = re.sub(r"\\[a-zA-Z@]+\*?\s*(?:\[[^\]]*\])?", " ", text)
    text = re.sub(r"[{}~$\\]", " ", text).replace("--", "-")
    return " ".join(text.split()).casefold()


def pdf_text(data):
    """(visible, hidden) text of a user-supplied compiled PDF. Never compiles anything."""
    import fitz
    visible, hidden = [], []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            area = page.rect
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        box = fitz.Rect(span["bbox"])
                        invisible = (span.get("color", 0) & 0xFFFFFF) >= 0xF5F5F5 or span.get("size", 0) < 3 \
                            or not box.intersects(area) or span.get("alpha", 255) < 32
                        (hidden if invisible else visible).append(span["text"])
    squash = lambda parts: " ".join(" ".join(parts).replace("-\n", "").split()).casefold()
    return squash(visible), squash(hidden)


def _unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError
    return obj


def _compact(text):
    return " ".join(text.split())


def _target_changed(answer, original, revised, after):
    """For named targets, require a changed target overlapping the cited passage."""
    lower = answer.casefold()
    def targets(text):
        if lower.endswith(" caption."):
            kind = "table" if lower.endswith("table caption.") else "figure"
            for block in re.finditer(r"\\begin\s*\{("+kind+r"\*?)\}(.*?)\\end\s*\{\1\}",text):
                for m in re.finditer(r"\\caption\s*(?:\[[^]]*\])?\s*\{(?:[^{}]|\{[^{}]*\})*\}",block[2]):
                    yield block.start(2)+m.start(), m[0]
        elif lower.endswith(("citation.","reference.")):
            for m in re.finditer(r"\\(?:[a-zA-Z]*cite\w*|[a-zA-Z]*ref|bibitem)\*?(?:\s*\[[^]]*\])*\s*\{[^{}]+\}",text):
                yield m.start(), m[0]
        else:
            title = "methods?" if lower.endswith("methods section.") else "limitations?"
            for m in re.finditer(r"\\section\*?\s*\{([^{}]+)\}.*?(?=\\section\b|\Z)",text):
                if re.search(r"\b"+title+r"\b",m[1],re.I):
                    yield m.start(),m[0]
    if not lower.endswith((" caption.","citation.","reference."," section.")):
        return True
    old = {item for _,item in targets(original)}
    start = revised.index(after)
    return any(item not in old and pos < start+len(after) and start < pos+len(item)
               for pos,item in targets(revised))


def _check_changes(files, answers, report):
    raw = json.loads(files["changes.json"], object_pairs_hook=_unique)
    if not isinstance(raw,dict) or not raw:
        raise ValueError
    original, revised = (_compact(_body(files[name])) for name in ("original.tex","revised.tex"))
    spans = hidden_spans(files["revised.tex"])
    rendered = _compact(_body(_without(files["revised.tex"], spans, {"not_rendered"})))
    shown = _compact(_body(_without(files["revised.tex"], spans, {"not_rendered", "invisible"})))
    certain = _compact(_body(_without(files["revised.tex"], spans, {"not_rendered", "invisible", "uncertain"})))
    report.setdefault("render", [])
    used = {}
    errors = report["errors"]
    for key, entries in raw.items():
        if not ISSUE.fullmatch(key) or key not in answers:
            errors.append("changes:unknown_id")
            continue
        if not isinstance(entries,list) or not entries:
            raise ValueError
        paragraphs = {p.strip() for p in re.split(r"\n[ \t]*\n",answers[key])}
        accepted = []
        for item in entries:
            if (not isinstance(item,dict) or set(item) != {"before","after","answer"}
                    or not all(isinstance(s,str) and s.strip() == s and s for s in item.values())):
                raise ValueError
            before, after, answer = _compact(item["before"]), _compact(item["after"]), item["answer"]
            if before not in original or before in revised:
                errors.append(f"{key}:original_change_not_found")
            elif after not in revised or after in original:
                errors.append(f"{key}:revised_change_not_found")
            elif answer not in paragraphs:
                errors.append(f"{key}:revision_answer_mismatch")
            elif not EDITORIAL.fullmatch(answer):
                errors.append(f"{key}:not_an_editorial_statement")
            elif original.count(before)!=1 or revised.count(after)!=1:
                errors.append(f"{key}:ambiguous_change")
            elif not _target_changed(answer,original,revised,after):
                errors.append(f"{key}:revision_target_mismatch")
            elif after not in rendered:
                errors.append(f"{key}:revision_not_rendered")  # false conditional or unused macro
            elif after not in shown:
                errors.append(f"{key}:revision_hidden_text")  # white, phantom or zero-sized
            elif (before,after) in used and used[before,after]!=answer:
                errors.append(f"{key}:conflicting_revision_claims")
            else:
                if (before,after) in used:
                    report["warnings"].append(f"{key}:shared_revision")
                used[before,after]=answer
                if answer not in accepted:
                    accepted.append(answer)
                report["render"].append(dict(issue=key, answer=answer, after=item["after"],
                                             conditional=after not in certain, status="unverified"))
        if accepted:
            report["approved_revisions"][key] = accepted


def inspect(run, answers):
    """Return diagnostics, byte fingerprints, and a confidential unified diff."""
    report = {"errors":[], "warnings":[], "approved_revisions":{}, "counts":{}}
    fingerprints, files = {}, {}
    diff = ""
    for name in FILES:
        path = run/name
        if path.is_symlink():
            report["errors"].append("manuscript:linked_input:"+name)
            continue
        if not path.exists():
            continue
        try:
            if not path.is_file():
                raise ValueError
            data = path.read_bytes()
            fingerprints[name] = sha256(data).hexdigest()
            encoding = "utf16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
            files[name] = data.decode(encoding).replace("\r\n","\n").replace("\r","\n")
            if not files[name].strip() or "\0" in files[name]:
                raise ValueError
        except (OSError,ValueError):
            report["errors"].append("manuscript:invalid_input:"+name)
    if not files:
        return report, fingerprints, diff
    if "revised.tex" not in files:
        report["errors"].append("manuscript:missing_revised")
    else:
        try:
            for name in ("original.tex","revised.tex"):
                if name in files:
                    files[name]=expand(run,files[name],fingerprints)
        except (ValueError, OSError, RuntimeError):
            report["errors"].append("tex:invalid_include")
            return report,fingerprints,""
        if "original.tex" in files and re.search(r"\\(?:include|input)\b",_body(files["original.tex"])):
            report["warnings"].append("tex:external_file_not_read")
        _check_tex(_body(files["revised.tex"]),files.get("references.bib",""),report)
        if "original.tex" in files:
            lines = unified_diff(files["original.tex"].splitlines(), files["revised.tex"].splitlines(),
                                 fromfile="original.tex", tofile="revised.tex", lineterm="")
            diff = "".join(line+"\n" for line in lines)
            if not diff:
                report["warnings"].append("manuscript:no_changes")
            elif "changes.json" not in files:
                report["warnings"].append("manuscript:unmapped_changes")
            if "changes.json" in files:
                try:
                    _check_changes(files,answers,report)
                except (ValueError,RecursionError):
                    report["errors"].append("changes:invalid_mapping")
        elif "changes.json" in files:
            report["errors"].append("manuscript:missing_original")
    pdf = run/"revised.pdf"
    if pdf.exists() and report.get("render"):
        if pdf.is_symlink() or not pdf.is_file():
            report["errors"].append("manuscript:linked_input:revised.pdf")
        else:
            data = pdf.read_bytes()
            fingerprints["revised.pdf"] = sha256(data).hexdigest()
            try:
                visible, hidden = pdf_text(data)
            except Exception:
                report["warnings"].append("manuscript:revised_pdf_unreadable")
                visible = hidden = None
            for item in report["render"]:
                words = plain_text(item["after"])
                if visible is None or not words:
                    continue
                if words in visible:
                    item["status"] = "verified_in_pdf"
                elif words in hidden:
                    item["status"] = "hidden_in_pdf"
                    report["errors"].append(item["issue"]+":revision_hidden_text")
    elif pdf.exists():
        fingerprints["revised.pdf"] = sha256(pdf.read_bytes()).hexdigest()
    if report["errors"]:
        report["approved_revisions"].clear()
    for field in ("errors","warnings"):
        report[field] = sorted(set(report[field]))
    return report, fingerprints, diff
