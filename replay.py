"""Read an explicitly selected private replay manifest. Never execute a study or write a ledger."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path

import stats_check
import study
import wildchat


def require(ok):
    if not ok:
        raise ValueError("invalid replay")


def load(data):
    return json.loads(data, object_pairs_hook=wildchat._unique_fields)


def manifest(path):
    if path is None:
        return {}
    require(path.is_file() and not path.is_symlink())
    items=load(path.read_bytes())
    require(isinstance(items,dict) and items)
    require(all(re.fullmatch(r"S[1-9]\d*",key) and isinstance(value,dict)
                for key,value in items.items()))
    return items


def member(root, name, extensions):
    """Only local regular files below the explicitly selected manifest directory."""
    require(isinstance(name,str) and not re.search(r"[:\\\x00]",name))
    root=root.resolve()
    path=root
    for part in name.split("/"):
        require(part not in ("",".","..") and not part.endswith((" ",".")))
        path=path/part
        require(not path.is_symlink() and not getattr(path,"is_junction",lambda:False)())
    require(path.suffix.lower() in extensions and path.is_file() and path.resolve().is_relative_to(root))
    return path


def events(path):
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        require(db.execute("SELECT type FROM sqlite_master WHERE name='events'").fetchone()==("table",))
        items=[]
        for index,raw in db.execute("SELECT id,record FROM events ORDER BY id"):
            row=load(raw)
            require(index==len(items)+1 and row["phase"] in ("explore","register","confirm"))
            items.append(row)
        require(items)
        return items
    finally:
        db.close()


class AnchorMismatch(ValueError):
    """The ledger differs from a record kept outside it (registry or registration receipt)."""


def verify_study(raw, plan, paths, ledgers, registry=None, receipt=None):
    phase=raw["phase"]
    require(phase in ("explore","confirm"))
    execution=raw["execution"]
    require(type(execution) is int and execution>0)
    code=study.fingerprint([hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
                            for m in (wildchat,study.cluster,study)])
    settings=study.fingerprint([plan["dataset_version"],plan["seed"],plan["explore_percent"],code])
    files=[item["sha256"] for item in raw["files"]]
    require(len(files)==len(paths) and len(set(files))==len(files))
    history=events(ledgers[0])
    require(execution<=len(history))
    try:
        chained=study.check_chain(history)
    except ValueError:
        require(False)
    registration=None
    for row in history:
        require(row["files"]==files and row["settings"]==settings and row["code_sha256"]==code
                and row["seed"]==plan["seed"] and row["explore_percent"]==plan["explore_percent"])
        if row is history[execution-1] or (phase=="confirm" and row["phase"]!="explore"):
            require(row["terms_sha256"]==study.fingerprint(plan["terms"]))
        if row["phase"]=="register":
            require(registration is None and row["output_sha256"]==study.fingerprint(
                dict(phase="register",plan_sha256=row["plan_sha256"])))
            registration=row
        elif row["phase"]=="confirm":
            require(registration is not None and registration["plan_sha256"]==row["plan_sha256"])
        else:
            require(registration is None)
    event=history[execution-1]
    require(event["phase"]==phase and event["plan_sha256"]==study.fingerprint(plan)
            and event["output_sha256"]==raw["output_sha256"] and event["summary"]==raw["summary"])
    if phase=="confirm":
        require(registration and registration==raw["registration"])
    rebuilt=study.scan(paths,plan,phase)
    rebuilt.update(code_sha256=code,execution=execution,
                   registration=registration if phase=="confirm" else None)
    rebuilt["output_sha256"]=study.fingerprint(rebuilt)
    require(study.encoded(rebuilt)==study.encoded(raw))
    # Report only hashes and counts. Different input orders still count as reuse.
    related=[]
    for ledger in [history]+[events(p) for p in ledgers[1:]]:
        if ledger is not history:
            try:
                study.check_chain(ledger)
            except ValueError:
                require(False)
        related.extend(r for r in ledger if sorted(r["files"])==sorted(files))
    # v2.2 anchors (I-01, I-03): a registry outside the workspace and a registration receipt.
    anchors, anchor_missing = [], False
    sid = history[0].get("study_id")
    if registry is not None and chained:
        entries = study.registry_entries(registry, sid)
        mine = [e for e in entries or [] if e["workspace_id"] == history[0]["workspace_id"]]
        if mine:
            if [e["row_sha256"] for e in mine] != [study.row_sha256(r) for r in history]:
                raise AnchorMismatch("ledger_anchor_mismatch")
            anchors.append("registry")
            # Runs in other workspaces (deleted or never listed) still count as history.
            known = {(r.get("workspace_id"), r.get("seq")) for r in related}
            for e in entries:
                if (e["workspace_id"], e["seq"]) not in known:
                    related.append(dict(e, files=files, code_sha256=None, source="registry"))
        else:
            anchor_missing = True
    if receipt is not None:
        reg_rows = [r for r in history if r["phase"] == "register"]
        if not chained or not reg_rows or study.row_sha256(reg_rows[0]) != receipt:
            raise AnchorMismatch("ledger_anchor_mismatch")
        anchors.append("receipt")
    explorations=[r for r in related if r["phase"]=="explore"]
    alternate=sum(r["seed"]!=plan["seed"] or r["explore_percent"]!=plan["explore_percent"]
                  or (r["code_sha256"] is not None and r["code_sha256"]!=code) for r in explorations)
    units, seen = (study.overlap(paths, plan, [(r["seed"], r["explore_percent"]) for r in explorations])
                   if phase == "confirm" else (None, None))
    return dict(status="ledger_replayed",phase=phase,execution=execution,
                ledgers_checked=len(ledgers),registrations=sum(r["phase"]=="register" for r in related),
                confirmations=sum(r["phase"]=="confirm" for r in related),
                explorations=len(explorations),other_split_explorations=alternate,
                plans=len({r["plan_sha256"] for r in related}),
                chained=chained, anchor="+".join(anchors) or "none", anchor_missing=anchor_missing,
                confirm_units=units, overlap_units=seen,
                overlap_known=("registry" in anchors) if phase == "confirm" else None,
                history_sha256=study.fingerprint(related),event_sha256=study.fingerprint(event))


def verify_stats(raw,plan,paths):
    """Rebuild independent group or paired cells from one binary observation per unit."""
    require({"family","comparisons","planned_count"}<=set(plan)<={"family","comparisons","planned_count","scope"})
    definitions=plan["comparisons"]
    require(isinstance(definitions,list) and definitions)
    counts={}
    for row in definitions:
        require(set(row)=={"id","basis"} and row["id"] not in counts)
        require(row["basis"] in stats_check.DESIGNS)
        counts[row["id"]]=dict(row,pairs=[0]*4) if row["basis"]=="paired" else dict(row,a=[0,0],b=[0,0])
    seen=set()
    digests=[]
    for path in paths:
        h=hashlib.sha256()
        with path.open("rb") as f:
            for line in f:
                h.update(line)
                if not line.strip():
                    continue
                obs=load(line)
                unit=obs["unit"]
                require(isinstance(unit,str) and unit.strip() and unit==unit.strip())
                key=(obs["id"],unit)
                require(key not in seen)
                seen.add(key)
                row=counts[obs["id"]]
                if "pairs" in row:
                    require(set(obs)=={"id","unit","a","b"} and
                            all(type(obs[k]) is bool for k in ("a","b")))
                    row["pairs"][3-2*obs["a"]-obs["b"]]+=1
                else:
                    require(set(obs)=={"id","unit","group","hit"} and
                            obs["group"] in ("a","b") and type(obs["hit"]) is bool)
                    cell=row[obs["group"]]
                    cell[0]+=int(obs["hit"])
                    cell[1]+=1
        digests.append(h.hexdigest())
    rebuilt=stats_check.analyze(plan|{"comparisons":list(counts.values())})
    require(study.encoded(rebuilt)==study.encoded(raw))
    return dict(status="observations_replayed",input_sha256=study.fingerprint(digests))


def verify(root, spec, raw):
    require(isinstance(spec.get("files"),list) and spec["files"])
    plan=load(member(root,spec["plan"],{".json"}).read_bytes())
    require(isinstance(plan,dict))
    stats="comparisons" in raw
    extensions={".jsonl"} if stats else {".parquet",".jsonl"}
    files=[member(root,n,extensions) for n in spec["files"]]
    require(len(set(files))==len(files))
    if raw.get("kind")=="cluster_study":
        require({"plan","files","ledgers"}<=set(spec)<={"plan","files","ledgers","registry","registration_sha256"}
                and isinstance(spec["ledgers"],list))
        ledgers=[member(root,n,{".sqlite3"}) for n in spec["ledgers"]]
        require(ledgers and len(set(ledgers))==len(ledgers))
        registry=None
        if "registry" in spec:
            # The registry lives outside the case and the workspace, so it may be an absolute path.
            require(isinstance(spec["registry"],str) and spec["registry"].strip())
            registry=Path(spec["registry"])
            registry=registry if registry.is_absolute() else root/registry
            require(registry.is_dir() and not registry.is_symlink())
        receipt=spec.get("registration_sha256")
        require(receipt is None or (isinstance(receipt,str) and re.fullmatch("[0-9a-f]{64}",receipt)))
        report=verify_study(raw,plan,files,ledgers,registry,receipt)
    else:
        require(set(spec)=={"plan","files"})
        if stats:
            report=verify_stats(raw,plan,files)
        else:
            rebuilt=wildchat.analyze(files,**plan)
            # Importing pyarrow elsewhere changes this informational field for JSONL.
            if all(p.suffix.lower()==".jsonl" for p in files):
                rebuilt["environment"]["pyarrow"]=raw["environment"]["pyarrow"]
            require(study.encoded(rebuilt)==study.encoded(raw))
            report=dict(status="corpus_replayed")
    return report|dict(plan_sha256=study.fingerprint(plan))
