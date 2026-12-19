"""r3 (P0): build the release ZIP from the file list, and check a ZIP against it.

usage: python build_release.py build OUT.zip        build from RELEASE-FILES.txt
       python build_release.py check ZIP            the ZIP holds exactly the listed files

The build refuses, and writes nothing, when the folder holds a __pycache__ folder, a .pyc or .pyo
file, a symbolic link, a file the list does not name, or misses a listed file. The ZIP is
deterministic: entries in list order under one top folder, a fixed date and fixed permissions, so
the same files always give the same bytes and the same SHA-256.
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIST = "RELEASE-FILES.txt"
TOP = "RebuttalLab"
STAMP = (2026, 1, 1, 0, 0, 0)
NEVER = ("__pycache__",)
NEVER_SUFFIX = (".pyc", ".pyo")


class Refused(Exception):
    pass


def listed(root=ROOT):
    lines = (root/LIST).read_text(encoding="utf-8").splitlines()
    names = [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]
    for name in names:
        if name.startswith(("/", "../")) or "\\" in name or "/../" in name or name.endswith("/"):
            raise Refused("bad_list_entry:" + name)
    if len(set(names)) != len(names):
        raise Refused("duplicate_list_entry")
    return names


def present(root=ROOT):
    found, problems = [], []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            problems.append("symlink:" + rel)
        elif path.is_dir():
            if path.name in NEVER:
                problems.append("bytecode_folder:" + rel)
        elif path.suffix in NEVER_SUFFIX:
            problems.append("bytecode_file:" + rel)
        else:
            found.append(rel)
    return found, problems


def inspect(root=ROOT):
    """Problems that stop a build, in a fixed order; [] when the folder matches the list."""
    names = listed(root)
    found, problems = present(root)
    problems += ["unlisted:" + f for f in found if f not in names]
    problems += ["missing:" + n for n in names if n not in found]
    return names, problems


def build(out, root=ROOT):
    names, problems = inspect(root)
    if problems:
        raise Refused(";".join(problems))
    out = Path(out)
    if out.exists():
        raise Refused("output_exists")
    tmp = out.with_name(out.name + ".partial")
    try:
        with zipfile.ZipFile(tmp, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for name in names:
                info = zipfile.ZipInfo(TOP + "/" + name, date_time=STAMP)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                info.create_system = 3
                z.writestr(info, (root/name).read_bytes(), compresslevel=9)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    return dict(zip=out.name, files=len(names), sha256=hashlib.sha256(out.read_bytes()).hexdigest())


def check(path, root=ROOT):
    names = listed(root)
    with zipfile.ZipFile(path) as z:
        entries = [i.filename for i in z.infolist()]
        problems = []
        for e in entries:
            rel = e[len(TOP) + 1:] if e.startswith(TOP + "/") else None
            if rel is None:
                problems.append("outside_top:" + e)
            elif "__pycache__" in rel.split("/") or rel.endswith(NEVER_SUFFIX):
                problems.append("bytecode:" + rel)
            elif rel not in names:
                problems.append("unlisted:" + rel)
        inside = {e[len(TOP) + 1:] for e in entries}
        problems += ["missing:" + n for n in names if n not in inside]
        if len(set(entries)) != len(entries):
            problems.append("duplicate_entry")
    return dict(entries=len(entries), problems=problems)


def main(argv):
    if len(argv) != 2 or argv[0] not in ("build", "check"):
        print(__doc__)
        return 2
    try:
        result = build(argv[1]) if argv[0] == "build" else check(argv[1])
    except Refused as e:
        print(json.dumps(dict(refused=str(e)), ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not result.get("problems") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
