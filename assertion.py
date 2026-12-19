"""r4: one condition for a clause to count as harmless (it reports nothing).

Rebuttal Lab sorts answer sentences into frames that need no evidence: a greeting, a question, a
plan, a statement that work was not done, a declined request, restated reviewer text, a pointer
into the paper, a definition, a citation of prior work. A frame says how something is said; it
does not say that what is said is true. "Is it surprising that our model achieved perfect
accuracy?" is a question in form and a claim in content. This module holds the shared test that a
frame may only exempt a clause that asserts nothing, so that every harmless class is held to the
same condition instead of each one carrying its own exceptions.

A clause asserts nothing only if it has:
  1. no number;
  2. no past or perfect verb (something done or observed), once the frame's own negation of work
     ("have not yet run") is set aside;
  3. no complement clause that carries a proposition ("show that ...", "whether ...") unless the
     clause is addressed to the reviewer;
and, per frame:
  * a question must not speak of the authors' own work (we, our, I) and must not presuppose by
    "why" or "how come" unless it is addressed to the reviewer;
  * a pointer must use only the vocabulary of pointing ("see Section 4", "described in Table 2").

A sentence is split into clauses first, and each clause is judged on its own, so a frame cannot
carry a second report ("We did not run it, but our model achieved perfect accuracy", "As shown in
Section 4, our model achieved perfect accuracy", "..., didn't we?"). When a clause fails the
condition the frame no longer applies and the clause is judged as any other sentence: held for a
person, or needing evidence. No word list decides this; the lists below only name the verb forms,
pronouns and pointing words the conditions are about. Standard library only.
"""
import re
import unicodedata

# A reference into the paper ("Section 4", "Table 2", "2節"). It is replaced by its noun, so that
# the number does not count as a quantity and a pointer phrase still reads as one.
STRUCTURE = re.compile(
    r"\d+(?:\.\d+)*\s*(?=節|章|行目|ページ|頁)"
    r"|(?<![A-Za-z])(?:section|sec\.|table|figure|fig\.|appendix|eq\.|equation|line|page|theorem|lemma|algorithm|step|"
    r"reviewer|referee|comment|point|question|r|節|章|表|図|付録|式|行|ページ|査読者|コメント)\s*[A-Za-z]?\d+(?:[.\-]\d+)*",
    re.I)

PAST_EN = re.compile(
    r"\b(?:[A-Za-z]{2,}ed|ran|found|got|made|took|saw|gave|showed|did|done|had|has|have|been|began|held|kept|led|"
    r"built|won|lost|met|paid|sent|spent|told|thought|understood|wrote|drew|chose|grew|knew|shown|seen|"
    r"taken|given|written|drawn|chosen|known|doubled|halved|was|were|achieved|got|became|came|went)\b", re.I)
# Adjectival or noun uses of a participle that report nothing as done.
PAST_OK_EN = frozenset("""based related expected unexpected limited biased skewed imbalanced unbalanced unexplained
correlated associated affected needed indeed supposed detailed continued valued interested concerned informed
proposed advanced experienced unlabeled labeled annotated embedded combined sized shared
need seed speed feed weed heed bleed breed creed indeed proceed exceed succeed hundred kindred sacred naked
wicked rugged ragged jagged shred bred embed""".split())
# "we have not yet run it" is the frame, not a report; it is set aside before the tense test.
NEGATED_WORK = re.compile(
    r"\b(?:(?:have|has|had)\s+not\s+(?:yet\s+)?\w+|(?:did|do|does)\s+not\s+\w+|(?:haven't|hasn't|didn't|don't|"
    r"doesn't)\s+(?:yet\s+)?\w+|not\s+yet\s+\w+)\b", re.I)
PAST_JA = re.compile(r"(?:た|だった|でした|ました|済み|ていた|てきた|ており|ております)(?:か|ので|のに|のは|こと|の|[。、？?\s]|$)")
NEGATED_WORK_JA = re.compile(r"(?:未実施|実施していない|実施していません|行っていない|行っていません|していません|していない)")
COMPLEMENT_EN = re.compile(r"\b(?:that|whether|how|why)\b", re.I)
# A clause that states a proposition and reports or shows it ("…ことを報告", "…と示す"). The
# nominaliser こと alone is not one ("公開コードを再実行することを指す" defines a term).
COMPLEMENT_JA = re.compile(
    r"(?:こと|の)(?:を|が)(?:報告|示|確認|実証|証明|明らかに|主張|述べ)|と(?:して)?(?:報告|示|主張|述べ|明記|実証|証明|確認)"
    r"|であると|という(?:結果|事実)")
OWN_EN = re.compile(r"\b(?:we|our|ours|my|mine|i|ourselves|myself)\b", re.I)
OWN_JA = re.compile(r"我々|われわれ|私たち|私|当方|筆者|著者|本研究|本論文|本稿|提案手法|本手法|本モデル|当モデル|当手法|拙稿")
REVIEWER_EN = re.compile(r"\b(?:you|your|yours|reviewers?|referees?|editors?|chairs?)\b", re.I)
REVIEWER_JA = re.compile(r"あなた|貴殿|貴方|査読者|レビュアー|編集者|ご指摘|ご質問|ご意見|ご懸念|ご提案|いらっしゃ|くださ")
PRESUPPOSING_WH_EN = re.compile(r"\b(?:why|how come|how is|how are|how did|how does|how do)\b", re.I)
PRESUPPOSING_WH_JA = re.compile(r"なぜ|どうして|いかにして|なんで")

# Words of pointing. A pointer clause may use these and nothing else.
POINTER_WORDS = frozenset("""see refer referring please also to the in of on at for and or as is are can be here below
above section sections subsection table tables figure figures appendix appendices supplement supplementary
material materials paper manuscript details detail further more information discussion described detailed discussed
shown listed given reported explained found line lines page pages equation equations eq it this that these those
which where full text main a an""".split())
POINTER_JA = re.compile(
    r"本文|原稿|論文|補足資料|補足|付録|節|章|項|図|表|式|参照|記載|示|説明|まとめ|報告|追記|詳細|詳しく|以下|上記|に|で|を|は|が|の|も|と|"
    r"ください|して|した|ある|あり|ます|です|ました|されて|おります|いる|います|また|なお|については|について|にて")

_SPLIT = re.compile(
    r"[;；:：]|,\s*|、|，|\s+(?:and|but|while|whereas|so|which|although|though|yet|then|also|because|since)\s+|"
    r"(?:また|さらに|そして|ものの|とともに|うえで|が、|ので、|ため、|けれど|けど|のに)")
_LEADING = re.compile(r"^\s*(?:and|but|so|then|also|yet|which|because|since|while|whereas|although|though)\s+", re.I)


def _noun(match):
    found = re.match(r"[^\d\s.\-]+", match.group())
    return " " + (found.group() if found else "") + " "


def strip_structure(text):
    return STRUCTURE.sub(_noun, unicodedata.normalize("NFKC", text))


def _plain(text):
    return strip_structure(text)


def clauses(sentence):
    """The clauses of a sentence, split at coordinators, subordinators and commas."""
    parts = [_LEADING.sub("", p).strip() for p in _SPLIT.split(sentence) if p and p.strip()]
    return [p for p in parts if re.search(r"\w", p)] or [sentence.strip()]


def has_number(text):
    return bool(re.search(r"\d", _plain(text)))


# A participle is not a report of done work when it modifies a noun ("the requested analysis")
# or follows a bare "be" ("will be reported", "to be done").
_ADJECTIVAL = re.compile(
    r"\b(?:the|a|an|this|that|these|those|its|their|your|each|every|all|any|such|some|no|be)\s+$", re.I)


def past_marked(text):
    """A past or perfect verb outside the frame's own negation of work."""
    text = _plain(text)
    text = NEGATED_WORK.sub(" ", NEGATED_WORK_JA.sub(" ", text))
    if PAST_JA.search(text):
        return True
    for m in PAST_EN.finditer(text):
        word = m.group().lower()
        if word in PAST_OK_EN:
            continue
        if word.endswith(("ed", "en", "wn", "ne")) and _ADJECTIVAL.search(text[:m.start()]):
            continue
        return True
    return False


def addressed_to_reviewer(text):
    text = unicodedata.normalize("NFKC", text)
    return bool(REVIEWER_EN.search(text) or REVIEWER_JA.search(text))


def has_complement(text):
    text = unicodedata.normalize("NFKC", text)
    return bool(COMPLEMENT_EN.search(text) or COMPLEMENT_JA.search(text))


def neutral(clause):
    """Conditions 1 to 3: no number, no past or perfect verb, no proposition-carrying complement
    (a complement is tolerated in a clause addressed to the reviewer)."""
    if has_number(clause) or past_marked(clause):
        return False
    return not has_complement(clause) or addressed_to_reviewer(clause)


def pure_question(clause):
    """A question that presupposes nothing about the authors' work."""
    text = unicodedata.normalize("NFKC", clause)
    if not neutral(clause) or OWN_EN.search(text) or OWN_JA.search(text):
        return False
    if (PRESUPPOSING_WH_EN.search(text) or PRESUPPOSING_WH_JA.search(text)) and not addressed_to_reviewer(text):
        return False
    return True


def pure_pointer(clause):
    """A pointer clause made only of the vocabulary of pointing."""
    text = _plain(clause).casefold()
    if re.search(r"\d", text):
        return False
    text = POINTER_JA.sub(" ", text)
    words = re.findall(r"[a-z]+|[^\W\d_]", re.sub(r"[\s.,;:、。，．！!?？()（）「」'\"-]+", " ", text))
    return bool(words or clause.strip()) and all(w in POINTER_WORDS for w in words)


# Frames whose content is someone else's statement (the reviewer's, a cited paper's). They may
# report the past; they must not speak of the authors' own work.
REPORTED = frozenset({"background", "prior_work"})


def own_work(text):
    text = unicodedata.normalize("NFKC", text)
    return bool(OWN_EN.search(text) or OWN_JA.search(text))


def frame_holds(sentence, frame, frame_marker=None, courtesy=None):
    """True when a sentence in a harmless frame asserts nothing that needs evidence.

    frame: greeting, question, plan, not_done, decline, background, prior_work, definition or
    pointer. frame_marker: a pattern for the frame's own words ("we define", "the reviewer
    asked", "will"), set aside before the clause tests. courtesy: a pattern that recognises a
    clause of thanks. Every clause must pass; one clause that asserts lifts the frame."""
    # Order: section and table numbers, then the frame's own negation of work, then its marker.
    text = strip_structure(sentence.strip())
    text = NEGATED_WORK.sub(" ", NEGATED_WORK_JA.sub(" ", text))
    if frame_marker is not None:
        text = frame_marker.sub(" ", text)
    for clause in clauses(text):
        if courtesy is not None and frame == "greeting" and courtesy.search(clause) and not has_number(clause):
            continue
        if frame == "question":
            if not pure_question(clause):
                return False
            continue
        if frame in REPORTED:
            if own_work(clause) or (frame == "background" and has_number(clause)):
                return False
            continue
        if frame == "pointer" and pure_pointer(clause):
            continue
        if not neutral(clause):
            return False
    return True
