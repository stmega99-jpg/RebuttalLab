"""The stable identifiers of the P1b-1 controls (A-92). The position of a control in `controls_p1b1.NEW` changes whenever a control is
inserted; its identifier does not. `tests/control_ids.json` lists every control with an identifier (P1B1-001 ...), the first one in which it
appeared and, for a rename, its earlier name. A new control gets the next number: run `python -B -m tests.gen_control_ids` and commit the
file; `tests/test_control_ids.py` refuses a control without an identifier or a registry that no longer matches.

Baselines (names, kinds, expectations at the time): tests/baselines/p1b1_controls_110b371.json (153 controls), ..._5a23fb0.json (248) and
..._c8bd0da.json (320, the baseline of the third audit) and ..._5729adf.json (435, the baseline of the fourth audit), ..._e2859f0.json (934, the baseline of the seventh audit), ..._032f9f0.json (1138, the baseline of the eighth audit), ..._0050a6f.json (1668, the baseline of the ninth audit) and ..._b401a1f.json (1966, the baseline of the tenth audit) and ..._35a56f7.json (2042, the baseline of the eleventh audit) and ..._6962e0e.json (2149, the baseline of the twelfth audit) and ..._8391b8b.json (2319, the baseline of the thirteenth audit)."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REGISTRY = HERE / "control_ids.json"
# earlier name -> current name. The identifier stays with the control: its construction (the two equal PRINTED values) is the one the
# second audit introduced; its expectation changed in the third audit (A-93) and the name now says why.
RENAMES = {"the same reported value twice: both are best (A-83)": "the same reported value twice: the true order is not known (A-83, A-93)"}
# eighth audit, second ruling on A-146: the same observation with an incompatible value is no duplicate, so the two controls that said "ready" say "blocked"
for _m in ("self_confirmed", "independent"):
    RENAMES[f"control: one observation recorded twice with two values, one retired as duplicate_registration ({_m}) (A-146)"] = \
        f"one observation recorded twice with two values, one retired as duplicate_registration is blocked as a contradiction ({_m}) (A-146)"


def load(name):
    return json.loads((HERE / "baselines" / name).read_text(encoding="utf-8"))


def build(current):
    """The registry for the current controls: [(name, kind, state, codes)] in order."""
    b110, b5a2, bc8 = load("p1b1_controls_110b371.json"), load("p1b1_controls_5a23fb0.json"), load("p1b1_controls_c8bd0da.json")
    by110 = {r["name"]: r for r in b110}
    by5a2 = {r["name"]: r for r in b5a2}
    byc8 = {r["name"]: r for r in bc8}
    by57 = {r["name"]: r for r in load("p1b1_controls_5729adf.json")}
    byca = {r["name"]: r for r in load("p1b1_controls_ca70869.json")}
    by94 = {r["name"]: r for r in load("p1b1_controls_94bc1aa.json")}
    bye28 = {r["name"]: r for r in load("p1b1_controls_e2859f0.json")}
    by032 = {r["name"]: r for r in load("p1b1_controls_032f9f0.json")}
    by005 = {r["name"]: r for r in load("p1b1_controls_0050a6f.json")}
    by401 = {r["name"]: r for r in load("p1b1_controls_b401a1f.json")}
    by35 = {r["name"]: r for r in load("p1b1_controls_35a56f7.json")}
    by69 = {r["name"]: r for r in load("p1b1_controls_6962e0e.json")}
    by83 = {r["name"]: r for r in load("p1b1_controls_8391b8b.json")}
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
            ids[name] = ids.get(old) or existing.get(old) or existing.get(name)
        if name not in ids:
            ids[name] = existing.get(name)
            if ids[name] is None:
                number = max([number] + [int(i[5:]) for i in list(existing.values()) + [v for v in ids.values() if v]]) + 1
                ids[name] = f"P1B1-{number:03d}"
    taken = {i for i in ids.values()}
    for name, kind, state, codes in current:
        entry = dict(id=ids[name], name=name, kind=kind)
        earlier = next((k for k, v in RENAMES.items() if v == name), name)
        entry["first_in"] = "110b371" if name in by110 else "5a23fb0" if name in by5a2 else "second audit" if earlier in byc8 else "third audit" if earlier in by57 else "fourth audit" if earlier in byca else "fifth audit" if earlier in by94 else "sixth audit" if earlier in bye28 else "seventh audit" if earlier in by032 else "eighth audit" if (earlier in by005 or name in by005) else "ninth audit" if (earlier in by401 or name in by401) else "tenth audit" if (earlier in by35 or name in by35) else "eleventh audit" if (earlier in by69 or name in by69) else "twelfth audit" if (earlier in by83 or name in by83) else "thirteenth audit"
        if earlier != name:
            entry["earlier_name"] = earlier
        if earlier in byc8 and (byc8[earlier]["kind"], byc8[earlier]["state"], byc8[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_c8bd0da"] = dict(kind=byc8[earlier]["kind"], state=byc8[earlier]["state"], codes=byc8[earlier]["codes"])
        if earlier in by57 and (by57[earlier]["kind"], by57[earlier]["state"], by57[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_5729adf"] = dict(kind=by57[earlier]["kind"], state=by57[earlier]["state"], codes=by57[earlier]["codes"])
        if earlier in byca and (byca[earlier]["kind"], byca[earlier]["state"], byca[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_ca70869"] = dict(kind=byca[earlier]["kind"], state=byca[earlier]["state"], codes=byca[earlier]["codes"])
        if earlier in by94 and (by94[earlier]["kind"], by94[earlier]["state"], by94[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_94bc1aa"] = dict(kind=by94[earlier]["kind"], state=by94[earlier]["state"], codes=by94[earlier]["codes"])
        if earlier in bye28 and (bye28[earlier]["kind"], bye28[earlier]["state"], bye28[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_e2859f0"] = dict(kind=bye28[earlier]["kind"], state=bye28[earlier]["state"], codes=bye28[earlier]["codes"])
        if earlier in by032 and (by032[earlier]["kind"], by032[earlier]["state"], by032[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_032f9f0"] = dict(kind=by032[earlier]["kind"], state=by032[earlier]["state"], codes=by032[earlier]["codes"])
        if earlier in by005 and (by005[earlier]["kind"], by005[earlier]["state"], by005[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_0050a6f"] = dict(kind=by005[earlier]["kind"], state=by005[earlier]["state"], codes=by005[earlier]["codes"])
        if earlier in by401 and (by401[earlier]["kind"], by401[earlier]["state"], by401[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_b401a1f"] = dict(kind=by401[earlier]["kind"], state=by401[earlier]["state"], codes=by401[earlier]["codes"])
        if earlier in by35 and (by35[earlier]["kind"], by35[earlier]["state"], by35[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_35a56f7"] = dict(kind=by35[earlier]["kind"], state=by35[earlier]["state"], codes=by35[earlier]["codes"])
        if earlier in by69 and (by69[earlier]["kind"], by69[earlier]["state"], by69[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_6962e0e"] = dict(kind=by69[earlier]["kind"], state=by69[earlier]["state"], codes=by69[earlier]["codes"])
        if earlier in by83 and (by83[earlier]["kind"], by83[earlier]["state"], by83[earlier]["codes"]) != (kind, state, sorted(codes)):
            entry["changed_since_8391b8b"] = dict(kind=by83[earlier]["kind"], state=by83[earlier]["state"], codes=by83[earlier]["codes"])
        if name in by5a2 and (by5a2[name]["state"], by5a2[name]["codes"]) != (state, sorted(codes)):
            entry["expectation_changed_since_5a23fb0"] = dict(state=by5a2[name]["state"], codes=by5a2[name]["codes"])
        if name in by110 and (by110[name]["state"], by110[name]["codes"]) != (state, sorted(codes)):
            entry["expectation_changed_since_110b371"] = dict(state=by110[name]["state"], codes=by110[name]["codes"])
        out.append(entry)
    names = {n for n, *_ in current}
    gone = [r["name"] for r in b110 if r["name"] not in names]         # in 110b371, not any more: renamed or moved to another kind
    summary = {}
    for e in out:
        state = next(s for n, k, s, c in current if n == e["name"])
        key = f"{e['first_in']} / {'normal' if e['kind'] == 'normal' else 'anomaly'} / {state}"
        summary[key] = summary.get(key, 0) + 1
    return dict(note="stable identifiers of the P1b-1 controls; see tests/gen_control_ids.py", controls=out,
                in_110b371_but_not_current=gone, summary=dict(sorted(summary.items())))


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    from tests.controls_p1b1 import NEW
    current = [(n, k, s, sorted(c)) for n, k, b, s, c, t in NEW]
    REGISTRY.write_text(json.dumps(build(current), indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    print(len(current))
