"""Compare a source record with a single cached publication. No network I/O."""
import datetime as dt
import hashlib
from html.parser import HTMLParser
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit


LIMIT = 8 * 1024 * 1024
ARXIV = r"(?:\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*/\d{7})(?:v[1-9]\d*)?"
FORMATS = {
    "arxiv": ARXIV, "doi": r"10\.\d{4,9}/[^\s]+",
    "pmid": r"[1-9]\d*", "openalex": r"w[1-9]\d*",
}


def _check(ok):
    if not ok:
        raise ValueError("Invalid bibliographic record")


def _clean(value):
    _check(isinstance(value, str) and value.strip())
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _url_id(value):
    url = urlsplit(value)
    _check(url.scheme in ("https", "http") and url.hostname and url.username is None
           and url.port is None and not re.search(r"\s",value))
    host = url.hostname
    path = unquote(url.path).strip("/")
    if host in ("arxiv.org", "www.arxiv.org", "export.arxiv.org"):
        path = re.sub(r"^(?:html|abs|pdf)/", "", path)
        return "arxiv", path.removesuffix(".pdf")
    if host in ("doi.org", "dx.doi.org"):
        return "doi", path
    if host == "pubmed.ncbi.nlm.nih.gov":
        return "pmid", path
    if host in ("openalex.org", "api.openalex.org"):
        return "openalex", path.removeprefix("works/")
    return None, None


def _add(ids, kind, value):
    if value is None:
        return
    value = _clean(value)
    if "://" in value:
        label, value = _url_id(value)
        _check(label == kind)
    value = value.removeprefix(kind + ":").strip()
    _check(re.fullmatch(FORMATS[kind], value))
    _check(kind not in ids or ids[kind] == value)
    ids[kind] = value


def _single(items):
    _check(isinstance(items, list) and len(items) == 1)
    return items[0]


def _unique(pairs):
    obj = dict(pairs)
    _check(len(obj) == len(pairs))
    return obj


def _notices(items):
    flags = set()
    for item in items:
        key = re.sub(r"[^a-z]", "", _clean(item)).removeprefix("is")
        if key.startswith(("retract", "withdraw", "removal", "pulled")):
            flags.add("retraction_or_notice")
        elif key.startswith(("erratum", "correct", "publishederratum", "corrigendum")):
            flags.add("correction_or_notice")
        elif key.startswith(("expressionofconcern", "updatein", "updateof", "updatedby")):
            flags.add("status_update")
    return flags


def _from_json(data):
    ids, flags = {}, set()
    raw = json.loads(data, object_pairs_hook=_unique)
    if raw.get("provider") == "arxiv_manual":
        _check(raw["url"].startswith("https://arxiv.org/abs/"))
        _add(ids, "arxiv", raw["url"])
        _check(isinstance(raw["authors"], list) and raw["authors"])
        _check(re.fullmatch(r"\d{4}", str(raw["year"])))
        return "arxiv_manual", ids, raw["title"], raw["authors"], raw["year"], flags
    if "message" in raw or "DOI" in raw:
        work = raw.get("message", raw)
        _add(ids, "doi", work["DOI"])
        title = _single(work["title"])
        authors = [a.get("name") or " ".join([a.get("given", ""), a["family"]])
                   for a in work.get("author", [])]
        dates = work.get("published") or work.get("issued")
        year = dates["date-parts"][0][0] if dates else None
        for field in ("update-to", "updated-by"):
            if work.get(field):
                flags.add("status_update")
                flags.update(_notices(v["type"] for v in work[field]))
        flags.update(_notices(work.get("relation", {}).keys()))
        return "crossref", ids, title, authors, year, flags
    if "result" in raw:
        result = raw["result"]
        uid = _single(result["uids"])
        work = result[uid]
        _add(ids, "pmid", uid)
        _add(ids, "pmid", work["uid"])
        for item in work.get("articleids", []):
            if item["idtype"] in ("doi", "pubmed"):
                _add(ids, "doi" if item["idtype"] == "doi" else "pmid", item["value"])
        names = [a["name"] for a in work.get("authors", [])]
        flags.update(_notices(work.get("pubtype", [])))
        for notice in work.get("relatedarticles", []):
            if notice.get("reftype"):
                flags.update(_notices([notice["reftype"]]))
        return "pubmed", ids, work["title"], names, (work.get("pubdate") or "")[:4], flags
    work = _single(raw["results"]) if "results" in raw else raw
    _add(ids, "openalex", work["id"])
    _add(ids, "doi", work.get("doi"))
    for kind in FORMATS:
        _add(ids, kind, work.get("ids", {}).get(kind))
    authors = [a["author"]["display_name"] for a in work.get("authorships", [])]
    for status in ("is_retracted", "is_pulled"):
        if status in work:
            _check(type(work[status]) is bool)
            if work[status]:
                flags.add("retraction_or_notice")
    if work.get("pull_notice_works"):
        flags.add("retraction_or_notice")
    flags.update(_notices([work.get("type") or "article"]))
    return "openalex", ids, work.get("title") or work["display_name"], authors, work.get("publication_year"), flags


class _ArxivPage(HTMLParser):
    """Extract only citation and identifier fields, never load linked resources."""

    def __init__(self):
        super().__init__()
        self.meta = {}
        self.in_title = False
        self.title = []
        self.ids = []
        self.visible = []
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if self.hidden:
            return
        if tag in ("script","style","template"):
            self.hidden = tag
            return
        fields = dict(attrs)
        name = (fields.get("name") or "").lower()
        if tag == "title":
            self.in_title = True
        if tag == "link" and fields.get("rel") == "canonical":
            self.ids.append(fields["href"])
        if tag == "meta" and name.startswith("citation_"):
            self.meta.setdefault(name, []).append(fields["content"])

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.hidden:
            self.visible.append(data)


def _from_html(data):
    page = _ArxivPage()
    page.feed(data.decode("utf-8-sig"))
    page.close()
    title = _single(page.meta["citation_title"])
    page.ids.append(_single(page.meta["citation_arxiv_id"]))
    marker = re.match(r"^\[(" + ARXIV + r")\]", _clean("".join(page.title)))
    if marker:
        page.ids.append(marker[1])
    versions, bases = set(), set()
    for identifier in page.ids:
        identity = {}
        _add(identity, "arxiv", identifier)
        value = identity["arxiv"]
        base = re.sub(r"v\d+$", "", value)
        bases.add(base)
        if base != value:
            versions.add(value)
    _check(len(bases) == 1 and len(versions) <= 1)
    ids = {"arxiv": (versions or bases).pop()}
    if "citation_doi" in page.meta:
        _add(ids, "doi", _single(page.meta["citation_doi"]))
    year = _single(page.meta["citation_date"])[:4]
    body = " ".join(page.visible)
    body = _clean(body) if body.strip() else ""
    flags = set()
    if re.search(r"\b(?:withdrawn|retracted)\s+(?:by\b|on\b|\d)|"
                 r"\b(?:this (?:paper|article|submission|preprint|work)|the authors?)\b"
                 r"[^.!?]{0,60}\b(?:withdrawn|retracted|withdraw|retract)\b|"
                 r"\b(?:notice of retraction|retraction notice|withdrawal notice)\b", body):
        flags.add("retraction_or_notice")
    if re.search(r"\b(?:correction notice|notice of correction|erratum to|corrigendum to|"
                 r"this (?:paper|article) has been corrected)\b", body):
        flags.add("correction_or_notice")
    return "arxiv_html", ids, title, page.meta["citation_author"], year, flags


def _from_xml(data):
    from defusedxml.ElementTree import fromstring

    root = fromstring(data, forbid_entities=True, forbid_external=True)
    ids, flags = {}, set()
    atom = "{http://www.w3.org/2005/Atom}"
    if root.tag in (atom+"feed", atom+"entry"):
        item = _single(root.findall(atom+"entry")) if root.tag == atom+"feed" else root
        _add(ids, "arxiv", _single(item.findall(atom+"id")).text)
        _add(ids, "doi", item.findtext("{http://arxiv.org/schemas/atom}doi"))
        year = (item.findtext(atom+"published") or "")[:4]
        title = _single(item.findall(atom+"title")).text
        authors = [a.findtext(atom+"name") for a in item.findall(atom+"author")]
        notice = item.findtext("{http://arxiv.org/schemas/atom}comment") or ""
        if re.search(r"\b(?:withdrawn|retracted)\b", notice, re.I):
            flags.add("retraction_or_notice")
        return "arxiv", ids, title, authors, year, flags
    article = _single(list(root)) if root.tag == "PubmedArticleSet" else root
    _check(article.tag == "PubmedArticle")
    citation = _single(article.findall("MedlineCitation"))
    _add(ids, "pmid", _single(citation.findall("PMID")).text)
    for ident in article.findall("PubmedData/ArticleIdList/ArticleId"):
        if ident.get("IdType") == "doi":
            _add(ids, "doi", ident.text)
        elif ident.get("IdType") == "pubmed":
            _add(ids, "pmid", ident.text)
    paper = _single(citation.findall("Article"))
    title = "".join(_single(paper.findall("ArticleTitle")).itertext())
    year = paper.findtext("Journal/JournalIssue/PubDate/Year") or paper.findtext("ArticleDate/Year")
    authors = [a.findtext("CollectiveName") or " ".join([a.findtext("ForeName", ""), a.findtext("LastName")])
               for a in paper.findall("AuthorList/Author")]
    flags.update(_notices(v.get("RefType") for v in citation.findall("CommentsCorrectionsList/CommentsCorrections")))
    flags.update(_notices(v.text for v in paper.findall("PublicationTypeList/PublicationType")))
    return "pubmed", ids, title, authors, year, flags


def identifiers(source_record):
    expected = {}
    kind, ident = _url_id(source_record["url"])
    if kind:
        _add(expected, kind, ident)
    for key in FORMATS:
        if key in source_record:
            _check(source_record[key] is not None)
            _add(expected, key, str(source_record[key]) if key == "pmid" else source_record[key])
    return expected


# How long a stored "no retraction flag" result counts as current (v2.2, I-12). A preset is
# chosen in policy.json ("metadata_freshness") or a number of days ("metadata_max_age_days").
FRESHNESS = {"default": 90, "fast_moving": 30, "archival": 365}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def max_age(policy_info):
    """Days a retrieval stays current. Invalid settings raise ValueError."""
    policy_info = policy_info or {}
    if "metadata_max_age_days" in policy_info:
        days = policy_info["metadata_max_age_days"]
        if type(days) is not int or not 1 <= days <= 3650:
            raise ValueError("invalid_metadata_max_age")
        return days
    preset = policy_info.get("metadata_freshness", "default")
    if preset not in FRESHNESS:
        raise ValueError("invalid_metadata_freshness")
    return FRESHNESS[preset]


def parse_date(value):
    """An ISO calendar date (YYYY-MM-DD) or ValueError."""
    if not isinstance(value, str) or not DATE.fullmatch(value):
        raise ValueError("invalid_date")
    return dt.date.fromisoformat(value)


def today():
    """The checking date. A function so tests can fix it; never read from the inputs."""
    return dt.date.today()


def freshness(retrieved, days, on=None):
    """Classify a retrieval date: fresh, stale, undated or future. Returns (state, expires)."""
    on = on or today()
    if retrieved is None:
        return "undated", None
    date = parse_date(retrieved)
    if date > on:
        return "future", None
    expires = date + dt.timedelta(days=days)
    return ("fresh" if on <= expires else "stale"), expires.isoformat()


def inspect(run: Path, sid: str, source_record: dict, max_age_days=FRESHNESS["default"], on=None):
    """Return safe codes and raw file fingerprints. The caller decides whether to require a cache.

    v2.2 (I-12): a record without a retraction flag is only as current as its retrieval date
    ("metadata_retrieved", YYYY-MM-DD). Missing dates and dates past the allowed age need a
    person's recheck; a date in the future fails. Nothing is fetched to refresh it."""
    if not re.fullmatch(r"S[1-9][0-9]*", sid):
        raise ValueError("Invalid source ID")
    report = dict(status="blocked", provider=None, errors=[], warnings=[], signals=[],
                  retraction_status="unknown", retrieved=None, expires=None, freshness=None)
    fingerprints = {}
    errors, warnings = report["errors"], report["warnings"]
    try:
        parsers = {".json": _from_json, ".xml": _from_xml, ".html": _from_html}
        paths = [run/(sid+".metadata"+ext) for ext in parsers]
        _check(not any(p.is_symlink() for p in paths))
        paths = [p for p in paths if p.exists()]
        if not paths:
            if "metadata_sha256" in source_record:
                errors.append(sid+":missing_metadata")
            else:
                warnings.append(sid+":metadata_not_checked")
                report["status"] = "missing"
            return report, fingerprints
        path = _single(paths)
        _check(path.is_file() and path.stat().st_size <= LIMIT)
        with path.open("rb") as f:
            data = f.read(LIMIT+1)
        _check(len(data) <= LIMIT)
        sha = hashlib.sha256(data).hexdigest()
        fingerprints[path.name] = sha
        if source_record.get("metadata_sha256", sha) != sha:
            errors.append(sid+":metadata_digest_mismatch")
        provider, actual, title, authors, year, flags = parsers[path.suffix](data)
        report["provider"] = provider
        if provider == "arxiv_manual":
            warnings.append(sid+":operator_transcription")
        _check(actual and isinstance(title,str) and all(isinstance(a,str) and a.strip() for a in authors))
        expected = identifiers(source_record)
        if not expected:
            errors.append(sid+":missing_bibliographic_id")
        for key, value in expected.items():
            found = actual.get(key)
            if key == "arxiv" and not re.search(r"v\d+$", value):
                warnings.append(sid+":arxiv_version_unpinned")
                found = re.sub(r"v\d+$", "", found or "")
            if found != value:
                errors.append(sid+":metadata_"+key+"_mismatch")
        if _clean(title) != _clean(source_record["title"]):
            errors.append(sid+":metadata_title_mismatch")
        if "authors" in source_record:
            supplied = source_record["authors"]
            _check(isinstance(supplied, list) and supplied)
            if list(map(_clean, supplied)) != list(map(_clean, authors)):
                errors.append(sid+":metadata_authors_mismatch")
        else:
            warnings.append(sid+":authors_not_checked")
        if "year" in source_record:
            _check(re.fullmatch(r"\d{4}", str(source_record["year"])))
            if str(year) != str(source_record["year"]):
                errors.append(sid+":metadata_year_mismatch")
        else:
            warnings.append(sid+":year_not_checked")
        if re.match(r"^\[?(?:retracted|withdrawn|retraction|correction|erratum|expression of concern)\b", _clean(title)):
            flags.add("possible_notice_title")
        retrieved = source_record.get("metadata_retrieved")
        state, expires = freshness(retrieved, max_age_days, on)
        report.update(retrieved=retrieved, expires=expires, freshness=state,
                      metadata_sha256=sha)
        if state == "future":
            errors.append(sid+":retraction_status_future")
        if "retraction_or_notice" in flags:
            report["retraction_status"] = "signal"
        else:
            report["retraction_status"] = {"fresh": "not_flagged_as_of_retrieval"}.get(state, "unknown")
            warnings.append(sid+":retraction_unconfirmed")
            if state in ("stale", "undated"):
                warnings.append(sid+":retraction_status_"+state)
        report["signals"] = sorted(flags)
        errors.extend(sid+":"+flag for flag in sorted(flags))
    except (ValueError, KeyError, AttributeError, IndexError, TypeError, OSError,
            RecursionError, ImportError, SyntaxError, LookupError, OverflowError):
        errors.append(sid+":invalid_metadata")
    if not errors:
        report["status"] = "matched"
        report["identifiers"] = expected
    return report, fingerprints
