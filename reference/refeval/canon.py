"""Canonical bytes and digests of the reference evaluator (format defined in SPEC.md section 3).

The format: JSON with sorted keys, separators (",", ":"), non-ASCII kept, NaN refused, UTF-8, SHA-256 in lower-case hex.
Floats never occur in an input (schema.py refuses them), so no number formatting is involved.
"""
import hashlib
import json


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def element_digest(kind, content):
    """The digest an element's content must have (kind and content only; ids, versions and dependencies are separate)."""
    return digest({"kind": kind, "content": content})


def approval_core_digest(approval):
    """What a signature covers: the approval record without its own signature reference."""
    return digest({k: v for k, v in approval.items() if k != "signature_id"})
