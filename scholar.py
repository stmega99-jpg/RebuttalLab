"""Context.dev Scholar: preflight, explicitly budgeted fetch, offline import and replay."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.request
from urllib.parse import urlsplit

ENDPOINT = "https://api.context.dev/v1/scholar/search"
PURPOSES = ("support","challenge","within")


class Problem(ValueError):
    pass


def guard(ok, code):
    if not ok:
        raise Problem(code)


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest()


def prepare(run, line, limit, online=False):
    import review
    guard(type(line) is int and line>0 and type(limit) is int and 1<=limit<=5,"invalid_request")
    report=review.queries(run,preflight=online)
    guard(not report["errors"],"query_or_policy_blocked")
    queries=[s.strip() for s in review.read(run/"queries.txt").splitlines() if s.strip()]
    guard(review.digest(review.pretty(queries).encode())==report["queries_sha256"],"queries_changed")
    guard(line<=len(queries),"missing_query")
    body={"query":queries[line-1],"limit":limit}
    key=digest([ENDPOINT,body])
    folder=run/"scholar"
    guard(not folder.is_symlink() and folder.resolve().parent==run.resolve(),"unsafe_cache")
    return body, key, folder/(key+".json")


def valid_url(url):
    parsed=urlsplit(url)
    return (parsed.scheme=="https" and parsed.hostname and parsed.username is None
            and not re.search(r"\s",url))


def normalize(response,limit):
    from privacy import instruction_risk
    guard(isinstance(response,dict) and isinstance(response.get("data"),list)
          and len(response["data"])<=limit,"invalid_result_list")
    rows=[]
    for item in response["data"]:
        guard(isinstance(item,dict) and all(isinstance(item.get(k),str) and item[k].strip()
              for k in ("title","id","url")) and valid_url(item["url"]),"invalid_paper")
        paper={k:item.get(k) for k in ("id","url","title","published_at","full_text_url","full_text_format","snippet")}
        guard(all(v is None or (isinstance(v,str) and len(v)<=100000) for v in paper.values()),"invalid_field")
        guard(not any(instruction_risk(v) for v in paper.values() if v),
              "possible_embedded_instruction")
        if paper["full_text_url"]:
            guard(valid_url(paper["full_text_url"]),"invalid_fulltext_url")
        rows.append(paper)
    guard(type(response.get("has_more",False)) is bool,"invalid_pagination")
    return {"data":rows,"has_more":response.get("has_more",False)}


def load(path,key,limit):
    import review
    record=review.parse(review.read(path))
    guard(record.get("request_sha256")==key and type(record.get("limit")) is int and record["limit"]==limit
          and record.get("provider")=="context.dev/scholar-search","wrong_cache")
    guard(record.get("method") in ("import","rest"),"invalid_cache_method")
    try:
        stamp=dt.datetime.fromisoformat(record["saved_utc"])
        guard(stamp.utcoffset()==dt.timedelta(0),"invalid_cache_time")
    except (KeyError,TypeError,ValueError) as exc:
        raise Problem("invalid_cache_time") from exc
    credits=record.get("credits_used")
    guard("credits_used" in record and (credits is None or (type(credits) is int and credits>=0)),
          "invalid_credits")
    guard(record.get("result")==normalize(record.get("result"),limit),"invalid_cache")
    return record


def cache(run,line,limit,payload,method):
    """Keep normalized public fields only, never headers, account IDs or pagination tokens."""
    import review
    body,key,path=prepare(run,line,limit)
    guard(method in ("import","rest"),"invalid_cache_method")
    guard(payload.get("query")==body["query"] and type(payload.get("limit")) is int
          and payload["limit"]==limit,"request_mismatch")
    result=normalize(payload.get("response"),limit)
    credits=payload.get("credits_used")
    metadata=payload["response"].get("key_metadata",{})
    guard(isinstance(metadata,dict),"invalid_credit_metadata")
    if "credits_consumed" in metadata:
        billed=metadata["credits_consumed"]
        guard(type(billed) is int and billed>=0 and
              (credits is None or (type(credits) is int and credits==billed)), "invalid_credits")
        credits=billed
    guard(credits is None or (type(credits) is int and credits>=0),"invalid_credits")
    path.parent.mkdir(exist_ok=True)
    record=dict(provider="context.dev/scholar-search",request_sha256=key,limit=limit,
                saved_utc=dt.datetime.now(dt.timezone.utc).isoformat(),method=method,
                credits_used=credits,result=result)
    review.save(path,review.pretty(record))
    return record


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise Problem("redirect_refused")


def post(body,token):
    request=urllib.request.Request(ENDPOINT,json.dumps(body).encode(),
        headers={"Content-Type":"application/json","Authorization":"Bearer "+token},method="POST")
    with urllib.request.build_opener(NoRedirect).open(request,timeout=30) as stream:
        data=stream.read(4_000_001)
    guard(len(data)<=4_000_000,"response_too_large")
    return json.loads(data)


BUDGET_FILE="budget.sqlite3"
MIRROR_FILE="budgets.sqlite3"


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _rest_caches(folder):
    """request_sha256 of every cache made by a paid request (method "rest")."""
    import review
    found=set()
    for path in folder.glob("*.json"):
        if re.fullmatch(r"[0-9a-f]{64}\.json",path.name):
            try:
                record=review.parse(review.read(path))
            except (ValueError,OSError) as exc:
                raise Problem("budget_history_inconsistent") from exc
            if record.get("method")=="rest":
                found.add(record.get("request_sha256"))
    return found


def _open_budget(folder):
    import sqlite3
    guard(not (folder/BUDGET_FILE).is_symlink(),"unsafe_cache")
    db=sqlite3.connect(folder/BUDGET_FILE,timeout=60,isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS limits(id INTEGER PRIMARY KEY, approved INTEGER NOT NULL,"
               " previous INTEGER, utc TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, request_sha256 TEXT NOT NULL,"
               " reserved INTEGER NOT NULL, state TEXT NOT NULL, credits INTEGER, utc TEXT NOT NULL)")
    return db


def _mirror(registry):
    import sqlite3
    registry=Path(registry)
    registry.mkdir(parents=True,exist_ok=True,mode=0o700)
    db=sqlite3.connect(registry/MIRROR_FILE,timeout=60,isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS cases(place TEXT PRIMARY KEY, case_id TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS rows(case_id TEXT NOT NULL, kind TEXT NOT NULL, id INTEGER NOT NULL,"
               " row TEXT NOT NULL, PRIMARY KEY(case_id, kind, id))")
    return db


def _rows(db):
    limits=[json.dumps(r) for r in db.execute("SELECT id,approved,previous FROM limits ORDER BY id")]
    entries=[json.dumps(r) for r in db.execute(
        "SELECT id,request_sha256,reserved,state,credits FROM entries ORDER BY id")]
    return {"limit":limits,"entry":entries}


def _sync(mirror,case_id,db):
    """Copy the case's rows to the registry. Rows are never removed there."""
    for kind,rows in _rows(db).items():
        for row in rows:
            ident=json.loads(row)[0]
            mirror.execute("INSERT OR REPLACE INTO rows VALUES(?,?,?,?)",(case_id,kind,ident,row))


def summary(db):
    """approved limit, settled spend, open reservations and unknown spend (credits)."""
    row=db.execute("SELECT approved FROM limits ORDER BY id DESC LIMIT 1").fetchone()
    spent=unknown=reserved=0
    for amount,state,credits in db.execute("SELECT reserved,state,credits FROM entries"):
        if state=="settled":
            spent+=credits
        elif state=="unknown":
            unknown+=amount
        else:
            reserved+=amount
    return dict(approved=row[0] if row else None,spent=spent,reserved=reserved,unknown=unknown,
                committed=spent+reserved+unknown)


def _close_all(*connections):
    """Roll back and close every connection given, also after an error (r1: Windows keeps an
    open SQLite file locked, so a leaked connection blocked deleting the case folder)."""
    import sqlite3
    for db in connections:
        if db is None:
            continue
        try:
            if db.in_transaction:
                db.rollback()
        except sqlite3.Error:
            pass
        finally:
            db.close()


def _ledger(run,registry):
    """Open the case's budget ledger inside an exclusive transaction and check it against the
    paid caches and the outside registry. Any disagreement stops every further request."""
    folder=run/"scholar"
    guard(not folder.is_symlink() and folder.resolve().parent==run.resolve(),"unsafe_cache")
    folder.mkdir(exist_ok=True)
    db=_open_budget(folder)
    mirror=None
    try:
        db.execute("BEGIN IMMEDIATE")
        # Decided inside the exclusive transaction, so two first requests cannot both start a ledger.
        if db.execute("SELECT value FROM meta WHERE key='case_id'").fetchone() is None:
            db.execute("INSERT INTO meta VALUES('case_id',?)",(os.urandom(16).hex(),))
            # v2.1 kept one file per reservation. Count each as unknown spend.
            for legacy in sorted(folder.glob("reserved-*.json")):
                import review
                try:
                    key=review.parse(review.read(legacy)).get("request_sha256","")
                except (ValueError,OSError):
                    key=""
                db.execute("INSERT INTO entries(request_sha256,reserved,state,credits,utc) VALUES(?,?,?,?,?)",
                           (key,1,"unknown",None,_now()))
        case_id=db.execute("SELECT value FROM meta WHERE key='case_id'").fetchone()[0]
        settled={k for (k,) in db.execute("SELECT request_sha256 FROM entries WHERE state IN ('settled','unknown')")}
        guard(_rest_caches(folder)<=settled,"budget_history_inconsistent")
        mirror=None
        if registry is not None:
            mirror=_mirror(registry)
            mirror.execute("BEGIN IMMEDIATE")
            place=hashlib.sha256(str(run.resolve()).encode()).hexdigest()
            known=mirror.execute("SELECT case_id FROM cases WHERE place=?",(place,)).fetchone()
            if known is None:
                mirror.execute("INSERT INTO cases VALUES(?,?)",(place,case_id))
            if known is not None and known[0]!=case_id:
                mirror.rollback()
                raise Problem("budget_history_inconsistent")
            stored={kind:[r for (r,) in mirror.execute(
                "SELECT row FROM rows WHERE case_id=? AND kind=? ORDER BY id",(case_id,kind))]
                for kind in ("limit","entry")}
            local=_rows(db)
            # Every row the registry holds must still be in the case, unchanged except that an
            # open reservation may since have been settled or marked unknown.
            for kind in stored:
                if len(stored[kind])>len(local[kind]):
                    mirror.rollback()
                    raise Problem("budget_history_inconsistent")
                for old,new in zip(stored[kind],local[kind]):
                    a,b=json.loads(old),json.loads(new)
                    if a!=b and not (kind=="entry" and a[:3]==b[:3] and a[3]=="reserved"):
                        mirror.rollback()
                        raise Problem("budget_history_inconsistent")
        return db,mirror,case_id
    except BaseException:
        _close_all(db,mirror)
        raise


def _finish(db,mirror,case_id):
    try:
        if mirror is not None:
            _sync(mirror,case_id,db)
            mirror.commit()
        db.commit()
    finally:
        _close_all(db,mirror)


def approval_code(run,new_limit,registry=None):
    """The code an operator types to change the approved limit. It names the old and new limits."""
    db,mirror,case_id=_ledger(run,registry)
    try:
        old=summary(db)["approved"]
    finally:
        _close_all(db,mirror)
    return digest(["approve-budget",case_id,old,new_limit])[:16],old


def approve_budget(run,new_limit,code,registry=None):
    """v2.2 (I-19): the only way to set or change a case's approved credit limit."""
    guard(type(new_limit) is int and new_limit>0,"invalid_budget")
    expected,_=approval_code(run,new_limit,registry)
    guard(code==expected,"budget_change_needs_approval")
    db,mirror,case_id=_ledger(run,registry)
    try:
        old=summary(db)["approved"]
        guard(digest(["approve-budget",case_id,old,new_limit])[:16]==code,"budget_change_needs_approval")
        db.execute("INSERT INTO limits(approved,previous,utc) VALUES(?,?,?)",(new_limit,old,_now()))
        _finish(db,mirror,case_id)
    except BaseException:
        _close_all(db,mirror)
        raise
    return new_limit


def budget_state(run,registry=None):
    db,mirror,case_id=_ledger(run,registry)
    try:
        return summary(db)
    finally:
        _close_all(db,mirror)


def fetch(run,line,limit,approve,budget,registry=None):
    """v2.2 (I-19): a paid request is made only after an exclusive reservation in the case's
    budget ledger. The approved limit, reservations, settled spend and unknown spend are kept per
    case (and copied to the registry when one is given). A failed or unreported request keeps its
    reservation. The --budget value must equal the approved limit; raising it needs approve_budget.
    Any inconsistency, or a limit already used up, means no request is sent."""
    body,key,path=prepare(run,line,limit)
    if path.exists():
        return load(path,key,limit)
    guard(approve==key and type(budget) is int and budget>0,"missing_approval_or_budget")
    token=os.environ.get("CONTEXT_DEV_API_KEY","")
    guard(token.strip(),"missing_api_key")
    body2,key2,_=prepare(run,line,limit,online=True)
    guard(key2==key and body2==body,"changed_request")
    db,mirror,case_id=_ledger(run,registry)
    try:
        state=summary(db)
        if state["approved"] is None:
            # The first approved request also records the limit the operator stated with it.
            db.execute("INSERT INTO limits(approved,previous,utc) VALUES(?,?,?)",(budget,None,_now()))
            state["approved"]=budget
        guard(budget==state["approved"],"budget_change_needs_approval")
        guard(not db.execute("SELECT 1 FROM entries WHERE request_sha256=? AND state='reserved'",(key,)).fetchone(),
              "request_in_flight")
        guard(state["committed"]+1<=state["approved"],"case_budget_exhausted")
        entry=db.execute("INSERT INTO entries(request_sha256,reserved,state,credits,utc) VALUES(?,?,?,?,?)",
                         (key,1,"reserved",None,_now())).lastrowid
        _finish(db,mirror,case_id)
    except BaseException:
        _close_all(db,mirror)
        raise

    def settle(state,credits):
        # Only this reservation changes, so the full consistency check (which would see the new
        # cache before its entry is settled) is not repeated here.
        db=_open_budget(run/"scholar")
        mirror=None
        try:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE entries SET state=?, credits=? WHERE id=? AND state='reserved'",
                       (state,credits,entry))
            mirror=_mirror(registry) if registry is not None else None
            if mirror is not None:
                mirror.execute("BEGIN IMMEDIATE")
        except BaseException:
            _close_all(db,mirror)
            raise
        _finish(db,mirror,case_id)

    try:
        response=post(body,token)
    except Exception:
        settle("unknown",None)  # the provider may have charged; the reservation stays counted
        raise
    try:
        record=cache(run,line,limit,dict(body,response=response),"rest")
    except Exception:
        settle("unknown",None)
        raise
    credits=record["credits_used"]
    settle("settled" if credits is not None else "unknown",credits)
    return record


def trace(run,line,limit,purpose):
    guard(purpose in PURPOSES,"invalid_purpose")
    _,key,path=prepare(run,line,limit)
    record=load(path,key,limit)
    link=dict(line=line,limit=limit,purpose=purpose,sha256=digest(record))
    return link,record


DOI_IN_PATH=re.compile(r"(?<![\w.])10\.\d{4,9}/[^\s?#]+")


def _arxiv(value):
    m=re.fullmatch(r"(.+?)(v\d+)?",value)
    return m.group(1),m.group(2)


def _same_id(kind,expected,value):
    """match, version_mismatch or mismatch for one identifier scheme."""
    value=value.casefold().rstrip("/")
    expected=expected.casefold().rstrip("/")
    if kind=="arxiv":
        (base,version),(want,pinned)=_arxiv(value),_arxiv(expected)
        if base!=want:
            return "mismatch"
        # A missing version on either side claims nothing (audit B-50): a record that does not pin a
        # version (the warning arxiv_version_unpinned stays) is compatible with any version; two
        # different explicit versions are a version mismatch.
        return "match" if version is None or pinned is None or version==pinned else "version_mismatch"
    return "match" if value==expected else "mismatch"


def compare(row,record):
    """v2.2 (I-21): the candidate ID check and the URL check, reported separately.

    id:  match, mismatch, version_mismatch or unknown (the record states no identifier).
    url: match or mismatch when the result URL encodes an identifier (doi.org, arXiv, PubMed,
         OpenAlex or a DOI in a publisher path); same_page when it is the record's own page;
         unverified when the page cannot show which paper it is. Unverified is not a mismatch."""
    from privacy import normalized
    from metadata_check import _url_id, _add, FORMATS
    out=dict(title=normalized(row["title"])==normalized(record["title"]),id="unknown",url="unverified")
    expected={}
    for key in FORMATS:
        if key in record:
            _add(expected,key,str(record[key]) if key=="pmid" else record[key])
    kind,target=_url_id(record["url"])
    if kind and kind not in expected:
        if not re.fullmatch(FORMATS[kind],target.casefold()):
            return dict(out,id="mismatch",url="mismatch")
        expected[kind]=target
    ident=row["id"].casefold()
    scheme,_,supplied=ident.partition(":")
    if scheme in expected:
        out["id"]=(_same_id(scheme,expected[scheme],supplied)
                   if re.fullmatch(FORMATS[scheme],supplied) else "mismatch")
    elif expected:
        out["id"]="mismatch"
    provider,actual=_url_id(row["url"])
    if row["url"].split("#")[0]==record["url"].split("#")[0]:
        out["url"]="same_page"
    if provider in expected:
        out["url"]=_same_id(provider,expected[provider],actual)
    elif provider is None and "doi" in expected:
        from urllib.parse import unquote, urlsplit as split
        found=DOI_IN_PATH.findall(unquote(split(row["url"]).path))
        if found:
            out["url"]=_same_id("doi",expected["doi"],found[-1])
    if scheme=="arxiv" and provider=="arxiv" and out["id"]=="match" and out["url"]=="match":
        # The candidate's own identifier and link name two explicit versions of one arXiv paper (audit B-55).
        # Both match the record (a record without a version is compatible with every version), but
        # together they contradict each other: the link is not the identifier's version. When the record
        # pins a version, the pair that disagrees with it is already reported by id or url.
        (base_id,version_id),(base_link,version_link)=_arxiv(supplied),_arxiv(actual.casefold().rstrip("/"))
        if base_id==base_link and version_id and version_link and version_id!=version_link:
            out["url"]="version_mismatch"
    return out


def same_paper(row,record):
    """The row is the record's paper: same title and identifier, and a URL that does not name
    another paper. A publisher page that cannot show the paper leaves the URL unverified."""
    result=compare(row,record)
    if not result["title"]:
        return False
    if result["id"]=="unknown":
        return result["url"]=="same_page"
    return result["id"]=="match" and result["url"] in ("match","same_page","unverified")


def url_conflict(row,record):
    """The identifier matches but the URL names another paper or version."""
    result=compare(row,record)
    return (result["title"] and result["id"]=="match"
            and result["url"] in ("mismatch","version_mismatch"))


def audit(run,record):
    links=record.get("searches")
    if not links:
        return {"status":"missing"}
    guard(isinstance(links,list),"bad_search_links")
    roles=set()
    matching=0
    request_ids=set()
    terms=set()
    details=[]
    conflicts=0
    url_states=[]
    for link in links:
        guard(isinstance(link,dict),"bad_link")
        ref,entry=trace(run,link["line"],link["limit"],link["purpose"])
        guard(ref==link and entry["request_sha256"] not in request_ids,"stale_or_duplicate_cache")
        request_ids.add(entry["request_sha256"])
        body,_,_=prepare(run,link["line"],link["limit"])
        from privacy import canonical_query
        query=canonical_query(body["query"])
        guard(query not in terms,"duplicate_query")
        terms.add(query)
        roles.add(link["purpose"])
        rows=entry["result"]["data"]
        hits=[row for row in rows if same_paper(row,record)]
        found=bool(hits)
        matching+=int(found)
        conflicts+=sum(url_conflict(row,record) for row in rows)
        url_states.extend(compare(row,record)["url"] for row in hits)
        details.append(dict(line=link["line"], purpose=link["purpose"], method=entry["method"],
                            candidates=len(rows), matched=found, has_more=entry["result"]["has_more"],
                            credits_used=entry["credits_used"], request_sha256=entry["request_sha256"],
                            id_check="match" if found else "not_found",
                            url_check=sorted({compare(row,record)["url"] for row in hits})))
    guard(matching or conflicts,"paper_not_in_results")
    return dict(status="matched",purposes=sorted(roles),searches=len(links),matches=matching,
                details=details,url_conflicts=conflicts,
                url_verified=any(u in ("match","same_page") for u in url_states))


def main():
    import review
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["plan","ingest","fetch","trace","budget","show"])
    parser.add_argument("run",type=Path)
    parser.add_argument("--line",type=int)
    parser.add_argument("--limit",type=int,default=5)
    parser.add_argument("--purpose",choices=PURPOSES)
    parser.add_argument("--budget",type=int,default=0)
    parser.add_argument("--approve")
    parser.add_argument("--snippet",action="store_true",
                        help="show: also show each snippet (sanitized, as untrusted data)")
    parser.add_argument("--registry",type=Path,help="outside record of the case budget "
                        "(default: the study registry folder)")
    parser.add_argument("--no-registry",action="store_true")
    args=parser.parse_args()
    import study
    registry=None if args.no_registry else (args.registry or study.default_registry())
    try:
        if args.action=="budget":
            # v2.2 (I-19): show the case budget, or change the approved limit with the code shown.
            if args.budget and args.approve:
                approve_budget(args.run,args.budget,args.approve,registry)
            elif args.budget:
                code,old=approval_code(args.run,args.budget,registry)
                print(json.dumps(dict(current=old,requested=args.budget,approval_code=code)))
                return 0
            print(json.dumps(budget_state(args.run,registry)))
            return 0
        if args.action=="show":
            # r4: the only command that prints text written by others. It prints sanitized,
            # truncated JSON marked as untrusted, and changes nothing.
            import untrusted
            guard(args.line is not None,"missing_line_or_purpose")
            _,key,path=prepare(args.run,args.line,args.limit)
            record=load(path,key,args.limit)
            print(json.dumps(untrusted.view(record["result"]["data"],args.snippet)))
            return 0
        guard(args.line is not None and args.purpose is not None,"missing_line_or_purpose")
        run,line,limit=args.run,args.line,args.limit
        _,key,path=prepare(run,line,limit)
        if args.action=="plan":
            if not path.exists():
                prepare(run,line,limit,online=True)
            print(json.dumps(dict(request_sha256=key,cached=path.exists(),
                                  estimated_max_credits=int(not path.exists()))))
            return 0
        if args.action=="ingest":
            raw=sys.stdin.buffer.read(4_000_001)
            guard(len(raw)<=4_000_000,"input_too_large")
            cache(run,line,limit,review.parse(raw.decode("utf-8-sig")),"import")
        elif args.action=="fetch":
            fetch(run,line,limit,args.approve,args.budget,registry)
        link,record=trace(run,line,limit,args.purpose)
        # r4: metadata only. No title, snippet, URL or cache path is printed; `show` prints
        # sanitized fields on request. untrusted_flags counts papers whose text matched a pattern.
        import untrusted
        print(json.dumps(dict(link=link,papers=len(record["result"]["data"]),
                        has_more=record["result"]["has_more"],cache_id=key[:16],
                        method=record["method"],credits_used=record["credits_used"],
                        untrusted_flags=untrusted.flagged_count(record["result"]["data"]))))
        return 0
    except (Problem,review.Invalid) as exc:
        print(json.dumps({"errors":[str(exc)]}))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError,ImportError,
            __import__("sqlite3").Error):
        print(json.dumps({"errors":["invalid_input_or_transport_error"]}))
    return 1


if __name__=="__main__":
    sys.exit(main())
