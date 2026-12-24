"""Tests of the third independent audit (A-93 .. A-98) that are not single controls: whole successes over denominators 1..1000, runs of
unknown identity in every registration order, correction histories in every order, record times."""
import itertools
import unittest
from fractions import Fraction as F

from refeval import evaluate
from refeval.render import round_half_even

from . import repro_audit3 as r3
from .controls_p1b1 import EXACT, ROUND, conflicting, entry_of, finished, resolve, second
from .fixtures import Case, base_fact


def verdict(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


def printed_ks(n):
    """The whole numbers of successes whose share prints as 74.84% under half-to-even rounding of the percent value."""
    return [k for k in range(n + 1) if round_half_even(F(k, n) * 100, 2) == 7484]


class WholeSuccesses(unittest.TestCase):
    """A-93: the denominator of a run decides whether another run printed 74.84 can be above, below or tied with an exact 74.84."""

    def expected(self, ks, n):
        exact = F(7484, 10000)
        if all(F(k, n) < exact for k in ks):
            return ("ready", ())
        if all(F(k, n) > exact for k in ks):
            return ("blocked", ("numeric_selection_conflict",))
        return ("draft_only", ("numeric_selection_undisclosed",))

    def test_every_denominator_from_1_to_1000_in_both_modes(self):
        checked = {"ready": 0, "blocked": 0, "draft_only": 0}
        for n in range(1, 1001):
            ks = printed_ks(n)
            if not ks:
                continue
            want = self.expected(ks, n)
            for mode in ("self_confirmed", "independent"):
                # the bound run says nothing about its items: the order alone decides
                self.assertEqual(verdict(r3.best(mode, ROUND("74.84"), dict(n_eval=n), e1_n=None)), want, (n, mode, ks))
                # the bound run has 10000 items: the different samples are held as well (A-103), and the order is still reported
                state, codes = verdict(r3.best(mode, ROUND("74.84"), dict(n_eval=n)))
                self.assertEqual(set(codes), set(want[1]) | {"numeric_sample_size_differs"}, (n, mode))
                self.assertEqual(state, "blocked" if want[0] == "blocked" else "draft_only", (n, mode))
            checked[want[0]] += 1
        self.assertTrue(checked["ready"] > 5 and checked["blocked"] > 5, checked)   # both outcomes occur, so the test is not vacuous

    def test_the_same_numbers_written_as_counts_give_the_same_verdict(self):
        compared = 0
        for n in range(1, 1001):
            ks = printed_ks(n)
            if len(ks) != 1:
                continue
            counts = dict(n_eval=n, observed_counts=dict(numerator=ks[0], denominator=n))
            self.assertEqual(verdict(r3.best("self_confirmed", ROUND("74.84"), counts)), verdict(r3.best("self_confirmed", ROUND("74.84"), dict(n_eval=n))), n)
            compared += 1
        self.assertGreater(compared, 40)

    def test_a_true_tie_is_accepted_and_a_printed_tie_is_not(self):
        self.assertEqual(verdict(r3.best("self_confirmed", EXACT("74.84")))[0], "ready")
        self.assertEqual(verdict(r3.best("self_confirmed", ROUND("74.84")))[0], "draft_only")
        self.assertEqual(verdict(r3.best("self_confirmed", ROUND("74.84"), dict(n_eval=10000)))[0], "ready", "7484 is the only possible count")


class RunsOfUnknownIdentity(unittest.TestCase):
    """A-94: a record of unknown identity never merges or splits runs that are known to be distinct."""

    def test_every_order_and_mode_and_kind(self):
        for kind in ("best", "max"):
            for mode in ("self_confirmed", "independent"):
                for order in itertools.permutations(("F2", "F3", "F4")):
                    before = verdict(r3.unknown_row(mode, kind, order, False))
                    after = verdict(r3.unknown_row(mode, kind, order, True))
                    self.assertEqual(before[0], "blocked", (kind, mode, order))
                    self.assertEqual(after[0], "blocked", (kind, mode, order))
                    self.assertIn("numeric_selection_conflict", after[1], "the known distinct runs already exceed k")

    def test_an_unknown_row_cannot_confirm_the_count(self):
        """Three runs are known (F1, F2, F3) and k is 3, but F4 may be a fourth or a copy: the count is not confirmed."""
        for kind in ("best",):
            c = Case()
            c.reset_fact(run=r3.run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
            c.add("E2", "E", dict(facts=[base_fact("F2", run_id="RUN-2", seed=2, run=r3.run("G", 2, "RUN-2"), value_object=EXACT("61.00")),
                                         base_fact("F3", run_id="RUN-3", seed=3, run=r3.run("G", 3, "RUN-3"), value_object=EXACT("61.00")),
                                         base_fact("F4", run_id="RUN-2", seed=3, run=r3.run("G", 3, "RUN-2"), value_object=EXACT("61.00"))]))
            from .controls_p1b1 import pct, restate
            restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (best of 3 runs).", selection="best_of_runs", k=3)
            self.assertEqual(verdict(finished(c)), ("draft_only", ("numeric_selection_undisclosed",)))

    def test_one_run_id_with_two_seeds_and_one_seed_with_two_run_ids_are_unknown(self):
        from refeval import facts as factlib
        mk = lambda rid, seed: factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("F", run_id=rid, seed=seed, run=r3.run("G", seed, rid)))
        self.assertEqual(factlib.observation_relation(mk("RUN-2", 2), mk("RUN-2", 3)), "unknown")
        self.assertEqual(factlib.observation_relation(mk("RUN-2", 3), mk("RUN-3", 3)), "unknown")
        self.assertEqual(factlib.observation_relation(mk("RUN-2", 2), mk("RUN-3", 3)), "distinct")
        self.assertEqual(factlib.observation_relation(mk("RUN-2", 2), mk("RUN-2", 2)), "same")

    def test_only_result_is_not_claimed_next_to_a_record_of_unknown_identity(self):
        from .controls_p1b1 import restate
        c = Case()
        c.reset_fact(run=r3.run("G", 1, "RUN-1"))
        second(c, run_id="RUN-1", seed=2, value="61.00", run=r3.run("G", 2, "RUN-1"))
        restate(c, r3.SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (the only run).", selection="only_result")
        self.assertEqual(verdict(finished(c))[0], "draft_only")


class Denominators(unittest.TestCase):
    """A-95: one observation has one number of items, whichever of its records says so."""

    def test_the_records_of_one_observation_agree_on_the_number_of_items(self):
        for first, other in ((dict(observed_counts=dict(numerator=75, denominator=100)), dict(n_eval=200)),
                             (dict(n_eval=200), dict(observed_counts=dict(numerator=75, denominator=100))),
                             (dict(observed_counts=dict(numerator=75, denominator=100)), dict(observed_counts=dict(numerator=150, denominator=200)))):
            self.assertEqual(verdict(r3.denominators(first, other))[0], "blocked")
        self.assertEqual(verdict(r3.denominators(dict(observed_counts=dict(numerator=150, denominator=200)), dict(n_eval=200)))[0], "ready")

    def test_three_records_that_share_the_information(self):
        c = Case()
        c.reset_fact(value_object=EXACT("75.00"), observed_counts=dict(numerator=150, denominator=200))
        second(c, run_id="RUN-1", seed=1, value_object=EXACT("75.00"), n_eval=200, cite=False)
        c.el("E2")["content"]["facts"].append(base_fact("F3", run_id="RUN-1", seed=1, value_object=EXACT("75.00"), n_eval=400))
        from refeval import element_digest
        c.el("E2")["content_digest"] = element_digest("E", c.el("E2")["content"])
        c.reg_log = {}
        c.log_register()
        c.refresh_deps()
        c.rebind()
        from .controls_p1b1 import pct, restate
        restate(c, pct(2, decimal="75.00"), "The accuracy of ours was 75.00% on the example-set test split.")
        self.assertEqual(verdict(finished(c))[0], "blocked")

    def test_another_run_with_another_denominator_is_not_forced_to_the_same_one(self):
        c = Case()
        c.reset_fact(value_object=EXACT("75.00"), n_eval=100, run=r3.run("G", 1, "RUN-1"))
        second(c, run_id="RUN-2", seed=2, value_object=EXACT("75.00"), n_eval=200, run=r3.run("G", 2, "RUN-2"), cite=False)
        from .controls_p1b1 import pct, restate
        restate(c, pct(2, decimal="75.00"), "The accuracy of ours was 75.00% on the example-set test split.")
        self.assertEqual(verdict(finished(c)), ("ready", ()))


class CorrectionHistories(unittest.TestCase):
    """A-97: corrections follow the continuation of a fact to a live end, in every order of the records."""

    def build(self, steps, notes_after=(), notes_between=0):
        c = conflicting(Case())
        rows = [entry_of(c, "E2", "F2")]
        for value in steps:
            c.set_content("E2", dict(facts=[base_fact("F2", run_id="RUN-1", seed=1, value=value)]))
            rows.append(entry_of(c, "E2", "F2"))
            for i in range(notes_between):                  # note-only versions of the middle content: the same node, no record of their own
                c.set_content("E2", dict(c.el("E2")["content"], note=f"between {value} {i}"))
        for note in notes_after:
            c.set_content("E2", dict(c.el("E2")["content"], note=note))
        return c, rows

    def test_a_chain_of_corrections_in_every_order_of_the_records(self):
        for order in itertools.permutations(range(2)):
            c, rows = self.build(["67.00", "74.84"], notes_after=("n1", "n2"))
            records = [("RES-1", rows[0], rows[1]), ("RES-2", rows[1], rows[2])]
            for i in order:
                rid, a, b = records[i]
                resolve(c, rid, "corrected", a, b)
            self.assertEqual(verdict(finished(c)), ("ready", ()), order)

    def test_a_chain_of_corrections_through_note_only_versions_of_the_middle_content(self):
        for notes in (1, 2):
            for order in itertools.permutations(range(2)):
                c, rows = self.build(["67.00", "74.84"], notes_between=notes)
                records = [("RES-1", rows[0], rows[1]), ("RES-2", rows[1], rows[2])]
                for i in order:
                    rid, a, b = records[i]
                    resolve(c, rid, "corrected", a, b)
                self.assertEqual(verdict(finished(c)), ("ready", ()), (notes, order))

    def test_a_jump_over_a_change_is_refused_in_every_order(self):
        results = set()
        for order in itertools.permutations(range(2)):
            c, rows = self.build(["67.00", "74.84"])
            records = [("RES-1", rows[0], rows[2]), ("RES-2", rows[1], rows[2])]
            for i in order:
                rid, a, b = records[i]
                resolve(c, rid, "corrected", a, b)
            results.add(verdict(finished(c)))
        self.assertEqual(len(results), 1)
        state, codes = next(iter(results))
        self.assertEqual(state, "blocked")
        self.assertIn("evidence_resolution_invalid", codes)

    def test_a_branch_two_records_of_one_fact_content_is_refused(self):
        c, rows = self.build(["74.84"])
        resolve(c, "RES-1", "corrected", rows[0], rows[1])
        resolve(c, "RES-2", "retired", rows[0], reason="data_entry_error")
        state, codes = verdict(finished(c))
        self.assertEqual(state, "blocked")
        self.assertIn("evidence_resolution_invalid", codes)

    def test_a_correction_to_a_fact_that_is_retired_through_a_note_only_version_is_refused(self):
        self.assertEqual(verdict(r3.corrected_to_noted_then_retired())[0], "blocked")

    def test_notes_added_in_any_amount_never_break_a_valid_history(self):
        for notes in ((), ("a",), ("a", "b", "c")):
            c, rows = self.build(["74.84"], notes_after=notes)
            resolve(c, "RES-1", "corrected", rows[0], rows[1])
            self.assertEqual(verdict(finished(c)), ("ready", ()), notes)


class RecordTimes(unittest.TestCase):
    """A-98: an approval cannot have covered a check or a retirement that was recorded after it; the same time is allowed."""

    def test_the_boundary_in_both_modes(self):
        for mode in ("self_confirmed", "independent"):
            for at, want in ((499, "ready"), (500, "ready"), (501, "draft_only"), (999, "draft_only")):
                c = Case(mode).literature()
                from refeval import element_digest
                c.el("T1")["content"]["check"]["checked_at"] = at
                c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
                c.refresh_deps()
                r = evaluate(c.standard_approvals().finish())
                self.assertEqual(r["submission"], want, (mode, at))
                if want != "ready":
                    self.assertEqual(r["reason_codes"], ["approval_predates_record"])

    def test_the_old_approval_is_not_a_provider_of_judgements_or_sound(self):
        c = Case("independent").literature()
        from refeval import element_digest
        c.el("T1")["content"]["check"]["checked_at"] = 999
        c.el("T1")["content_digest"] = element_digest("T", c.el("T1")["content"])
        c.refresh_deps()
        c.standard_approvals()                           # at 500: before the check
        r = evaluate(c.finish())
        self.assertEqual(r["requirements"][0]["sound_approvals"], [])
        c.standard_approvals(granted_at=1000, suffix="-new")
        r = evaluate(c.finish())
        self.assertEqual(r["submission"], "ready")
        self.assertEqual(sorted(r["requirements"][0]["sound_approvals"]), ["AP-doc-new"])


if __name__ == "__main__":
    unittest.main()


class OtherGuards(unittest.TestCase):
    """Conditions that single controls do not state: the reach of a claim approval, the shared number of items, what an unknown identity
    cannot confirm, and every counterexample of tests/repro_audit3.py."""

    def test_a_claim_approval_sees_only_the_records_of_its_own_claim(self):
        import types
        from refeval import approval as ap
        ctx = types.SimpleNamespace(record_time={"C1": [(400, "T1")], "C2": [(900, "evidence_set:C2")]}, document={"element_id": "D1"},
                                    digest={"T1": "t", "evidence_set:C2": "e"})
        self.assertEqual(ap.record_time(dict(kind="claim", subject="C1"), ctx), 400)
        self.assertEqual(ap.record_time(dict(kind="claim", subject="C2"), ctx), 900)
        self.assertEqual(ap.record_time(dict(kind="document", subject="D1"), ctx), 900)
        self.assertEqual(ap.record_time(dict(kind="document", subject="D2"), ctx), 0)
        self.assertEqual(ap.record_time(dict(kind="claim", subject="C3"), ctx), 0)

    def test_the_same_time_is_ordered_only_by_the_binding_of_the_record(self):
        """A-98 (DOTS): a record with the same time as the approval is covered only when the approval binds the item that carries it with
        its CURRENT digest; otherwise the order is unknown (hold). The order of arrays or ids is never used. Through evaluate an approval
        that does not bind the current content of the check (T) or of evidence_set is already not effective (binding), so the unknown
        order is checked here on the function."""
        import types
        from refeval import approval as ap
        ctx = types.SimpleNamespace(record_time={"C1": [(500, "T1")]}, document={"element_id": "D1"}, digest={"T1": "now"})
        claim = lambda bound, at=500: dict(kind="claim", subject="C1", granted_at=at, bound=bound)
        self.assertEqual(ap.record_order(claim([dict(id="T1", digest="now")]), ctx), "ok")
        self.assertEqual(ap.record_order(claim([dict(id="T1", digest="old")]), ctx), "unknown")
        self.assertEqual(ap.record_order(claim([]), ctx), "unknown")
        self.assertEqual(ap.record_order(claim([], at=501), ctx), "ok")
        self.assertEqual(ap.record_order(claim([dict(id="T1", digest="now")], at=499), ctx), "after")
        both = types.SimpleNamespace(record_time={"C1": [(500, "T1"), (500, "evidence_set:C1")]}, document={"element_id": "D1"},
                                     digest={"T1": "now", "evidence_set:C1": "e"})
        order1 = [dict(id="T1", digest="now"), dict(id="evidence_set:C1", digest="e")]
        self.assertEqual(ap.record_order(claim(order1), both), ap.record_order(claim(order1[::-1]), both))
        self.assertEqual(ap.record_order(claim(order1[:1]), both), "unknown")

    def facts(self, first, second_):
        from refeval import facts as factlib
        mk = lambda fid, over: factlib.Fact(dict(id="E1", kind="E", version=1), base_fact(fid, **over))
        return mk("F", first), mk("G", second_)

    def test_the_number_of_items_of_one_record_limits_the_value_of_the_other(self):
        from refeval import facts as factlib
        a, b = self.facts(dict(value_object=ROUND("50"), n_eval=1000), dict(value_object=ROUND("50.04")))
        self.assertEqual(factlib.classify(a, b)[0], "CONFLICT")          # no whole number of successes of 1000 prints 50.04
        a, b = self.facts(dict(value_object=ROUND("50"), n_eval=1000), dict(value_object=ROUND("50.1")))
        self.assertEqual(factlib.classify(a, b)[0], "COMPATIBLE")

    def test_the_records_of_one_observation_narrow_each_other_with_their_shared_number_of_items(self):
        from refeval.evidence import component_interval
        a, b = self.facts(dict(value_object=ROUND("50"), n_eval=1000), dict(value_object=ROUND("50.1")))
        interval, point = component_interval([a, b])
        self.assertEqual(point, F(501, 1000), "50.1 printed to one place is 501 of 1000, and the other record has no n_eval of its own")
        self.assertEqual(interval.lo, interval.hi)

    def test_two_runs_of_unknown_identity_are_not_two_confirmed_runs(self):
        from .controls_p1b1 import pct, restate
        c = Case()
        c.reset_fact(run=r3.run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
        second(c, run_id="RUN-1", seed=2, value="61.00", value_object=EXACT("61.00"), run=r3.run("G", 2, "RUN-1"))
        restate(c, pct(2, decimal="74.84"), "The accuracy of ours was 74.84% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
        state, codes = verdict(finished(c))
        self.assertEqual(state, "draft_only")
        self.assertIn("numeric_selection_undisclosed", codes)

    def test_only_result_names_the_reason_when_the_other_record_has_an_unknown_identity(self):
        from .controls_p1b1 import restate
        c = Case()
        c.reset_fact(run=r3.run("G", 1, "RUN-1"), value_object=EXACT("74.84"))
        second(c, run_id="RUN-1", seed=2, value="74.84", value_object=EXACT("74.84"), run=r3.run("G", 2, "RUN-1"))
        restate(c, r3.SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (the only run).", selection="only_result")
        state, codes = verdict(finished(c))
        self.assertEqual(state, "draft_only")
        self.assertIn("numeric_selection_undisclosed", codes)

    def test_every_counterexample_of_the_third_audit_is_refused_or_ready_as_expected(self):
        rows = r3.run_all()
        self.assertGreater(len(rows), 40)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["submission"] == "builder_error"], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"]], [], "a counterexample must not be 'fixed' by a schema rejection")

    def test_every_counterexample_of_the_supplementary_instructions_is_refused_or_ready_as_expected(self):
        from . import repro_audit4 as r4
        rows = r4.run_all()
        self.assertEqual(len(rows), 84)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["submission"] == "builder_error" or r["rejected"]], [])
