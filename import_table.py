"""Turn a comparison table or an observation log saved as CSV/TSV into the JSON files that
stats_check.py and a replay manifest read (v2.2 P2).

    python import_table.py comparisons table.csv --family Main --out stats-in
    python import_table.py observations log.csv --family Main --out replay-in

The table must list every planned comparison of the family: the IDs it contains become the
declared comparison plan (scope). Nothing is decided here: the design (basis) of each comparison
comes from the table, and stats_check.py recomputes everything. The output folder must not exist;
it is created only when every row is valid, so a failed import leaves no partial output.
"""
import argparse
import csv
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

DESIGNS = ("independent_samples", "randomized_once", "unknown", "paired", "clustered")
ID = re.compile(r"[A-Za-z0-9_-]{1,32}")
TRUE, FALSE = {"true", "1", "yes"}, {"false", "0", "no"}
LIMIT = 200_000_000
COLUMNS = {
    "comparisons": ({"id", "basis"}, ({"a_hits", "a_total", "b_hits", "b_total"},
                                      {"both", "a_only", "b_only", "neither"})),
    "observations": ({"id", "basis", "unit"}, ({"group", "hit"}, {"a", "b"})),
}


class TableError(ValueError):
    pass


def fail(message, line=None):
    raise TableError(message if line is None else f"Line {line}: {message}")


def rows_of(path, kind):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        fail("Input is missing or is a link.")
    suffix = path.suffix.lower()
    if suffix not in (".csv", ".tsv"):
        fail("Unsupported format " + (suffix or "(none)") + ": save the sheet as CSV (UTF-8) or TSV.")
    if path.stat().st_size > LIMIT:
        fail("Input is larger than 200 MB.")
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        fail("Input is not UTF-8. Save it as CSV UTF-8.")
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter="," if suffix == ".csv" else "\t",
                            strict=True)
    try:
        header = [h.strip() for h in (reader.fieldnames or [])]
        reader.fieldnames = header
        rows = [(reader.line_num, row) for row in reader]
    except csv.Error as exc:
        fail("Unreadable table: " + str(exc))
    base, layouts = COLUMNS[kind]
    if len(set(header)) != len(header):
        fail("Duplicate column name.")
    unknown = set(header) - base - set().union(*layouts)
    if unknown:
        fail("Unknown column: " + ", ".join(sorted(unknown)))
    if not base <= set(header) or not any(layout <= set(header) for layout in layouts):
        fail("Required columns: " + ", ".join(sorted(base)) + " and either " +
             " or ".join("(" + ", ".join(sorted(layout)) + ")" for layout in layouts) + ".")
    out = []
    for line, row in rows:
        if None in row or any(v is None for v in row.values()):
            fail("Wrong number of cells.", line)
        values = {k: v.strip() for k, v in row.items()}
        if not any(values.values()):
            continue
        out.append((line, values))
    if not out:
        fail("The table has no rows.")
    return out, layouts


def layout_of(values, layouts, line, basis):
    filled = [layout for layout in layouts if any(values.get(k) for k in layout)]
    paired = basis == "paired"
    want = layouts[1] if paired else layouts[0]
    if filled != [want] or not all(values.get(k) for k in want):
        fail("A paired comparison fills only " + ", ".join(sorted(layouts[1])) +
             "; other designs fill only " + ", ".join(sorted(layouts[0])) + ".", line)
    return paired


def identifier(values, line):
    name = values["id"]
    if not ID.fullmatch(name):
        fail("Comparison IDs use letters, digits, hyphens and underscores (1 to 32).", line)
    basis = values["basis"]
    if basis not in DESIGNS:
        fail("basis must be one of " + ", ".join(DESIGNS) + ".", line)
    return name, basis


def count(value, line):
    if not re.fullmatch(r"[0-9]{1,12}", value):
        fail("Counts are whole numbers written with digits only.", line)
    return int(value)


def flag(value, line):
    low = value.lower()
    if low in TRUE:
        return True
    if low in FALSE:
        return False
    fail("Use true/false, yes/no or 1/0.", line)


def comparisons(path):
    rows, layouts = rows_of(path, "comparisons")
    found = {}
    for line, values in rows:
        name, basis = identifier(values, line)
        if name in found:
            fail("Duplicate comparison ID " + name + ".", line)
        if layout_of(values, layouts, line, basis):
            cells = [count(values[k], line) for k in ("both", "a_only", "b_only", "neither")]
            if not sum(cells):
                fail("Paired cells need a positive total.", line)
            found[name] = dict(id=name, basis=basis, pairs=cells)
        else:
            a = [count(values["a_hits"], line), count(values["a_total"], line)]
            b = [count(values["b_hits"], line), count(values["b_total"], line)]
            if not all(0 <= x <= n and n > 0 for x, n in (a, b)):
                fail("Each group needs 0 <= hits <= total and a positive total.", line)
            found[name] = dict(id=name, basis=basis, a=a, b=b)
    return list(found.values())


def observations(path):
    rows, layouts = rows_of(path, "observations")
    designs, seen, lines, counts = {}, set(), [], {}
    for line, values in rows:
        name, basis = identifier(values, line)
        if designs.setdefault(name, basis) != basis:
            fail("Comparison " + name + " has more than one basis.", line)
        unit = values["unit"]
        if not unit or (name, unit) in seen:
            fail("Each comparison needs a unique, nonempty unit.", line)
        seen.add((name, unit))
        if layout_of(values, layouts, line, basis):
            a, b = flag(values["a"], line), flag(values["b"], line)
            lines.append(dict(id=name, unit=unit, a=a, b=b))
            cells = counts.setdefault(name, [0, 0, 0, 0])
            cells[3 - 2*a - b] += 1
        else:
            if values["group"] not in ("a", "b"):
                fail("group must be a or b.", line)
            hit = flag(values["hit"], line)
            lines.append(dict(id=name, unit=unit, group=values["group"], hit=hit))
            cells = counts.setdefault(name, {"a": [0, 0], "b": [0, 0]})
            cells[values["group"]][0] += int(hit)
            cells[values["group"]][1] += 1
    rows_out = []
    for name, basis in designs.items():
        cells = counts[name]
        if basis == "paired":
            rows_out.append(dict(id=name, basis=basis, pairs=cells))
        else:
            if not cells["a"][1] or not cells["b"][1]:
                fail("Comparison " + name + " needs observations in both groups.")
            rows_out.append(dict(id=name, basis=basis, a=cells["a"], b=cells["b"]))
    return rows_out, lines


def encoded(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def write_folder(out, files):
    """Create ``out`` with exactly these files, or nothing at all."""
    out = Path(out)
    if out.exists() or out.is_symlink():
        fail("Output folder already exists; choose a new folder.")
    if not out.parent.is_dir():
        fail("The parent of the output folder does not exist.")
    tmp = out.parent/("." + out.name + ".tmp-" + os.urandom(4).hex())
    tmp.mkdir(mode=0o700)
    try:
        for name, data in files.items():
            (tmp/name).write_bytes(data)
        os.rename(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return sorted(files)


def plan_of(family, rows):
    if not isinstance(family, str) or not family.strip() or family != family.strip():
        fail("--family needs a name without outer spaces.")
    return dict(family=family, planned_count=len(rows),
                scope=dict(comparisons=[r["id"] for r in rows]), comparisons=rows)


def design_plan(plan):
    return dict(plan, comparisons=[dict(id=r["id"], basis=r["basis"]) for r in plan["comparisons"]])


def import_comparisons(path, family, out):
    plan = plan_of(family, comparisons(path))
    names = write_folder(out, {"plan.json": encoded(plan), "family.json": encoded(design_plan(plan))})
    return dict(files=names, comparisons=len(plan["comparisons"]))


def import_observations(path, family, out, source="S1"):
    if not re.fullmatch(r"S[1-9][0-9]*", source):
        fail("--source must look like S1.")
    rows, lines = observations(path)
    plan = plan_of(family, rows)
    body = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines).encode()
    names = write_folder(out, {"plan.json": encoded(plan), "family.json": encoded(design_plan(plan)),
                               "observations.jsonl": body,
                               "manifest.json": encoded({source: dict(plan="family.json",
                                                                      files=["observations.jsonl"])})})
    return dict(files=names, comparisons=len(rows), observations=len(lines))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = cli.add_subparsers(dest="kind", required=True)
    for kind in ("comparisons", "observations"):
        command = sub.add_parser(kind)
        command.add_argument("table", type=Path, help="CSV (UTF-8) or TSV")
        command.add_argument("--family", required=True)
        command.add_argument("--out", type=Path, required=True, help="New folder to create")
        if kind == "observations":
            command.add_argument("--source", default="S1", help="Source ID for manifest.json")
    args = cli.parse_args(argv)
    try:
        if args.kind == "comparisons":
            result = import_comparisons(args.table, args.family, args.out)
        else:
            result = import_observations(args.table, args.family, args.out, args.source)
        result["errors"] = []
    except (TableError, OSError) as exc:
        result = {"errors": [str(exc) if isinstance(exc, TableError) else "invalid_input:" + type(exc).__name__]}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
