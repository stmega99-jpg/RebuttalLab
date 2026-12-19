"""r4 Phase 1, SG-3: an unadjusted interval beside a Holm-adjusted p-value.

The notes are computed from an analyzed report, so most tests build small synthetic reports by
hand and need no SciPy. Tests that run the real analysis are skipped when SciPy is not installed.
No result that analyze() computes is changed or refused; the notes only add text for the reader.
Synthetic data only.
"""
import math
import unittest

import results
import stats_check as sc

try:
    import scipy  # noqa: F401
    HAVE_SCIPY = True
except ImportError:
    HAVE_SCIPY = False


def row(name, p_holm, ci, paired=False, disagree=False):
    base = {"id": name, "log10_p_holm": math.log10(p_holm), "p_holm": p_holm}
    if paired:
        base.update(pairs=[1, 2, 3, 4], difference_ci95_paired=ci)
    else:
        base.update(difference_ci95_newcombe=ci)
    if disagree:
        base["methods_disagree"] = True
    return base


def report(rows, planned=None, inference="fisher_two_sided_holm"):
    return {"inference": inference, "planned_count": planned or len(rows), "comparisons": rows}


class IntervalNotes(unittest.TestCase):
    # Audit example: 5/20 against 0/20 in a family of three. Fisher p = 0.0471 and Holm p = 0.141
    # (not below 0.05), while the Newcombe interval is [0.038, 0.469] and excludes 0.
    COUNTEREXAMPLE = row("c1", 0.14137, [0.03777, 0.46870])

    def test_valid_but_different_results_get_a_caution(self):
        notes = sc.interval_notes(report([self.COUNTEREXAMPLE, row("c2", .9, [-.2, .2]), row("c3", .9, [-.2, .2])]))
        self.assertEqual(notes[0], sc.INTERVAL_SCOPE)
        [caution] = [n for n in notes if n.startswith("Comparison c1")]
        self.assertIn("not below 0.05", caution)
        self.assertIn("excludes 0", caution)
        self.assertIn("treat any claim of direction with caution", caution)

    def test_other_direction_of_difference(self):
        """A small adjusted p with an interval that includes 0 is noted the other way round."""
        [_, caution] = sc.interval_notes(report([row("c1", .01, [-.01, .4]), row("c2", .9, [-.2, .2])]))
        self.assertIn("is below 0.05 while the unadjusted interval includes 0", caution)

    def test_agreeing_results_get_no_per_comparison_caution(self):
        """Normal case: the result is neither changed nor questioned when both point the same way."""
        notes = sc.interval_notes(report([row("c1", .001, [.1, .4]), row("c2", .9, [-.2, .2])]))
        self.assertEqual(notes, [sc.INTERVAL_SCOPE])

    def test_single_comparison_needs_no_scope_sentence(self):
        self.assertEqual(sc.interval_notes(report([row("c1", .001, [.1, .4])])), [])

    def test_withheld_inference_has_no_notes(self):
        self.assertEqual(sc.interval_notes(report([{"id": "c1"}], inference="withheld")), [])

    def test_paired_rows_already_flagged_are_not_repeated(self):
        flagged = row("p1", .01, [-.2, .1], paired=True, disagree=True)
        self.assertEqual(sc.interval_notes(report([flagged])), [])
        self.assertFalse(sc.interval_differs(flagged))

    def test_paired_row_not_flagged_by_the_old_rule_is_still_compared(self):
        """Counterexample for the old code: the check ran only on the paired branch's own flag."""
        self.assertTrue(sc.interval_differs(row("p1", .2, [.01, .3], paired=True)))
        self.assertFalse(sc.interval_differs(row("p1", .01, [.01, .3], paired=True)))

    def test_boundary_at_exactly_0_05_is_not_below(self):
        self.assertFalse(sc.interval_state(row("c", .05, [.1, .2]))[0])
        self.assertTrue(sc.interval_state(row("c", .0499, [.1, .2]))[0])

    def test_interval_touching_zero_does_not_exclude_it(self):
        self.assertFalse(sc.interval_state(row("c", .5, [0.0, .2]))[1])
        self.assertTrue(sc.interval_state(row("c", .5, [1e-9, .2]))[1])

    def test_analysis_output_keeps_its_shape(self):
        """analyze() adds no field, so results stored by earlier versions still replay."""
        plan = dict(family="Example", planned_count=1,
                    comparisons=[dict(id="c1", basis="unknown", a=[5, 20], b=[0, 20])])
        out = sc.analyze(plan)
        self.assertEqual(out["inference"], "withheld")
        self.assertEqual(set(out), {"family", "planned_count", "comparisons", "warnings", "python",
                                    "inference", "reasons"})
        self.assertEqual(set(out["comparisons"][0]), {"id", "a", "b", "basis", "rate_a", "rate_b",
                                                      "difference_a_minus_b"})


@unittest.skipUnless(HAVE_SCIPY, "SciPy is not installed; the notes above are tested without it")
class WithScipy(unittest.TestCase):
    def plan(self):
        names = ["c1", "c2", "c3"]
        return dict(family="Example", planned_count=3,
                    comparisons=[dict(id="c1", basis="independent_samples", a=[5, 20], b=[0, 20]),
                                 dict(id="c2", basis="independent_samples", a=[10, 20], b=[10, 20]),
                                 dict(id="c3", basis="independent_samples", a=[9, 20], b=[10, 20])],
                    scope=dict(comparisons=names))

    def test_audit_example_is_reported_not_refused(self):
        out = sc.analyze(self.plan())
        self.assertEqual(out["inference"], "fisher_two_sided_holm")
        first = out["comparisons"][0]
        self.assertAlmostEqual(first["p_fisher_two_sided"], 0.0471240, places=6)
        self.assertAlmostEqual(first["p_holm"], 0.1413721, places=6)
        self.assertGreater(first["difference_ci95_newcombe"][0], 0)
        self.assertTrue(sc.interval_differs(first))
        text = results.render(out)
        self.assertIn(sc.INTERVAL_SCOPE, text)
        self.assertIn("Comparison c1: the adjusted p is not below 0.05 while the unadjusted interval excludes 0", text)
        self.assertIn("Holm-adjusted p = 0.141372", text)  # the computed numbers are unchanged


if __name__ == "__main__":
    unittest.main()
