"""Every P1b-1 control has a stable identifier, and the registry says what changed since the two audited commits (A-92)."""
import json
import unittest

from . import gen_control_ids as g
from .controls import CONTROLS
from .controls_p1b1 import NEW


class ControlIds(unittest.TestCase):
    def current(self):
        return [(n, k, s, sorted(c)) for n, k, b, s, c, t in NEW]

    def test_the_registry_is_current_and_ids_are_unique(self):
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(registry, json.loads(json.dumps(g.build(self.current()), sort_keys=True, ensure_ascii=False)))
        ids = [e["id"] for e in registry["controls"]]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(len(ids), len(NEW))
        self.assertFalse(set(e["name"] for e in registry["controls"]) & {c[0] for c in CONTROLS}, "no overlap with the 287 P1a controls")

    def test_the_audited_controls_keep_their_expectations(self):
        """Nothing that an audited commit already had has a changed expectation (a change needs a reported reason: see P1B1-NUMERIC.md)."""
        registry = json.loads(g.REGISTRY.read_text(encoding="utf-8"))
        changed = [e["name"] for e in registry["controls"] if "expectation_changed_since_5a23fb0" in e]
        self.assertEqual(changed, [])
        by = {e["first_in"] for e in registry["controls"]}
        self.assertEqual(by, {"110b371", "5a23fb0", "second audit"})
        kept = sum(1 for e in registry["controls"] if e["first_in"] == "110b371")
        self.assertEqual(kept + len(registry["in_110b371_but_not_current"]), 153, "every control of the first round is kept or accounted for")


if __name__ == "__main__":
    unittest.main()
