"""Test package. While P1b-1 is being built commit by commit, the evaluator refuses to call a v2 input ready until every required
check exists (vocab.IMPLEMENTED_V2_CHECKS). The suite looks through that gate in-process; tests/test_gate.py checks the gate itself in
a fresh process with the real constants."""
from refeval import vocab

REAL_IMPLEMENTED_V2_CHECKS = vocab.IMPLEMENTED_V2_CHECKS      # what the evaluator really implements at this commit
vocab.IMPLEMENTED_V2_CHECKS = vocab.V2_REQUIRED_CHECKS
