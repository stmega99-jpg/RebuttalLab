"""Tests of the fourth independent audit (A-111 .. A-119) that are not single controls: every counterexample, the transformations that must
not lift a numeric stop reason (the bound record, the citation, the order and the split of the records), the status of the checks
(A-118), the registered-runs sentence (A-119) and the inputs written with the earlier sentence (no automatic re-approval)."""
import copy
import json
import pathlib
import unittest

from refeval import evaluate, render, vocab
from refeval import facts as factlib

from . import repro_audit5 as r5
from .controls import CONTROLS
from .controls_p1b1 import EXACT, NEW, ROUND, pct, restate, second
from .fixtures import Case, base_fact

HERE = pathlib.Path(__file__).resolve().parent
NUMERIC = {c for c, (_s, family, _r) in vocab.REASONS.items() if family in ("numeric", "evidence", "document")}


def verdict(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


def numeric_codes(data):
    return {c for c in evaluate(data)["reason_codes"] if c in NUMERIC}


class Counterexamples(unittest.TestCase):
    def test_every_counterexample_of_the_fourth_audit_is_refused_or_ready_as_expected(self):
        rows = r5.run_all()
        self.assertEqual(len(rows), 84)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


class NothingLiftsANumericStop(unittest.TestCase):
    """A-111 .. A-113: the same records give the same numeric stop reasons whichever record is bound, cited, first or split off."""

    def test_the_bound_record_the_citation_and_the_order_of_the_records(self):
        for mode in ("self_confirmed", "independent"):
            base = numeric_codes(r5.related(mode, r5.BROKEN_SAME(), cite=True))
            self.assertIn("numeric_fact_contradiction", base)
            self.assertEqual(numeric_codes(r5.related(mode, r5.BROKEN_SAME(), cite=False)), base)
            self.assertTrue(base <= numeric_codes(r5.related(mode, r5.BROKEN_SAME(), bind_other=True)))
        for cite in ("P1", "P2"):
            for swap in (False, True):
                self.assertIn("numeric_source_record_mismatch", numeric_codes(r5.two_primaries("independent", 20000, cite, swap)), (cite, swap))

    def test_the_counts_in_the_same_record_or_in_another_record_of_the_observation(self):
        """A-111: a record whose counts are not its printed value is refused whether the counts are in it or in a second record."""
        one = Case()
        one.reset_fact(value_object=ROUND("61.00"), value="61.00", observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)
        restate(one, pct(2, decimal="61.00"), "The accuracy of ours was 61.00% on the example-set test split.")
        self.assertEqual(verdict(one.standard_approvals().finish())[0], "blocked")
        split = Case()
        split.reset_fact(value_object=ROUND("61.00"), value="61.00")
        second(split, run_id="RUN-1", seed=1, value_object=EXACT("74.84"), observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000, cite=False)
        restate(split, pct(2, decimal="61.00"), "The accuracy of ours was 61.00% on the example-set test split.")
        self.assertIn("numeric_fact_contradiction", verdict(split.standard_approvals().finish())[1])

    def test_the_aggregate_with_max_and_min(self):
        """A-112: the statistic is checked against all the records of its observation for max and min as well."""
        for aggregation, claimed, wrong, right in (("max", "80.0", "80.04", "80.00"), ("min", "20.0", "20.04", "20.00")):
            for second_value, want in ((wrong, "blocked"), (right, "ready")):
                c = Case()
                c.reset_fact(aggregation=aggregation, run=r5.agg_run("G", 2), value=claimed, value_object=ROUND(claimed))
                for i, v in enumerate(("20.0", "80.0")):
                    second(c, f"E{i + 2}", f"F{i + 2}", run_id=f"RUN-{i + 1}", seed=i + 1, run=r5.run("G", i + 1, f"RUN-{i + 1}"),
                           value_object=ROUND(v), n_eval=10, cite=False)
                c.add("E9", "E", dict(facts=[base_fact("F9", aggregation=aggregation, run=r5.agg_run("G", 2), run_id="RUN-G", seed=None,
                                                       value_object=EXACT(second_value))]))
                word = dict(max="maximum", min="minimum")[aggregation]
                restate(c, pct(1, decimal=claimed), f"The accuracy of ours was {claimed}% on the example-set test split ({word} over 2 runs).",
                        aggregation=aggregation, selection="group_statistic", k=2)
                self.assertEqual(verdict(c.standard_approvals().finish())[0], want, (aggregation, second_value))


class Caps(unittest.TestCase):
    def test_the_related_record_findings_are_capped_and_the_state_does_not_depend_on_the_cap(self):
        from refeval.evidence import MAX_DETAILS
        for count in (3, MAX_DETAILS + 15):
            c = Case()
            c.add("E2", "E", dict(facts=[base_fact(f"G{i}", run_id=f"RUN-{i + 2}", seed=i + 2, n_eval=100) for i in range(count)]))
            r = evaluate(c.standard_approvals().finish())
            found = [x for x in r["reasons"] if x["code"] == "numeric_fact_inconsistent"]
            self.assertEqual(r["submission"], "blocked")
            self.assertEqual(len(found), min(count, MAX_DETAILS + 1))


class CheckStatus(unittest.TestCase):
    """A-118: a check that did not run is never a pass, whatever else stops the case."""

    def test_the_status_follows_the_record_of_every_check_in_every_control(self):
        seen = 0
        for name, builder, *_ in [(c[0], c[1]) for c in CONTROLS] + [(c[0], c[2]) for c in NEW]:
            r = evaluate(builder())
            for cid, claim in r["claims"].items():
                status, records = claim.get("check_status", {}), claim.get("checks", {})
                for check, state in status.items():
                    rec = r["checks"].get(check) if check in ("register", "document") else records.get(check)
                    if state == "pass":
                        self.assertTrue(isinstance(rec, str) and rec.startswith("evaluated"), (name, cid, check, rec))
                        seen += 1
                    if isinstance(rec, str) and rec.startswith("not_evaluated") and rec not in vocab.NOT_APPLICABLE_RECORDS:
                        self.assertIn(state, ("fail", "unknown"), (name, cid, check, rec))
        self.assertGreater(seen, 1000)

    def test_a_missing_document_and_a_missing_record_are_not_a_pass(self):
        from refeval.evaluate import check_status
        for mode in ("self_confirmed", "independent"):
            r = evaluate(r5.missing_document(mode))
            self.assertEqual(r["submission"], "blocked")
            self.assertEqual(r["claims"]["CL1"]["check_status"]["document"], "fail")
        status = check_status("CL1", dict(checks=dict(value="evaluated")), [], {})
        self.assertEqual((status["register"], status["document"]), ("unknown", "unknown"))
        status = check_status("CL1", dict(checks=dict(value="evaluated")), [],
                              dict(register="evaluated", document="evaluated; sentence comparison not evaluated for CL1 (the sentence cannot be determined)"))
        self.assertEqual((status["register"], status["document"], status["value"]), ("pass", "unknown", "pass"))


class RegisteredRuns(unittest.TestCase):
    """A-119: the sentence of an own experiment speaks of the registered runs in the specified group; a source's runs are the source's."""

    def test_the_phrases(self):
        for selection, aggregation, k in (("only_result", "single", None), ("best_of_runs", "single", 3), ("group_statistic", "mean", 3),
                                          ("group_statistic", "median", 3), ("group_statistic", "max", 3), ("group_statistic", "min", 3)):
            own = render.runs_phrase(aggregation, selection, k, "own_experiment")
            reported = render.runs_phrase(aggregation, selection, k, "secondary_report")
            self.assertIn("registered run", own)
            self.assertNotIn("registered", reported)
            self.assertIn("reported by the source", reported)
            for words in ("all runs", "every run", "all registered"):
                self.assertNotIn(words, own + reported)

    def test_an_input_written_with_the_earlier_sentence_is_not_ready_and_its_approvals_do_not_carry_over(self):
        rows = json.loads((HERE / "legacy3" / "frozen_5729adf.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(row["verdict_then"], "ready")
            self.assertNotIn("registered", row["text"])
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("render_mismatch", r["reason_codes"], row["name"])
            self.assertTrue(any(a["validity"] != "valid" for a in r["approvals"].values()), row["name"])


class Feasibility(unittest.TestCase):
    def mk(self, **over):
        return factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("F", **over))

    def test_the_counts_never_replace_the_printed_value(self):
        fe = factlib.feasible([self.mk(value_object=ROUND("61.00"), observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000)])
        self.assertTrue(fe.empty)

    def test_items_are_not_a_precision_denominator(self):
        fe = factlib.feasible([self.mk(metric="precision", metric_variant="per_class", class_name="cat", value_object=ROUND("75.0"),
                                       observed_counts=dict(numerator=30, denominator=40))])
        self.assertEqual((fe.den, fe.items), (40, None))
        fe = factlib.feasible([self.mk(metric="precision", metric_variant="per_class", class_name="cat", value_object=ROUND("75.0"),
                                       observed_counts=dict(numerator=30, denominator=40), n_eval=100)])
        self.assertEqual((fe.den, fe.items), (40, 100))
        fe = factlib.feasible([self.mk(value_object=ROUND("75.0"), observed_counts=dict(numerator=30, denominator=40))])
        self.assertEqual((fe.den, fe.items), (40, 40))

    def test_two_numbers_of_runs_of_one_aggregate(self):
        run = r5.agg_run("G", 2)
        a = factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("A", aggregation="mean", run=run, run_id="RUN-G", seed=None))
        b = factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("B", aggregation="mean", run=dict(run, k=99), run_id="RUN-G", seed=None))
        self.assertTrue(factlib.feasible([a, b]).empty)

    def test_the_ends_of_0_and_100_and_an_exact_value_are_not_boundary_cases(self):
        U = lambda v: ROUND(v, "nearest_unspecified")
        self.assertFalse(factlib.feasible([self.mk(value_object=U("0.00"), n_eval=160)]).boundary)
        self.assertFalse(factlib.feasible([self.mk(value_object=U("100.00"), n_eval=160)]).boundary)
        self.assertFalse(factlib.feasible([self.mk(value_object=EXACT("14.375"))]).boundary)
        self.assertTrue(factlib.feasible([self.mk(value_object=U("14.37"), observed_counts=dict(numerator=23, denominator=160), n_eval=160)]).boundary)
        self.assertFalse(factlib.feasible([self.mk(value_object=ROUND("14.38"), observed_counts=dict(numerator=23, denominator=160), n_eval=160)]).boundary)


if __name__ == "__main__":
    unittest.main()
