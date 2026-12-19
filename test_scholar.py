"""Offline tests for approval, local replay and provenance of public searches."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import review
import scholar


PAPER = dict(id="arxiv:2201.00001v1", title="Example paper",
             url="https://arxiv.org/abs/2201.00001v1")
TOKEN = "example-token"


class ScholarTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = review.initialize("## R1.1\nExplain the example.", Path(temp.name))
        self.put("queries.txt", "example analysis\n\nexample limitations\n")
        self.response = {"data": [dict(PAPER, snippet="Sample excerpt")], "has_more": False}
        self.enterContext(patch.dict(os.environ, CONTEXT_DEV_API_KEY=TOKEN,
                                     # v2.2: the CLI keeps an outside budget record; never the home folder.
                                     REBUTTALLAB_REGISTRY=str(Path(temp.name)/"registry")))
        # No test can send a real request, even if an approval guard regresses.
        opener = self.enterContext(patch("scholar.urllib.request.build_opener"))
        self.transport = opener.return_value.open
        self.transport.return_value = io.BytesIO(json.dumps(self.response).encode())

    def put(self, name, value):
        (self.case/name).write_text(value, encoding="utf-8")

    def policy(self, mode="public", approved=True):
        self.put("policy.json", review.pretty(dict(mode=mode, external_approved=approved)))

    def ingest(self, line=1, limit=2, **overrides):
        body, _, _ = scholar.prepare(self.case, line, limit)
        payload = dict(body, response=self.response, credits_used=1)
        return scholar.cache(self.case, line, limit, payload | overrides, "import")

    def cli(self, action, *options, stdin=b"", expected=0):
        argv = ["scholar.py", action, str(self.case), "--line", "1", "--purpose", "support",
                "--limit", "2", *options]
        output = io.StringIO()
        with patch.object(sys, "argv", argv), patch.object(sys, "stdout", output), \
                patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin))):
            self.assertEqual(scholar.main(), expected, output.getvalue())
        for hidden in (TOKEN, "example analysis", "Sample excerpt", "Example paper",
                       str(self.case), "sample-secret"):
            self.assertNotIn(hidden, output.getvalue())
        return json.loads(output.getvalue())

    def test_plan_binds_query_and_limit_without_reservation(self):
        self.policy()
        body, key, path = scholar.prepare(self.case, 1, 2)
        self.assertEqual(body, {"query": "example analysis", "limit": 2})
        self.assertEqual(self.cli("plan"), dict(request_sha256=key, cached=False,
                                               estimated_max_credits=1))
        self.assertNotEqual(key, scholar.prepare(self.case, 1, 3)[1])
        self.assertEqual(scholar.prepare(self.case, 2, 2)[0]["query"], "example limitations")
        for line, limit in ((0, 2), (3, 2), (1, 0), (1, 6), (True, 2), (1, True)):
            with self.subTest(line=line, limit=limit), self.assertRaises(scholar.Problem):
                scholar.prepare(self.case, line, limit)
        self.assertFalse(path.parent.exists())
        self.transport.assert_not_called()

    def test_policy_approval_budget_and_key_required_before_post(self):
        _, key, path = scholar.prepare(self.case, 1, 2)
        for mode, approved in (("local", True), ("public", False), ("assisted", True)):
            self.policy(mode, approved)
            with self.subTest(mode=mode), self.assertRaisesRegex(scholar.Problem, "policy"):
                scholar.fetch(self.case, 1, 2, key, 1)
        self.policy()
        for approval, budget in ((None, 1), (key, 0), (key, True), (key, -1), ("old", 1)):
            with self.subTest(budget=budget), self.assertRaisesRegex(scholar.Problem, "approval"):
                scholar.fetch(self.case, 1, 2, approval, budget)
        with patch.dict(os.environ, CONTEXT_DEV_API_KEY=""):
            with self.assertRaisesRegex(scholar.Problem, "api_key"):
                scholar.fetch(self.case, 1, 2, key, 1)
        self.put("queries.txt", "different analysis")
        with self.assertRaisesRegex(scholar.Problem, "approval"):
            scholar.fetch(self.case, 1, 2, key, 1)
        self.assertFalse(path.parent.exists())
        self.transport.assert_not_called()

    def test_query_preflight_covers_entire_list_and_private_documents(self):
        self.policy()
        self.put("private.txt", "sample-secret")
        self.put("revised.tex", "We report results in the supplementary material.")
        for unsafe in ("sample-secret", "https://example.invalid",
                       '"report results in the supplementary"', "report, results in the supplementary"):
            self.put("queries.txt", "example analysis\n" + unsafe)
            with self.subTest(query=unsafe):
                self.assertIn("query_or_policy_blocked", self.cli("plan", expected=1)["errors"])
        self.transport.assert_not_called()

    def test_fetch_posts_only_approved_fields_and_reuses_cache_locally(self):
        self.policy()
        body, key, path = scholar.prepare(self.case, 1, 2)
        result = self.cli("fetch", "--approve", key, "--budget", "1")
        request = self.transport.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.context.dev/v1/scholar/search")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data), body)
        self.assertEqual(request.get_header("Authorization"), "Bearer " + TOKEN)
        for file in path.parent.glob("*.json"):
            self.assertNotIn(TOKEN, review.read(file))
        self.policy("local", False)
        with patch.dict(os.environ, CONTEXT_DEV_API_KEY=""):
            self.assertEqual(self.cli("plan")["estimated_max_credits"], 0)
            self.assertEqual(self.cli("fetch"), result)
        self.transport.assert_called_once()
        # v2.2 (I-19): one reservation in the budget ledger. The response reported no spend, so
        # it stays counted as unknown spend.
        self.assertEqual(scholar.budget_state(self.case), dict(
            approved=1, spent=0, reserved=0, unknown=1, committed=1))
        _, other, _ = scholar.prepare(self.case, 2, 2)
        self.policy()
        with self.assertRaisesRegex(scholar.Problem, "case_budget_exhausted"):
            scholar.fetch(self.case, 2, 2, other, 1)

    def test_transport_failure_reserves_one_attempt_and_redacts_diagnostics(self):
        self.policy()
        _, key, path = scholar.prepare(self.case, 1, 2)
        self.transport.side_effect = OSError("sample-secret")
        failed = self.cli("fetch", "--approve", key, "--budget", "1", expected=1)
        self.assertTrue(failed["errors"])
        self.assertFalse(path.exists())
        with self.assertRaisesRegex(scholar.Problem, "case_budget_exhausted"):
            scholar.fetch(self.case, 1, 2, key, 1)
        self.transport.assert_called_once()
        with self.assertRaisesRegex(scholar.Problem, "redirect_refused"):
            scholar.NoRedirect().redirect_request()

    def test_api_credit_receipt_and_redaction(self):
        self.policy()
        _, key, path = scholar.prepare(self.case,1,2)
        response=self.response | {"key_metadata":{"credits_consumed":1,"credits_remaining":999}}
        self.transport.return_value=io.BytesIO(json.dumps(response).encode())
        result=self.cli("fetch","--approve",key,"--budget","1")
        self.assertEqual(result["method"],"rest")
        self.assertEqual(result["credits_used"],1)
        self.assertNotIn("credits_remaining",review.read(path))
        self.assertEqual(self.cli("trace"),result)
        self.transport.assert_called_once()

    def test_import_conflicting_or_invalid_credit_receipt(self):
        for value in (True,-1,2,"1"):
            with self.subTest(value=value), self.assertRaises(scholar.Problem):
                self.ingest(response=self.response|{"key_metadata":{"credits_consumed":value}},
                            credits_used=1)

    def test_local_ingest_keeps_selected_fields_and_never_overwrites(self):
        self.response["data"][0]["account"] = "sample-secret"
        self.response["next_cursor"] = "sample-secret"
        body, key, path = scholar.prepare(self.case, 1, 2)
        data = json.dumps(dict(body, response=self.response, credits_used=1,
                               headers={"Authorization": TOKEN})).encode("utf-8-sig")
        result = self.cli("ingest", stdin=data)
        self.assertEqual(result, self.cli("trace"))
        self.assertEqual(result["credits_used"], 1)
        self.assertEqual(result["papers"], 1)
        self.assertNotIn(TOKEN, review.read(path))
        self.assertNotIn("sample-secret", review.read(path))
        self.assertEqual(result["link"]["sha256"], scholar.digest(scholar.load(path, key, 2)))
        self.cli("ingest", stdin=data, expected=1)
        self.assertEqual(result, self.cli("trace"))
        self.transport.assert_not_called()

    def test_bad_request_or_results_rejected_before_cache_write(self):
        body = scholar.prepare(self.case, 1, 1)[0]
        with self.assertRaisesRegex(scholar.Problem, "request_mismatch"):
            scholar.cache(self.case, 1, 1, dict(body, limit=True, response=self.response), "import")
        for bad in (dict(query="changed"), dict(credits_used=True), dict(credits_used=-1),
                    dict(response={"data": [PAPER]*3}), dict(response={"data": [], "has_more": 1}),
                    dict(response={"data": [dict(PAPER, url="http://example.invalid")]}),
                    dict(response={"data": [dict(PAPER, full_text_url="file:///sample")]}),
                    dict(response={"data": [dict(PAPER, url="https://user@example.invalid")]}),
                    dict(response={"data": [dict(PAPER, id=" ")]})):
            with self.subTest(payload=bad), self.assertRaises(scholar.Problem):
                self.ingest(**bad)
        self.assertFalse((self.case/"scholar").exists())

    def test_corrupt_cache_rejected_without_echo_or_new_post(self):
        record = self.ingest()
        path = scholar.prepare(self.case, 1, 2)[2]
        for field, bad in (("request_sha256", "old"), ("limit", 1), ("provider", "other"),
                           ("method", "other"), ("saved_utc", "invalid"),
                           ("credits_used", "sample-secret"), ("credits_used", False),
                           ("credits_used", -1)):
            with self.subTest(field=field, bad=bad):
                path.write_text(review.pretty(record | {field: bad}), encoding="utf-8")
                self.assertTrue(self.cli("trace", expected=1)["errors"])
        self.transport.assert_not_called()

    def test_support_plus_empty_challenge_and_digest_change(self):
        record = self.ingest()
        self.ingest(line=2, response={"data": []})
        first = scholar.trace(self.case, 1, 2, "support")[0]
        second = scholar.trace(self.case, 2, 2, "challenge")[0]
        source = dict(PAPER, searches=[first, second])
        report=scholar.audit(self.case,source)
        details=report.pop("details")
        self.assertEqual([(d["method"],d["candidates"],d["matched"]) for d in details],
                         [("import",1,True),("import",0,False)])
        # v2.2 (I-21): the URL check is reported beside the identifier check.
        self.assertEqual(report, dict(
            status="matched", purposes=["challenge", "support"], searches=2, matches=1,
            url_conflicts=0, url_verified=True))
        with self.assertRaisesRegex(scholar.Problem, "paper_not_in_results"):
            scholar.audit(self.case, dict(source, title="Another paper"))
        record["result"]["data"][0]["snippet"] = "Changed excerpt"
        path = scholar.prepare(self.case, 1, 2)[2]
        path.write_text(review.pretty(record), encoding="utf-8")
        with self.assertRaisesRegex(scholar.Problem, "stale_or_duplicate_cache"):
            scholar.audit(self.case, source)

    def test_duplicate_search_cannot_be_relabelled_as_challenge(self):
        # v2.2 (I-20): a second line that differs only in case, spacing or closing punctuation is
        # now refused in queries.txt itself, before any search, instead of only at audit time.
        for variant in ("EXAMPLE    analysis", "example analysis.", "Example analysis 。"):
            with self.subTest(variant=variant):
                self.put("queries.txt", "example analysis\n" + variant + "\n")
                self.assertIn("query_2:duplicate_query_variant",
                              review.queries(self.case, preflight=False)["errors"])
                with self.assertRaisesRegex(scholar.Problem, "query_or_policy_blocked"):
                    scholar.prepare(self.case, 2, 3)
        self.put("queries.txt", "example analysis\n")
        self.ingest()
        first = scholar.trace(self.case, 1, 2, "support")[0]
        with self.assertRaisesRegex(scholar.Problem, "duplicate"):
            scholar.audit(self.case, dict(PAPER, searches=[first, dict(first, purpose="challenge")]))

    def test_title_identifier_and_edition_must_agree(self):
        self.assertTrue(scholar.same_paper(dict(PAPER, id="arxiv:2201.00001"), PAPER))
        invalid = dict(PAPER, id="arxiv:bad", url="https://arxiv.org/abs/bad")
        self.assertFalse(scholar.same_paper(invalid, invalid))
        for changed in (dict(id="arxiv:2201.00001v2"), dict(id="arxiv:bad"), dict(id="pmid:1"),
                        dict(url="https://arxiv.org/pdf/2201.00001v2.pdf"),
                        dict(title="Different paper")):
            with self.subTest(changed=changed):
                self.assertFalse(scholar.same_paper(PAPER | changed, PAPER))
        # v2.2 (I-21): a page that cannot show which paper it is leaves the URL unverified; the
        # identifier still decides the match, and the URL state is reported separately.
        page = PAPER | dict(url="https://example.invalid")
        self.assertTrue(scholar.same_paper(page, PAPER))
        self.assertEqual(scholar.compare(page, PAPER)["url"], "unverified")
        self.assertTrue(scholar.url_conflict(PAPER | dict(url="https://arxiv.org/pdf/2201.00001v2.pdf"),
                                             PAPER))
        doi = dict(PAPER, id="doi:10.1234/abc", url="https://doi.org/10.1234/ABC")
        self.assertTrue(scholar.same_paper(doi, doi))
        self.assertFalse(scholar.same_paper(dict(doi, url="https://doi.org/10.1234/def"), doi))
        journal = dict(doi, url="https://example.invalid/paper", doi="10.1234/abc")
        self.assertTrue(scholar.same_paper(journal, journal))
        self.assertFalse(scholar.same_paper(dict(journal, id="doi:10.1234/def"), journal))


if __name__ == "__main__":
    unittest.main()
