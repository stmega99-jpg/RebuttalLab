import json
from pathlib import Path
import tempfile
import unittest

import manuscript


class ManuscriptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        self.answer = "We revised the wording."

    def put(self, name, value):
        if not isinstance(value,str):
            value = json.dumps(value)
        (self.case/name).write_text(value,encoding="utf-8")

    def inspect(self, answer=None):
        return manuscript.inspect(self.case, {"R1.1":answer or self.answer})

    def changes(self, answer=None):
        self.put("original.tex", "Example A")
        self.put("revised.tex", "Example B")
        self.put("changes.json", {"R1.1":[dict(before="Example A",after="Example B",
                                               answer=answer or self.answer)]})

    def test_optional(self):
        report, hashes, diff = self.inspect()
        self.assertFalse(report["errors"] or report["warnings"] or hashes or diff)

    def test_static_citations(self):
        self.put("references.bib",r"""
@string{example="Sample"}
@comment{ignore}
@article{a, title={Example {A}}}
@book(b, title="Example (B)")
@article{c, title={Example C}}""")
        self.put("revised.tex",r"""
\section{Example \textbf{A} \citep[see][p. 1]{a, b}}
\begin{figure*}\caption{Example \cite{a}}\label{fig:a}\end{figure*}
\begin{table}\caption{Example}\label{tab:b}\end{table}
\Cref{fig:a,tab:b}. \cite{b,b}
""")
        report = self.inspect()[0]
        self.assertEqual(report["errors"],[])
        self.assertEqual(report["warnings"],["tex:repeated_citation_in_command","tex:unused_bibliography"])
        self.assertEqual(report["counts"]["citations"],2)
        self.assertEqual(report["counts"]["bibliography"],3)
        for kind in ("table","figure","section"):
            self.assertEqual(report["counts"][kind],1)

    def test_no_external_or_literal_commands(self):
        self.put("revised.tex",r"""
\input{example.tex}
\begin{verbatim}\ref{missing}\end{verbatim}
\verb|\cite{missing}| % \cite{missing}
\\cite{missing}
\iffalse \cite{missing} \fi
50\% \cite{example}\bibitem[Example]{example}""")
        report = self.inspect()[0]
        self.assertFalse(report["errors"])
        self.assertEqual(report["counts"]["citations"],1)
        self.assertEqual(report["warnings"],["tex:external_file_not_read"])

    def test_key_failures_do_not_echo(self):
        self.put("revised.tex",r"\label{example}\label{example}\cite{missing}\ref{unknown}")
        self.put("references.bib","@article{example, title={A}}\n@article{example, title={B}}")
        report = self.inspect()[0]
        self.assertEqual(set(report["errors"]),{"tex:duplicate_label","tex:missing_citations",
                                                "tex:missing_references","bib:duplicate_citation"})
        self.assertNotIn("example",json.dumps(report))
        self.assertNotIn("unknown",json.dumps(report))

    def test_nested_input_and_biblatex(self):
        (self.case/"parts").mkdir()
        self.put("revised.tex",r"\ref{a}\input{parts/intro}")
        self.put("parts/intro.tex",r"\include{parts/second.tex}\label{a}")
        self.put("parts/second.tex",r"\autocites(see)[p. 1]{a}[p. 2]{b}\Textcite{c}\Cite{a}\citenum{b}")
        self.put("references.bib","\n".join("@book{"+k+",title={Example}}" for k in "abc"))
        report,hashes,_=self.inspect()
        self.assertFalse(report["errors"] or report["warnings"])
        self.assertEqual(report["counts"]["citations"],3)
        self.assertIn("parts/second.tex",hashes)
        self.put("parts/second.tex",r"\autocites{a}{absent}\Textcite{other}")
        changed,second,_=self.inspect()
        self.assertNotEqual(hashes,second)
        self.assertEqual(changed["counts"]["missing_citations"],2)

    def test_include_constraints_and_diff(self):
        self.changes()
        self.put("original.tex",r"\input{old}")
        self.put("old.tex","Example A")
        self.put("revised.tex",r"\input{new}")
        self.put("new.tex","Example B")
        report,_,diff=self.inspect()
        self.assertIn("R1.1",report["approved_revisions"])
        self.assertIn("-Example A\n+Example B",diff)
        for name in ("new","../sample","/outside","sub/../old","revised.tex"):
            self.put("new.tex",r"\input{"+name+"}")
            self.assertIn("tex:invalid_include",self.inspect()[0]["errors"])

    def test_unrelated_edit_cannot_prove_section_revision(self):
        self.changes("We revised the limitations section.")
        self.put("original.tex",r"Example A\section{Limitations}Example text")
        self.put("revised.tex",r"Example B\section{Limitations}Example text")
        self.assertIn("R1.1:revision_target_mismatch",self.inspect("We revised the limitations section.")[0]["errors"])
        self.put("original.tex",r"\section{Limitations}Example A")
        self.put("revised.tex",r"\section{Limitations}Example B")
        self.assertFalse(self.inspect("We revised the limitations section.")[0]["errors"])

    def test_malformed(self):
        self.put("revised.tex",r"\cite{unclosed \begin{table}")
        self.put("references.bib","@book{sample, title={Example}")
        errors = self.inspect()[0]["errors"]
        self.assertIn("tex:unsupported_argument",errors)
        self.assertIn("tex:unclosed_float",errors)
        self.assertIn("bib:unclosed_entry",errors)

    def test_ignore_commands_outside_document(self):
        self.put("revised.tex",r"\begin{document}\ref{sample}\end{document}"
                 r"\label{sample}\cite{missing}")
        self.assertEqual(self.inspect()[0]["errors"],["tex:missing_references"])
        self.put("revised.tex",r"\label{sample}\begin{document}\ref{sample}\end{document}")
        self.assertEqual(self.inspect()[0]["errors"],["tex:missing_references"])

    def test_diff_and_approval(self):
        self.changes()
        report, hashes, diff = self.inspect("Example.\n\n"+self.answer)
        self.assertEqual(report["approved_revisions"],{"R1.1":[self.answer]})
        self.assertEqual(report["errors"],[])
        self.assertIn("-Example A\n+Example B\n",diff)
        self.assertEqual(set(hashes),{"changes.json","original.tex","revised.tex"})
        self.put("revised.tex","Example B\n% Example")
        self.assertNotEqual(hashes,self.inspect()[1])

    def test_map_must_identify_actual_change(self):
        self.changes()
        for body in ("Example A\nExample B", "Example C % Example B",
                     r"\begin{document}Example C\end{document}Example B",
                     r"Example B\begin{document}Example C\end{document}",
                     "\\begin{verbatim}Example B\\end{verbatim}"):
            self.put("revised.tex",body)
            report = self.inspect()[0]
            self.assertTrue(report["errors"])
            self.assertFalse(report["approved_revisions"])
        self.put("revised.tex","Example B")
        self.put("original.tex","Example A\nExample B")
        self.assertIn("R1.1:revised_change_not_found",self.inspect()[0]["errors"])

    def test_comment_and_whitespace_do_not_prove_revision(self):
        self.put("original.tex","Example.\nNext sentence.")
        for body in ("Example.% unchanged\nNext sentence.", "Example.           \nNext sentence."):
            self.put("revised.tex",body)
            self.put("changes.json",{"R1.1":[dict(before="Example.\nNext",
                        after="Example.           \nNext",answer=self.answer)]})
            report=self.inspect()[0]
            self.assertTrue(report["errors"])
            self.assertFalse(report["approved_revisions"])

    def test_named_changes_must_be_in_target(self):
        for target,template in (("methods section",r"\section{Methods} Example A"),
                                ("limitations section",r"\section{Limitations} Example A"),
                                ("table caption",r"\begin{table}\caption{Example A}\end{table}"),
                                ("figure caption",r"\begin{figure}\caption{Example A}\end{figure}")):
            claim=f"We revised the {target}."
            self.changes(claim)
            self.assertIn("R1.1:revision_target_mismatch",self.inspect(claim)[0]["errors"])
            self.put("original.tex",template)
            self.put("revised.tex",template.replace("Example A","Example B"))
            self.assertEqual(self.inspect(claim)[0]["errors"],[])

    def test_shared_revision_requires_consistent_claim(self):
        self.changes()
        for claim,valid in (("We clarified the definition.",False),(self.answer,True)):
            self.put("changes.json",{key:[dict(before="Example A",after="Example B",answer=text)]
                     for key,text in (("R1.1",self.answer),("AC.1",claim))})
            report=manuscript.inspect(self.case,{"R1.1":self.answer,"AC.1":claim})[0]
            if valid:
                self.assertIn("AC.1:shared_revision",report["warnings"])
                self.assertFalse(report["errors"])
            else:
                self.assertIn("AC.1:conflicting_revision_claims",report["errors"])

    def test_exact_response_and_no_unrelated_claim(self):
        self.changes()
        report = self.inspect(self.answer+" We ran experiments.")[0]
        self.assertIn("R1.1:revision_answer_mismatch",report["errors"])
        for claim in ("We conducted an experiment.", "We added the experiment.",
                      "We clarified the wording and collected new observations."):
            self.changes(claim)
            report = self.inspect(claim)[0]
            self.assertIn("R1.1:not_an_editorial_statement",report["errors"])
            self.assertFalse(report["approved_revisions"])

    def test_no_partial_approval(self):
        self.changes()
        self.put("revised.tex",r"Example B \ref{example}")
        self.assertFalse(self.inspect()[0]["approved_revisions"])
        self.put("changes.json",'{"R1.1":[],"R1.1":[]}')
        self.assertIn("changes:invalid_mapping",self.inspect()[0]["errors"])

    def test_missing_inputs(self):
        self.put("changes.json","{}")
        self.assertIn("manuscript:missing_revised",self.inspect()[0]["errors"])
        self.put("revised.tex","Example")
        self.assertIn("manuscript:missing_original",self.inspect()[0]["errors"])
        (self.case/"revised.tex").write_bytes(b"\xff")
        self.assertIn("manuscript:invalid_input:revised.tex",self.inspect()[0]["errors"])
