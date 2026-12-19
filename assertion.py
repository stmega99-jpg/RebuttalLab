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
import contextlib
import contextvars
import re
import unicodedata

# A reference into the paper ("Section 4", "Table 2", "2節"). It is replaced by its noun, so that
# the number does not count as a quantity and a pointer phrase still reads as one.
STRUCTURE = re.compile(
    r"\d+(?:\.\d+)*\s*(?=節|章|行目|ページ|頁)"
    r"|(?<![A-Za-z])(?:appendix|table|figure|fig\.|section)\s+[A-Z](?:\d+)?\b(?!\w)"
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


# =============================================================================================
# r4 (fix 4): positive confirmation of harmless frames
#
# A frame is exempt only when the tool can positively read the whole sentence as that frame:
#
#   1. The frame's own words are found (a closed pattern per frame: the thanks, "we will", "see
#      Section 4", "we define ... as", "the reviewer asks", "could you clarify"). For plans,
#      declines and statements of work not done, the subject must be the authors, or the clause
#      must be a passive of an authorial action ("will be reported"); "our model will achieve X"
#      is a prediction, not a plan.
#   2. The rest of the frame clause has no finite predicate of its own: what is left after the
#      frame's words is a noun phrase or an action under the frame ("add the ablation").
#   3. Every other part of the sentence is split off at its link and judged ALONE, as a sentence
#      of its own, by the same classifier: clauses after because/since/that/which/why/how/given/
#      due to/;/: and the Japanese equivalents, and coordinated parts that have their own finite
#      predicate. A part that would wait on its own makes the whole sentence wait.
#   4. Content attributed to someone else (the reviewer's question, a cited paper) is not judged
#      alone, but must not speak of the authors' own work or carry a number.
#
# Consequence (tested as a property): wrapping a sentence that waits in any of these frames does
# not let it pass. Absence of a past verb or a number is never enough by itself.
# =============================================================================================

_DET = frozenset("the a an this that these those each every all any no some such our their its my your his "
                 "her both either neither another other".split())
_PREP = frozenset("of in on at for with without by from into onto to over under between among across "
                  "per via about against within through during after before since until beyond than "
                  "as like".split())
_AUX = frozenset("is are was were be been being am has have had do does did can could will would shall "
                 "should may might must 's 're 've isn't aren't wasn't weren't hasn't haven't hadn't doesn't "
                 "don't didn't can't couldn't won't wouldn't shouldn't".split())
_SUBJ_PRON = frozenset("we i it they he she there".split())
_AUTHORS_EN = re.compile(r"^\s*(?:(?:and|so|then|also)\s+)?(?:we|i|the authors|let us|let's)\b", re.I)
_AUTHORS_JA = re.compile(r"(?:我々|われわれ|私たち|著者ら|筆者ら|当方)(?:は|が|では|としては)")
_AUTHOR_ACTION = (r"add|include|report|release|share|publish|provide|clarify|revise|update|expand|extend|"
                  r"discuss|describe|explain|state|note|mention|cite|correct|fix|rewrite|reword|rephrase|move|"
                  r"insert|run|rerun|conduct|perform|repeat|test|evaluate|analy[sz]e|compute|measure|collect|"
                  r"consider|address|check|examine|investigate|explore|study|compare|present|show|list|"
                  r"summari[sz]e|detail|highlight|emphasi[sz]e|acknowledge|remove|delete|replace|rename|"
                  r"wrap(?:ped)? up|make|prepare|post|upload|document|elaborate|justify|motivate|define|"
                  r"re-?run|re-?analy[sz]e|re-?annotate|re-?train|redo|finish|complete|verify|align|reconcile")
_PASSIVE_ACTION = re.compile(
    r"\b(?:will|shall|would)\s+(?:also\s+|now\s+)?be\s+(?:\w+ly\s+)?(?:" + _AUTHOR_ACTION.replace("ize", "ize") + r")"
    r"(?:ed|d|n)?\b", re.I)
# Words that make up the frames themselves (positive patterns).
FRAME_WORDS = {
    "plan_en": re.compile(r"\b(?:will|shall|plan(?:s|ned)?\s+to|intend(?:s|ed)?\s+to|are\s+going\s+to|aim\s+to|"
                          r"would\s+like\s+to|in\s+future\s+work|in\s+the\s+camera-ready|in\s+the\s+final\s+version)\b",
                          re.I),
    "plan_ja": re.compile(r"予定(?:です|である|だ|でございます)?|つもり(?:です|である|だ)?|今後|していきます|させていただきます|"
                          r"(?:" + "|".join(["追加", "追記", "修正", "記載", "報告", "実施", "公開", "明記", "検討", "対応", "加筆", "改訂",
                                             "説明", "補足", "掲載", "提示", "記述", "整理", "実行", "再実行", "分析", "解析", "評価",
                                             "検証", "計算", "集計", "収集", "比較", "照合", "確認", "調査", "議論", "言及", "引用",
                                             "拡充", "更新", "削除", "統一", "共有", "提供", "再現"]) + r")(?:いた|致)?します"),
    "not_done": re.compile(r"\b(?:(?:have|has|had)\s+not\s+(?:yet\s+)?\w+|did\s+not\s+\w+|not\s+yet\s+\w+|"
                           r"haven't\s+(?:yet\s+)?\w+|didn't\s+\w+)\b"
                           r"|未実施(?:です|である|だ|でした)?|実施していません|実施していない|行っていません|行っていない|"
                           r"まだ[^。、]*?(?:ない|ません|未|予定|検討中)", re.I),
    "decline": re.compile(r"\b(?:we\s+(?:respectfully\s+)?(?:disagree|decline)|we\s+(?:cannot|could\s+not|will\s+not|"
                          r"won't|can't|do\s+not|don't|did\s+not\s+plan\s+to)\s+\w+|\b(?:is|are|lies|lie)\s+(?:beyond|outside)\s+the\s+scope"
                          r"(?:\s+of\s+(?:this|the|our)\s+(?:paper|work|study|manuscript|submission))?|"
                          r"(?:is|are)\s+not\s+(?:feasible|possible|applicable)|out\s+of\s+scope)\b"
                          r"|範囲外(?:です|である|だ)?|対象外(?:です|である|だ)?|行いません|行わない|困難です|できません|しません",
                          re.I),
    "background": re.compile(r"^\s*(?:the reviewer|reviewer\s+\d+|you)\s+(?:\w+ly\s+)?(?:asks?|asked|requests?|requested|"
                             r"suggests?|suggested|notes?|noted|points?\s+out|pointed\s+out|mentions?|mentioned|"
                             r"raises?|raised|is\s+concerned|was\s+concerned|comments?|commented|wonders?|wondered)\b"
                             r"|^\s*(?:査読者|レビュアー|評者)[^。]{0,30}?(?:指摘|質問|要望|提案)(?:され|して|いただ)\S*", re.I),
    "pointer": re.compile(r"^\s*(?:please\s+)?see\b|\b(?:is|are)\s+(?:(?:also|now|all|both|each|fully|"
                          r"briefly|further)\s+)*(?:(?:described|reported|shown|"
                          r"given|listed|detailed|discussed|explained|summari[sz]ed|provided|found)\s+)?in\s+(?:the\s+)?"
                          r"(?:section|subsection|table|figure|fig\.|appendix|supplement\w*|main\s+text|paper)\b|"
                          r"\b(?:described|reported|shown|given|listed|detailed|discussed|explained)\s+in\s+(?:the\s+)?"
                          r"(?:section|subsection|table|figure|fig\.|appendix|supplement\w*)\b|\bcan\s+be\s+found\s+in\b"
                          r"|\bin\s+(?:the\s+)?(?:section|subsection|table|figure|fig\.|appendix|supplement\w*)\b"
                          r"|(?:節|章|表|図|付録|補足資料)(?:に|で)(?:記載|示|説明|まとめ|報告|掲載|追記)\S*", re.I),
    "definition": re.compile(r"\bwe\s+define\b|\b(?:is|are)\s+defined\s+as\b|\brefers?\s+to\b|\bdenotes?\b|"
                             r"\b(?:is|are)\s+(?:called|termed|known\s+as)\b|\bas\b"
                             r"|とは|を指(?:す|します)|と定義(?:する|します|した|しています)?|を意味(?:する|します)|と呼(?:ぶ|びます)", re.I),
    "question": re.compile(r"\b(?:could|would|can|will)\s+(?:you|the\s+reviewer)\s+(?:please\s+)?\w+|"
                           r"\bdoes\s+the\s+reviewer\s+\w+|\bdo\s+you\s+\w+|\b(?:your|you)\b|\bthe\s+reviewer(?:'s)?\b"
                           r"|ご教示|お教え|いただけ|くださ|ご意見|ご確認", re.I),
}
_ASSERTIVE_LINK = re.compile(
    r"\s*(?:[;；:：]|,?\s+\b(?:because|since|so\s+that|that|why|how|although|though|whereas|unless|"
    r"given\s+that|due\s+to|thanks\s+to|owing\s+to|in\s+light\s+of|as\s+a\s+result\s+of)\b\s*"
    r"|,\s*(?:which|who|whom|whose|so|while|once|given|considering|as)\b\s*"
    r"|^\s*(?:given|due\s+to|thanks\s+to|owing\s+to|considering|since|because|although|as|once|while)\b\s*"
    r"|ので、?|ため、|から、|けれど(?:も)?、?|けど、?|のに、?|が、|ものの、?|を踏まえ(?:て)?、?|を受けて、?|により、|"
    r"によって、|おかげで、?|(?:こと|の)を(?=(?:報告|示|確認|実証|証明|明らかに|主張|述べ))|という(?=(?:結果|事実))"
    r"|と(?=(?:考え|思|判断|結論|みなし|言え|確信|推定|判明|報告|示|主張|述べ|明記|記載|説明|強調|結論)))", re.I)
_NONASSERTIVE_LINK = re.compile(r"\s+\b(?:whether|if|which|what|where|when|who)\b\s*|か(?=(?:ご教示|お教え|教えて|確認))",
                                re.I)
_COORD = re.compile(r"\s*,\s*(?:and|but|or)?\s*|\s+(?:and|but|or)\s+|、|，|また、?|さらに、?|そして、?", re.I)
_TOKEN = re.compile(r"[A-Za-z][A-Za-z'’\-]*|\d+(?:[.,]\d+)*%?|[^\sA-Za-z\d]")
_JA_SUBJECT = re.compile(r"(?<![でにとへらよ])(?:は|が)(?![、。]?$)")


# Modifiers that turn a topic into a result ("perfect accuracy", "the best baseline"). Used only as
# an extra guard on the noun phrase a pointer or a declined request names; the frame itself is
# still confirmed positively.
_EVALUATIVE = re.compile(
    r"\b(?:perfect|perfectly|best|better|worse|worst|superior|inferior|optimal|robust|significant(?:ly)?|"
    r"state-of-the-art|sota|consistent(?:ly)?|always|never|flawless|strong(?:er|est)?|clear(?:ly)?|"
    r"large(?:r|st)?|substantial(?:ly)?|dramatic(?:ally)?|outperform\w*|beat\w*|surpass\w*|improv\w*|gains?|"
    r"wins?|record|unprecedented|remarkabl[ey]|excellent|high(?:er|est)?|low(?:er|est)?)\b"
    r"|完璧|最良|最高|最善|最適|優れ|優位|上回|下回|全て|すべて|全件|常に|有意|大幅|圧倒", re.I)


def _evaluative(text):
    import claims
    return bool(_EVALUATIVE.search(unicodedata.normalize("NFKC", text))
                or claims._content_screen(text.strip() + "."))


def _neutral_np(text):
    """A noun phrase that names a topic: no own work (besides an authorial subject), no number,
    no result cue and no evaluative modifier."""
    import claims
    body = re.sub(r"^\s*(?:we|i|the authors)\b", " ", unicodedata.normalize("NFKC", text), flags=re.I)
    return not (_own_work(body) or has_number(body) or _EVALUATIVE.search(body)
                or claims._content_screen(body.strip() + "."))


_LEADING_ADVERBS = frozenset("yet still so then thus hence however therefore besides indeed also moreover "
                             "nevertheless nonetheless instead meanwhile otherwise anyway where there".split())
# What a reason for declining positively names: a constraint, not a result.
_CONSTRAINT = re.compile(
    r"\b(?:not|no|cannot|can't|unable|lack\w*|beyond|outside|scope|licen[cs]\w*|forbid\w*|prohibit\w*|"
    r"restrict\w*|privacy|ethic\w*|consent|confidential\w*|proprietary|copyright\w*|budget|time|cost\w*|"
    r"resources?|compute|available|unavailable|access|permission|polic(?:y|ies)|venue|page\s+limit|space|"
    r"word\s+limit|deadline)\b"
    r"|規約|ライセンス|禁止|制限|範囲外|対象外|予算|時間|計算資源|入手|公開されていない|許可|倫理|同意|紙幅|字数|守秘", re.I)
_REASON_LINK = re.compile(r"^\s*,?\s*(?:because|since|as|due\s+to|given\s+that|owing\s+to)\b|ので|ため|から", re.I)


def _own_work(text):
    text = unicodedata.normalize("NFKC", text)
    return bool(OWN_EN.search(text) or OWN_JA.search(text)
                or re.search(r"\bthe\s+(?:proposed|presented|present)\s+\w+", text, re.I))


def _finite(segment, frame_clause=False):
    """True when an English segment has a finite predicate of its own, or a Japanese segment a
    subject of its own. Positive signs only: an auxiliary or copula, a pronoun subject followed
    by a word, a past form, or a determiner-noun-verb pattern ("our model beats")."""
    text = unicodedata.normalize("NFKC", segment)
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text) and not re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", text):
        return not frame_clause and bool(_JA_SUBJECT.search(text))
    # A run of Japanese or Chinese characters inside English counts as one noun ("提案手法 achieves").
    text_n = re.sub(r"[\u3040-\u30ff\u3400-\u9fff]+", " nounx ", text)
    words = [w.lower() for w in _TOKEN.findall(text_n) if re.match(r"[A-Za-z]", w)]
    while words and words[0] in _LEADING_ADVERBS:
        words = words[1:]                             # "yet it works", "still the gain holds"
    if any(w in _AUX for w in words):
        return True
    if not frame_clause and len(words) > 1 and words[0] in _SUBJ_PRON:
        return True
    if past_marked(text):
        return True
    for i, w in enumerate(words[1:], 1):
        if w.endswith("s") and not w.endswith(("ss", "us", "is", "ics", "sis", "ous")) and len(w) > 3:
            prev = words[i - 1]
            if prev in _DET or prev in _PREP or prev in _AUX:
                continue                              # "the baselines", "of answers": a noun
            follows = words[i + 1] if i + 1 < len(words) else None
            if i == 1 or (i >= 2 and words[i - 2] in _DET and (
                    not frame_clause or follows is not None and follows not in _PREP and follows not in ("and", "or"))):
                return True                           # "accuracy improves", "our model beats every"
    if frame_clause:
        return False                                  # the frame's own verb governs its noun phrases
    if words and words[0] in _DET:                    # "the proposed model dominates", "our pipeline never fails"
        for i, w in enumerate(words[2:], 2):
            if (w.endswith("s") and not w.endswith(("ss", "us", "is", "ics", "sis", "ous")) and len(w) > 3
                    and words[i - 1] not in _DET and words[i - 1] not in _PREP and words[i - 1] not in _AUX):
                return True
    # A second determiner with no preposition before it: two noun phrases joined by a verb.
    seen_det, last_prep = False, True
    for w in words:
        if w in _DET:
            if seen_det and not last_prep:
                return True
            seen_det = True
        last_prep = w in _PREP or w in ("and", "or")
    return False


def _alone(text, depth):
    """True when the segment, read as a sentence of its own, would be held."""
    import claims
    body = text.strip().strip(",;:、。").strip()
    if not body or not re.search(r"[^\W\d_]", body):
        return False
    if depth > 3:
        return True
    body = body[0].upper() + body[1:]
    if not re.search(r"[.!?。！？]$", body):
        body += "。" if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]$", body) else "."
    for sentence, role in claims.answer_sentences(body):
        cls = claims.sentence_class(sentence, role, _depth=depth + 1)[0]
        if cls not in claims.HARMLESS:
            return True
    return False


def _parts(text, frame):
    """[(link, segment)] with link in start, assertive, nonassertive, coord."""
    parts, pos = [("start", "")], 0
    pattern = re.compile("(" + _ASSERTIVE_LINK.pattern + ")|(" +
                         (_NONASSERTIVE_LINK.pattern if frame in ("question", "background") else r"(?!x)x") +
                         ")|(" + _COORD.pattern + ")", re.I)
    for m in pattern.finditer(text):
        if m.start() == 0 and m.group(1) is None:
            continue
        parts[-1] = (parts[-1][0], parts[-1][1] + text[pos:m.start()])
        kind = "assertive" if m.group(1) is not None else "nonassertive" if m.group(2) is not None else "coord"
        if kind == "assertive" and _REASON_LINK.search(m.group(0)):
            kind = "reason"
        parts.append((kind, ""))
        pos = m.end()
    parts[-1] = (parts[-1][0], parts[-1][1] + text[pos:])
    return [(k, seg.strip()) for k, seg in parts if seg.strip() and re.search(r"[^\W_]", seg)]


def _frame_word_patterns(frame):
    if frame == "plan":
        return [FRAME_WORDS["plan_en"], FRAME_WORDS["plan_ja"]]
    return [FRAME_WORDS[frame]] if frame in FRAME_WORDS else []


def frame_holds(sentence, frame, frame_marker=None, courtesy=None, depth=0):
    """True when the whole sentence is positively read as the frame (see the section comment)."""
    text = strip_structure(sentence.strip()).rstrip(" .!?。！？")
    if frame == "prior_work":
        return not _own_work(text)
    patterns = _frame_word_patterns(frame)
    if frame == "greeting" and courtesy is not None:
        patterns = [courtesy, re.compile(r"ありがとうございま\S*|感謝(?:いたします|します|申し上げます)")]
    parts = _parts(text, frame)
    frame_index = None
    for i, (_, seg) in enumerate(parts):
        if any(p.search(seg) for p in patterns):
            frame_index = i
            break
    if frame_index is None:
        return False                                    # the frame's own words are not there
    in_frame = {frame_index}
    for i in range(frame_index + 1, len(parts)):        # continuations of the frame clause
        link, seg = parts[i]
        if link == "coord" and not _finite(seg) and not has_number(seg):
            in_frame.add(i)
        else:
            break
    for i in range(frame_index - 1, -1, -1):            # Japanese: the frame predicate comes last
        link, seg = parts[i + 1][0], parts[i][1]
        if link == "coord" and parts[i][0] in ("start", "coord") and frame == "plan" \
                and _JA_ACTION_CONT.search(seg.strip()) and not has_number(seg) and not _JA_SUBJECT_OWN(seg):
            in_frame.add(i)
            continue
        # Japanese: the frame predicate comes last. English: a list of subjects before it
        # ("Precision, recall and calibration error are reported in ...").
        if link == "coord" and parts[i][0] in ("start", "coord") and not _finite(seg) and not has_number(seg):
            in_frame.add(i)
        else:
            break
    clause = " and ".join(parts[i][1] for i in sorted(in_frame))
    if has_number(clause):
        return False
    # The frame clause itself.
    rest = clause
    for p in patterns:
        rest = p.sub(" ", rest)
    if frame == "plan" and not _plan_action(clause):
        return False                                    # a prediction ("will achieve"), not an intended action
    if frame in ("plan", "not_done", "decline"):
        japanese = re.search(r"[\u3040-\u30ff\u4e00-\u9fff]{2}", clause)
        authored = (_AUTHORS_EN.search(clause) or _AUTHORS_JA.search(clause) or _PASSIVE_ACTION.search(clause)
                    or frame == "plan" and re.match(r"^\s*(?:will|shall)\b", clause, re.I)   # subject elided
                    or japanese and not _JA_SUBJECT_OWN(clause)
                    or re.match(r"^\s*(?:this|that|it|such)\b", clause, re.I) and frame == "decline")
        if not authored:
            return False
        rest = re.sub(r"^\s*(?:we|i|the authors|let us|let's)\b", " ", rest, flags=re.I)
        rest = re.sub(r"\bbe\s+\w+", " ", rest)          # "will be reported": the frame's own passive
    if frame == "question":
        if _own_work(clause):
            return False
        if re.search(r"\b(?:why|how)\b|なぜ|どうして", clause, re.I) and not _AUX_TO_REVIEWER(clause):
            return False
    elif frame == "background":
        if _own_work(clause):
            return False
    elif _finite(rest, frame_clause=True):
        return False
    if frame in ("pointer", "definition", "greeting", "decline") and not _neutral_np(rest):
        return False
    # A clause after a verb of saying, with "that" left out, is judged alone (fix 5).
    if frame not in ("background", "question", "prior_work"):
        for i in sorted(in_frame):
            for rest in _saying_clauses(parts[i][1]):
                if _alone(rest, depth):
                    return False
    # Every other part is judged alone (or, for reported content, checked for own work).
    for i, (link, seg) in enumerate(parts):
        if i in in_frame:
            continue
        before_nonassertive = i + 1 < len(parts) and parts[i + 1][0] == "nonassertive"
        if frame in ("question", "background") and (link == "nonassertive" or before_nonassertive):
            if _own_work(seg) or has_number(seg) or frame == "background" and _evaluative(seg):
                return False
            continue
        if frame == "background" and i > frame_index and link != "coord":
            # The reviewer's words, restated: they must not carry a result about the work.
            if _own_work(seg) or has_number(seg) or _evaluative(seg):
                return False
            continue
        if frame == "decline" and link == "reason" and i > frame_index:
            # The reason a decline must give: a constraint, not a result about the work.
            if not (_CONSTRAINT.search(seg) and _neutral_np(seg)):
                return False
            continue
        if link == "coord" and _authorial_text_action(seg):
            continue
        if _alone(seg, depth):
            return False
    return True


_TEXT_ACTION = re.compile(
    r"^\s*(?:we|i)\s+(?:also\s+|now\s+|explicitly\s+|briefly\s+)?(?:state|note|acknowledge|mention|discuss|describe|"
    r"explain|clarify|list|cite|define|summari[sz]e|point\s+out|flag)\b(.*)$", re.I)


def _authorial_text_action(segment):
    """"we state this limit", "we cite Y there": the authors say what the text does, in the
    present tense, about a neutral noun phrase. Only as a part of a frame, never on its own."""
    m = _TEXT_ACTION.match(unicodedata.normalize("NFKC", segment))
    return bool(m) and not _finite(m.group(1), frame_clause=True) and _neutral_np(m.group(1))


_PLAN_LEAD = re.compile(
    r"\b(?:will|shall|plan(?:s|ned)?\s+to|intend(?:s|ed)?\s+to|are\s+going\s+to|aim\s+to|would\s+like\s+to)\s+"
    r"(?:(?:also|now|then|further|carefully|explicitly|briefly|gladly|additionally|promptly|first|next)\s+)*"
    r"(?:(?:try|attempt|seek|continue|be\s+(?:happy|glad|able))\s+to\s+)?(?:be\s+(?:\w+ly\s+)?)?([\w-]+(?:\s+up)?)", re.I)
_AUTHOR_ACTION_WORD = re.compile(r"^(?:" + _AUTHOR_ACTION + r")(?:s|d|ed|n|ped|ing)?(?:\s+up)?$", re.I)
_JA_ACTION = re.compile(
    r"(?:追加|追記|修正|記載|報告|実施|公開|明記|検討|対応|加筆|改訂|説明|補足|掲載|提示|記述|整理|実行|再実行|分析|評価|検証|"
    r"計算|集計|収集|比較|確認|調査|議論|言及|引用|拡充|更新|削除|差し替え|行|お示し|ご報告)(?:を)?(?:いた|致|さ|し)?"
    r"(?:し|する|します|いたします|致します|せていただきます|う|います)?(?:予定|つもり|方針)?")


_JA_ACTION_STEM = re.compile(
    r"(?:追加|追記|修正|記載|報告|実施|公開|明記|検討|対応|加筆|改訂|説明|補足|掲載|提示|記述|整理|実行|分析|解析|評価|検証|計算|"
    r"集計|収集|比較|照合|確認|調査|議論|言及|引用|拡充|更新|削除|差し替え|統一|共有|提供|再現|行い|行う|揃え|示)")
# A Japanese clause in the continuative form of an authorial action ("…を表2で報告し、"): a parallel
# action under the plan or report that ends the sentence, whatever is topicalised before it.
_JA_ACTION_CONT = re.compile(_JA_ACTION_STEM.pattern + r"(?:し|して|い|え)$")


def _plan_action(clause):
    """The plan is an action the authors intend: the verb under "will" is an authorial action
    ("add", "report", "be reported"), or the Japanese plan names one (追加する予定)."""
    text = unicodedata.normalize("NFKC", clause)
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]{2}", text) and not re.search(r"\b(?:will|shall|plan|intend)\b", text, re.I):
        m = FRAME_WORDS["plan_ja"].search(text)
        if not m:
            return False
        before = text[max(0, m.start() - 12):m.end()]
        return bool(_JA_ACTION_STEM.search(before)) or "今後" in text and bool(_JA_ACTION.search(text))
    m = _PLAN_LEAD.search(text)
    if not m:
        return bool(re.search(r"\b(?:in\s+future\s+work|in\s+the\s+camera-ready|in\s+the\s+final\s+version)\b",
                              text, re.I)) and bool(_AUTHORS_EN.search(text))
    return bool(_AUTHOR_ACTION_WORD.match(m.group(1)))


# ---------------------------------------------------------------------------------------------
# r4 (fix 5): a clause with "that" left out.
#
# Verbs of saying, showing and finding take a clause as their object with or without "that"
# ("we will report [that] the models beat every baseline"). After such a verb, what follows is
# treated as a possible clause and judged alone, unless it is positively a noun phrase: a
# pronoun object, or a short noun phrase (at most two content words before a preposition or the
# end, with no second determiner and no verb form among them). Anything else is a clause, so a
# subject in the plural with a verb in the base form ("the models beat ...") does not slip
# through for lack of an -s or -ed ending.
_SAYING_VERBS = (r"report|show|state|note|explain|clarify|confirm|demonstrate|argue|mention|emphasi[sz]e|"
                 r"highlight|acknowledge|find|conclude|verify|prove|claim|say|indicate|stress|point\s+out|"
                 r"establish|observe|assert|reiterate|remark")
_SAYING = re.compile(r"\b(?:" + _SAYING_VERBS + r")(?:s|es|ed|d|ing)?\b\s+(?!that\b|whether\b|if\b|how\s+many\b|"
                     r"how\s+much\b)(.+)$", re.I)
_OBJECT_PRONOUN = frozenset("it them this these those both all each one ones".split())
# Verbs that commonly report a result. A fallback only, for a two-word clause such as "the
# models win"; longer clauses are caught by structure.
_RESULT_VERB = re.compile(
    r"^(?:beat|outperform|exceed|surpass|match|improve|reduce|increase|decrease|achieve|reach|obtain|yield|hold|"
    r"generali[sz]e|win|fail|dominate|remain|stay|perform|work|converge|scale|transfer|solve|predict|detect|"
    r"rank|lead|lag|trail|rival|equal|top|overtake|underperform|succeed|help|hurt|matter|differ|agree|"
    r"replicate|reproduce|persist|vanish|disappear|emerge|drop|rise|grow|shrink|exist)(?:s|es|ed|d)?$", re.I)


# The words of the reviewer's comment for the issue being checked (set by review.claim_checks).
# A noun phrase of several words after a verb of saying is accepted only when it names what the
# reviewer asked about; without this context nothing longer than one word is accepted.
REQUEST_WORDS = contextvars.ContextVar("request_words", default=None)
_STOP = frozenset("a an the this that these those of in on at for with by to from and or is are was were be "
                  "been it its their our your we you they he she i please also more any some each every all "
                  "can could would should will may might must do does did not no".split())


def _stem(word):
    word = word.lower()
    for suffix in ("ies", "es", "s", "ed", "ing"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[:-len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def content_words(text):
    """Stems of the content words of a text, and its runs of Japanese or Chinese characters."""
    text = unicodedata.normalize("NFKC", text or "")
    found = {_stem(w) for w in re.findall(r"[A-Za-z][A-Za-z\-]+", text) if w.lower() not in _STOP}
    found |= set(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]+", text))
    return found


_YES_NO = re.compile(r"^\s*(?:do|does|did|is|are|was|were|has|have|had|can|could|would|will|should|may|might|must)"
                     r"\s+(?!you\b|the\s+authors\b|we\b)", re.I)


def request_words(comment):
    """Content words of what the reviewer asks for. A yes/no question about the work ("Do the
    models excel on unseen data?") and a clause after whether/if are hypotheses, not requested
    items, so their words do not count: echoing them after "we will report" is still a clause."""
    import claims
    kept = []
    for sentence in claims.sentences(unicodedata.normalize("NFKC", comment or "")):
        if _YES_NO.search(sentence):
            continue
        kept.append(re.split(r"\b(?:whether|if|that|how|why|what|which)\b|かどうか|か(?=を|、|。)", sentence, flags=re.I)[0])
    return content_words(" ".join(kept))


@contextlib.contextmanager
def requested(comment):
    """Make the reviewer's comment the context for noun-phrase checks."""
    token = REQUEST_WORDS.set(request_words(comment))
    try:
        yield
    finally:
        REQUEST_WORDS.reset(token)


_NOUN_SUFFIX = re.compile(r"(?:tion|sion|ment|ness|ity|ance|ence|ism|ure|ison|ysis|sis|ogy|ship|hood|age|ics)$")
_PLACEMENT = frozenset("revision revised version camera-ready final paper manuscript text main appendix "
                       "appendices supplement supplementary material materials section sections subsection table "
                       "tables figure figures footnote footnotes discussion limitations introduction conclusion "
                       "page pages repository release outcome outcomes whatever regardless".split())


def _np_only(text):
    """True when the text after a verb of saying is POSITIVELY a noun phrase (r4 fix 6).

    Accepted: nothing; a pronoun object ("it", "them", "these" before a preposition or the end);
    a single content word ("report precision"); or several content words that all name what the
    reviewer's comment asks about ("the paired bootstrap test" when the comment asks for one).
    Anything else, including a clause with a verb this module has never seen ("the models excel
    on unseen data", "the models suffice"), is not confirmed and is judged as a clause. Every
    content word of the whole text counts, not only those before the first preposition."""
    plain = unicodedata.normalize("NFKC", text)
    text_n = re.sub(r"[\u3040-\u30ff\u3400-\u9fff]+", " nounx ", plain)
    words = [w.lower() for w in _TOKEN.findall(text_n) if re.match(r"[A-Za-z]", w)]
    if not words:
        return True
    if words[0] in _OBJECT_PRONOUN:
        rest = [w for w in words[1:] if w not in _DET]
        if not rest:
            return True
        if (words[1] in _PREP or words[1] in ("whatever", "regardless")) and all(
                w in _PREP or w in _PLACEMENT for w in rest):
            return True                       # "them whatever the outcome", "it in the appendix"
    content = [w for w in words if w not in _DET and w not in _PREP and w not in ("and", "or", "nounx")
               and not w.endswith("ly") and w not in _OBJECT_PRONOUN - {"it", "them"}]
    cjk = re.findall(r"[\u3040-\u30ff\u3400-\u9fff]+", plain)
    if any(w in _AUX for w in words) or past_marked(plain):
        return False
    # Coordinated single nouns ("precision and recall") are each one word.
    groups, current = [], []
    for w in words:
        if w in ("and", "or") or w in _PREP:
            groups.append(current)
            current = []
        elif w not in _DET and not w.endswith("ly"):
            current.append(w)
    groups.append(current)
    head = groups[0]
    if any(_RESULT_VERB.match(w) for w in content) or cjk and not REQUEST_WORDS.get():
        return False
    first_prep = next((i for i, w in enumerate(words) if w in _PREP), len(words))
    tail_words = [w for w in words[first_prep:] if w not in _DET and w not in _PREP and w not in ("and", "or")]
    tail_ok = all(w in _PLACEMENT for w in tail_words)
    if len(head) <= 1 and all(len(g) <= 1 for g in groups) and not cjk:
        return True
    # Two words whose last carries a noun suffix ("the tokenizer comparison"): a subject and a
    # verb cannot end that way, so this is a noun phrase by its form, not by a list of words.
    if (len(head) == 2 and _NOUN_SUFFIX.search(head[-1]) and head[0] not in _SUBJ_PRON and tail_ok
            and all(len(g) <= 1 for g in groups[1:]) and not cjk):
        return True
    known = REQUEST_WORDS.get()
    if not known:
        return False
    # Words after the first preposition may also say where the item will appear (a closed list).
    first_prep = next((i for i, w in enumerate(words) if w in _PREP), len(words))
    tail = set(words[first_prep:]) | {"whatever", "regardless", "outcome", "outcomes"}
    return (all(_stem(w) in known or (w in tail and w in _PLACEMENT) for w in content if w not in ("it", "them"))
            and all(c in known or any(c in k or k in c for k in known if len(k) > 1) for c in cjk)
            and not any(_RESULT_VERB.match(w) for w in content))


def _saying_clauses(segment):
    """The possible clauses that follow a verb of saying in a segment."""
    found = []
    for m in _SAYING.finditer(unicodedata.normalize("NFKC", segment)):
        rest = m.group(1).strip()
        if rest and not _np_only(rest):
            found.append(rest)
    return found


def _AUX_TO_REVIEWER(clause):
    return bool(re.search(r"\b(?:does|do|did|would|could|can|will)\s+(?:the\s+reviewer|you)\b", clause, re.I))


def _JA_SUBJECT_OWN(clause):
    """A Japanese clause whose subject is not the authors and is not the deliverable: "我々のモデルは…予定"."""
    return bool(re.search(r"(?:モデル|手法|システム|提案手法|本手法)(?:は|が)", clause))
