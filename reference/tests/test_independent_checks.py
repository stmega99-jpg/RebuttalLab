"""A-68: the checks that can run always run. A broken sentence, document or binding never hides an independent stop reason, and a
check that cannot run says so (checks.<claim>.<name> is `not_evaluated: <why>`) instead of inventing a mismatch.
Also the A-63 counterexample for literature facts."""
import unittest

from refeval import evaluate

from .controls_p1b1 import conflicting, doc, lit
from .fixtures import Case, base_fact, original_edits, s_fact, span, SLOTS, VALUE_TEXT


def result(case):
    return evaluate(case.standard_approvals().finish())


def codes(case):
    return set(result(case)["reason_codes"])


class CompoundAnomalies(unittest.TestCase):
    def broken_sentence(self, case):
        case.claim()["rendering"]["slots"]["metric"] = "bleu"
        return case

    def test_a_broken_sentence_and_a_withdrawn_check(self):
        found = codes(self.broken_sentence(lit(outcome="withdrawn")))
        self.assertTrue({"template_slot_invalid", "numeric_source_unverified"} <= found, found)

    def test_a_broken_sentence_and_a_changed_fact(self):
        with original_edits():
            case = Case()
            case.set_content("E1", dict(case.el("E1")["content"], value="61.00"))
        case.refresh_deps()
        found = codes(self.broken_sentence(case))
        self.assertTrue({"template_slot_invalid", "numeric_source_changed"} <= found, found)

    def test_a_broken_sentence_and_competing_evidence(self):
        found = codes(self.broken_sentence(conflicting(Case())))
        self.assertTrue({"template_slot_invalid", "numeric_fact_contradiction"} <= found, found)

    def test_a_broken_span_and_a_source_that_does_not_match(self):
        case = Case().literature()
        case.el("T1")["content"]["check"]["source"]["locator"] = "Table-9"
        from refeval import element_digest
        case.el("T1")["content_digest"] = element_digest("T", case.el("T1")["content"])
        case.refresh_deps()
        text = case.el("D1")["content"]["text"]
        bad = span("CL1", text, 0, len(text))
        bad["text_digest"] = "e" * 64
        doc(case, text, [bad])
        found = codes(case)
        self.assertTrue({"document_span_invalid", "numeric_source_record_mismatch"} <= found, found)

    def test_a_missing_binding_and_a_contradiction_in_the_relevant_set(self):
        case = conflicting(Case())
        case.claim()["numeric_bindings"] = []
        found = codes(case)
        self.assertTrue({"numeric_binding_missing", "numeric_fact_contradiction"} <= found, found)

    def test_what_cannot_be_compared_is_said_not_invented(self):
        case = self.broken_sentence(Case())
        r = result(case)
        checks = r["claims"]["CL1"]["checks"]
        self.assertTrue(checks["context"].startswith("not_evaluated"), checks)
        self.assertTrue(checks["value"].startswith("not_evaluated"), checks)
        self.assertEqual(checks["source"], "evaluated")
        self.assertIn("sentence comparison not evaluated for CL1", r["checks"]["document"])
        self.assertNotIn("numeric_value_mismatch", r["reason_codes"])
        self.assertNotIn("numeric_context_mismatch", r["reason_codes"])

    def test_a_changed_fact_is_not_compared_with_the_old_binding(self):
        with original_edits():
            case = Case()
            case.set_content("E1", dict(case.el("E1")["content"], value="61.00"))
        case.refresh_deps()
        r = result(case)
        self.assertEqual(r["reason_codes"], ["evidence_change_unrecorded", "numeric_source_changed"])
        self.assertTrue(r["claims"]["CL1"]["checks"]["value"].startswith("not_evaluated"))


class LiteratureContradiction(unittest.TestCase):
    """The A-63 counterexample with S facts: one study, version and locator reports two values for the same statistic."""

    def build(self, bound, cites, order):
        case = Case().literature()
        case.add("S2", "S", dict(title="Same study again", facts=[s_fact("FS2", value="61.00")]))
        case.add("S3", "S", dict(title="Another study", facts=[s_fact("FS3", value="74.84", source=dict(
            study_id="STUDY-3", source_version="V1", locator="Table-2", statistic_role="single_run", source_kind="primary_text",
            group_id=None, k=None, cited_primary=None))]))
        case.claim()["cites"] = list(cites)
        case.bind("CL1", bound, {"S1": "FS1", "S2": "FS2", "S3": "FS3"}[bound])
        case.inp["elements"].sort(key=lambda e: order.index(e["id"]) if e["id"] in order else 99)
        return case

    def test_every_binding_and_order(self):
        import itertools
        for bound in ("S1", "S2", "S3"):
            for cites in (("S1", "S2", "S3", "T1"), (bound, "T1"), (bound,)):
                for order in itertools.permutations(("S1", "S2", "S3")):
                    self.assertIn("numeric_fact_contradiction", codes(self.build(bound, cites, order)), (bound, cites, order))

    def test_the_same_values_in_other_studies_do_not_contradict(self):
        case = Case().literature()
        case.add("S3", "S", dict(title="Another study", facts=[s_fact("FS3", value="61.00", source=dict(
            study_id="STUDY-3", source_version="V1", locator="Table-2", statistic_role="single_run", source_kind="primary_text",
            group_id=None, k=None, cited_primary=None))]))
        found = codes(case)
        self.assertNotIn("numeric_fact_contradiction", found)
        self.assertIn("numeric_selection_undisclosed", found, "two studies with other values: which one is meant must be said")


if __name__ == "__main__":
    unittest.main()
