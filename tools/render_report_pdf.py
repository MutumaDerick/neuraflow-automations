"""Render a Neuraflow competitive-intelligence report (PDF) from a findings JSON.

This is a DETERMINISTIC tool: it does no research and calls no LLM. The agent
produces a findings JSON (see examples/findings.sample.json) and this script turns
it into a branded PDF. Theme is light editorial (warm paper, dark masthead band,
terracotta accent), configured in config/branding.toml.

Run:
    python tools/render_report_pdf.py --findings examples/findings.sample.json --out reports/sample.pdf
    python tools/render_report_pdf.py --findings .tmp/findings_2026-W23.json
"""

import argparse
import json
import sys
import tomllib
from datetime import date
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import Align, TableCellFillMode, XPos, YPos
from fpdf.fonts import FontFace

ROOT = Path(__file__).resolve().parent.parent

PRIORITY_ORDER = {"P1": 1, "P2": 2, "P3": 3}

# Characters fpdf2 core fonts (Latin-1) can't render -> safe equivalents.
# Note: "»" (0xBB) and "·" (0xB7) ARE valid Latin-1, so we keep them as glyphs.
_TRANSLATE = {
    "—": "-", "–": "-", "‑": "-", "−": "-",   # dashes
    "“": '"', "”": '"', "„": '"',                   # double quotes
    "‘": "'", "’": "'", "‚": "'",                   # single quotes
    "•": "-", "‣": "-", "▪": "-",                   # bullets
    "▸": ">", "▶": ">", "►": ">",                   # triangles
    "→": ">", "➔": ">", "➜": ">",                   # arrows
    "…": "...", "✓": "+", "✔": "+", "✗": "x",  # misc marks
    "★": "*", "✦": "*", "™": "(TM)", "®": "(R)",
    "©": "(C)", "€": "EUR",
    " ": " ", " ": " ", " ": " ",                   # spaces
    "​": "", "﻿": "",                                    # zero-width
}


def hexrgb(h: str) -> tuple[int, int, int]:
    """'#RRGGBB' -> (r, g, b)."""
    h = str(h).lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _s(text) -> str:
    """Make text safe for fpdf2 core fonts (Latin-1): map common Unicode punctuation
    to ASCII, then drop anything else still unsupported."""
    if text is None:
        return ""
    text = str(text)
    for bad, good in _TRANSLATE.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", "replace").decode("latin-1")


def week_tag(week: str) -> str:
    """'2026-W23' -> 'WK 23 · 2026'."""
    try:
        y, w = week.split("-W")
        return f"WK {int(w):02d} · {y}"
    except Exception:
        return _s(week or "")


class Report(FPDF):
    def __init__(self, branding: dict, meta: dict):
        super().__init__(orientation="P", unit="mm", format="A4")
        p = branding.get("palette", {})

        def col(key, default):
            return hexrgb(p.get(key, default))

        self.c_paper = col("paper", "#FBF9F6")
        self.c_ink = col("ink", "#1F1B17")
        self.c_header = col("header", "#1A1714")
        self.c_header_text = col("header_text", "#FBF9F6")
        self.c_header_dim = col("header_text_dim", "#B4ACA4")
        self.c_accent = col("accent", "#C75B39")
        self.c_muted = col("muted", "#7A736B")
        self.c_hairline = col("hairline", "#E3DCD3")
        self.c_th_bg = col("table_header_bg", "#1A1714")
        self.c_th_text = col("table_header_text", "#FBF9F6")
        self.c_row_alt = col("table_row_alt", "#F3ECE4")
        self.c_amber = col("amber", "#B8862F")

        self.brand_name = branding.get("name", "Neuraflow")
        self.tagline = branding.get("tagline", "")
        self.report_title = branding.get("report_title", "Competitive Intelligence")
        self.confidential_note = branding.get("confidential_note", "Confidential")
        self.mark_path = ROOT / branding.get("logo_mark", "assets/neuraflow_mark.svg")

        self.week_tag = week_tag(meta.get("week", ""))
        self.generated = meta.get("generated", date.today().isoformat())
        self.is_sample = bool(meta.get("sample"))

        self.set_title(f"{self.brand_name} - {self.report_title} {self.week_tag}")
        self.set_author(self.brand_name)
        self.set_margins(left=14, top=12, right=14)
        self.set_auto_page_break(True, margin=16)

    # ---- page furniture -------------------------------------------------
    def header(self):
        if self.page_no() == 1:
            self._masthead()
        else:
            self._slim_header()

    def _draw_mark(self, x, y, h):
        try:
            self.image(str(self.mark_path), x=x, y=y, h=h)
        except Exception:
            # Fallback: draw the node/flow mark with primitives so we never crash.
            self.set_draw_color(*self.c_accent)
            self.set_line_width(1.4)
            pts = [(x + 2, y + h - 2), (x + h * 0.5, y + h * 0.5), (x + h - 2, y + 2)]
            self.line(*pts[0], *pts[1])
            self.line(*pts[1], *pts[2])
            self.set_fill_color(*self.c_accent)
            for (cx, cy), r in zip(pts, (2.4, 1.8, 2.8)):
                self.ellipse(cx - r, cy - r, 2 * r, 2 * r, style="F")

    def _wordmark(self, x, y, pt):
        self.set_xy(x, y)
        self.set_font("Times", "B", pt)
        h = pt * 0.45
        self.set_text_color(*self.c_header_text)
        self.cell(self.get_string_width("Neura"), h, text="Neura",
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_text_color(*self.c_accent)
        self.cell(self.get_string_width("flow"), h, text="flow",
                  new_x=XPos.LEFT, new_y=YPos.TOP)

    def _masthead(self):
        band = 30
        self.set_fill_color(*self.c_header)
        self.rect(0, 0, self.w, band, "F")
        self._draw_mark(self.l_margin, 6, 18)
        wx = self.l_margin + 22
        self._wordmark(wx, 7, 27)
        # tagline under the wordmark
        self.set_xy(wx + 1, 19)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*self.c_header_dim)
        self.cell(118, 4, text=_s(self.tagline))
        # right: title + week tag (+ sample flag)
        rw = 74
        rx = self.w - self.r_margin - rw
        self.set_xy(rx, 7)
        self.set_font("Times", "I", 12.5)
        self.set_text_color(*self.c_header_text)
        self.cell(rw, 6, text=_s(self.report_title), align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.TOP)
        self.set_xy(rx, 14)
        self.set_font("Courier", "B", 10)
        self.set_text_color(*self.c_accent)
        self.cell(rw, 6, text=_s(self.week_tag), align="R")
        if self.is_sample:
            self.set_xy(rx, 20)
            self.set_font("Courier", "B", 8)
            self.set_text_color(*self.c_header_dim)
            self.cell(rw, 5, text="SAMPLE DATA", align="R")
        # terracotta rule under the band
        self.set_draw_color(*self.c_accent)
        self.set_line_width(1.2)
        self.line(0, band, self.w, band)
        self.set_y(band + 6)

    def _slim_header(self):
        band = 14
        self.set_fill_color(*self.c_header)
        self.rect(0, 0, self.w, band, "F")
        self._wordmark(self.l_margin, 3.5, 13)
        self.set_xy(self.w - self.r_margin - 90, 4)
        self.set_font("Courier", "", 8.5)
        self.set_text_color(*self.c_header_dim)
        self.cell(90, 5, text=_s(f"{self.report_title} · {self.week_tag}"), align="R")
        self.set_draw_color(*self.c_accent)
        self.set_line_width(0.8)
        self.line(0, band, self.w, band)
        self.set_y(band + 5)

    def footer(self):
        self.set_y(-12)
        self.set_draw_color(*self.c_hairline)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(1)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*self.c_muted)
        self.cell(self.epw / 2, 6,
                  text=_s(f"{self.confidential_note} · generated {self.generated}"),
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.cell(self.epw / 2, 6, text=f"Page {self.page_no()}", align="R")

    # ---- building blocks ------------------------------------------------
    def _ensure_space(self, h):
        if self.get_y() + h > self.h - self.b_margin:
            self.add_page()

    def section_title(self, text):
        self._ensure_space(16)
        self.ln(3)
        self.set_font("Times", "B", 14)
        self.set_text_color(*self.c_accent)
        self.cell(0, 7, text=_s(text.upper()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        y = self.get_y() + 0.4
        self.set_draw_color(*self.c_accent)
        self.set_line_width(0.6)
        self.line(self.l_margin, y, self.l_margin + 26, y)
        self.set_y(y + 3.2)

    def paragraph(self, text, size=9.5, color=None, style=""):
        self.set_font("Helvetica", style, size)
        self.set_text_color(*(color or self.c_ink))
        self.multi_cell(0, 4.8, text=_s(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def bullet(self, text):
        self._ensure_space(8)
        x, y = self.l_margin, self.get_y()
        self.set_fill_color(*self.c_accent)
        self.rect(x + 0.6, y + 1.5, 1.8, 1.8, "F")  # small terracotta square glyph
        self.set_xy(x + 5, y)
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*self.c_ink)
        self.multi_cell(self.epw - 5, 4.7, text=_s(text),
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def subheading(self, text):
        self._ensure_space(8)
        self.ln(1)
        self.set_font("Helvetica", "B", 10.5)
        self.set_text_color(*self.c_ink)
        self.cell(0, 5.5, text=_s(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(0.5)

    # ---- sections -------------------------------------------------------
    def render_summary(self, items):
        self.section_title("Executive Summary")
        if not items:
            self.paragraph("No summary provided.", color=self.c_muted, style="I")
        for it in items:
            self.bullet(it)

    def render_competitors(self, comps):
        self.section_title("Competitor Landscape")
        if not comps:
            self.paragraph("No competitors tracked this period.",
                           color=self.c_muted, style="I")
            return
        headings = FontFace(emphasis="BOLD", color=self.c_th_text, fill_color=self.c_th_bg)
        self.set_font("Helvetica", "", 8.3)
        self.set_text_color(*self.c_ink)
        self.set_draw_color(*self.c_hairline)
        with self.table(
            col_widths=(20, 11, 12, 35, 22),
            text_align=(Align.L, Align.C, Align.C, Align.L, Align.L),
            headings_style=headings,
            cell_fill_color=self.c_row_alt,
            cell_fill_mode=TableCellFillMode.ROWS,
            line_height=4.6,
            width=self.epw,
            first_row_as_headings=True,
        ) as table:
            hrow = table.row()
            for h in ("Competitor", "Channel", "Rate", "Positioning", "Recent move"):
                hrow.cell(h)
            for c in comps:
                pos = _s(c.get("positioning", ""))
                offers = c.get("offerings") or []
                if offers:
                    pos += "\nOffers: " + _s(", ".join(str(o) for o in offers))
                row = table.row()
                row.cell(_s(c.get("name", "")))
                row.cell(_s(c.get("channel", "")))
                row.cell(_s(str(c.get("rate", "n/a"))))
                row.cell(pos)
                row.cell(_s(c.get("recent_move", "")))

    def render_signals(self, signals):
        self.section_title("Market & Demand Signals")
        if not signals:
            self.paragraph("No market signals captured this period.",
                           color=self.c_muted, style="I")
        for s in signals:
            self._ensure_space(14)
            self.set_font("Helvetica", "B", 10)
            self.set_text_color(*self.c_ink)
            self.multi_cell(0, 4.8, text=_s("» " + s.get("signal", "")),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            if s.get("evidence"):
                self.set_font("Helvetica", "", 9)
                self.set_text_color(*self.c_muted)
                self.multi_cell(0, 4.4, text=_s(s["evidence"]),
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            if s.get("source"):
                self.set_font("Helvetica", "I", 8)
                self.set_text_color(*self.c_accent)
                self.multi_cell(0, 4, text=_s(s["source"]), link=s["source"],
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(2)

    def render_rate_benchmark(self, rb):
        self.section_title("Rate Benchmark")
        if not rb:
            self.paragraph("No rate benchmark this period.", color=self.c_muted, style="I")
            return
        lo, hi = rb.get("competitor_low"), rb.get("competitor_high")
        med, you = rb.get("competitor_median"), rb.get("your_rate")
        try:
            lo_f, hi_f = float(lo), float(hi)
            if hi_f <= lo_f:
                raise ValueError
            self._ensure_space(28)
            x0 = self.l_margin + 6
            w = self.epw - 12
            y = self.get_y() + 9
            span = hi_f - lo_f

            def px(v):
                v = max(lo_f, min(hi_f, float(v)))
                return x0 + (v - lo_f) / span * w

            # track
            self.set_draw_color(*self.c_hairline)
            self.set_line_width(1.4)
            self.line(x0, y, x0 + w, y)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(*self.c_muted)
            # low / high end ticks + labels
            self.set_draw_color(*self.c_muted)
            self.set_line_width(0.4)
            self.line(x0, y - 2, x0, y + 2)
            self.text(x0, y + 6, _s(f"${int(lo_f)}"))
            self.line(x0 + w, y - 2, x0 + w, y + 2)
            hl = _s(f"${int(hi_f)}")
            self.text(x0 + w - self.get_string_width(hl), y + 6, hl)
            # median
            if med is not None:
                pm = px(med)
                self.set_draw_color(*self.c_ink)
                self.set_line_width(0.5)
                self.line(pm, y - 3, pm, y + 3)
                ml = _s(f"median ${int(float(med))}")
                self.text(pm - self.get_string_width(ml) / 2, y + 6, ml)
            # your rate marker (terracotta)
            if you is not None:
                pyou = px(you)
                self.set_draw_color(*self.c_accent)
                self.set_line_width(2.2)
                self.line(pyou, y - 5, pyou, y + 1)
                self.set_font("Helvetica", "B", 8.5)
                self.set_text_color(*self.c_accent)
                yl = _s(f"You ${int(float(you))}")
                self.text(pyou - self.get_string_width(yl) / 2, y - 7, yl)
            self.set_y(y + 11)
        except (TypeError, ValueError):
            pass  # missing/invalid numbers -> just render the prose below
        if rb.get("note"):
            self.paragraph(rb["note"], color=self.c_ink)
        if rb.get("ladder_implication"):
            self.ln(0.5)
            self.set_font("Helvetica", "B", 9.5)
            self.set_text_color(*self.c_accent)
            self.multi_cell(0, 4.8, text=_s("» " + rb["ladder_implication"]),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def render_gaps(self, gaps):
        self.section_title("Positioning Gaps & Opportunities")
        if not gaps:
            self.paragraph("No gaps identified this period.", color=self.c_muted, style="I")
        for g in gaps:
            self.bullet(g)

    def _prio_color(self, p):
        return {"P1": self.c_accent, "P2": self.c_amber, "P3": self.c_muted}.get(
            p.upper(), self.c_muted
        )

    def render_actions(self, items):
        self.section_title("Action Items")
        if not items:
            self.paragraph("No action items this period.", color=self.c_muted, style="I")
            return
        items = sorted(items, key=lambda it: PRIORITY_ORDER.get(
            str(it.get("priority", "P3")).upper(), 9))
        for it in items:
            self._ensure_space(24)
            p = str(it.get("priority", "P3")).upper()
            col = self._prio_color(p)
            x, y = self.l_margin, self.get_y()
            # priority chip
            cw, ch = 9, 5
            self.set_fill_color(*col)
            self.rect(x, y, cw, ch, "F")
            self.set_xy(x, y + 0.2)
            self.set_font("Helvetica", "B", 7.5)
            self.set_text_color(255, 255, 255)
            self.cell(cw, ch - 0.4, text=p, align="C")
            # category
            self.set_xy(x + cw + 3, y - 0.3)
            self.set_font("Helvetica", "B", 10.5)
            self.set_text_color(*col)
            self.cell(self.epw - cw - 3, ch, text=_s(it.get("category", "")),
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(0.8)
            # insight
            self.set_font("Helvetica", "", 9.5)
            self.set_text_color(*self.c_ink)
            self.multi_cell(0, 4.6, text=_s(it.get("insight", "")),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            # action
            self.set_font("Helvetica", "B", 9.5)
            self.set_text_color(*self.c_ink)
            self.multi_cell(0, 4.6, text=_s("» " + it.get("action", "")),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            # tie-in
            if it.get("tie_in"):
                self.set_font("Helvetica", "I", 8.5)
                self.set_text_color(*self.c_muted)
                self.multi_cell(0, 4.2, text=_s("Brief: " + it["tie_in"]),
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(1.6)
            self.set_draw_color(*self.c_hairline)
            self.set_line_width(0.2)
            self.line(self.l_margin, self.get_y(), self.l_margin + self.epw, self.get_y())
            self.ln(2.4)

    def render_appendix(self, sources, caveats, n_competitors):
        self.section_title("Appendix")
        self.subheading("Sources")
        if sources:
            for i, s in enumerate(sources, 1):
                self.set_font("Helvetica", "", 8.6)
                self.set_text_color(*self.c_ink)
                self.multi_cell(0, 4.3, text=_s(f"{i}. {s.get('title', '')}"),
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                if s.get("url"):
                    self.set_x(self.l_margin + 4)
                    self.set_font("Helvetica", "I", 8)
                    self.set_text_color(*self.c_accent)
                    self.multi_cell(0, 4, text=_s(s["url"]), link=s["url"],
                                    new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        else:
            self.paragraph("No sources recorded.", color=self.c_muted, style="I")
        self.subheading("Methodology & Caveats")
        self.paragraph(
            f"Researched by the Neuraflow agent against the positioning brief; "
            f"{n_competitors} competitor(s) covered this period. "
            "Synthesis is the agent's; rendering is deterministic.",
            size=8.6, color=self.c_muted,
        )
        for c in caveats or []:
            self.bullet(c)


def load_toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def run(findings_path: Path, branding_path: Path, out_path: Path) -> Path:
    findings = json.loads(findings_path.read_text(encoding="utf-8"))
    branding = load_toml(branding_path)
    meta = findings.get("meta", {})

    pdf = Report(branding, meta)
    pdf.add_page()
    pdf.render_summary(findings.get("executive_summary", []))
    pdf.render_competitors(findings.get("competitors", []))
    pdf.render_signals(findings.get("market_signals", []))
    pdf.render_rate_benchmark(findings.get("rate_benchmark", {}))
    pdf.render_gaps(findings.get("positioning_gaps", []))
    pdf.render_actions(findings.get("action_items", []))
    pdf.render_appendix(
        findings.get("sources", []),
        findings.get("caveats", []),
        len(findings.get("competitors", [])),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return out_path


def default_out(findings: Path) -> Path:
    try:
        meta = json.loads(findings.read_text(encoding="utf-8")).get("meta", {})
        week = meta.get("week", date.today().isoformat())
    except Exception:
        week = date.today().isoformat()
    return ROOT / "reports" / f"neuraflow_competitive_report_{week}.pdf"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--findings", required=True, help="Path to the findings JSON.")
    parser.add_argument("--branding", default=str(ROOT / "config" / "branding.toml"),
                        help="Path to branding.toml.")
    parser.add_argument("--out", help="Output PDF path. Defaults to reports/<week>.pdf.")
    args = parser.parse_args()

    findings_path = Path(args.findings)
    if not findings_path.is_absolute():
        findings_path = ROOT / findings_path
    if not findings_path.exists():
        print(f"ERROR: findings file not found: {findings_path}", file=sys.stderr)
        return 1

    out_path = Path(args.out) if args.out else default_out(findings_path)
    if not out_path.is_absolute():
        out_path = ROOT / out_path

    try:
        result = run(findings_path, Path(args.branding), out_path)
    except Exception as exc:  # noqa: BLE001 — surface a clean error to the agent
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
