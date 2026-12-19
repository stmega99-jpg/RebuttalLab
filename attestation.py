"""Optional offline Ed25519 signatures for a reviewer's exact decision file."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import warnings


PRIVATE = "reviewer-private.pem"
PUBLIC = "reviewer-public.pem"
SIGNATURE = "independent.sig"
RECORD = "independent.json"


def _require(condition, code):
    if not condition:
        raise ValueError(code)


def _binary(path):
    _require(path.is_file() and not path.is_symlink(), "missing_or_linked_file")
    return path.read_bytes()


def _write(path, data):
    # The caller must supply a directory with a suitably private ACL on Windows.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as handle:
        handle.write(data)


def _json(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()


def _object(data):
    def unique(pairs):
        item = dict(pairs)
        _require(len(item) == len(pairs), "duplicate_key")
        return item

    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    _require(isinstance(obj, dict), "expected_object")
    return obj


def _decision(data):
    obj = _object(data)
    for key in ("snapshot", "response_sha256"):
        value = obj.get(key)
        _require(isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value), "bad_digest")
    issues = obj.get("issues")
    _require(isinstance(issues, dict) and issues, "missing_decisions")
    for item in issues.values():
        _require(isinstance(item, dict) and type(item.get("approved")) is bool
                 and isinstance(item.get("reason"), str) and item["reason"].strip(),
                 "incomplete_decision")
    return obj


def _external(run, path):
    _require(run.is_dir() and not path.resolve().is_relative_to(run.resolve()), "key_inside_case")


def keygen(directory: Path, password: bytes):
    """Generate a fresh, encrypted private key. Never write into an existing directory."""
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    directory = directory.resolve()
    _require(not directory.is_relative_to(Path(__file__).resolve().parent), "key_inside_project")
    for parent in directory.parents:
        _require(not any((parent/name).is_file() for name in
                         ("reviews.md", "evidence.json", RECORD, "bundle.json")), "key_inside_case")
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8,
                                ser.BestAvailableEncryption(password))
    public = key.public_key().public_bytes(ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo)
    directory.mkdir(mode=0o700, exist_ok=False)
    _write(directory/PRIVATE, private)
    _write(directory/PUBLIC, public)


def public_fingerprint(key):
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    _require(isinstance(key,Ed25519PublicKey),"expected_ed25519")
    return hashlib.sha256(key.public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)).hexdigest()


def fingerprint_file(path):
    from cryptography.hazmat.primitives import serialization as ser
    return public_fingerprint(ser.load_pem_public_key(_binary(path)))


def _material(name,evidence):
    if name=="revision.diff":
        _require(bool(evidence.get("_revision_diff")),"missing_revision")
        return evidence["_revision_diff"].encode()
    _require(name=="evidence.json","invalid_material")
    return _json(dict(issues={i:{k:row[k] for k in ("basis","limitations","decision","sources")}
                              for i,row in evidence["issues"].items()},
                      sources={sid:{k:src[k] for k in ("finding","locator","sampling_limits") if k in src}
                               for sid,src in evidence["sources"].items()}))


def matches_materials(record,evidence):
    materials=record.get("materials",{})
    return isinstance(materials,dict) and all(
        name in ("revision.diff","evidence.json") and
        (name!="revision.diff" or bool(evidence.get("_revision_diff"))) and
        hashlib.sha256(_material(name,evidence)).hexdigest()==digest
        for name,digest in materials.items())


def _strings(value):
    if isinstance(value,str):
        yield value
    elif isinstance(value,(dict,list)):
        for item in (value.values() if isinstance(value,dict) else value):
            yield from _strings(item)


def packet(run: Path, directory: Path, include_reviews=False, strict=False, *,
           include_evidence=False, include_diff=False, replay_map=None):
    """Build a fresh reviewer workspace, omitting raw inputs and decision history."""
    import review
    _require(not directory.resolve().is_relative_to(run.resolve()), "packet_inside_case")
    report, draft, evidence = review.check(run, ignore_record=True, strict=strict,replay_map=replay_map)
    # v2.2: a packet is made only when nothing blocks the case. Review items are what the
    # reviewer is asked to confirm; the signed v2.1-style record is still legacy history.
    _require(not report["fail"], "case_not_ready")
    ids = list(evidence["issues"])
    record = {key: report[key] for key in ("snapshot", "response_sha256")}
    bundle = dict(record, ids=ids)
    record["issues"] = {i: {"approved": None, "reason": ""} for i in ids}
    if report.get("bibliography"):
        record["source_reviews"] = {
            sid: {"identifiers": item["identifiers"], "checked": None, "reason": ""}
            for sid,item in report["bibliography"].items()}
        for sid,proof in record["source_reviews"].items():
            prompts=evidence["sources"][sid].get("_quantity_prompts")
            if prompts and include_evidence:
                proof["quantities"]=prompts
    body = draft.encode("utf-8")
    _require(hashlib.sha256(body).hexdigest() == report["response_sha256"], "bad_response")
    if include_reviews:
        text = review.read(run/"reviews.md")
        _require(not review.risks(text, review.private_terms(run)), "reviews_failed_screening")
        comments = text.encode("utf-8")
        record["reviews_sha256"] = bundle["reviews_sha256"] = hashlib.sha256(comments).hexdigest()
    materials={}
    for name,include in (("evidence.json",include_evidence),("revision.diff",include_diff)):
        if include:
            data=_material(name,evidence)
            private=review.private_terms(run)
            content=_strings(_object(data)) if name=="evidence.json" else [data.decode()]
            _require(not any(review.risks(text,private) for text in content),"material_failed_screening")
            materials[name]=data
    if materials:
        record["materials"]=bundle["materials"]={
            name:hashlib.sha256(data).hexdigest() for name,data in materials.items()}
    directory.mkdir(mode=0o700, exist_ok=False)
    _write(directory/"response.md", body)
    for name,data in materials.items():
        _write(directory/name,data)
    if include_reviews:
        _write(directory/"reviews.md", comments)
    _write(directory/"bundle.json", _json(bundle))
    _write(directory/RECORD, _json(record))


def _check_packet(run, obj):
    bundle = _object(_binary(run/"bundle.json"))
    materials=bundle.get("materials",{})
    _require(isinstance(materials,dict) and materials==obj.get("materials",{}),"changed_material")
    for name,digest in materials.items():
        _require(name in ("evidence.json","revision.diff") and
                 hashlib.sha256(_binary(run/name)).hexdigest()==digest,"changed_material")
    _require(obj["snapshot"] == bundle["snapshot"] and
             obj["response_sha256"] == bundle["response_sha256"] and
             set(obj["issues"]) == set(bundle["ids"]), "decision_differs_from_packet")
    _require(hashlib.sha256(_binary(run/"response.md")).hexdigest() == obj["response_sha256"],
             "changed_response")
    if "reviews_sha256" in bundle or "reviews_sha256" in obj:
        _require(obj["reviews_sha256"] == bundle["reviews_sha256"], "changed_reviews")
        _require(hashlib.sha256(_binary(run/"reviews.md")).hexdigest() == bundle["reviews_sha256"],
                 "changed_reviews")


def sign(run: Path, private_key: Path, password: bytes):
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    _external(run, private_key)
    data = _binary(run/RECORD)
    obj = _decision(data)
    if (run/"bundle.json").exists():
        _check_packet(run, obj)
    else:
        # On an original case, response.md contains internal markers until check().
        import review
        report, _, evidence = review.check(run, ignore_record=True)
        _require(not report["fail"] and obj["snapshot"] == report["snapshot"]
                 and obj["response_sha256"] == report["response_sha256"]
                 and set(obj["issues"]) == set(evidence["issues"]), "decision_differs_from_case")
    key = ser.load_pem_private_key(_binary(private_key), password=password)
    _require(isinstance(key, Ed25519PrivateKey), "expected_ed25519")
    _write(run/SIGNATURE, key.sign(data))


def verify(run: Path, public_key: Path, expected_record=None) -> bool:
    """Only checks the exact decision bytes. The caller must validate the case and verdict."""
    try:
        from cryptography.hazmat.primitives import serialization as ser
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        _external(run, public_key)
        data = _binary(run/RECORD)
        obj = _decision(data)
        if expected_record is not None and obj != expected_record:
            return False
        if (run/"bundle.json").exists():
            _check_packet(run,obj)
        if "reviews_sha256" in obj:
            raw = _binary(run/"reviews.md")
            encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            comments = raw.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
            if hashlib.sha256(comments.encode()).hexdigest() != obj["reviews_sha256"]:
                return False
        key = ser.load_pem_public_key(_binary(public_key))
        if not isinstance(key, Ed25519PublicKey):
            return False
        if (run/"policy.json").exists():
            import review
            policy=review.parse(review.read(run/"policy.json"))
            pin=public_fingerprint(key)
            if policy.get("reviewer_key_sha256",pin)!=pin or policy.get("author_key_sha256")==pin:
                return False
        key.verify(_binary(run/SIGNATURE), data)
        return True
    except Exception:
        # Do not include the path, secret, exception message, or review contents.
        return False


# ---------------------------------------------------------------------------------------------
# v2.2 attestation (I-11). The reviewer signs one record that binds the inputs, the exact
# submission bytes, the output list, the mapping of every number to its target, the remaining
# reasons and the rules version. The reviewer names each number's target independently; the
# packet does not show the author's mapping.

FORMAT22 = "rebuttallab-attestation-2.2"
RECORD22 = "attestation.json"
SIG22 = "attestation.sig"
SCOPE22 = ("Each listed number, its target, unit and position were compared with the listed "
           "sources, and each answer with its comment. Each listed completion claim was compared "
           "with the registered run record or the written basis shown with it; that the work took "
           "place is not verified. Scientific validity is out of scope.")
EXECUTION_STAGES = ("execution", "result")
OUTPUTS22 = ["response.md"]


_STOP = re.compile(r"[.!?](?=\s|$)|[。！？\n]")


def _sentence(text, start, end):
    """The sentence around a span. A full stop counts only before a space or the end (doi:10.1)."""
    left = max([m.end() for m in _STOP.finditer(text, 0, start)], default=0)
    right = _STOP.search(text, end)
    return text[left:right.end() if right else len(text)].strip()


def binding(report):
    """Values a v2.2 record must repeat exactly to count for this version of the case."""
    import verdict
    return {"rules_version": verdict.RULES_VERSION, "scope": SCOPE22,
            "inputs_sha256": report["snapshot"], "candidate_sha256": report["response_sha256"],
            "outputs": OUTPUTS22, "mapping_sha256": report["mapping_sha256"],
            "verdict_reasons": report["attestation_reasons"]}


def completion_items(mapping):
    """Cleared execution and result claims that the reviewer must also compare: {id: row}."""
    found = {}
    for issue, rows in (mapping.get("completions") or {}).items():
        for row in rows:
            if (row.get("state") == "cleared" and row.get("needs_run")
                    and row.get("completion_id") and row.get("reply_span")):
                found[row["completion_id"]] = dict(row, issue=issue)
    return found


def completion_view(run, draft, mapping):
    """What the reviewer sees for each completion claim: the sentence, the stage, and either the
    registered run (file names, digests, version) or the written substitute basis. Only names and
    digests are shown, never file contents."""
    import execution_record
    import ledger
    registry = execution_record.assess(run)
    decisions = ledger.load(run)
    view = []
    for cid, row in sorted(completion_items(mapping).items()):
        fields = (decisions.get(cid) or {}).get("fields") or {}
        item = {"completion_id": cid, "issue": row["issue"], "reply_span": row["reply_span"],
                "sentence": _sentence(draft, *row["reply_span"]), "stage": row["stage"],
                "reads_as_work": True,
                "basis": row["evidence"]}
        if row["evidence"] == "registered":
            record = registry[row["record_id"]]
            item["run"] = {"run_id": row["record_id"], "version": record["version"],
                           "record_sha256": record["record_sha256"], "artifacts": record["artifacts"],
                           "declared_not_rechecked": record["declared_inputs"]}
            item["author_wrote"] = {k: fields.get(k, "") for k in ("inputs", "outputs", "version")}
        else:
            item["author_wrote"] = {k: fields.get(k, "") for k in ("substitute", "scope")}
        view.append(item)
    return view


def packet22(run: Path, directory: Path, include_reviews=False, *, replay_map=None):
    """Reviewer workspace for a v2.2 attestation. Only when nothing but the independent check
    (and the primary-source comparison it covers) is still open."""
    import review
    _require(not directory.resolve().is_relative_to(run.resolve()), "packet_inside_case")
    report, draft, evidence = review.check(run, use_attestation=False, replay_map=replay_map)
    policy = review.parse(review.read(run/"policy.json")) if (run/"policy.json").exists() else {}
    _require(isinstance(policy.get("reviewer_key_sha256"), str), "reviewer_key_pin_required")
    open_items = [c for c in report["review_required"]
                  if not (c in ("independent_signature_required", "reviewer_key_pin_required",
                                "legacy_attestation_ignored")
                          or c.endswith(":primary_source_review_required")
                          or c.endswith(":completion_manual_basis"))]
    _require(not report["fail"] and not open_items, "case_not_ready")
    body = draft.encode("utf-8")
    _require(hashlib.sha256(body).hexdigest() == report["response_sha256"], "bad_response")
    private = review.private_terms(run)
    quantities = [c for c in report["mapping"]["claims"] if c["kind"] == "quantity"]
    # The reviewer picks each target from what the sources name, never from the author's mapping.
    entities = report["mapping"].get("evidence_entities", {})
    sources = {}
    for sid in sorted(report.get("bibliography") or {}):
        src = evidence["sources"][sid]
        sources[sid] = {"url": src.get("url", ""), "locator": src.get("locator", ""),
                        "finding": src.get("finding", ""),
                        "identifiers": report["bibliography"][sid].get("identifiers", {})}
    claims_view = [{"claim_id": c["claim_id"], "issue": c["issue"], "reply_span": c["reply_span"],
                    "value": c["value"], "sentence": _sentence(draft, *c["reply_span"]),
                    "sources": [s for s in evidence["issues"][c["issue"]].get("sources", []) if s in sources],
                    "choose_entity_from": sorted(entities.get(c["issue"], [])) + ["other"]}
                   for c in quantities]
    completions_view = completion_view(run, draft, report["mapping"])
    for text in _strings(claims_view):
        _require(not review.risks(text, private), "material_failed_screening")
    # Names and digests of the run record can carry a person's name or a path; screen them too.
    for text in _strings(completions_view):
        _require(not set(review.risks(text, private)) - {"identifier"}, "material_failed_screening")
    # Source records point at public papers, so a public link there is expected. Every other
    # screen (private names, hidden characters, embedded instructions) still applies.
    for text in _strings(sources):
        _require(not set(review.risks(text, private)) - {"url"}, "material_failed_screening")
    record = dict(format=FORMAT22, **binding(report))
    record["issues"] = {i: {"approved": None, "reason": ""} for i in evidence["issues"]}
    record["sources"] = {sid: {"checked": None, "reason": ""} for sid in sources}
    record["claims"] = {c["claim_id"]: {"entity_id": "", "checked": None, "reason": ""} for c in quantities}
    record["completions"] = {c["completion_id"]: {"checked": None, "reason": ""} for c in completions_view}
    directory.mkdir(mode=0o700, exist_ok=False)
    _write(directory/"response.md", body)
    _write(directory/"claims.json", _json(claims_view))
    _write(directory/"sources.json", _json(sources))
    _write(directory/"completions.json", _json(completions_view))
    if include_reviews:
        text = review.read(run/"reviews.md")
        _require(not review.risks(text, private), "reviews_failed_screening")
        _write(directory/"reviews.md", text.encode("utf-8"))
    _write(directory/"bundle.json", _json(binding(report)))
    _write(directory/RECORD22, _json(record))
    return record


def _record22(data):
    obj = _object(data)
    _require(obj.get("format") == FORMAT22, "unsupported_record")
    keys = {"format", "rules_version", "scope", "inputs_sha256", "candidate_sha256", "outputs",
            "mapping_sha256", "verdict_reasons", "issues", "sources", "claims", "completions"}
    _require(set(obj) == keys, "unsupported_record")
    for name in ("issues", "sources", "claims", "completions"):
        _require(isinstance(obj[name], dict), "unsupported_record")
    return obj


def _complete22(obj):
    def filled(item, flag):
        return (isinstance(item, dict) and type(item.get(flag)) is bool
                and isinstance(item.get("reason"), str) and bool(item["reason"].strip()))
    return (all(filled(i, "approved") for i in obj["issues"].values())
            and all(filled(i, "checked") for i in obj["sources"].values())
            and all(filled(i, "checked") for i in obj["completions"].values())
            and all(filled(i, "checked") and isinstance(i.get("entity_id"), str) and i["entity_id"].strip()
                    for i in obj["claims"].values()))


def sign22(directory: Path, private_key: Path, password: bytes):
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    _external(directory, private_key)
    data = _binary(directory/RECORD22)
    obj = _record22(data)
    _require(_complete22(obj), "incomplete_decision")
    bundle = _object(_binary(directory/"bundle.json"))
    _require(all(obj[k] == v for k, v in bundle.items()), "decision_differs_from_packet")
    _require(hashlib.sha256(_binary(directory/"response.md")).hexdigest() == obj["candidate_sha256"],
             "changed_response")
    key = ser.load_pem_private_key(_binary(private_key), password=password)
    _require(isinstance(key, Ed25519PrivateKey), "expected_ed25519")
    _write(directory/SIG22, key.sign(data))


def evaluate22(run: Path, public_key, policy, report):
    """Return (state, codes, cleared). Never trusts a field of the record without the signature.

    state: absent, unverified, invalid, outdated, incomplete, rejected or attested.
    codes: reason codes to add. cleared: review codes a valid, complete record settles.
    """
    if not (run/RECORD22).exists() and not (run/SIG22).exists():
        return "absent", [], set()
    pinned, author = policy.get("reviewer_key_sha256"), policy.get("author_key_sha256")
    if not pinned:
        return "unverified", ["reviewer_key_pin_required"], set()
    if public_key is None:
        return "unverified", ["pinned_reviewer_key_required"], set()
    try:
        from cryptography.hazmat.primitives import serialization as ser
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        _external(run, Path(public_key))
        key = ser.load_pem_public_key(_binary(Path(public_key)))
        _require(isinstance(key, Ed25519PublicKey), "expected_ed25519")
        fingerprint = public_fingerprint(key)
    except Exception:
        return "invalid", ["independent_signature_invalid"], set()
    if fingerprint == author:
        return "invalid", ["reviewer_key_is_author"], set()
    if fingerprint != pinned:
        return "unverified", ["reviewer_key_not_pinned"], set()
    try:
        data = _binary(run/RECORD22)
        key.verify(_binary(run/SIG22), data)
        obj = _record22(data)
    except Exception:
        return "invalid", ["independent_signature_invalid"], set()
    if any(obj[k] != v for k, v in binding(report).items()):
        return "outdated", ["attestation_outdated"], set()
    if not _complete22(obj):
        return "incomplete", ["attestation_scope_incomplete"], set()
    codes = []
    if any(item["approved"] is False for item in obj["issues"].values()) or any(
            item["checked"] is False for item in obj["claims"].values()) or any(
            item["checked"] is False for item in obj["completions"].values()):
        codes.append("independent_review_rejected")
    codes += [sid + ":primary_source_rejected" for sid, item in obj["sources"].items()
              if item["checked"] is False]
    quantities = {c["claim_id"]: c for c in report["mapping"]["claims"] if c["kind"] == "quantity"}
    if set(obj["claims"]) != set(quantities):
        return "outdated", ["attestation_outdated"], set()
    if set(obj["sources"]) != set(report.get("bibliography") or {}):
        return "outdated", ["attestation_outdated"], set()
    if set(obj["completions"]) != set(completion_items(report["mapping"])):
        return "outdated", ["attestation_outdated"], set()
    if any(obj["claims"][cid]["entity_id"].strip() != c["entity_id"] for cid, c in quantities.items()):
        codes.append("attestation_target_mismatch")
    if codes:
        return "rejected", codes, set()
    # A v2.1 decision file stays as history; a valid v2.2 record is the independent check, so the
    # notice that the old file was ignored no longer needs a person. An explicit rejection in the
    # old file that still points at this version keeps blocking (it is a fail, not cleared here).
    cleared = {"independent_signature_required", "legacy_attestation_ignored"} | {
        sid + ":primary_source_review_required" for sid in obj["sources"]} | {
        c for c in report.get("attestation_reasons", []) if c.endswith(":completion_manual_basis")}
    return "attested", [], cleared


def _interactive(stdin=None, platform=None):
    """True only for a real terminal. r1 (re-audit, Windows): the NUL device reports isatty() on
    Windows, and getpass then waits for the keyboard, so a run with its input closed (tests, CI)
    hung. On Windows the handle must also be a console (GetConsoleMode succeeds)."""
    stdin = sys.stdin if stdin is None else stdin
    platform = os.name if platform is None else platform
    try:
        if stdin is None or not stdin.isatty():
            return False
        if platform != "nt":
            return True
        import ctypes
        import msvcrt
        handle = msvcrt.get_osfhandle(stdin.fileno())
        mode = ctypes.c_uint32()
        return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
    except (OSError, ValueError, AttributeError, ImportError):
        return False


def _password():
    _require(_interactive(), "interactive_terminal_required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass("Reviewer key passphrase: ")
    _require(bool(value), "empty_passphrase")
    return value.encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("keygen").add_argument("directory", type=Path)
    sub.add_parser("fingerprint").add_argument("key",type=Path)
    create = sub.add_parser("packet")
    create.add_argument("run", type=Path)
    create.add_argument("directory", type=Path)
    create.add_argument("--include-reviews", action="store_true")
    create.add_argument("--include-evidence", action="store_true")
    create.add_argument("--include-diff", action="store_true")
    create.add_argument("--replay",type=Path)
    create.add_argument("--strict", action="store_true")
    for name in ("sign", "verify"):
        command = sub.add_parser(name)
        command.add_argument("run", type=Path)
        command.add_argument("key", type=Path)
    # v2.2 attestation (I-11): the reviewer picks each number's target and signs the mapping.
    create22 = sub.add_parser("packet22")
    create22.add_argument("run", type=Path)
    create22.add_argument("directory", type=Path)
    create22.add_argument("--include-reviews", action="store_true")
    create22.add_argument("--replay", type=Path)
    sign_22 = sub.add_parser("sign22")
    sign_22.add_argument("directory", type=Path)
    sign_22.add_argument("key", type=Path)
    args = cli.parse_args()
    try:
        if args.action == "packet":
            packet(args.run, args.directory, args.include_reviews, args.strict,
                   include_evidence=args.include_evidence,include_diff=args.include_diff,replay_map=args.replay)
        elif args.action == "packet22":
            packet22(args.run, args.directory, args.include_reviews, replay_map=args.replay)
        elif args.action == "sign22":
            sign22(args.directory, args.key, _password())
        elif args.action=="fingerprint":
            print(json.dumps({"sha256":fingerprint_file(args.key)}))
            return 0
        elif args.action == "keygen":
            password = _password()
            _require(password == _password(), "passphrase_mismatch")
            keygen(args.directory, password)
        elif args.action == "sign":
            sign(args.run, args.key, _password())
        else:
            _require(verify(args.run, args.key), "signature_invalid")
    except Exception as exc:
        # Third-party exceptions may include the original input. Only emit known codes.
        safe = {"passphrase_mismatch", "empty_passphrase", "case_not_ready", "key_inside_project",
                "interactive_terminal_required", "signature_invalid", "packet_inside_case",
                "key_inside_case", "incomplete_decision", "decision_differs_from_case",
                "reviews_failed_screening", "decision_differs_from_packet", "changed_reviews",
                "changed_response", "missing_or_linked_file", "bad_digest", "missing_decisions",
                "material_failed_screening","missing_revision","changed_material",
                "reviewer_key_pin_required", "unsupported_record"}
        code = str(exc) if type(exc) is ValueError and str(exc) in safe else "operation_failed"
        if isinstance(exc, FileExistsError):
            code = "already_exists"
        print(json.dumps({"error": code}))
        return 1
    print(json.dumps({"action": args.action, "success": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
