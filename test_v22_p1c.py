"""v2.2 P1-C: corpus identity (I-04), matching in scripts without spaces (I-05), exclusive row
accounting (I-06), small percentages (I-07), paired methods that disagree (I-08), family scope
(I-09) and cluster diagnostics (I-22).

Each counterexample from the audit is paired with a normal case. Synthetic data only.
"""
import json
import math
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

import cluster
import results
import stats_check
import study
import verdict
import wildchat as wc

HERE = Path(__file__).resolve().parent


def row(cid, ip, stamp, text, model="gpt-4", lang="English"):
    return dict(conversation_hash=cid, hashed_ip=ip, timestamp=stamp, model=model, language=lang,
                conversation=[dict(role="user", content=text, language=lang),
                              dict(role="assistant", content="Example", language=lang)])


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, rows):
        path = self.root/name
        path.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows), encoding="utf-8")
        return path

    def analyze(self, rows, terms=("error",), **options):
        return wc.analyze([self.write("x.jsonl", rows)], list(terms), sample=0, **options)


class Identity(Folder):
    """I-04."""

    def test_same_bytes_under_another_name_are_rejected(self):
        rows = [row("c1", "ip1", "2024-01-01T00:00:00Z", "error")]
        a, b = self.write("a.jsonl", rows), self.write("b.jsonl", rows)
        for options in ({}, dict(deduplicate=False)):
            with self.assertRaisesRegex(wc.InputError, "Duplicate input content"):
                wc.analyze([a, b], ["error"], **options)
        plan = dict(terms=["error"], hypothesis="Example", sampling_limits="Example",
                    groups=[dict(model="gpt-4")], seed=1, explore_percent=50, dataset_version="v")
        with self.assertRaisesRegex(wc.InputError, "Duplicate input content"):
            study.scan([a, b], plan, "explore")
        # Different content in two files is still accepted.
        c = self.write("c.jsonl", [row("c2", "ip2", "2024-01-01T00:00:00Z", "error")])
        self.assertEqual(wc.analyze([a, c], ["error"])["scanned"], 2)

    def test_one_instant_in_several_notations_is_one_event(self):
        for other in ("2024-01-01T00:00:00+00:00", "2024-01-01T09:00:00+09:00", "2024-01-01 00:00:00Z"):
            r = self.analyze([row("c1", "ip1", "2024-01-01T00:00:00Z", "error"),
                              row("c1", "ip1", other, "error")])
            self.assertEqual((r["duplicate_rows"], r["eligible_rows"]), (1, 1), other)
            self.assertEqual(r["dedup_ambiguous_timestamp_rows"], 0)
        # A different instant is a different event.
        r = self.analyze([row("c1", "ip1", "2024-01-01T00:00:00Z", "error"),
                          row("c1", "ip1", "2024-01-01T00:00:01Z", "error")])
        self.assertEqual(r["duplicate_rows"], 0)

    def test_parquet_timestamps_match_text_timestamps(self):
        aware = row("c1", "ip1", datetime(2024, 1, 1, tzinfo=timezone.utc), "error")
        path = self.root/"t.parquet"
        pq.write_table(pa.Table.from_pylist([aware]), path)
        text = self.write("t.jsonl", [row("c1", "ip1", "2024-01-01T00:00:00Z", "error")])
        r = wc.analyze([path, text], ["error"], sample=0)
        self.assertEqual(r["duplicate_rows"], 1)

    def test_times_without_a_zone_are_reported_and_not_merged_with_other_times(self):
        r = self.analyze([row("c1", "ip1", "2024-01-01T00:00:00", "error"),
                          row("c1", "ip1", "2024-01-01T00:00:00Z", "error"),
                          row("c1", "ip1", "yesterday", "error"),
                          row("c1", "ip1", "2024-01-01T00:00:00", "error")])
        self.assertEqual(r["duplicate_rows"], 1)  # Only the identical naive time.
        self.assertEqual(r["dedup_ambiguous_timestamp_rows"], 3)
        self.assertIn("ambiguous_event_timestamp", r["warnings"])
        self.assertIn("3 rows had a time without a time zone", results.render(r | dict(dataset_version="v")))

    def test_same_text_from_another_ip_or_model_is_not_merged(self):
        for a, b in ((dict(ip="ip1"), dict(ip="ip2")), (dict(model="gpt-4"), dict(model="gpt-3.5"))):
            first = row("c1", a.get("ip", "ip1"), "2024-01-01T00:00:00Z", "error", model=a.get("model", "gpt-4"))
            second = row("c1", b.get("ip", "ip1"), "2024-01-01T00:00:00Z", "error", model=b.get("model", "gpt-4"))
            r = self.analyze([first, second])
            self.assertEqual((r["duplicate_rows"], r["eligible_rows"]), (0, 2))

    def test_missing_identity_is_counted_not_merged_or_fatal(self):
        excluded = row("c9", "ip9", None, "error", lang="French")
        del excluded["hashed_ip"], excluded["conversation_hash"]
        r = self.analyze([row("c1", "ip1", "2024-01-01T00:00:00Z", "error"), excluded], language="English")
        self.assertEqual((r["excluded_language"], r["dedup_identity_unknown_rows"]), (1, 0))
        unknown = row("c1", "ip1", "2024-01-01T00:00:00Z", "error")
        del unknown["hashed_ip"]
        r = self.analyze([unknown, unknown])
        self.assertEqual((r["eligible_rows"], r["duplicate_rows"], r["dedup_identity_unknown_rows"]), (2, 0, 2))
        self.assertIn("identity_unknown", r["warnings"])
        text = results.render(r | dict(dataset_version="v"))
        self.assertIn("2 rows lacked a conversation or IP identifier", text)
        self.assertEqual(verdict.classify("S1:identity_unknown"), ("provenance", verdict.NOTE))

    def test_duplicates_are_removed_by_default_and_can_be_kept(self):
        rows = [row("c1", "ip1", "2024-01-01T00:00:00Z", "error")]*2
        self.assertEqual(self.analyze(rows)["duplicate_rows"], 1)
        kept = self.analyze(rows, deduplicate=False)
        self.assertEqual((kept["duplicate_rows"], kept["eligible_rows"]), (0, 2))
        self.assertIn("duplicates kept", results.render(kept | dict(dataset_version="v")))
        path = self.write("cli.jsonl", rows)
        for flags, expected in (((), 1), (("--no-deduplicate",), 2)):
            out = subprocess.run([sys.executable, "-I", str(HERE/"wildchat.py"), str(path), "--term", "error",
                                  *flags], capture_output=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["eligible_rows"], expected)


class Scripts(Folder):
    """I-05."""

    def test_word_matching_refuses_terms_written_without_spaces(self):
        for term, text in (("エラー", "エラーが出た"), ("はい", "はいそうです"), ("はい", "はい、そうです"),
                           ("에러", "에러가 났다"), ("错误", "出现错误了")):
            with self.assertRaisesRegex(wc.InputError, "Choose substring or regex"):
                wc.matcher([wc.norm(term)], "word")
            # The explicit choices find them; nothing switches on its own.
            self.assertTrue(wc.matcher([wc.norm(term)], "substring")(text), term)
            self.assertTrue(wc.matcher([term], "regex")(text), term)
        with self.assertRaises(wc.InputError):
            self.analyze([row("c1", "ip1", "2024-01-01T00:00:00Z", "エラーが出た")], terms=["エラー"])
        r = self.analyze([row("c1", "ip1", "2024-01-01T00:00:00Z", "エラーが出た")], terms=["エラー"],
                         match="substring")
        self.assertEqual(r["matched_rows"], 1)
        plan = dict(terms=["エラー"], hypothesis="Example", sampling_limits="Example",
                    groups=[dict(model="gpt-4")], seed=1, explore_percent=50, dataset_version="v")
        with self.assertRaises(wc.InputError):
            study.validate(plan)
        study.validate(plan | dict(match="substring"))

    def test_english_word_matching_keeps_boundaries(self):
        matches = wc.matcher(["no"], "word")
        self.assertFalse(matches("I know"))
        self.assertTrue(matches("no thanks"))
        self.assertTrue(matches("Is it no?"))
        # A mixed term is refused as a whole, since part of it has no boundary.
        with self.assertRaises(wc.InputError):
            wc.matcher(["wi-fiエラー"], "word")


class Accounting(Folder):
    """I-06."""

    def rows(self):
        return [row("c1", "ip1", "2024-01-01T00:00:00Z", "error"),
                row("c2", "ip2", "2024-01-01T00:00:00Z", "fine"),
                row("c3", "ip3", "2024-01-01T00:00:00Z", "error"),
                row("c4", "ip4", "2024-01-01T00:00:00Z", "error", lang=None),
                row("c5", "ip5", "2024-01-01T00:00:00Z", ""),
                row("c6", "ip6", "2024-01-01T00:00:00Z", "   "),
                row("c7", "ip7", "2024-01-01T00:00:00Z", "error", lang="French")]

    def test_breakdown_adds_up_and_settings_are_separate(self):
        r = self.analyze(self.rows(), language="English", dataset_version="v")
        text = results.render(r)
        self.assertIn("Rows scanned: 7 (eligible 3, no eligible text 2, unknown language 1, "
                      "other language 1).", text)
        self.assertIn("Settings: conversation language English; duplicate events removed", text)
        self.assertIn("word matching.", text)

    def test_double_counting_is_rejected(self):
        r = self.analyze(self.rows(), language="English", dataset_version="v")
        for change in (dict(unknown_language=3),                 # More unknown than excluded.
                       dict(excluded_language=1, language_rows=6),  # Unknown added on top.
                       dict(duplicate_rows=1)):
            with self.assertRaises((ValueError, KeyError)):
                results.render(r | change)

    def test_non_text_language_is_unknown_in_both_tools(self):
        rows = [row("c1", "ip1", "2024-01-01T00:00:00Z", "error"),
                row("c2", "ip2", "2024-01-01T00:00:00Z", "error", lang=7)]
        r = self.analyze(rows, language="English")
        self.assertEqual((r["unknown_language"], r["excluded_language"]), (1, 1))
        plan = dict(terms=["error"], hypothesis="Example", sampling_limits="Example", language="English",
                    groups=[dict(model="gpt-4")], seed=1, explore_percent=50, dataset_version="v")
        counts = [study.scan([self.write("s.jsonl", rows)], plan, phase)["unknown_language"]
                  for phase in ("explore", "confirm")]
        self.assertEqual(counts, [1, 1])


class Percent(unittest.TestCase):
    """I-07."""

    def test_small_and_near_complete_shares(self):
        cases = {(1, 10**6): "0.00010%", (30, 10**6): "0.0030%", (0, 10**6): "0%",
                 (10**6-1, 10**6): "99.99990%", (10**6, 10**6): "100%", (2, 3): "66.67%",
                 (1, 10**15): "1.00e-15 as a proportion"}
        for (k, n), text in cases.items():
            self.assertEqual(results.percent(k, n), text)
            self.assertEqual(results.rate(k, n, k/n), f"{k}/{n} ({text})")
        self.assertEqual(results.rate(0, 0, None), "undefined (0/0)")
        for k in range(1, 1000):
            text = results.percent(k, 1000)
            self.assertNotIn(text, ("0%", "100%"))


class PairedMethods(unittest.TestCase):
    """I-08."""

    def analyze(self, pairs):
        return stats_check.analyze(dict(family="F", planned_count=1, scope=dict(comparisons=["c1"]),
                                        comparisons=[dict(id="c1", basis="paired", pairs=pairs)]))

    def test_disagreement_is_reported_and_no_direction_is_claimed(self):
        r = self.analyze([40, 15, 5, 40])
        c = r["comparisons"][0]
        self.assertAlmostEqual(c["difference_a_minus_b"], .1)
        # Two-sided exact McNemar: 2 * P(X <= 5 | X ~ Binomial(20, 1/2)).
        exact = 2*sum(math.comb(20, i) for i in range(6))/2**20
        self.assertAlmostEqual(c["p_mcnemar_exact"], exact, places=12)
        self.assertAlmostEqual(exact, .0413894653, places=9)
        low, high = c["difference_ci95_paired"]
        self.assertLess(low, 0)
        self.assertGreater(high, 0)
        self.assertTrue(c["methods_disagree"])
        self.assertIn("methods_disagree", r["warnings"])
        text = results.render(r)
        self.assertIn("Exact McNemar test", text)
        self.assertIn("Conservative paired 95% CI", text)
        self.assertIn("the adjusted p is below 0.05 while the conservative interval includes 0", text)
        self.assertIn("No direction is claimed", text)
        self.assertEqual(verdict.classify("S1:methods_disagree"), ("numbers", verdict.REVIEW))

    def test_agreement_adds_nothing(self):
        for pairs in ([40, 30, 2, 28], [40, 8, 6, 46]):
            r = self.analyze(pairs)
            self.assertNotIn("methods_disagree", r["warnings"])
            self.assertNotIn("disagree", results.render(r))


class FamilyScope(unittest.TestCase):
    """I-09."""
    rows = [dict(id="c1", basis="independent_samples", a=[30, 100], b=[20, 100]),
            dict(id="c2", basis="independent_samples", a=[40, 100], b=[25, 100])]

    def test_split_without_basis_is_withheld(self):
        merged = stats_check.analyze(dict(family="F", planned_count=2, comparisons=self.rows,
                                          scope=dict(comparisons=["c1", "c2"])))
        self.assertGreater(merged["comparisons"][1]["p_holm"], .05)
        self.assertNotIn("family_scope_undeclared", merged["warnings"])
        split = dict(family="F2", planned_count=1, comparisons=[self.rows[1]], scope=dict(comparisons=["c1", "c2"]))
        r = stats_check.analyze(split)
        self.assertEqual(r["inference"], "withheld")
        self.assertEqual(r["reasons"], ["family_split_without_basis"])
        self.assertIn("no recorded basis for a separate family", results.render(r))
        self.assertEqual(verdict.classify("S1:family_split_without_basis"), ("provenance", verdict.REVIEW))

    def test_planned_separate_family_records_its_basis(self):
        basis = "Registered before data collection as a separate secondary question."
        r = stats_check.analyze(dict(family="F2", planned_count=1, comparisons=[self.rows[1]],
                                     scope=dict(comparisons=["c1", "c2"], basis=basis)))
        self.assertLess(r["comparisons"][0]["p_holm"], .05)
        self.assertIn("separate_family_declared", r["warnings"])
        self.assertEqual(r["scope"]["basis"], basis)
        self.assertIn(basis, results.render(r))
        self.assertEqual(verdict.classify("S1:separate_family_declared"), ("provenance", verdict.NOTE))

    def test_undeclared_scope_is_not_confirmatory(self):
        r = stats_check.analyze(dict(family="F2", planned_count=1, comparisons=[self.rows[1]]))
        self.assertIn("family_scope_undeclared", r["warnings"])
        self.assertIn("not confirmatory", results.render(r))
        self.assertEqual(verdict.classify("S1:family_scope_undeclared"), ("provenance", verdict.REVIEW))

    def test_invalid_scopes(self):
        base = dict(family="F", planned_count=1, comparisons=[self.rows[1]])
        for scope in (dict(comparisons=["c1"]),                   # Does not include this family.
                      dict(comparisons=["c2", "c2"]),             # Duplicate.
                      dict(comparisons=["c1", "c2"], basis="short"),
                      dict(comparisons=["c2"], basis="A basis for a family that is the whole plan."),
                      dict(comparisons=[]), dict(ids=["c2"])):
            with self.assertRaises(ValueError, msg=scope):
                stats_check.analyze(base | dict(scope=scope))

    def test_assembled_family_carries_its_full_plan(self):
        plan = dict(family="F", planned_count=2, comparisons=[dict(id=r["id"], basis=r["basis"]) for r in self.rows])
        parts = [dict(family="F", planned_count=1, comparisons=[r]) for r in self.rows]
        r = stats_check.analyze(stats_check.assemble_family(plan, parts))
        self.assertEqual(r["scope"], dict(comparisons=["c1", "c2"]))
        self.assertNotIn("family_scope_undeclared", r["warnings"])


class Clusters(unittest.TestCase):
    """I-22."""

    def test_diagnostics_are_reported_and_point_estimate_kept(self):
        histogram = [[2, 20, 99], [400, 2000, 1]]  # One cluster holds half the rows.
        g = cluster.summarize(histogram, 1, 1, 1000)["groups"][0]
        self.assertEqual(g["interval_status"], "concentrated_clusters")
        self.assertIsNone(g["ci95"])
        self.assertAlmostEqual(g["fraction"], (2*99+400)/(20*99+2000))
        self.assertAlmostEqual(g["largest_cluster_share"], 2000/3980)
        mean = 3980/100
        self.assertAlmostEqual(g["cluster_size_cv"], math.sqrt((99*(20-mean)**2+(2000-mean)**2)/100)/mean)
        self.assertGreater(g["largest_influence_share"], .5)
        self.assertLess(g["effective_clusters"], 5)

    def test_even_clusters_keep_their_interval(self):
        histogram = [[k, 20, 10] for k in range(1, 20)]
        g = cluster.summarize(histogram, 1, 1, 1000)["groups"][0]
        self.assertIsNotNone(g["ci95"])
        self.assertAlmostEqual(g["cluster_size_cv"], 0)
        self.assertLess(g["largest_influence_share"], .05)

    def test_rules_kept_and_rejected_candidates(self):
        self.assertEqual(cluster.RULES["v2.2"], cluster.RULES["v2.1"])
        g = dict(eligible=4000, clusters=200, effective_clusters=120, largest_cluster_share=.04,
                 cluster_size_cv=1.5, largest_influence_share=.2, positive_clusters=50, negative_clusters=50)
        self.assertEqual(cluster.gate(g, "v2.2"), "pending")
        self.assertEqual(cluster.gate(g, "first-prereg"), "influential_cluster")
        self.assertEqual(cluster.gate(g, "cv-candidate"), "concentrated_clusters")
        with self.assertRaises(ValueError):
            cluster.summarize([[1, 2, 60]], 1, 1, 1000, rule="unknown")

    def test_study_reports_concentration(self):
        with tempfile.TemporaryDirectory() as root:
            rows = [row(f"c{i}", f"ip{i}", "2024-01-01T00:00:00Z", "error" if i % 3 else "fine")
                    for i in range(1, 121)]
            rows += [row(f"big{j}", "ip0", f"2024-01-02T00:00:{j % 60:02d}Z", "error" if j % 2 else "fine")
                     for j in range(400)]
            path = Path(root)/"s.jsonl"
            path.write_text("".join(json.dumps(r)+"\n" for r in rows))
            plan = dict(terms=["error"], hypothesis="Example", sampling_limits="Example",
                        groups=[dict(model="gpt-4")], seed=1, explore_percent=50, dataset_version="v",
                        repetitions=1000)
            for phase in ("explore", "confirm"):
                r = study.scan([path], plan, phase)
                g = r["summary"]["groups"][0]
                if g["max_cluster_size"] == 400:
                    self.assertIn("clusters_concentrated", r["warnings"])
                    self.assertIn("Interval withheld", results.concentration(r["summary"]))
                    break
            else:
                self.fail("the large cluster was in neither split")

    def test_rendered_text_names_the_diagnostics(self):
        histogram = [[2, 20, 99], [400, 2000, 1]]
        summary = cluster.summarize(histogram, 1, 1, 1000)
        text = results.concentration(summary)
        self.assertIn("coefficient of variation", text)
        self.assertIn("effective clusters", text)
        self.assertIn("Interval withheld: concentrated clusters; the point estimate stands.", text)


if __name__ == "__main__":
    unittest.main()
