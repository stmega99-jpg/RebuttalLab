"""The result must not depend on the hash seed of the interpreter (set and dict iteration order)."""
import hashlib
import json
import unittest
from pathlib import Path

from refeval import evaluate

from .childenv import child_env, run_python
from .controls import CONTROLS
from .controls_p1b1 import NEW
from .legacy.controls_v1 import CONTROLS as V1
from .fixtures import ready_case

ROOT = Path(__file__).resolve().parent.parent
SEEDS = range(12)

CHILD = """
import hashlib, json, sys
sys.path.insert(0, %r)
from refeval import evaluate
from tests.controls import CONTROLS
from tests.controls_p1b1 import NEW
from tests.legacy.controls_v1 import CONTROLS as V1
from tests.fixtures import ready_case
reported = ready_case('self_confirmed')
reported.depend('D1', 'R1')
reported.approval('AP-doc')['bound'].append(dict(id='graph:X9', version=1, digest='0' * 64))
reported.judge('AP-doc', 'graph:X9', '0' * 64, None, level='self', by='P-author')
lines = [json.dumps(evaluate(reported.finish()), sort_keys=True)]
for name, build, state, codes in CONTROLS:
    lines.append(json.dumps(evaluate(build()), sort_keys=True))
for name, kind, build, state, codes, twin in NEW:
    lines.append(json.dumps(evaluate(build()), sort_keys=True))
for name, build, state, codes in V1:
    lines.append(json.dumps(evaluate(build()), sort_keys=True))
print(hashlib.sha256('\\n'.join(lines).encode()).hexdigest(), len(lines))
""" % str(ROOT)


class HashSeedIndependence(unittest.TestCase):
    def test_the_same_inputs_give_the_same_results_under_twelve_hash_seeds(self):
        seen = {}
        for seed in SEEDS:
            done, timed_out = run_python(["-c", CHILD], cwd=str(ROOT), env=child_env(PYTHONHASHSEED=str(seed)), timeout=300, isolated=False)
            self.assertFalse(timed_out, f"seed {seed} timed out")
            self.assertEqual(done.returncode, 0, done.stderr[-1500:])
            seen[seed] = done.stdout.strip()
        self.assertEqual(len(set(seen.values())), 1, seen)
        local = hashlib.sha256("\n".join(
            [json.dumps(evaluate(self.reported_input()), sort_keys=True)] +
            [json.dumps(evaluate(build()), sort_keys=True) for _, build, _, _ in CONTROLS] +
            [json.dumps(evaluate(c[2]()), sort_keys=True) for c in NEW] +
            [json.dumps(evaluate(build()), sort_keys=True) for _, build, _, _ in V1]).encode()).hexdigest()
        self.assertEqual(seen[0].split()[0], local, "the children and this process agree")
        self.assertEqual(int(seen[0].split()[1]), len(CONTROLS) + len(NEW) + len(V1) + 1)

    @staticmethod
    def reported_input():
        case = ready_case("self_confirmed")
        case.depend("D1", "R1")
        case.approval("AP-doc")["bound"].append(dict(id="graph:X9", version=1, digest="0" * 64))
        case.judge("AP-doc", "graph:X9", "0" * 64, None, level="self", by="P-author")
        return case.finish()

    def test_the_reported_input_is_refused_in_every_process(self):
        result = evaluate(self.reported_input())
        self.assertEqual((result["submission"], result["reason_codes"]), ("blocked", ["input_invalid"]))


if __name__ == "__main__":
    unittest.main()
