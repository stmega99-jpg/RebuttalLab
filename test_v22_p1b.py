"""v2.2 P1-B: preregistration anchors (I-01), exploration overlap (I-02), history kept outside
the workspace (I-03), bibliographic freshness (I-12), the search budget (I-19), query variants
(I-20) and separate identifier and URL checks (I-21).

Each counterexample from the audit is paired with a normal case. Synthetic data only. The one
network call (scholar.post) is replaced by a local stub; nothing is ever sent.
"""
import datetime as dt
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import ledger
import metadata_check
import review
import scholar
import study
import test_v22_p1a as p1a

HERE = Path(__file__).resolve().parent


def rows(path):
    db = sqlite3.connect(path)
    try:
        return [json.loads(r[0]) for r in db.execute("SELECT record FROM events ORDER BY id")]
    finally:
        db.close()


def rewrite(path, items):
    db = sqlite3.connect(path)
    try:
        for i, item in enumerate(items, 1):
            db.execute("UPDATE events SET record=? WHERE id=?", (study.encoded(item).decode(), i))
        db.commit()
    finally:
        db.close()


class StudyCase(unittest.TestCase):
    """A registered study over the bundled synthetic sample, checked through a replay manifest."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = review.initialize("## R1.1\nExample", self.root/"case", raw="Example")
        self.data = self.root/"sample.jsonl"
        shutil.copyfile(HERE/"study-sample.jsonl", self.data)
        self.config = json.loads((HERE/"study-example.json").read_bytes())
        self.registry = self.root/"registry"

    def ex(self, phase, ws, registry=True, **plan):
        return study.execute([self.data], self.config | plan, phase, self.root/ws,
                             registry=self.registry if registry else None)

    def report(self, result, ledgers, registry=True, receipt=None):
        (self.root/"plan.json").write_bytes(study.encoded(self.config))
        spec = dict(plan="plan.json", files=["sample.jsonl"],
                    ledgers=[name + "/history.sqlite3" for name in ledgers])
        if registry:
            spec["registry"] = "registry"
        if receipt:
            spec["registration_sha256"] = receipt
        (self.root/"manifest.json").write_bytes(study.encoded({"S1": spec}))
        raw = study.encoded(result)
        (self.case/"S1.json").write_bytes(raw)
        ev = review.parse(review.read(self.case/"evidence.json"))
        ev["issues"]["R1.1"].update(manuscript="Example", basis="Example", limitations="Example",
                                    decision="answer", sources=["S1"])
        ev["sources"]["S1"] = dict(file="S1.json", sha256=review.digest(raw), locator="Example",
                                   verified=True, sampling_limits="Example")
        (self.case/"evidence.json").write_bytes(study.encoded(ev))
        (self.case/"response.md").write_bytes(b"## R1.1\n[S1]\n")
        return review.check(self.case, strict=True, replay_map=self.root/"manifest.json")[0]

    def proof(self, report):
        return report["local_results"].get("S1", {})


class Preregistration(StudyCase):
    """I-01: what was fixed at registration is checked against an anchor kept elsewhere."""

    def changed_plan(self):
        return self.config | {"hypothesis": "A different hypothesis chosen after seeing the data."}

    def tamper(self, ws, rechain):
        path = self.root/ws/"history.sqlite3"
        items = rows(path)
        plan2 = self.changed_plan()
        items[0]["plan_sha256"] = study.fingerprint(plan2)
        if rechain:
            items[0]["output_sha256"] = study.fingerprint(dict(phase="register",
                                                               plan_sha256=items[0]["plan_sha256"]))
            for i in range(1, len(items)):
                items[i]["prev_sha256"] = study.row_sha256(items[i-1])
        rewrite(path, items)
        self.config = plan2

    def test_plan_hash_change_is_refused_before_confirming(self):
        for rechain in (False, True):
            with self.subTest(rechain=rechain):
                self.setUp()
                self.ex("register", "ws")
                self.tamper("ws", rechain)
                with self.assertRaises(ValueError):
                    self.ex("confirm", "ws")

    def test_recomputed_chain_fails_against_registry_or_receipt(self):
        for anchor in ("registry", "receipt"):
            with self.subTest(anchor=anchor):
                self.setUp()
                registered = self.ex("register", "ws", registry=anchor == "registry")
                self.tamper("ws", True)
                result = self.ex("confirm", "ws", registry=False)  # an attacker skips the registry
                report = self.report(result, ["ws"], registry=anchor == "registry",
                                     receipt=registered["registration_sha256"] if anchor == "receipt" else None)
                self.assertIn("S1:ledger_anchor_mismatch", report["fail"])
                self.assertEqual(report["verdict"], "blocked")

    def test_without_anchor_the_result_is_local_only(self):
        self.ex("register", "ws", registry=False)
        self.tamper("ws", True)
        report = self.report(self.ex("confirm", "ws", registry=False), ["ws"], registry=False)
        self.assertEqual(self.proof(report)["anchor"], "none")
        self.assertIn("S1:preregistration_local_only", report["warnings"])
        self.assertNotIn("S1:ledger_anchor_mismatch", report["fail"])

    def test_mid_chain_edit_without_rechaining_fails(self):
        self.ex("explore", "ws")
        self.ex("register", "ws")
        result = self.ex("confirm", "ws")
        path = self.root/"ws"/"history.sqlite3"
        items = rows(path)
        items[1]["explore_percent"] = items[1].get("explore_percent", 0)
        items[0]["time"] = "2000-01-01T00:00:00+00:00"
        rewrite(path, items)
        report = self.report(result, ["ws"])
        self.assertTrue({"S1:replay_mismatch", "S1:ledger_anchor_mismatch"} & set(report["fail"]),
                        report["fail"])
        self.assertEqual(report["verdict"], "blocked")

    def test_registry_and_receipt_together_pass(self):
        registered = self.ex("register", "ws")
        report = self.report(self.ex("confirm", "ws"), ["ws"],
                             receipt=registered["registration_sha256"])
        self.assertEqual(self.proof(report)["anchor"], "registry+receipt")
        self.assertEqual(report["fail"], [])
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])

    def test_wrong_receipt_fails(self):
        self.ex("register", "ws")
        report = self.report(self.ex("confirm", "ws"), ["ws"], receipt="0" * 64)
        self.assertIn("S1:ledger_anchor_mismatch", report["fail"])


class ExplorationOverlap(StudyCase):
    """I-02: units already seen under another split stop the claim of an independent test."""

    def test_other_seed_overlap_is_found_with_either_ledger(self):
        for ledgers in (["w2", "w1"], ["w2"]):
            with self.subTest(ledgers=ledgers):
                self.setUp()
                self.ex("explore", "w1", seed=1)
                self.ex("register", "w2")
                report = self.report(self.ex("confirm", "w2"), ledgers)
                proof = self.proof(report)
                self.assertIn("S1:exploration_overlap", report["review_required"])
                self.assertGreater(proof["overlap_units"], 0)
                self.assertNotEqual(report["verdict"], "submission_ready")
                # Counts only: no unit, value or address from the data is reported.
                self.assertNotIn("sample-", json.dumps(report))

    def test_unknown_overlap_without_registry_is_held(self):
        self.ex("explore", "w1", registry=False, seed=1)
        self.ex("register", "w2", registry=False)
        report = self.report(self.ex("confirm", "w2", registry=False), ["w2"], registry=False)
        self.assertIn("S1:exploration_overlap_possible", report["review_required"])
        self.assertNotEqual(report["verdict"], "submission_ready")

    def test_same_split_without_overlap_passes(self):
        self.ex("explore", "ws")
        self.ex("register", "ws")
        report = self.report(self.ex("confirm", "ws"), ["ws"])
        self.assertEqual(self.proof(report)["overlap_units"], 0)
        self.assertEqual(report["verdict"], "submission_ready", report["review_required"])


class HistoryOutsideWorkspace(StudyCase):
    """I-03: deleting, restoring or moving the workspace does not erase the study's history."""

    def test_deleted_ledger_is_not_a_new_study(self):
        for seed, overlap in ((None, False), (1, True)):
            with self.subTest(seed=seed):
                self.setUp()
                self.ex("explore", "ws", **({"seed": seed} if seed else {}))
                (self.root/"ws"/"history.sqlite3").unlink()
                self.ex("register", "ws")
                report = self.report(self.ex("confirm", "ws"), ["ws"])
                proof = self.proof(report)
                # The exploration is still known from the registry outside the workspace.
                self.assertEqual(proof["explorations"], 1)
                self.assertEqual("S1:exploration_overlap" in report["review_required"], overlap)

    def test_restored_old_copy_is_refused(self):
        self.ex("explore", "ws")
        shutil.copy(self.root/"ws"/"history.sqlite3", self.root/"old.sqlite3")
        self.ex("register", "ws")
        shutil.copy(self.root/"old.sqlite3", self.root/"ws"/"history.sqlite3")
        with self.assertRaisesRegex(ValueError, "registry"):
            self.ex("explore", "ws")

    def test_registering_again_elsewhere_is_refused(self):
        self.ex("register", "w1")
        with self.assertRaisesRegex(ValueError, "another workspace"):
            self.ex("register", "w2")

    def test_registry_inside_the_workspace_is_refused(self):
        with self.assertRaises(ValueError):
            study.execute([self.data], self.config, "explore", self.root/"ws",
                          registry=self.root/"ws"/"registry")

    def test_without_registry_no_history_is_not_asserted(self):
        self.ex("register", "ws", registry=False)
        report = self.report(self.ex("confirm", "ws", registry=False), ["ws"], registry=False)
        self.assertIn("S1:preregistration_local_only", report["warnings"])
        self.assertIn("S1:exploration_overlap_possible", report["review_required"])


class Freshness(p1a.Case):
    """I-12: a "no retraction" result is current only for a limited time from its retrieval."""

    PASSAGE = "Ours reached 40% and the baseline 30%"

    def record(self, **changes):
        self.paper(self.PASSAGE + p1a.DOI, self.PASSAGE + p1a.SOURCE)
        rec = review.parse(review.read(self.run/"S1.source.json"))
        for key, value in changes.items():
            if value is None:
                rec.pop(key, None)
            else:
                rec[key] = value
        self.ev["sources"]["S1"]["record_sha256"] = self.put("S1.source.json", rec)
        self.save()

    def days_ago(self, n):
        return (metadata_check.today() - dt.timedelta(days=n)).isoformat()

    def hold(self, report):
        return [h for h in report["claim_holds"] if h["kind"] == "metadata"]

    def test_four_states_are_kept_apart(self):
        on = dt.date(2026, 6, 1)
        meta = dict(id="https://openalex.org/W1", doi="https://doi.org/10.0000/example",
                    title="Example study", authorships=[dict(author=dict(display_name="Example A"))],
                    publication_year=2025, type="article")
        for name, retrieved, retracted, errors, warnings in (
                ("old", "2024-01-01", False, [], ["S1:retraction_unconfirmed", "S1:retraction_status_stale"]),
                ("undated", None, False, [], ["S1:retraction_unconfirmed", "S1:retraction_status_undated"]),
                ("future", "2026-07-01", False, ["S1:retraction_status_future"], ["S1:retraction_unconfirmed"]),
                ("retracted_now", "2026-06-01", True, ["S1:retraction_or_notice"], []),
                ("fresh", "2026-05-01", False, [], ["S1:retraction_unconfirmed"])):
            with self.subTest(name=name):
                d = self.root/name
                d.mkdir()
                data = json.dumps(meta | dict(is_retracted=retracted)).encode()
                (d/"S1.metadata.json").write_bytes(data)
                rec = dict(title="Example study", url="https://doi.org/10.0000/example",
                           authors=["Example A"], year=2025,
                           metadata_sha256=review.digest(data))
                if retrieved:
                    rec["metadata_retrieved"] = retrieved
                rep, _ = metadata_check.inspect(d, "S1", rec, on=on)
                self.assertEqual(rep["errors"], errors)
                self.assertEqual(rep["warnings"], warnings)
                self.assertEqual(rep["retrieved"], retrieved)
        bad = self.root/"bad"
        bad.mkdir()
        data = json.dumps(meta | dict(is_retracted=False)).encode()
        (bad/"S1.metadata.json").write_bytes(data)
        rep, _ = metadata_check.inspect(bad, "S1", dict(
            title="Example study", url="https://doi.org/10.0000/example", authors=["Example A"],
            year=2025, metadata_sha256=review.digest(data), metadata_retrieved="2026/05/01"), on=on)
        self.assertEqual(rep["errors"], ["S1:invalid_metadata"])

    def test_presets_set_the_allowed_age(self):
        for preset, age, stale in (("fast_moving", 40, True), ("default", 40, False),
                                   ("archival", 300, False), ("default", 300, True)):
            with self.subTest(preset=preset, age=age):
                self.start(self.COMMENTS, self.RAW)
                self.put("policy.json", dict(mode="public", external_approved=True,
                                             metadata_freshness=preset))
                self.record(metadata_retrieved=self.days_ago(age))
                report = self.check()
                self.assertEqual("S1:retraction_status_stale" in report["review_required"], stale)
        self.put("policy.json", dict(mode="public", external_approved=True, metadata_max_age_days=0))
        with self.assertRaisesRegex(review.Invalid, "freshness"):
            self.check()

    def test_stale_and_undated_need_a_dated_recheck(self):
        for retrieved, code in ((self.days_ago(400), "S1:retraction_status_stale"),
                                (None, "S1:retraction_status_undated")):
            with self.subTest(code=code):
                self.start(self.COMMENTS, self.RAW)
                self.record(metadata_retrieved=retrieved)
                report = self.check()
                self.assertIn(code, report["review_required"])
                self.assertNotEqual(report["verdict"], "submission_ready")
                (hold,) = self.hold(report)
                today = metadata_check.today().isoformat()
                self.decide(hold["id"], "rechecked_not_retracted", checked_on=today,
                            checked_where="Publisher page")
                report = self.check()
                self.assertNotIn(code, report["review_required"])
                self.assertIn("S1:retraction_rechecked", report["warnings"])
                self.assertEqual(report["bibliography"]["S1"]["metadata"]["freshness"], "rechecked")

    def test_an_old_or_future_recheck_does_not_extend_the_date(self):
        self.record(metadata_retrieved=self.days_ago(400))
        (hold,) = self.hold(self.check())
        for checked_on in (self.days_ago(200), self.days_ago(-5), "yesterday", self.days_ago(500)):
            with self.subTest(checked_on=checked_on):
                self.decide(hold["id"], "rechecked_not_retracted", checked_on=checked_on,
                            checked_where="Publisher page")
                report = self.check()
                self.assertIn("S1:retraction_status_stale", report["review_required"])
                self.assertEqual(self.hold(report)[0]["state"], "invalid")

    def test_a_signed_attestation_does_not_refresh_metadata(self):
        """The attestation signs the comparison, never the retrieval date: still stale."""
        self.record(metadata_retrieved=self.days_ago(400))
        report = self.check()
        self.assertIn("S1:retraction_status_stale", report["review_required"])
        self.assertNotIn("metadata_retrieved", json.dumps(report.get("attestation") or {}))

    def test_a_retraction_found_on_recheck_fails(self):
        self.record(metadata_retrieved=None)
        (hold,) = self.hold(self.check())
        self.decide(hold["id"], "retracted_or_notice")
        report = self.check()
        self.assertIn("S1:retraction_or_notice", report["fail"])
        self.assertEqual(report["verdict"], "blocked")

    def test_future_date_blocks_and_fresh_date_needs_nothing(self):
        self.record(metadata_retrieved=self.days_ago(-3))
        self.assertIn("S1:retraction_status_future", self.check()["fail"])
        self.start(self.COMMENTS, self.RAW)
        self.record()
        report = self.check()
        self.assertEqual(self.hold(report), [])
        self.assertFalse([c for c in report["review_required"] if "retraction" in c])


class Budget(unittest.TestCase):
    """I-19: the approved limit, reservations and spend are kept per case; unknown spend counts."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = review.initialize("## R1.1\nExplain the example.", self.root/"case")
        (self.case/"queries.txt").write_text("example sample\nexample limitations\nexample method\n",
                                             encoding="utf-8")
        (self.case/"policy.json").write_text(review.pretty(dict(mode="public", external_approved=True)),
                                             encoding="utf-8")
        self.registry = self.root/"registry"
        self.calls = []
        self.enterContext(mock.patch.dict(os.environ, CONTEXT_DEV_API_KEY="synthetic"))
        # The transport below the stub is also closed, so a regression cannot reach the network.
        self.enterContext(mock.patch("scholar.urllib.request.build_opener"))
        # Patched once for the whole test (patching per thread could restore the real function
        # while another thread still runs). Each call reads its own settings from the thread.
        self.local = threading.local()
        self.enterContext(mock.patch.object(scholar, "post", self.post))

    def post(self, body, token):
        self.calls.append(body["query"])
        time.sleep(self.local.delay)
        if self.local.fail:
            raise OSError("network down")
        meta = {"credits_consumed": self.local.credits} if self.local.credits is not None else {}
        return {"data": [], "has_more": False, "key_metadata": meta}

    def fetch(self, line, budget, credits=None, fail=False, delay=0.0, registry=True):
        key = scholar.prepare(self.case, line, 1)[1]
        self.local.credits, self.local.fail, self.local.delay = credits, fail, delay
        return scholar.fetch(self.case, line, 1, key, budget, self.registry if registry else None)

    def test_raising_the_limit_by_argument_is_refused(self):
        self.fetch(1, 1, credits=1)
        with self.assertRaisesRegex(scholar.Problem, "budget_change_needs_approval"):
            self.fetch(2, 2, credits=1)
        self.assertEqual(len(self.calls), 1)
        code, old = scholar.approval_code(self.case, 2, self.registry)
        self.assertEqual(old, 1)
        with self.assertRaisesRegex(scholar.Problem, "budget_change_needs_approval"):
            scholar.approve_budget(self.case, 2, "0" * 16, self.registry)
        scholar.approve_budget(self.case, 2, code, self.registry)
        self.fetch(2, 2, credits=1)
        self.assertEqual(len(self.calls), 2)

    def test_actual_spend_over_the_reservation_stops_further_calls(self):
        self.fetch(1, 3, credits=3)
        self.assertEqual(scholar.budget_state(self.case, self.registry),
                         dict(approved=3, spent=3, reserved=0, unknown=0, committed=3))
        with self.assertRaisesRegex(scholar.Problem, "case_budget_exhausted"):
            self.fetch(2, 3, credits=1)
        self.assertEqual(len(self.calls), 1)

    def test_network_failure_keeps_the_reservation(self):
        with self.assertRaises(OSError):
            self.fetch(1, 1, fail=True)
        self.assertEqual(scholar.budget_state(self.case, self.registry)["unknown"], 1)
        with self.assertRaisesRegex(scholar.Problem, "case_budget_exhausted"):
            self.fetch(2, 1, credits=1)
        self.assertEqual(len(self.calls), 1)

    def test_unreported_spend_stays_counted(self):
        self.fetch(1, 2)
        state = scholar.budget_state(self.case, self.registry)
        self.assertEqual((state["spent"], state["unknown"]), (0, 1))

    def test_deleted_ledger_or_restored_copy_stops_calls(self):
        self.fetch(1, 3, credits=1)
        folder = self.case/"scholar"
        shutil.copy(folder/scholar.BUDGET_FILE, self.root/"old.sqlite3")
        self.fetch(2, 3, credits=1)
        shutil.copy(self.root/"old.sqlite3", folder/scholar.BUDGET_FILE)
        with self.assertRaisesRegex(scholar.Problem, "budget_history_inconsistent"):
            self.fetch(3, 3, credits=1)
        (folder/scholar.BUDGET_FILE).unlink()
        with self.assertRaisesRegex(scholar.Problem, "budget_history_inconsistent"):
            self.fetch(3, 3, credits=1)
        # Without the outside record, the paid caches still show the history.
        with self.assertRaisesRegex(scholar.Problem, "budget_history_inconsistent"):
            self.fetch(3, 3, credits=1, registry=False)
        self.assertEqual(len(self.calls), 2)

    def test_parallel_requests_reserve_exclusively(self):
        results = []

        def one(line):
            try:
                self.fetch(line, 1, credits=1, delay=0.2)
                results.append("fetched")
            except scholar.Problem as exc:
                results.append(str(exc))
        threads = [threading.Thread(target=one, args=(n,)) for n in (1, 2, 3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), ["case_budget_exhausted", "case_budget_exhausted", "fetched"])
        self.assertEqual(len(self.calls), 1)

    def test_v21_reservation_files_count_as_unknown_spend(self):
        folder = self.case/"scholar"
        folder.mkdir()
        (folder/"reserved-1.json").write_text(json.dumps({"request_sha256": "a" * 64}))
        with self.assertRaisesRegex(scholar.Problem, "case_budget_exhausted"):
            self.fetch(1, 1, credits=1)
        self.assertEqual(self.calls, [])

    def test_cli_shows_and_changes_the_limit(self):
        import io
        import sys
        self.fetch(1, 1, credits=1)

        def cli(*args):
            out = io.StringIO()
            argv = ["scholar.py", "budget", str(self.case), "--registry", str(self.registry), *args]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(sys, "stdout", out):
                self.assertEqual(scholar.main(), 0, out.getvalue())
            return json.loads(out.getvalue())
        self.assertEqual(cli()["approved"], 1)
        code = cli("--budget", "4")["approval_code"]
        self.assertEqual(cli("--budget", "4", "--approve", code)["approved"], 4)


class QueryVariants(unittest.TestCase):
    """I-20: case, spacing, closing punctuation and the result limit do not make a new search."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = review.initialize("## R1.1\nExplain the example.", Path(tmp.name)/"case")

    def errors(self, text):
        (self.case/"queries.txt").write_text(text, encoding="utf-8")
        return review.queries(self.case, preflight=False)["errors"]

    def test_variants_are_refused(self):
        for second in ("error reduction method.", "Error  Reduction Method", "error reduction method 。",
                       "error reduction method?!", "ＥＲＲＯＲ reduction method"):
            with self.subTest(second=second):
                self.assertIn("query_2:duplicate_query_variant",
                              self.errors("error reduction method\n" + second + "\n"))

    def test_meaningful_symbols_are_kept(self):
        for first, second in (('"error rate" method', "error rate method"),
                              ("doi:10.0000/a.b", "doi:10.0000/a"),
                              ("(error OR bias) method", "error OR bias method"),
                              ("error -bias", "error bias")):
            with self.subTest(first=first):
                self.assertEqual(self.errors(first + "\n" + second + "\n"), [])

    def test_same_query_with_another_limit_is_one_search(self):
        (self.case/"queries.txt").write_text("example analysis\n", encoding="utf-8")
        links = []
        for limit, purpose in ((2, "support"), (3, "challenge")):
            body, _, _ = scholar.prepare(self.case, 1, limit)
            data = [dict(id="doi:10.0000/example", title="Example study", url="https://doi.org/10.0000/example")]
            scholar.cache(self.case, 1, limit, body | dict(response=dict(data=data)), "import")
            links.append(scholar.trace(self.case, 1, limit, purpose)[0])
        with self.assertRaisesRegex(scholar.Problem, "duplicate_query"):
            scholar.audit(self.case, dict(title="Example study", url="https://doi.org/10.0000/example",
                                          doi="10.0000/example", searches=links))


class IdentifierAndUrl(p1a.Case):
    """I-21: the candidate's identifier and its URL are checked and reported separately."""

    REC = dict(title="Example study", url="https://doi.org/10.0000/example", doi="10.0000/example")

    def row(self, **changes):
        return dict(id="doi:10.0000/example", title="Example study",
                    url="https://doi.org/10.0000/example") | changes

    def test_states(self):
        cases = [
            (self.row(), "match", "match", True, False),
            (self.row(url="https://doi.org/10.0000/other"), "match", "mismatch", False, True),
            (self.row(url="https://publisher.example/doi/10.0000/other"), "match", "mismatch", False, True),
            (self.row(url="https://publisher.example/doi/10.0000/EXAMPLE"), "match", "match", True, False),
            (self.row(url="https://publisher.example/article/123"), "match", "unverified", True, False),
            (self.row(id="doi:10.0000/other"), "mismatch", "match", False, False),
        ]
        for row, id_state, url_state, same, conflict in cases:
            with self.subTest(row=row):
                result = scholar.compare(row, self.REC)
                self.assertEqual((result["id"], result["url"]), (id_state, url_state))
                self.assertEqual(scholar.same_paper(row, self.REC), same)
                self.assertEqual(scholar.url_conflict(row, self.REC), conflict)

    def test_arxiv_versions(self):
        rec = dict(title="Example study", url="https://arxiv.org/abs/2401.00001v1")
        for row, id_state, url_state in (
                (dict(id="arxiv:2401.00001v1", url="https://arxiv.org/abs/2401.00001v2"), "match", "version_mismatch"),
                (dict(id="arxiv:2401.00001v2", url="https://arxiv.org/abs/2401.00001v1"), "version_mismatch", "match"),
                (dict(id="arxiv:2401.00001", url="https://arxiv.org/abs/2401.00001v1"), "match", "match")):
            with self.subTest(row=row):
                result = scholar.compare(dict(row, title="Example study"), rec)
                self.assertEqual((result["id"], result["url"]), (id_state, url_state))

    def search(self, url):
        """The fixture paper, with the support search returning the given URL."""
        passage = "Ours reached 40% and the baseline 30%"
        self.paper(passage + p1a.DOI, passage + p1a.SOURCE)
        rec = review.parse(review.read(self.run/"S1.source.json"))
        links = []
        for i, purpose in enumerate(("support", "challenge"), 1):
            body, key, path = scholar.prepare(self.run, i, 2)
            path.unlink()
            rows = [self.row(url=url)] if i == 1 else []
            scholar.cache(self.run, i, 2, body | dict(response=dict(data=rows)), "import")
            links.append(scholar.trace(self.run, i, 2, purpose)[0])
        rec["searches"] = links
        self.ev["sources"]["S1"]["record_sha256"] = self.put("S1.source.json", rec)
        self.save()
        return self.check()

    def test_report_marks_conflict_and_unverified_separately(self):
        report = self.search("https://doi.org/10.0000/other")
        self.assertIn("S1:url_identifier_mismatch", report["fail"])
        self.assertEqual(report["verdict"], "blocked")
        self.start(self.COMMENTS, self.RAW)
        report = self.search("https://publisher.example/article/123")
        self.assertNotIn("S1:url_identifier_mismatch", report["fail"])
        self.assertIn("S1:url_unverified", report["warnings"])
        self.assertEqual(report["bibliography"]["S1"]["search"]["details"][0]["url_check"], ["unverified"])
        self.start(self.COMMENTS, self.RAW)
        report = self.search("https://doi.org/10.0000/example")
        self.assertNotIn("S1:url_unverified", report["warnings"])
        self.assertEqual(report["fail"], [])


if __name__ == "__main__":
    unittest.main()
