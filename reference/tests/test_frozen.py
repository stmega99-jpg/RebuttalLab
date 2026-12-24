"""The verdicts of frozen inputs (tests/frozen.py). Run by the mutation tests against a MUTATED evaluator with inputs that the unmutated
tree built; on its own it builds the frozen file with the current tree and checks that nothing is lost on the way."""
import os
import tempfile
import unittest

from . import frozen


class FrozenInputs(unittest.TestCase):
    def test_a_frozen_set_of_inputs_gets_the_verdicts_it_was_frozen_with(self):
        path = os.environ.get("REFEVAL_FROZEN")
        if path:
            self.assertEqual(frozen.check(path), [])
            return
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "frozen.json")
            count = frozen.build(target)
            self.assertGreater(count, 500)
            self.assertEqual(frozen.check(target), [])

    def test_the_frozen_set_covers_both_modes_and_every_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "frozen.json")
            frozen.build(target)
            import json
            with open(target, encoding="utf-8") as handle:
                rows = json.load(handle)
        states = {r["expected"]["state"] for r in rows}
        modes = {r["input"].get("mode") for r in rows}
        self.assertEqual(states, {"ready", "draft_only", "blocked"})
        self.assertTrue({"self_confirmed", "independent"} <= modes)


if __name__ == "__main__":
    unittest.main()
