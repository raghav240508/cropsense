"""Generate the KMIT SDC-1 Project Report (.docx & .pdf preview) for CropSense AI.

Follows the institutional KMIT Skill Development Course-1 (KR24) template while
enforcing uniform Times New Roman typography, consistent 1.0 in margins, proper
letter/line spacing, page borders, headers, footers with Page X of Y numbering
on every page, custom high-DPI UML/architecture diagrams, live UI screenshots,
and a 2-pass Word COM repagination sync for exact Table of Contents and List of
Figures page numbers.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import time
import win32com.client
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
META_PATH = ROOT / "ml" / "model" / "model_metadata.json"
ASSETS_DIR = pathlib.Path(
    r"C:\Users\pandi\.gemini\antigravity\brain\6e4a28d2-db1b-4e53-aa66-a5b64fca47fb\scratch\doc_assets"
)
TPL_MEDIA_DIR = pathlib.Path(
    r"C:\Users\pandi\.gemini\antigravity\brain\6e4a28d2-db1b-4e53-aa66-a5b64fca47fb\scratch\tpl_extract"
)
OUT_DOCX = ROOT / "docs" / "CropSense_Project_Report.docx"
OUT_PDF_PREVIEW = pathlib.Path(
    r"C:\Users\pandi\.gemini\antigravity\brain\6e4a28d2-db1b-4e53-aa66-a5b64fca47fb\scratch\CropSense_Project_Report.pdf"
)

PROJECT_TITLE = (
    "CropSense AI: Precision 22-Crop Recommendation System, "
    "Anomaly Guardrails & AI Agronomy Platform"
)
FONT_NAME = "Times New Roman"

C_BLACK = RGBColor(0x0F, 0x17, 0x2A)
C_MAROON = RGBColor(0x7F, 0x1D, 0x1D)
C_GREEN = RGBColor(0x14, 0x53, 0x2D)
C_NAVY = RGBColor(0x1E, 0x3A, 0x5F)
C_MUTED = RGBColor(0x47, 0x55, 0x69)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)


# ---------------------------------------------------------------------------
# OOXML Formatting Helpers
# ---------------------------------------------------------------------------

def set_run_font(run, name: str = FONT_NAME, size_pt: float = 12.0,
                 bold: bool = False, italic: bool = False, underline: bool = False,
                 color: RGBColor = C_BLACK, char_spacing_twips: int = 0) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.underline = underline
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if qn(theme_attr) in rfonts.attrib:
            del rfonts.attrib[qn(theme_attr)]
    # Reset or explicitly set letter spacing (fixes squished negative spacing in template)
    sp = rpr.find(qn("w:spacing"))
    if sp is None:
        sp = OxmlElement("w:spacing")
        rpr.append(sp)
    sp.set(qn("w:val"), str(char_spacing_twips))


def configure_document_styles(doc: Document) -> None:
    # Ensure docDefaults uses Times New Roman cleanly
    styles_el = doc.styles.element
    doc_def = styles_el.find(qn("w:docDefaults"))
    if doc_def is not None:
        rpr_def = doc_def.find(qn("w:rPrDefault"))
        if rpr_def is not None:
            rpr = rpr_def.find(qn("w:rPr"))
            if rpr is not None:
                rf = rpr.find(qn("w:rFonts"))
                if rf is not None:
                    rpr.remove(rf)
                rf_new = OxmlElement("w:rFonts")
                for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                    rf_new.set(qn(a), FONT_NAME)
                rpr.insert(0, rf_new)

    for style_name, sz, bold, col in [
        ("Normal", 12, False, C_BLACK),
        ("Heading 1", 14, True, C_NAVY),
        ("Heading 2", 12.5, True, C_GREEN),
        ("Heading 3", 12, True, C_BLACK),
        ("Header", 9.5, False, C_MUTED),
        ("Footer", 9.5, False, C_MUTED),
    ]:
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = FONT_NAME
            st.font.size = Pt(sz)
            st.font.bold = bold
            st.font.color.rgb = col
            rpr = st.element.get_or_add_rPr()
            rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts")
                rpr.append(rf)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(a), FONT_NAME)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if qn(a) in rf.attrib:
                    del rf.attrib[qn(a)]


def add_page_borders_and_layout(section) -> None:
    # A4 dimensions (8.27" x 11.69")
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(0.95)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.45)
    section.footer_distance = Inches(0.45)
    section.different_first_page_header_footer = False

    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sectPr.remove(existing)
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'  <w:top w:val="single" w:sz="6" w:space="24" w:color="1E293B"/>'
        f'  <w:left w:val="single" w:sz="6" w:space="24" w:color="1E293B"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="24" w:color="1E293B"/>'
        f'  <w:right w:val="single" w:sz="6" w:space="24" w:color="1E293B"/>'
        f'</w:pgBorders>'
    )
    sectPr.append(pgBorders)


def add_p_border(p, side: str = "bottom", color: str = "94A3B8", sz: str = "6") -> None:
    pPr = p._element.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    b = OxmlElement(f"w:{side}")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), sz)
    b.set(qn("w:space"), "4")
    b.set(qn("w:color"), color)
    pBdr.append(b)


def add_field(paragraph, field_name: str, size_pt: float = 9.5,
              bold: bool = True, color: RGBColor = C_NAVY) -> None:
    for kind, text in [("begin", None), ("instr", f" {field_name} "), ("separate", None), ("val", "1"), ("end", None)]:
        run = paragraph.add_run()
        set_run_font(run, size_pt=size_pt, bold=bold, color=color)
        if kind in ("begin", "separate", "end"):
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), kind)
            run._element.append(fld)
        elif kind == "instr":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = text
            run._element.append(instr)
        else:
            run.text = text


def configure_header_footer(section) -> None:
    printable_width = Inches(6.27)  # 8.27 - 1.0 - 1.0

    # --- HEADER (on ALL pages) ---
    hdr = section.header
    hdr.is_linked_to_previous = False
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.space_before = Pt(0)
    hp.paragraph_format.space_after = Pt(2)
    hp.paragraph_format.tab_stops.clear_all()
    hp.paragraph_format.tab_stops.add_tab_stop(printable_width, 2)  # RIGHT align
    r_hl = hp.add_run("KESHAV MEMORIAL INSTITUTE OF TECHNOLOGY (KMIT)")
    set_run_font(r_hl, size_pt=9.0, bold=True, color=C_NAVY, char_spacing_twips=6)
    r_ht = hp.add_run("\t")
    set_run_font(r_ht, size_pt=9.0)
    r_hr = hp.add_run("CropSense AI  |  SDC-1 Project Report")
    set_run_font(r_hr, size_pt=9.0, italic=True, color=C_MUTED, char_spacing_twips=2)
    add_p_border(hp, side="bottom", color="64748B", sz="6")

    # --- FOOTER (on ALL pages, with dynamic Page X of Y) ---
    ftr = section.footer
    ftr.is_linked_to_previous = False
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fp.paragraph_format.space_before = Pt(2)
    fp.paragraph_format.space_after = Pt(0)
    fp.paragraph_format.tab_stops.clear_all()
    fp.paragraph_format.tab_stops.add_tab_stop(printable_width, 2)  # RIGHT align
    add_p_border(fp, side="top", color="64748B", sz="6")
    r_fl = fp.add_run("Department of Computer Science and Engineering  |  A.Y. 2026-27\tPage ")
    set_run_font(r_fl, size_pt=9.0, italic=False, color=C_MUTED, char_spacing_twips=2)
    add_field(fp, "PAGE", size_pt=9.0, bold=True, color=C_NAVY)
    r_mid = fp.add_run(" of ")
    set_run_font(r_mid, size_pt=9.0, bold=False, color=C_MUTED)
    add_field(fp, "NUMPAGES", size_pt=9.0, bold=True, color=C_NAVY)


def add_body_p(doc: Document, text: str = "", bold_prefix: str = "",
               align=WD_ALIGN_PARAGRAPH.JUSTIFY, size_pt: float = 12.0,
               line_spacing: float = 1.5, space_before: float = 0,
               space_after: float = 6, color: RGBColor = C_BLACK,
               bold: bool = False, italic: bool = False,
               keep_with_next: bool = False, left_indent: float = 0.0,
               char_spacing: int = 0):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    pf.widow_control = True
    if left_indent:
        pf.left_indent = Inches(left_indent)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font(rb, size_pt=size_pt, bold=True, color=color, char_spacing_twips=char_spacing)
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=size_pt, bold=bold, italic=italic, color=color, char_spacing_twips=char_spacing)
    return p


def add_bullet(doc: Document, text: str, bold_prefix: str = "", size_pt: float = 12.0,
               left_indent: float = 0.35, space_after: float = 4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = 1.35
    pf.left_indent = Inches(left_indent)
    pf.first_line_indent = Inches(-0.18)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.widow_control = True
    rb_sym = p.add_run("•  ")
    set_run_font(rb_sym, size_pt=size_pt, bold=True, color=C_GREEN)
    if bold_prefix:
        rb = p.add_run(bold_prefix + " ")
        set_run_font(rb, size_pt=size_pt, bold=True, color=C_BLACK)
    rt = p.add_run(text)
    set_run_font(rt, size_pt=size_pt, color=C_BLACK)
    return p


_BM_SEQ = 0


def attach_bookmark(p, key: str) -> None:
    global _BM_SEQ
    _BM_SEQ += 1
    bm_id = str(_BM_SEQ)
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), bm_id)
    start.set(qn("w:name"), f"BM_{key}")
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), bm_id)
    p._element.insert(0, start)
    p._element.append(end)


def add_chapter_banner(doc: Document, chapter_label: str, title: str,
                       markers: list[tuple[str, str]], key: str) -> None:
    p_chap = add_body_p(
        doc, chapter_label.upper(),
        align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=16, bold=True,
        color=C_NAVY, space_before=4, space_after=6,
        line_spacing=1.15, keep_with_next=True, char_spacing=24
    )
    add_p_border(p_chap, side="bottom", color="14532D", sz="8")
    attach_bookmark(p_chap, key)
    add_body_p(
        doc, title.upper(),
        align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=14.5, bold=True,
        color=C_GREEN, space_before=4, space_after=12,
        line_spacing=1.15, keep_with_next=True, char_spacing=12
    )
    markers.append((key, chapter_label.upper()))


def add_section_heading(doc: Document, text: str, level: int = 2,
                        markers: list[tuple[str, str]] | None = None,
                        key: str | None = None) -> None:
    sz = 13.5 if level == 1 else (12.5 if level == 2 else 12.0)
    col = C_NAVY if level == 1 else (C_GREEN if level == 2 else C_BLACK)
    p = add_body_p(
        doc, text,
        align=WD_ALIGN_PARAGRAPH.LEFT, size_pt=sz, bold=True,
        color=col, space_before=10 if level <= 2 else 7,
        space_after=4, line_spacing=1.15, keep_with_next=True,
        char_spacing=4 if level <= 2 else 0
    )
    if markers is not None and key:
        attach_bookmark(p, key)
        markers.append((key, text))


def add_figure(doc: Document, img_path: pathlib.Path, caption: str,
               width_in: float = 6.1, markers: list[tuple[str, str]] | None = None,
               key: str | None = None) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))
    p_cap = add_body_p(
        doc, caption,
        align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=10.5, bold=True, italic=True,
        color=C_NAVY, space_before=0, space_after=10, line_spacing=1.15
    )
    if markers is not None and key:
        attach_bookmark(p_cap, key)
        markers.append((key, caption))


def style_table(tbl, col_widths: list[float], headers: list[str] | None = None,
                header_bg: str = "14532D", stripe_bg: str = "F8FAFC",
                center_cols: set[int] | None = None, size_pt: float = 10.5,
                cell_pad_v: int = 80, cell_pad_h: int = 120) -> None:
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    center_cols = center_cols or set()

    # Set clean thin borders on entire table
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="475569"/>'
        f'  <w:left w:val="single" w:sz="6" w:space="0" w:color="475569"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="475569"/>'
        f'  <w:right w:val="single" w:sz="6" w:space="0" w:color="475569"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'</w:tblBorders>'
    )
    old_b = tblPr.find(qn("w:tblBorders"))
    if old_b is not None:
        tblPr.remove(old_b)
    tblPr.append(borders)

    for r_idx, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0 and headers is not None and trPr.find(qn("w:tblHeader")) is None:
            trPr.append(OxmlElement("w:tblHeader"))

        is_hdr = (r_idx == 0 and headers is not None)
        bg_hex = header_bg if is_hdr else (stripe_bg if r_idx % 2 == 1 and headers else None)

        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()
            # Cell margins
            mar = parse_xml(
                f'<w:tcMar {nsdecls("w")}>'
                f'  <w:top w:w="{cell_pad_v}" w:type="dxa"/>'
                f'  <w:bottom w:w="{cell_pad_v}" w:type="dxa"/>'
                f'  <w:left w:w="{cell_pad_h}" w:type="dxa"/>'
                f'  <w:right w:w="{cell_pad_h}" w:type="dxa"/>'
                f'</w:tcMar>'
            )
            old_m = tcPr.find(qn("w:tcMar"))
            if old_m is not None:
                tcPr.remove(old_m)
            tcPr.append(mar)
            if bg_hex:
                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_hex}"/>')
                old_s = tcPr.find(qn("w:shd"))
                if old_s is not None:
                    tcPr.remove(old_s)
                tcPr.append(shd)

            for p in cell.paragraphs:
                p.alignment = (
                    WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or c_idx in center_cols)
                    else WD_ALIGN_PARAGRAPH.LEFT
                )
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.12
                for run in p.runs:
                    set_run_font(
                        run,
                        size_pt=size_pt if not is_hdr else size_pt + 0.4,
                        bold=is_hdr or run.bold,
                        color=C_WHITE if is_hdr else (run.font.color.rgb or C_BLACK),
                    )


def make_table(doc: Document, headers: list[str] | None, rows: list[list[str]],
               col_widths: list[float], center_cols: set[int] | None = None,
               bold_col0: bool = False, size_pt: float = 10.5,
               header_bg: str = "14532D",
               cell_pad_v: int = 80, cell_pad_h: int = 120):
    n_rows = len(rows) + (1 if headers else 0)
    tbl = doc.add_table(rows=n_rows, cols=len(col_widths))
    idx = 0
    if headers:
        for c_i, h in enumerate(headers):
            tbl.cell(0, c_i).paragraphs[0].add_run(h)
        idx = 1
    for r in rows:
        for c_i, val in enumerate(r):
            run = tbl.cell(idx, c_i).paragraphs[0].add_run(val)
            if bold_col0 and c_i == 0:
                run.bold = True
        idx += 1
    style_table(tbl, col_widths, headers=headers, center_cols=center_cols,
                size_pt=size_pt, header_bg=header_bg,
                cell_pad_v=cell_pad_v, cell_pad_h=cell_pad_h)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)
    sp.paragraph_format.line_spacing = 1.0
    return tbl


def add_subtle_watermark_strip(doc: Document) -> None:
    """Place a subtle, non-overlapping KMIT watermark crest cleanly above front-matter signatures."""
    wm = TPL_MEDIA_DIR / "image4.jpeg"
    if wm.exists():
        pw = doc.add_paragraph()
        pw.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pw.paragraph_format.space_before = Pt(6)
        pw.paragraph_format.space_after = Pt(6)
        pw.add_run().add_picture(str(wm), width=Inches(1.55))


# ---------------------------------------------------------------------------
# Build Full Document
# ---------------------------------------------------------------------------

def build_docx(page_map: dict[str, str], meta: dict) -> list[tuple[str, str]]:
    """Build docs/CropSense_Project_Report.docx and return [(key, unique_search_text)]."""
    global _BM_SEQ
    _BM_SEQ = 0
    doc = Document()
    configure_document_styles(doc)
    add_page_borders_and_layout(doc.sections[0])
    configure_header_footer(doc.sections[0])

    markers: list[tuple[str, str]] = []
    pg = lambda k, default="—": page_map.get(k, default)

    # =========================================================================
    # PAGE 1: COVER / TITLE PAGE
    # =========================================================================
    add_body_p(doc, "Skill Development Course-1 Project", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=16, bold=True, color=C_NAVY, space_before=14, space_after=4, line_spacing=1.2)
    add_body_p(doc, "Report", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=15, bold=True, color=C_NAVY, space_before=0, space_after=4, line_spacing=1.2)
    add_body_p(doc, "on", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=13, bold=True, italic=True, color=C_MUTED, space_before=0, space_after=8, line_spacing=1.2)
    add_body_p(doc, PROJECT_TITLE, align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=17.5, bold=True, color=C_GREEN, space_before=2, space_after=14,
               line_spacing=1.25, char_spacing=6)

    add_body_p(
        doc,
        "Submitted in partial fulfillment of the requirements for the award of B.Tech II Year I Semester course (KR24)",
        align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=11.5, italic=True, color=C_BLACK,
        space_before=2, space_after=16, line_spacing=1.25
    )

    # Clean team members table (centered, borderless)
    t_team = doc.add_table(rows=4, cols=2)
    t_team.alignment = WD_TABLE_ALIGNMENT.CENTER
    team_rows = [
        ("1.  Raghav", "[Roll Number]"),
        ("2.  [Student Name - 02]", "[Roll Number]"),
        ("3.  [Student Name - 03]", "[Roll Number]"),
        ("4.  [Student Name - 04]", "[Roll Number]"),
    ]
    for r_i, (nm, rn) in enumerate(team_rows):
        c0, c1 = t_team.cell(r_i, 0), t_team.cell(r_i, 1)
        c0.width, c1.width = Inches(2.9), Inches(1.8)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.space_after = Pt(4)
        set_run_font(p0.add_run(nm), size_pt=12, bold=True)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_after = Pt(4)
        set_run_font(p1.add_run(rn), size_pt=12, bold=True)

    add_body_p(doc, "Under the guidance of", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=12, bold=True, space_before=18, space_after=6, line_spacing=1.15)
    add_body_p(doc, "[Mentor Name]", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=12.5, bold=True, italic=True, color=C_NAVY, space_before=0, space_after=2, line_spacing=1.15)
    add_body_p(doc, "Assistant Professor", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=12, italic=True, space_before=0, space_after=2, line_spacing=1.15)
    add_body_p(doc, "Department of Computer Science and Engineering", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=12, bold=True, italic=True, space_before=0, space_after=16, line_spacing=1.15)

    logo_main = TPL_MEDIA_DIR / "image1.jpeg"
    if logo_main.exists():
        pl = doc.add_paragraph()
        pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pl.paragraph_format.space_before = Pt(4)
        pl.paragraph_format.space_after = Pt(12)
        pl.add_run().add_picture(str(logo_main), width=Inches(2.85))

    add_body_p(doc, "KESHAV MEMORIAL INSTITUTE OF TECHNOLOGY", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=14, bold=True, color=C_MAROON, space_before=4, space_after=2, line_spacing=1.15, char_spacing=8)
    add_body_p(doc, "(AN AUTONOMOUS INSTITUTION)", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=10.5, bold=True, color=C_MAROON, space_before=0, space_after=2, line_spacing=1.15)
    add_body_p(doc, "Accredited by NBA & NAAC, Approved by AICTE, Affiliated to JNTUH.", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=10.5, bold=True, space_before=0, space_after=2, line_spacing=1.15)
    add_body_p(doc, "Narayanaguda, Hyderabad, Telangana - 500029", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=11, bold=True, space_before=0, space_after=2, line_spacing=1.15)
    add_body_p(doc, "2026 - 27", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=12, bold=True, color=C_NAVY, space_before=2, space_after=0, line_spacing=1.15)

    doc.add_page_break()

    # =========================================================================
    # PAGE 2: CERTIFICATE
    # =========================================================================
    hdr_tbl = doc.add_table(rows=1, cols=3)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c_l, c_m, c_r = hdr_tbl.cell(0, 0), hdr_tbl.cell(0, 1), hdr_tbl.cell(0, 2)
    c_l.width, c_m.width, c_r.width = Inches(0.95), Inches(4.35), Inches(0.95)
    if (TPL_MEDIA_DIR / "image3.png").exists():
        pl_i = c_l.paragraphs[0]
        pl_i.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pl_i.add_run().add_picture(str(TPL_MEDIA_DIR / "image3.png"), width=Inches(0.82))
    pm = c_m.paragraphs[0]
    pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pm.paragraph_format.line_spacing = 1.15
    set_run_font(pm.add_run("KESHAV MEMORIAL INSTITUTE OF TECHNOLOGY\n"), size_pt=12, bold=True, color=C_MAROON)
    set_run_font(pm.add_run("(AN AUTONOMOUS INSTITUTION)\n"), size_pt=9.5, bold=True, color=C_BLACK)
    set_run_font(pm.add_run("Accredited by NBA & NAAC, Approved by AICTE, Affiliated to JNTUH\n"), size_pt=9.0, bold=True, color=C_BLACK)
    set_run_font(pm.add_run("Narayanaguda, Hyderabad, Telangana - 500029"), size_pt=9.5, bold=True, color=C_BLACK)
    if (TPL_MEDIA_DIR / "image2.png").exists():
        pr_i = c_r.paragraphs[0]
        pr_i.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pr_i.add_run().add_picture(str(TPL_MEDIA_DIR / "image2.png"), width=Inches(0.88))

    p_cert = add_body_p(doc, "CERTIFICATE", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                        color=C_NAVY, space_before=14, space_after=14, line_spacing=1.2, char_spacing=20)
    add_p_border(p_cert, side="bottom", color="1E3A5F", sz="8")
    attach_bookmark(p_cert, "CERTIFICATE")
    markers.append(("CERTIFICATE", "CERTIFICATE"))

    p_cert_body = doc.add_paragraph()
    p_cert_body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cert_body.paragraph_format.line_spacing = 1.5
    p_cert_body.paragraph_format.space_after = Pt(12)
    set_run_font(p_cert_body.add_run("This is to certify that this is a bonafide record of the project report titled "), size_pt=12)
    set_run_font(p_cert_body.add_run(f"\"{PROJECT_TITLE}\" "), size_pt=12, bold=True, color=C_GREEN)
    set_run_font(p_cert_body.add_run("which is being presented as the "), size_pt=12)
    set_run_font(p_cert_body.add_run("Skill Development Course-1 "), size_pt=12, bold=True)
    set_run_font(p_cert_body.add_run("report by:"), size_pt=12)

    t_c = doc.add_table(rows=4, cols=2)
    t_c.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, (nm, rn) in enumerate(team_rows):
        t_c.cell(r_i, 0).width = Inches(3.2)
        t_c.cell(r_i, 1).width = Inches(1.8)
        set_run_font(t_c.cell(r_i, 0).paragraphs[0].add_run(nm), size_pt=12, bold=True)
        p_rn = t_c.cell(r_i, 1).paragraphs[0]
        p_rn.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        set_run_font(p_rn.add_run(rn), size_pt=12, bold=True)

    add_body_p(
        doc,
        "In partial fulfillment for the B.Tech II Year I Semester Course SDC-1 (KR24) Academic Year 2026-27 in Keshav Memorial Institute of Technology, affiliated to Jawaharlal Nehru Technological University, Hyderabad.",
        space_before=14, space_after=14
    )
    add_subtle_watermark_strip(doc)

    t_sig = doc.add_table(rows=1, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sig.cell(0, 0).width, t_sig.cell(0, 1).width = Inches(3.1), Inches(3.1)
    p_sl = t_sig.cell(0, 0).paragraphs[0]
    p_sl.paragraph_format.line_spacing = 1.25
    set_run_font(p_sl.add_run("Mentor\n([Mentor Name])"), size_pt=12, bold=True)
    p_sr = t_sig.cell(0, 1).paragraphs[0]
    p_sr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sr.paragraph_format.line_spacing = 1.25
    set_run_font(p_sr.add_run("PS Program Coordinators\n(Mr. G Shailesh & Mr. Para Upendar)"), size_pt=12, bold=True)

    add_body_p(doc, "Submitted for Final Project Review held on: ____________________________",
               align=WD_ALIGN_PARAGRAPH.LEFT, bold=True, space_before=24, space_after=16, line_spacing=1.3)
    add_body_p(doc, "Verified By:\n(Signature of Reviewer)", align=WD_ALIGN_PARAGRAPH.LEFT,
               bold=True, space_before=6, space_after=10, line_spacing=1.3)

    doc.add_page_break()

    # =========================================================================
    # PAGE 3: VISION & MISSION OF KMIT
    # =========================================================================
    p_vm = add_body_p(doc, "VISION & MISSION OF KMIT", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                      color=C_NAVY, space_before=4, space_after=12, line_spacing=1.2, char_spacing=16)
    add_p_border(p_vm, side="bottom", color="1E3A5F", sz="6")
    attach_bookmark(p_vm, "VISION_MISSION")
    markers.append(("VISION_MISSION", "VISION & MISSION OF KMIT"))

    add_section_heading(doc, "Vision", level=1)
    add_bullet(doc, "To be the fountainhead in producing highly skilled, globally competent engineers.")
    add_bullet(doc, "Producing quality graduates trained in the latest software technologies and related tools, and striving to make India a world leader in software products and services.")

    add_section_heading(doc, "Mission", level=1)
    missions = [
        "To provide a learning environment that inculcates problem-solving skills, professional and ethical responsibilities, and lifelong learning through multi-modal platforms, preparing students to become successful professionals.",
        "To establish strong industry-institute interaction so graduates are industry-ready.",
        "To provide comprehensive exposure to students on the latest hardware and software tools.",
        "To promote research-based projects and activities in emerging areas of technology convergence.",
        "To encourage and enable students not merely to seek jobs from industry, but also to innovate and create new enterprises.",
        "To induce a spirit of nationalism that enables students to understand India's challenges and develop effective technological solutions.",
        "To support faculty in accelerating their learning curve so they deliver exemplary mentorship to students.",
    ]
    for m_txt in missions:
        add_bullet(doc, m_txt)
    add_subtle_watermark_strip(doc)

    doc.add_page_break()

    # =========================================================================
    # PAGE 4: PROGRAM OUTCOMES (POs)
    # =========================================================================
    p_po = add_body_p(doc, "PROGRAM OUTCOMES (POs)", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=14.5, bold=True,
                      color=C_NAVY, space_before=2, space_after=10, line_spacing=1.2, char_spacing=12)
    add_p_border(p_po, side="bottom", color="1E3A5F", sz="6")
    attach_bookmark(p_po, "POS")
    markers.append(("POS", "PROGRAM OUTCOMES (POs)"))

    po_rows = [
        ["PO1", "Engineering Knowledge: Apply the knowledge of mathematics, natural science, computing, and engineering fundamentals and an engineering specialization to the solution of complex engineering problems."],
        ["PO2", "Problem Analysis: Identify, formulate, research literature, and analyze complex engineering problems, reaching substantiated conclusions with consideration for the holistic nature of the problem."],
        ["PO3", "Design / Development of Solutions: Design creative solutions for complex engineering problems and design systems, components, or processes to meet identified needs with consideration for public health, safety, cultural, societal, and environmental sustainability."],
        ["PO4", "Conduct Investigations of Complex Problems: Conduct investigations using research-based knowledge and methods, including design of experiments, analysis and interpretation of data, and synthesis of information to provide valid conclusions."],
        ["PO5", "Engineering Tool Usage: Create, select, and apply appropriate techniques, resources, and modern engineering and IT tools — including prediction and modeling, while recognizing their limitations — to solve complex engineering problems."],
        ["PO6", "The Engineer and the World: Analyze and evaluate societal and environmental aspects while solving complex engineering problems, considering their impact on sustainability with reference to economy, health, safety, legal frameworks, culture, and the environment."],
        ["PO7", "Ethics: Apply ethical principles and commit to professional ethics, human values, diversity, and inclusion, while adhering to relevant national and international laws."],
        ["PO8", "Individual and Collaborative Team Work: Function effectively as an individual and as a member or leader in diverse and multi-disciplinary teams."],
        ["PO9", "Communication: Communicate effectively and inclusively within the engineering community and society at large — writing effective reports and design documentation, and delivering clear presentations across cultural and linguistic differences."],
        ["PO10", "Project Management and Finance: Apply engineering management principles and economic decision-making to one's own work and within multi-disciplinary team environments."],
        ["PO11", "Life-Long Learning: Recognize the need for, and cultivate the preparation and ability for, independent lifelong learning, adaptability to emerging technologies, and critical thinking."],
    ]
    make_table(doc, ["PO Code", "Program Outcome Description"], po_rows, [0.95, 5.32],
               center_cols={0}, bold_col0=True, size_pt=10.0)

    doc.add_page_break()

    # =========================================================================
    # PAGE 5: PROJECT OUTCOMES & PO MAPPING MATRIX
    # =========================================================================
    p_pr = add_body_p(doc, "PROJECT OUTCOMES", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=14.5, bold=True,
                      color=C_NAVY, space_before=4, space_after=10, line_spacing=1.2, char_spacing=12)
    add_p_border(p_pr, side="bottom", color="1E3A5F", sz="6")
    attach_bookmark(p_pr, "PROJECT_OUTCOMES")
    markers.append(("PROJECT_OUTCOMES", "PROJECT OUTCOMES"))

    add_body_p(doc, "Upon successful design, implementation, and deployment of CropSense AI, the following project outcomes were achieved:", space_after=8)
    add_bullet(doc, "Formulate, benchmark, and deploy an ensemble crop classifier across 22 agricultural classes with 99.55% holdout test accuracy, real-time bounds verification, and IsolationForest + Z-distance out-of-distribution (OOD) safety flagging.", bold_prefix="P1 (ML & Safety Engineering):")
    add_bullet(doc, "Architect a responsive full-stack web platform using FastAPI, Pydantic schema validation, salted PBKDF2-SHA256 authentication, single-admin RBAC, and dual persistence across MySQL 8.0 and Vercel serverless SQLite.", bold_prefix="P2 (Full-Stack & Database Engineering):")
    add_bullet(doc, "Integrate local Ollama GPU inference (qwen3:4b) alongside deterministic cloud fallback plans, interactive Three.js 3D agricultural scenes, and trilingual English/Telugu/Hindi support for accessible farmer adoption.", bold_prefix="P3 (Generative AI & Inclusive UX):")
    add_bullet(doc, "Validate end-to-end reliability via automated Pytest API verification (13/13 tests), JavaScript syntax checks across 13 frontend modules/scripts, headless Chrome CDP verification, and live GitHub-linked Vercel cloud deployment.", bold_prefix="P4 (Verification & Cloud Deployment):")

    add_body_p(doc, "MAPPING PROJECT OUTCOMES WITH PROGRAM OUTCOMES", align=WD_ALIGN_PARAGRAPH.CENTER,
               size_pt=13, bold=True, color=C_NAVY, space_before=16, space_after=10, char_spacing=10)

    map_hdr = ["PO", "PO1", "PO2", "PO3", "PO4", "PO5", "PO6", "PO7", "PO8", "PO9", "PO10", "PO11"]
    map_rows = [
        ["P1", "H", "H", "H", "H", "H", "M", "M", "M", "M", "L", "H"],
        ["P2", "H", "H", "H", "M", "H", "M", "H", "H", "M", "M", "H"],
        ["P3", "M", "H", "H", "M", "H", "H", "M", "M", "H", "L", "H"],
        ["P4", "M", "M", "H", "H", "H", "M", "M", "H", "H", "H", "H"],
    ]
    w_map = [0.50] + [0.524] * 11
    make_table(doc, map_hdr, map_rows, w_map, center_cols=set(range(12)),
               bold_col0=True, size_pt=9.6, cell_pad_v=75, cell_pad_h=45)
    add_body_p(doc, "Correlation Levels:    L – Low        M – Medium        H – High",
               align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=11, bold=True, color=C_NAVY, space_before=4, space_after=8)

    doc.add_page_break()

    # =========================================================================
    # PAGE 6: DECLARATION
    # =========================================================================
    p_dec = add_body_p(doc, "DECLARATION", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                       color=C_NAVY, space_before=8, space_after=16, line_spacing=1.2, char_spacing=18)
    add_p_border(p_dec, side="bottom", color="1E3A5F", sz="8")
    attach_bookmark(p_dec, "DECLARATION")
    markers.append(("DECLARATION", "DECLARATION"))

    add_body_p(
        doc,
        f"We hereby declare that the results embodied in the project report entitled \"{PROJECT_TITLE}\" have been carried out by us together during the Academic Year 2026-27 in partial fulfillment of the B.Tech II Year I Semester (KR24) course \"Skill Development Course-1\" at Keshav Memorial Institute of Technology, Hyderabad. We affirm that this work is original and has not been submitted to any other course, college, or university.",
        space_before=6, space_after=24
    )
    add_subtle_watermark_strip(doc)

    t_d = doc.add_table(rows=4, cols=2)
    t_d.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, (nm, rn) in enumerate(team_rows):
        t_d.cell(r_i, 0).width, t_d.cell(r_i, 1).width = Inches(3.2), Inches(1.8)
        set_run_font(t_d.cell(r_i, 0).paragraphs[0].add_run(nm), size_pt=12, bold=True)
        prn = t_d.cell(r_i, 1).paragraphs[0]
        prn.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        set_run_font(prn.add_run(rn), size_pt=12, bold=True)

    doc.add_page_break()

    # =========================================================================
    # PAGE 7: ACKNOWLEDGEMENT
    # =========================================================================
    p_ack = add_body_p(doc, "ACKNOWLEDGEMENT", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                       color=C_NAVY, space_before=6, space_after=14, line_spacing=1.2, char_spacing=18)
    add_p_border(p_ack, side="bottom", color="1E3A5F", sz="8")
    attach_bookmark(p_ack, "ACKNOWLEDGEMENT")
    markers.append(("ACKNOWLEDGEMENT", "ACKNOWLEDGEMENT"))

    ack_paras = [
        ("We take this opportunity to thank all the people who have rendered their full support to our project work. We render our sincere thanks to ", "Dr. B L Malleswari, Principal", ", who encouraged us throughout the project."),
        ("We are grateful to ", "Mr. Neil Gogte, Founder & Director", ", and ", "Mr. S. Nitin, Director", ", for facilitating all the laboratories and amenities required for carrying out this project."),
        ("We express our sincere gratitude to ", "Ms. Deepa Ganu, Academic Director", ", for fostering an inspiring academic environment at the institution."),
        ("We are thankful to our PS Program Coordinators ", "Mr. G Shailesh & Mr. Para Upendar", " of the Skill Development Course-1 Project for structured guidance and timely milestone reviews."),
        ("We are deeply grateful to our Project Mentor ", "[Mentor Name]", ", for valuable technical feedback, patience, and constant encouragement throughout every development phase."),
        ("Special thanks to our Department Heads — ", "CSE HoD Ms. Rupa Devi T & CSM HoD Dr. TVG Sridevi", " — for motivating students to learn, build, and deliver production-grade projects."),
    ]
    for tup in ack_paras:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.45
        p.paragraph_format.space_after = Pt(8)
        for seg_idx, seg in enumerate(tup):
            is_b = (seg_idx % 2 == 1)
            set_run_font(p.add_run(seg), size_pt=12, bold=is_b)

    add_body_p(doc, "We would also like to thank the entire KMIT faculty who helped us directly and indirectly in completing this project, as well as our friends and family for their constant encouragement.", space_after=14)
    add_subtle_watermark_strip(doc)

    t_ak = doc.add_table(rows=4, cols=2)
    t_ak.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, (nm, rn) in enumerate(team_rows):
        t_ak.cell(r_i, 0).width, t_ak.cell(r_i, 1).width = Inches(3.2), Inches(1.8)
        set_run_font(t_ak.cell(r_i, 0).paragraphs[0].add_run(nm), size_pt=12, bold=True)
        prn = t_ak.cell(r_i, 1).paragraphs[0]
        prn.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        set_run_font(prn.add_run(rn), size_pt=12, bold=True)

    doc.add_page_break()

    # =========================================================================
    # PAGE 8: ABSTRACT
    # =========================================================================
    p_abs = add_body_p(doc, "ABSTRACT", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                       color=C_NAVY, space_before=6, space_after=14, line_spacing=1.2, char_spacing=18)
    add_p_border(p_abs, side="bottom", color="1E3A5F", sz="8")
    attach_bookmark(p_abs, "ABSTRACT")
    markers.append(("ABSTRACT", "ABSTRACT"))

    add_body_p(
        doc,
        "Selecting the optimal crop for a parcel of agricultural land is fundamentally a multi-dimensional optimization problem governed by soil macronutrients (Nitrogen, Phosphorus, Potassium), soil acidity (pH), ambient temperature, relative humidity, and seasonal rainfall. Traditional farming advisory services rely on periodic manual soil-testing cycles that are inaccessible or delayed for smallholders, whereas standard machine learning classifiers deployed without validation safeguards produce overconfident predictions even when presented with physically impossible or out-of-distribution sensor readings.",
        space_after=10
    )
    add_body_p(
        doc,
        "In this project, we design and deploy CropSense AI, a full-stack precision crop recommendation and AI agronomy web platform trained across 2,200 soil-climate samples spanning 22 agricultural crop classes. Using five-fold Stratified GridSearchCV benchmarking across six classification families — Random Forest, Support Vector Machine (RBF Kernel), Gradient Boosting, Decision Tree, K-Nearest Neighbors (k=5), and Logistic Regression — the tuned Random Forest ensemble achieves 99.55% holdout test accuracy (440 test samples) and 99.60% cross-validation accuracy, running inference in under 5 ms via a zero-pandas NumPy decision-tree runner. To guard against spurious inputs, a dual-stage safety layer validates univariate parameter bounds and flags anomalous combinations using an IsolationForest model paired with standardized nearest-crop centroid distance (Z-distance threshold 1.2049).",
        space_after=10
    )
    add_body_p(
        doc,
        "Built on FastAPI and Pydantic with salted PBKDF2-HMAC-SHA256 authentication and single-admin Role-Based Access Control (RBAC), the application persists predictions, customizable 22-crop agronomic profiles, and consultations across local MySQL 8.0.46 (7 InnoDB tables) while seamlessly switching to an auto-seeded SQLite fallback inside serverless cloud containers on Vercel (https://cropsense-theta.vercel.app). On the client side, interactive Three.js 3D agricultural scenes pair with an all-22-crop quick-load reference table, English/Telugu/Hindi trilingual UI translation, and a dual-engine AI Agronomy Concierge powered by local Ollama (qwen3:4b) with a deterministic rule-based cloud fallback.",
        space_after=10
    )
    add_body_p(
        doc,
        "Keywords: Precision Agriculture, Random Forest Classifier, Out-of-Distribution Detection, IsolationForest, FastAPI, MySQL 8.0, Vercel Serverless, Ollama LLM, Three.js, Multilingual UI.",
        bold_prefix="", italic=True, color=C_NAVY, space_before=6
    )

    doc.add_page_break()

    # =========================================================================
    # PAGE 9: LIST OF FIGURES
    # =========================================================================
    p_lof = add_body_p(doc, "LIST OF FIGURES", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                       color=C_NAVY, space_before=4, space_after=12, line_spacing=1.2, char_spacing=16)
    add_p_border(p_lof, side="bottom", color="1E3A5F", sz="6")
    attach_bookmark(p_lof, "LOF")
    markers.append(("LOF", "LIST OF FIGURES"))

    lof_entries = [
        ("1.", "Figure 1.1: CropSense AI End-to-End 4-Tier System Architecture", pg("FIG_1_1")),
        ("2.", "Figure 4.1: UML Use Case Diagram — Actors and Functional Scope", pg("FIG_4_1")),
        ("3.", "Figure 4.2: UML Sequence Diagram — Auth, Predict & AI Sync Flow", pg("FIG_4_2")),
        ("4.", "Figure 4.3: UML State Chart Diagram — Prediction & Guardrail States", pg("FIG_4_3")),
        ("5.", "Figure 4.4: UML Deployment Diagram — Local Workstation vs Vercel Cloud", pg("FIG_4_4")),
        ("6.", "Figure 5.1: 6-Classifier Holdout Accuracy & Feature Importance Weights", pg("FIG_5_1")),
        ("7.", "Figure 5.2: Interactive 3D Hero Landing Portal (Home View)", pg("FIG_5_2")),
        ("8.", "Figure 5.3: Authenticated Farmer & Admin Portal (/login)", pg("FIG_5_3")),
        ("9.", "Figure 5.4: Soil Parameter Studio & Best-3 Crop Prediction Radar", pg("FIG_5_4")),
        ("10.", "Figure 5.5: Interactive All 22 Crops Reference & Quick-Load Table", pg("FIG_5_5")),
        ("11.", "Figure 5.6: AI Crop Search Blueprint & Ollama Concierge Workspace", pg("FIG_5_6")),
        ("12.", "Figure 5.7: Per-User Isolated Farmer Workspace Dashboard", pg("FIG_5_7")),
        ("13.", "Figure 5.8: Single-Admin Operations Hub & Field Team Advisory Console", pg("FIG_5_8")),
        ("14.", "Figure 6.1: Model Perturbation Stability & Per-Feature Sensitivity", pg("FIG_6_1")),
    ]
    make_table(doc, ["S. No.", "Figure Number & Caption", "Page No."], lof_entries,
               [0.75, 4.62, 0.90], center_cols={0, 2}, bold_col0=True, size_pt=10.5)

    doc.add_page_break()

    # =========================================================================
    # PAGE 10: CONTENTS
    # =========================================================================
    p_toc = add_body_p(doc, "CONTENTS", align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=15, bold=True,
                       color=C_NAVY, space_before=4, space_after=12, line_spacing=1.2, char_spacing=18)
    add_p_border(p_toc, side="bottom", color="1E3A5F", sz="8")
    attach_bookmark(p_toc, "CONTENTS")
    markers.append(("CONTENTS", "CONTENTS"))

    toc_rows = [
        ["Title Page & Certificate", f"{pg('CERTIFICATE', '2')} (Cover: 1)"],
        ["Vision & Mission / Program Outcomes / Project Outcomes", f"{pg('VISION_MISSION')}–{pg('PROJECT_OUTCOMES')}"],
        ["Declaration / Acknowledgement / Abstract", f"{pg('DECLARATION')}–{pg('ABSTRACT')}"],
        ["List of Figures & Table of Contents", f"{pg('LOF')}–{pg('CONTENTS')}"],
        ["CHAPTER - 1 : INTRODUCTION", pg("CH1")],
        ["    1.1 Purpose of the Project", pg("S1_1")],
        ["    1.2 Problem with Existing Systems", pg("S1_2")],
        ["    1.3 Proposed System", pg("S1_3")],
        ["    1.4 Scope of the Project", pg("S1_4")],
        ["    1.5 System Architecture Diagram", pg("S1_5")],
        ["CHAPTER - 2 : LITERATURE SURVEY", pg("CH2")],
        ["    2.1 Evolution of Smart Crop Advisory Systems & Classifier Analysis", pg("S2_1")],
        ["    2.2 Literature Gap Analysis & Research Motivation", pg("S2_2")],
        ["CHAPTER - 3 : SOFTWARE REQUIREMENTS SPECIFICATION (SRS)", pg("CH3")],
        ["    3.1 Introduction to SRS & 3.2 Role of SRS", pg("S3_1")],
        ["    3.3 Requirements Specification Summary", pg("S3_3")],
        ["    3.4 Functional Requirements", pg("S3_4")],
        ["    3.5 Non-Functional & 3.6 Performance Requirements", pg("S3_5")],
        ["    3.7 Software & 3.8 Hardware Requirements", pg("S3_7")],
        ["CHAPTER - 4 : SYSTEM DESIGN", pg("CH4")],
        ["    4.1 Introduction to UML & 4.2 UML Diagrams (Use Case, Sequence, State, Deploy)", pg("S4_1")],
        ["    4.3 Database Schema Design (7 Normalized Tables)", pg("S4_3")],
        ["    4.4 Technologies Used", pg("S4_4")],
        ["CHAPTER - 5 : IMPLEMENTATION", pg("CH5")],
        ["    5.1 ML Training Pipeline & Dual Database Connectivity", pg("S5_1")],
        ["    5.2 Core Inference, OOD Guardrails & Ollama AI Service", pg("S5_2")],
        ["    5.3 Frontend Multi-Page Architecture & i18n Synchronization", pg("S5_3")],
        ["    5.4 Model Analytical Plots & Live UI Screenshots", pg("S5_4")],
        ["CHAPTER - 6 : SOFTWARE TESTING", pg("CH6")],
        ["    6.1 Testing Objectives, Strategies & System Robustness Evaluation", pg("S6_1")],
        ["    6.2 Detailed Test Cases Verification Matrix (TC-01 to TC-16)", pg("S6_2")],
        ["CONCLUSION", pg("CONCLUSION")],
        ["FUTURE ENHANCEMENTS", pg("FUTURE")],
        ["REFERENCES & BIBLIOGRAPHY", f"{pg('REFS')}–{pg('BIB')}"],
    ]
    tbl_toc = doc.add_table(rows=len(toc_rows) + 1, cols=2)
    tbl_toc.cell(0, 0).paragraphs[0].add_run("DESCRIPTION")
    tbl_toc.cell(0, 1).paragraphs[0].add_run("PAGE")
    for idx, (desc, pno) in enumerate(toc_rows, 1):
        r0 = tbl_toc.cell(idx, 0).paragraphs[0].add_run(desc)
        r1 = tbl_toc.cell(idx, 1).paragraphs[0].add_run(str(pno))
        if desc.startswith("CHAPTER") or desc in ("CONCLUSION", "FUTURE ENHANCEMENTS", "REFERENCES & BIBLIOGRAPHY"):
            r0.bold = True
            r1.bold = True
            r0.font.color.rgb = C_NAVY
    style_table(tbl_toc, [5.32, 0.95], headers=["DESCRIPTION", "PAGE"],
                center_cols={1}, size_pt=9.2, cell_pad_v=36, cell_pad_h=100)

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 1", "INTRODUCTION", markers, "CH1")

    add_section_heading(doc, "1.1 Purpose of the Project", level=2, markers=markers, key="S1_1")
    add_body_p(
        doc,
        "The primary purpose of CropSense AI is to bridge the gap between soil laboratory analytics and everyday agronomic decision-making for farmers and field officers. Instead of relying solely on ancestral guesswork or uncalibrated heuristics, users enter seven measurable field attributes — Nitrogen (N), Phosphorus (P), Potassium (K), soil pH, temperature, relative humidity, and seasonal rainfall — or load validated benchmark profiles across 22 major crops to obtain ranked recommendations backed by calibrated probability scores and confidence safety checks."
    )
    add_body_p(
        doc,
        "Beyond raw classification, CropSense AI delivers an actionable cultivation workflow: once the highest-ranking crop is identified, the parameter vector automatically synchronizes to an AI Agronomy Workspace capable of generating phased cultivation stages, AgTech return-on-investment strategies, precision input kits, and conversational Q&A in English, Telugu, and Hindi."
    )

    add_section_heading(doc, "1.2 Problem with Existing Systems", level=2, markers=markers, key="S1_2")
    add_bullet(doc, "Single-Label Blindness: Most student or prototype crop predictors return only the single argmax class without runner-up alternatives or class confidence margins.", bold_prefix="No Ranked Flexibility:")
    add_bullet(doc, "Missing Out-of-Distribution (OOD) Guardrails: Standard classifiers force every query into one of 22 crop buckets even if inputs fall far outside biological limits (e.g., pH 0.5 or impossible climate combinations).", bold_prefix="Unsafe Extrapolation:")
    add_bullet(doc, "Lack of Regional Language & Local LLM Support: Existing dashboards rely on static English tables, offer zero persistent farmer/admin role separation, and fail in serverless cloud deployments when local GPU LLM runtimes like Ollama are unreachable.", bold_prefix="Cloud & Language Barriers:")

    add_section_heading(doc, "1.3 Proposed System", level=2, markers=markers, key="S1_3")
    add_body_p(
        doc,
        "CropSense AI resolves these limitations through an integrated 4-tier architecture featuring a tuned RandomForestClassifier (100 decision trees, max_depth=10, 99.55% test accuracy), real-time univariate range checks combined with an IsolationForest + nearest-crop Z-distance anomaly detector, PBKDF2-SHA256 authenticated sessions separating Farmer and Single-Admin workflows, and automatic runtime switching between local MySQL 8.0 + Ollama (qwen3:4b) and Vercel serverless SQLite + rule-based AI advisory."
    )

    add_section_heading(doc, "1.4 Scope of the Project", level=2, markers=markers, key="S1_4")
    add_bullet(doc, "Covers 22 balanced crop categories: rice, maize, chickpea, kidneybeans, pigeonpeas, mothbeans, mungbean, blackgram, lentil, pomegranate, banana, mango, grapes, watermelon, muskmelon, apple, orange, papaya, coconut, cotton, jute, and coffee.")
    add_bullet(doc, "Supports 9 browser routes with interactive 3D Three.js visualizations, per-user history isolation on Farmer Dashboards, live 22-crop editing and team/advisory broadcasting from the Admin Suite, and global HTTPS access via Vercel.")

    add_section_heading(doc, "1.5 System Architecture Diagram", level=2, markers=markers, key="S1_5")
    add_body_p(
        doc,
        "Figure 1.1 illustrates the complete 4-tier architecture connecting the responsive Three.js frontend, FastAPI security and validation layer, dual ML/AI inference engines, and automatic MySQL 8.0 / Vercel SQLite persistence."
    )
    add_figure(
        doc, ASSETS_DIR / "diag_01_architecture.png",
        "Figure 1.1: CropSense AI End-to-End 4-Tier System Architecture",
        width_in=6.15, markers=markers, key="FIG_1_1"
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 2: LITERATURE SURVEY
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 2", "LITERATURE SURVEY", markers, "CH2")

    add_section_heading(doc, "2.1 Evolution of Smart Crop Advisory Systems & Classifier Analysis", level=2, markers=markers, key="S2_1")
    add_body_p(
        doc,
        "Research in precision agriculture has evolved from rule-based agronomic lookup tables toward supervised machine learning models operating on standardized soil and agro-climatic features (N, P, K, temperature, humidity, pH, rainfall). Single Decision Trees provide transparent hierarchical splits but suffer from variance along overlapping crop boundaries (such as mungbean vs. mothbeans in semi-arid climates). Distance-based methods such as K-Nearest Neighbors (k=5) capture local clusters effectively when features are standardized via StandardScaler, yet remain sensitive to noise along sparse boundary regions."
    )
    add_body_p(
        doc,
        "Support Vector Machines with Radial Basis Function (RBF) kernels and Gradient Boosting ensembles improve non-linear margin separation, achieving 98.86% holdout accuracy on the 22-crop dataset. However, bagged ensembles of decision trees — specifically tuned Random Forest classifiers using GridSearchCV across tree counts and depth constraints — reduce variance across skewed macronutrient distributions while furnishing interpretable Gini feature importance weights and calibrated class probability vectors required for Best-3 crop ranking."
    )
    add_body_p(
        doc,
        "Crucially, recent production ML literature emphasizes epistemic uncertainty and anomaly detection: deploying an ensemble classifier without an auxiliary Out-of-Distribution (OOD) detector leaves users vulnerable to silent extrapolation errors. Combining IsolationForest density scoring with Mahalanobis/Euclidean Z-distance against class-conditional training centroids gives immediate transparency when soil test kits malfunction or extreme climate inputs occur. Simultaneously, lightweight quantized open-weights models such as Ollama (qwen3:4b) allow grounded local agronomy plan generation without transmitting farm telemetry to external third-party clouds, while deterministic fallback engines preserve availability in stateless cloud environments."
    )

    lit_rows = [
        ["Logistic Regression (Scaled)", "97.27%", "0.9725", "Linear decision boundaries struggle on non-linear humidity/rainfall pockets"],
        ["Decision Tree", "97.95%", "0.9794", "High interpretability but higher variance near multi-crop thresholds"],
        ["K-Nearest Neighbors (k=5)", "97.95%", "0.9793", "Requires feature scaling; slower query lookup at larger corpus sizes"],
        ["SVM (RBF Kernel)", "98.86%", "0.9887", "Strong margin separation; less direct probability calibration & weighting"],
        ["Gradient Boosting", "98.86%", "0.9886", "High accuracy; sequential additive trees slower to serialize/tune"],
        ["Random Forest (Tuned, Proposed)", "99.55%", "0.9955", "Highest accuracy (99.60% CV); <5 ms NumPy execution & clear feature importance"],
    ]
    make_table(
        doc,
        ["Classification Model", "Test Acc.", "Macro-F1", "Architectural Strength & Trade-Off"],
        lit_rows, [1.85, 0.85, 0.85, 2.72],
        center_cols={1, 2}, bold_col0=True, size_pt=9.8
    )

    add_section_heading(doc, "2.2 Literature Gap Analysis & Research Motivation", level=2, markers=markers, key="S2_2")
    add_body_p(
        doc,
        "A critical synthesis of existing academic crop recommendation studies reveals three systemic gaps between benchmark notebooks and real-world agricultural deployment: (1) Calibration and Uncertainty Blindness — most published studies stop at reporting accuracy metrics inside static notebooks without integrating out-of-distribution anomaly filters to warn users when test readings violate biological soil tolerances; (2) Architectural Decoupling from Advisory Action — returning a crop name alone leaves farmers without region-aware stage plans, seed rates, or pest remediation steps; and (3) Cloud Inference Portability — GPU-dependent large language models and stateful relational engines fail unless paired with lightweight cloud fallbacks."
    )
    add_body_p(
        doc,
        "CropSense AI bridges all three gaps cleanly: pairing the highest-scoring GridSearchCV Random Forest (99.55% test / 99.60% CV) with IsolationForest Z-distance auditing, localized EN/TE/HI field blueprints generated via local Ollama or deterministic rule engines, and dual MySQL/SQLite persistence."
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 3: SOFTWARE REQUIREMENTS SPECIFICATION (SRS)
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 3", "SOFTWARE REQUIREMENTS SPECIFICATION", markers, "CH3")

    add_section_heading(doc, "3.1 Introduction to SRS & 3.2 Role of SRS", level=2, markers=markers, key="S3_1")
    add_body_p(
        doc,
        "A Software Requirements Specification (SRS) establishes a formal, testable baseline of the functional capabilities, data boundaries, security controls, and runtime constraints of CropSense AI. It synchronizes design expectations among the frontend 3D UI, FastAPI backend routes, ML model artifacts, database schema, and verification test suite."
    )

    add_section_heading(doc, "3.3 Requirements Specification Summary", level=2, markers=markers, key="S3_3")
    add_body_p(
        doc,
        "The system delivers a browser-accessible Web Application backed by REST APIs, real-time ML classification and OOD auditing, localized trilingual UI switching, persisted historical predictions per user, and a restricted single-administrator control suite."
    )

    add_section_heading(doc, "3.4 Functional Requirements", level=2, markers=markers, key="S3_4")
    fr_list = [
        ("FR-1 Password Authentication & Single Admin RBAC:", "Support Farmer account sign-up and login with phone/email + password (salted PBKDF2-HMAC-SHA256) and enforce single-admin authorization strictly restricted to raghav24@gmail.com via 7-day Bearer tokens."),
        ("FR-2 Bounded 7-Parameter Prediction & 22-Crop Reference:", "Accept N (0–250), P (0–250), K (0–300), pH (0–14), Temperature (0–60°C), Humidity (0–100%), and Rainfall (0–500 mm), plus one-click load dropdown and interactive 22-crop dataset table returning top-3 ranked crops."),
        ("FR-3 Range & OOD Anomaly Guardrails:", "Compute live per-feature in-range vs. out-of-range badges against dataset min/max bounds alongside IsolationForest score and nearest-crop centroid Z-distance caution banners."),
        ("FR-4 Dual-Engine AI Crop Search & Concierge:", "Auto-sync chosen crops and field values into /ai-crop-search to render phased cultivation plans, Modern Tech ROI, Precision Input Kits, and interactive Q&A via Ollama qwen3:4b (local) or deterministic CropSense AI fallback (Vercel)."),
        ("FR-5 Multilingual UI & Role Dashboards:", "Provide a persistent English / తెలుగు / हिन्दी selector in the shared navigation header, isolated Farmer Dashboards, and 4 Admin Consoles (Overview, ML Metrics, API Condition, 22-Crop Editor)."),
    ]
    for bp, bt in fr_list:
        add_bullet(doc, bt, bold_prefix=bp)

    add_section_heading(doc, "3.5 Non-Functional & 3.6 Performance Requirements", level=2, markers=markers, key="S3_5")
    add_bullet(doc, "No-Store Cache Hygiene: All HTML pages and API responses include Cache-Control: no-store headers to prevent stale JavaScript input bounds.", bold_prefix="NFR-1:")
    add_bullet(doc, "Zero SQL Injection & Credential Hygiene: All MySQL/SQLite operations use parameterized placeholders (%s / ?) with salted PBKDF2-SHA256 hashes (200,000 iterations).", bold_prefix="NFR-2:")
    add_bullet(doc, "Inference Latency & Cloud Portability: Zero-pandas pure NumPy decision-tree execution completes /predict inference in under 5 ms inside lightweight serverless Lambda containers without heavy C++ dataframe wheels.", bold_prefix="PR-1:")

    add_section_heading(doc, "3.7 Software & 3.8 Hardware Requirements", level=2, markers=markers, key="S3_7")
    sh_rows = [
        ["Backend & ML Runtime", "Python 3.14, FastAPI >=0.115.0, Uvicorn >=0.30.0, Pydantic >=2.0.0, Scikit-learn >=1.9.0, NumPy >=2.0.0, Joblib >=1.4.0"],
        ["Database & Security", "MySQL Server 8.0.46 (PyMySQL >=1.1.0, Cryptography >=42.0.0), SQLite3 serverless fallback, python-dotenv"],
        ["AI & Frontend UI", "Ollama local runtime (qwen3:4b), HTML5/CSS3/ES6 JS, Three.js 3D scenes, EN/TE/HI localization"],
        ["Testing & Cloud DevOps", "Pytest suite (13 tests), Node.js syntax check, Chrome CDP, Git/GitHub CLI, Vercel CLI"],
        ["Hardware (Local / Cloud)", "Workstation: Intel i5/Ryzen 5+, 8 GB+ RAM (16 GB / GPU optional for Ollama) | Cloud: Vercel Python Serverless + any web browser"],
    ]
    make_table(doc, ["Category", "Specified Software / Hardware Stack"], sh_rows, [1.80, 4.47],
               bold_col0=True, size_pt=10.0)

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 4: SYSTEM DESIGN
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 4", "SYSTEM DESIGN", markers, "CH4")

    add_section_heading(doc, "4.1 Introduction to UML & 4.2 UML Diagrams", level=2, markers=markers, key="S4_1")
    add_body_p(
        doc,
        "Unified Modeling Language (UML) blueprints formalize system interactions across actors, runtime lifecycles, prediction states, and physical/cloud deployment nodes prior to code modularization. Figures 4.1 through 4.4 present the verified behavioural and physical topology of CropSense AI."
    )

    add_section_heading(doc, "4.2.1 Use Case Diagram", level=3)
    add_body_p(doc, "Shows how authenticated Farmers interact with soil inputs, Best-3 recommendations, AI plans, and history dashboards while the Single Administrator manages crop profiles, regional advisories, teams, and ML diagnostics.")
    add_figure(doc, ASSETS_DIR / "diag_02_usecase.png",
               "Figure 4.1: UML Use Case Diagram — Actors and Functional Scope",
               width_in=6.15, markers=markers, key="FIG_4_1")

    add_section_heading(doc, "4.2.2 Sequence Diagram", level=3)
    add_body_p(doc, "Traces end-to-end synchronous message passing from user login through /predict ML+OOD evaluation, database logging, and synchronized /api/ai-plan execution.")
    add_figure(doc, ASSETS_DIR / "diag_03_sequence.png",
               "Figure 4.2: UML Sequence Diagram — Auth, Predict & AI Sync Flow",
               width_in=6.15, markers=markers, key="FIG_4_2")

    add_section_heading(doc, "4.2.3 State Chart Diagram", level=3)
    add_body_p(doc, "Captures state transitions from Unauthenticated landing through Bearer authentication, 7-input entry, OOD validation branching (Normal vs. Caution Banner), and persisted AI plans.")
    add_figure(doc, ASSETS_DIR / "diag_04_state.png",
               "Figure 4.3: UML State Chart Diagram — Prediction & Guardrail States",
               width_in=6.15, markers=markers, key="FIG_4_3")

    add_section_heading(doc, "4.2.4 Deployment Diagram", level=3)
    add_body_p(doc, "Compares Local Workstation execution (Uvicorn :8000, MySQL 8.0.46 :3306, Ollama GPU :11434) alongside live Vercel serverless deployment backed by GitHub auto-deploy and /tmp SQLite fallback.")
    add_figure(doc, ASSETS_DIR / "diag_05_deployment.png",
               "Figure 4.4: UML Deployment Diagram — Local Workstation vs Vercel Cloud",
               width_in=6.15, markers=markers, key="FIG_4_4")

    add_section_heading(doc, "4.3 Database Schema Design (7 Normalized Tables)", level=2, markers=markers, key="S4_3")
    add_body_p(doc, "Both db/schema.sql (MySQL 8.0 InnoDB) and db/sqlite_fallback.py maintain identical normalized schemas across 7 operational tables:")
    db_rows = [
        ["users", "id, full_name, email, password_hash, role, location, lang", "Stores farmers & single admin (salted PBKDF2-SHA256 hashes)."],
        ["sessions", "id, user_id (FK), token, expires_at, created_at", "7-day revocable Bearer session tokens tied to users."],
        ["crops", "name, ideal N/P/K/temp/hum/ph/rain, season, duration, guides", "Editable 22-crop agronomic knowledge base & ideal NPK targets."],
        ["predictions", "id, user_id, inputs(N..rain), predicted_crop, confidence, flags", "User-scoped prediction audit log with out-of-range/OOD metadata."],
        ["crop_statuses", "id, crop_name, status_label, advisory_note, updated_by", "Regional Optimal/Watch alerts broadcast to farmer dashboards."],
        ["teams", "id, team_name, region, lead_agronomist, active_status", "Agricultural extension teams managed by Administrator."],
        ["ai_consultations", "id, user_id, crop_name, question, answer, provider", "Logs Ollama qwen3:4b and CropSense fallback Q&A transcripts."],
    ]
    make_table(doc, ["Table Name", "Primary Schema Columns", "Functional Responsibility"],
               db_rows, [1.25, 2.35, 2.67], bold_col0=True, size_pt=9.6)

    add_section_heading(doc, "4.4 Technologies Used", level=2, markers=markers, key="S4_4")
    add_body_p(
        doc,
        "The technology stack balances research rigor and cloud lightness: Scikit-learn 1.9.0 and Joblib handle offline GridSearchCV training; a custom NumPy inference path eliminates heavy dataframe dependencies in FastAPI; PyMySQL and sqlite3 implement automatic dual-mode storage; and vanilla ES6 + Three.js render interactive 3D scenes with zero frontend bundler overhead."
    )
    tech_rows = [
        ["ML & Anomaly Detection", "Scikit-learn 1.9.0, NumPy 2.x, Joblib", "GridSearchCV Random Forest, IsolationForest, zero-pandas inference"],
        ["Backend API & Auth", "FastAPI, Uvicorn, Pydantic v2, Hashlib", "Typed REST contracts, PBKDF2-SHA256 hashing, single-admin RBAC"],
        ["Relational Storage", "MySQL 8.0.46 (PyMySQL), SQLite3", "7 normalized InnoDB tables locally; /tmp SQLite fallback on Vercel"],
        ["Generative AI & LLM", "Ollama (qwen3:4b), Rule Fallback", "Structured Cultivation Plans, Modern Tech ROI, Concierge Q&A"],
        ["Frontend & 3D Graphics", "HTML5, CSS3, ES6 JS, Three.js, EN/TE/HI", "9 views, 22-crop loader, interactive 3D farm hero & charts"],
        ["Testing & Cloud DevOps", "Pytest, Node.js, Chrome CDP, Git, Vercel", "13 API tests, JS syntax checks, automated cloud deployments"],
    ]
    make_table(doc, ["Stack Layer", "Core Tools & Libraries", "Role in CropSense AI"],
               tech_rows, [1.55, 2.15, 2.57], bold_col0=True, size_pt=9.6)

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 5: IMPLEMENTATION
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 5", "IMPLEMENTATION", markers, "CH5")

    add_section_heading(doc, "5.1 ML Training Pipeline & Dual Database Connectivity", level=2, markers=markers, key="S5_1")
    add_body_p(
        doc,
        "Model training in ml/train_model.py processes 2,200 curated records across 22 balanced crop labels (100 rows per class) using an 80/20 stratified train-test split (1,760 training / 440 test samples). Six candidate classifiers are trained cleanly on matching feature structures and benchmarked side by side. Tuned RandomForestClassifier (n_estimators=100, max_depth=10, min_samples_split=5, random_state=42) achieved 99.55% holdout test accuracy and 99.60% 5-fold CV score and is serialized into ml/model/cropRF.pkl alongside ml/model/model_metadata.json (containing dataset feature min/max/mean/std bounds, per-crop ideal centroids, stability evaluations, and OOD thresholds)."
    )
    add_body_p(
        doc,
        "Database connectivity in db/database.py reads .env credentials via python-dotenv to open pooled PyMySQL connections to MySQL 8.0.46 (cropsense_db). When running inside read-only cloud containers on Vercel without an external MySQL socket, db/database.py transparently falls back to db/sqlite_fallback.py, initializing all 7 schema tables and seeding 22 crops, demo users, teams, and advisories inside /tmp/cropsense_vercel.db."
    )

    add_section_heading(doc, "5.2 Core Inference, OOD Guardrails & Ollama AI Service", level=2, markers=markers, key="S5_2")
    add_body_p(
        doc,
        "Inside backend/ml_service.py, CropModelService evaluates the 7-element NumPy array directly against the fitted Random Forest and auxiliary IsolationForest anomaly detector. Every prediction response returns top_crops (Best-3 labels with probabilities), out_of_range_features against dataset boundaries (e.g., N: 0–140, P: 5–145, K: 5–205, pH: 3.5–9.9, Temp: 8.8–43.7°C, Humidity: 14.3–99.98%, Rainfall: 20.2–298.6 mm), nearest_crop_distance (threshold 1.2049), and unusual_combination boolean flags."
    )
    add_body_p(
        doc,
        "In backend/ollama_service.py, local requests probe Ollama at http://127.0.0.1:11434 to dispatch grounded prompts to qwen3:4b for cultivation plans and Q&A. On cloud Vercel hosts where VERCEL=1 is active, remote localhost probing is skipped immediately in favor of the built-in deterministic CropSense AI agronomy engine so end-users receive instant, uninterrupted guidance."
    )

    add_section_heading(doc, "5.3 Frontend Multi-Page Architecture & i18n Synchronization", level=2, markers=markers, key="S5_3")
    add_body_p(
        doc,
        "The user interface comprises 9 modular HTML templates (index.html, login.html, crop-recommendation.html, ai-crop-search.html, dashboard.html, admin.html, admin-ml.html, admin-api.html, admin-crops.html) powered by 4 shared JavaScript modules (shared-header.js, crops-data.js, i18n.js, admin-common.js). User-scoped storage keys (cs_auth_session and cs_field_state::<email>) isolate field parameters across concurrent accounts, while changing any of the 22 crop presets in Crop Recommendation or switching crops in AI Crop Search updates all telemetry badges cleanly."
    )

    add_section_heading(doc, "5.4 Model Analytical Plots & Live UI Screenshots", level=2, markers=markers, key="S5_4")
    add_body_p(doc, "Figure 5.1 depicts the verified 6-classifier holdout comparison and Gini feature importance weights computed from the 2,200-sample dataset, followed by captured live screenshots (Figures 5.2–5.8) from the running application at http://127.0.0.1:8000.")
    add_figure(doc, ASSETS_DIR / "diag_06_ml_benchmark.png",
               "Figure 5.1: 6-Classifier Holdout Accuracy & Feature Importance Weights",
               width_in=6.15, markers=markers, key="FIG_5_1")

    add_figure(doc, ASSETS_DIR / "ui_01_home.png",
               "Figure 5.2: Interactive 3D Hero Landing Portal (Home View)",
               width_in=5.85, markers=markers, key="FIG_5_2")
    add_figure(doc, ASSETS_DIR / "ui_02_login.png",
               "Figure 5.3: Authenticated Farmer & Admin Portal (/login)",
               width_in=5.85, markers=markers, key="FIG_5_3")
    add_figure(doc, ASSETS_DIR / "ui_03_crop_rec_result.png",
               "Figure 5.4: Soil Parameter Studio & Best-3 Crop Prediction Radar",
               width_in=5.85, markers=markers, key="FIG_5_4")
    add_figure(doc, ASSETS_DIR / "ui_04_crop_ref_table.png",
               "Figure 5.5: Interactive All 22 Crops Reference & Quick-Load Table",
               width_in=5.85, markers=markers, key="FIG_5_5")
    add_figure(doc, ASSETS_DIR / "ui_05_ai_search.png",
               "Figure 5.6: AI Crop Search Blueprint & Ollama Concierge Workspace",
               width_in=5.85, markers=markers, key="FIG_5_6")
    add_figure(doc, ASSETS_DIR / "ui_06_dashboard.png",
               "Figure 5.7: Per-User Isolated Farmer Workspace Dashboard",
               width_in=5.85, markers=markers, key="FIG_5_7")
    add_figure(doc, ASSETS_DIR / "ui_07_admin_hub.png",
               "Figure 5.8: Single-Admin Operations Hub & Field Team Advisory Console",
               width_in=5.85, markers=markers, key="FIG_5_8")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 6: SOFTWARE TESTING
    # =========================================================================
    add_chapter_banner(doc, "CHAPTER - 6", "SOFTWARE TESTING", markers, "CH6")

    add_section_heading(doc, "6.1 Testing Objectives, Strategies & System Robustness Evaluation", level=2, markers=markers, key="S6_1")
    add_body_p(
        doc,
        "Software verification combined four complementary test layers: (1) Automated backend Pytest unit and integration tests using FastAPI TestClient across authentication, RBAC boundaries, prediction bounds, user history isolation, SQL validation, and Ollama mocks; (2) Static JavaScript verification via node --check across all 4 standalone JS modules and all 9 inline HTML scripts; (3) Headless Chrome DevTools Protocol (CDP) E2E testing simulating real keyboard input, 22-crop load controls, and dynamic UI transitions; and (4) Perturbation sensitivity testing to quantify classifier stability under synthetic ±5% and ±10% soil-sensor measurement noise."
    )
    add_body_p(
        doc,
        "As shown in Figure 6.1, under ±5% random noise perturbations across all 7 inputs, the Random Forest retains 85.45% Top-1 agreement and 97.18% Top-3 crop inclusion. Across single-feature ±5% shifts, soil pH maintains 100.00% stability while Temperature (99.55%), Phosphorus (99.32%), and Potassium (99.32%) confirm strong resistance to moderate field sensor drift."
    )
    add_figure(doc, ASSETS_DIR / "diag_07_stability_ood.png",
               "Figure 6.1: Model Perturbation Stability & Per-Feature Sensitivity",
               width_in=6.15, markers=markers, key="FIG_6_1")

    add_section_heading(doc, "6.2 Detailed Test Cases Verification Matrix (TC-01 to TC-16)", level=2, markers=markers, key="S6_2")
    tc_rows = [
        ["TC-01", "test_password_hashing_\nroundtrip", "Verify salted PBKDF2-SHA256 hash & verify", "Hashes match valid password; reject bad secret", "PASS"],
        ["TC-02", "test_root_serves_\nconnected_html", "GET / renders CropSense HTML", "HTTP 200 with HTML entry payload", "PASS"],
        ["TC-03", "test_health_reports_\nmodel_loaded", "GET /health reports ML & DB condition", "model_loaded=true, classes_count=22, 99.55% Acc", "PASS"],
        ["TC-04", "test_predict_rice_and_\nbanana_from_notebook", "POST /predict on Rice & Banana tuples", "Top-1 predicts Rice & Banana; Top-3 returned", "PASS"],
        ["TC-05", "test_crops_catalog_\nendpoint", "GET /api/crops catalog lookup", "Returns all 22 seeded crops & ideal targets", "PASS"],
        ["TC-06", "test_public_advisories_\nendpoint", "GET /api/advisories endpoint", "Returns regional statuses & active field teams", "PASS"],
        ["TC-07", "test_auth_and_admin_\nflow_with_mock_db", "Register farmer, verify Admin-only RBAC", "Farmer gets 403 on /admin*; Admin gets 200", "PASS"],
        ["TC-08", "test_multipage_frontend_\nroutes_and_assets", "All 9 page routes + JS/CSS asset URLs", "All HTML pages & JS modules serve HTTP 200", "PASS"],
        ["TC-09", "test_db_connect_validation_\nrejects_bad_db_name", "Inject invalid chars in MySQL db_name", "Pydantic/endpoint rejects unsafe DB identifiers", "PASS"],
        ["TC-10", "test_user_scoped_history_\nisolation", "Query /api/predictions across two users", "Each farmer sees only their own rows", "PASS"],
        ["TC-11", "test_admin_crop_edit_\nand_system_status", "PUT /api/admin/crops/rice + status audit", "Updates persisted cleanly for Admin session", "PASS"],
        ["TC-12", "test_ai_ask_prefers_local_\nollama_when_available", "Mock local Ollama Q&A response", "Routes to Ollama qwen3:4b when active", "PASS"],
        ["TC-13", "test_ai_plan_uses_ollama_\nand_falls_back", "Simulate unreachable Ollama cloud fallback", "Returns structured deterministic CropSense plan", "PASS"],
        ["TC-14", "JS Syntax Validation\n(node --check)", "Check 4 .js files + 9 inline HTML scripts", "Zero syntax errors across all 13 scripts", "PASS"],
        ["TC-15", "Headless Chrome CDP\nEnd-to-End Flow", "Live Login, 22-crop load, Predict & Admin UI", "Zero console errors; UI updates cleanly", "PASS"],
        ["TC-16", "Vercel HTTPS Production\nVerification", "Live tests against cropsense-theta.vercel.app", "HTTP 200 /predict, SQLite seed & 404 on /api-health", "PASS"],
    ]
    make_table(
        doc,
        ["Test ID", "Test Function / Suite", "Test Scenario & Input", "Expected & Observed Output", "Status"],
        tc_rows, [0.58, 1.92, 1.40, 1.77, 0.60],
        center_cols={0, 4}, bold_col0=True, size_pt=8.7, cell_pad_v=58, cell_pad_h=85
    )

    doc.add_page_break()

    # =========================================================================
    # CONCLUSION
    # =========================================================================
    add_chapter_banner(doc, "CONCLUSION", "SUMMARY & PROJECT TAKEAWAYS", markers, "CONCLUSION")
    add_body_p(
        doc,
        "CropSense AI demonstrates how empirical agronomic machine learning, out-of-distribution anomaly safeguards, and accessible generative AI can operate seamlessly within one cohesive full-stack platform. By benchmarking six classifiers on 2,200 balanced field records, deploying a tuned Random Forest achieving 99.55% holdout accuracy in under 5 ms via pure NumPy inference, and protecting users with explicit parameter bounds plus IsolationForest Z-distance alerts, the application avoids common pitfall failures of black-box ML prototypes."
    )
    add_body_p(
        doc,
        "Furthermore, pairing salted PBKDF2-SHA256 authentication and single-admin Role-Based Access Control with dual-mode database adapters (MySQL 8.0.46 locally and serverless SQLite on Vercel) enabled continuous deployment to both https://cropsense-theta.vercel.app and https://github.com/raghav240508/cropsense, verified by 13 passing Pytest tests, syntax audits across 13 frontend scripts, and live headless Chrome verification."
    )

    # =========================================================================
    # FUTURE ENHANCEMENTS
    # =========================================================================
    add_section_heading(doc, "FUTURE ENHANCEMENTS", level=1, markers=markers, key="FUTURE")
    add_bullet(doc, "Connect managed cloud MySQL/PostgreSQL (such as Aiven, Neon, or Railway) via environment variables in Vercel so farmer prediction history persists permanently across serverless cold starts.", bold_prefix="Managed Global Cloud Database:")
    add_bullet(doc, "Stream live ESP32/LoRaWAN soil NPK-pH probes alongside regional India Meteorological Department (IMD) rainfall forecasts for zero-manual-entry recommendations.", bold_prefix="IoT NPK Sensor & Weather API Integration:")
    add_bullet(doc, "Augment local Ollama with optional cloud LLM API gateways (Gemini / Groq) and add a leaf-disease CNN image classifier for multimodal crop diagnostics.", bold_prefix="Cloud LLM & Leaf Disease Vision:")

    # =========================================================================
    # REFERENCES & BIBLIOGRAPHY
    # =========================================================================
    add_section_heading(doc, "REFERENCES", level=1, markers=markers, key="REFS")
    refs = [
        "[1] Breiman, L. (2001). Random Forests. Machine Learning, 45(1), 5–32. Springer.",
        "[2] Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation Forest. IEEE International Conference on Data Mining (ICDM), pp. 413–422.",
        "[3] Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research (JMLR), 12, 2825–2830.",
        "[4] Ramírez, S. (2018–2026). FastAPI Framework Documentation — Pydantic v2 Validation & ASGI Deployment. https://fastapi.tiangolo.com/",
        "[5] CropSense AI Source Repository & Live Portal (2026). https://github.com/raghav240508/cropsense | https://cropsense-theta.vercel.app",
    ]
    for r_txt in refs:
        add_body_p(doc, r_txt, align=WD_ALIGN_PARAGRAPH.LEFT, size_pt=11.5, line_spacing=1.35, space_after=4, left_indent=0.25)

    add_section_heading(doc, "BIBLIOGRAPHY", level=1, markers=markers, key="BIB")
    bibs = [
        "•  Python Software Foundation. Python 3.14 Language Reference & Hashlib PBKDF2-HMAC Specification. https://docs.python.org/3/",
        "•  Oracle Corporation. MySQL 8.0 Reference Manual — InnoDB Storage Engine & Parameterized Connectors. https://dev.mysql.com/doc/",
        "•  Ollama Project. Local Large Language Model Serving & REST API Documentation (qwen3:4b). https://ollama.com/",
        "•  Three.js Contributors. WebGL 3D JavaScript Graphics Library Documentation. https://threejs.org/docs/",
        "•  Vercel Inc. Python Serverless Functions & Static Routing Reference. https://vercel.com/docs",
    ]
    for b_txt in bibs:
        add_body_p(doc, b_txt, align=WD_ALIGN_PARAGRAPH.LEFT, size_pt=11.5, line_spacing=1.35, space_after=4, left_indent=0.25)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    return markers


# ---------------------------------------------------------------------------
# Word COM Two-Pass Page Locator + Final Field Update + PDF Export
# ---------------------------------------------------------------------------

def measure_pages_with_word(docx_path: pathlib.Path, markers: list[tuple[str, str]],
                            export_pdf_path: pathlib.Path | None = None) -> dict[str, str]:
    page_map: dict[str, str] = {}
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(str(docx_path), ReadOnly=False)
        doc.Repaginate()
        doc.Fields.Update()
        for sec in doc.Sections:
            sec.Headers(1).Range.Fields.Update()
            sec.Footers(1).Range.Fields.Update()

        for key, _search_txt in markers:
            bm_name = f"BM_{key}"
            if doc.Bookmarks.Exists(bm_name):
                pg_num = int(doc.Bookmarks(bm_name).Range.Information(3))
                page_map[key] = str(pg_num)

        total_pages = int(doc.ComputeStatistics(2))  # wdStatisticPages
        page_map["__TOTAL_PAGES__"] = str(total_pages)

        if export_pdf_path is not None:
            export_pdf_path.parent.mkdir(parents=True, exist_ok=True)
            doc.Save()
            doc.ExportAsFixedFormat(str(export_pdf_path), 17)  # wdExportFormatPDF
    finally:
        if doc is not None:
            try:
                doc.Close(SaveChanges=False)
            except Exception:
                pass
        try:
            word.Quit()
        except Exception:
            pass
    return page_map


def main() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    # Pass 1: Build with placeholder page numbers & measure exact page numbers in Word
    markers = build_docx({}, meta)
    page_map = measure_pages_with_word(OUT_DOCX, markers, export_pdf_path=None)

    # Pass 2: Inject exact measured page numbers into List of Figures & Contents
    markers = build_docx(page_map, meta)
    final_map = measure_pages_with_word(OUT_DOCX, markers, export_pdf_path=OUT_PDF_PREVIEW)
    print(f"REPORT CREATED: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")
    print(f"TOTAL PAGES: {final_map.get('__TOTAL_PAGES__')}")
    print(f"PDF PREVIEW: {OUT_PDF_PREVIEW} ({OUT_PDF_PREVIEW.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
