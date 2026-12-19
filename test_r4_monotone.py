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
