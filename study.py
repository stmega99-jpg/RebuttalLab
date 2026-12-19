"""Local exploratory and preregistered analysis. No network or raw log exports."""
import argparse
from collections import Counter
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import sys

import cluster
import wildchat as wc


def encoded(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def fingerprint(obj):
    return hashlib.sha256(encoded(obj)).hexdigest()


def require(condition,message):
    if not condition:
        raise wc.InputError(message)


def bucket(key,seed,percent):
    value=int(fingerprint([seed,key]),16)
    return "explore" if value*100 < percent*(1<<256) else "confirm"


def validate(plan):
    required={"dataset_version","seed","explore_percent","terms","groups","hypothesis","sampling_limits"}
    optional={"language","turn_language","match","followup","exact_turn","after_reply","repetitions",
              "deduplicate"}
    require(isinstance(plan,dict) and required<=plan.keys()<=required|optional,"Invalid study fields")
    for name in ("dataset_version","hypothesis","sampling_limits","language","turn_language"):
        if name in plan:
            require(isinstance(plan[name],str) and plan[name].strip(),"Empty or invalid text field")
    for name,low,high in (("seed",0,2**63-1),("explore_percent",1,99),
                          ("repetitions",1000,20000),("exact_turn",1,1000000)):
        if name in plan:
            require(type(plan[name]) is int and low<=plan[name]<=high,"Invalid numeric setting")
    require(all(type(plan.get(k,False)) is bool for k in ("after_reply","followup","deduplicate"))
            and not (plan.get("followup") and "exact_turn" in plan),"Invalid turn selection")
    terms=plan["terms"]
    require(isinstance(terms,list) and terms and all(isinstance(t,str) and t.strip() for t in terms),
            "Expected nonempty terms")
    groups=plan["groups"]
    require(isinstance(groups,list) and len(groups) in (1,2),"Expected one or two groups")
    for g in groups:
        require(isinstance(g,dict) and g.keys()<={"model","from","until"} and
                all(isinstance(x,str) and x.strip() for x in g.values()),"Invalid group")
        for key in ("from","until"):
            if key in g:
                require(date.fromisoformat(g[key]).isoformat()==g[key],"Use ISO dates")
        if "from" in g and "until" in g:
            require(g["from"]<g["until"],"Empty date range")
    if len(groups)==2:
        a,b=groups
        require(("model" in a and "model" in b and a["model"]!=b["model"])
                or any("until" in x and "from" in y and x["until"]<=y["from"]
                       for x,y in ((a,b),(b,a))),"Overlapping groups")
    mode=plan.get("match","word")
    return wc.matcher(terms if mode=="regex" else list(map(wc.norm,terms)),mode)


def in_group(row,g):
    if "model" in g and row.get("model")!=g["model"]:
        return False
    if "from" in g or "until" in g:
        stamp=row.get("timestamp")
        if isinstance(stamp,str):
            stamp=datetime.fromisoformat(stamp)
        require(isinstance(stamp,datetime),"Invalid timestamp")
        if stamp.tzinfo:
            stamp=stamp.astimezone(timezone.utc)
        day=stamp.date().isoformat()
        return ("from" not in g or day>=g["from"]) and ("until" not in g or day<g["until"])
    return True


def _diagnostics(data):
    """Rebuild the compressed cluster statistics and all length diagnostics."""
    summary=cluster.summarize(data["histogram"],data["group_count"],data["seed"],data["repetitions"])
    totals=data["group_totals"]
    require(isinstance(totals,list) and len(totals)==len(summary["groups"]),"Invalid group totals")
    lengths=[]
    for t,g in zip(totals,summary["groups"]):
        require(all(type(t[k]) is int and t[k]>=0 for k in ("turns","matched_turns","rows"))
                and t["rows"]>=g["eligible"],"Invalid turn counts")
        lengths.append(wc._checked_lengths(t["by_length"],g["eligible"],g["matched"],
                                           t["turns"],t["matched_turns"]))
        rate=t["matched_turns"]/t["turns"] if t["turns"] else None
        require(t["fraction_turns"]==rate,"Inconsistent turn rate")
    require(sum(t["rows"]-g["eligible"] for t,g in zip(totals,summary["groups"]))==data["no_text"],
            "Invalid no-text count")
    warnings=wc._warnings(data)
    included=sum(t["rows"] for t in totals)+data["timeout_rows"]+data["duplicate_rows"]+data["outside_split"]
    require(all(data[k]<=included for k in wc.DEDUP_COUNTS)
            and data["dedup_missing_timestamp_rows"]+data["dedup_ambiguous_timestamp_rows"]<=included,
            "Invalid metadata count")
    comparison=dict(status="single_group",common_lengths=0,same_distribution=False,
                    standardized_difference=None,turn_difference=None)
    if len(lengths)==2:
        a,b=lengths
        common=sorted(a.keys()&b.keys())
        na,nb=(g["eligible"] for g in summary["groups"])
        same=bool(common) and a.keys()==b.keys() and all(
            a[j]["eligible"]*nb==b[j]["eligible"]*na for j in common)
        comparison.update(common_lengths=len(common),same_distribution=same,
                          status="no_common_length" if not common else (
                              "full_overlap" if a.keys()==b.keys() else "partial_overlap"))
        if na and nb:
            comparison["turn_difference"]=totals[0]["fraction_turns"]-totals[1]["fraction_turns"]
        if common:
            # Standardize both groups to the pooled distribution over shared lengths.
            weights={j:a[j]["eligible"]+b[j]["eligible"] for j in common}
            comparison["standardized_difference"]=math.fsum(
                weights[j]*(a[j]["matched"]/a[j]["eligible"]-b[j]["matched"]/b[j]["eligible"])
                for j in common)/sum(weights.values())
        if not same:
            warnings.append("unequal_length_distribution")
            summary.update(difference_ci95=None,difference_status="unequal_length_distribution")
            if summary["interval_status"]=="estimated":
                summary["interval_status"]="unequal_length_distribution"
    if any(g["interval_status"] in ("concentrated_clusters","influential_cluster")
           for g in summary["groups"]):
        warnings.append("clusters_concentrated")
    if summary["interval_status"]!="estimated":
        warnings.append("interval_withheld")
    if any(g["ci95"] is not None for g in summary["groups"]):
        warnings.append("nominal_coverage_unverified")
    return summary,comparison,warnings


def checked_summary(data):
    summary,comparison,warnings=_diagnostics(data)
    require(encoded(comparison)==encoded(data["length_comparison"]) and warnings==data["warnings"],
            "Invalid length comparison or warnings")
    return summary


def scan(paths,plan,phase):
    import numpy
    require(phase in ("explore","confirm"),"Invalid phase")
    matches=validate(plan)
    groups=plan["groups"]
    deduplicate=plan.get("deduplicate",True)
    extra=[]
    if any("model" in g for g in groups):
        extra.append("model")
    if any("from" in g or "until" in g for g in groups):
        extra.append("timestamp")
    files,seen,counts=[],set(),{}
    lengths=[{} for _ in groups]
    report=dict(kind="cluster_study",phase=phase,files=files,plan_sha256=fingerprint(plan),
                seed=plan["seed"],explore_percent=plan["explore_percent"],
                repetitions=plan.get("repetitions",2000),numpy=numpy.__version__,
                group_count=len(groups),duplicate_rows=0,outside_split=0,
                deduplicate=deduplicate,dedup_key="event" if deduplicate else "none",
                **dict.fromkeys(wc.DEDUP_COUNTS,0),timeout_rows=0,
                match_mode="any_nfkc_casefold_"+plan.get("match","word"),
                group_totals=[dict(rows=0,turns=0,matched_turns=0) for _ in groups],
                outside_groups=0,no_text=0,unknown_language=0,excluded_language=0)
    for file_id,line,row in wc._scan_inputs(paths,files,"language" in plan,extra,True):
        require(isinstance(row,dict),"Invalid row")
        if "language" in plan:
            label=row.get("language")
            if not isinstance(label,str) or not label.strip():
                report["unknown_language"]+=1
                continue
            if wc.norm(label)!=wc.norm(plan["language"]):
                report["excluded_language"]+=1
                continue
        i=next((i for i,g in enumerate(groups) if in_group(row,g)),None)
        if i is None:
            report["outside_groups"]+=1
            continue
        ip=row.get("hashed_ip")
        require(isinstance(ip,str) and ip.strip() and ip==ip.strip(),"Study requires nonempty hashed_ip")
        location=f"input {file_id}, row {line}"
        if deduplicate and wc.deduplicate_row(row,location,seen,report):
            report["duplicate_rows"]+=1
            continue
        if bucket(ip,plan["seed"],plan["explore_percent"])!=phase:
            report["outside_split"]+=1
            continue
        try:
            n,k=wc._classify(row.get("conversation"),"user",plan.get("followup",False),
                             matches,location,plan.get("exact_turn"),
                             plan.get("after_reply",False),plan.get("turn_language"))
        except wc.MatchTimeout:
            report["timeout_rows"]+=1
            continue
        totals=report["group_totals"][i]
        totals["rows"]+=1
        totals["turns"]+=n
        totals["matched_turns"]+=k
        if not n:
            report["no_text"]+=1
            continue
        wc._record_length(lengths[i],n,k)
        cells=counts.setdefault(ip,[0]*(2*len(groups)))
        cells[2*i]+=int(k>0)
        cells[2*i+1]+=1
    histogram=Counter(map(tuple,counts.values()))
    report["histogram"]=[[*k,v] for k,v in sorted(histogram.items())]
    for t,by_length in zip(report["group_totals"],lengths):
        t.update(by_length=[by_length[n] for n in sorted(by_length)],
                 fraction_turns=t["matched_turns"]/t["turns"] if t["turns"] else None)
    report["summary"],report["length_comparison"],report["warnings"]=_diagnostics(report)
    return report


GENESIS="0"*64
REGISTRY_FILE="registry.sqlite3"


def row_sha256(record):
    """Hash of one ledger row as stored. The next row repeats it (v2.2, I-01)."""
    return hashlib.sha256(encoded(record)).hexdigest()


def check_chain(rows):
    """True for a v2.2 hash chain, False for a legacy (v2.1) ledger; raise when a chain is broken.

    A chain only shows that rows were not edited one at a time. Rewriting every row is detected
    only by an anchor kept elsewhere (the registry or a registration receipt)."""
    if rows and all("prev_sha256" not in r for r in rows):
        return False
    previous=GENESIS
    for seq,row in enumerate(rows,1):
        require(row.get("seq")==seq and row.get("prev_sha256")==previous,"Ledger history was changed")
        require(row.get("study_id")==rows[0].get("study_id")
                and row.get("workspace_id")==rows[0].get("workspace_id"),"Ledger history was changed")
        previous=row_sha256(row)
    return True


def study_id(plan,files):
    """One study = one dataset revision and one set of input files, whatever the workspace."""
    return fingerprint([plan["dataset_version"],sorted(files)])


def default_registry():
    """Outside any workspace, so deleting or restoring a workspace does not erase its history."""
    import os
    return Path(os.environ.get("REBUTTALLAB_REGISTRY") or Path.home()/".rebuttallab"/"registry")


def registry_entries(registry,study):
    """Read-only list of registry rows for one study, or None when there is no registry."""
    path=Path(registry)/REGISTRY_FILE
    if not path.is_file() or path.is_symlink():
        return None
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        return [json.loads(r[0]) for r in db.execute(
            "SELECT record FROM entries WHERE study_id=? ORDER BY id",(study,))]
    finally:
        db.close()


def _digests(paths):
    files=[]
    for path in paths:
        with path.open("rb") as f:
            files.append(hashlib.file_digest(f,"sha256").hexdigest())
    return files


def overlap(paths,plan,explorations):
    """Count confirmation units that an exploration under another split could have seen (I-02).

    Only counts are returned, never unit IDs. ``explorations`` are (seed, explore_percent) pairs."""
    validate(plan)
    units=set()
    for _,_,row in wc._scan_inputs(list(map(Path,paths)),[],"language" in plan,
                                   [k for k in ("model","timestamp")],True):
        require(isinstance(row,dict),"Invalid row")
        if "language" in plan and (not isinstance(row.get("language"),str)
                                   or wc.norm(row["language"])!=wc.norm(plan["language"])):
            continue
        if not any(in_group(row,g) for g in plan["groups"]):
            continue
        ip=row.get("hashed_ip")
        require(isinstance(ip,str) and ip.strip() and ip==ip.strip(),"Study requires nonempty hashed_ip")
        if bucket(ip,plan["seed"],plan["explore_percent"])=="confirm":
            units.add(ip)
    seen=set()
    for seed,percent in set(explorations):
        if (seed,percent)!=(plan["seed"],plan["explore_percent"]):
            seen.update(ip for ip in units if bucket(ip,seed,percent)=="explore")
    return len(units),len(seen)


def execute(paths,plan,phase,workspace,registry=None):
    """Append each successful operation in the same transaction as checking its lock.

    v2.2: rows form a hash chain, and with a registry (a folder outside the workspace) each row is
    also recorded there, so a deleted or restored workspace cannot hide earlier runs (I-01, I-03).
    Without a registry the history is local only and replay says so."""
    require(phase in ("explore","register","confirm"),"Invalid phase")
    validate(plan)
    paths=list(map(Path,paths))
    require(paths,"No input files")
    workspace=Path(workspace)
    workspace.mkdir(parents=True,exist_ok=True)
    reg=None
    if registry is not None:
        registry=Path(registry)
        require(not registry.resolve().is_relative_to(workspace.resolve())
                and not workspace.resolve().is_relative_to(registry.resolve()),
                "Keep the registry outside the workspace")
        registry.mkdir(parents=True,exist_ok=True)
        require(not (registry/REGISTRY_FILE).is_symlink(),"Invalid registry")
        reg=sqlite3.connect(registry/REGISTRY_FILE)
    db=sqlite3.connect(workspace/"history.sqlite3")
    try:
        if reg is not None:
            reg.execute("CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, study_id TEXT NOT NULL, "
                        "record TEXT NOT NULL)")
            reg.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, record TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("BEGIN IMMEDIATE")
        code=fingerprint([hashlib.sha256(Path(mod.__file__).read_bytes()).hexdigest()
                          for mod in (wc,cluster,sys.modules[__name__])])
        settings=fingerprint([plan["dataset_version"],plan["seed"],plan["explore_percent"],code])
        previous=[json.loads(r[0]) for r in db.execute("SELECT record FROM events ORDER BY id")]
        require(not previous or check_chain(previous),
                "Legacy ledger without a hash chain; use a new workspace for v2.2")
        if previous:
            require(previous[0]["settings"]==settings,"Dataset revision, split or code changed")
        found=db.execute("SELECT value FROM meta WHERE key='workspace_id'").fetchone()
        if found:
            workspace_id=found[0]
        else:
            require(not previous,"Ledger history was changed")
            import secrets
            workspace_id=secrets.token_hex(16)
            db.execute("INSERT INTO meta(key,value) VALUES ('workspace_id',?)",(workspace_id,))
        current=study_id(plan,_digests(paths))
        if previous:
            require(previous[0]["study_id"]==current,"Input content or file order changed")
        if reg is not None:
            entries=[json.loads(r[0]) for r in reg.execute(
                "SELECT record FROM entries WHERE study_id=? ORDER BY id",(current,))]
            mine=[e["row_sha256"] for e in entries if e["workspace_id"]==workspace_id]
            require(mine==[row_sha256(r) for r in previous],
                    "Workspace history does not match the registry (deleted, restored or edited)")
            elsewhere=next((e for e in entries if e["phase"]=="register" and e["workspace_id"]!=workspace_id),None)
            require(elsewhere is None,"This study is already registered in another workspace")
        registered=next((r for r in previous if r["phase"]=="register"),None)
        if phase=="confirm":
            require(registered and registered["plan_sha256"]==fingerprint(plan),
                    "Register this plan before confirmation; registered plans are fixed")
        else:
            require(not registered,"Registration already closed exploration")
        if phase=="register":
            files=_digests(paths)
            require(len(set(files))==len(files),"Duplicate input contents")
            result=dict(phase=phase,plan_sha256=fingerprint(plan))
        else:
            result=scan(paths,plan,phase)
            files=[f["sha256"] for f in result["files"]]
            require(len(set(files))==len(files),"Duplicate input contents")
        if previous:
            require(previous[0]["files"]==files,"Input content or file order changed")
        if phase!="register":
            result["code_sha256"]=code
            result["registration"]=registered
            result["execution"]=len(previous)+1
        event=dict(time=datetime.now(timezone.utc).isoformat(),settings=settings,files=files,
                   terms_sha256=fingerprint(plan["terms"]),seed=plan["seed"],
                   explore_percent=plan["explore_percent"],
                   phase=phase,plan_sha256=fingerprint(plan),code_sha256=code,
                   output_sha256=fingerprint(result),summary=result.get("summary"),
                   seq=len(previous)+1,prev_sha256=row_sha256(previous[-1]) if previous else GENESIS,
                   study_id=current,workspace_id=workspace_id)
        db.execute("INSERT INTO events(record) VALUES (?)",(encoded(event).decode(),))
        if reg is not None:
            # The registry is committed first: a crash in between leaves a mismatch that stops
            # the next run instead of a row the registry never saw.
            entry=dict(workspace_id=workspace_id,seq=event["seq"],row_sha256=row_sha256(event),
                       phase=phase,seed=plan["seed"],explore_percent=plan["explore_percent"],
                       plan_sha256=event["plan_sha256"],time=event["time"])
            reg.execute("INSERT INTO entries(study_id,record) VALUES (?,?)",(current,encoded(entry).decode()))
            reg.commit()
        db.commit()
        if phase!="register":
            result["output_sha256"]=event["output_sha256"]
        else:
            # Keep this hash somewhere you do not control alone (a preregistration form, a mail to a
            # coauthor). Replay compares it with the ledger (registration_sha256 in the manifest).
            result=dict(result,registration_sha256=row_sha256(event),
                        registry="recorded" if reg is not None else "none")
        return result
    finally:
        db.close()
        if reg is not None:
            reg.close()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase",choices=["explore","register","confirm","history"])
    cli.add_argument("workspace",type=Path)
    cli.add_argument("plan",type=Path,nargs="?")
    cli.add_argument("files",type=Path,nargs="*")
    cli.add_argument("--save",type=Path,help="Write JSON exclusively to a new local file")
    cli.add_argument("--registry",type=Path,help="Registry folder outside the workspace "
                     "(default: $REBUTTALLAB_REGISTRY or ~/.rebuttallab/registry)")
    cli.add_argument("--no-registry",action="store_true",help="Local ledger only (replay reports it)")
    args=cli.parse_args()
    try:
        require(args.save is None or not args.save.exists(),"Output already exists")
        if args.phase=="history":
            path=args.workspace/"history.sqlite3"
            require(path.is_file(),"No history")
            db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
            try:
                result=[json.loads(r[0]) for r in db.execute("SELECT record FROM events ORDER BY id")]
            finally:
                db.close()
        else:
            require(args.plan is not None,"Missing plan")
            plan=json.loads(args.plan.read_text(encoding="utf-8-sig"),object_pairs_hook=wc._unique_fields)
            registry=None if args.no_registry else (args.registry or default_registry())
            result=execute(args.files,plan,args.phase,args.workspace,registry)
        if args.save:
            with args.save.open("x",encoding="utf-8",newline="\n") as f:
                f.write(json.dumps(result,allow_nan=False,indent=2)+"\n")
            print(json.dumps({"saved":True,"phase":args.phase}))
        else:
            print(json.dumps(result,allow_nan=False,indent=2))
    except wc.InputError as exc:
        cli.error(str(exc))
    except (OSError,ValueError,TypeError,sqlite3.Error,OverflowError,ImportError,RecursionError):
        cli.error("Could not validate study inputs or workspace")


if __name__=="__main__":
    main()
