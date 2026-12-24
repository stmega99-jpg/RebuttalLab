"""The stable identifiers of the P1b-1 controls (A-92). The position of a control in `controls_p1b1.NEW` changes whenever a control is
inserted; its identifier does not. `tests/control_ids.json` lists every control with an identifier (P1B1-001 ...), the first one in which it
appeared and, for a rename, its earlier name. A new control gets the next number: run `python -B -m tests.gen_control_ids` and commit the
file; `tests/test_control_ids.py` refuses a control without an identifier or a registry that no longer matches.

Baselines (names, kinds, expectations at the time): tests/baselines/p1b1_controls_110b371.json (153 controls) and ..._5a23fb0.json (248)."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REGISTRY = HERE / "control_ids.json"
RENAMES = {}          # earlier name -> current name (none so far)


def load(name):
    return json.loads((HERE / "baselines" / name).read_text(encoding="utf-8"))


def build(current):
    """The registry for the current controls: [(name, kind, state, codes)] in order."""
    b110, b5a2 = load("p1b1_controls_110b371.json"), load("p1b1_controls_5a23fb0.json")
    by110 = {r["name"]: r for r in b110}
    by5a2 = {r["name"]: r for r in b5a2}
    existing = {}
    if REGISTRY.exists():
        existing = {e["name"]: e["id"] for e in json.loads(REGISTRY.read_text(encoding="utf-8"))["controls"]}
    out, number = [], 0
    ids = {}
    for r in b5a2:                                   # the identifiers of the first 248 follow the order of 5a23fb0
        number += 1
        ids[r["name"]] = f"P1B1-{number:03d}"
    for name, kind, state, codes in current:
        if name in RENAMES.values():
            old = next(k for k, v in RENAMES.items() if v == name)
            ids[name] = ids.get(old) or existing.get(name)
        if name not in ids:
            ids[name] = existing.get(name)
            if ids[name] is None:
                number += 1
                ids[name] = f"P1B1-{number:03d}"
    taken = {i for i in ids.values()}
    for name, kind, state, codes in current:
        entry = dict(id=ids[name], name=name, kind=kind)
        entry["first_in"] = "110b371" if name in by110 else "5a23fb0" if name in by5a2 else "second audit"
        if name in by5a2 and (by5a2[name]["state"], by5a2[name]["codes"]) != (state, sorted(codes)):
            entry["expectation_changed_since_5a23fb0"] = dict(state=by5a2[name]["state"], codes=by5a2[name]["codes"])
        if name in by110 and (by110[name]["state"], by110[name]["codes"]) != (state, sorted(codes)):
            entry["expectation_changed_since_110b371"] = dict(state=by110[name]["state"], codes=by110[name]["codes"])
        out.append(entry)
    names = {n for n, *_ in current}
    gone = [r["name"] for r in b110 if r["name"] not in names]         # in 110b371, not any more: renamed or moved to another kind
    return dict(note="stable identifiers of the P1b-1 controls; see tests/gen_control_ids.py", controls=out,
                in_110b371_but_not_current=gone)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    from tests.controls_p1b1 import NEW
    current = [(n, k, s, sorted(c)) for n, k, b, s, c, t in NEW]
    REGISTRY.write_text(json.dumps(build(current), indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    print(len(current))
