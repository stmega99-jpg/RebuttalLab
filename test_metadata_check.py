import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from metadata_check import inspect


class MetadataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = dict(url="https://doi.org/10.0000/example", title="Example study",
                           authors=["Example A"], year=2025)
        self.cross = {"DOI": "10.0000/EXAMPLE", "title": ["Example  Study"],
                      "author": [{"given": "Example", "family": "A"}],
                      "issued": {"date-parts": [[2025, 1, 1]]}}

    def write(self, data, ext="json"):
        raw = data.encode() if isinstance(data, str) else json.dumps(data).encode()
        name = "S1.metadata."+ext
        (self.root / name).write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def report(self, **overrides):
        return inspect(self.root, "S1", self.source | overrides)[0]

    def test_missing_expected(self):
        self.assertEqual(self.report()["status"], "missing")
        self.assertEqual(self.report(metadata_sha256="0"*64)["status"], "blocked")

    def test_crossref(self):
        sha = self.write({"message": self.cross})
        result, manifest = inspect(self.root, "S1", self.source)
        self.assertEqual(manifest, {"S1.metadata.json": sha})
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["retraction_status"], "unknown")
        for overrides in (dict(authors=["Example B"]), dict(title="Example B"), dict(year=2024),
                          dict(metadata_sha256="0"*64), dict(url="https://doi.org/10.0000/other"),
                          dict(doi="10.0000/other"), dict(url="https://example.invalid/")):
            with self.subTest(overrides=overrides):
                self.assertEqual(self.report(**overrides)["status"], "blocked")

    def test_publication_notices(self):
        for direction in ("update-to", "updated-by"):
            for kind, code in (("retraction", "retraction_or_notice"), ("correction", "correction_or_notice")):
                self.write(self.cross | {direction: [{"type": kind}]})
                self.assertIn(code, self.report()["signals"])
                self.assertEqual(self.report()["status"], "blocked")

    def test_openalex(self):
        work = dict(id="https://openalex.org/W123", ids={"doi":self.source["url"]},
                    display_name=self.source["title"], authorships=[{"author":{"display_name":"Example A"}}],
                    publication_year=2025, is_retracted=False)
        self.write(work)
        self.assertEqual(self.report(openalex="W123")["status"], "matched")
        self.assertEqual(self.report(openalex="W124")["status"], "blocked")
        self.write(work | {"is_retracted":True})
        self.assertEqual(self.report()["retraction_status"], "signal")
        self.assertEqual(self.report()["status"], "blocked")
        self.write({"results":[work,work]})
        self.assertEqual(self.report()["status"], "blocked")

    def test_arxiv(self):
        self.write("""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
            <id>http://arxiv.org/abs/2501.00001v2</id>
            <author><name>Example A</name></author>
            <title>Example study</title><published>2025-01-20T00:00:00Z</published>
            </entry></feed>""","xml")
        url = "https://arxiv.org/html/2501.00001"
        self.assertEqual(self.report(url=url+"v2#S1")["status"],"matched")
        self.assertIn("S1:arxiv_version_unpinned",self.report(url=url)["warnings"])
        self.assertIn("S1:metadata_arxiv_mismatch", self.report(url=url+"v1")["errors"])
        self.assertEqual(self.report(url="https://arxiv.org/pdf/2501.00001v2.pdf")["status"],"matched")

    def test_arxiv_html(self):
        html = """<!doctype html><title>[2501.00001v2] Example study</title>
        <link rel="canonical" href="https://arxiv.org/abs/2501.00001">
        <meta name="citation_author" content="Example A">
        <meta name="citation_title" content="Example study">
        <meta name="citation_arxiv_id" content="2501.00001">
        <meta name="citation_date" content="2025/01/20">"""
        self.write(html,"html")
        url = "https://arxiv.org/html/2501.00001v2"
        self.assertEqual(self.report(url=url)["status"], "matched")
        self.write(html.replace("2501.00001v2","2501.00002v2"),"html")
        self.assertEqual(self.report(url=url)["status"], "blocked")

    def test_manual_is_explicitly_marked(self):
        source = self.source | {"url":"https://arxiv.org/abs/2501.00001v2"}
        self.write(source | dict(provider="arxiv_manual"))
        report = self.report(**source)
        self.assertEqual(report["status"], "matched")
        self.assertIn("S1:operator_transcription", report["warnings"])

    def test_html_notices_outside_title(self):
        header="""<title>[2501.00001v2] Example study</title>
        <meta name="citation_author" content="Example A">
        <meta name="citation_title" content="Example study">
        <meta name="citation_arxiv_id" content="2501.00001">
        <meta name="citation_date" content="2025/01/20">"""
        url="https://arxiv.org/abs/2501.00001v2"
        for body,signal in (("<div>withdrawn 15 Aug 2025</div>","retraction_or_notice"),
                            ("<blockquote>This paper has been <b>withdrawn</b> by the authors.</blockquote>",
                             "retraction_or_notice"),
                            ("<div>Correction notice</div>","correction_or_notice")):
            self.write(header+body,"html")
            r=self.report(url=url)
            self.assertEqual(r["status"],"blocked")
            self.assertIn(signal,r["signals"])
        self.write(header+"<script>this paper has been withdrawn</script>Example text","html")
        self.assertEqual(self.report(url=url)["status"],"matched")

    def test_pubmed(self):
        data = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1234</PMID>
        <Article><ArticleTitle>Example <i>study</i></ArticleTitle>
        <AuthorList><Author><CollectiveName>Example A</CollectiveName></Author></AuthorList>
        <ArticleDate><Year>2025</Year></ArticleDate></Article></MedlineCitation>
        </PubmedArticle></PubmedArticleSet>"""
        self.write(data, "xml")
        url = "https://pubmed.ncbi.nlm.nih.gov/1234/"
        self.assertEqual(self.report(url=url)["status"], "matched")
        self.write(data.replace("</MedlineCitation>", '<CommentsCorrectionsList>'
                                '<CommentsCorrections RefType="RetractionIn"/>'
                                '</CommentsCorrectionsList></MedlineCitation>'), "xml")
        self.assertEqual(self.report(url=url)["status"], "blocked")

    def test_pubmed_summary(self):
        self.write({"result":{"uids":["1234"],"1234":{"uid":"1234","title":"Example study",
            "pubdate":"2025 Jan 20","authors":[{"name":"Example A"}],"pubtype":["Article"]}}})
        self.assertEqual(self.report(url="https://pubmed.ncbi.nlm.nih.gov/1234/")["status"], "matched")

    def test_duplicate_format_key_xml_entity_and_malformed(self):
        self.write('{"DOI":"Example","DOI":"Example"}')
        self.assertEqual(self.report()["status"], "blocked")
        self.write(self.cross)
        self.write("<Example/>","xml")
        self.assertEqual(self.report()["status"], "blocked")
        with tempfile.TemporaryDirectory() as root:
            self.root=Path(root)
            for xml in ('<!DOCTYPE example [<!ENTITY a "Example">]><Example>&a;</Example>',
                        '<Example>', '<PubmedArticle/>'):
                self.write(xml, "xml")
                self.assertEqual(self.report()["errors"], ["S1:invalid_metadata"])


if __name__ == "__main__":
    unittest.main()
