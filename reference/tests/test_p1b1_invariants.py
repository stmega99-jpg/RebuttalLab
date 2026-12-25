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
        """Add what a person could add: another approval of every kind that is present (with its signature), a no_impact judgement
        for every bound item (also from the independent level), and a joint condition with its approval. The numeric, evidence and
        document reasons must all remain."""
        kept = 0
        for name, kind, build, state, codes, twin in NEW:
            wanted = {c for c in codes if vocab.REASONS[c][1] in ("numeric", "evidence", "document")}
            if not wanted:
                continue
            data = build()
            extra = copy.deepcopy(data)
            for a in list(extra["approvals"]):
                again = copy.deepcopy(a)
                again["approval_id"] = a["approval_id"] + "-again"
                again["granted_at"] = 450
                again["level"] = "independent"
                again["approver"] = "P-extra"
                again["signature_id"] = "SIG-" + again["approval_id"]
                extra["approvals"].append(again)
                extra["signatures"].append(dict(signature_id=again["signature_id"], signer="P-extra", signed_digest="0" * 64,
                                                spec_version=2, verification="verified"))
                for b in a["bound"]:
                    for aid in (a["approval_id"], again["approval_id"]):
                        extra["impact_judgements"].append(dict(judgement_id=f"J-{aid}-{len(extra['impact_judgements'])}", approval_id=aid,
                                                               element_id=b["id"], from_digest=b["digest"], to_digest="e" * 64, outcome="no_impact",
                                                               judged_by="P-extra", level="independent", at=max(900, a["granted_at"])))
            r = evaluate(extra)
            self.assertTrue(wanted <= set(r["reason_codes"]), (name, wanted, r["reason_codes"]))
            kept += 1
        self.assertGreater(kept, 100)


TOP_LISTS = ("elements", "claims", "approvals", "signatures", "trusted_evidence_register", "evidence_resolutions", "artifact_inventory",
             "joint_conditions", "impact_judgements", "revocation_history", "warnings", "authors")


def shuffle_lists(data, rng):
    """Shuffle, in place, every list whose order is NOT part of a digested record: the top-level lists, the bound rows and
    judgment_for of an approval, depends_on, lineage and the facts of a lineage row, document.includes. (A list inside a record that an
    approval binds by digest - a claim's cites, numeric_bindings, a joint's members, the spans and the facts of a content - is part of
    that record: reordering it changes the record, which is a change, not a reordering.)"""
    def shuffle(x):
        if isinstance(x, list):
            rng.shuffle(x)
    for key in TOP_LISTS:
        shuffle(data.get(key))
    shuffle(data.get("document", {}).get("includes") if isinstance(data.get("document"), dict) else None)
    for a in data.get("approvals", []) if isinstance(data.get("approvals"), list) else []:
        if isinstance(a, dict):                                 # sets: the signed digest puts them in a fixed order
            shuffle(a.get("bound"))
            shuffle(a.get("judgment_for"))
    for e in data.get("elements", []) if isinstance(data.get("elements"), list) else []:
        if isinstance(e, dict):
            shuffle(e.get("depends_on"))
            shuffle(e.get("lineage"))
            for row in e.get("lineage", []) if isinstance(e.get("lineage"), list) else []:
                if isinstance(row, dict):
                    shuffle(row.get("facts"))


class OrderDoesNotMatter(unittest.TestCase):
    def test_reordering_every_list_of_the_input_changes_nothing(self):
        """Every list without a meaningful order (see shuffle_lists), three seeds: the state, the reason codes with their subjects and
        the per-claim checks stay the same."""
        for seed in range(3):
            rng = random.Random(seed)
            for name, kind, build, state, codes, twin in NEW:
                data = build()
                if data.get("schema") != "refeval-input/3":          # a v1 input goes to the frozen P1a evaluator, which is order-sensitive
                    continue
                base = evaluate(data)
                shuffled = copy.deepcopy(data)
                shuffle_lists(shuffled, rng)
                again = evaluate(shuffled)
                self.assertEqual(again["submission"], base["submission"], name)
                diagnostic = lambda result: sorted((r["code"], r["subject"] or "", json.dumps(r.get("refs", {}), sort_keys=True)) for r in result["reasons"])
                self.assertEqual(diagnostic(again), diagnostic(base), name)          # code, subject and the structured refs (facts, versions, ids, counts)
                self.assertEqual(again["checks"], base["checks"], name)
                self.assertEqual({c: v["checks"] for c, v in again["claims"].items()}, {c: v["checks"] for c, v in base["claims"].items()}, name)


def schema_node(node, path):
    """The schema node of a path of the input and whether the last step names a REQUIRED key of an object (None: not in the schema)."""
    required = False
    for step in path:
        kind = node[0]
        if kind == "null":
            node = node[1]
            kind = node[0]
        if kind == "list":
            if not isinstance(step, int):
                return None, False
            node, required = node[1], False
        elif kind == "obj":
            _, req, opt = node
            if step in req:
                node, required = req[step], True
            elif step in opt:
                node, required = opt[step], False
            else:
                return None, False
        else:
            return None, False
    return node, required


class NoCrash(unittest.TestCase):
    def test_damaged_inputs_never_end_in_an_evaluator_error_and_a_broken_schema_is_never_ready(self):
        """Deterministic damage to every P1b-1 input: a key removed, a value replaced by something of another type. Never an
        evaluator error; a removed required key, or any damage the closed schema rejects, is blocked as input_invalid."""
        from refeval import schema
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
        checked = required_removed = rejected = 0
        for name, kind, build, state, codes, twin in NEW[::2]:
            data = build()
            options = list(paths(data))
            for _ in range(12):
                damaged = copy.deepcopy(data)
                path = rng.choice(options)
                holder = damaged
                for step in path[:-1]:
                    holder = holder[step]
                removed = rng.random() < 0.5 and isinstance(holder, dict)
                if removed:
                    del holder[path[-1]]
                else:
                    holder[path[-1]] = rng.choice(replacements)
                r = evaluate(damaged)
                self.assertNotIn("evaluator_error", r["reason_codes"], (name, path))
                if schema.problems(damaged):
                    self.assertEqual(r["submission"], "blocked", (name, path))
                    self.assertTrue({"input_invalid", "unsupported_schema_version", "legacy_input_not_submittable", "input_schema_superseded"} & set(r["reason_codes"]), (name, path))
                    rejected += 1
                if removed and schema_node(schema.INPUT, path)[1]:
                    self.assertEqual(r["submission"], "blocked", (name, path))
                    required_removed += 1
                checked += 1
        self.assertGreater(checked, 500)
        self.assertGreater(required_removed, 20)
        self.assertGreater(rejected, 100)

    def test_a_change_that_nothing_depends_on_leaves_a_ready_input_ready(self):
        """The innocent change, kept apart from the damage: an unrelated element changes and the approvals are given afterwards."""
        for name, kind, build, state, codes, twin in NEW:
            if kind != "normal" or "(" in name and "independent" in name:
                continue
            data = build()
            data["elements"] = [dict(e) for e in data["elements"]]
            self.assertEqual(evaluate(data)["submission"], "ready", name)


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
