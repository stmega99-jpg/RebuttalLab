"""Local PDF for internal review. Never runs TeX or embeds external resources."""
import os
import re
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

INK = "#162E40"
TEAL = "#006B64"
MUTED = "#496072"
RULE = "#D3DEDF"
PAPER = "#F1F7F6"
AMBER = "#86420D"
W, H = 595, 842
LEFT = 46
BODY = W - 2 * LEFT


def fonts():
    base = Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts"
    alternatives=[Path("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"),
                  Path("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"),
                  Path("/usr/share/fonts/ipa-gothic/ipag.ttf")]
    for name, default in (("Japanese", "BIZ-UDGothicR.ttc"), ("Strong", "BIZ-UDGothicB.ttc")):
        custom = os.environ.get("REBUTTAL_FONT_"+name.upper())
        path = Path(custom) if custom else next(
            (p for p in [base/default,*alternatives] if p.is_file()),base/default)
        if not path.is_file():
            raise ValueError("Japanese TrueType font missing")
        pdfmetrics.registerFont(TTFont(name, str(path), subfontIndex=0))


class Report:
    def __init__(self, path, report):
        fonts()
        self.pdf = Canvas(str(path), pagesize=(W,H), pageCompression=1)
        self.pdf.setTitle("Rebuttal Lab | Review report")
        self.pdf.setAuthor("Rebuttal Lab")
        self.page = 0
        self.report = report

    def text(self, x, y, text, size=10, face="Japanese", color=INK):
        p = self.pdf
        p.setFillColor(HexColor(color))
        p.setFont(face, size)
        p.drawString(x,H-y,text)

    def line(self, y):
        self.pdf.setStrokeColor(HexColor(RULE))
        self.pdf.line(LEFT,H-y,W-LEFT,H-y)

    def start(self, part):
        if self.page:
            self.pdf.showPage()
        self.page += 1
        self.part = part
        self.text(LEFT,43,"REBUTTAL   /   LAB",11,"Helvetica-Bold",TEAL)
        self.text(419,43,"INTERNAL REVIEW",9,"Helvetica-Bold",MUTED)
        self.line(58)
        self.line(787)
        self.text(LEFT,805,"SNAPSHOT   "+self.report["snapshot"][:16],8,"Courier",MUTED)
        self.text(507,805,f"{self.page:02d}",10,"Helvetica-Bold",TEAL)
        self.text(LEFT,87,part,19,"Strong")
        self.y=117

    def ensure(self, need):
        if self.y+need>775:
            self.start(self.part)

    def block(self, text, size=10, color=INK, face="Japanese", space=8):
        value = str(text).replace("\t","    ")
        if face.startswith("Helvetica") and not value.isascii():
            face = "Japanese"
        if face in ("Japanese","Strong"):
            widths = pdfmetrics.getFont(face).face.charWidths
            if any(ord(ch) not in widths for ch in value if not ch.isspace()):
                raise ValueError("Unsupported glyph in PDF")
        for para in value.splitlines():
            line = ""
            for word in re.findall(r"[a-zA-Z0-9_-]+|.",para):
                chunks = [word] if pdfmetrics.stringWidth(word,face,size)<=BODY else word
                for token in chunks:
                    if pdfmetrics.stringWidth(line+token,face,size)>BODY:
                        self.ensure(size)
                        self.text(LEFT,self.y,line,size,face,color)
                        self.y += size*1.56
                        line = ""
                    if line or token.strip():
                        line += token
            self.ensure(size)
            self.text(LEFT,self.y,line,size,face,color)
            self.y += size*1.56
        self.y += space

    def heading(self, title):
        self.ensure(56)
        self.line(self.y)
        self.y+=21
        self.block(title,11,TEAL,"Strong",4)

    def metrics(self):
        r=self.report
        self.pdf.setFillColor(HexColor(PAPER))
        self.pdf.roundRect(LEFT,H-self.y-56,BODY,58,5,fill=1,stroke=0)
        for n,(label,value) in enumerate([("ISSUES",r["issues"]),("WORDS",r["counts"]["words"]),
                                          ("CHARACTERS",r["counts"]["chars"]),
                                          ("WARNINGS",len(r["warnings"]))]):
            x=LEFT+16+121*n
            self.text(x,self.y+16,label,8,"Helvetica-Bold",MUTED)
            self.text(x,self.y+40,str(value),17,"Helvetica-Bold")
        self.y+=84


def write(folder, draft, evidence, report):
    from review import DECISIONS, sections, source_notes, replay_note
    p=Report(folder/"review-report.pdf",report)
    p.start("査読回答案　（内部確認用）")
    p.block("判定　"+report["verdict"]+"　外部配布不可",9,AMBER)
    p.metrics()
    mode=report["counting"]
    if not all(mode.values()):
        p.block("計数条件　"+("指摘ID見出し込み" if mode["include_id_headings"] else "指摘ID見出しを除外")
                +"、"+("空白込み" if mode["include_whitespace"] else "文字数から空白を除外"),9,MUTED)
    for key, body in sections(draft).items():
        p.heading(key)
        for paragraph in body.split("\n\n"):
            p.block(paragraph,12,INK,"Helvetica",13)
    p.heading("確認状況")
    import verdict
    for line in verdict.signature_lines(report):  # r4 (SG-7): the v2.2 signature state, not the v2.1 file
        p.block(line, 10, AMBER if not line.startswith("[検証成功]") else INK)
    assurance = report.get("assurance")
    if assurance:
        p.block("保証の範囲（" + {"independent": "独立確認", "self": "自己確認のみ", "legacy": "自己確認のみ"}.get(
            assurance["kind"], "自己確認のみ") + "）", 10, TEAL, "Strong", 4)
        for line in assurance["covered"]:
            p.block("確認した: " + line, 9, INK, "Japanese", 2)
        for line in assurance["not_covered"]:
            p.block("確認していない: " + line, 9, AMBER, "Japanese", 2)
    axes=report.get("axes",{})
    p.block("　".join(f"{a}:{axes[a]['status']}" for a in axes),8,MUTED)
    if report["coverage"]:
        p.block(f"査読原文と照合した指摘　{len(report['coverage'])} 件")
    if report["revision_ids"]:
        p.block("変更前後の文章と照合した指摘　"+", ".join(report["revision_ids"]))
    for warning in report["warnings"]:
        if warning=="unsigned_decision":
            continue
        if warning=="reviewer_key_not_pinned":
            warning="確認者の公開鍵は案件の利用方針に事前登録されていません。"
        if warning=="separate_statistical_families":
            warning="検定結果が複数あります。比較の分割で多重性の補正が抜けていないか確認してください。"
        messages={"primary_source_review_required":"原典と引用内容の照合は未検証です。",
                  "additional_finding_values":"根拠欄に回答で使っていない数値があります。対象と単位を確認してください。",
                  "exploration_overlap_possible":"別の分割条件で探索した行と検証標本が重なる可能性があります。",
                  "shared_observations":"別の検定と同じ観測ファイルを使用しています。",
                  "single_comparison_family":"申告された比較は1件です。関連する比較の有無を確認してください。",
                  "family_and_design_self_reported":"比較の範囲と標本設計は自己申告です。",
                  "conversation_length_sensitive":"会話が長いほど語句が一致する機会が増えます。",
                  "substring_matching":"単語の一部にも一致する検索条件です。",
                  "missing_event_timestamp":"重複照合時に日時が不明な行があります。",
                  "timeout_rows_excluded":"時間内に検索が終わらなかった行を除外しました。",
                  "unequal_length_distribution":"群間で対象発話数の分布が異なるため、差の区間を保留しました。",
                  "interval_withheld":"一部またはすべての区間を保留しました。",
                  "nominal_coverage_unverified":"クラスタ区間は近似値です。実際の被覆率は未確認です。",
                  "replay_required":"原データとの照合が必要です。",
                  "multiple_study_runs":"同じ入力で複数の登録または確認を検出しました。",
                  "unmapped_requests":"回答箇所に対応付けていない要求候補があります。",
                  "shared_answer_span":"同じ回答箇所を複数の要求に対応付けています。",
                  "structural_reference_unverified":"節や表などの参照番号は原稿と照合してください。",
                  "shared_revision":"同じ修正が複数の指摘に対応しています。",
                  "challenge_no_candidates":"反証検索の候補は0件です。反証の有無は未判断です。",
                  "no_balanced_search_recorded":"直接指定された出典です。支持・反証の検索記録はありません。",
                  "imported_search_unverified":"取込記録を使用。検索の実行は未検証です。"}
        sid,_,code=warning.partition(":")
        if code in messages:
            warning=sid+"　"+messages[code]
        if warning.endswith(":retraction_unconfirmed"):
            warning=warning.split(":")[0]+"　保存資料だけでは撤回の有無を判断できません。"
        p.block(warning,10,AMBER)
    p.start("根拠と限界")
    for key,item in evidence["issues"].items():
        p.heading(key+"　"+DECISIONS[item["decision"]])
        p.block("原稿　"+item["manuscript"],9,MUTED)
        p.block(item["basis"])
        p.block("限界　"+item["limitations"],10,AMBER)
        rows=report["request_map"].get(key,[])
        if rows:
            mapped=sum(bool(row["answer_span"]) for row in rows)
            p.block(f"要求候補 {len(rows)} 件中、回答箇所の記録あり {mapped} 件",9,MUTED)
        if item["sources"]:
            p.block("出典　"+", ".join(item["sources"]),9,MUTED)
    for sid,src in evidence["sources"].items():
        p.heading(sid+"　出典照合")
        p.block(src["locator"],9,MUTED)
        p.block(src["finding"])
        p.block(src.get("url") or src.get("file",""),9,TEAL,"Helvetica")
        if src.get("sampling_limits"):
            p.block(src["sampling_limits"],10,AMBER)
        record=report["bibliography"].get(sid,{})
        if sid in report["local_results"]:
            p.block(replay_note(report["local_results"][sid]),9,MUTED)
        if record:
            for note in source_notes(record):
                p.block(note,9,MUTED)
    p.pdf.save()
