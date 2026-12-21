"""r4: registered run records for completion claims ("we ran X").

A person registers each run once: its ID, version, the files it read and the files it wrote. The
tool stores SHA-256 digests (never file contents or absolute paths) in an append-only,
hash-chained file `run-records.json` inside the case folder. A completion decision that says
"supported" for an execution or result claim must point at such a record, and its inputs, outputs
and version must match it. If a registered output file later changes or disappears, the decision
stops applying.

What this proves: the named files existed, had these digests when registered and still have them.
What it does not prove: that the experiment was run as described, that the code produced the
files, or that the files are what the sentence says. Anyone who can edit the case folder can
register a record. A hash chain detects edits to earlier records, not the removal of the newest
one. These limits are repeated in SIGNING.md and in the report's `assurance` field.

File names are relative to the case folder, with forward slashes (`artifacts/out.csv`).

usage: python execution_record.py register RUN --id ID --version TEXT --output FILE [--input FILE]
                                   [--input-digest NAME=SHA256] [--script FILE]
       python execution_record.py list RUN      python execution_record.py verify RUN
       python execution_record.py hash FILE
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

FILE = "run-records.json"
FORMAT = "rebuttallab-run-records-r4"
GENESIS = "0" * 64
MAX_BYTES = 200_000_000
MAX_FILES = 50
EXECUTION_STAGES = ("execution", "result")
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}")
NAME = re.compile(r"[^\x00-\x1f\\:*?\"<>|]{1,200}")
SHA = re.compile(r"[a-f0-9]{64}")

# Words that fill a field without saying anything. Compared after NFKC and case folding.
PLACEHOLDERS = {
    "n/a", "na", "none", "null", "nil", "tbd", "todo", "tba", "xx", "xxx", "foo", "bar", "baz",
    "ok", "okay", "yes", "no", "done", "test", "tests", "dummy", "sample", "example", "placeholder",
    "unknown", "same", "as above", "see above", "later", "pending", "fill in", "asdf", "abc",
    "なし", "無し", "不明", "未定", "同上", "後で", "あとで", "記入予定", "仮", "ダミー", "テスト",
    "済", "済み", "確認済み", "実施済み", "ok です",
}


class RecordError(ValueError):
    """Message is a stable reason code."""


def _require(condition, code):
    if not condition:
        raise RecordError(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def vacuous(text, minimum=2):
    """True for an entry that carries no information: empty, a filler word, a repeated character,
    or fewer than `minimum` letters or digits. CJK characters count as letters."""
    if not isinstance(text, str):
        return True
    value = unicodedata.normalize("NFKC", text).strip().casefold()
    value = re.sub(r"\s+", " ", value)
    if value in PLACEHOLDERS:
        return True
    letters = [c for c in value if c.isalnum()]
    if len(letters) < minimum:
        return True
    if len(set(letters)) == 1 and len(letters) < 8:
        return True
    return False


def same_text(a, b):
    def norm(text):
        return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text)).strip().casefold())
    return norm(a) == norm(b)


def safe_name(name):
    """A file name inside the case folder: relative, no parent steps, no drive or backslash."""
    return (isinstance(name, str) and bool(NAME.fullmatch(name)) and not name.startswith(("/", "~"))
            and not name.endswith("/") and ".." not in Path(name).parts
            and not re.match(r"^[A-Za-z]:", name) and name not in (".", "") and "//" not in name)


def hash_file(run, name):
    """SHA-256 and size of a regular file inside the case folder. Links are refused."""
    run = Path(run)
    _require(safe_name(name), "invalid_artifact_name")
    path = run/name
    try:
        _require(path.is_file() and not path.is_symlink(), "artifact_missing")
        resolved = path.resolve()
        _require(resolved.is_relative_to(run.resolve()), "artifact_outside_case")
        # Every parent below the case folder must be a real directory, not a link.
        for parent in path.parents:
            if parent == run:
                break
            _require(not parent.is_symlink(), "artifact_outside_case")
        size = path.stat().st_size
        _require(size <= MAX_BYTES, "artifact_too_large")
        h = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        raise RecordError("artifact_missing") from None
    return h.hexdigest(), size


def _seal(entry):
    body = {k: v for k, v in entry.items() if k != "record_sha256"}
    return digest(canonical(body))


def _files(rows, code):
    _require(isinstance(rows, list) and len(rows) <= MAX_FILES, code)
    for row in rows:
        _require(isinstance(row, dict) and set(row) == {"name", "sha256", "size", "verifiable"}
                 and safe_name(row["name"]) and isinstance(row["sha256"], str)
                 and SHA.fullmatch(row["sha256"]) and type(row["verifiable"]) is bool
                 and (row["size"] is None or (type(row["size"]) is int and row["size"] >= 0)), code)
    return rows


def _check_entry(entry):
    _require(isinstance(entry, dict) and set(entry) == {
        "run_id", "version", "registered_utc", "prev_sha256", "inputs", "outputs", "script",
        "record_sha256"}, "invalid_run_records")
    _require(isinstance(entry["run_id"], str) and RUN_ID.fullmatch(entry["run_id"]), "invalid_run_records")
    _require(isinstance(entry["version"], str) and not vacuous(entry["version"])
             and len(entry["version"]) <= 500, "invalid_run_records")
    _require(isinstance(entry["registered_utc"], str)
             and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", entry["registered_utc"]), "invalid_run_records")
    _require(isinstance(entry["prev_sha256"], str) and SHA.fullmatch(entry["prev_sha256"]), "invalid_run_records")
    _files(entry["inputs"], "invalid_run_records")
    _files(entry["outputs"], "invalid_run_records")
    _require(any(f["verifiable"] for f in entry["outputs"]), "invalid_run_records")
    if entry["script"] is not None:
        _files([entry["script"]], "invalid_run_records")
    _require(isinstance(entry["record_sha256"], str) and entry["record_sha256"] == _seal(entry),
             "run_records_chain_broken")


def load(run):
    """The registered records in order. Raises RecordError for a malformed or edited file."""
    path = Path(run)/FILE
    if not path.exists():
        return []
    _require(path.is_file() and not path.is_symlink(), "invalid_run_records")
    try:
        data = json.loads(path.read_bytes().decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise RecordError("invalid_run_records") from None
    _require(isinstance(data, dict) and set(data) == {"format", "records"} and data["format"] == FORMAT
             and isinstance(data["records"], list), "invalid_run_records")
    previous, seen = GENESIS, set()
    for entry in data["records"]:
        _check_entry(entry)
        _require(entry["prev_sha256"] == previous, "run_records_chain_broken")
        _require(entry["run_id"] not in seen, "duplicate_run_id")
        seen.add(entry["run_id"])
        previous = entry["record_sha256"]
    return data["records"]


def _write(run, records):
    path = Path(run)/FILE
    text = json.dumps({"format": FORMAT, "records": records}, ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_name("." + path.name + ".tmp-" + os.urandom(4).hex())
    with tmp.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, path)


def logical_name(name):
    """The logical name of a registered name: the normalised path, case-folded only where the platform
    folds case. This is what an input registered by digest only is known by."""
    import posixpath
    return ("name", os.path.normcase(posixpath.normpath(name)))


def file_identity(run, name):
    """What a registered name stands for. For a file that can be read: the file system's own identity
    (device and file index), so "x.txt", "./x.txt", a hard link to it and, on a case-insensitive file
    system, "X.TXT" are one file while two files that differ only in case on a case-sensitive system,
    or two independent copies of the same content, are two. Otherwise (a name with no file: a missing
    artifact) the logical name. An input registered by digest only is NOT looked up here: it has no
    file in the case, and a file that later appears under the same name does not change what the
    declaration means (B-47). Use logical_name for it."""
    try:
        found = os.stat(Path(run)/name)
        if found.st_ino:
            return ("file", found.st_dev, found.st_ino)
    except OSError:
        pass
    return logical_name(name)


def register(run, run_id, version, outputs, inputs=(), input_digests=(), script=None, now=None):
    """Append a record. `outputs`, `inputs` and `script` are files inside the case folder, hashed
    now. `input_digests` are (name, sha256) pairs for large inputs kept elsewhere: they are
    recorded as declared and cannot be rechecked. At least one output must be a case file."""
    import datetime as dt
    run = Path(run)
    _require(run.is_dir() and not run.is_symlink(), "invalid_case")
    _require(isinstance(run_id, str) and RUN_ID.fullmatch(run_id) and not vacuous(run_id), "invalid_run_id")
    _require(not vacuous(version) and len(version) <= 500, "vacuous_version")
    _require(outputs, "output_required")
    records = load(run)
    _require(all(r["run_id"] != run_id for r in records), "duplicate_run_id")

    def entries(names):
        rows = []
        for name in names:
            sha, size = hash_file(run, name)
            rows.append({"name": name, "sha256": sha, "size": size, "verifiable": True})
        return rows
    ins = entries(inputs)
    for name, sha in input_digests:
        _require(safe_name(name) and isinstance(sha, str) and SHA.fullmatch(sha), "invalid_input_digest")
        ins.append({"name": name, "sha256": sha, "size": None, "verifiable": False})
    outs = entries(outputs)
    names = [f["name"] for f in ins + outs]
    # One file under two spellings, or two names that are one file (a hard link, or names that differ
    # only in case where the platform folds case), is one artifact, not two (audit B-37, B-42). A file
    # that can be read is compared by its identity on the file system, the same rule the builder uses
    # to follow a file through the records (file_identity); an input registered by digest only has no
    # file to compare and is compared by its normalised name.
    # Files are compared by identity; a digest-only input only by its logical name (B-47), and every
    # name, declared or not, is compared by logical name so that "x.txt" and "./x.txt" cannot both appear.
    identities = [file_identity(run, f["name"]) for f in ins + outs if f["verifiable"]]
    logical = [logical_name(f["name"]) for f in ins + outs]
    _require(len(names) == len(set(names)) and len(logical) == len(set(logical))
             and len(identities) == len(set(identities)) and len(ins) + len(outs) <= MAX_FILES, "duplicate_artifact")
    entry = {"run_id": run_id, "version": version.strip(),
             "registered_utc": (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "prev_sha256": records[-1]["record_sha256"] if records else GENESIS,
             "inputs": ins, "outputs": outs,
             "script": entries([script])[0] if script else None}
    entry["record_sha256"] = _seal(entry)
    _check_entry(entry)
    _write(run, records + [entry])
    return entry


def assess(run):
    """Current state of every registered run: {run_id: summary}. A record whose output or
    rechecked input no longer matches is `artifact_changed` or `artifact_missing`."""
    run = Path(run)
    result = {}
    for entry in load(run):
        status = "registered"
        for row in entry["inputs"] + entry["outputs"] + ([entry["script"]] if entry["script"] else []):
            if not row["verifiable"]:
                continue
            try:
                sha, _ = hash_file(run, row["name"])
            except RecordError as exc:
                status = "artifact_missing" if str(exc) == "artifact_missing" else "artifact_changed"
                break
            if sha != row["sha256"]:
                status = "artifact_changed"
                break
        result[entry["run_id"]] = {
            "status": status, "record_sha256": entry["record_sha256"], "version": entry["version"],
            "inputs": [f["name"] for f in entry["inputs"]],
            "outputs": [f["name"] for f in entry["outputs"]],
            "declared_inputs": [f["name"] for f in entry["inputs"] if not f["verifiable"]],
            "artifacts": [dict(name=f["name"], sha256=f["sha256"], verifiable=f["verifiable"])
                          for f in entry["inputs"] + entry["outputs"]]}
    return result


def _mentions(text, names):
    """True if the text names one of the files or values as a whole token ("in.csv" is not found
    inside "other-in.csv")."""
    text = unicodedata.normalize("NFKC", text).casefold()
    for name in names:
        for candidate in {name, Path(name).name}:
            token = re.escape(unicodedata.normalize("NFKC", candidate).casefold())
            if re.search(r"(?<![\w.-])" + token + r"(?![\w-]|\.\w)", text):
                return True
    return False


# --- what the sentence claims, read from the text (r4 fix 2 and 3) ----------------------------
#
# The stage a person writes in a decision is a label, not evidence. Whether a held paragraph
# needs a registered run is read from its wording, by a rule that fails toward "needs a run":
#
# * A clause counts as an edit only if EVERY word of it belongs to a short closed vocabulary of
#   editing (an edit verb, a part of the manuscript, articles, prepositions, the reviewer's
#   comment). One word outside it, such as "completed", "verified" or "accuracy", makes the clause
#   unknown. The list of words that signal work is not what protects; the closed list is.
# * A sentence is split into clauses at coordinators ("and", commas, "、"). One unknown clause
#   in a sentence of several clauses makes the whole sentence need a run, whatever else it says,
#   because the sentence may report two things and only one is an edit.
# * A clause counts as an interpretation only if it is hedged, has no number, no past or perfect
#   verb and no first-person action. Plans, questions, courtesy and the like are harmless only on
#   their own clause.
# * In a paragraph that already holds a completion claim, a sentence that is not clearly an edit,
#   an interpretation or harmless also needs a run: it may be a second report.
#
# Heuristic wording lists cannot be complete; on a miss the safe direction is "needs a record".
_STRUCTURE = re.compile(
    r"(?<![A-Za-z])(?:section|sec\.|table|figure|fig\.|appendix|eq\.|equation|line|page|theorem|lemma|algorithm|step|"
    r"reviewer|referee|comment|point|question|r|節|章|表|図|付録|式|行|ページ|査読者|コメント)\s*[A-Za-z]?\d+(?:[.\-]\d+)*",
    re.I)
_WORK_EN = re.compile(
    r"\b(?:ran|run|runs|rerun|re-?ran|repeated|conducted?|performed?|executed?|carried out|trained|retrained|"
    r"replicat\w*|reproduc\w*|simulat\w*|comput\w*|calculat\w*|measur\w*|collect\w*|tested|testing|"
    r"evaluat\w*|analy[sz]\w*|bootstrap\w*|ablat\w*|experiment\w*|obtained|observ\w*|found|showed|shown|"
    r"shows?|demonstrat\w*|confirm\w*|reveal\w*|yield\w*|improv\w*|reduc\w*|increas\w*|decreas\w*|"
    r"outperform\w*|significan\w*|statistic\w*|complet\w*|finish\w*|verif\w*|validat\w*|achiev\w*|"
    r"p\s*[<=>]|n\s*=)\b"
    r"|\b(?:new|additional|further|extra|follow-?up|supplementary|updated|extended|latest|recent)\b[^.!?\n]{0,40}"
    r"\b(?:results?|experiments?|analys[ie]s|ablations?|runs?|evaluations?|tests?|data|findings?)\b", re.I)
_WORK_JA = re.compile(
    r"実施|実験|行った|行いました|おこなっ|確認した|確認でき|確認され|得られ|示された|示した|見られ|観察|測定|検定|"
    r"評価し|分析し|解析し|再現し|検証し|集計|計算し|追加(?:の)?(?:実験|解析|分析|検証|評価|試験)|有意|向上|低下|"
    r"改善|増加|減少|上回|下回|完了|完遂|達成|点検|結果(?:は|が|、)(?:同様|変わ|一致|得)")

_EDIT_VERBS_EN = frozenset("""revised revise revising updated update clarified clarify corrected correct reworded
reword rephrased rephrase changed change edited edit modified modify rewrote rewritten rewrite expanded expand
reorganized reorganised moved move inserted insert added add amended amend fixed fix shortened shorten removed
remove deleted delete replaced replace renamed rename relocated relocate polished tightened streamlined""".split())
_WORDS_EN = frozenset("""we i our authors author have has had been be was were is are also now then already accordingly
carefully slightly minor minorly thoroughly the a an this that these those it its their his her your in of to on for
with and as per by at from into throughout within or both each all any some please see further requested suggested
asked raised pointed out reviewer reviewers referee comment comments point points request requests suggestion
suggestions concern concerns text texts manuscript paper wording sentence sentences paragraph paragraphs section
sections subsection subsections abstract introduction discussion limitation limitations caption captions reference
references citation citations footnote footnotes notation definition definitions description descriptions
explanation explanations appendix appendices statement statements terminology title figure figures table tables
equation equations symbol symbols typo typos grammar spelling language formatting layout order clarity readability
accordingly respectively too well so that thus therefore here below above following previous earlier later
more fully clearly explicitly briefly further additionally also""".split())
_JA_NOUN = ("本文 原稿 論文 節 章 項 記述 説明 表現 文章 文言 文 段落 定義 脚注 参考文献 文献 引用 謝辞 キャプション 凡例 付録 "
            "用語 表記 タイトル 題名 概要 要旨 序論 導入 議論 考察 限界 制約 はじめに 図 表 式 数式 記号 誤字 脱字 タイポ 文法 "
            "体裁 書式 構成 順序 順番 箇所 部分 内容 全体 一部 各 該当 当該 それぞれ").split()
_JA_VERB = "修正 追記 加筆 改訂 書き換え 書き直し 書換 明確化 訂正 差し替え 変更 削除 追加 補足 整理 拡充 更新".split()
_JA_ENDING = ("しました いたしました いたしており しており しています していま して した し 済み する します いたします "
              "しております").split()
_JA_FUNCTION = ("を に の は が で と も や へ から まで など および ならびに 並びに また さらに あわせて 併せて 同様に 適宜 "
                "そのため ため ように とおり 通り ご指摘 指摘 ご要望 要望 コメント 査読者 レビュアー ご質問 ご提案 提案 "
                "ご意見 意見 上記 以下 今回 その この 当 につき について に関して において にて として により による "
                "のため です ます ました でした である だ").split()
_JA_STRIP = re.compile("|".join(sorted(
    [re.escape(v) + "(?:" + "|".join(map(re.escape, sorted(_JA_ENDING, key=len, reverse=True))) + ")?"
     for v in _JA_VERB] + [re.escape(w) for w in _JA_NOUN + _JA_FUNCTION], key=len, reverse=True)))
_JA_VERB_FOUND = re.compile("|".join(map(re.escape, _JA_VERB)))
_PUNCT = re.compile(r"[\s.,;:、。，．！!?？()（）「」『』\"'“”‘’\-–—/・]+")
_CLAUSE_SPLIT = re.compile(
    r"[;；]|,\s*|、|，|\s+(?:and|but|while|whereas|so|which|although|though|yet|then|also)\s+|"
    r"(?<=[a-z])\s+and\s+|(?:また|さらに|そして|ものの|とともに|うえで|が、)")
_HEDGE_EN = re.compile(
    r"\b(?:suggest\w*|indicat\w*|may|might|could|would|likely|plausibl\w+|possibl\w+|probabl\w+|"
    r"consistent with|one (?:explanation|interpretation|reading)|interpret\w*|"
    r"we (?:believe|think|argue|read|understand|expect|speculate|suspect)|can be (?:explained|understood|seen|read)|"
    r"appears? to|seems? to|reflects?)\b", re.I)
_HEDGE_JA = re.compile(r"示唆|考えられる|解釈|可能性|思われる|考える|読める|ではないか|かもしれない|だろう|推測|説明できる|捉え")
_HEDGE_PERSON = re.compile(r"\bwe (?:believe|think|argue|read|understand|expect|speculate|suspect)\b", re.I)
_PAST_EN = re.compile(
    r"\b(?:\w+ed|ran|found|got|made|took|saw|gave|showed|did|done|had|has|have|been|began|set|put|held|kept|led|"
    r"built|won|lost|met|paid|read|sent|spent|told|thought|understood|wrote|drew|chose|grew|knew|shown|seen|"
    r"taken|given|written|drawn|chosen|known|doubled|halved)\b", re.I)
_PAST_OK_EN = frozenset("based related expected limited biased skewed imbalanced unbalanced unexplained "
                        "correlated associated affected needed indeed supposed".split())
_PAST_JA = re.compile(r"(?:た|だった|でした|ました|済み|ており|ていた|てきた)(?:[。、\s]|$)")
_FIRST_PERSON = re.compile(r"\b(?:we|i|our|us|my)\b", re.I)


def _edit_only(clause):
    """True when every word of the clause is in the closed editing vocabulary. A clause made only of
    that vocabulary ("as requested by Reviewer 2") says nothing that needs evidence; numbers and any
    other word make it not an edit."""
    text = unicodedata.normalize("NFKC", clause).casefold()
    text = _STRUCTURE.sub(" ", text)
    text = re.sub(r"(?<=[a-z])['’]s\b", "", text)       # "reviewer's" is "reviewer"
    verbs_ja = bool(_JA_VERB_FOUND.search(text))
    previous = None
    while previous != text:                      # nested fragments: strip until nothing more is removed
        previous = text
        text = _JA_STRIP.sub(" ", text)
    text = _PUNCT.sub(" ", text)
    words = text.split()
    if not words and not verbs_ja:
        return False
    for word in words:
        word = word.strip("'")
        if word not in _EDIT_VERBS_EN and word not in _WORDS_EN:
            return False                         # a number, a CJK character or any other word
    return True


def _interpretive(clause):
    """A hedged clause with no number, no past or perfect verb and no first-person action."""
    text = unicodedata.normalize("NFKC", clause)
    if not (_HEDGE_EN.search(text) or _HEDGE_JA.search(text)) or re.search(r"\d", text):
        return False
    if _PAST_JA.search(text):
        return False
    if any(m.group().lower() not in _PAST_OK_EN for m in _PAST_EN.finditer(text)):
        return False
    return not _FIRST_PERSON.search(_HEDGE_PERSON.sub(" ", text))


def clauses(sentence):
    parts = [p.strip() for p in _CLAUSE_SPLIT.split(sentence) if p and p.strip()]
    return parts or [sentence.strip()]


def _past_marked(clause):
    """A past or perfect verb: the clause may report something as done."""
    text = unicodedata.normalize("NFKC", clause)
    return bool(_PAST_JA.search(text)) or any(
        m.group().lower() not in _PAST_OK_EN for m in _PAST_EN.finditer(text))


def clause_kind(clause, role="answer", harmless=None):
    """"work", "edit", "interpretation", "harmless" or None (unknown) for one clause.

    harmless(clause, role) returns the rules' class name when it is one that reports nothing as
    done (plan, question, courtesy, pointer, ...), else None. Every class, questions included, is
    harmless only when the clause has no number and no past or perfect verb, so that "we
    achieved X and will do Y" or "why did we achieve X?" cannot hide behind the frame."""
    text = unicodedata.normalize("NFKC", _STRUCTURE.sub(" ", clause))
    # r4: no frame is harmless by its form alone; the rules' class already requires that the
    # clause asserts nothing under it (claims.frame_holds), and numbers and past verbs never pass.
    named = harmless(clause, role) if harmless is not None else None
    if named and not re.search(r"\d", text) and not _past_marked(clause):
        return "harmless"
    if _WORK_EN.search(text) or _WORK_JA.search(text) or re.search(r"\d", text):
        return "work"
    if _edit_only(clause):
        return "edit"
    if _interpretive(clause):
        return "interpretation"
    return "harmless" if named else None


def sentence_kind(sentence, role="answer", harmless=None):
    """"work", "edit", "interpretation", "harmless" or None for a sentence.

    "work" if any clause is work, or if the sentence has several clauses and any of them is
    unknown (it may report two things). None for a single unknown clause (requires_run treats it
    as needing a run)."""
    whole = harmless(sentence, role) if harmless is not None else None
    if whole and not re.search(r"\d", unicodedata.normalize("NFKC", _STRUCTURE.sub(" ", sentence))) \
            and not _past_marked(sentence):
        return "harmless"           # the rules read the whole sentence as a harmless frame (claims.frame_holds)
    parts = clauses(sentence)
    kinds = [clause_kind(c, role, harmless) for c in parts]
    if "work" in kinds or (len(parts) > 1 and None in kinds):
        return "work"
    if None in kinds:
        return None
    if all(k in ("edit", "harmless") for k in kinds):
        return "edit" if "edit" in kinds else "harmless"
    return "interpretation"


def classify_sentence(sentence):
    """sentence_kind with no help from the rules' own classes (for tests and documentation)."""
    return sentence_kind(sentence)


def requires_run(items, harmless):
    """True when a held paragraph needs evidence of executed work whatever stage a decision names.

    items: [(sentence, role)] for the whole paragraph. harmless(clause, role): the rules' class
    for a clause is one that reports nothing as done (a plan, a question, courtesy, a pointer,
    a definition, a citation of prior work). Every sentence must be clearly an edit, a hedged
    interpretation or harmless; an unknown sentence beside them may be a second report, so it
    needs a run too."""
    return any(sentence_kind(sentence, role, harmless) in ("work", None) for sentence, role in items)


PROBLEM_TEXT = {
    "completion_stage_mismatch": "文は作業の実施や結果を述べていますが、段階が interpretation/edit になっています。段階の自己申告では記録の要件は外れません（登録済みの実行記録を指定する）",
    "completion_run_unregistered": "run_id が登録済みの実行記録にありません（先に execution_record.py register で登録する）",
    "completion_run_changed": "登録した入力・出力ファイルが変更または削除されています（元に戻すか、別の実行IDで登録し直す）",
    "completion_record_stale": "record_sha256 欄が現在の記録と一致しません（prepare が示す値を確認して書き直す）",
    "completion_record_mismatch": "inputs・outputs・version の記載が登録記録のファイル名・版と対応しません",
}


def fields_state(fields):
    """Which route a completion decision's fields take: 'run', 'manual' or None."""
    def has(name):
        value = fields.get(name)
        return isinstance(value, str) and bool(value.strip())
    if all(has(n) for n in ("run_id", "inputs", "outputs", "version")):
        return "run"
    if has("substitute") and has("scope"):
        return "manual"
    return None


def decision_problem(fields, assessed, needs_run=False):
    """Reason code if a completion decision's run fields do not match a registered run, else None.

    A registered run is needed when the stage is execution or result, or when the sentence itself
    reports work (`needs_run`, read from the text): the stage label never lifts the requirement.
    A sentence that is clearly an edit or an interpretation passes without a registered run, and
    is matched against the record when it names one."""
    fields = fields if isinstance(fields, dict) else {}
    stage = str(fields.get("stage", "")).strip()
    route = fields_state(fields)
    if route != "run":
        return None
    run_id = fields["run_id"].strip()
    record = (assessed or {}).get(run_id)
    if record is None:
        if stage in EXECUTION_STAGES:
            return "completion_run_unregistered"
        return "completion_stage_mismatch" if needs_run else None
    if record["status"] != "registered":
        return "completion_run_changed"
    given = str(fields.get("record_sha256", "")).strip()
    if given != record["record_sha256"]:
        return "completion_record_stale"
    if record["inputs"] and not _mentions(fields["inputs"], record["inputs"]):
        return "completion_record_mismatch"
    if not _mentions(fields["outputs"], record["outputs"]):
        return "completion_record_mismatch"
    if not _mentions(fields["version"], [record["version"]]):
        return "completion_record_mismatch"
    return None


def evidence_kind(fields, assessed):
    """'registered', 'manual' or 'declared' for a cleared completion decision."""
    fields = fields if isinstance(fields, dict) else {}
    route = fields_state(fields)
    if route == "run":
        record = (assessed or {}).get(fields["run_id"].strip())
        return "registered" if record and record["status"] == "registered" else "declared"
    return "manual" if route == "manual" else "declared"


def prefill(assessed, run_id):
    """Fields a person can start from for a registered run. Never a decision or a reason."""
    record = (assessed or {}).get(str(run_id).strip())
    if not record:
        return {}
    return {"run_id": str(run_id).strip(), "inputs": ", ".join(record["inputs"]) or "",
            "outputs": ", ".join(record["outputs"]), "version": record["version"],
            "record_sha256": record["record_sha256"]}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = cli.add_subparsers(dest="action", required=True)
    reg = sub.add_parser("register")
    reg.add_argument("run", type=Path)
    reg.add_argument("--id", required=True)
    reg.add_argument("--version", required=True)
    reg.add_argument("--output", action="append", default=[])
    reg.add_argument("--input", action="append", default=[])
    reg.add_argument("--input-digest", action="append", default=[], metavar="NAME=SHA256")
    reg.add_argument("--script")
    for name in ("list", "verify"):
        sub.add_parser(name).add_argument("run", type=Path)
    sub.add_parser("hash").add_argument("file", type=Path)
    args = cli.parse_args(argv)
    try:
        if args.action == "hash":
            _require(args.file.is_file() and not args.file.is_symlink(), "artifact_missing")
            result = {"sha256": digest(args.file.read_bytes())}
        elif args.action == "register":
            pairs = []
            for item in args.input_digest:
                name, _, sha = item.partition("=")
                pairs.append((name, sha))
            entry = register(args.run, args.id, args.version, args.output, args.input, pairs, args.script)
            result = {"registered": entry["run_id"], "record_sha256": entry["record_sha256"],
                      "note": "Registers file digests only. It does not show that the run took place."}
        else:
            state = assess(args.run)
            result = {"runs": {k: {"status": v["status"], "record_sha256": v["record_sha256"]}
                               for k, v in state.items()}}
            if args.action == "verify" and any(v["status"] != "registered" for v in state.values()):
                print(json.dumps(result))
                return 1
    except RecordError as exc:
        print(json.dumps({"errors": [str(exc)]}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
