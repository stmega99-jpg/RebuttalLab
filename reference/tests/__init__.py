"""Test package. During the P1b-1 commits the evaluator refused to call a v2 input ready until every required check existed
(vocab.IMPLEMENTED_V2_CHECKS); the suite looked through that gate. All required checks exist now, so nothing is patched: the
suite runs against the real constants, and tests/test_gate.py keeps checking the gate mechanism itself."""
from refeval import vocab

REAL_IMPLEMENTED_V2_CHECKS = vocab.IMPLEMENTED_V2_CHECKS
