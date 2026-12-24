"""Frozen inputs for the mutation tests (A-91, A-92.3).

The fixtures build approvals, signatures, registers and digests with the SAME canonicalization and digest functions as the evaluator.
If a mutation changes one of those functions, the fixtures of the mutated tree would follow it and hide the defect. So the inputs are
built once by the UNMUTATED tree, written to a file, and a mutated evaluator is asked to judge exactly those bytes: the expected
state, reason codes and structured diagnostics are those the unmutated evaluator gave (and the hand-written expectations of the
controls were checked against them in the same run)."""
import json
import sys

from refeval import evaluate

from .controls import CONTROLS
from .controls_p1b1 import NEW


def signature_of(result):
    return dict(state=result["submission"], codes=result["reason_codes"],
                diagnostics=sorted([r["code"], r["subject"] or "", json.dumps(r.get("refs", {}), sort_keys=True)] for r in result["reasons"]))


def build(path):
    """Write every v2 input of the P1a controls and the P1b-1 controls with the verdict of this (unmutated) evaluator."""
    rows = []
    for name, builder, state, codes in CONTROLS:
        data = builder()
        rows.append(dict(name=name, input=data, expected=signature_of(evaluate(data))))
    for name, kind, builder, state, codes, twin in NEW:
        data = builder()
        rows.append(dict(name=name, input=data, expected=signature_of(evaluate(data))))
    # the same inputs with the rows of every approval's `bound` and `judgment_for` written in the reverse order: the verdict must not change
    for row in list(rows):
        data = json.loads(json.dumps(row["input"]))
        if not isinstance(data, dict) or not isinstance(data.get("approvals"), list) or data.get("schema") != "refeval-input/3":
            continue
        changed = False
        for a in data["approvals"]:
            if not isinstance(a, dict):
                continue
            for key in ("bound", "judgment_for"):
                if isinstance(a.get(key), list) and len(a[key]) > 1:
                    a[key] = a[key][::-1]
                    changed = True
        if changed:
            rows.append(dict(name=row["name"] + " [approval rows reversed]", input=data, expected=row["expected"]))
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(rows, handle, sort_keys=True)
    return len(rows)


def check(path):
    """Evaluate the frozen inputs and return the names whose verdict differs."""
    with open(path, encoding="utf-8") as handle:
        rows = json.load(handle)
    return [row["name"] for row in rows if signature_of(evaluate(row["input"])) != row["expected"]]


if __name__ == "__main__":
    print(build(sys.argv[1]))
