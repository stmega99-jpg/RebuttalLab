"""The legacy (refeval-input/1) suite: the P1a controls against the frozen P1a evaluator, reported apart from the v2 suite.

Nothing here is adapted to the v2 implementation: the controls, their builders and their expected values are the ones of commit
ba88e28 (see MANIFEST.json); the v2 evaluator only adds the reason legacy_input_not_submittable on top of the P1a view.
"""
import hashlib
import json
import pathlib
import unittest

from refeval import evaluate, legacy, vocab
from refeval.p1a import evaluate as p1a_evaluate

from .controls_v1 import CONTROLS

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent


class FrozenCopy(unittest.TestCase):
    def test_every_copied_file_has_the_recorded_digest(self):
        manifest = json.loads((HERE / "MANIFEST.json").read_text())
        self.assertEqual(manifest["origin_commit"], "ba88e28")
        self.assertEqual(len(manifest["files"]), 11)
        for name, rec in manifest["files"].items():
            with self.subTest(file=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), rec["sha256"])

    def test_the_copy_has_no_product_and_no_v2_import(self):
        for path in list((ROOT / "refeval" / "p1a").glob("*.py")):
            text = path.read_text()
            for bad in ("import p0", "from p0", "refeval.numeric", "refeval.facts", "refeval.evidence", "from .. "):
                self.assertNotIn(bad, text, path.name)


class LegacyControls(unittest.TestCase):
    def test_every_p1a_control_has_its_p1a_result(self):
        self.assertEqual(len(CONTROLS), 287)
        for name, build, state, codes in CONTROLS:
            with self.subTest(control=name):
                result = legacy.view(build())
                self.assertEqual(result["result_schema"], "refeval-result/1")
                self.assertEqual((result["submission"], set(result["reason_codes"])), (state, set(codes)))

    def test_the_legacy_view_is_the_frozen_evaluator(self):
        for name, build, _s, _c in CONTROLS[:40]:
            self.assertEqual(legacy.view(build()), p1a_evaluate.evaluate(build()), name)

    def test_a_v1_input_is_never_submittable(self):
        """The public entry point keeps every P1a reason and adds the block; a ready P1a input is blocked, not ready."""
        states = set()
        for name, build, state, codes in CONTROLS:
            with self.subTest(control=name):
                data = build()
                if data.get("schema") != "refeval-input/1":      # the control that names another schema: it is not a v1 input
                    continue
                result = evaluate(data)
                states.add(state)
                self.assertEqual(result["submission"], "blocked")
                self.assertEqual(set(result["reason_codes"]), set(codes) | {"legacy_input_not_submittable"})
                self.assertEqual(result["result_schema"], vocab.SCHEMA_RESULT)
        self.assertEqual(states, {"ready", "draft_only", "blocked"})

    def test_counts_of_the_legacy_suite(self):
        counts = {s: sum(1 for c in CONTROLS if c[2] == s) for s in ("ready", "draft_only", "blocked")}
        self.assertEqual(counts, {"ready": 58, "draft_only": 107, "blocked": 122})


if __name__ == "__main__":
    unittest.main()
