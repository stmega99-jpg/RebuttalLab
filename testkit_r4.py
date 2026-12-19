"""Test support (r4): a completion decision for an execution or result claim must name a
registered run. These helpers register a synthetic run, with small files, for a decision that
used to carry only free-text fields. Synthetic data only."""
from pathlib import Path

import execution_record


def with_record(run, decision, fields):
    """Return `fields` plus the record digest, after registering the run they describe."""
    fields = dict(fields)
    needed = ("run_id", "inputs", "outputs", "version")
    if (decision != "supported" or fields.get("stage") not in execution_record.EXECUTION_STAGES
            or not all(isinstance(fields.get(k), str) and fields[k].strip() for k in needed)):
        return fields
    run = Path(run)
    known = execution_record.assess(run)
    run_id = fields["run_id"].strip()
    if run_id not in known:
        for name in (fields["inputs"], fields["outputs"]):
            path = run/name
            if not path.exists():
                path.write_text("synthetic file for " + name + "\n", encoding="utf-8")
        execution_record.register(run, run_id, fields["version"], [fields["outputs"]], [fields["inputs"]])
        known = execution_record.assess(run)
    fields.setdefault("record_sha256", known[run_id]["record_sha256"])
    return fields
