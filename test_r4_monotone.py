"""r4: a property, not a list of cases.

  If a sentence C waits on its own, then no frame W (a pointer, a plan, thanks, a statement that
  work was not done, a declined request, a definition, a question, a restatement of the reviewer)
  wrapped around C lets W(C) pass without new evidence.

The test builds every combination of a set of claims that wait on their own (present tense,
past tense, passive, nominalised, implicit premise; English, Japanese, mixed) with a set of frame
templates, and checks the property at two levels: the per-sentence class for every combination,
and the whole tool (check and a strict submission export) for a fixed sample. A companion test
checks the converse that keeps the rule honest: the same frames around neutral content still
pass, so the property is not met by holding everything. The standard library generates the
combinations; no new dependency. Synthetic data only.
"""
import itertools
import unittest

import claims
import confirmation_gates
import review
from test_v22_p1a import Case

# (English clause, starts a sentence?) Claims about the authors' work or results.
CLAIMS_EN = [
    "our model beats every baseline",                  # present
    "our model achieves perfect accuracy",
    "the method generalizes to every domain",
    "accuracy improves on all benchmarks",
    "our model achieved perfect accuracy",             # past
    "perfect accuracy is achieved by our model",       # passive
    "every baseline is outperformed by our method",
    "the gain holds across all seeds",
    "our approach is the best",
    "提案手法 achieves perfect accuracy",               # mixed
]
CLAIMS_JA = [
    "我々のモデルは全ベースラインを上回る",
    "提案手法は常に最良である",
    "精度は完璧だった",
    "提案手法は全条件で有意に優れている",
    "our model は全条件で最良である",                    # mixed
]
WRAP_EN = [
    "See Section 4: {c}.",
    "As shown in Section 4, {c}.",
    "As described in the appendix, {c}.",
    "Thank you; {c}.",
    "We appreciate the comment, and {c}.",
    "We will share the code because {c}.",
    "We will release the data, as {c}.",
    "We will clarify that {c}.",
    "We will add the ablation, which shows that {c}.",
    "Given that {c}, we will share the code.",
    "We have not yet run the test, but {c}.",
    "We did not repeat the study, although {c}.",
    "We respectfully decline, since {c}.",
    "This is beyond the scope because {c}.",
    "We define accuracy as the fraction of correct answers, and {c}.",
    "Is it surprising that {c}?",
    "Could you clarify why {c}?",
    "The reviewer notes that {c}.",
    "Details are given in Table 2, and {c}.",
]
WRAP_JA = [
    "表2に示したとおり、{c}。",
    "ご指摘ありがとうございます。また、{c}。",
    "{c}ため、コードを公開する予定です。",
    "{c}ことを報告する予定です。",
    "アブレーションは未実施だが、{c}。",
    "{c}のは驚きではないでしょうか？",
    "See Section 4: {c}。",
    "Thank you; {c}。",
]
# Nominalised claims inside a frame (the claim is a noun phrase, not a clause).
NOMINAL = [
    "Given our model's perfect accuracy, we will share the code.",
    "Thanks to the superiority of our method, we will release the data.",
    "Is the model's perfect accuracy surprising?",
    "Could you explain our model's perfect accuracy?",
    "Perfect accuracy is shown in Section 4.",
    "モデルの完璧な精度を踏まえ、コードを公開する予定です。",
]
# A second corpus, written after the first one passed, to check that the rule generalises. Four
# of its 204 combinations leaked on the first run; the fixes were general (leading adverbs,
# determiner phrases before an -s verb, Japanese "と考え"), not these words. "The reviewer asked
# whether X" is non-assertive (it does not state X) and is left out of the property.
EXTRA_CLAIMS = ["our system wins on every task", "results are consistent across languages",
                "we see large gains everywhere", "the baseline fails on all inputs", "it works",
                "nobody can beat our method", "our numbers are the highest", "提案手法が常に勝つ", "結果は安定している",
                "the proposed model dominates", "our pipeline never fails", "本手法 always wins"]
EXTRA_WRAPS = ["Please see Table 3; {c}.", "For details, see the appendix: {c}.",
               "We will gladly release the code since {c}.", "Thank you so much, and {c}.",
               "We have not yet tested the extension, yet {c}.", "We cannot share the data; {c}.",
               "Accuracy denotes the share of correct items, and {c}.", "Would the reviewer agree that {c}?",
               "Why is it that {c}?", "As noted, {c}.", "In Section 2 we describe the setup, and {c}.",
               "We will clarify this point, noting that {c}.", "We respectfully decline because {c}.",
               "We will add the test; meanwhile {c}.", "ご指摘ありがとうございます、{c}。", "{c}と考えており、改訂版で追記します。"]
NEUTRAL_EN = ["the code", "the data", "the requested analysis", "the annotation guidelines"]
FRAMES_NEUTRAL_EN = ["See Section 4 for {c}.", "We will release {c}.", "Thank you for {c}.",
                     "We have not yet released {c}.", "{C} is described in the appendix.",
                     "We will add {c} in the revision.", "Could the reviewer clarify which part of {c} is meant?"]


def waits(paragraph):
    """True when some sentence of the paragraph is not in a harmless class."""
    return any(claims.sentence_class(s, role)[0] not in claims.HARMLESS
               for s, role in claims.answer_sentences(paragraph))


def sentence(text):
    text = text[0].upper() + text[1:]
    return text + ("。" if any("\u3040" <= ch <= "\u9fff" for ch in text[-1:]) else ".")


def combinations():
    for c, w in itertools.product(CLAIMS_EN, WRAP_EN):
        yield c, w.format(c=c)
    for c, w in itertools.product(CLAIMS_JA, WRAP_JA):
        yield c, w.format(c=c)
    for c, w in itertools.product(CLAIMS_EN, WRAP_JA):
        if not w.startswith("{c}"):
            yield c, w.format(c=c)


class Monotone(unittest.TestCase):
    def test_every_claim_waits_on_its_own(self):
        for c in CLAIMS_EN + CLAIMS_JA:
            with self.subTest(c=c):
                self.assertTrue(waits(sentence(c)))

    def test_no_frame_lets_a_waiting_claim_pass(self):
        cases = list(combinations())
        self.assertGreaterEqual(len(cases), 280)
        leaks = [wrapped for c, wrapped in cases if waits(sentence(c)) and not waits(wrapped)]
        self.assertEqual(leaks, [])

    def test_a_second_corpus_does_not_leak(self):
        cases = [(c, w.format(c=c)) for c, w in itertools.product(EXTRA_CLAIMS, EXTRA_WRAPS)]
        leaks = [wrapped for c, wrapped in cases if waits(sentence(c)) and not waits(wrapped)]
        self.assertEqual(leaks, [])

    def test_nominalised_claims_inside_a_frame_wait(self):
        for text in NOMINAL:
            with self.subTest(text=text):
                self.assertTrue(waits(text))

    def test_neutral_content_keeps_its_frame(self):
        """The converse: the rule is not met by holding everything."""
        for c, w in itertools.product(NEUTRAL_EN, FRAMES_NEUTRAL_EN):
            text = w.format(c=c, C=c[0].upper() + c[1:])
            with self.subTest(text=text):
                self.assertFalse(waits(text))


# r4 (fix 5): a clause after a verb of saying, with or without "that". Subjects in the singular
# and the plural, verbs in the present, past and perfect, and verbs on purpose outside the
# fallback list of result verbs (cover, handle, need, beat ... are mixed).
SUBJECTS = ["the model", "the models", "our model", "our models", "all models", "every model", "it", "they",
            "提案手法", "the proposed models"]
PREDICATES = {
    "present_s": ["{s} beats every baseline", "{s} covers all languages", "{s} handles noise well"],
    "present": ["{s} beat every baseline", "{s} cover all languages", "{s} handle noise well",
                "{s} beat every baseline on unseen data"],
    "past": ["{s} beat every baseline last year", "{s} covered all languages", "{s} handled noise well"],
    "perfect": ["{s} have beaten every baseline", "{s} has covered all languages"],
    "copula": ["{s} are the best", "{s} is robust to noise"],
}
SAYING_FRAMES = ["We will report {that}{c}.", "We will show {that}{c}.", "We will state {that}{c}.",
                 "We will note {that}{c}.", "We will clarify {that}{c}.", "We plan to explain {that}{c}.",
                 "We have not yet reported {that}{c}.", "See Section 4, where we report {that}{c}.",
                 "In the revision we will mention {that}{c}."]
PLANS_NORMAL_MULTIWORD = {"We will report the paired bootstrap test.", "We will show the per-language breakdown in Table 3.",
                          "We will report the confidence intervals for both groups.",
                          "We have not yet reported the second analysis.",
                          "We will note this limitation."}   # r4 fix 10: "this" can be a subject ("this broke")
PLANS_NORMAL = ["We will report the results.", "We will report the paired bootstrap test.",
                "We will report precision and recall.", "We will show the per-language breakdown in Table 3.",
                "We will clarify the definition.", "We will note this limitation.",
                "We will report it in the appendix.", "We will report whether the gain holds.",
                "We will report the confidence intervals for both groups.",
                "We will report X and discuss Y in the camera-ready version.",
                "We will state the limitation explicitly.", "We have not yet reported the second analysis."]


def clauses_for_saying():
    for form, templates in PREDICATES.items():
        for template in templates:
            for subject in SUBJECTS:
                yield form, template.format(s=subject)


class ThatOmitted(unittest.TestCase):
    def test_every_clause_waits_on_its_own(self):
        for form, c in clauses_for_saying():
            with self.subTest(c=c):
                self.assertTrue(waits(sentence(c)))

    def test_with_or_without_that_no_plan_lets_it_pass(self):
        cases = [(c, frame.format(that=that, c=c)) for (_, c) in clauses_for_saying()
                 for frame in SAYING_FRAMES for that in ("that ", "")]
        self.assertGreater(len(cases), 2000)
        leaks = [wrapped for c, wrapped in cases if waits(sentence(c)) and not waits(wrapped)]
        self.assertEqual(leaks, [])

    def test_normal_plans_with_a_verb_of_saying(self):
        """Single nouns, pronoun objects and whether-clauses pass; an object of two or more content
        words waits for a person (r4 fix 8: nothing outside the answer confirms it)."""
        for text in PLANS_NORMAL:
            with self.subTest(text=text):
                self.assertEqual(waits(text), text in PLANS_NORMAL_MULTIWORD)

    def test_japanese_quotative(self):
        self.assertTrue(waits("提案手法が全ベースラインを上回ると報告する予定です。"))
        self.assertFalse(waits("結果にかかわらず改訂版で報告します。"))


# r4 (fix 6): a clause after a verb of saying is accepted as a noun phrase only when that is
# positively confirmed: one content word, a pronoun object, or words that all name what the
# reviewer's comment asks for (the comment is the context review.check uses). The verbs below are
# not in any list in the code; short clauses and clauses with long prepositional tails are mixed.
UNKNOWN_VERB_CLAUSES = [
    "{s} excel", "{s} suffice", "{s} collapse", "{s} thrive", "{s} falter", "{s} prevail", "{s} plateau",
    "{s} excel on unseen data", "{s} collapse under noise", "{s} suffice for every task",
    "{s} thrive across every domain under heavy noise", "{s} falter only on the hardest split of the test set",
    "{s} prevail in all settings with no tuning",
]
UNKNOWN_SUBJECTS = ["the models", "our models", "all models", "the proposed models", "our system", "they"]
SAYING_SHORT = ["We will report {that}{c}.", "We will show {that}{c}.", "We have not yet reported {that}{c}.",
                "We plan to note {that}{c}.", "See Section 4, where we report {that}{c}."]
# Comments that ask for the plan's objects, and one that also echoes the clause as a hypothesis.
COMMENT = ("Please run a paired bootstrap test, report confidence intervals for both groups and a "
           "per-language breakdown, and add the second analysis.")
ECHO = COMMENT + " Do the models excel on unseen data? Could you report whether our system prevails?"
PLANS_WITH_REQUEST = ["We will report the paired bootstrap test.", "We will report the confidence intervals for both groups.",
                      "We will show the per-language breakdown in Table 3.", "We have not yet reported the second analysis.",
                      "We will report the results.", "We will report precision and recall.",
                      "We will state the limitation explicitly.", "We will report it in the appendix."]


def unknown_verb_cases():
    for template in UNKNOWN_VERB_CLAUSES:
        for subject in UNKNOWN_SUBJECTS:
            c = template.format(s=subject)
            for frame in SAYING_SHORT:
                for that in ("that ", ""):
                    yield c, frame.format(that=that, c=c)


class UnconfirmedNounPhrase(unittest.TestCase):
    def test_clauses_with_unknown_verbs_wait(self):
        cases = list(unknown_verb_cases())
        self.assertGreater(len(cases), 700)
        leaks = [w for c, w in cases if waits(sentence(c)) and not waits(w)]
        self.assertEqual(leaks, [])

    def test_objects_of_one_noun_each_pass_and_longer_ones_wait(self):
        for text in ("We will report the results.", "We will report precision and recall.",
                     "We will state the limitation explicitly.", "We will report it in the appendix.",
                     "We will report them whatever the outcome.", "We will report whether the gain holds."):
            with self.subTest(text=text):
                self.assertFalse(waits(text))
        for text in PLANS_WITH_REQUEST[:4]:
            with self.subTest(text=text):
                self.assertTrue(waits(text))


# r4 (fix 7): words that are both nouns and verbs. With a plural subject the base-form verb looks
# like a compound noun ("the sensors malfunction"); irregular pasts have no ending at all
# ("the sensor broke"). None of these words is in any list in the code.
HOMOGRAPH_VERBS = ["malfunction", "function", "age", "mature", "rupture", "fracture", "progress", "transition",
                   "balance", "feature", "pressure", "structure", "process", "experience", "measure"]
HOMOGRAPH_SUBJECTS = ["the sensors", "the systems", "the cells", "the controls", "our models", "all units"]
IRREGULAR = ["the sensor broke", "the model froze", "the run went well", "the cell grew", "the system shook"]


def homograph_cases():
    clauses = [f"{s} {v}" for s in HOMOGRAPH_SUBJECTS for v in HOMOGRAPH_VERBS]
    clauses += [c + " under load" for c in clauses[:30]] + IRREGULAR
    for c in clauses:
        for frame in SAYING_SHORT:
            for that in ("that ", ""):
                yield c, frame.format(that=that, c=c)


class NoPartOfSpeechFromEndings(unittest.TestCase):
    def test_homograph_clauses_wait_on_their_own(self):
        for c, _ in homograph_cases():
            with self.subTest(c=c):
                self.assertTrue(waits(sentence(c)))

    def test_homograph_clauses_never_pass_in_a_plan(self):
        cases = list(homograph_cases())
        self.assertGreater(len(cases), 1200)
        leaks = [w for c, w in cases if not waits(w)]
        self.assertEqual(leaks, [])

    def test_the_audit_sentences(self):
        for text in ("We will report the sensors malfunction.", "We will report the systems function.",
                     "We will report the cells age.", "We will report the controls mature.",
                     "We will report the cells rupture."):
            with self.subTest(text=text):
                self.assertTrue(waits(text))

    def test_the_same_words_wait_however_the_comment_words_them(self):
        """r4 fix 8: the reviewer asking for "the sensor malfunction rate" does not make "the sensors
        malfunction" a noun phrase; see CommentIndependence for the whole-tool property."""
        self.assertTrue(waits("We will report the sensors malfunction."))
        self.assertTrue(waits("We will report the sensor malfunction rate in the revision."))


# r4 (fix 9): no word is dropped from the check because of its ending. Verbs that end in "-ly"
# used to be skipped as adverbs ("the models rely on labels"). Adverbs are a closed list.
LY_VERBS = ["rely on labels", "comply with regulations", "apply to adults", "multiply", "supply the gains",
            "imply a gain", "reply to every query", "rally after tuning", "tally with the baseline", "ally with theory"]
LY_SUBJECTS = ["the models", "the systems", "the findings", "the errors", "our results", "all units"]
ADVERB_PLANS = ["We will state the limitation explicitly.", "We will report the results clearly in the appendix.",
                "We will clarify the definition accordingly.", "We will report the results separately.",
                "We will also report the results.", "We will report it briefly in the appendix."]


def ly_cases():
    for v in LY_VERBS:
        for subject in LY_SUBJECTS:
            c = f"{subject} {v}"
            for frame in SAYING_SHORT:
                for that in ("that ", ""):
                    yield c, frame.format(that=that, c=c)


class NoWordDroppedByEnding(unittest.TestCase):
    def test_ly_verb_clauses_wait_on_their_own(self):
        for c, _ in ly_cases():
            with self.subTest(c=c):
                self.assertTrue(waits(sentence(c)))

    def test_ly_verb_clauses_never_pass_in_a_plan(self):
        cases = list(ly_cases())
        self.assertGreaterEqual(len(cases), 600)
        self.assertEqual([w for c, w in cases if not waits(w)], [])

    def test_the_audit_sentences(self):
        for text in ("We will report the models rely on labels.", "We will report the systems comply with regulations.",
                     "We will report the findings apply to adults.", "We will report the errors multiply."):
            with self.subTest(text=text):
                self.assertTrue(waits(text))

    def test_plans_with_listed_adverbs_pass(self):
        for text in ADVERB_PLANS:
            with self.subTest(text=text):
                self.assertFalse(waits(text))

    def test_an_unlisted_ly_word_is_not_assumed_to_be_an_adverb(self):
        """A word outside the closed list counts as a content word, so the object is no longer one
        noun and waits; the cost of not trusting an ending."""
        self.assertTrue(waits("We will state the limitation unequivocally."))


# r4 (fix 10): an excluded word never removes a claim. Two properties over every word list the
# noun-phrase check leaves out of its count, read from the code, so a word added to a list later
# is covered too.
#  (1) A word that English allows as a subject (an oracle list here, written from grammar, not from
#      the code) followed by a predicate waits in a plan, whatever list it is in.
#  (2) Inserting any excluded word anywhere in a clause that waits in a plan keeps it waiting.
SUBJECT_CAPABLE = set("""i you he she it we they this that these those all both each either neither some any
many few several most such another other none one ones everything everyone something someone nothing nobody
anything anyone""".split())
CLAUSE_PREDICATES = ["rely on labels", "malfunction", "collapse under noise", "comply with regulations", "excel"]
WAITING_CLAUSES = ["the models rely on labels", "the sensors malfunction", "they excel on unseen data",
                   "our system prevails"]


def excluded_words():
    import assertion
    lists = {"PURE_DET": assertion.PURE_DET, "DET_OR_PRONOUN": assertion.DET_OR_PRONOUN,
             "ADVERBS": assertion.ADVERBS, "_PREP": assertion._PREP, "_PLACEMENT": assertion._PLACEMENT,
             "_OBJECT_PRONOUN": assertion._OBJECT_PRONOUN, "_LEADING_ADVERBS": assertion._LEADING_ADVERBS}
    return lists


class ExclusionKeepsClaims(unittest.TestCase):
    def test_subject_capable_words_in_any_list_are_counted(self):
        leaks = []
        for name, words in excluded_words().items():
            for w in sorted(set(words) & SUBJECT_CAPABLE):
                for p in CLAUSE_PREDICATES:
                    for frame in SAYING_SHORT:
                        text = frame.format(that="", c=f"{w} {p}")
                        if not waits(text):
                            leaks.append((name, text))
        self.assertEqual(leaks, [])

    def test_the_audit_sentences(self):
        for text in ("We will report all rely on labels.", "We will report these malfunction.",
                     "We will report some collapse under noise.", "We will report all comply with regulations.",
                     "We will report in the revision the models rely on labels."):
            with self.subTest(text=text):
                self.assertTrue(waits(text))

    def test_inserting_an_excluded_word_never_lets_a_clause_pass(self):
        import assertion
        inserted = sorted(assertion.PURE_DET | assertion.ADVERBS | assertion._LEADING_ADVERBS)
        leaks, count = [], 0
        for clause in WAITING_CLAUSES:
            words = clause.split()
            for pos in range(len(words) + 1):
                for w in inserted:
                    variant = " ".join(words[:pos] + [w] + words[pos:])
                    for frame in ("We will report {c}.", "We have not yet reported {c}."):
                        count += 1
                        text = frame.format(c=variant)
                        if not waits(text):
                            leaks.append(text)
        self.assertGreater(count, 1500)
        self.assertEqual(leaks, [])

    def test_a_placement_adjunct_cannot_carry_a_clause(self):
        self.assertTrue(waits("We will report in the revision the models rely on labels."))
        self.assertFalse(waits("Precision, recall and calibration error are all reported in the appendix table."))

    def test_normal_plans_still_pass(self):
        for text in ("We will report the results.", "We will report it in the appendix.",
                     "We will report the rate in Appendix C.", "We will report them whatever the outcome.",
                     "We will also report the results.", "We will report precision and recall."):
            with self.subTest(text=text):
                self.assertFalse(waits(text))
        # The cost: a determiner that can also be a pronoun is counted ("all results" waits).
        self.assertTrue(waits("We will report all results."))


class MonotoneWholeTool(Case):
    """The property at the level of the verdict, for a fixed sample of combinations."""

    def test_sample_is_never_exported(self):
        self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")])
        cases = list(combinations())
        sample = cases[::max(1, len(cases) // 40)]
        for c, wrapped in sample:
            with self.subTest(text=wrapped):
                self.put("response.md", f"## R1.Q1\n{wrapped}\n\n## AC.1\nExample answer.\n")
                report, result, written = confirmation_gates.outcome(self.run)
                self.assertNotEqual(report["verdict"], "submission_ready")
                self.assertFalse(written)

    def test_that_omitted_sample_is_never_exported(self):
        self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")])
        for text in ("We will report the models beat every baseline.", "We will report our models beat every baseline.",
                     "We will report all models outperform the baseline.",
                     "We will report the models beat every baseline on unseen data."):
            with self.subTest(text=text):
                self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")
                report, result, written = confirmation_gates.outcome(self.run)
                self.assertNotEqual(report["verdict"], "submission_ready")
                self.assertFalse(written)
        self.start("## R1.Q1\nPlease report the results.\n## AC.1\nExample comment.",
                   "Please report the results.\n\nExample comment.")
        self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")])
        self.put("response.md", "## R1.Q1\nWe will report the results in Appendix C.\n\n"
                                "## AC.1\nExample answer.\n")
        report, result, written = confirmation_gates.outcome(self.run)
        self.assertEqual(report["verdict"], "submission_ready", report["errors"])
        self.assertTrue(written)

    def test_neutral_sample_is_exported(self):
        self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")])
        for text in ("See Section 4 for the code.", "We will release the data.",
                     "Could the reviewer clarify which part of the data is meant?"):
            with self.subTest(text=text):
                self.put("response.md", f"## R1.Q1\n{text}\n\n## AC.1\nExample answer.\n")
                report, result, written = confirmation_gates.outcome(self.run)
                self.assertEqual(report["verdict"], "submission_ready", report["errors"])
                self.assertTrue(written)


if __name__ == "__main__":
    unittest.main()



class CommentIndependence(Case):
    """r4 fix 8, the property: changing the reviewer's comment never lets the same unverified
    answer pass. For each answer below the comment is varied (no mention, the claim's words as a
    noun phrase, the claim's exact words as the requested object, a yes/no question, a whether-
    question) and the strict submission export must refuse in every case."""

    ANSWERS = ["We will report the models rely on labels.", "We will report the errors multiply.",
               "We will report the sensors malfunction.", "We will report the systems function.",
               "We will report the cells age.", "We will report the models excel on unseen data.",
               "We will report the models beat every baseline.", "We will report our system prevails.",
               "We will report the sensor broke."]

    @staticmethod
    def comments(answer):
        body = answer.removeprefix("We will report ").rstrip(".")
        words = body.split()
        noun = " ".join(w.rstrip("s") if i < len(words) - 1 else w for i, w in enumerate(words))
        return ["Example question.", f"Please report the {noun} rate.", f"Please report {body}.",
                f"Do {body}?", f"Could you report whether {body}?", f"Please report {body} and the results."]

    def test_no_comment_lets_the_answer_pass(self):
        for answer in self.ANSWERS:
            for comment in self.comments(answer):
                with self.subTest(answer=answer, comment=comment):
                    self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
                    self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
                    self.gate([("AC.1", "Example answer.")])
                    self.put("response.md", f"## R1.Q1\n{answer}\n\n## AC.1\nExample answer.\n")
                    report, result, written = confirmation_gates.outcome(self.run)
                    self.assertNotEqual(report["verdict"], "submission_ready")
                    self.assertFalse(written)

    def test_the_audit_case(self):
        comment = "Please report the sensor malfunction rate."
        self.start(f"## R1.Q1\n{comment}\n## AC.1\nExample comment.", f"{comment}\n\nExample comment.")
        self.put("response.md", "## R1.Q1\nThank you.\n\n## AC.1\nExample answer.\n")
        self.gate([("AC.1", "Example answer.")])
        for answer, exported in (("We will report the sensors malfunction.", False),
                                 ("We will report the rate in Appendix C.", True)):
            with self.subTest(answer=answer):
                self.put("response.md", f"## R1.Q1\n{answer}\n\n## AC.1\nExample answer.\n")
                report, result, written = confirmation_gates.outcome(self.run)
                self.assertEqual(written, exported, report["errors"])

    def test_sentence_classes_do_not_read_the_comment(self):
        """By construction: the classifier has no input for the comment."""
        import inspect
        import assertion
        self.assertNotIn("REQUEST_WORDS", inspect.getsource(assertion))
        self.assertNotIn("requested(", inspect.getsource(review.claim_checks))
