"""End-to-end regression tests with synthetic comments, papers, and search responses."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import metadata_check
import review
import scholar


def pdf_of(path, *lines, color=(0, 0, 0)):
    """A stand-in for the author's compiled PDF (v2.2, I-15). Nothing is compiled from TeX."""
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((72, 72 + 18*i), line, fontsize=11, color=color)
    path.write_bytes(doc.tobytes())
    doc.close()


class FinalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.raw = "Example question.\n\nExample comment."
        self.comments = "## R1.Q1\nExample question.\n## AC.1\nExample comment."
        self.run = review.initialize(self.comments, self.root, raw=self.raw)
        self.evidence = review.parse(review.read(self.run/"evidence.json"))
        for item in self.evidence["issues"].values():
            item.update(manuscript="見本", basis="見本の説明", limitations="見本の限界", decision="answer")
        self.put("evidence.json", self.evidence)
        self.answer()

    def put(self, name, data):
        text = data if isinstance(data, str) else review.pretty(data)
        (self.run/name).write_bytes(text.encode())
        return review.digest(text.encode())

    def answer(self, first="Example answer.", second="Example text."):
        self.put("response.md", f"## R1.Q1\n{first}\n\n## AC.1\n{second}\n")

    def check(self):
        return review.check(self.run, strict=True)[0]

    def gate(self, expected=(("R1.Q1", "Example answer."), ("AC.1", "Example text.")), **kw):
        """r3.1: sentences that no rule classifies wait; improper decisions clear nothing; a proper
        decision clears them (confirmation_gates.gate)."""
        import confirmation_gates
        return confirmation_gates.gate(self, self.run, list(expected), **kw)

    def test_raw_coverage_and_offsets(self):
        self.gate()  # r3.1
        self.assertEqual(self.check()["errors"], [])
        for key, (start,end) in self.check()["coverage"].items():
            self.assertEqual(self.raw[start:end], review.sections(self.comments)[key])
        for raw in (self.raw+" Extra.", self.raw.replace("\n"," Extra.\n",1),
                    self.raw.replace("question","comment"), "Example comment.\nExample question."):
            with self.subTest(raw=raw):
                with self.assertRaises(review.Invalid):
                    review.initialize(self.comments, self.root, raw=raw)
                self.put("raw_reviews.txt", raw)
                self.assertTrue(review.export(self.run, strict=True)["errors"])
        self.assertFalse(list(self.run.glob("checked-*")))

    def test_old_case_is_not_strict(self):
        self.gate()  # r3.1
        for name in ("raw_reviews.txt","policy.json"):
            (self.run/name).unlink()
        expected = {"raw_review_not_supplied", "policy_unrecorded"}
        report = review.check(self.run)[0]
        # v2.2: there is no lenient check. Missing inputs are review items in every mode,
        # so the case is draft_only, never blocked and never submission_ready.
        self.assertEqual(report["fail"], [])
        self.assertEqual(set(report["review_required"]), expected)
        self.assertEqual(report["verdict"], "draft_only")
        self.assertEqual(set(self.check()["errors"]),expected)

    def test_no_revision_evidence_no_completion(self):
        for verb in ("clarified","edited","reworded","changed","corrected","revised","updated","added"):
            for claim in (f"We {verb} the definition.", f"We have {verb} the definition. Example.",
                          f"The definition was {verb}."):
                with self.subTest(claim=claim):
                    self.answer(claim)
                    self.assertIn("R1.Q1:completion_requires_manual_review",self.check()["errors"])
        self.answer("We will clarify the definition.")
        self.gate([("AC.1", "Example text.")])  # r3.1
        self.assertFalse(self.check()["errors"])

    def test_revision_and_review_are_bound_to_inputs(self):
        claim = "We clarified the definition."
        self.answer(claim)
        self.put("original.tex", "Example A.\n")
        self.put("revised.tex", "Example B.\n")
        self.put("changes.json", {"R1.Q1":[dict(before="Example A.", after="Example B.",answer=claim)]})
        # v2.2 (I-15): a source diff alone does not show that a reader sees the change.
        self.assertIn("R1.Q1:revision_render_unverified", self.check()["review_required"])
        pdf_of(self.run/"revised.pdf", "Example B.")
        self.gate([("AC.1", "Example text.")])  # r3.1
        report = self.check()
        self.assertEqual(report["revision_display"], [dict(issue="R1.Q1", status="verified_in_pdf",
                                                           conditional=False)])
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["verdict"], "submission_ready")
        self.assertEqual(report["axes"]["independence"]["reason"], "self_check_only")
        self.assertEqual(report["revision_ids"], ["R1.Q1"])
        required = review.export(self.run,"submission",mandatory=True,strict=True)
        self.assertIn("independent_signature_required",required["errors"])
        self.assertEqual(required["refused"],"verdict_not_submission_ready")
        # v2.2: an unsigned or v2.1-style decision file is read-only history. It neither
        # confirms anything nor counts as an independent check.
        record = dict(snapshot=report["snapshot"],response_sha256=report["response_sha256"],
                      issues={key:dict(approved=True,reason="Example") for key in self.evidence["issues"]})
        self.put("independent.json",record)
        legacy = review.check(self.run,True,strict=True)[0]
        self.assertIn("legacy_attestation_ignored",legacy["review_required"])
        self.assertEqual(legacy["verdict"],"draft_only")
        self.assertEqual(legacy["independent"],"legacy")
        self.assertEqual(self.check()["axes"]["independence"]["status"],"not_applicable")
        done = review.export(self.run,"internal",strict=True,contents=("diff",))
        self.assertEqual(done["files"],["revision.diff"])
        self.assertIn("-Example A.\n+Example B.",review.read(self.run/done["folder"]/"revision.diff"))
        record["issues"]["AC.1"]["approved"] = False
        self.put("independent.json",record)
        self.assertIn("independent_review_rejected",self.check()["fail"])
        record["issues"]["AC.1"]["approved"] = True
        self.put("independent.json",record)
        self.put("revised.tex", "Example C.\n")
        blocked = review.export(self.run,"submission",mandatory=True,strict=True)
        self.assertIn("R1.Q1:completion_requires_manual_review",blocked["errors"])
        self.assertNotIn("folder",blocked)

    def test_structural_numbers_do_not_excuse_counts(self):
        self.answer("See Section 5 and Table 2.", "Reviewer 2 refers to line 120.")
        result=self.check()
        self.assertFalse(result["errors"])
        self.assertIn("R1.Q1:structural_reference_unverified",result["warnings"])
        for phrase in ("Two annotators", "three new datasets", "twenty benchmarks",
                       "twelve participants", "Several expert annotators","12 samples","23%"):
            self.answer("See Table 2. "+phrase+".")
            self.assertIn("R1.Q1:unsupported_quantitative_claim",self.check()["errors"])

    def test_three_requests_need_three_answers(self):
        text="Please explain A. Please describe B. Also report C."
        self.put("reviews.md",self.comments.replace("Example question.",text))
        self.put("raw_reviews.txt",self.raw.replace("Example question.",text))
        # v2.2 (I-13): requests are linked to answer sentences automatically; a request with
        # no answer sentence is held. Before, any unmapped multi-request answer was held.
        self.answer("Example A. Example B.")
        self.assertIn("R1.Q1:request_unresolved",self.check()["errors"])
        self.assertEqual(review.check(self.run)[0]["verdict"],"draft_only")
        self.answer("Example A. Example B. Example C.")
        self.assertNotIn("R1.Q1:request_unresolved",self.check()["errors"])
        rows=review.request_template({"R1.Q1":text})["R1.Q1"]
        self.assertEqual(len(rows),3)
        for row,letter in zip(rows,"ABC"):
            row["answer"]="Example "+letter+"."
        self.evidence["issues"]["R1.Q1"]["responses"]=rows
        self.put("evidence.json",self.evidence)
        self.gate([("R1.Q1", "Example A."), ("R1.Q1", "Example B."), ("R1.Q1", "Example C."),
                   ("AC.1", "Example text.")])  # r3.1
        report=self.check()
        self.assertFalse(report["errors"])
        self.assertEqual(report["request_map"]["R1.Q1"][2]["answer_span"],[22,32])
        self.assertNotIn("Please explain",json.dumps(report))
        self.answer("Example A.")
        self.assertIn("R1.Q1:stale_answer_span",self.check()["errors"])

    def test_request_order_merge_and_ambiguity(self):
        self.assertEqual(len(review.requests_for("Could you explain A and also report B?")),2)
        text="見本は？理由は？"
        rows=[dict(request="見本は？",answer="例文"),dict(request="理由は？",answer="理由")]
        check=review.request_status
        self.assertEqual(len(check(text,"例文と理由",dict(responses=rows))),2)
        with self.assertRaisesRegex(review.Invalid,"request_text_mismatch"):
            check(text,"例文と理由",dict(responses=rows[::-1]))
        with self.assertRaisesRegex(review.Invalid,"stale_answer_span"):
            check(text,"例文と理由と例文",dict(responses=rows))
        merged=dict(responses=[dict(request=text,answer="例文")])
        with self.assertRaisesRegex(review.Invalid,"request_merge_reason_required"):
            check(text,"例文",merged)
        self.assertEqual(len(check(text,"例文",merged|dict(merge_reason="見本の理由を一文で回答"))),1)

    def test_fenced_headings_and_unresolved_inputs(self):
        doc="## R1.1\n#### Example\n~~~text\n## AC.1\n~~~\n###### Example"
        self.assertEqual(list(review.sections(doc)),["R1.1"])
        with self.assertRaisesRegex(review.Invalid,"unclosed_code_fence"):
            review.sections(doc+"\n~~~")
        self.put("revised.tex",r"\input{sample}")
        self.assertIn("tex:incomplete_manuscript",self.check()["errors"])

    def test_unsupported_completed_claim_variants(self):
        for claim in ("We additionally conducted an ablation study.",
                      "An experiment was additionally performed.",
                      "We have already tested the model.", "We reran the experiment.",
                      "The revised manuscript now includes a new ablation.",
                      "Our new length-controlled experiments demonstrate an improvement.",
                      "追加実験で確認しました。"):
            with self.subTest(claim=claim):
                self.answer(claim)
                self.assertIn("R1.Q1:completion_requires_manual_review",self.check()["errors"])
        self.answer("We plan to perform the requested analysis.")
        self.gate([("AC.1", "Example text.")])  # r3.1
        self.assertFalse(self.check()["errors"])

    def test_no_diff_from_user_supplied_field(self):
        self.put("evidence.json",self.evidence | {"_revision_diff":"Example"})
        for kind in ("draft","submission","internal"):
            with self.assertRaisesRegex(review.Invalid, "reserved_revision_diff"):
                review.export(self.run,kind,strict=True,
                              contents=("diff",) if kind=="internal" else ())
        self.assertFalse(list(self.run.glob("checked-*")))

    def test_draft_copy_blocked_but_public_doi_allowed(self):
        self.answer("Example sample words in this text. See doi:10.1234/example.1.")
        self.put("queries.txt",'"sample words" in this text\ndoi:10.1234/example.1')
        self.assertEqual(review.queries(self.run,preflight=False)["errors"],["query_1:copied_passage"])
        self.put("private.txt","example.1")
        self.assertIn("query_2:private_term",review.queries(self.run,preflight=False)["errors"])

    def paper(self):
        self.put("queries.txt","example sample\nexample limitations")
        title = "Example study"
        url = "https://doi.org/10.0000/example"
        sha = self.put("S1.metadata.json",dict(DOI="10.0000/example",title=[title],
                author=[dict(given="Example",family="A")],issued={"date-parts":[[2025]]}))
        links = []
        for i, purpose in enumerate(("support","challenge"),1):
            body, _, _ = scholar.prepare(self.run,i,2)
            rows = [dict(id="doi:10.0000/example",title=title,url=url)] if i==1 else []
            scholar.cache(self.run,i,2,body | dict(response=dict(data=rows)), "import")
            links.append(scholar.trace(self.run,i,2,purpose)[0])
        passage = "Example finding (doi:10.0000/example) [S1]."
        return dict(title=title,url=url,origin="search",authors=["Example A"],year=2025,
                    passages=[passage],finding="Example finding doi:10.0000/example",
                    locator="Example section",searches=links,metadata_sha256=sha,
                    # v2.2 (I-12): a "no retraction" result is current only with a retrieval date.
                    metadata_retrieved=metadata_check.today().isoformat())

    def use(self, paper):
        self.answer(second=paper["passages"][0])
        self.evidence["issues"]["AC.1"]["sources"] = ["S1"]
        src = {name:paper[name] for name in ("url","finding","locator")}
        src.update(verified=True,record_sha256=self.put("S1.source.json",paper))
        self.evidence["sources"] = {"S1":src}
        self.put("evidence.json", self.evidence)
        return self.check()

    def test_offline_search_metadata_to_clean_response(self):
        paper = self.paper()
        result = self.use(paper)
        self.assertIn("R1.Q1:claim_unclassified", result["review_required"])  # r3.1
        self.gate([("R1.Q1", "Example answer.")])
        result = self.check()
        # v2.2 names the independence requirement that v2.1 applied only at export time.
        self.assertEqual(set(result["errors"]),{"S1:primary_source_review_required",
                                                "reviewer_key_pin_required",
                                                "independent_signature_required"})
        self.assertEqual(result["fail"],[])
        self.assertEqual(result["verdict"],"draft_only")
        self.assertIn("S1:imported_search_unverified",result["warnings"])
        self.assertIn("S1:challenge_no_candidates",result["warnings"])
        self.assertIn("S1:retraction_unconfirmed",result["warnings"])
        self.assertEqual(result["bibliography"]["S1"]["search"]["matches"],1)
        self.assertNotIn("folder", review.export(self.run,"submission",strict=True))
        done = review.export(self.run,"draft")
        self.assertTrue(done["folder"].startswith("drafts/draft-"))
        folder = self.run/done["folder"]
        # v2.2: the draft folder holds the converted text only; the check record is private
        # and kept apart under records/.
        self.assertEqual(sorted(p.name for p in folder.iterdir()),["response.md"])
        clean = review.read(folder/"response.md")
        self.assertIn("doi:10.0000/example",clean)
        self.assertNotIn("[S1]",clean)
        self.assertEqual(review.digest(clean.encode()),done["response_sha256"])
        record = json.loads(review.read(self.run/done["record"]))
        self.assertEqual(record["verdict"],"draft_only")
        self.assertEqual(record["errors"],done["errors"])
        path = next((self.run/"scholar").glob("*.json"))
        self.put(path,review.parse(review.read(path)) | {"credits_used":2})
        self.assertIn("S1:invalid_search_evidence",self.check()["errors"])

    def test_direct_source_is_not_an_escape(self):
        paper=self.paper()
        report=self.use(paper | {"origin":"direct","searches":[]})
        self.assertIn("S1:no_balanced_search_recorded",report["warnings"])
        self.assertIn("S1:primary_source_review_required",report["errors"])
        self.assertEqual(review.check(self.run)[0]["verdict"],"draft_only")
        refused = review.export(self.run,"submission",strict=True)
        self.assertEqual(refused["refused"],"verdict_not_submission_ready")
        self.assertNotIn("folder",refused)

    def test_signed_primary_review_bound_to_snapshot(self):
        import attestation as att
        import secrets
        self.use(self.paper())
        keys=self.root/"keys"
        pw=secrets.token_hex(24).encode()
        att.keygen(keys,pw)
        policy=review.parse(review.read(self.run/"policy.json"))
        self.put(self.run/"policy.json",policy | {"reviewer_key_sha256":att.fingerprint_file(keys/att.PUBLIC)})
        for checked in (False,True):
            target=self.root/str(checked)
            att.packet(self.run,target,strict=True,include_reviews=True,include_evidence=True)
            record=review.parse(review.read(target/att.RECORD))
            self.assertIsNone(record["source_reviews"]["S1"]["checked"])
            for item in record["issues"].values():
                item.update(approved=True,reason="Example")
            record["source_reviews"]["S1"].update(checked=checked,reason="Example section")
            (target/att.RECORD).write_bytes(att._json(record))
            att.sign(target,keys/att.PRIVATE,pw)
            for name in (att.SIGNATURE,att.RECORD):
                (self.run/name).write_bytes((target/name).read_bytes())
            report=review.export(self.run,"submission",strict=True,reviewer_key=keys/att.PUBLIC)
            # v2.2 (P0): a v2.1 signed decision is read-only history. It never confirms the
            # primary source, so the case is never submission_ready; an explicit rejection that
            # still refers to the current snapshot keeps blocking.
            self.assertEqual(report["verdict"],"draft_only" if checked else "blocked")
            self.assertEqual(report["refused"],"verdict_not_submission_ready")
            self.assertEqual(report["pending_sources"],["S1"])
            self.assertIn("legacy_attestation_ignored",report["errors"])
            if not checked:
                draft=review.export(self.run,"draft",reviewer_key=keys/att.PUBLIC)
                self.assertIn("S1:primary_source_rejected",draft["fail"])
                self.assertEqual(draft["withheld"],"verdict_blocked")
                self.assertIn("S1:primary_source_rejected",review.check(self.run)[0]["fail"])
        self.assertIn("S1:primary_source_review_required",self.check()["errors"])
        self.put("S1.metadata.json",{})
        report=review.export(self.run,"submission",strict=True,reviewer_key=keys/att.PUBLIC)
        self.assertNotEqual(report["verdict"],"submission_ready")
        self.assertNotIn("folder",report)

    def test_identifier_must_survive_export(self):
        paper = self.paper()
        for text in ("Example finding [S1].","Example doi:10.0000/example-extra [S1].",
                     "Example doi:10.0000/example.other [S1].", "Example doi:10.0000/example+abc [S1]."):
            report = self.use(paper | {"passages":[text]})
            self.assertIn("AC.1:S1:public_identifier_missing",report["errors"])
            for done in (review.export(self.run,"draft"),
                         review.export(self.run,"submission",strict=True)):
                self.assertIn("AC.1:S1:public_identifier_missing",done["errors"])
                self.assertEqual(done["verdict"],"blocked")
                self.assertNotIn("folder",done)
        self.assertTrue(review.cites_identifier("arXiv:2201.00001v1.", {"arxiv":"2201.00001v1"}))
        self.assertFalse(review.cites_identifier("arXiv:2201.00001v12.", {"arxiv":"2201.00001v1"}))

    def test_signed_quantities_and_omitted_materials(self):
        import attestation as att
        import secrets
        paper=self.paper()
        paper.update(finding="Group A 12 cases, total 30 cases.",
                     passages=["Group A 12 cases (doi:10.0000/example) [S1]."])
        self.assertIn("S1:additional_finding_values",self.use(paper)["warnings"])
        keys=self.root/"keys"
        pw=secrets.token_hex(24).encode()
        att.keygen(keys,pw)
        self.put("policy.json",dict(mode="local",reviewer_key_sha256=att.fingerprint_file(keys/att.PUBLIC)))
        minimal=self.root/"minimal"
        att.packet(self.run,minimal,strict=True)
        self.assertNotIn("quantities",review.parse(review.read(minimal/att.RECORD))["source_reviews"]["S1"])
        for complete in (False,True):
            directory=self.root/str(complete)
            att.packet(self.run,directory,strict=True,include_reviews=True,include_evidence=True)
            record=review.parse(review.read(directory/att.RECORD))
            for item in record["issues"].values():
                item.update(approved=True,reason="Example")
            proof=record["source_reviews"]["S1"]
            proof.update(checked=True,reason="Example table")
            rows=proof["quantities"]
            self.assertEqual([r["value"] for r in rows],["12","30"])
            if complete:
                rows[0].update(target="Group A",unit="cases",locator="Table 1",
                               answer_quote="Group A 12 cases",finding_quote="Group A 12 cases")
                rows[1].update(target="total",unit="cases",locator="Table 1",finding_quote="total 30 cases")
            (directory/att.RECORD).write_bytes(att._json(record))
            att.sign(directory,keys/att.PRIVATE,pw)
            for name in (att.SIGNATURE,att.RECORD):
                (self.run/name).write_bytes((directory/name).read_bytes())
            report=review.export(self.run,"submission",strict=True,reviewer_key=keys/att.PUBLIC)
            # v2.2 (P0): v2.1 signed quantity reviews are legacy history, complete or not.
            # The completeness rule for quantities is re-checked against the v2.2 record in
            # test_v22_p1a (see TEST-CHANGES.md).
            self.assertEqual(report["verdict"],"draft_only")
            self.assertIn("legacy_attestation_ignored",report["errors"])
            self.assertIn("S1:primary_source_review_required",report["errors"])
            self.assertNotIn("folder",report)

    def test_bibliography_and_search_gate(self):
        paper = self.paper()
        for key in ("year","authors"):
            without = paper.copy()
            del without[key]
            self.assertIn("S1:bibliography_unverified",self.use(without)["errors"])
        self.assertIn("S1:one_sided_search",self.use(paper | {"searches":paper["searches"][:1]})["errors"])
        self.assertIn("S1:conflicting_origin",self.use(paper | {"origin":"direct"})["errors"])
        self.assertIn("S1:uncached_search",self.use(paper | {"searches":[]})["errors"])
        self.assertIn("S1:metadata_year_mismatch",self.use(paper | {"year":2024})["errors"])
        self.use(paper)
        self.put("S1.metadata.json",{})
        self.assertIn("S1:metadata_digest_mismatch",self.check()["errors"])

    def test_pdf_failure_cannot_publish_partial_export(self):
        with patch("report_pdf.write",side_effect=ValueError("Example")):
            done = review.export(self.run,"internal",strict=True,contents=("evidence","pdf"))
        # v2.2 reports the failure as a reason code and commits nothing: not even the
        # evidence table that was generated before the PDF failed.
        self.assertEqual(done["refused"],"pdf_generation_failed")
        self.assertNotIn("folder",done)
        self.assertEqual([p.name for p in (self.run/"internal").iterdir()],[])
        self.assertFalse(list(self.run.glob("checked-*")))
        refused = review.export(self.run,"submission",strict=True,pdf=True)
        self.assertEqual(refused["errors"],["internal_contents_not_allowed_for_submission"])

    def test_pdf_contents(self):
        import report_pdf
        try:
            report_pdf.fonts()
        except ValueError as exc:
            if "font missing" in str(exc):
                self.skipTest("Japanese PDF fonts not installed")
            raise
        try:
            import pymupdf
        except ModuleNotFoundError as exc:
            if exc.name!="pymupdf":
                raise
            self.skipTest("PyMuPDF not installed")
        self.use(self.paper())
        done = review.export(self.run,"internal",strict=True,contents=("pdf",))
        self.assertEqual(done["files"],["review-report.pdf"],done.get("screening"))
        with pymupdf.open(self.run/done["folder"]/"review-report.pdf") as pdf:
            self.assertEqual(len(pdf),2)
            self.assertIn("Example answer.",pdf[0].get_text())
            self.assertIn("doi:10.0000/example",pdf[0].get_text())
            self.assertNotIn("[S1]",pdf[0].get_text())
            self.assertIn("根拠と限界",pdf[1].get_text())
            self.assertIn("撤回",pdf[0].get_text())
            self.assertIn("内部確認用",pdf[0].get_text())
            self.assertIn("draft_only",pdf[0].get_text())
            self.assertIn("手動取込",pdf[1].get_text())
            self.assertNotIn("対象文献を確認",pdf[1].get_text())
            self.assertNotIn("Context.dev",pdf[1].get_text())


if __name__ == "__main__":
    unittest.main()
