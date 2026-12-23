"""Turns an Insight Brief (the dict from ai/brief.py) into a PDF. Built from the same data as the page, so they always agree.

Uses the PDF standard fonts (Times for headings, Helvetica for text), so there are no font files to ship. Those fonts
only know Western European characters, so `_t()` swaps typographic marks for plain ones and drops anything else.
"""

import datetime as dt

from fpdf import FPDF
from fpdf.fonts import FontFace

INK, SOFT = (59, 36, 22), (107, 74, 53)
PEACH100, PEACH200, PEACH300 = (248, 237, 227), (241, 220, 203), (232, 205, 184)
CREAM = (250, 248, 245)
GOLD, GOLD_TEXT, CONTROL = (214, 158, 70), (122, 85, 19), (140, 100, 70)
DANGER, SUCCESS = (163, 38, 31), (31, 107, 58)

_SWAPS = {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "−": "-", "…": "...", "→": "to", "≥": ">=", "≤": "<=",
          " ": " ", " ": " ", "●": "-", "◆": "-", "▲": "", "▼": "", "★": "*", "✓": "yes"}


def _t(text) -> str:
    s = "" if text is None else str(text)
    for a, b in _SWAPS.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "ignore").decode("latin-1")


def _pct(x) -> str:
    return f"{round(x * 100)}%"


def _date(iso: str | None) -> str:
    try:
        return dt.datetime.fromisoformat((iso or "").rstrip("Z")).strftime("%d %b %Y")
    except ValueError:
        return ""


STATUS_WORDS = {"new": "Not reviewed yet", "tested": "Tested", "adopted": "Adopted", "rejected": "Rejected"}


class _Doc(FPDF):
    def __init__(self, label: str):
        super().__init__(format="A4", unit="mm")
        self.label = label
        self.set_margins(18, 16, 18)
        self.set_auto_page_break(True, margin=20)
        self.alias_nb_pages()

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*SOFT)
        half = self.epw / 2
        self.cell(half, 4, _t(f"{self.label}  |  Prototype built on fictional consumer data"), align="L")
        self.cell(half, 4, f"Page {self.page_no()} of {{nb}}", align="R")

    # ---- small building blocks
    def keep_together(self, mm):
        """Start a new page if the next block (about `mm` tall) would be split across two."""
        if self.will_page_break(mm):
            self.add_page()

    def text_block(self, text, size=9.5, style="", color=INK, h=4.6, indent=0.0, gap=1.2):
        if not text:
            return
        self.set_x(self.l_margin + indent)
        self.set_font("Helvetica", style, size)
        self.set_text_color(*color)
        self.multi_cell(self.epw - indent, h, _t(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(gap)

    def heading(self, number, title, sub=None):
        self.ln(5)
        if self.get_y() > 245:
            self.add_page()
        self.set_font("Times", "B", 16)
        self.set_text_color(*INK)
        self.cell(0, 8, _t(f"{number}. {title}"), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*CONTROL)
        self.set_line_width(0.3)
        self.line(self.l_margin, self.get_y(), self.l_margin + self.epw, self.get_y())
        self.ln(2)
        if sub:
            self.text_block(sub, size=8, style="I", color=SOFT, h=3.8, gap=2.5)

    def quote(self, q):
        """A real comment with a gold bar beside it and where it came from underneath."""
        x = self.l_margin + 4
        self.set_x(x)
        self.set_font("Helvetica", "I", 9.5)
        self.set_text_color(*INK)
        y = self.get_y()
        self.multi_cell(self.epw - 4, 4.4, _t(f"\"{q['text']}\""), new_x="LMARGIN", new_y="NEXT")
        cite = " | ".join(p for p in [f"Rated {q['rating']}/5" if q.get("rating") else "", q.get("who"), q.get("product"),
                                      f"{q.get('source', 'Comment')} {q['ref']}"] if p)
        self.set_x(x)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*SOFT)
        self.multi_cell(self.epw - 4, 3.6, _t(cite), new_x="LMARGIN", new_y="NEXT")
        self.set_fill_color(*GOLD)
        self.rect(self.l_margin, y, 1, self.get_y() - y, style="F")
        self.ln(1.8)


def render(brief: dict) -> bytes:
    meta = brief["meta"]
    pdf = _Doc(meta["label"])
    p = brief["product"]
    pdf.set_title(_t(f"Insight Brief: {p['name']}"))
    pdf.set_author("Glow Lab")
    pdf.set_subject("Consumer insight brief for formulation scientists")
    pdf.set_creator("Glow Lab prototype")
    pdf.add_page()

    # ---- title band
    pdf.set_fill_color(*PEACH200)
    pdf.rect(0, 0, 210, 44, style="F")
    pdf.set_xy(18, 12)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*GOLD_TEXT)
    pdf.cell(0, 4, "GLOW LAB  |  INSIGHT BRIEF  |  FOR FORMULATION SCIENTISTS", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(18)
    pdf.set_font("Times", "B", 27)
    pdf.set_text_color(*INK)
    pdf.cell(0, 13, _t(p["name"]), new_x="LMARGIN", new_y="NEXT")
    bits = [p["category"].capitalize()]
    if brief.get("enough_data"):
        bits += [f"{brief['reviews']} reviews", f"average {brief['avg_rating']:.1f} stars"]
        again = (brief.get("ratings") or {}).get("would_repurchase")
        if again is not None:
            bits.append(f"{_pct(again)} would buy again")
    bits.append(_date(brief.get("generated_at")))
    pdf.set_x(18)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*SOFT)
    pdf.cell(0, 5, _t("  |  ".join(b for b in bits if b)), new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(50)

    # ---- the label
    sample = meta["source"] == "sample"
    pdf.set_fill_color(*PEACH100)
    y = pdf.get_y()
    lines = [(meta["label"], "B", 10, INK)]
    for part in meta.get("parts", []):
        how = ("built by fixed rules, no AI" if part["source"] == "sample"
               else f"Gemini {part.get('model') or ''}, {'saved result' if part['source'] == 'cached' else 'fresh'}".replace("  ", " "))
        lines.append((f"{part['name']}: {how}", "", 8.5, SOFT))
    if meta.get("notice"):
        lines.append((meta["notice"], "I", 8, SOFT))
    height = 4 + sum(5 if s >= 10 else 4.2 for _, _, s, _ in lines)
    pdf.rect(pdf.l_margin, y, pdf.epw, height, style="F")
    pdf.set_fill_color(*(CONTROL if sample else GOLD))
    pdf.rect(pdf.l_margin, y, 1.4, height, style="F")
    pdf.set_y(y + 2)
    for text, style, size, color in lines:
        pdf.set_x(pdf.l_margin + 5)
        pdf.set_font("Helvetica", style, size)
        pdf.set_text_color(*color)
        pdf.multi_cell(pdf.epw - 8, 5 if size >= 10 else 4.2, _t(text), new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(y + height + 3)

    if not brief.get("enough_data"):
        pdf.text_block(brief.get("notice") or "Not enough data for a brief.", size=11)
        return bytes(pdf.output())

    if brief.get("summary"):
        pdf.text_block(brief["summary"], size=11, h=5.4, gap=2)

    # ---- 1. needs
    valued = brief.get("needs_kind") == "valued"
    pdf.heading(1, "What consumers value most" if valued else "Top consumer needs",
                ("No strongly negative themes were found, so these are the most common things consumers talk about. " if valued
                 else "What consumers say is missing or wrong. ") + "Counts and ratings come from the database; quotes are real comments.")
    if not brief["needs"]:
        pdf.text_block("No themes could be found in the comments for this product.")
    for i, n in enumerate(brief["needs"], 1):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(*INK)
        pdf.multi_cell(0, 5.4, _t(f"{i}. {n['name']}"), new_x="LMARGIN", new_y="NEXT")
        facts = [n["sentiment"].capitalize(), f"{n['mentions']} comments ({_pct(n['share'])} of those read)"]
        if n["avg_rating"] is not None:
            facts.append(f"average {n['avg_rating']:.1f} stars")
        if n.get("skew"):
            facts.append(f"most common with {n['skew']['skin_type']} skin ({_pct(n['skew']['share'])} vs {_pct(n['skew']['baseline'])} of comments)")
        pdf.text_block(" | ".join(facts), size=8.5, color=SOFT, h=4, gap=0.8)
        pdf.text_block(n["summary"], size=9.5, gap=1.4)
        for q in n["quotes"]:
            if pdf.will_page_break(24):
                pdf.add_page()
            pdf.quote(q)
        pdf.ln(1.5)
    if brief.get("working_well"):
        keep = "; ".join(f"{w['name']} ({_pct(w['share'])} of comments)" for w in brief["working_well"])
        pdf.text_block(f"Keep these working: {keep}.", size=9, style="I", color=SOFT)

    # ---- 2. evidence
    pdf.heading(2, "The evidence", "Computed from the review database. A star gap is the average rating with the word minus without it.")
    r = brief.get("ratings") or {}
    if r.get("by_skin_type"):
        pdf.keep_together(40)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(*INK)
        pdf.cell(0, 5, "Average stars by skin type", new_x="LMARGIN", new_y="NEXT")
        head = FontFace(emphasis="BOLD", color=INK, fill_color=PEACH200)
        pdf.set_font("Helvetica", "", 8.5)
        with pdf.table(col_widths=(40, 25, 30), text_align=("LEFT", "RIGHT", "RIGHT"), line_height=4.6, headings_style=head,
                       borders_layout="HORIZONTAL_LINES", width=95, align="LEFT", cell_fill_color=CREAM, cell_fill_mode="ALL") as t:
            row = t.row()
            for h in ("Skin type", "Reviews", "Average stars"):
                row.cell(h)
            for s in r["by_skin_type"]:
                row = t.row()
                row.cell(s["skin_type"].capitalize())
                row.cell(str(s["n"]))
                row.cell(f"{s['avg']:.2f}")
        pdf.ln(4)
    fair = brief.get("fairness")
    if fair and fair.get("bands"):
        pdf.keep_together(40)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(*INK)
        pdf.cell(0, 5, "Who is in the reviews (skin-tone bands)", new_x="LMARGIN", new_y="NEXT")
        head = FontFace(emphasis="BOLD", color=INK, fill_color=PEACH200)
        pdf.set_font("Helvetica", "", 8.5)
        with pdf.table(col_widths=(46, 22, 22, 30), text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT"), line_height=4.6, headings_style=head,
                       borders_layout="HORIZONTAL_LINES", width=120, align="LEFT", cell_fill_color=CREAM, cell_fill_mode="ALL") as t:
            row = t.row()
            for h in ("Skin-tone band", "Reviews", "Share", "Average stars"):
                row.cell(h)
            for b in fair["bands"]:
                row = t.row()
                row.cell(_t(b["label"]))
                row.cell(str(b["n"]))
                row.cell(_pct(b["share"]))
                row.cell("-" if b["avg"] is None else f"{b['avg']:.2f}")
        pdf.text_block(fair["note"], size=7.5, style="I", color=SOFT, h=3.6, gap=3)
    if brief["words"]:
        pdf.keep_together(60)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(*INK)
        pdf.cell(0, 5, "The words that move ratings", new_x="LMARGIN", new_y="NEXT")
        head = FontFace(emphasis="BOLD", color=INK, fill_color=PEACH200)
        pdf.set_font("Helvetica", "", 8.5)
        with pdf.table(col_widths=(24, 16, 18, 18, 16, 48), text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "LEFT"), line_height=4.6,
                       headings_style=head, borders_layout="HORIZONTAL_LINES", cell_fill_color=CREAM, cell_fill_mode="ALL") as t:
            row = t.row()
            for h in ("Word", "Used in", "Stars with", "Stars without", "Star gap", "Points to tweak"):
                row.cell(h)
            for w in brief["words"]:
                row = t.row()
                row.cell(_t(w["word"]))
                row.cell(_pct(w["prevalence"]))
                row.cell("-" if w["avg_with"] is None else f"{w['avg_with']:.1f}")
                row.cell("-" if w["avg_without"] is None else f"{w['avg_without']:.1f}")
                row.cell(f"{w['gap']:+.2f}")
                row.cell(_t(w["lever"]))
        pdf.ln(2)

    # ---- 3. tweaks
    pdf.heading(3, "Recommended formula tweaks", "Starting points for a bench trial, strongest evidence first. Associations in review data, not proof of cause.")
    if not brief["recommendations"]:
        pdf.text_block("The review words show no formula change with enough pull on star ratings.")
    for i, rec in enumerate(brief["recommendations"], 1):
        pdf.keep_together(70)
        b = pdf
        b.set_fill_color(*PEACH100)
        b.set_font("Helvetica", "B", 11)
        b.set_text_color(*INK)
        b.multi_cell(0, 5.4, _t(f"{i}. {rec['headline']}"), new_x="LMARGIN", new_y="NEXT", fill=True)
        b.text_block(f"Now: {rec['current_text']}   |   First trial: {rec['trial_text']}", size=9.5, style="B", color=SOFT, gap=1)
        c = rec["confidence"]
        y = b.get_y()
        b.set_font("Helvetica", "", 9)
        b.set_text_color(*INK)
        b.cell(62, 5, _t(f"Confidence {c['score']} out of 100 ({c['level']})"))
        b.set_fill_color(*PEACH300)
        b.rect(b.get_x(), y + 1.3, 40, 2.6, style="F")
        b.set_fill_color(*INK)
        b.rect(b.get_x(), y + 1.3, 40 * c["score"] / 100, 2.6, style="F")
        b.set_x(b.get_x() + 44)
        b.cell(0, 5, _t(f"Status: {STATUS_WORDS.get(rec.get('status', 'new'), 'Not reviewed yet')}"), new_x="LMARGIN", new_y="NEXT")
        b.ln(1)
        b.text_block(rec.get("rationale"), gap=0.8)
        if rec.get("tradeoff"):
            b.text_block(f"Trade-off: {rec['tradeoff']}", color=SOFT, gap=0.8)
        if rec.get("bench_test"):
            b.text_block(f"Test: {rec['bench_test']}", gap=0.8)
        for d in rec["drivers"]:
            b.text_block(f"Evidence: \"{d['term']}\" is used in {_pct(d['prevalence'])} of reviews. Reviews with it average {d['avg_with']:.1f} stars, "
                         f"without it {d['avg_without']:.1f} (gap {d['gap']:+.2f}).", size=8.5, color=SOFT, h=4, gap=0.5, indent=3)
        if rec["drivers"] and rec["drivers"][0]["quotes"]:
            b.ln(0.8)
            b.quote(rec["drivers"][0]["quotes"][0])
        if rec.get("note"):
            b.text_block(f"Team note: {rec['note']}", size=9, style="I", gap=0.5)
        pdf.ln(3)

    # ---- 4. risks
    pdf.heading(4, "The risks", "What could go wrong, and what this brief cannot see. Each line says where it comes from.")
    for k in brief["risks"]:
        pdf.keep_together(26)
        b = pdf
        b.set_font("Helvetica", "B", 9.5)
        b.set_text_color(*INK)
        b.multi_cell(0, 4.8, _t(k["title"]), new_x="LMARGIN", new_y="NEXT")
        b.text_block(k["text"], size=9, gap=0.3)
        b.text_block(f"Source: {k['source']}", size=7.5, style="I", color=SOFT, h=3.6, gap=2.2)

    pdf.ln(3)
    pdf.text_block(f"{meta['label']}. Confidence scores say how much evidence backs a suggestion; they are not the chance it will work. "
                   "Always confirm tweaks with a bench trial and a consumer panel.", size=8.5, style="I", color=SOFT, h=4)
    return bytes(pdf.output())
