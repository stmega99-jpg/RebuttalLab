"""Offline preparation and validation of a Codex rebuttal workspace."""
import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from privacy import normalized, query_risks, risks
import privacy
import results
import builder
import claims
import execution_record
import ledger
import manuscript
import replay
import verdict


ROOT = Path(__file__).resolve().parent
ISSUE = r"(?:R[1-9]\d*|AC|Meta)\.[WQ]?[1-9]\d*"
SOURCE = r"S[1-9]\d*"
REF = re.compile(r"\[(" + SOURCE + r")\]")
EXPORT_REF = re.compile(r"[ \t]*\[("+SOURCE+r")\]")
NUMBER = re.compile(r"(?<![\d.])[-+−]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?%?", re.I)
TODO = re.compile(r"\b(?:TODO|FIXME|TBD|XXX|PLACEHOLDER)\b|未記入|^(?:要確認|未確認)$|【仮】|\{\{", re.I)
MODIFIERS = r"(?:(?:[a-z]+ly|already|also|further|now|just)\s+){0,4}"
COMPLETED = re.compile(
    r"\b(?:we|i)\s+" + MODIFIERS + r"(?:(?:have|had)\s+)?" + MODIFIERS +
    r"(?:conducted|ran|reran|repeated|performed|replicated|tested|evaluated|included|"
    r"collected|observed|measured|confirmed|found|added|updated|revised|modified|corrected|"
    r"clarified|changed|edited|reworded)\b"
    r"|\b(?:was|were|has been|have been)\s+" + MODIFIERS +
    r"(?:conducted|performed|evaluated|tested|added|revised|updated|"
    r"corrected|clarified|changed|edited|reworded)\b"
    r"|\b(?:our|the|new|additional)\s+(?:[\w-]+\s+){0,3}(?:experiments?|results?|findings?|evaluations?)\s+"
    r"(?:show|demonstrate|confirm|indicate|establish)\w*\b"
    r"|\b(?:revised manuscript|revision|manuscript|paper|appendix)\s+now (?:includes?|contains?|reports?)\b"
    r"|\b(?:fully addressed in the camera-ready|prior work has (?:firmly )?established)\b"
    r"|追加実験[^。！？\n]{0,60}(?:確認|実施|行い|示し)"
    r"|\b(?:statistically significant|significantly (?:higher|lower|better|worse))\b"
    r"|(?:実験を実施した|修正済み|追記しました|有意差を確認)"
    # v2.2: Japanese completion reports in the past tense or as "done" (not future plans).
    r"|(?:修正|追加|変更|更新|改訂|明確化|明記|実施|実行|再実験|評価|検証|測定|収集|追記|削除|"
    r"書き直|加筆|訂正|反映|記載|確認|維持|再現|比較|分析|解析|集計|調査|検出|観察|観測|計算|"
    r"学習|実装|適用|導入)(?:を)?(?:し(?:ました|た(?=[。．、，\s]|$)|[、，])|いたしました|"
    r"され(?:ました|た(?=[。．、，\s]|$))|済み?|を?行(?:いました|った(?=[。．、，\s]|$)|い[、，]))"
    # v2.2 final: a continuative "…を行い、" also reports work as done.
    r"|(?:を|も)行(?:いました|った(?=[。．、，\s]|$)|い[、，])", re.I)
INTERVAL = re.compile(r"\[\s*[-+−]?\d*\.?\d+%?\s*,\s*[-+−]?\d*\.?\d+%?\s*\]")
STRUCTURAL = re.compile(
    r"(?<!\w)(?:section|sec\.|table|figure|fig\.|reviewer|line|appendix|equation|footnote|§)"
    r"[ \t]+(?:[A-Z]\.?)?\d+(?:\.\d+)*[a-z]?(?!\w|\.\d|\s*(?:%|percent\b))"
    # v2.2 final: Japanese forms (表2, 図3, 式(4), 5節, 第2章, 12行目). 脚注 is left out on
    # purpose: English "note 5" is not structural ("we note 3 failures"), so stripping
    # 脚注5 would make a translated finding and answer disagree.
    r"|(?:表|図|付録|査読者)[ \t]*(?:[A-Z]\.?)?\d+(?:\.\d+)*[a-z]?(?![\d.]|\s*(?:%|％|パーセント))"
    r"|式[ \t]*[(（]\d+[)）]|第?[ \t]*(?<![\d.])\d+(?:\.\d+)*[ \t]*(?:節|章|段落|行目)",re.I)
CONCLUSION = re.compile(
    r"\b(?:outperform(?:s|ed|ing)?|surpass(?:es|ed|ing)?|superior(?:ity)?|"
    r"clear (?:empirical )?support|(?:confirm|prove|validate|establish|demonstrate)s? "
    r"(?:(?:our|the) )?(?:hypothesis|effectiveness|benefit|advantage|improvement)|"
    r"(?:group |method |model )?[ab] (?:is |was |performs? |performed )?"
    r"(?:\w+ly )?(?:higher|lower|better|worse|greater|smaller|larger) than)\b"
    r"|(?:上回(?:る|った)|下回(?:る|った)|優れてい|優位性を|仮説を(?:実証|確認|裏付け))",re.I)
WORD_COUNT = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
    r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|"
    r"eighty|ninety|hundred|thousand|dozen|several|multiple)\s+(?:[\w-]+\s+){0,3}"
    r"(?:percent|participants?|annotators?|subjects?|trials?|experiments?|cases?|evaluations?|"
    r"datasets?|benchmarks?|samples?|models?|conversations?)\b",re.I)
FIELDS = {"manuscript": "原稿の位置", "basis": "判断の根拠", "limitations": "限界"}
DECISIONS = {"answer": "根拠を示して回答", "revise": "限定して修正", "investigate": "追加検証が必要"}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def read(path):
    require(path.is_file() and not path.is_symlink(), "missing_or_linked_input")
    with path.open("rb") as stream:
        bom = stream.read(2)
    return path.read_text(encoding="utf-16" if bom in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate_json_key")
    return obj


def parse(text):
    data = json.loads(text, object_pairs_hook=unique)
    require(isinstance(data, dict), "expected_json_object")
    return data


def sections(text):
    groups = {}
    current = None
    fence = None
    for line in text.splitlines():
        if current and fence:
            groups[current].append(line)
            if re.fullmatch(re.escape(fence)+re.escape(fence[0])+r"*\s*",line.strip()):
                fence=None
            continue
        if current and (marker:=re.match(r"\s*(`{3,}|~{3,})",line)):
            fence=marker[1]
        if line.lstrip().startswith("#") and not (current and re.match(r"^#{3,6} ",line)):
            heading = re.fullmatch(r"## (" + ISSUE + r")", line.rstrip())
            require(heading, "expected_heading_##_R1.1")
            current = heading[1]
            require(current not in groups, "duplicate_id:" + current)
            groups[current] = []
        elif current:
            groups[current].append(line)
        else:
            require(not line.strip(), "text_before_first_id")
    require(not fence,"unclosed_code_fence")
    require(groups, "missing_ids")
    return {key: "\n".join(lines).strip() for key, lines in groups.items()}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(content)


def pretty(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def positive_limit(limit):
    return limit is None or (type(limit) is int and limit > 0)


def measure_output(draft, policy_info):
    """Count the exported answer, retaining all non-ID headings and literal code."""
    options=policy_info.get("counting",{})
    require(isinstance(options,dict) and set(options)<={"include_id_headings","include_whitespace"}
            and all(type(v) is bool for v in options.values()),"invalid_counting_policy")
    mode=dict(include_id_headings=True,include_whitespace=True)|options
    text=draft if mode["include_id_headings"] else "\n\n".join(sections(draft).values())
    count=len(text) if mode["include_whitespace"] else sum(not c.isspace() for c in text)
    return {"words":len(text.split()),"chars":count},mode


def coverage(raw, items):
    """Every non-whitespace character must be accounted for, without overlaps."""
    cursor = 0
    spans = {}
    for key, text in items.items():
        start = cursor
        while start < len(raw) and raw[start].isspace():
            start += 1
        if not text or not raw.startswith(text, start):
            raise Invalid(f"{key}:raw_review_mismatch")
        cursor = start + len(text)
        spans[key] = [start, cursor]
    require(not raw[cursor:].strip(), "raw_review_uncovered_tail")
    return spans


# r2 (re-audit I-13): "Please describe the file format and state the license." asks two things.
# The verbs after "and" now include the common request verbs that are not also common nouns
# ("state", "give", "indicate", "mention", "summarize", ...). Words that are often nouns in a list
# of objects ("test", "note", "list", "run", "share") are left out: "report the train and test
# splits" is one request about two objects, which claims.facets handles.
_ASK_VERBS = (r"explain|provide|report|compare|clarify|justify|show|describe|discuss|address|specify|"
              r"evaluate|include|add|distinguish|state|give|indicate|mention|summari[sz]e|outline|quantify|"
              r"motivate|analy[sz]e|elaborate|define|cite|detail|consider")
REQUEST_BREAK = re.compile(
    r"(?<=[?？。！!])\s*|(?<=[.,:])\s+(?=(?:(?:and|also|then)\s+)*"
    r"(?:please|could you|can you|would you|" + _ASK_VERBS + r")(?![\w-]))"
    r"|\s+(?=and\s+(?:also\s+)?(?:please|" + _ASK_VERBS + r")(?![\w-]))"
    r"|\n+(?=\s*(?:[-*]|\d+[.)])\s)|(?<=[;；])\s*",re.I)


# r1 (re-audit I-13): "…を説明し、…の根拠を示してください" asks two things. A Japanese request is split
# after a clause that ends in a verb's continuative form when the rest is a request.
JA_CONTINUATIVE = ("説明し", "示し", "述べ", "記述し", "記載し", "明記し", "報告し", "追加し", "比較し",
                   "議論し", "検討し", "評価し", "分析し", "明確にし", "明らかにし", "提示し", "追記し",
                   "修正し", "考察し", "確認し", "検証し", "実施し", "加え", "挙げ", "含め")
JA_ASK = re.compile(r"ください|下さい|してほしい|して欲しい|いただけ|願い")


def ja_request_split(text):
    """Pieces of ``text`` cut after "…し、" when the remainder of the sentence is a request."""
    pieces, cursor = [], 0
    for m in re.finditer("、", text):
        before = text[cursor:m.start()]
        rest = text[m.end():].split("。", 1)[0]
        if before.endswith(JA_CONTINUATIVE) and JA_ASK.search(rest):
            pieces.append(text[cursor:m.end()])  # the comma stays with its clause (raw coverage)
            cursor = m.end()
    pieces.append(text[cursor:])
    return pieces


def _unit_kind(piece):
    """Kind of a request piece. A piece cut before a request verb ("and justify the threshold")
    is a request even though it starts with a conjunction (re-audit I-13)."""
    if piece.strip().rstrip("、").endswith(JA_CONTINUATIVE) and piece.strip().endswith("、"):
        return "request"  # only cut so when the rest of the sentence asks (ja_request_split)
    return claims.classify_sentence(re.sub(r"^(?:(?:and|also|then|as well as)\s+)+", "", piece, flags=re.I))


def request_units(comment):
    """[(text, kind)]: one unit per request (v2.2, I-13). Statements attach to the next request.

    Sentences are split on any sentence end, not only on listed verbs, so a second request in a
    new sentence ("I would like to see X. The authors should also discuss Y.") is its own unit.
    """
    units = []
    for text, kind in claims.request_items(comment):
        if kind in ("praise", "general"):
            units.append((text, kind))
            continue
        pieces = [p.strip() for q in REQUEST_BREAK.split(text) if q and q.strip()
                  for p in ja_request_split(q) if p and p.strip()]
        groups = []
        for piece in pieces:
            if groups and _unit_kind(groups[-1][-1]) not in ("request", "concern"):
                groups[-1].append(piece)
            else:
                groups.append([piece])
        if len(groups) > 1 and _unit_kind(groups[-1][0]) not in ("request", "concern"):
            groups[-2].extend(groups.pop())
        cursor = 0
        for group in groups:
            start = text.index(group[0], cursor)
            end = start
            for piece in group:
                end = text.index(piece, end) + len(piece)
            units.append((text[start:end], kind))
            cursor = end
    return units


def requests_for(comment):
    return [text for text, _ in request_units(comment)]


def request_template(items):
    result={}
    for key,text in items.items():
        parts=requests_for(text)
        if len(parts)>1:
            result[key]=[dict(request=p,answer="") for p in parts]
    return result


def request_status(comment,answer,entry):
    """Report only indexes and character offsets. Never print raw review text."""
    proposed=requests_for(comment)
    mapping=entry.get("responses")
    if mapping is None:
        return ([{"request":i+1, "answer_span":None, "text":t, "status":"answered"}
                 for i,t in enumerate(proposed)] if len(proposed)>1 else [])
    require(isinstance(mapping,list) and mapping,"invalid_request_map")
    spans=[]
    parts=[]
    for i,row in enumerate(mapping,1):
        require(isinstance(row,dict) and {"request","answer"}<=set(row)<={"request","answer","status","reason"}
                and all(isinstance(x,str) for x in row.values()) and row["request"].strip()
                and row.get("status","answered") in ("answered","declined","not_applicable")
                and (row.get("status","answered")=="answered" or populated(row.get("reason"))),
                "invalid_request_map")
        parts.append(row["request"])
        quote=row["answer"].strip()
        start=answer.find(quote)
        span=None
        if quote:
            require(populated(quote) and start>=0 and answer.count(quote)==1 and
                    (re.search(r"[^\W\d_]",quote) or REF.fullmatch(quote)),"stale_answer_span")
            span=[start,start+len(quote)]
        spans.append(dict(request=i,answer_span=span,text=row["request"],
                          status=row.get("status","answered")))
    try:
        coverage(comment,{str(i):p.strip() for i,p in enumerate(parts)})
    except Invalid:
        raise Invalid("request_text_mismatch") from None
    if len(parts)<len(proposed):
        require(populated(entry.get("merge_reason")),"request_merge_reason_required")
    return spans


def initialize(original, root, words=None, chars=None, raw=None):
    items = sections(original)
    require(all(items.values()), "empty_comment")
    require(positive_limit(words) and positive_limit(chars), "invalid_limit")
    if raw is not None:
        coverage(raw,items)
    root.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="case-", dir=root))
    details = {i: dict.fromkeys(FIELDS, "") | {"decision": "", "sources": [], "pending": []}
               for i in items}
    for key,rows in request_template(items).items():
        details[key]["responses"]=rows
    save(run/"reviews.md", original)
    if raw is not None:
        save(run/"raw_reviews.txt", raw)
    save(run/"response.md", "\n".join(f"## {i}\n\nTODO\n" for i in items))
    save(run/"evidence.json", pretty({"max_words": words, "max_chars": chars,
                                     "issues": details, "sources": {}}))
    save(run/"private.txt", "")
    save(run/"queries.txt", "")
    save(run/"policy.json", pretty(dict(mode="local", venue_rules="", disclosure="",
                                       data_terms="", external_approved=False)))
    return run


def policy(run, for_search=False):
    """Review operator declarations, never grant or request network permissions."""
    if not (run/"policy.json").exists():
        return "unrecorded", ["missing_policy"] if for_search else []
    info = parse(read(run/"policy.json"))
    mode = info.get("mode")
    require(mode in ("local", "public", "assisted"), "invalid_policy_mode")
    errors = []
    if for_search and mode == "local":
        errors.append("local_mode_no_search")
    if mode != "local" and info.get("external_approved") is not True:
        errors.append("external_use_not_confirmed")
    if mode == "assisted":
        for name in ("venue_rules","disclosure","data_terms"):
            if not populated(info.get(name)):
                errors.append("missing_policy_"+name)
    return mode, errors


def claim_screening(run, errors):
    """r1: policy key claim_screening. "cues" (default) sends sentences with a result, status,
    observation or comparison cue that no rule classified to a person; "all" sends every
    declarative answer sentence that no rule classified."""
    if not (run/"policy.json").exists():
        return "all"  # r3.1: total classification is the default
    value = parse(read(run/"policy.json")).get("claim_screening", "all")
    if value not in ("cues", "all"):
        errors.append("invalid_policy_claim_screening")
        return "all"
    return value


def private_terms(run):
    terms=privacy.plain_terms(read(run/"private.txt").splitlines()) if (run/"private.txt").exists() else []
    if (run/"policy.json").exists():
        terms.extend(privacy.policy_terms(parse(read(run/"policy.json"))))
    return terms


def queries(run, preflight=True):
    docs = [read(run/"reviews.md")]
    if preflight and (run/"evidence.json").exists():
        docs.append(read(run/"evidence.json"))
    for name in ("manuscript.txt","raw_reviews.txt","original.tex","revised.tex","references.bib",
                 "response.md","changes.json"):
        if (run/name).exists():
            docs.append(read(run/name))
            if name.endswith(".tex"):
                try:
                    manuscript.expand(run,docs[-1],{},docs)
                except (ValueError,OSError,RuntimeError):
                    raise Invalid("tex:invalid_include") from None
    private = private_terms(run)
    lines = [x.strip() for x in read(run/"queries.txt").splitlines() if x.strip()]
    require(lines, "empty_queries")
    errors = [f"query_{n}:{flag}" for n, q in enumerate(lines, 1)
              for flag in query_risks(q, private, docs, preflight=preflight)]
    # v2.2 (I-20): a line that differs from an earlier one only in case, spacing or closing
    # punctuation is the same search and cannot count as a separate (challenge) search.
    seen = {}
    for n, q in enumerate(lines, 1):
        key = privacy.canonical_query(q)
        if key in seen:
            errors.append(f"query_{n}:duplicate_query_variant")
        seen.setdefault(key, n)
    if preflight:
        errors.extend(policy(run, True)[1])
    # Never print the actual query, including on failure.
    return {"errors": errors, "query_count": len(lines),
            "queries_sha256": digest(pretty(lines).encode())}


def populated(value):
    return isinstance(value, str) and bool(value.strip()) and not TODO.search(value)


def numbers(text):
    value = re.sub(r"(?<=\d)\s*(?:percent\b|per cent\b|%)", "%", normalized(text))
    value = re.sub(r"\bgpt-\d+(?:\.\d+)?[a-z]*\b(?!%|\.\d)", "", value)
    value = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " ", value)
    value = re.sub(r"(?<!\d)([-+−])\s+(?=\.?\d)", r"\1", value)
    return {(Decimal(x.rstrip("%").replace(",", "").replace("−", "-")), x.endswith("%"))
            for x in NUMBER.findall(value)}


def without_public_ids(text,identifiers):
    for kind,value in identifiers.items():
        text=re.sub(r"(?<!\w)"+re.escape(kind)+r"\s*:\s*"+re.escape(value)+r"(?!\w)",
                    " ",text,flags=re.I)
    return text


def measured(text,identifiers):
    """Exclude only declared publication identifiers, internal tags and structural references."""
    text=without_public_ids(text,identifiers)
    return numbers(STRUCTURAL.sub(" ",REF.sub(" ",text)))


def quantity_prompts(passages,finding,identifiers):
    """Require a separate attribution for each distinct numeric value, including extra notes."""
    in_answer=set().union(*(measured(p,identifiers) for p in passages))
    in_finding=measured(finding,identifiers)
    rows=[]
    for value,percent in sorted(in_answer|in_finding):
        item={"value":str(value)+("%" if percent else ""),"target":"","unit":"","locator":""}
        if (value,percent) in in_answer:
            item["answer_quote"]=""
        if (value,percent) in in_finding:
            item["finding_quote"]=""
        rows.append(item)
    return rows


def group_values(text):
    """Bind explicit group labels to immediately following measurements."""
    values={}
    for match in re.finditer(r"\bgroup\s+([a-z])\b\s*(?:[:=]|had|was|has|with|is)?\s*("
                             +NUMBER.pattern+r")(?:\s*(percent\b|%))?",normalized(text)):
        amount=match[2]+(match[3] or "")
        values.setdefault(match[1],set()).update(numbers(amount))
    return values


def conflicting_groups(passages,finding):
    support=group_values(finding)
    return any(label in support and not measurements<=support[label]
               for label,measurements in group_values("\n".join(passages)).items())


def quantities_checked(rows,expected,passages,finding,identifiers):
    if not isinstance(rows,list) or len(rows)!=len(expected) or conflicting_groups(passages,finding):
        return False
    for row,template in zip(rows,expected):
        if (not isinstance(row,dict) or row.keys()!=template.keys()
                or row["value"]!=template["value"] or not all(map(populated,row.values()))):
            return False
        for name,texts in (("answer_quote",passages),("finding_quote",[finding])):
            if name not in row:
                continue
            quote=row[name]
            if (not any(quote in text for text in texts)
                    or measured(quote,identifiers)!=numbers(row["value"])
                    or not re.search(r"[^\W\d_]",NUMBER.sub("",quote))):
                return False
    return True


def metadata_recheck(sid, metadata, decisions, days, holds, errors, warnings):
    """I-12: a stale or undated "no retraction" result needs a dated recheck by a person.
    The recheck itself expires after the same number of days; an old decision cannot extend it."""
    import metadata_check
    state = metadata.get("freshness")
    if state not in ("stale", "undated") or metadata.get("retraction_status") == "signal":
        return
    body = ["metadata", sid, metadata.get("metadata_sha256"), metadata.get("retrieved")]

    def check(fields, item):
        try:
            when = metadata_check.parse_date(fields.get("checked_on"))
        except ValueError:
            return False
        on = metadata_check.today()
        if when > on or (on - when).days > days:
            return False
        retrieved = metadata.get("retrieved")
        return retrieved is None or when >= metadata_check.parse_date(retrieved)

    note = (sid + " の撤回・訂正状況を出版社または索引の現在のページで確認し、確認した日付と場所を記録してください"
            + ("（取得日の記録がありません）" if state == "undated" else "（取得日 " + metadata["retrieved"]
               + " から " + str(days) + " 日を超えています）"))
    cand = dict(kind="metadata", issue=sid, note=note, reason=note, options=[], prefill={},
                check=check, start=None, end=None, id=ledger.candidate_id("MD", body),
                digest=ledger.digest(body))
    status, item = ledger.resolve(cand, decisions or {})
    cand["state"] = status
    holds.append(cand)
    if status == "rejected":
        errors.append(sid + ":retraction_or_notice")
    elif status == "cleared":
        code = sid + ":retraction_status_" + state
        if code in warnings:
            warnings.remove(code)
        warnings.append(sid + ":retraction_rechecked")
        metadata["freshness"] = "rechecked"
        metadata["rechecked_on"] = item["fields"]["checked_on"].strip()
        metadata["expires"] = (metadata_check.parse_date(metadata["rechecked_on"])
                               + __import__("datetime").timedelta(days=days)).isoformat()


# r3: a source the author entered by hand (origin "direct") is allowed, but its record says how it
# was obtained and who checked what, when. It is never shown as found through Context.dev Scholar.
MANUAL_ROUTES = {"publisher_page": "出版社のページ", "doi_resolver": "DOI の解決先", "preprint_server": "プレプリントサーバー",
                 "repository": "リポジトリ", "library": "図書館・データベース", "author_provided": "著者からの提供",
                 "reviewer_provided": "査読者の提示", "other": "その他"}
MANUAL_CHECKS = ("passage", "locator", "bibliography", "retraction")
MANUAL_CHECKERS = ("author", "coauthor", "independent")


def manual_provenance(record):
    """Problems with a hand-entered source's acquisition route and verification history; [] when
    complete. acquisition = {route, detail, obtained_on}; verification = [{checked_on, checked,
    by}], with at least one entry that checked the passage and the locator against the source."""
    import metadata_check
    problems = []
    on = metadata_check.today()
    got = record.get("acquisition")
    obtained = None
    if not isinstance(got, dict) or got.get("route") not in MANUAL_ROUTES or not populated(got.get("detail")):
        problems.append("acquisition")
    else:
        try:
            obtained = metadata_check.parse_date(got.get("obtained_on"))
            if obtained > on:
                problems.append("acquisition_date")
        except ValueError:
            problems.append("acquisition_date")
    history = record.get("verification")
    if not isinstance(history, list) or not history:
        problems.append("verification")
        return problems
    for i, row in enumerate(history):
        checked = row.get("checked") if isinstance(row, dict) else None
        if not isinstance(checked, list) or not checked or not set(checked) <= set(MANUAL_CHECKS) or \
                row.get("by") not in MANUAL_CHECKERS:
            problems.append(f"verification_{i + 1}")
            continue
        try:
            when = metadata_check.parse_date(row.get("checked_on"))
            if when > on or (obtained is not None and when < obtained):
                problems.append(f"verification_{i + 1}_date")
        except ValueError:
            problems.append(f"verification_{i + 1}_date")
    if not any(isinstance(r, dict) and isinstance(r.get("checked"), list) and {"passage", "locator"} <= set(r["checked"])
               for r in history):
        problems.append("passage_not_checked")
    return problems


def manual_summary(record):
    """Route, date and history counts for the report; no free text from the record."""
    got = record.get("acquisition") or {}
    history = [r for r in record.get("verification") or [] if isinstance(r, dict)]
    latest = max((r.get("checked_on", "") for r in history), default="")
    return {"route": got.get("route", ""), "obtained_on": got.get("obtained_on", ""),
            "verifications": len(history), "latest_check": latest,
            "checkers": sorted({r.get("by", "") for r in history} - {""})}


def inspect_sources(run, sources, errors, warnings, inputs, strict, replay_map=None,
                    decisions=None, holds=None):
    import metadata_check
    import scholar
    holds = [] if holds is None else holds
    try:
        policy_info = parse(read(run/"policy.json")) if (run/"policy.json").exists() else {}
        days = metadata_check.max_age(policy_info)
    except ValueError:
        raise Invalid("invalid_metadata_freshness") from None
    audit = {}
    approved = {}
    local = {}
    provenance = {}
    statistical_sources=[]
    specs = replay.manifest(replay_map)
    require(isinstance(sources, dict), "invalid_sources")
    for sid, src in sources.items():
        require(re.fullmatch(SOURCE, sid) and isinstance(src, dict), "invalid_source")
        require(not {"_quantity_prompts","_passages"}.intersection(src),"reserved_source_field")
        if not populated(src.get("locator")) or src.get("verified") is not True:
            errors.append(f"{sid}:incomplete_verification")
        if "url" in src and "file" not in src:
            require(isinstance(src["url"], str), "invalid_url")
            url = urlsplit(src["url"])
            if url.scheme != "https" or not url.hostname or url.username is not None or re.search(r"\s", src["url"]):
                errors.append(f"{sid}:invalid_public_url")
            record_path = run/(sid+".source.json")
            if not record_path.is_file() or record_path.is_symlink():
                errors.append(f"{sid}:missing_source_record")
                continue
            record_text = read(record_path)
            record = parse(record_text)
            if (digest(record_text.encode()) != src.get("record_sha256")
                    or not all(populated(record.get(k)) and src.get(k) == record[k]
                               for k in ("url","locator","finding"))
                    or record.get("origin") not in ("direct","search")
                    or not populated(record.get("title"))
                    or not isinstance(record.get("passages"),list) or not record["passages"]
                    or not all(populated(x) for x in record["passages"])):
                errors.append(f"{sid}:source_record_mismatch")
                continue
            if record["origin"] == "search" and not ((run/"queries.txt").is_file()
                    and read(run/"queries.txt").strip()):
                errors.append(f"{sid}:missing_search_history")
            if record["origin"] == "direct" and record.get("searches"):
                errors.append(f"{sid}:conflicting_origin")
            if record["origin"] == "direct" and manual_provenance(record):
                errors.append(f"{sid}:manual_source_provenance_missing")
            metadata, hashes = metadata_check.inspect(run,sid,record,max_age_days=days)
            inputs.update(hashes)
            errors.extend(metadata["errors"])
            warnings.extend(metadata["warnings"])
            metadata_recheck(sid, metadata, decisions, days, holds, errors, warnings)
            audit[sid] = {"metadata":metadata,"origin":record["origin"],
                          "primary_source":"unverified"}
            if record["origin"] == "direct":
                audit[sid]["manual"] = manual_summary(record)
            try:
                audit[sid]["identifiers"] = metadata_check.identifiers(record)
            except ValueError:
                errors.append(sid+":invalid_public_identifier")
                audit[sid]["identifiers"] = {}
            identifiers=audit[sid]["identifiers"]
            prompts=quantity_prompts(record["passages"],src["finding"],identifiers)
            if conflicting_groups(record["passages"],src["finding"]):
                errors.append(sid+":group_value_mismatch")
            audit[sid]["quantity_count"]=len(prompts)
            if any("answer_quote" not in row for row in prompts):
                warnings.append(sid+":additional_finding_values")
            in_finding=measured(src["finding"],identifiers)
            if any(not claims.number_supported(v, pct, in_finding)
                   for v, pct in set().union(*(measured(p,identifiers) for p in record["passages"]))) and all(
                    set(REF.findall(p))=={sid} for p in record["passages"]):
                errors.append(sid+":quantity_not_in_finding")
            if prompts:
                src["_quantity_prompts"]=prompts
                src["_passages"]=record["passages"]
            incomplete = {"operator_transcription","authors_not_checked","year_not_checked",
                          "arxiv_version_unpinned"}
            if strict and (metadata["status"]!="matched" or any(
                    message.split(":",1)[-1] in incomplete for message in metadata["warnings"])):
                errors.append(sid+":bibliography_unverified")
            if record["origin"]=="search":
                try:
                    trace=scholar.audit(run,record)
                    audit[sid]["search"]=trace
                    details=trace.get("details",[])
                    if trace.get("url_conflicts"):
                        errors.append(sid+":url_identifier_mismatch")
                    elif trace["status"]=="matched" and not trace.get("url_verified"):
                        warnings.append(sid+":url_unverified")
                    if any(d["method"]=="import" for d in details):
                        warnings.append(sid+":imported_search_unverified")
                    challenge=[d for d in details if d["purpose"]=="challenge"]
                    if challenge and not any(d["candidates"] for d in challenge):
                        warnings.append(sid+":challenge_no_candidates")
                    if trace["status"]=="missing":
                        (errors if strict else warnings).append(sid+":uncached_search")
                    elif not {"support","challenge"} <= set(trace["purposes"]):
                        (errors if strict else warnings).append(sid+":one_sided_search")
                except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
                    errors.append(sid+":invalid_search_evidence")
            else:
                warnings.append(sid+":no_balanced_search_recorded")
            approved[sid] = record["passages"]
        elif "file" in src and "url" not in src:
            name = src["file"]
            require(isinstance(name, str) and name in (sid+".json", sid+".txt"), "invalid_local_source_name")
            source = run/name
            data = source.read_bytes() if source.is_file() and not source.is_symlink() else None
            if data is None or digest(data) != src.get("sha256"):
                errors.append(f"{sid}:source_digest_mismatch")
                continue
            if source.suffix != ".json":
                errors.append(f"{sid}:unstructured_result")
                continue
            try:
                encoding = "utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
                raw = parse(data.decode(encoding))
                verified = sid in specs
                if verified:
                    try:
                        proof = replay.verify(replay_map.parent, specs.pop(sid), raw)
                    except replay.AnchorMismatch:
                        errors.append(sid+":ledger_anchor_mismatch")
                        continue
                    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError,
                            ArithmeticError, sqlite3.Error, RecursionError, RuntimeError):
                        errors.append(sid+":replay_mismatch")
                        continue
                    if proof.get("confirmations",0)>1 or proof.get("registrations",0)>1:
                        warnings.append(sid+":multiple_study_runs")
                    if proof.get("status")=="ledger_replayed":
                        # v2.2 (I-01 to I-03): say what the history rests on, and never call an
                        # unanchored history complete.
                        if proof.get("anchor")=="none":
                            warnings.append(sid+":preregistration_local_only")
                        if proof.get("anchor_missing"):
                            warnings.append(sid+":ledger_anchor_missing")
                        if proof.get("phase")=="confirm":
                            if proof.get("overlap_units"):
                                warnings.append(sid+":exploration_overlap")
                            elif not proof.get("overlap_known"):
                                warnings.append(sid+":exploration_overlap_possible")
                else:
                    proof={"status":"unverified"}
                provenance[sid]=proof
                inputs[sid+".replay"]=digest(pretty(proof).encode())
                fact = results.render(raw,replayed=verified)
                if proof.get("overlap_units"):
                    fact += (f" Prior exploration under another split saw {proof['overlap_units']}"
                             f" of {proof['confirm_units']} confirmation units.")
                elif proof.get("other_split_explorations"):
                    fact += " Prior exploration under another split may overlap this sample."
                warnings.extend(sid+":"+code for code in raw["warnings"])
                if "comparisons" in raw:
                    statistical_sources.append(sid)
                if not verified:
                    fact = "Unverified input. " + fact
                if ("matched_rows" in raw or raw.get("kind")=="cluster_study") and not populated(src.get("sampling_limits")):
                    errors.append(f"{sid}:missing_sampling_limits")
                if "finding" in src and src["finding"] != fact:
                    errors.append(f"{sid}:result_mismatch")
                src["finding"] = local[sid] = fact
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, ArithmeticError):
                errors.append(f"{sid}:invalid_result")
        else:
            errors.append(f"{sid}:expected_url_or_file")
    if specs:
        errors.append("unmatched_replay_source")
    if len(statistical_sources)>1:
        warnings.append("separate_statistical_families")
        seen=set()
        for sid in statistical_sources:
            fingerprint=provenance[sid].get("input_sha256")
            if fingerprint and fingerprint in seen:
                warnings.append(sid+":shared_observations")
            seen.add(fingerprint)
    return approved, local, audit, provenance


def cites_identifier(paragraph, identifiers):
    text = normalized(EXPORT_REF.sub("", paragraph))
    for kind, value in identifiers.items():
        # Match the whole identifier, including the version or DOI suffix.
        marker = r"(?<!\w)" + kind + r"\s*:\s*" + re.escape(value)
        if re.search(marker + r"(?=$|\s|[)\]】。、「」]|[.,;:](?:\s|$|\)))", text):
            return True
    return False


def issue_errors(key, body, entry, sources, approved, local, revisions=(), audit=None,hosts=(),
                 completion_ok=(), reduced=None, generated=()):
    problems = []
    if not populated(body) or not (re.search(r"[^\W\d_]", REF.sub("", body))
                                   or any(s in local for s in REF.findall(body))):
        problems.append("empty_or_unfinished_answer")
    if not all(populated(entry.get(field)) for field in FIELDS):
        problems.append("incomplete_evidence")
    if entry.get("decision") not in tuple(DECISIONS):
        problems.append("missing_decision")
    if entry.get("pending") != [] or entry.get("decision") == "investigate":
        problems.append("unresolved")
    ids = entry.get("sources")
    require(isinstance(ids, list) and all(isinstance(i, str) for i in ids), "invalid_source_list")
    if len(ids) != len(set(ids)) or set(ids) != set(REF.findall(body)) or not set(ids) <= sources.keys():
        problems.append("citation_mismatch")
    stripped = REF.sub("", body)
    has_local=any(s in local for s in ids)
    if re.search(r"[\[\]]", INTERVAL.sub("", stripped)):
        problems.append("unrecognized_citation")
    for paragraph in re.split(r"\n[ \t]*\n", body):
        if paragraph.strip() in generated:
            continue  # r5: a generated paragraph whose binding holds (builder.validate)
        refs = REF.findall(paragraph)
        plain=privacy.without_anonymous_links(paragraph,hosts)
        # Verified descriptive comparisons (I-16) are not interpretations; the rest still are.
        if has_local and not refs and CONCLUSION.search((reduced or {}).get(paragraph.strip(), plain)):
            problems.append("interpretation_requires_manual_review")
        if (completion_signal(paragraph) and not completion_exempt(paragraph, refs, revisions, approved)
                and paragraph.strip() not in completion_ok):
            problems.append("completion_requires_manual_review")
        if any(s in local for s in refs):
            if not REF.fullmatch(paragraph.strip()):
                problems.append("local_result_must_be_standalone")
        elif refs and any(paragraph.strip() not in approved.get(s, ()) for s in refs):
            problems.append("unverified_passage")
        elif not refs and (numbers(STRUCTURAL.sub("",plain)) or WORD_COUNT.search(plain)):
            problems.append("unsupported_quantitative_claim")
        # Numbers from a different paragraph or the DOI itself are not evidence.
        supported=set()
        for sid in sorted(set(refs)):
            source_ids=(audit or {}).get(sid,{}).get("identifiers",{})
            if sid in (audit or {}) and not cites_identifier(paragraph,source_ids):
                problems.append(sid+":public_identifier_missing")
            plain=without_public_ids(plain,source_ids)
            finding=sources.get(sid,{}).get("finding")
            if isinstance(finding,str):
                supported.update(measured(finding,source_ids))
        # Same quantity counts as support: 0.40 = 40%, 39.96% rounds half-even to 40.0%.
        if any(not claims.number_supported(v, pct, supported) for v, pct in measured(plain,{})):
            problems.append("unmatched_number")
    return [f"{key}:{p}" for p in dict.fromkeys(problems)]


def independent(run, fingerprint, ids, response_sha256, errors, warnings, audit):
    """v2.1 decision files (independent.json/.sig) are read-only history in v2.2.

    They never count as an independent confirmation. An explicit rejection that still refers
    to the current snapshot keeps blocking, because a rejection is never lifted by a format change.
    """
    if not (run/"independent.json").exists():
        return "absent"
    try:
        record = parse(read(run/"independent.json"))
    except (Invalid, ValueError, OSError):
        warnings.append("legacy_attestation_ignored")
        return "legacy"
    warnings.append("legacy_attestation_ignored")
    current = record.get("snapshot") == fingerprint and record.get("response_sha256") == response_sha256
    findings = record.get("issues")
    if current and isinstance(findings, dict) and any(
            isinstance(item, dict) and item.get("approved") is False for item in findings.values()):
        errors.append("independent_review_rejected")
    confirmations = record.get("source_reviews", {})
    if current and isinstance(confirmations, dict):
        for sid in (audit or {}):
            proof = confirmations.get(sid)
            if isinstance(proof, dict) and proof.get("checked") is False:
                errors.append(sid+":primary_source_rejected")
    return "legacy"


def name_candidates(draft, private, hosts=()):
    """Ambiguous registered-word matches in the submission candidate (offsets only)."""
    import ledger
    sections_at = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^## (" + ISSUE + r")\s*$", draft)]
    found = privacy.name_findings(draft, private)
    folded, _ = privacy.folded_map(draft)
    candidates, definite, counter = [], [], {}
    for item in found:
        issue = next((key for start, key in reversed(sections_at) if start <= item["start"]), "")
        if item["kind"] == "definite":
            definite.append(dict(issue=issue, start=item["start"], end=item["end"], reason=item["reason"]))
            continue
        context = privacy.folded_map(draft[max(0, item["start"]-32):item["end"]+32])[0]
        context_digest = ledger.digest(dict(context=context, reason=item["reason"],
                                            category=item["category"], issue=issue))
        n = counter[context_digest] = counter.get(context_digest, 0) + 1
        candidates.append(dict(kind="name_hold", id=ledger.candidate_id("N", [context_digest, n]),
                               digest=context_digest, issue=issue, start=item["start"],
                               end=item["end"], reason=item["reason"], category=item["category"]))
    return candidates, definite


PARAGRAPH = re.compile(r"\n[ \t]*\n")
PREFIX = {"quantity": "Q", "alias": "A", "request": "RQ", "completion": "C", "render": "RD",
          "direction": "D", "metadata": "MD", "comparison": "CP", "claim": "CL"}
DESCRIPTIVE = re.compile(r"^(?:higher|lower|greater|smaller|larger|more|fewer|less|高|多|大き|低|少な|小さ)$",
                         re.I)


def candidate_text(draft, local):
    """The exact submission text and a map from positions in response.md to positions in it."""
    pieces, marks, last = [], [], 0
    for m in EXPORT_REF.finditer(draft):
        pieces.append(draft[last:m.start()])
        text = local.get(m[1], "")
        pieces.append(text)
        marks.append((m.end(), len(text) - (m.end() - m.start())))
        last = m.end()
    pieces.append(draft[last:])

    def at(position):
        return position + sum(shift for end, shift in marks if end <= position)
    return "".join(pieces), at


def claim_id(prefix, *parts):
    return prefix + "-" + ledger.digest(list(parts))[:16]


def mapping_table(claim_table, source_draft, answers, candidate, to_candidate, tex, sources, audit):
    """What a v2.2 attestation binds besides the bytes: who each number and comparison is about.

    Spans are 0-based, end-exclusive code-point offsets into the submission candidate (LF only).
    """
    claims_out, cursor, completions = [], 0, {}
    for key, table in claim_table.items():
        start = source_draft.find("## " + key, cursor)
        body = source_draft.index(answers[key], start) if answers.get(key) else start
        cursor = body
        completions[key] = []
        for row in table["completions"]:
            row = dict(row)
            if "start" in row:
                row["reply_span"] = [to_candidate(body + row.pop("start")), to_candidate(body + row.pop("end"))]
            completions[key].append(row)
        for row in table["quantities"]:
            span = [to_candidate(body + row["start"]), to_candidate(body + row["end"])]
            value = candidate[span[0]:span[1]]
            claims_out.append(dict(claim_id=claim_id("Q", key, span, value), issue=key, kind="quantity",
                                   reply_span=span, value=value, entity_id=row["evidence_entity"] or "",
                                   answer_entity=row["entity"] or "", status=row["status"]))
        for n, row in enumerate(table["directions"]):
            claims_out.append(dict(claim_id=claim_id("D", key, n, row["subject"], row["object"], row["word"]),
                                   issue=key, kind="direction", subject=row["evidence_subject"] or "",
                                   object=row["evidence_object"] or "", word=row["word"],
                                   status=row["status"]))
    return {"claims": claims_out,
            "requests": {k: t["requests"] for k, t in claim_table.items()},
            "completions": completions,
            "screened": {k: t.get("screened", []) for k, t in claim_table.items()},
            "sentences": {k: t.get("sentences", []) for k, t in claim_table.items()},
            "aliases": {k: t["aliases"] for k, t in claim_table.items() if t["aliases"]},
            "evidence_entities": {k: t.get("evidence_entities", []) for k, t in claim_table.items()},
            "revisions": [{k: r[k] for k in ("issue", "status", "conditional")} for r in tex.get("render", [])],
            "sources": {sid: ledger.digest([sources[sid].get("finding", ""), sources[sid].get("locator", "")])
                        for sid in sorted(audit or {})}}


def blank_ids(text, refs, audit, hosts):
    """Blank publication identifiers and allowed anonymous links without changing the length."""
    spans = []
    if privacy.ANONYMOUS_HOST in hosts:
        spans += [m.span() for m in privacy._ANONYMOUS_LINK.finditer(text)]
    for sid in refs:
        for kind, value in (audit or {}).get(sid, {}).get("identifiers", {}).items():
            spans += [m.span() for m in re.finditer(r"(?<!\w)" + re.escape(kind) + r"\s*:\s*" +
                                                    re.escape(value) + r"(?!\w)", text, re.I)]
    chars = list(text)
    for start, end in spans:
        for i in range(start, end):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


JA_PLAN = re.compile(r"(?:予定|つもり|計画|方針)(?:です|である|だ|でございます)?[。．]?$"
                     r"|(?:いたします|します|する)[。．]?$")
JA_DONE = re.compile(r"(?:した|しました|いたしました|された|されました|済み|できた|できました|"
                     r"わかった|わかりました|判明|示された|得られた)")


# v2.2 final: a Japanese sentence that reports work or a result in the past tense
# ("評価したところ、同様の傾向が見られた", "評価した結果、同じ傾向だった") is a completion claim
# whatever its verb, when it names research work. Listing verbs alone missed these forms.
JA_PAST = re.compile(r"(?:した|しました|された|されました|行った|行いました|見られた|見られました|"
                     r"得られた|得られました|示された|示されました|だった|でした|であった|"
                     r"したところ|した結果|の結果[、，は]|"
                     # "…を掲載しています": the revision already holds it (or work under way); a
                     # person checks either.
                     r"(?:して|されて)(?:います|おります))")
JA_WORK = re.compile(r"実験|評価|検証|分析|解析|測定|データ|再現|比較|学習|集計|調査|傾向|結果|"
                     r"性能|精度|改善|効果|\b(?:ablations?|datasets?|experiments?|evaluations?|"
                     r"baselines?|benchmarks?|runs?|results?|gains?|trends?)\b", re.I)
JA_CHAR = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


# Classes of an answer clause that report nothing as done (r4): plans, questions, courtesy, a
# declined request, restated reviewer text, work said not to be done, a pointer into the paper,
# a definition, a statement attributed to cited work.
HARMLESS_CLASSES = frozenset({"greeting", "question", "plan", "not_done", "decline", "background",
                              "pointer", "definition", "prior_work"})


def completion_signal(paragraph):
    return completion_basis(paragraph) is not None


def completion_basis(paragraph, verified=()):
    """"rule" when a specific completion rule matches, "screen" when only the r1 fallback screen
    does (re-audit I-14: unknown wordings such as "The requested robustness check is complete."),
    None when the paragraph reports nothing as done.

    ``verified`` holds sentences whose comparison was already checked against the cited result
    (r2): "Group A showed a smaller rate than group B." is backed by that result, so the
    fallback screen does not ask for a run record for it as well."""
    if _completion_rule(paragraph):
        return "rule"
    for sentence in claims.sentences(REF.sub(" ", paragraph)):
        if claims.norm(sentence).strip() in verified:
            continue
        if claims.screen(sentence) == "completion":
            return "screen"
    return None


def _completion_rule(paragraph):
    """Completion, editing or new-result claims (I-14). Plans and conditionals are not claims.

    A Japanese sentence that ends as a plan and reports nothing as done is not a completion claim
    ("追加実験は次の版で実施する予定です。"). Every other sentence keeps the v2.1 patterns."""
    if manuscript.EDITORIAL.fullmatch(paragraph.strip()) or claims.result_claims(paragraph):
        return True
    for sentence in re.findall(r"[^。！？.!?]+[。！？.!?]?", paragraph):
        if COMPLETED.search(sentence) and not (JA_PLAN.search(sentence.strip())
                                               and not JA_DONE.search(sentence)):
            return True
        if JA_CHAR.search(sentence) and JA_PAST.search(sentence) and JA_WORK.search(sentence) and not (
                JA_PLAN.search(sentence.strip()) and not JA_DONE.search(sentence)):
            return True
    return False


def completion_exempt(paragraph, refs, revisions, approved):
    return paragraph.strip() in revisions or bool(refs and all(
        paragraph.strip() in approved.get(s, ()) for s in refs)
        and not re.search(r"\b(?:we|our|i)\b", paragraph, re.I))


def _add(code, errors, warnings):
    _, severity = verdict.classify(code, "error")
    target = errors if severity == verdict.FAIL else warnings
    if code not in target:
        target.append(code)


def _span_in(text, piece, start=0):
    """[start, end] of ``piece`` in ``text`` (code points), or None."""
    at = text.find(piece, start)
    if at < 0:
        at = text.find(piece)
    return [at, at + len(piece)] if at >= 0 else None


def _range(span):
    return f"{span[0]}–{span[1]} 文字目" if span else "位置不明"


# r3.1: what a person must write to clear a sentence that no rule classified.
NOT_A_CLAIM = ("method", "data_or_material", "scope_or_limitation", "logistics", "courtesy", "other_statement")
LOCATION = re.compile(r"\b(?:section|sec\.|table|figure|fig\.|appendix|line|lines|page|p\.|pp\.|equation|eq\.|"
                      r"supplement\w*|footnote)\s*[A-Za-z0-9]|\d+\s*(?:節|章|行|ページ)|(?:表|図|式|脚注)\s*\d+|付録\s*\S",
                      re.I)


def claim_check(fields, item, result_cue=False):
    """r3.1: a decision on an unclassified sentence names its kind. not_a_claim needs one of the
    listed categories; existing_content needs a place in the paper (Section 3, 表2, 付録A);
    supported needs a basis that is not just the sentence again. A sentence with a result cue
    ("robust", "改善") cannot be set aside as not_a_claim: it needs a basis or a place."""
    decision = item.get("decision")
    text = lambda name: fields.get(name).strip() if isinstance(fields.get(name), str) else ""
    if decision == "not_a_claim":
        return not result_cue and text("category") in NOT_A_CLAIM
    if decision == "existing_content":
        return bool(LOCATION.search(text("location")))
    if decision == "supported":
        return len(text("basis")) >= 8
    return True


def decision_basis(comment, answer, entry, sources, local, manuscript_files):
    """r3: what a person's decision on one issue rests on. Each decision is bound to it, so a
    change to the reviewer's comment, the answer, the issue's evidence entry, the records of the
    sources it cites, the local results, the manuscript or the rule version makes the earlier
    decisions on that issue lapse: they show as changed and wait for a person again (their fields
    are offered again as a pre-fill, the decision itself is not)."""
    ids = sorted(s for s in (entry.get("sources") or []) if isinstance(s, str)) if isinstance(entry, dict) else []
    return dict(rules=verdict.RULES_VERSION, comment=digest(comment.encode()), answer=digest(answer.encode()),
                evidence=digest(pretty(entry).encode()),
                sources={sid: digest(pretty(sources.get(sid)).encode()) for sid in ids},
                local={sid: digest(local[sid].encode()) for sid in ids if sid in local},
                manuscript=digest(pretty(manuscript_files).encode()))


def claim_checks(key, comment, answer, entry, rows, sources, local, audit, hosts, decisions,
                 candidates, errors, warnings, revisions=(), approved=None, screening="cues", bound_to=None,
                 records=None, generated=None):
    """Bind numbers, comparisons, requests and completion claims to evidence (v2.2 P1-A).

    Returns the per-issue table that the report and the v2.2 attestation record carry, plus the
    paragraphs whose completion claims a person has supported and the paragraphs (with verified
    descriptive comparisons removed) used for the interpretation check.
    """
    approved = approved or {}
    table = {"quantities": [], "directions": [], "requests": [], "completions": [], "aliases": {},
             "screened": [], "sentences": []}

    def decide(kind, payload, note, *, options=(), prefill=None, check=None, start=None, end=None):
        body = [kind, key, payload] + ([bound_to] if bound_to is not None else [])
        cand = dict(kind=kind, issue=key, id=ledger.candidate_id(PREFIX[kind], body),
                    digest=ledger.digest(body), note=note, reason=note, options=list(options),
                    prefill=prefill or {}, check=check, start=start, end=end)
        state, _ = ledger.resolve(cand, decisions)
        cand["state"] = state
        if not any(c["id"] == cand["id"] for c in candidates):
            candidates.append(cand)
        decide.last = cand
        return state, (decisions.get(cand["id"]) or {})

    def add(code):
        _add(f"{key}:{code}", errors, warnings)

    def read_comparison(sentence, evidence, values, offset, paragraph):
        """r1: a person writes down what the comparison says; the tool checks it against the values.

        Returns (status, fields): consistent, reversed, not_a_comparison or unresolved."""
        state, item = decide("comparison", [sentence, evidence],
                             "「" + sentence[:40] + "」が比べている対象と向きを記入してください"
                             "（subject と object は根拠の対象から選び、relation は higher・lower・equal）",
                             options=sorted(values), start=offset, end=offset + len(paragraph))
        if state == "rejected":
            return "reversed", None
        if state != "cleared":
            return "unresolved", None
        if item["decision"] != "read":
            return "not_a_comparison", None
        fields = {k: item["fields"][k].strip() for k in ("subject", "relation", "object")}
        a, b = values[fields["subject"]], values[fields["object"]]
        ok = {"higher": a > b, "lower": a < b, "equal": a == b}[fields["relation"]]
        return ("consistent" if ok else "reversed"), fields

    ids = [s for s in entry.get("sources", []) if isinstance(s, str)]
    local_text = "\n".join(local[s] for s in ids if s in local)

    def finding_of(sid):
        finding = sources.get(sid, {}).get("finding") if isinstance(sources.get(sid), dict) else None
        if not isinstance(finding, str):
            return None
        return without_public_ids(finding, (audit or {}).get(sid, {}).get("identifiers", {}))

    public = "\n".join(f for f in (finding_of(s) for s in ids if s not in local) if f)
    options = sorted({f["entity"] for f in claims.facts(local_text + "\n" + public) if f["entity"]})
    table["evidence_entities"] = options
    generated = generated or {}
    paragraphs = [p for p in PARAGRAPH.split(answer) if p.strip() and p.strip() not in generated]
    table["generated"] = sorted(generated.values())

    def evidence_for(paragraph):
        refs = REF.findall(paragraph)
        pub = [s for s in refs if s not in local and finding_of(s)]
        if pub:
            return "\n".join(finding_of(s) for s in pub)
        return local_text or None

    # Aliases: a name the evidence does not use is mapped only by a person, never guessed.
    aliases, rejected = {}, set()
    wanted = set()
    for paragraph in paragraphs:
        evidence = evidence_for(paragraph)
        if not evidence or (REF.fullmatch(paragraph.strip()) and REF.findall(paragraph)[0] in local):
            continue
        names = claims.shared_names(claims.norm(paragraph), claims.norm(evidence))
        for row in claims.compare(paragraph, evidence):
            if row["entity"] and row["status"] == "alias_unconfirmed":
                wanted.add(row["entity"])
        values = claims.evidence_values(evidence)
        for c in claims.comparisons(paragraph, names):
            for who in (c["subject"], c["object"]):
                if who and values and claims.resolve_entity(who, set(values)) is None:
                    wanted.add(who)
    for who in sorted(wanted):
        if not options:
            continue
        state, item = decide("alias", [who, options], "回答中の名前「" + who.split(":", 1)[-1] +
                             "」が根拠のどの対象を指すか確認してください", options=options,
                             check=lambda f, i: f.get("evidence_entity") in options)
        if state == "cleared":
            aliases[who] = item["fields"]["evidence_entity"]
        elif state == "rejected":
            rejected.add(who)
    table["aliases"] = dict(sorted(aliases.items()))
    if rejected:
        add("alias_rejected")

    reduced = {}
    completion_ok = set()
    cursor = 0
    for paragraph in paragraphs:
        offset = answer.index(paragraph, cursor)
        cursor = offset + len(paragraph)
        refs = REF.findall(paragraph)
        stripped = paragraph.strip()
        if refs and all(s in local for s in refs) and REF.fullmatch(stripped):
            continue
        plain = blank_ids(paragraph, refs, audit, hosts)  # same length: offsets stay valid
        evidence = evidence_for(paragraph)
        # Numbers (I-10).
        numbers_here = bool(measured(STRUCTURAL.sub(" ", plain), {}))
        if evidence and numbers_here:
            for row in claims.compare(plain, evidence, aliases):
                row = dict(row, start=offset + row["start"], end=offset + row["end"])
                status = row["status"]
                if status == "unbound":
                    def check(fields, item, evidence=evidence, value=row["value"]):
                        quote = fields.get("evidence", "")
                        return isinstance(quote, str) and quote.strip() in evidence and any(
                            claims.equivalent(a, b) for a in claims.facts(value)
                            for b in claims.facts(quote))
                    state, _ = decide("quantity", [row["value"], stripped, evidence],
                                      "数値「" + row["value"] + "」の対象と根拠を確認してください",
                                      check=check, start=row["start"], end=row["end"])
                    status = {"cleared": "confirmed", "rejected": "rejected"}.get(state, status)
                if row["entity"] in rejected:
                    status = "alias_rejected"
                row["status"] = status
                table["quantities"].append(row)
                code = {"target_mismatch": "quantity_target_mismatch", "count_mismatch":
                        "quantity_count_mismatch", "unit_mismatch": "quantity_unit_mismatch",
                        "mismatch": "quantity_mismatch", "alias_unconfirmed": "quantity_alias_unconfirmed",
                        "unbound": "quantity_unconfirmed", "rejected": "quantity_rejected"}.get(status)
                if code:
                    add(code)
        elif numbers_here or WORD_COUNT.search(plain):
            add("quantity_unconfirmed")
        if WORD_COUNT.search(plain):
            add("quantity_unconfirmed")
        # Direction of comparisons (I-16), across paragraphs of the same issue.
        keep = plain
        values = claims.evidence_values(evidence) if evidence else {}
        covered, verified = [], set()
        if values:
            names = claims.shared_names(claims.norm(plain), claims.norm(evidence))
            for c in claims.direction(plain, values, aliases, names):
                sentence = claims.norm(plain)[c["start"]:c["end"]].strip()
                status = c["status"]
                if status == "unresolved" and not c["ranked"] and c["evidence_subject"] and c["evidence_object"]:
                    def check(fields, item, evidence=evidence):
                        quote = fields.get("evidence_quote", "")
                        return isinstance(quote, str) and bool(quote.strip()) and quote.strip() in evidence
                    state, _ = decide("direction", [sentence, evidence],
                                      "「" + sentence[:40] + "」の向き（良い・悪い）を指標の向きと照合してください",
                                      check=check, start=offset, end=offset + len(paragraph))
                    status = {"cleared": "confirmed", "rejected": "reversed"}.get(state, status)
                elif status == "unresolved" and (not c["subject"] or not c["object"]):
                    # r1: the parser found a comparison but not both sides; a person reads it.
                    status, _ = read_comparison(sentence, evidence, values, offset, paragraph)
                if c["subject"] in rejected or c["object"] in rejected:
                    status = "alias_rejected"
                covered.append((c["start"], c["end"]))
                if status in ("consistent", "confirmed"):
                    verified.add(sentence)
                table["directions"].append(dict(subject=c["subject"], object=c["object"],
                                                evidence_subject=c["evidence_subject"],
                                                evidence_object=c["evidence_object"],
                                                word=c["word"], status=status, basis="rule"))
                if status == "reversed":
                    add("direction_reversed")
                elif status == "unresolved":
                    add("direction_unresolved")
                elif status == "consistent" and DESCRIPTIVE.match(c["word"]):
                    keep = keep.replace(sentence, " ")
            # r1 (re-audit I-16): a sentence that names an evidence entity and carries a comparison
            # cue, but that no comparison rule parsed ("B's rate was below A's." before r1), is read
            # by a person and the reading is checked against the evidence values.
            normed = claims.norm(plain)
            for m in re.finditer(r"[^.!?。！？\n]+[.!?。！？]?", normed):
                if any(a < m.end() and m.start() < b for a, b in covered):
                    continue
                sentence = m[0].strip()
                if not claims.screen_comparison(sentence, values, names):
                    continue
                status, fields = read_comparison(sentence, evidence, values, offset, paragraph)
                if status == "consistent":
                    verified.add(sentence)
                table["directions"].append(dict(subject=None, object=None,
                                                evidence_subject=(fields or {}).get("subject"),
                                                evidence_object=(fields or {}).get("object"),
                                                word=(fields or {}).get("relation", ""), status=status,
                                                basis="screen"))
                if status == "reversed":
                    add("direction_reversed")
                elif status == "unresolved":
                    add("direction_unresolved")
        reduced[stripped] = keep
        # Completion and new-result claims (I-14).
        basis = completion_basis(paragraph, verified)
        exempt = completion_exempt(paragraph, refs, revisions, approved)
        if basis is None and verified and completion_basis(paragraph) is not None:
            completion_ok.add(stripped)  # r2: only verified comparisons looked like outcomes
        if basis and not exempt:
            state, item = decide("completion", [stripped],
                                 ("完了・実行・結果の記述「" if basis == "rule" else
                                  "完了や結果の報告に見えるが規則で分類できない記述「") + stripped[:40] +
                                 "」の根拠（実行ID・入力・出力・版、"
                                 "または代替資料と確認範囲）を記録してください",
                                 start=offset, end=offset + len(paragraph))
            fields = item.get("fields") or {}
            kind = None
            # r4 (fix 2): what the sentence claims is read from its wording. The stage a person
            # writes cannot lift the need for a run; an unclear sentence counts as work.
            needs_run = execution_record.requires_run(
                claims.answer_sentences(REF.sub(" ", paragraph)),
                lambda clause, role: (lambda name: name if name in HARMLESS_CLASSES else None)(
                    claims.sentence_class(clause, role)[0]))
            if state == "cleared":
                # r4: a cleared decision must still match a registered run (execution and result
                # stages) and the run's files must be unchanged. Otherwise it no longer applies.
                problem = execution_record.decision_problem(fields, records, needs_run)
                if problem:
                    state = decide.last["state"] = "invalid"
                    decide.last["problem"] = problem
                    add(problem)
                else:
                    kind = execution_record.evidence_kind(fields, records)
                    if kind in ("manual", "declared") and (
                            needs_run or fields.get("stage") in execution_record.EXECUTION_STAGES):
                        add("completion_manual_basis")
            table["completions"].append(dict(
                paragraph=offset, state=state, basis=basis,
                stage=fields.get("stage", "") if state == "cleared" else "",
                start=offset, end=offset + len(paragraph), completion_id=decide.last["id"],
                needs_run=bool(needs_run or fields.get("stage") in execution_record.EXECUTION_STAGES),
                evidence=kind or "none",
                record_id=str(fields.get("run_id", "")).strip() if kind == "registered" else "",
                record_sha256=(records or {}).get(str(fields.get("run_id", "")).strip(), {}).get(
                    "record_sha256", "") if kind == "registered" else ""))
            if state == "cleared":
                completion_ok.add(stripped)
            elif state == "rejected":
                add("completion_rejected")
        # r2 (re-audit I-14): every answer sentence gets a class and a reason in the signed mapping,
        # so a sentence that no rule checked is listed as unclassified instead of passing silently.
        sentence_cursor = 0
        unclassified, held_records = set(), {}
        for sentence, role in claims.answer_sentences(paragraph):
            cls, why = claims.sentence_class(sentence, role)
            if cls == "unclassified" and _completion_rule(sentence):
                cls, why = "needs_evidence", "completion_rule"
            if cls == "unclassified" and any(
                    claims.norm(sentence).strip() in claims.norm(plain)[a:b] for a, b in covered):
                cls, why = "needs_evidence", "comparison"
            # r3.1: total classification, held below. A completion record or an approved revision
            # covers the completion claim of its paragraph, not the paragraph's other sentences.
            if cls == "unclassified" and exempt:
                # The whole paragraph is a passage checked against a verified source record, or a
                # revision report matched to an approved manuscript change.
                cls, why = "cited_or_revised", "approved_source_passage_or_revision"
            # r4: a greeting, a restatement or a declined request whose frame does not hold is
            # held like any other unclassified sentence (claims.frame_holds).
            if cls == "unclassified" and (role == "answer" or why == "frame_carries_a_claim") \
                    and screening == "all":
                unclassified.add(sentence.strip())
            at = paragraph.find(sentence.strip(), sentence_cursor)
            if at >= 0:
                sentence_cursor = at + len(sentence.strip())
            record = dict(start=offset + at if at >= 0 else None,
                          end=offset + at + len(sentence.strip()) if at >= 0 else None,
                          cls=cls, reason=why)
            if cls == "needs_evidence" and basis and not exempt:
                record["state"] = table["completions"][-1]["state"]
            elif exempt and cls == "needs_evidence":
                record["state"] = "exempt"
            table["sentences"].append(record)
            if sentence.strip() in unclassified:
                held_records.setdefault(sentence.strip(), []).append(record)
        if unclassified or (not exempt and not basis):
            # r1 (re-audit condition 1): other result claims that no rule classified go to a person.
            for sentence, role in claims.answer_sentences(paragraph):
                if role != "answer" and sentence.strip() not in unclassified:
                    continue
                kind = claims.screen(sentence) if not exempt and not basis else None
                if kind is None and sentence.strip() in unclassified:
                    kind = "claim"  # r3.1: "not a claim" comes only from a rule that names the class
                if kind != "claim":
                    continue
                cue = claims.screen(sentence) == "claim"
                at = paragraph.find(sentence.strip())
                where = offset + max(at, 0)
                state, item = decide("claim", [sentence.strip(), stripped],
                                     "規則で分類できない文（" + key + " の回答 " +
                                     _range([where, where + len(sentence.strip())]) + "）を確認してください"
                                     "（根拠があれば supported と basis、論文に既にある記述なら existing_content と"
                                     " location、主張でなければ not_a_claim と category。どれも理由が必要）",
                                     options=sorted(ledger.ALLOWED["claim"]),
                                     check=lambda f, i, cue=cue: claim_check(f, i, result_cue=cue),
                                     start=offset + max(at, 0),
                                     end=offset + (at + len(sentence.strip()) if at >= 0 else len(paragraph)))
                table["screened"].append(dict(paragraph=offset, state=state,
                                              decision=item.get("decision", "") if state == "cleared" else ""))
                for record in held_records.get(sentence.strip(), ()):
                    record["state"] = state
                if state == "rejected":
                    add("claim_rejected")
                elif state != "cleared":
                    add("claim_unclassified")

    # Requests (I-13): many-to-many between request units and answer sentences.
    if rows:
        units = [(r["text"], claims.classify_sentence(r["text"])) for r in rows]
        units = [(t, "request" if k in ("request", "concern", "statement") else k) for t, k in units]
        quotes = {i: answer[r["answer_span"][0]:r["answer_span"][1]] for i, r in enumerate(rows)
                  if r["answer_span"]}
        declared = {i: r["status"] for i, r in enumerate(rows) if r["status"] != "answered"}
    else:
        units, quotes, declared = request_units(comment), {}, {}
    # A generated local result is part of the answer the reviewer reads.
    shown = EXPORT_REF.sub(lambda m: " " + local[m[1]] if m[1] in local else m[0], answer)
    for row in claims.cover(units, shown, quotes, declared):
        status = row["status"]
        if status in ("unresolved", "courtesy_only", "decline_without_reason"):
            def check(fields, item):
                quote = fields.get("answer_quote", "")
                if not isinstance(quote, str) or not quote.strip() or answer.count(quote.strip()) != 1:
                    return False
                return not set(claims.role_of(quote.strip(), answer)) <= {"courtesy", "background"}
            # r2 (re-audit I-13): the note gives where the request is in the reviewer's comment and,
            # when the tool split it into listed objects, where the unanswered ones are, so a person
            # checks the split as well as the answer. Offsets only: reports never copy review text.
            unit_text = units[row["item"]][0]
            span = _span_in(comment, unit_text)
            note = "要求" + str(row["item"] + 1) + "（" + key + " の査読文 " + _range(span) + \
                "）に対応する回答文を指定してください"
            if row.get("missing") and row["missing"] != [unit_text]:
                note += "（回答が見つからない対象：" + "、".join(
                    _range(_span_in(comment, m, span[0] if span else 0)) for m in row["missing"]) + "）"
            elif row.get("why") == "reason_missing":
                note += "（理由を求める要求に、理由を述べる回答文が見つかりません）"
            state, item = decide("request", [unit_text, answer], note, check=check)
            if state == "cleared":
                status = item["decision"]
            elif state == "rejected":
                status = "rejected"
        entry_row = dict(item=row["item"] + 1, kind=row["kind"], status=status)
        # r2: the per-request record keeps where the request is, why the tool could not match it
        # and where the listed objects it could not find are, so one request's result is never
        # hidden behind another's. Offsets into the comment only, never the review text.
        span = _span_in(comment, units[row["item"]][0])
        if span:
            entry_row["request_span"] = span
        if row.get("why"):
            entry_row["why"] = row["why"]
        if row.get("missing") and row["missing"] != [units[row["item"]][0]]:
            entry_row["missing_spans"] = [_span_in(comment, m, span[0] if span else 0) for m in row["missing"]]
        if len(row.get("facets") or ()) > 1:
            entry_row["objects"] = len(row["facets"])
        table["requests"].append(entry_row)
        code = {"unresolved": "request_unresolved", "courtesy_only": "request_courtesy_only",
                "decline_without_reason": "request_reason_missing", "rejected": "request_rejected"}.get(status)
        if code:
            add(code)
    return table, completion_ok, reduced


def check(run, mandatory=False, *, ignore_record=False, reviewer_key=None, strict=True,
          draft_only=False, replay_map=None, use_attestation=True):
    """Recompute every judgement axis. Verdict fields in the input files are never trusted.

    strict and draft_only are accepted for compatibility; the verdict always uses the full rules.
    """
    import ledger
    require(not ignore_record or (not mandatory and reviewer_key is None),"incompatible_review_flags")
    strict = True
    inputs = {n: read(run/n) for n in ("reviews.md", "response.md", "evidence.json")}
    for name in ("manuscript.txt", "private.txt", "queries.txt", "policy.json", ledger.FILE,
                 execution_record.FILE) + tuple("builder/" + f for f in builder.FILES):
        if (run/name).exists():
            inputs[name] = digest(read(run/name).encode())
    try:
        records = execution_record.assess(run)
    except execution_record.RecordError as exc:
        raise Invalid(str(exc)) from None
    reviews = sections(inputs["reviews.md"])
    require(all(reviews.values()), "empty_comment")
    draft = inputs["response.md"]
    answers = sections(draft)
    evidence = parse(inputs["evidence.json"])
    require("_revision_diff" not in evidence, "reserved_revision_diff")
    issues, sources = evidence.get("issues"), evidence.get("sources")
    require(isinstance(issues, dict) and all(isinstance(i, dict) for i in issues.values()), "invalid_issues")
    policy_info=parse(read(run/"policy.json")) if (run/"policy.json").exists() else {}
    hosts=privacy.anonymous_hosts(policy_info)
    private=private_terms(run)
    try:
        decisions = ledger.load(run)
    except ledger.LedgerError as exc:
        raise Invalid(str(exc)) from None
    errors = [f for f in risks(draft, private,anonymous_hosts=hosts)
              if f not in ("private_term", "possible_private_term")]
    warnings = []
    if draft_only:
        warnings.append("draft_flag_ignored")
    spans = {}
    if (run/"raw_reviews.txt").exists():
        raw = read(run/"raw_reviews.txt")
        inputs["raw_reviews.txt"] = digest(raw.encode())
        try:
            spans = coverage(raw,reviews)
        except Invalid as exc:
            errors.append(str(exc))
    else:
        warnings.append("raw_review_not_supplied")
    tex, fingerprints, diff = manuscript.inspect(run,answers)
    inputs.update(fingerprints)
    errors.extend(tex["errors"])
    warnings.extend(tex["warnings"])
    if "tex:external_file_not_read" in tex["warnings"]:
        warnings.append("tex:incomplete_manuscript")
    mode, policy_errors = policy(run)
    errors.extend(policy_errors)
    if mode == "unrecorded":
        warnings.append("policy_unrecorded")
    screening = claim_screening(run, errors)
    if screening == "cues":
        # r3.1: "cues" screens only sentences with a cue word; it is kept for comparison runs and
        # never reaches submission_ready, because unclassified sentences would pass unread.
        warnings.append("claim_screening_partial")
    claim_candidates=[]
    approved, local, audit, provenance = inspect_sources(run, sources, errors, warnings, inputs,
                                                         strict, replay_map, decisions, claim_candidates)
    mappings={}
    unmapped=[]
    claim_table={}
    # r5: generated paragraphs whose binding holds now are not screened again as free text.
    try:
        generated, generated_codes, generated_records = builder.validate(run, reviews, answers, evidence)
    except builder.Refusal as exc:
        raise Invalid(str(exc)) from None
    for code in generated_codes:
        _add(code, errors, warnings)
    for key in reviews:
        if key not in answers:
            errors.append(f"{key}:missing_answer")
        if key not in issues:
            errors.append(f"{key}:missing_evidence")
        if key in answers and key in issues:
            rows=[]
            try:
                rows=request_status(reviews[key],answers[key],issues[key])
                if rows:
                    mappings[key]=[{k: r[k] for k in ("request","answer_span","status")} for r in rows]
                    spans_found=[r["answer_span"] for r in rows if r["answer_span"]]
                    if len(spans_found)!=len(rows):
                        unmapped.append(key)
                    if len(spans_found)!=len(set(map(tuple,spans_found))):
                        warnings.append(key+":shared_answer_span")
            except Invalid as exc:
                errors.append(key+":"+str(exc))
                rows=[]
            table, completion_ok, reduced = claim_checks(
                key, reviews[key], answers[key], issues[key], rows, sources or {}, local, audit, hosts,
                decisions, claim_candidates, errors, warnings,
                tex["approved_revisions"].get(key, ()), approved, screening=screening,
                bound_to=decision_basis(reviews[key], answers[key], issues[key], sources or {}, local,
                                     fingerprints),
                records=records, generated=generated.get(key, {}))
            claim_table[key] = table
            if any(STRUCTURAL.search(p) and not REF.search(p)
                   for p in re.split(r"\n[ \t]*\n",answers[key])):
                warnings.append(key+":structural_reference_unverified")
            for code in issue_errors(key, answers[key], issues[key], sources, approved, local,
                                     tex["approved_revisions"].get(key, ()), audit,hosts,
                                     completion_ok, reduced, generated=generated.get(key, {})):
                axis, severity = verdict.classify(code, "error")
                (errors if severity == verdict.FAIL else warnings).append(code)
    # Display of manuscript revisions (I-15): a source diff is not proof that a reader sees it.
    for item in tex.get("render", []):
        if item["status"] != "unverified" or item["issue"] not in reviews:
            continue
        note = ("改訂「" + item["after"][:40] + "」が提出版で表示されることを確認してください" +
                ("（条件分岐またはマクロの中にあります）" if item["conditional"] else ""))
        cand = dict(kind="render", issue=item["issue"], note=note, reason=note, options=[], prefill={},
                    check=None, start=None, end=None)
        body = ["render", item["issue"], item["answer"], item["after"], inputs.get("revised.tex", ""),
                tex.get("fingerprints", {})]
        cand.update(id=ledger.candidate_id("RD", body), digest=ledger.digest(body))
        cand["location"] = text_location(run, "revised.tex", item["after"])
        state, _ = ledger.resolve(cand, decisions)
        cand["state"] = state
        claim_candidates.append(cand)
        item["status"] = {"cleared": "confirmed_by_person", "rejected": "not_visible"}.get(state, "unverified")
        code = {"rejected": ":revision_not_rendered", "cleared": None}.get(state, ":revision_render_unverified")
        if code:
            _add(item["issue"] + code, errors, warnings)
    if (issues.keys() | answers.keys()) - reviews.keys():
        errors.append("unexpected_id")
    if list(answers) != list(reviews):
        errors.append("answer_sequence_mismatch")
    if (run/"queries.txt").exists() and read(run/"queries.txt").strip():
        errors.extend(queries(run, preflight=False)["errors"])
    source_draft = draft
    draft, to_candidate = candidate_text(source_draft, local)
    mapping = mapping_table(claim_table, source_draft, answers, draft, to_candidate, tex, sources or {},
                            audit)
    # r5: what each generated sentence rests on; bound by the v2.2 attestation through mapping_sha256.
    mapping["generated"] = [{k: r[k] for k in ("claim_id", "issue", "template", "text_sha256", "evidence_sha256s",
                                               "numbers", "comparison", "scope")} for r in generated_records]
    errors.extend(flag for flag in risks(draft,private,anonymous_hosts=hosts)
                  if flag not in errors and flag not in ("private_term", "possible_private_term"))
    holds, definite = name_candidates(draft, private, hosts)
    if definite:
        errors.append("private_term")
    hold_states = []
    for candidate in holds:
        state, _ = ledger.resolve(candidate, decisions)
        hold_states.append(dict(id=candidate["id"], issue=candidate["issue"], start=candidate["start"],
                                end=candidate["end"], reason=candidate["reason"], state=state))
        if state == "rejected":
            errors.append(candidate["id"]+":name_hold_rejected")
        elif state != "cleared":
            warnings.append(candidate["id"]+":name_hold")
    counts,counting=measure_output(draft,policy_info)
    for unit, count in counts.items():
        require("max_" + unit in evidence, "missing_key:max_" + unit)
        limit = evidence["max_" + unit]
        require(positive_limit(limit), "invalid_limit")
        if limit is not None and count > limit:
            errors.append("over_max_" + unit)
    snapshot = digest(pretty(inputs).encode())
    response_hash = digest(draft.encode())
    if diff:
        evidence["_revision_diff"] = diff
    pinned=policy_info.get("reviewer_key_sha256")
    author=policy_info.get("author_key_sha256")
    for name,pin in (("reviewer_key_sha256",pinned),("author_key_sha256",author)):
        if name in policy_info:
            require(isinstance(pin,str) and re.fullmatch("[a-f0-9]{64}",pin),"invalid_key_pin")
    if pinned and pinned==author:
        errors.append("reviewer_key_is_author")
    required_by_policy = policy_info.get("independent_required", False)
    require(type(required_by_policy) is bool, "invalid_independent_required")
    # r4: a completion claim backed only by a person's own written basis (no registered run)
    # needs an independent check; it cannot reach submission_ready on self-confirmation.
    manual_basis = any(c.endswith(":completion_manual_basis") for c in warnings)
    mandatory_independence = bool(mandatory or required_by_policy or reviewer_key is not None or audit
                                  or manual_basis)
    status = ("ignored" if ignore_record else
              independent(run, snapshot, reviews.keys(), response_hash, errors, warnings, audit))
    if mandatory_independence and not ignore_record:
        if not pinned:
            warnings.append("reviewer_key_pin_required")
        # v2.2 attestation (P1-A) has not been verified here: never a pass.
        warnings.append("independent_signature_required")
    pending_sources=[sid for sid,item in audit.items() if item["primary_source"]!="signed_review"]
    for sid in pending_sources:
        warnings.append(sid+":primary_source_review_required")
    pending_results=[sid for sid,p in provenance.items() if p["status"]=="unverified"]
    for sid in pending_results:
        warnings.append(sid+":replay_required")
    legacy = sorted(p.name for p in run.iterdir() if p.is_dir() and re.fullmatch(r"(?:checked|draft)-.+", p.name))
    if legacy:
        warnings.append("legacy_exports_present")
    na = {}
    if not any(local) and not any(measured(STRUCTURAL.sub(" ", a), {}) for a in answers.values()):
        na["numbers"] = "no_quantities_in_answer"
    if not sources:
        na.setdefault("provenance", "no_cited_sources")
    # v2.2 attestation (I-11): binds the reasons still open outside the independence axis.
    reasons = sorted({c for c in errors + warnings
                      if verdict.classify(c, "error")[1] in (verdict.FAIL, verdict.REVIEW)
                      and verdict.classify(c, "error")[0] != "independence"})
    attested = "absent"
    if use_attestation and not ignore_record:
        import attestation
        attested, codes, cleared = attestation.evaluate22(
            run, reviewer_key, policy_info,
            {"snapshot": snapshot, "response_sha256": response_hash, "mapping": mapping,
             "mapping_sha256": ledger.digest(mapping), "attestation_reasons": reasons,
             "bibliography": audit})
        for code in codes:
            _add(code, errors, warnings)
        if attested == "attested":
            warnings = [w for w in warnings if w not in cleared]
    errors = list(dict.fromkeys(errors))
    warnings = list(dict.fromkeys(warnings))
    result, axes = verdict.judge(errors, warnings, mandatory_independence=mandatory_independence,
                                 not_applicable=na)
    kind = "independent" if attested == "attested" else ("legacy" if status == "legacy" else "self")
    blocking = [c for a in verdict.AXES for c in axes[a]["fail"] + axes[a]["review_required"]]
    tally = {"registered": 0, "manual": 0}
    for rows in mapping["completions"].values():
        for row in rows:
            if row.get("state") == "cleared" and row.get("needs_run"):
                tally["registered" if row.get("evidence") == "registered" else "manual"] += 1
    report = {"verdict": result, "axes": axes, "display": verdict.display(result, axes, kind, attested),
              "assurance": verdict.assurance(kind, tally, attested),
              "errors": blocking, "fail": [c for a in verdict.AXES for c in axes[a]["fail"]],
              "review_required": [c for a in verdict.AXES for c in axes[a]["review_required"]],
              "warnings": warnings, "unresolved": {a: len(axes[a]["fail"]) + len(axes[a]["review_required"])
                                                   for a in verdict.AXES},
              "counts": counts, "counting":counting,"issues": len(reviews), "policy": mode,
              "coverage":spans,"manuscript":tex["counts"],
              "bibliography":audit,"strict":True,"rules_version": verdict.RULES_VERSION,
              "independence_required": mandatory_independence, "independence_kind": kind,
              "pending_sources":pending_sources,
              "local_results":provenance,"pending_results":pending_results,
              "request_map":mappings, "name_holds": hold_states, "claims": claim_table,
              "mapping": mapping, "mapping_sha256": ledger.digest(mapping),
              "attestation_reasons": reasons, "attestation": attested,
              "claim_holds": [{k: c[k] for k in ("id", "kind", "issue", "state", "note")}
                              for c in claim_candidates],
              "name_definite": [dict(issue=d["issue"], start=d["start"], end=d["end"], reason=d["reason"])
                                for d in definite],
              "stale_decisions": ledger.stale(decisions, holds + claim_candidates) if decisions else [],
              "revision_ids":list(tex["approved_revisions"]),
              "revision_display":[{k: r[k] for k in ("issue","status","conditional")}
                                  for r in tex.get("render", [])],
              "scope": "local consistency only; authorship, source authenticity and scientific validity not certified",
              "limits": {k: evidence[k] for k in ("max_words", "max_chars")},
              "snapshot": snapshot, "independent": status,
              "response_sha256": response_hash}
    evidence["_name_candidates"] = holds
    evidence["_claim_candidates"] = claim_candidates
    evidence["_local_texts"] = local
    return report, draft, evidence


def source_notes(item):
    notes=[]
    meta=item["metadata"]
    if meta["provider"]=="arxiv_manual":
        notes.append("手動転記した書誌との一致")
    elif meta["status"]=="matched":
        notes.append("保存した書誌との一致。発行元への自動照会なし")
    else:
        notes.append("保存書誌との照合なし")
    if item["primary_source"]=="signed_review":
        notes.append("原典と引用内容を照合した旨の署名付き判定あり")
    else:
        notes.append("原典と引用内容の照合は未検証")
    if item.get("quantity_count"):
        notes.append(f"数値ごとの対象・単位・原典位置の確認項目　{item['quantity_count']} 件")
    trace=item.get("search",{})
    if item["origin"]=="direct":
        manual = item.get("manual") or {}
        notes.append("手入力の出典（Context.dev Scholar 経由ではありません）。支持・反証の検索記録なし")
        notes.append("取得経路 " + MANUAL_ROUTES.get(manual.get("route"), "記録なし") +
                     "　取得日 " + (manual.get("obtained_on") or "記録なし") +
                     "　検証履歴 " + str(manual.get("verifications", 0)) + " 件" +
                     ("（最新 " + manual["latest_check"] + "）" if manual.get("latest_check") else ""))
    elif trace.get("status")!="matched":
        notes.append("検索記録との照合なし")
    for row in trace.get("details",[]):
        role={"support":"支持","challenge":"反証","within":"論文内"}[row["purpose"]]
        method="手動取込" if row["method"]=="import" else "Context.dev API取得記録"
        found="対象ID一致" if row["matched"] else "対象ID一致なし"
        credits=row["credits_used"]
        cost="消費量不明" if credits is None else f"記録上の消費 {credits} クレジット"
        notes.append(f"{role}　{method}　候補 {row['candidates']} 件　{found}　{cost}")
    return notes


def replay_note(proof):
    if proof["status"]=="ledger_replayed":
        return (f"原データと台帳を照合。実行番号 {proof['execution']}。指定した台帳 "
                f"{proof['ledgers_checked']} 件内で同じ入力の登録 {proof['registrations']} 回、"
                f"確認 {proof['confirmations']} 回、探索 {proof['explorations']} 回。"
                f"うち別分割の探索 {proof['other_split_explorations']} 回。"
                + {"none": "台帳の外の記録がなく、ローカル整合のみ。指定外の試行は不明。",
                   "registry": "作業領域外の登録簿と一致。登録簿を使わずに行った試行は不明。",
                   "receipt": "登録時の受領ハッシュと一致（時刻は保証しない）。指定外の試行は不明。",
                   "registry+receipt": "登録簿と登録時の受領ハッシュの両方と一致（時刻は保証しない）。"}
                .get(proof.get("anchor", "none"), "")
                + (f"確認標本 {proof['confirm_units']} 単位のうち別分割の探索と重なる可能性 "
                   f"{proof['overlap_units']} 単位。" if proof.get("confirm_units") is not None else ""))
    if proof["status"]=="observations_replayed":
        return "観測行から再集計し検定を再計算。独立性と標本設計は別途確認。"
    if proof["status"]=="corpus_replayed":
        return "指定した会話データを再集計し保存結果と照合。"
    return "原データとの照合なし。検証用標本の利用や実験の実施は未確認。"


def evidence_markdown(data,report):
    lines = ["# 根拠表（内部用）", ""]
    lines.extend(["内部用。外部配布不可。判定: "+report["verdict"], ""])
    for key, item in data["issues"].items():
        lines.extend([f"## {key}　{DECISIONS[item['decision']]}", ""])
        for field, label in FIELDS.items():
            lines.append(f"- **{label}**　{item[field]}")
        for row in report["request_map"].get(key,[]):
            span=row["answer_span"]
            state=f"草稿内の文字位置 {span[0]} 〜 {span[1]}（末尾を除く）" if span else "対応未記入"
            lines.append(f"- 要求 {row['request']}　{state}")
        lines.extend(["- **出典**　" + (", ".join(item["sources"]) or "外部引用なし"), ""])
    for sid, src in data["sources"].items():
        lines.extend([f"## {sid}　{src['locator']}", "", src["finding"], "",
                      src.get("url") or src["file"] + " SHA-256 " + src["sha256"], ""])
        if src.get("sampling_limits"):
            lines.extend([src["sampling_limits"], ""])
        if sid in report["bibliography"]:
            lines.extend("- "+note for note in source_notes(report["bibliography"][sid]))
            lines.append("")
        if sid in report["local_results"]:
            lines.extend([replay_note(report["local_results"][sid]),""])
    return "\n".join(lines)


SUBMISSION_FILES = ("response.md",)
INTERNAL_FILES = {"evidence": "evidence.md", "diff": "revision.diff", "pdf": "review-report.pdf"}


class ExportRefused(Exception):
    """Carries a reason code only. Never the content that triggered it."""


def _record(run, name, data):
    """Private, codes-only record of an export attempt."""
    folder = run/"records"
    folder.mkdir(mode=0o700, exist_ok=True)
    data = {k: v for k, v in data.items() if not k.startswith("_")}
    save(folder/(name+".json"), pretty(data))
    return "records/"+name+".json"


def _new_name(prefix):
    import secrets
    return prefix + "-" + secrets.token_hex(6)


def _declared_urls(evidence):
    return sorted({src["url"] for src in (evidence.get("sources") or {}).values()
                   if isinstance(src, dict) and isinstance(src.get("url"), str)
                   and src["url"].startswith("https://")}, key=len, reverse=True)


def screen_text(text, private, declared_urls=(), hosts=()):
    """Reason codes for one exported text. Public source URLs declared in evidence are allowed."""
    for url in declared_urls:
        text = text.replace(url, " ")
    codes = set(risks(text, private, anonymous_hosts=hosts))
    return sorted(codes)


def screen_pdf(path, private, declared_urls=(), hosts=()):
    """Inspect extracted text, metadata, annotations, links, images and attachments."""
    try:
        import pymupdf
    except ImportError:
        return ["pdf_unchecked"]
    codes = set()
    try:
        with pymupdf.open(path) as pdf:
            if pdf.needs_pass or pdf.is_encrypted:
                return ["pdf_unchecked"]
            if pdf.embfile_count():
                codes.add("pdf_attachment")
            texts = [str(v) for v in (pdf.metadata or {}).values() if v]
            xml = pdf.get_xml_metadata()
            if xml:
                texts.append(xml)
            for page in pdf:
                texts.append(page.get_text())
                if list(page.annots() or []):
                    codes.add("pdf_annotation")
                if page.get_images(full=True):
                    codes.add("pdf_image")
                for link in page.get_links():
                    uri = link.get("uri")
                    if link.get("kind") not in (pymupdf.LINK_URI,) or uri not in declared_urls:
                        codes.add("pdf_link")
            for text in texts:
                codes.update(screen_text(text, private, declared_urls, hosts))
    except Exception:
        return ["pdf_unchecked"]
    return sorted(codes)


# Review items that mean the text itself may still contain a confidential name.
DRAFT_HOLD_CODES = {"name_hold", "possible_private_term", "name_decision_stale"}


def _staging(parent):
    return Path(tempfile.mkdtemp(prefix=".staging-", dir=parent))


def export(run, kind=None, *, mandatory=False, reviewer_key=None, strict=False, replay_map=None,
           contents=(), out=None, pdf=False, draft_only=False):
    """v2.2 export. kind is one of "draft", "submission" or "internal". Nothing else is written.

    - submission: only the final response.md, into a new folder, and only when the verdict is
      submission_ready. Built from an allow-list; internal material is never created there.
    - draft: a private copy of the converted response; withheld when confidential text is found.
    - internal: the explicitly selected internal files, each inspected in a private staging
      folder before the whole set is committed at once.
    """
    import shutil
    run = Path(run)
    if kind is None:
        return {"errors": ["export_kind_required"], "verdict": None}
    if kind not in ("draft", "submission", "internal"):
        return {"errors": ["export_kind_invalid"], "verdict": None}
    contents = tuple(dict.fromkeys(contents)) + (("pdf",) if pdf and "pdf" not in contents else ())
    if kind != "internal" and contents:
        return {"errors": ["internal_contents_not_allowed_for_"+kind], "verdict": None}
    if kind == "internal" and not contents:
        return {"errors": ["internal_contents_required"], "verdict": None}
    if kind == "internal" and not set(contents) <= set(INTERNAL_FILES):
        return {"errors": ["internal_contents_invalid"], "verdict": None}
    if kind == "submission" and not strict:
        return {"errors": ["submission_requires_strict"], "verdict": None}
    report, draft, evidence = check(run, mandatory, reviewer_key=reviewer_key, replay_map=replay_map)
    policy_info = parse(read(run/"policy.json")) if (run/"policy.json").exists() else {}
    hosts = privacy.anonymous_hosts(policy_info)
    private = private_terms(run)
    name = _new_name(kind)
    result = {k: v for k, v in report.items()} | {"export_kind": kind}
    if kind == "submission":
        if report["verdict"] != "submission_ready":
            result["refused"] = "verdict_not_submission_ready"
            result["record"] = _record(run, name, result)
            return result
        body = draft.encode("utf-8")
        require(digest(body) == report["response_sha256"], "response_changed_during_export")
        target = Path(out) if out else run/name
        require(not target.exists() and not target.is_symlink(), "output_exists")
        require(target.parent.is_dir(), "output_parent_missing")
        stage = _staging(target.parent)
        try:
            with (stage/"response.md").open("xb") as handle:
                handle.write(body)
            listed = sorted(p.name for p in stage.iterdir())
            if listed != list(SUBMISSION_FILES):
                raise ExportRefused("unexpected_file_in_submission")
            written = (stage/"response.md").read_bytes()
            if written != body or digest(written) != report["response_sha256"]:
                raise ExportRefused("submission_bytes_changed")
            codes = screen_text(written.decode("utf-8"), private, (), hosts)
            if codes:
                raise ExportRefused("submission_screening:" + ",".join(codes))
            stage.rename(target)
        except ExportRefused as exc:
            shutil.rmtree(stage, ignore_errors=True)
            result["refused"] = str(exc)
            result["record"] = _record(run, name, result)
            return result
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        result.update(folder=str(target) if out else name, files=list(SUBMISSION_FILES),
                      file_sha256={"response.md": digest(body)})
        result["record"] = _record(run, name, result)
        return result
    if kind == "draft":
        anonymity = report["axes"]["anonymity"]
        open_names = [c for c in anonymity["review_required"]
                      if c.rsplit(":", 1)[-1] in DRAFT_HOLD_CODES]
        if report["fail"] or open_names:
            # --draft never lifts a refusal: a blocked case or an open name question creates no
            # new file that someone could pass on. The editing source (response.md) is kept.
            result["withheld"] = ("verdict_blocked" if report["fail"] else "anonymity_name_review_open")
            result["record"] = _record(run, name, result)
            return result
        drafts = run/"drafts"
        drafts.mkdir(mode=0o700, exist_ok=True)
        stage = _staging(drafts)
        try:
            body = draft.encode("utf-8")
            with (stage/"response.md").open("xb") as handle:
                handle.write(body)
            codes = screen_text((stage/"response.md").read_text(encoding="utf-8"), private, (), hosts)
            if codes or sorted(p.name for p in stage.iterdir()) != ["response.md"]:
                raise ExportRefused("draft_screening")
            stage.rename(drafts/name)
        except ExportRefused as exc:
            shutil.rmtree(stage, ignore_errors=True)
            result["withheld"] = str(exc)
            result["record"] = _record(run, name, result)
            return result
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        result.update(folder="drafts/"+name, files=["response.md"],
                      file_sha256={"response.md": digest(body)}, shareable=False)
        result["record"] = _record(run, name, result)
        return result
    # Internal material: generate everything privately, inspect every file, then commit together.
    internal = run/"internal"
    internal.mkdir(mode=0o700, exist_ok=True)
    stage = _staging(internal)
    declared = _declared_urls(evidence)
    try:
        created = []
        if "evidence" in contents:
            save(stage/"evidence.md", evidence_markdown(evidence, report))
            created.append("evidence.md")
        if "diff" in contents:
            if not evidence.get("_revision_diff"):
                raise ExportRefused("no_revision_diff")
            save(stage/"revision.diff", evidence["_revision_diff"])
            created.append("revision.diff")
        if "pdf" in contents:
            try:
                import report_pdf
                report_pdf.write(stage, draft, evidence, report)
            except Exception:
                raise ExportRefused("pdf_generation_failed") from None
            created.append("review-report.pdf")
        problems = {}
        for path in sorted(stage.iterdir()):
            if path.name not in created:
                problems[path.name] = ["unexpected_file"]
                continue
            if path.suffix == ".pdf":
                codes = screen_pdf(path, private, declared, hosts)
            else:
                try:
                    codes = screen_text(path.read_bytes().decode("utf-8"), private, declared, hosts)
                except UnicodeDecodeError:
                    codes = ["unchecked_format"]
            if codes:
                problems[path.name] = codes
        if problems:
            result["screening"] = problems
            raise ExportRefused("internal_screening_failed")
        stage.rename(internal/name)
    except ExportRefused as exc:
        shutil.rmtree(stage, ignore_errors=True)
        result["refused"] = str(exc)
        result["record"] = _record(run, name, result)
        return result
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    result.update(folder="internal/"+name, files=created, shareable=False)
    result["record"] = _record(run, name, result)
    return result


def line_column(text, position):
    """1-based line and column of a 0-based code-point offset in LF-normalized text."""
    position = max(0, min(position, len(text)))
    return (text.count("\n", 0, position) + 1, position - (text.rfind("\n", 0, position) + 1) + 1)


def text_location(run, name, needle):
    """``name:line:column`` of the first occurrence of ``needle`` in a case file, else ``name``."""
    path = run/name
    if not needle or not path.is_file() or path.is_symlink():
        return name
    text = read(path)
    at = text.find(needle)
    return name if at < 0 else "%s:%d:%d" % ((name,) + line_column(text, at))


def answer_offsets(draft):
    """Offset in response.md of each issue's answer, the text that sections() returns."""
    starts, cursor = {}, 0
    for key, body in sections(draft).items():
        heading = re.compile(r"(?m)^## " + re.escape(key) + r"[ \t]*$").search(draft, cursor)
        if not heading:
            continue
        at = draft.find(body, heading.end()) if body else -1
        starts[key] = at if at >= 0 else heading.start()
        cursor = (at + len(body)) if at >= 0 else heading.end()
    return starts


def source_offset(draft, local, position):
    """Map an offset in the submission text back to response.md. A position inside an inserted
    local result maps to the start of its [S1] reference (with the spaces before it)."""
    shift = 0
    for m in EXPORT_REF.finditer(draft):
        start = m.start() + shift
        if position < start:
            break
        inserted = len(local.get(m[1], ""))
        if position < start + inserted:
            return m.start()
        shift += inserted - (m.end() - m.start())
    return position - shift


def candidate_location(candidate, draft, starts, local, evidence_text):
    """Where a person looks first: ``file:line:column`` (1-based, LF, code points)."""
    if candidate.get("location"):
        return candidate["location"]
    kind = candidate.get("kind", "name_hold")
    if kind == "metadata":
        at = evidence_text.find('"sources"')
        at = evidence_text.find('"' + candidate["issue"] + '"', max(at, 0))
        return "evidence.json" if at < 0 else "evidence.json:%d:%d" % line_column(evidence_text, at)
    if kind == "name_hold" and candidate.get("start") is not None:
        position = source_offset(draft, local, candidate["start"])
    elif candidate.get("issue") in starts:
        position = starts[candidate["issue"]] + (candidate.get("start") or 0)
    else:
        return "response.md"
    return "response.md:%d:%d" % line_column(draft, position)


RUN_FIELDS = ("run_id", "inputs", "outputs", "version")
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}")


def load_runs(path):
    """A private execution log written by the person's own scripts (CSV, TSV or JSON Lines) with
    the columns run_id, inputs, outputs and version. Rows are offered only as pre-filled fields of
    completion decisions; the tool does not verify that a run took place."""
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "missing_or_linked_run_log")
    suffix = path.suffix.lower()
    require(suffix in (".csv", ".tsv", ".jsonl"), "unsupported_run_log_format")
    require(path.stat().st_size <= 5_000_000, "run_log_too_large")
    text = read(path)
    if suffix == ".jsonl":
        rows = [parse(line) for line in text.splitlines() if line.strip()]
    else:
        try:
            reader = csv.DictReader(io.StringIO(text), delimiter="," if suffix == ".csv" else "\t",
                                    strict=True)
            fields = reader.fieldnames or []
            rows = list(reader)
        except csv.Error:
            raise Invalid("invalid_run_log") from None
        require(len(set(fields)) == len(fields) and set(RUN_FIELDS) <= set(fields), "invalid_run_log")
    runs = {}
    for row in rows:
        require(None not in row and all(isinstance(row.get(k), str) and row[k].strip()
                                        and len(row[k]) <= 500 for k in RUN_FIELDS),
                "invalid_run_log_row")
        rid = row["run_id"].strip()
        require(RUN_ID.fullmatch(rid), "invalid_run_id")
        require(rid not in runs, "duplicate_run_id")
        runs[rid] = {k: row[k].strip() for k in RUN_FIELDS}
    require(runs, "empty_run_log")
    return runs


def runs_in(paragraph, runs):
    """Run IDs from the log that the paragraph names as whole tokens ("run-7", not "run-70")."""
    return [rid for rid in runs if re.search(r"(?<![A-Za-z0-9._:/-])" + re.escape(rid) +
                                             r"(?![A-Za-z0-9_:/]|[.-][A-Za-z0-9])", paragraph)]


def local_run_fields(run, sid, src):
    """Run fields read from a local result file that the paragraph cites. Facts only."""
    try:
        raw = parse(read(run/src["file"]))
    except (Invalid, OSError, ValueError, KeyError, TypeError):
        return {}
    env = raw.get("environment") if isinstance(raw.get("environment"), dict) else {}
    tools = [("python", raw.get("python") or env.get("python")), ("scipy", raw.get("scipy")),
             ("numpy", raw.get("numpy")), ("script", str(env.get("script_sha256") or "")[:16])]
    if isinstance(raw.get("comparisons"), list):
        ids = [str(c.get("id")) for c in raw["comparisons"] if isinstance(c, dict)]
        inputs = "comparisons " + ", ".join(ids) + " (family " + str(raw.get("family")) + ")"
    else:
        files = [f.get("sha256", "")[:16] for f in raw.get("files", []) if isinstance(f, dict)]
        inputs = " ".join(x for x in (str(raw.get("dataset_version") or ""),
                                      ("files " + ", ".join(files)) if files else "") if x)
    sha = str(src.get("sha256", ""))[:16]
    fields = {"run_id": sid + " result " + sha, "inputs": inputs,
              "outputs": src["file"] + " (sha256 " + sha + ")",
              "version": "; ".join(f"{k} {v}" for k, v in tools if v)}
    return {k: v for k, v in fields.items() if isinstance(v, str) and v.strip()}


def location_key(location):
    name, _, rest = location.partition(":")
    line, _, column = rest.partition(":")
    return (name, int(line) if line.isdigit() else 0, int(column) if column.isdigit() else 0)


REUSABLE = ("quantity", "alias", "request", "direction", "completion")
ORDER = {"invalid": 0, "changed": 1, "pending": 2, "rejected": 3, "cleared": 4}


def previous_candidates(run):
    """IDs, kinds and issues from the last generated candidates.json (and the IDs it carried
    forward), so a decision that went stale after an edit can be traced to its issue."""
    import ledger
    path = run/ledger.FOLDER/"candidates.json"
    try:
        data = parse(read(path)) if path.is_file() and not path.is_symlink() else {}
    except (Invalid, ValueError, OSError):
        return {}
    known = {}
    for item in list(data.get("candidates", [])) + list(data.get("earlier", [])):
        if isinstance(item, dict) and all(isinstance(item.get(k), str) for k in ("id", "kind", "issue")):
            known.setdefault(item["id"], {k: item[k] for k in ("id", "kind", "issue")})
    return known


def _usable(candidate, fields):
    fields = {k: v for k, v in fields.items() if isinstance(v, str) and v.strip()}
    if not fields:
        return {}
    check = candidate.get("check")
    if check is not None:
        try:
            return fields if check(fields, {"fields": fields}) else {}
        except (KeyError, TypeError, ValueError, AttributeError):
            return {}
    return fields if candidate.get("kind") == "completion" else {}


def reuse(candidates, decisions, previous, states, runs, answers, sources, run, registry=None):
    """Pre-fill the fields of undecided candidates from evidence a person already recorded:
    (1) the decision on the same issue that an edit made stale, (2) a cleared decision of the
    same kind whose fields pass this candidate's own check, (3) the execution log or a local
    result the paragraph cites (completion only). Decisions and reasons are never filled."""
    stale = [k for k in decisions if k not in states and decisions[k].get("decision", "").strip()]
    for c in candidates:
        kind = c.get("kind", "name_hold")
        entry = decisions.get(c["id"])
        if entry and entry.get("decision", "").strip():
            continue
        c["changed_from"] = sorted(k for k in stale if decisions[k].get("kind") == kind and
                                   previous.get(k, {}).get("issue") == c["issue"])
        fields, origin = {}, []
        if kind == "completion" and c.get("start") is not None and c["issue"] in answers:
            paragraph = answers[c["issue"]][c["start"]:c["end"]]
            hits = runs_in(paragraph, runs)
            # v2.2 final: the run can also be named in the decision's run_id field instead of
            # the answer. An ID such as "run-7" in the answer would reach the reviewer and its
            # digits would count as an unsupported number.
            typed = str(((entry or {}).get("fields") or {}).get("run_id") or "").strip()
            if not hits and typed in runs:
                hits = [typed]
            if typed in (registry or {}):
                fields.update(execution_record.prefill(registry, typed))
                origin.append("登録済み実行記録 " + typed)
            elif len(hits) == 1:
                fields.update(runs[hits[0]])
                origin.append("実行ログ " + hits[0])
            elif hits:
                c["run_options"] = hits
            elif runs:
                c["run_options"] = sorted(runs)[:10]
                c["run_choose"] = True
            if registry and typed not in registry and "run_options" not in c:
                c["run_options"] = sorted(registry)[:10]
                c["run_choose"] = True
            if not hits:
                for sid in REF.findall(paragraph):
                    src = sources.get(sid)
                    if isinstance(src, dict) and isinstance(src.get("file"), str) and src["file"].endswith(".json"):
                        found = local_run_fields(run, sid, src)
                        if found:
                            fields.update(found)
                            origin.append(sid + " の結果ファイル")
                            break
        if kind in REUSABLE:
            olds = [(k, decisions[k].get("fields") or {}) for k in c["changed_from"]]
            olds += [(k, d.get("fields") or {}) for k, d in sorted(decisions.items())
                     if k != c["id"] and states.get(k) == "cleared" and d.get("kind") == kind]
            for k, old in olds:
                old = {f: v for f, v in old.items() if not (kind == "completion" and f == "stage")} \
                    if isinstance(old, dict) else {}
                usable = _usable(c, old)
                if usable:
                    fields.update(usable)
                    origin.append(k)
                    break
        if fields:
            c["prefill"] = dict(c.get("prefill") or {}, **fields)
            c["reuse_from"] = origin


def prepare(run, runs=None, replay_map=None):
    """Generate review candidates from existing files. Never overwrite the source files.

    r1: ``replay_map`` (CLI --replay) is the same private manifest that check uses, so the
    holds on local results (comparison readings and directions) reach decisions.json."""
    import ledger
    report, draft, evidence = check(run, replay_map=replay_map)
    log = load_runs(runs) if runs is not None else {}
    source = read(run/"response.md")
    answers, starts = sections(source), answer_offsets(source)
    local = evidence.get("_local_texts", {})
    evidence_text = read(run/"evidence.json")
    decisions = ledger.load(run)
    previous = previous_candidates(run)
    names = evidence.get("_name_candidates", [])
    claim_items = evidence.get("_claim_candidates", [])
    states = {h["id"]: h["state"] for h in report["name_holds"]}
    states.update({c["id"]: c["state"] for c in claim_items})
    items = names + claim_items
    try:
        registry = execution_record.assess(run)
    except execution_record.RecordError as exc:
        raise Invalid(str(exc)) from None
    reuse(items, decisions, previous, states, log, answers, evidence.get("sources") or {}, run, registry)
    for c in items:
        c["state"] = states.get(c["id"], "pending")
        c["location"] = candidate_location(c, source, starts, local, evidence_text)
        c["status"] = "changed" if c["state"] == "pending" and c.get("changed_from") else c["state"]
    items.sort(key=lambda c: (ORDER[c["status"]], location_key(c["location"])))
    candidates = [{k: v for k, v in c.items() if k != "check"} for c in items]
    stale = ledger.stale(decisions, items)
    earlier = [previous[k] for k in stale if k in previous]
    folder = run/ledger.FOLDER
    changed = ledger.write_if_changed(folder/"candidates.json", pretty(
        {"format": "rebuttallab-candidates-2.2", "rules_version": verdict.RULES_VERSION,
         "snapshot": report["snapshot"], "candidates": candidates, "earlier": earlier}))
    table = review_table(run, report, source, candidates, stale)
    table_changed = ledger.write_if_changed(folder/"review-table.md", table)
    counts = {}
    added = ledger.merge_template(run, candidates, counts)
    tally = {s: sum(c["status"] == s for c in candidates) for s in ORDER}
    first = [{k: c[k] for k in ("id", "kind", "issue", "status", "location") if k in c}
             | ({"replaces": c["changed_from"]} if c.get("changed_from") else {})
             | ({"prefilled_from": c["reuse_from"]} if c.get("reuse_from") else {})
             for c in candidates if c["status"] != "cleared"][:20]
    return {"errors": [], "verdict": report["verdict"], "candidates": len(candidates),
            "by_status": tally, "next": first, "stale_decisions": stale,
            "new_decision_entries": added, "prefilled_entries": counts.get("prefilled", 0),
            "candidates_updated": changed, "table_updated": table_changed,
            "files": [ledger.FOLDER+"/candidates.json", ledger.FOLDER+"/review-table.md", ledger.FILE]}


HEADINGS = {"invalid": "記入不備（判断の記入が条件を満たしていません）",
            "changed": "変更後に再確認（以前の判断が外れました）",
            "pending": "未判断", "rejected": "差し戻し済み"}


def review_table(run, report, draft, candidates, stale=()):
    """Local confirmation table. Changed, invalid and open items come first, each with the
    position to open (file:line:column, 1-based)."""
    reviews = sections(read(run/"reviews.md"))
    answers = sections(draft)
    tally = {s: sum(c.get("status") == s for c in candidates) for s in ORDER}
    lines = ["# 確認表（内部用・自動生成）", "", "判定: " + report["verdict"], "",
             "件数: " + "　".join(f"{label} {tally[s]}" for s, label in
                                (("invalid", "記入不備"), ("changed", "変更後に再確認"), ("pending", "未判断"),
                                 ("rejected", "差し戻し"), ("cleared", "確認済み"))),
             "", "## 先に確認する項目", ""]
    if not report["errors"] and not any(tally[s] for s in ("invalid", "changed", "pending", "rejected")):
        lines.append("なし")
    for code in report["errors"]:
        lines.append("- " + code)

    def row(c):
        choices = "　選択肢: " + ", ".join(c["options"]) if c.get("options") else ""
        extra = ("　前の判断: " + ", ".join(c["changed_from"]) if c.get("changed_from") else "")
        extra += ("　記入欄の引き継ぎ元: " + ", ".join(c["reuse_from"]) if c.get("reuse_from") else "")
        if c.get("problem"):
            extra += "　不備: " + execution_record.PROBLEM_TEXT.get(c["problem"], c["problem"])
        extra += (("　実行ログの実行ID（run_id 欄に一つ書くと、次の prepare で残りの欄を写します）: "
                   if c.get("run_choose") else "　該当する実行ID: ") + ", ".join(c["run_options"])
                  if c.get("run_options") else "")
        return (f"- {c['id']}　{c.get('kind', 'name_hold')}　{c['issue']}　{c.get('location', '')}"
                f"　{c['reason']}{choices}{extra}")
    for status, heading in HEADINGS.items():
        group = [c for c in candidates if c.get("status") == status]
        if group:
            lines.extend(["", "### " + heading, ""] + [row(c) for c in group])
    done = [c for c in candidates if c.get("status") == "cleared"]
    if done:
        lines.extend(["", "## 確認済み", ""] + [row(c) for c in done])
    if stale:
        lines.extend(["", "## 現在の候補に対応しない判断（記録として残ります）", ""] + ["- " + k for k in stale])
    lines.extend(["", "## 指摘ごとの対応", ""])
    for key, text in reviews.items():
        lines.extend([f"### {key}", "", "原文:", "", text, "", "回答:", "",
                      answers.get(key, "（回答なし）"), ""])
    return "\n".join(lines) + "\n"


def _public(result):
    return {k: v for k, v in result.items() if not k.startswith("_")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    new = commands.add_parser("init", help="Start a private case from numbered comments")
    new.add_argument("comments", type=Path)
    new.add_argument("--raw",type=Path,help="Original review text, before insertion of issue headings")
    new.add_argument("--workspace", type=Path, help="Parent directory for new cases")
    new.add_argument("--max-words", type=int)
    new.add_argument("--max-chars", type=int)
    fingerprint = commands.add_parser("hash", help="Digest a source record or local result")
    fingerprint.add_argument("file",type=Path)
    requests = commands.add_parser("requests",help="Prepare a private mapping template for an existing case")
    requests.add_argument("run",type=Path)
    preparing = commands.add_parser("prepare", help="Generate review candidates and the local confirmation table")
    preparing.add_argument("run", type=Path)
    preparing.add_argument("--replay", type=Path, help="Private local manifest, as for check")
    preparing.add_argument("--runs", type=Path,
                           help="Private execution log (CSV, TSV or JSONL: run_id, inputs, outputs, version)")
    for name in ("queries", "check", "export"):
        command = commands.add_parser(name)
        command.add_argument("run", type=Path)
        if name != "queries":
            command.add_argument("--require-independent", action="store_true")
            command.add_argument("--reviewer-key",type=Path)
            command.add_argument("--replay",type=Path,help="Private local manifest of raw inputs and ledgers")
            command.add_argument("--strict",action="store_true")
            command.add_argument("--draft",action="store_true",
                                 help="check: accepted, no effect on the verdict. export: save a private draft")
            if name=="export":
                command.add_argument("--submission",action="store_true",help="Only response.md; needs --strict")
                command.add_argument("--internal",action="store_true",help="Selected internal files only")
                command.add_argument("--evidence",action="store_true",help="With --internal: evidence table")
                command.add_argument("--diff",action="store_true",help="With --internal: manuscript diff")
                command.add_argument("--pdf",action="store_true",help="With --internal: review PDF")
                command.add_argument("--out",type=Path,help="With --submission: new folder to create")
    args = cli.parse_args()
    try:
        if args.action == "init":
            run = initialize(read(args.comments), args.workspace or ROOT/"runs", args.max_words, args.max_chars,
                             read(args.raw) if args.raw else None)
            result = {"run": run.name if args.workspace else "runs/"+run.name, "errors": []}
        elif args.action == "hash":
            f = args.file
            require(f.is_file() and not f.is_symlink(),"missing_or_linked_input")
            raw = read(f).encode() if f.name.endswith(".source.json") else f.read_bytes()
            result = {"sha256":digest(raw),"errors":[]}
        elif args.action == "requests":
            template=request_template(sections(read(args.run/"reviews.md")))
            save(args.run/"request-template.json",pretty(template))
            result={"errors":[],"issues":len(template),"file":"request-template.json"}
        elif args.action == "prepare":
            result = prepare(args.run, args.runs, args.replay)
        elif args.action == "queries":
            result = queries(args.run)
        elif args.action == "check":
            result = check(args.run, args.require_independent, reviewer_key=args.reviewer_key,
                           strict=args.strict,draft_only=args.draft,replay_map=args.replay)[0]
        else:
            kinds = [k for k, flag in (("draft", args.draft), ("submission", args.submission),
                                       ("internal", args.internal)) if flag]
            contents = [k for k in ("evidence", "diff", "pdf") if getattr(args, k)]
            if len(kinds) > 1:
                result = {"errors": ["export_kind_conflict"]}
            elif args.out and kinds != ["submission"]:
                result = {"errors": ["out_only_for_submission"]}
            else:
                result = export(args.run, kinds[0] if kinds else None,
                                mandatory=args.require_independent, reviewer_key=args.reviewer_key,
                                strict=args.strict, replay_map=args.replay, contents=contents,
                                out=args.out)
                if result.get("refused") or result.get("withheld"):
                    result["errors"] = list(result.get("errors") or []) or [
                        result.get("refused") or result.get("withheld")]
    except Invalid as exc:
        result = {"errors": [str(exc)], "verdict": "blocked"}
    except (OSError, ValueError, KeyError, TypeError, RecursionError, ImportError, ArithmeticError) as exc:
        result = {"errors": ["invalid_input:" + type(exc).__name__], "verdict": "blocked"}
    print(json.dumps(_public(result), ensure_ascii=True, indent=2))
    if args.action in ("check", "export") and result.get("verdict"):
        if args.action == "export" and not (result.get("refused") or result.get("withheld")) and result.get("folder"):
            return 0
        return {"submission_ready": 0, "draft_only": 3}.get(result["verdict"], 1)
    return int(bool(result.get("errors")))


if __name__ == "__main__":
    sys.exit(main())
