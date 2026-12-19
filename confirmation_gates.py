"""r3.1 test support: the three checks every rewritten test makes on sentences that no rule classified.

With total classification (r3.1) an answer sentence that no rule names a class for waits for a
person (claim_unclassified). A test that used to expect a normal answer to be exported now calls
gate() first, which checks, on the same case:

1. before any decision: exactly the named sentences wait, the verdict is not submission_ready and
   the strict submission export writes nothing;
2. improper decisions (no reason, no or unknown category, no place in the paper, a basis that says
   nothing, an unknown decision) clear nothing and the export still writes nothing;
3. a rejection ("unsupported") blocks the case;
4. a proper decision (not_a_claim with a category and a reason, or the decision a test names)
   clears the sentences, after which the test's own original assertions run unchanged.

The export checks run on a copy of the case folder, so the case itself only gains the decisions
file and the review folder that review.prepare writes. Synthetic data only; no network.
This file is not imported by the tool itself.
"""
import json
import shutil
import tempfile
from pathlib import Path

import ledger
import review

REASON = "Read by hand: a statement about the work, not a result (synthetic test decision)"
IMPROPER = [
    ("empty reason", "not_a_claim", "", {"category": "method"}),
    ("no category", "not_a_claim", REASON, {}),
    ("unknown category", "not_a_claim", REASON, {"category": "fine"}),
    ("no place in the paper", "existing_content", REASON, {"location": "somewhere above"}),
    ("basis says nothing", "supported", REASON, {"basis": "ok"}),
    ("unknown decision", "approved", REASON, {}),
]


def held(run, replay_map=None):
    """{candidate id: (issue, sentence)} for the sentences that wait as unclassified."""
    review.prepare(run, replay_map=replay_map)
    data = json.loads(review.read(Path(run)/ledger.FOLDER/"candidates.json"))
    answers = review.sections(review.read(Path(run)/"response.md"))
    return {c["id"]: (c["issue"], answers[c["issue"]][c["start"]:c["end"]].strip())
            for c in data["candidates"] if c["kind"] == "claim" and c["status"] != "cleared"}


def write(run, ids, decision, reason, fields):
    path = Path(run)/ledger.FILE
    data = json.loads(review.read(path))
    for i in ids:
        entry = data["items"][i]
        entry.update(decision=decision, reason=reason, fields=dict(fields))
    path.write_bytes(review.pretty(data).encode())


def outcome(run, replay_map=None, reviewer_key=None):
    """(report, export result, response.md written?) on a copy of the case."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/"case"
        shutil.copytree(run, copy, symlinks=True)
        report = review.check(copy, replay_map=replay_map, reviewer_key=reviewer_key)[0]
        out = Path(tmp)/"submission"
        result = review.export(copy, "submission", strict=True, out=out, replay_map=replay_map,
                               reviewer_key=reviewer_key)
        return report, result, (out/"response.md").exists()


def gate(test, run, expected, *, replay_map=None, reviewer_key=None, category="other_statement", decide=None):
    """Run the checks above. expected: [(issue, sentence)] that must be exactly the waiting
    sentences. decide: {sentence: (decision, fields)} for sentences that are not cleared as
    not_a_claim with the given category."""
    holds = held(run, replay_map)
    test.assertEqual(sorted(holds.values()), sorted(expected), "the sentences that wait")

    def assert_not_submitted(label, code="claim_unclassified", where="review_required"):
        report, result, written = outcome(run, replay_map, reviewer_key)
        test.assertNotEqual(report["verdict"], "submission_ready", label)
        test.assertEqual(result.get("refused"), "verdict_not_submission_ready", label)
        test.assertFalse(written, label)
        for issue in {i for i, _ in expected}:
            test.assertIn(f"{issue}:{code}", report[where], label)

    assert_not_submitted("before any decision")
    for label, decision, reason, fields in IMPROPER:
        write(run, holds, decision, reason, fields)
        assert_not_submitted(label)
    write(run, holds, "unsupported", "", {})
    assert_not_submitted("rejected", "claim_rejected", "fail")
    decide = decide or {}
    for cid, (_, sentence) in holds.items():
        decision, fields = decide.get(sentence, ("not_a_claim", {"category": category}))
        write(run, [cid], decision, REASON, fields)
    report = review.check(run, replay_map=replay_map, reviewer_key=reviewer_key)[0]
    open_codes = [c for c in report["review_required"] + report["fail"]
                  if c.endswith((":claim_unclassified", ":claim_rejected"))]
    test.assertEqual(open_codes, [], "after a proper decision")
    return report
