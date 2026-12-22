import copy
import json
import unittest
from unittest import mock

from refeval import canonical, digest, element_digest, evaluate

from .controls import CONTROLS
from .fixtures import ready_case


class Canonical(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(canonical({"a": 1}), b'{"a":1}')
        self.assertEqual(digest({"a": 1}), "015abd7f5cc57a2dd94b7590f04ad8084273905ee33ec5cebeae62276a97f862")
        value = {"d": True, "c": None, "b": [1, 2], "a": "é"}
        self.assertEqual(canonical(value), '{"a":"é","b":[1,2],"c":null,"d":true}'.encode("utf-8"))
        self.assertEqual(digest(value), "2e9e95c47b8328b402aa8d44db0b9b8daefb67373217f7bca23ff7c481fb6b1c")

    def test_key_order_does_not_matter_list_order_does(self):
        self.assertEqual(digest({"a": 1, "b": 2}), digest({"b": 2, "a": 1}))
        self.assertNotEqual(digest([1, 2]), digest([2, 1]))

    def test_nan_is_refused(self):
        with self.assertRaises(ValueError):
            canonical({"a": float("nan")})

    def test_element_digest_covers_kind_and_content_only(self):
        self.assertNotEqual(element_digest("E", {"a": 1}), element_digest("S", {"a": 1}))
        self.assertEqual(element_digest("E", {"a": 1}), digest({"kind": "E", "content": {"a": 1}}))


class Purity(unittest.TestCase):
    def test_same_input_same_result(self):
        for name, build, _s, _c in CONTROLS:
            with self.subTest(control=name):
                data = build()
                self.assertEqual(evaluate(data), evaluate(copy.deepcopy(data)))

    def test_the_input_is_not_changed(self):
        for name, build, _s, _c in CONTROLS:
            with self.subTest(control=name):
                data = build()
                snapshot = copy.deepcopy(data)
                evaluate(data)
                self.assertEqual(data, snapshot)

    def test_the_order_of_the_lists_does_not_matter(self):
        for name, build, _s, _c in CONTROLS:
            with self.subTest(control=name):
                data = build()
                shuffled = copy.deepcopy(data)
                for key, value in shuffled.items():
                    if isinstance(value, list):
                        value.reverse()
                a, b = evaluate(data), evaluate(shuffled)
                for result in (a, b):
                    result.pop("input_digest")
                if a["submission"] != "blocked" or a["reason_codes"] != ["input_invalid"]:
                    self.assertEqual(a, b)

    def test_result_is_plain_json(self):
        result = evaluate(ready_case("independent").finish())
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_the_result_records_what_is_not_evaluated(self):
        self.assertTrue(any("R1..R14" in n for n in evaluate(ready_case().finish())["not_evaluated"]))

    def test_ready_only_with_no_reason_and_never_after_a_block_or_hold(self):
        for name, build, state, codes in CONTROLS:
            with self.subTest(control=name):
                r = evaluate(build())
                self.assertEqual(r["submission"] == "ready", not r["reasons"])
                self.assertEqual(r["submission"] == "blocked", any(x["severity"] == "block" for x in r["reasons"]))


class Faults(unittest.TestCase):
    def test_an_internal_fault_is_blocked_not_ready(self):
        data = ready_case().finish()
        with mock.patch("refeval.evaluate.science.evaluate_claim", side_effect=RuntimeError("boom")):
            result = evaluate(data)
        self.assertEqual((result["submission"], result["reason_codes"]), ("blocked", ["evaluator_error"]))

    def test_things_that_are_not_inputs_are_blocked(self):
        for value in (None, 3, "x", [], {}, {"schema": "refeval-input/1"}, {"schema": None}, float("nan"), object()):
            with self.subTest(value=repr(value)[:30]):
                self.assertNotEqual(evaluate(value)["submission"], "ready")

    def test_unsupported_input_is_never_ready(self):
        for name, build, state, codes in CONTROLS:
            if codes & {"unsupported_schema_version", "rules_version_unsupported", "unsupported_spec_version",
                        "unsupported_claim_type", "unsupported_joint_rule", "unknown_rule", "unsupported_rule_required",
                        "unsupported_template", "template_incomplete"}:
                with self.subTest(control=name):
                    self.assertEqual(evaluate(build())["submission"], "blocked")

    def test_a_judged_flag_cannot_make_a_bad_case_good(self):
        data = CONTROLS[[c[0] for c in CONTROLS].index("required document approval missing (self)")][1]()
        for flag in ("ready", "valid", "verified", "approved", "verdict", "status"):
            with self.subTest(flag=flag):
                tampered = copy.deepcopy(data)
                tampered[flag] = True
                result = evaluate(tampered)
                self.assertEqual(result["reason_codes"], ["input_invalid"])
                self.assertTrue(any("precomputed_flag_not_trusted" in r["detail"] for r in result["reasons"]), result["reasons"])


if __name__ == "__main__":
    unittest.main()
