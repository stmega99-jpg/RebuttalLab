"""While a P1b-1 commit has not implemented every required v2 check, the evaluator adds the block reason
p1b1_checks_incomplete, so that an unfinished v2 input is never ready. The control tests look through that reason (they
compare the state and the reason codes without it); test_gate.py checks the gate itself. At the last commit the gate never fires."""
from refeval import vocab

GATE = "p1b1_checks_incomplete"


def normalized(result):
    """(state, reason codes) of a result as if the gate did not exist."""
    codes = {r["code"] for r in result["reasons"]} - {GATE}
    severities = {vocab.REASONS[c][0] for c in codes}
    state = "blocked" if vocab.BLOCK in severities else "draft_only" if vocab.HOLD in severities else "ready"
    return state, codes
