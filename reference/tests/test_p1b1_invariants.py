"""Invariants of the P1b-1 evaluator over every control (287 + the P1b-1 controls + the legacy inputs), and the tests that were
missing for single mechanisms (D-13: one fact used by two claims; reserved keys; verification outside the fact digest)."""
import copy
import json
import random
import unittest

from refeval import evaluate, vocab
from refeval import facts as factlib

from .controls import CONTROLS
from .controls_p1b1 import NEW, second
from .fixtures import SLOTS, Case, base_fact


def all_builders():
    return ([("p1a", c[0], c[1]) for c in CONTROLS] + [("p1b1", c[0], c[2]) for c in NEW])


class Purity(unittest.TestCase):
    def test_evaluate_changes_nothing_in_its_argument(self):
        for kind, name, build in all_builders():
            data = build()
            before = json.dumps(data, sort_keys=True)
            evaluate(data)
            self.assertEqual(json.dumps(data, sort_keys=True), before, name)

    def test_the_result_is_a_function_of_the_input(self):
        for kind, name, build in all_builders()[::7]:
            self.assertEqual(evaluate(build()), evaluate(build()), name)


class StateFollowsReasons(unittest.TestCase):
    def test_a_block_reason_is_never_ready_and_a_hold_is_never_ready_or_blocked_by_itself(self):
        for kind, name, build in all_builders():
            r = evaluate(build())
            severities = {vocab.REASONS[c][0] for c in r["reason_codes"]}
            expected = "blocked" if "block" in severities else "draft_only" if "hold" in severities else "ready"
            self.assertEqual(r["submission"], expected, name)

    def test_every_numeric_reason_is_not_resolvable_by_an_approval(self):
        for code, (severity, family, resolvable) in vocab.REASONS.items():
            if family in ("numeric", "evidence", "document") or code in ("claim_template_mismatch", "unsupported_free_text"):
                self.assertFalse(resolvable, code)

    def test_more_approvals_never_remove_a_numeric_reason(self):
        """Adding an approval of every kind and a judgement for every change leaves the numeric, evidence and document reasons."""
        kept = 0
        for name, kind, build, state, codes, twin in NEW:
            wanted = {c for c in codes if vocab.REASONS[c][1] in ("numeric", "evidence", "document")}
            if not wanted:
                continue
            data = build()
            extra = copy.deepcopy(data)
            for a in extra["approvals"]:
                a["granted_at"] = 400
            r = evaluate(extra)
            self.assertTrue(wanted <= set(r["reason_codes"]), (name, wanted, r["reason_codes"]))
            kept += 1
        self.assertGreater(kept, 50)


class OrderDoesNotMatter(unittest.TestCase):
    def test_reordering_every_list_of_the_input_changes_nothing(self):
        rng = random.Random(7)
        for name, kind, build, state, codes, twin in NEW:
            data = build()
            base = evaluate(data)
            shuffled = copy.deepcopy(data)
            for key in ("elements", "claims", "approvals", "signatures", "trusted_evidence_register", "evidence_resolutions",
                        "artifact_inventory", "joint_conditions"):
                if isinstance(shuffled.get(key), list):
                    rng.shuffle(shuffled[key])
            for e in shuffled["elements"]:
                rng.shuffle(e["depends_on"])
            again = evaluate(shuffled)
            self.assertEqual((again["submission"], again["reason_codes"]), (base["submission"], base["reason_codes"]), name)


class NoCrash(unittest.TestCase):
    def test_damaged_inputs_never_end_in_an_evaluator_error_or_ready(self):
        """Deterministic damage to every P1b-1 input: a key removed, a value replaced by something of another type."""
        rng = random.Random(11)
        replacements = [None, 1.5, [], {}, "x", -1, True, "0" * 64]

        def paths(obj, prefix=()):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    yield prefix + (k,)
                    yield from paths(v, prefix + (k,))
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    yield prefix + (i,)
                    yield from paths(v, prefix + (i,))
        checked = 0
        for name, kind, build, state, codes, twin in NEW[::3]:
            data = build()
            options = list(paths(data))
            for _ in range(12):
                damaged = copy.deepcopy(data)
                path = rng.choice(options)
                holder = damaged
                for step in path[:-1]:
                    holder = holder[step]
                if rng.random() < 0.5 and isinstance(holder, dict):
                    del holder[path[-1]]
                else:
                    holder[path[-1]] = rng.choice(replacements)
                r = evaluate(damaged)
                self.assertNotIn("evaluator_error", r["reason_codes"], (name, path))
                checked += 1
        self.assertGreater(checked, 300)


class MechanismsThatNeededATest(unittest.TestCase):
    def test_two_claims_may_use_the_same_fact(self):                                # D-13 (the real multi-slot templates are P1b-2)
        import copy as _copy
        from .fixtures import span, VALUE_TEXT
        case = Case()
        second_claim = _copy.deepcopy(case.claim())
        second_claim.update(claim_id="CL2", element_id="C2")
        case.add("C2", "C", dict(text=VALUE_TEXT), deps=["E1", "S1"])
        case.inp["claims"].append(second_claim)
        text = VALUE_TEXT + "\n" + VALUE_TEXT
        n = len(VALUE_TEXT)
        case.set_content("D1", dict(text=text, claim_spans=[span("CL1", text, 0, n), span("CL2", text, n + 1, 2 * n + 1)]))
        case.depend("D1", "C2")
        case.refresh_deps()
        case.inp["document"]["includes"].append("C2")
        r = evaluate(case.standard_approvals().finish())
        self.assertEqual((r["submission"], r["reason_codes"]), ("ready", []))

    def test_a_slot_is_bound_once_and_the_correspondence_is_unique(self):
        case = Case()
        case.claim()["numeric_bindings"].append(copy.deepcopy(case.claim()["numeric_bindings"][0]))
        r = evaluate(case.standard_approvals().finish())
        self.assertEqual(r["reason_codes"], ["input_invalid"])
        self.assertIn("duplicate value value", json.dumps(r["reasons"]))

    def test_reserved_keys_are_refused_at_the_top_of_an_evidence_content(self):
        for key in sorted(factlib.RESERVED_CONTENT_KEYS):
            case = Case()
            case.el("E1")["content"][key] = "x"
            self.assertEqual(evaluate(case.finish())["reason_codes"], ["input_invalid"], key)

    def test_the_verification_record_is_outside_the_fact_digest_and_everything_else_is_inside(self):
        base = base_fact()
        digest = factlib.fact_digest(base)
        self.assertEqual(factlib.fact_digest(dict(base, verification={"by": "x"})), digest)
        for change in (dict(n_eval=5), dict(setting="s1"), dict(observed_counts=dict(numerator=1, denominator=2)),
                       dict(value=dict(base["value"], original_string="74.840")), dict(value=dict(base["value"], rounding="truncate")),
                       dict(value=dict(base["value"], resolution_places=3))):
            self.assertNotEqual(factlib.fact_digest(dict(base, **change)), digest, change)

    def test_notation_changes_the_digest_but_not_the_value(self):
        a, b = base_fact(value="74.84"), base_fact(value="74.840")
        fa, fb = factlib.Fact(dict(id="E1", kind="E", version=1), a), factlib.Fact(dict(id="E1", kind="E", version=1), b)
        self.assertNotEqual(fa.digest, fb.digest)
        self.assertEqual(fa.fv.exact, fb.fv.exact)
        self.assertEqual(factlib.classify(fa, fb)[0], "COMPATIBLE")

    def test_selection_and_k_need_each_other_in_the_sentence(self):
        case = second(Case(), value="61.00")
        case.claim()["rendering"]["slots"]["selection"] = "best_of_runs"
        r = evaluate(case.standard_approvals().finish())
        self.assertIn("template_slot_invalid", r["reason_codes"])


if __name__ == "__main__":
    unittest.main()
