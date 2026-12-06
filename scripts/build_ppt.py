"""Generate the animated 9-slide CropSense PowerPoint deck (docs/CropSense_Presentation.pptx)
strictly following the required project presentation template.
"""

from __future__ import annotations

import json
import pathlib
import tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import win32com.client
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
META_PATH = ROOT / "ml" / "model" / "model_metadata.json"
OUT_PPTX = ROOT / "docs" / "CropSense_Presentation.pptx"

# Palette — Dark Botanical Executive
C_BG = RGBColor(0x07, 0x11, 0x0D)
C_CARD = RGBColor(0x0F, 0x22, 0x1A)
C_CARD_DARK = RGBColor(0x0A, 0x17, 0x11)
C_BORDER = RGBColor(0x27, 0x52, 0x3E)
C_BORDER_GOLD = RGBColor(0x96, 0x67, 0x27)
C_GREEN = RGBColor(0x3D, 0xDC, 0x84)
C_GREEN_SOFT = RGBColor(0x8D, 0xF0, 0x8D)
C_GOLD = RGBColor(0xF5, 0xA6, 0x42)
C_GOLD_SOFT = RGBColor(0xFF, 0xD6, 0x8A)
C_CYAN = RGBColor(0x38, 0xBD, 0xF8)
C_WHITE = RGBColor(0xF4, 0xF9, 0xF5)
C_MUTED = RGBColor(0xA6, 0xC2, 0xB2)

FONT_MAIN = "Segoe UI"
FONT_MONO = "Consolas"
TOTAL_SLIDES = 9


def generate_charts(asset_dir: pathlib.Path, meta: dict) -> tuple[pathlib.Path, pathlib.Path]:
    """Render high-DPI Matplotlib charts directly from model_metadata.json."""
    asset_dir.mkdir(parents=True, exist_ok=True)

    # 1. 7-Axis Soil Profile Radar Chart for Title Slide
    feats = ["N", "P", "K", "pH", "Temp", "Hum", "Rain"]
    rice_vals = [0.64, 0.30, 0.21, 0.45, 0.50, 0.82, 0.78]
    field_vals = [0.72, 0.42, 0.35, 0.55, 0.58, 0.76, 0.85]
    angles = np.linspace(0, 2 * np.pi, len(feats), endpoint=False).tolist()
    angles += angles[:1]
    rice_vals += rice_vals[:1]
    field_vals += field_vals[:1]

    fig = plt.figure(figsize=(4.5, 4.3), dpi=260)
    fig.patch.set_alpha(0.0)
    ax = fig.add_subplot(111, polar=True)
    ax.set_facecolor("#0b1a14")
    ax.plot(angles, field_vals, color="#3ddc84", linewidth=2.4, label="Sample Field")
    ax.fill(angles, field_vals, color="#3ddc84", alpha=0.24)
    ax.plot(angles, rice_vals, color="#f5a642", linewidth=2.0, linestyle="--", label="Crop Target")
    ax.fill(angles, rice_vals, color="#f5a642", alpha=0.10)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles[:-1]), feats, color="#e8f5ec", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", pad=10)
    ax.set_ylim(0, 1.0)
    ax.set_yticklabels([])
    ax.yaxis.grid(True, color="#27523e", linestyle="-", linewidth=0.8)
    ax.xaxis.grid(True, color="#27523e", linestyle="-", linewidth=0.8)
    ax.spines["polar"].set_color("#2f634b")
    leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=2, frameon=False, fontsize=9.5)
    for t in leg.get_texts():
        t.set_color("#d7eadf")
    plt.tight_layout()
    radar_path = asset_dir / "chart_hero_radar.png"
    plt.savefig(radar_path, dpi=260, transparent=True)
    plt.close(fig)

    # 2. 6-Classifier Test Accuracy Benchmark Chart for Project Outcome Slide
    comp = meta.get("classifier_comparison", [])
    ordered = sorted(comp, key=lambda r: float(r.get("test_accuracy", 0)))
    short_names = {
        "Random Forest (Tuned)": "Random Forest",
        "Gradient Boosting": "Grad. Boosting",
        "SVM (RBF Kernel)": "SVM (RBF)",
        "Decision Tree": "Decision Tree",
        "K-Nearest Neighbors (k=5)": "KNN (k=5)",
        "Logistic Regression": "Logistic Reg.",
    }
    names = [short_names.get(r["name"], r["name"]) for r in ordered]
    accs = [round(float(r["test_accuracy"]) * 100, 2) for r in ordered]
    bar_colors = ["#426657", "#467f66", "#3da372", "#34bd7c", "#9be15d", "#f5a642"]

    fig, ax = plt.subplots(figsize=(5.7, 3.85), dpi=260)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#0c1c15")
    bars = ax.barh(names, accs, color=bar_colors[: len(names)], height=0.56)
    for bar, v in zip(bars, accs):
        ax.text(
            bar.get_width() + 0.12,
            bar.get_y() + bar.get_height() / 2,
            f"{v:.2f}%",
            va="center",
            ha="left",
            color="#f4f9f5",
            fontsize=10,
            fontweight="bold",
        )
    ax.set_xlim(95.5, 100.65)
    ax.tick_params(colors="#d4e8dc", labelsize=10)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("bottom", "left"):
        ax.spines[sp].set_color("#27523e")
    ax.xaxis.grid(True, linestyle="--", alpha=0.22, color="#7ca890")
    ax.set_axisbelow(True)
    ax.set_xlabel("Holdout Test Accuracy (% · 440 samples)", color="#a6c2b2", fontsize=9.5, labelpad=6)
    ax.set_title("6-Classifier Benchmark (22 Crops)", color="#ffd68a", fontsize=11.5, fontweight="bold", pad=10)
    plt.tight_layout()
    bench_path = asset_dir / "chart_benchmark.png"
    plt.savefig(bench_path, dpi=260, transparent=True)
    plt.close(fig)

    return radar_path, bench_path


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


_CARD_STRIPS: dict[int, object] = {}


def add_bg(slide, slide_num: int) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = C_BG

    bar_l = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(9.2), Inches(0.06))
    bar_l.fill.solid()
    bar_l.fill.fore_color.rgb = C_GREEN
    bar_l.line.fill.background()

    bar_r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.2), Inches(0), Inches(4.133), Inches(0.06))
    bar_r.fill.solid()
    bar_r.fill.fore_color.rgb = C_GOLD
    bar_r.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.04), Inches(9.5), Inches(0.3))
    tf = ft.text_frame
    tf.margin_left = tf.margin_top = 0
    r = tf.paragraphs[0].add_run()
    r.text = "CROPSENSE AI  ·  FASTAPI · SCIKIT-LEARN · OLLAMA · MYSQL 8.0 · VERCEL"
    r.font.name = FONT_MONO
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x6D, 0x8C, 0x7B)

    pg = slide.shapes.add_textbox(Inches(11.3), Inches(7.04), Inches(1.4), Inches(0.3))
    ptf = pg.text_frame
    ptf.margin_right = ptf.margin_top = 0
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pr = pp.add_run()
    pr.text = f"{slide_num:02d} / {TOTAL_SLIDES:02d}"
    pr.font.name = FONT_MONO
    pr.font.size = Pt(10)
    pr.font.bold = True
    pr.font.color.rgb = C_GOLD_SOFT


def add_header(slide, kicker: str, title: str, anim_shapes: list) -> None:
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(3.6), Inches(0.34))
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(0x13, 0x2F, 0x22)
    pill.line.color.rgb = C_GREEN
    pill.line.width = Pt(1)
    ptf = pill.text_frame
    ptf.word_wrap = False
    ptf.margin_left = Inches(0.14)
    ptf.margin_top = ptf.margin_bottom = 0
    r = ptf.paragraphs[0].add_run()
    r.text = kicker.upper()
    r.font.name = FONT_MONO
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = C_GREEN_SOFT

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.72), Inches(12.0), Inches(0.6))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = 0
    tr = tf.paragraphs[0].add_run()
    tr.text = title
    tr.font.name = FONT_MAIN
    tr.font.size = Pt(27)
    tr.font.bold = True
    tr.font.color.rgb = C_WHITE
    anim_shapes.append(("fade", tb))


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    border_color: RGBColor = C_BORDER,
    bg_color: RGBColor = C_CARD,
    accent_top: RGBColor | None = None,
):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.adjustments[0] = 0.05
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1.25)
    if accent_top is not None:
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(left + 0.14), Inches(top + 0.01), Inches(width - 0.28), Inches(0.05)
        )
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent_top
        strip.line.fill.background()
        _CARD_STRIPS[id(card._element)] = strip._element
    return card


def add_bullets_box(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    heading: str,
    bullets: list[tuple[str, str]],
    heading_color: RGBColor = C_GOLD_SOFT,
    font_size: float = 13.5,
    space_after: float = 7,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = 0

    hp = tf.paragraphs[0]
    hp.space_after = Pt(8)
    hr = hp.add_run()
    hr.text = heading
    hr.font.name = FONT_MAIN
    hr.font.size = Pt(15.5)
    hr.font.bold = True
    hr.font.color.rgb = heading_color

    for lead, body in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15

        dot = p.add_run()
        dot.text = "▸ "
        dot.font.name = FONT_MAIN
        dot.font.size = Pt(font_size)
        dot.font.bold = True
        dot.font.color.rgb = C_GREEN

        if lead:
            lr = p.add_run()
            lr.text = lead + " "
            lr.font.name = FONT_MAIN
            lr.font.size = Pt(font_size)
            lr.font.bold = True
            lr.font.color.rgb = C_WHITE

        br = p.add_run()
        br.text = body
        br.font.name = FONT_MAIN
        br.font.size = Pt(font_size)
        br.font.color.rgb = C_MUTED
    return tb


def add_kpi_tile(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    value: str,
    label: str,
    sub: str,
    val_color: RGBColor = C_GREEN,
    border_color: RGBColor = C_BORDER,
):
    card = add_card(slide, left, top, width, height, border_color=border_color, bg_color=C_CARD_DARK, accent_top=val_color)
    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.14), Inches(width - 0.32), Inches(height - 0.22))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = 0

    r1 = tf.paragraphs[0].add_run()
    r1.text = value
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = val_color

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(12)
    r2.font.bold = True
    r2.font.color.rgb = C_WHITE

    p3 = tf.add_paragraph()
    p3.space_before = Pt(2)
    r3 = p3.add_run()
    r3.text = sub
    r3.font.name = FONT_MAIN
    r3.font.size = Pt(10.5)
    r3.font.color.rgb = C_MUTED
    return card, tb


def build_presentation() -> list[tuple[int, int, list[tuple[str, list[int]]]]]:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="cs_ppt_") as tmp:
        radar_png, bench_png = generate_charts(pathlib.Path(tmp), meta)
        prs = new_deck()
        plan: list[tuple[int, int, list[tuple[str, list[int]]]]] = []

        def reg_anim(slide, specs: list[tuple[str, list]]) -> list[tuple[str, list[int]]]:
            out = []
            elems = [s._element for s in slide.shapes]
            for anim_type, objs in specs:
                indices = []
                for obj in objs:
                    idx = elems.index(obj._element) + 1
                    indices.append(idx)
                    strip_el = _CARD_STRIPS.get(id(obj._element))
                    if strip_el is not None and strip_el in elems:
                        indices.append(elems.index(strip_el) + 1)
                if indices:
                    out.append((anim_type, indices))
            return out

        # =====================================================================
        # SLIDE 1 — TITLE SLIDE (Project ID | Title | Team | Mentors | Date)
        # =====================================================================
        s1 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s1, slide_num=1)

        pill1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.72), Inches(0.58), Inches(6.9), Inches(0.38))
        pill1.adjustments[0] = 0.5
        pill1.fill.solid()
        pill1.fill.fore_color.rgb = RGBColor(0x13, 0x33, 0x24)
        pill1.line.color.rgb = C_GREEN
        p1tf = pill1.text_frame
        p1tf.margin_left = Inches(0.16)
        p1r = p1tf.paragraphs[0].add_run()
        p1r.text = "PROJECT TEAM / GROUP ID: [PROJECT ID]   |   DATE: 06-Dec-2026"
        p1r.font.name = FONT_MONO
        p1r.font.size = Pt(10.5)
        p1r.font.bold = True
        p1r.font.color.rgb = C_GREEN_SOFT

        h_box = s1.shapes.add_textbox(Inches(0.72), Inches(1.15), Inches(7.4), Inches(2.2))
        htf = h_box.text_frame
        htf.word_wrap = True
        htf.margin_left = htf.margin_top = 0
        hr = htf.paragraphs[0].add_run()
        hr.text = "CropSense AI"
        hr.font.name = FONT_MAIN
        hr.font.size = Pt(50)
        hr.font.bold = True
        hr.font.color.rgb = C_WHITE

        sp = htf.add_paragraph()
        sp.space_before = Pt(6)
        sr = sp.add_run()
        sr.text = "22-Crop Recommendation System, Anomaly Guardrails & AI Agronomy Suite"
        sr.font.name = FONT_MAIN
        sr.font.size = Pt(18.5)
        sr.font.bold = True
        sr.font.color.rgb = C_GOLD_SOFT

        team_card = add_card(s1, 0.72, 3.35, 7.35, 1.82, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GOLD)
        team_tb = add_bullets_box(
            s1, 0.96, 3.53, 6.9, 1.55,
            "TEAM & MENTOR DETAILS",
            [
                ("Team Members:", "Raghav [Roll Number]   ·   [Member 2 — Name & Roll Number]"),
                ("Mentors:", "[Mentor Name(s)]   ·   Project Review & Guidance"),
                ("Live Portal:", "https://cropsense-theta.vercel.app   ·   GitHub: raghav240508/cropsense"),
            ],
            heading_color=C_GOLD,
            font_size=12.5,
            space_after=5,
        )

        k1_c, k1_t = add_kpi_tile(s1, 0.72, 5.4, 2.34, 1.35, "99.55%", "RF Accuracy", "5-Fold CV: 99.60%", C_GREEN, C_BORDER)
        k2_c, k2_t = add_kpi_tile(s1, 3.22, 5.4, 2.34, 1.35, "22 Crops", "Best-3 + OOD", "7 Soil & Weather Inputs", C_GOLD, C_BORDER_GOLD)
        k3_c, k3_t = add_kpi_tile(s1, 5.72, 5.4, 2.35, 1.35, "Full-Stack", "MySQL + Vercel", "Local Ollama + Fallback", C_CYAN, C_BORDER)

        hero_card = add_card(s1, 8.42, 0.88, 4.26, 5.87, border_color=C_BORDER, bg_color=C_CARD_DARK, accent_top=C_GREEN)
        hero_pic = s1.shapes.add_picture(str(radar_png), Inches(8.62), Inches(1.22), width=Inches(3.86))
        cap = s1.shapes.add_textbox(Inches(8.62), Inches(5.78), Inches(3.86), Inches(0.7))
        cp = cap.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = "7-Axis Soil & Climate Fit Profile\nN · P · K · pH · Temp · Humidity · Rainfall"
        cr.font.name = FONT_MONO
        cr.font.size = Pt(10)
        cr.font.color.rgb = C_MUTED

        plan.append((1, 3849, reg_anim(s1, [
            ("fade", [h_box]),
            ("fly", [team_card, team_tb]),
            ("fly", [k1_c, k1_t]),
            ("fly", [k2_c, k2_t]),
            ("fly", [k3_c, k3_t]),
            ("fade", [hero_card, hero_pic, cap]),
        ])))

        # =====================================================================
        # SLIDE 2 — CONTENTS
        # =====================================================================
        s2 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s2, slide_num=2)
        s2_anims = []
        add_header(s2, "02 · Agenda", "Contents", s2_anims)

        c2_l = add_card(s2, 0.65, 1.6, 5.86, 5.08, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        t2_l = add_bullets_box(
            s2, 0.92, 1.85, 5.32, 4.6,
            "Part I · Problem & Design",
            [
                ("01 · Title Slide:", "Project ID, Team Members, Mentors & Date"),
                ("02 · Contents:", "Structured Presentation Roadmap"),
                ("03 · Introduction:", "User Need, Abstract, Objectives & Tech Stack"),
                ("04 · Requirement:", "Web App Outcome & Feature Matrix"),
                ("05 · Design:", "Use Case Flow, System Architecture & DB Schema"),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=14.5,
            space_after=11,
        )

        c2_r = add_card(s2, 6.82, 1.6, 5.86, 5.08, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GOLD)
        t2_r = add_bullets_box(
            s2, 7.09, 1.85, 5.32, 4.6,
            "Part II · Engineering & Impact",
            [
                ("06 · Development:", "Modules, Coding Workflow, Tools & Test Cases"),
                ("07 · Project Outcome:", "ML Benchmarks, Stability, Challenges & Scope"),
                ("08 · Conclusion:", "Live Vercel / GitHub URLs & Skills Learned"),
                ("09 · Thank You!:", "Closing Remarks & Live Q&A"),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=14.5,
            space_after=14,
        )

        plan.append((2, 3853, reg_anim(s2, [
            ("fade", [s2_anims[0][1]]),
            ("fly", [c2_l, t2_l]),
            ("fly", [c2_r, t2_r]),
        ])))

        # =====================================================================
        # SLIDE 3 — INTRODUCTION
        # =====================================================================
        s3 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s3, slide_num=3)
        s3_anims = []
        add_header(s3, "03 · Introduction", "Problem Statement, Objectives & Tech Stack", s3_anims)

        i1_c = add_card(s3, 0.65, 1.55, 5.9, 2.45, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GOLD)
        i1_t = add_bullets_box(
            s3, 0.88, 1.75, 5.45, 2.15,
            "End-User Need & Problem Statement",
            [
                ("Soil Uncertainty:", "Growers lack scientific NPK, pH & weather-matched crop picks."),
                ("Blind ML Risk:", "Standard classifiers predict even on extreme/unusual inputs."),
                ("Language Gap:", "Farmers need EN / తెలుగు / हिन्दी actionable field plans."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=13,
            space_after=6,
        )

        i2_c = add_card(s3, 0.65, 4.22, 5.9, 2.52, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        i2_t = add_bullets_box(
            s3, 0.88, 4.42, 5.45, 2.22,
            "Project Objectives (Solution Impact)",
            [
                ("Accurate Best-3:", "Rank top 3 crops across 22 classes with probability meters."),
                ("Input Guardrails:", "Detect out-of-range fields & flag unusual multivariate combos."),
                ("Actionable AI:", "Generate cultivation stages, AgTech ROI & precision kits."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=13,
            space_after=6,
        )

        i3_c = add_card(s3, 6.82, 1.55, 5.86, 5.19, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK, accent_top=C_CYAN)
        i3_t = add_bullets_box(
            s3, 7.08, 1.8, 5.36, 4.75,
            "Technology Stack",
            [
                ("ML & Safety:", "Python 3.14, Scikit-learn 1.9, IsolationForest, NumPy, Joblib."),
                ("Backend API:", "FastAPI, Pydantic validation, Uvicorn, PyMySQL."),
                ("Database:", "MySQL 8.0 (local 7 tables) + /tmp SQLite fallback on Vercel."),
                ("AI Concierge:", "Local Ollama (qwen3:4b) + CropSense rule-based fallback."),
                ("Frontend & 3D:", "Three.js 3D farm/plant views, responsive HTML/CSS/ES6."),
                ("QA & Cloud:", "Pytest (13 tests), Chrome CDP, Git/GitHub & Vercel CLI."),
            ],
            heading_color=C_CYAN,
            font_size=13.5,
            space_after=10,
        )

        plan.append((3, 3853, reg_anim(s3, [
            ("fade", [s3_anims[0][1]]),
            ("fly", [i1_c, i1_t]),
            ("fly", [i2_c, i2_t]),
            ("fly", [i3_c, i3_t]),
        ])))

        # =====================================================================
        # SLIDE 4 — REQUIREMENT
        # =====================================================================
        s4 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s4, slide_num=4)
        s4_anims = []
        add_header(s4, "04 · Requirement", "Deliverable Outcome & Core Feature List", s4_anims)

        r_top = add_card(s4, 0.65, 1.48, 12.03, 0.66, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK)
        r_tb = s4.shapes.add_textbox(Inches(0.9), Inches(1.62), Inches(11.5), Inches(0.4))
        rr = r_tb.text_frame.paragraphs[0].add_run()
        rr.text = "PRODUCT OUTCOME:   Full-Stack Web Application (Live on Vercel + Local MySQL / Ollama Support)"
        rr.font.name = FONT_MONO
        rr.font.size = Pt(12)
        rr.font.bold = True
        rr.font.color.rgb = C_GOLD_SOFT

        rc1_c = add_card(s4, 0.65, 2.34, 3.86, 4.4, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        rc1_t = add_bullets_box(
            s4, 0.86, 2.56, 3.45, 4.0,
            "1. ML & Recommendation",
            [
                ("7 Bounded Inputs:", "N (0–250), P (0–250), K (0–300), pH (0–14), Temp, Hum, Rain."),
                ("Best-3 Ranking:", "Animated gauge + confidence bars for top 3 crops."),
                ("22-Crop Reference:", "Interactive table & dropdown loading all 7 inputs."),
                ("Range & OOD Flags:", "Live badges + unusual combination caution banner."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=12.8,
            space_after=8,
        )

        rc2_c = add_card(s4, 4.73, 2.34, 3.86, 4.4, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GOLD)
        rc2_t = add_bullets_box(
            s4, 4.94, 2.56, 3.45, 4.0,
            "2. AI Search & Localization",
            [
                ("Dynamic Blueprint:", "Cultivation stages, Modern Tech ROI & Precision Kit."),
                ("Dual AI Engine:", "Local Ollama qwen3:4b + cloud CropSense AI fallback."),
                ("Agronomy Q&A:", "Interactive concierge answering NPK, pest & irrigation Qs."),
                ("3-Language UI:", "Single header dropdown switches EN, తెలుగు & हिन्दी."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=12.8,
            space_after=8,
        )

        rc3_c = add_card(s4, 8.81, 2.34, 3.87, 4.4, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        rc3_t = add_bullets_box(
            s4, 9.02, 2.56, 3.45, 4.0,
            "3. Security & Admin Suite",
            [
                ("Password Auth:", "Farmer password login + MySQL Sign Up (PBKDF2)."),
                ("Single Admin Lock:", "Dedicated RBAC (raghav24@gmail.com only)."),
                ("Farmer Dashboard:", "Per-user isolated predictions, activity & advisories."),
                ("4 Admin Consoles:", "Overview, ML Metrics, API Condition & 22-Crop Editor."),
            ],
            heading_color=C_CYAN,
            font_size=12.8,
            space_after=8,
        )

        plan.append((4, 3853, reg_anim(s4, [
            ("fade", [s4_anims[0][1]]),
            ("fade", [r_top, r_tb]),
            ("fly", [rc1_c, rc1_t]),
            ("fly", [rc2_c, rc2_t]),
            ("fly", [rc3_c, rc3_t]),
        ])))

        # =====================================================================
        # SLIDE 5 — DESIGN (Architecture, Use Case Workflow & DB)
        # =====================================================================
        s5 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s5, slide_num=5)
        s5_anims = []
        add_header(s5, "05 · Design", "System Architecture, Workflow & Database Schema", s5_anims)

        arch_nodes = [
            ("1 · Browser UI", "Three.js + EN/TE/HI\n9 Pages & Auth Guard", C_GREEN),
            ("2 · FastAPI Core", "Pydantic Validation\nBearer RBAC + Middleware", C_GOLD),
            ("3 · ML & AI Layer", "cropRF.pkl + OOD\nOllama + Rule Fallback", C_CYAN),
            ("4 · Data Store", "MySQL 8.0 (Local 7 Tbls)\nVercel SQLite Fallback", C_GREEN_SOFT),
        ]
        node_objs = []
        for idx, (ntitle, nsub, ncol) in enumerate(arch_nodes):
            lx = 0.65 + idx * 3.12
            nc = add_card(s5, lx, 1.5, 2.66, 1.38, border_color=ncol, bg_color=C_CARD_DARK, accent_top=ncol)
            ntb = s5.shapes.add_textbox(Inches(lx + 0.14), Inches(1.68), Inches(2.38), Inches(1.08))
            ntf = ntb.text_frame
            ntf.word_wrap = True
            ntf.margin_left = ntf.margin_top = 0
            nr1 = ntf.paragraphs[0].add_run()
            nr1.text = ntitle
            nr1.font.name = FONT_MAIN
            nr1.font.size = Pt(14)
            nr1.font.bold = True
            nr1.font.color.rgb = ncol
            np2 = ntf.add_paragraph()
            np2.space_before = Pt(4)
            nr2 = np2.add_run()
            nr2.text = nsub
            nr2.font.name = FONT_MAIN
            nr2.font.size = Pt(11.5)
            nr2.font.color.rgb = C_WHITE
            node_objs.extend([nc, ntb])

            if idx < 3:
                arr = s5.shapes.add_textbox(Inches(lx + 2.68), Inches(1.92), Inches(0.42), Inches(0.45))
                ar = arr.text_frame.paragraphs[0]
                ar.alignment = PP_ALIGN.CENTER
                ar_r = ar.add_run()
                ar_r.text = "➔"
                ar_r.font.size = Pt(18)
                ar_r.font.bold = True
                ar_r.font.color.rgb = C_GOLD
                node_objs.append(arr)

        d1_c = add_card(s5, 0.65, 3.18, 5.86, 3.55, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GOLD)
        d1_t = add_bullets_box(
            s5, 0.88, 3.4, 5.4, 3.15,
            "Use-Case Workflow",
            [
                ("1. Authenticate:", "Farmer/Admin logs in → 7-day Bearer session stored."),
                ("2. Field Entry:", "Enter 7 parameters or click Load on any 22-crop row."),
                ("3. OOD Safety Check:", "Validates min/max bounds + IsolationForest cluster distance."),
                ("4. Plan & Sync:", "Best crop syncs to AI Crop Search → Ollama / fallback plan."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=13,
            space_after=9,
        )

        d2_c = add_card(s5, 6.82, 3.18, 5.86, 3.55, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        d2_t = add_bullets_box(
            s5, 7.05, 3.4, 5.4, 3.15,
            "Database Schema (7 Normalized Tables)",
            [
                ("users & sessions:", "Salted PBKDF2-SHA256 passwords + role & tokens."),
                ("crops (22 rows):", "Editable guides, water/pest notes & 7 ideal NPK targets."),
                ("predictions:", "User-scoped inputs, predicted crop, confidence & flags."),
                ("ai_consultations / crop_statuses / teams:", "Chatbot Q&A & advisories."),
            ],
            heading_color=C_CYAN,
            font_size=13,
            space_after=9,
        )

        plan.append((5, 3853, reg_anim(s5, [
            ("fade", [s5_anims[0][1]]),
            ("fade", node_objs),
            ("fly", [d1_c, d1_t]),
            ("fly", [d2_c, d2_t]),
        ])))

        # =====================================================================
        # SLIDE 6 — DEVELOPMENT (Coding | Workflow | Tools | Test Cases)
        # =====================================================================
        s6 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s6, slide_num=6)
        s6_anims = []
        add_header(s6, "06 · Development", "Coding Architecture, Tools Used & Test Cases", s6_anims)

        dev_l_c = add_card(s6, 0.65, 1.55, 6.05, 5.18, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        dev_l_t = add_bullets_box(
            s6, 0.88, 1.78, 5.6, 4.8,
            "Codebase Modules & Engineering Workflow",
            [
                ("ml/train_model.py:", "Benchmarks 6 models (80/20 split), fits Random Forest + OOD detector."),
                ("backend/ml_service.py:", "NumPy zero-pandas inference (<5 ms) + OOD threshold checks."),
                ("backend/ollama_service.py:", "Prompts qwen3:4b cleanly; fast cloud fallback on Vercel."),
                ("db/database.py + sqlite_fallback.py:", "Seamless local MySQL 8.0 & Vercel /tmp SQLite."),
                ("frontend/*.html & js/:", "Modular views, no-store cache headers & shared EN/TE/HI UI."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=13,
            space_after=10,
        )

        dev_rt_c = add_card(s6, 6.95, 1.55, 5.73, 2.38, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK, accent_top=C_GOLD)
        dev_rt_t = add_bullets_box(
            s6, 7.18, 1.75, 5.28, 2.05,
            "Tools & Platforms Used",
            [
                ("Core Tools:", "VS Code, Python 3.14, Git + GitHub CLI (gh), Node/Vercel CLI."),
                ("Libraries:", "FastAPI, Scikit-learn 1.9.0, Joblib, PyMySQL, Three.js, Matplotlib."),
                ("Runtime:", "MySQL 8.0.46, Ollama Local GPU (qwen3:4b), Vercel Python Lambda."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=12.8,
            space_after=7,
        )

        dev_rb_c = add_card(s6, 6.95, 4.15, 5.73, 2.58, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        dev_rb_t = add_bullets_box(
            s6, 7.18, 4.35, 5.28, 2.25,
            "Automated Test Cases & Verification",
            [
                ("Pytest Suite (13 / 13 PASSED):", "PBKDF2 auth, RBAC admin lock, user isolation, OOD & Ollama mocks."),
                ("JS Syntax Check:", "node --check passed across 4 JS + 9 inline HTML scripts."),
                ("Chrome CDP E2E & Vercel:", "Verified real typing, 22-crop load & live HTTPS /predict."),
            ],
            heading_color=C_CYAN,
            font_size=12.8,
            space_after=8,
        )

        plan.append((6, 3853, reg_anim(s6, [
            ("fade", [s6_anims[0][1]]),
            ("fly", [dev_l_c, dev_l_t]),
            ("fly", [dev_rt_c, dev_rt_t]),
            ("fly", [dev_rb_c, dev_rb_t]),
        ])))

        # =====================================================================
        # SLIDE 7 — PROJECT OUTCOME (Summary | Challenges | Improvements)
        # =====================================================================
        s7 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s7, slide_num=7)
        s7_anims = []
        add_header(s7, "07 · Project Outcome", "Model Benchmarks, Challenges & Improvements", s7_anims)

        chart_c = add_card(s7, 0.65, 1.55, 5.95, 5.18, border_color=C_BORDER, bg_color=C_CARD_DARK, accent_top=C_GREEN)
        chart_pic = s7.shapes.add_picture(str(bench_png), Inches(0.8), Inches(1.78), width=Inches(5.65))
        chart_note = add_bullets_box(
            s7, 0.88, 5.58, 5.5, 1.05,
            "Stability & Anomaly Findings",
            [
                ("±5% Noise:", "85.45% Top-1 stability · 97.18% Top-3 crop retention."),
                ("OOD Flagging:", "IsolationForest + Z-distance (1.20) catches unsafe mixes."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=12,
            space_after=4,
        )

        o1_c = add_card(s7, 6.85, 1.55, 5.83, 2.45, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GOLD)
        o1_t = add_bullets_box(
            s7, 7.08, 1.75, 5.38, 2.15,
            "Challenges Solved During Build",
            [
                ("Browser Asset Cache:", "Fixed cached null input bounds using no-store & selection guards."),
                ("Ollama Timeout & Cloud:", "Tuned qwen3:4b timeout/token limits & fast cloud fallback."),
                ("Vercel Lambda Bundle:", "Replaced pandas with NumPy & fixed FastAPI rewrite routing."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=12.6,
            space_after=6,
        )

        o2_c = add_card(s7, 6.85, 4.22, 5.83, 2.51, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        o2_t = add_bullets_box(
            s7, 7.08, 4.42, 5.38, 2.2,
            "Improvement Opportunities",
            [
                ("Managed Cloud MySQL:", "Connect Aiven / Railway MySQL in Vercel for durable global storage."),
                ("IoT & Weather Feeds:", "Stream live NPK sensor telemetry & regional IMD forecasts."),
                ("Cloud LLM Option:", "Add API key support (Groq/Gemini) alongside local Ollama."),
            ],
            heading_color=C_CYAN,
            font_size=12.6,
            space_after=6,
        )

        plan.append((7, 3853, reg_anim(s7, [
            ("fade", [s7_anims[0][1]]),
            ("fade", [chart_c, chart_pic, chart_note]),
            ("fly", [o1_c, o1_t]),
            ("fly", [o2_c, o2_t]),
        ])))

        # =====================================================================
        # SLIDE 8 — CONCLUSION (Solution Demo URLs | New Skills Learned)
        # =====================================================================
        s8 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s8, slide_num=8)
        s8_anims = []
        add_header(s8, "08 · Conclusion", "Live Deployment Links & Key Skills Learned", s8_anims)

        url_c = add_card(s8, 0.65, 1.58, 12.03, 2.02, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK, accent_top=C_GOLD)
        url_t = add_bullets_box(
            s8, 0.92, 1.78, 11.45, 1.72,
            "Solution Demo & Source URLs",
            [
                ("Live Production Web App (Vercel):", "https://cropsense-theta.vercel.app"),
                ("GitHub Source Repository:", "https://github.com/raghav240508/cropsense"),
                ("Local Full-Stack + Ollama Mode:", "http://127.0.0.1:8000  (MySQL 8.0.46 + qwen3:4b GPU LLM)"),
            ],
            heading_color=C_GOLD,
            font_size=14,
            space_after=6,
        )

        sk1_c = add_card(s8, 0.65, 3.86, 5.86, 2.86, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        sk1_t = add_bullets_box(
            s8, 0.88, 4.08, 5.4, 2.45,
            "AI & Data Science Skills Learned",
            [
                ("Model Selection:", "Benchmarking 6 classifiers with GridSearchCV & class-wise F1."),
                ("Robustness & Safety:", "Perturbation stability testing & IsolationForest OOD flags."),
                ("Local LLM Integration:", "Structured Ollama prompt engineering & deterministic fallbacks."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=13,
            space_after=8,
        )

        sk2_c = add_card(s8, 6.82, 3.86, 5.86, 2.86, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        sk2_t = add_bullets_box(
            s8, 7.05, 4.08, 5.4, 2.45,
            "Full-Stack & Cloud Skills Learned",
            [
                ("Backend Security:", "FastAPI REST design, PBKDF2 hashing, RBAC & MySQL 8.0 CRUD."),
                ("Interactive UX:", "Three.js 3D farm scenes, live Chrome CDP debugging & i18n."),
                ("Cloud DevOps:", "GitHub repo management, serverless SQLite & Vercel deployment."),
            ],
            heading_color=C_CYAN,
            font_size=13,
            space_after=8,
        )

        plan.append((8, 3853, reg_anim(s8, [
            ("fade", [s8_anims[0][1]]),
            ("fly", [url_c, url_t]),
            ("fly", [sk1_c, sk1_t]),
            ("fly", [sk2_c, sk2_t]),
        ])))

        # =====================================================================
        # SLIDE 9 — THANK YOU!
        # =====================================================================
        s9 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s9, slide_num=9)

        ty_card = add_card(s9, 1.3, 1.45, 10.73, 4.65, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GREEN)
        ty_tb = s9.shapes.add_textbox(Inches(1.75), Inches(2.05), Inches(9.83), Inches(3.6))
        ttf = ty_tb.text_frame
        ttf.word_wrap = True
        ttf.margin_left = ttf.margin_top = 0

        p1 = ttf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = "Thank You!"
        r1.font.name = FONT_MAIN
        r1.font.size = Pt(54)
        r1.font.bold = True
        r1.font.color.rgb = C_WHITE

        p2 = ttf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        p2.space_before = Pt(14)
        r2 = p2.add_run()
        r2.text = "CropSense AI · Precision Crop Recommendation & Agronomy Platform"
        r2.font.name = FONT_MAIN
        r2.font.size = Pt(18)
        r2.font.color.rgb = C_GOLD_SOFT

        p3 = ttf.add_paragraph()
        p3.alignment = PP_ALIGN.CENTER
        p3.space_before = Pt(22)
        r3 = p3.add_run()
        r3.text = "▸ Live App: https://cropsense-theta.vercel.app\n▸ GitHub: https://github.com/raghav240508/cropsense"
        r3.font.name = FONT_MONO
        r3.font.size = Pt(12.5)
        r3.font.bold = True
        r3.font.color.rgb = C_GREEN_SOFT

        p4 = ttf.add_paragraph()
        p4.alignment = PP_ALIGN.CENTER
        p4.space_before = Pt(16)
        r4 = p4.add_run()
        r4.text = "Questions & Live Demonstration Welcome"
        r4.font.name = FONT_MAIN
        r4.font.size = Pt(14)
        r4.font.color.rgb = C_MUTED

        plan.append((9, 3849, reg_anim(s9, [
            ("fade", [ty_card, ty_tb]),
        ])))

        OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(OUT_PPTX))
        return plan


def apply_powerpoint_animations_and_export(
    pptx_path: pathlib.Path,
    plan: list[tuple[int, int, list[tuple[str, list[int]]]]],
    preview_dir: pathlib.Path,
) -> None:
    """Apply PowerPoint transitions & staggered animations, save, and export slide PNGs."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    for old_png in preview_dir.glob("*.png"):
        old_png.unlink()

    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = app.Presentations.Open(str(pptx_path), WithWindow=False)
    try:
        for slide_idx, trans_effect, groups in plan:
            sl = pres.Slides(slide_idx)
            sl.SlideShowTransition.EntryEffect = trans_effect
            sl.SlideShowTransition.Duration = 0.5

            for group_i, (anim_kind, shape_indices) in enumerate(groups):
                eff_id = 10 if anim_kind == "fade" else 2
                for item_i, shape_idx in enumerate(shape_indices):
                    trigger = 3 if (item_i == 0 and group_i > 0) else 2
                    eff = sl.TimeLine.MainSequence.AddEffect(sl.Shapes(shape_idx), eff_id, 0, trigger)
                    if eff_id == 2:
                        try:
                            eff.EffectParameters.Direction = 1
                        except Exception:
                            pass
                    eff.Timing.Duration = 0.35
                    eff.Timing.TriggerDelayTime = 0.04 if item_i == 0 else 0.0

        pres.Save()

        for i in range(1, pres.Slides.Count + 1):
            out_png = preview_dir / f"slide_{i:02d}.png"
            pres.Slides(i).Export(str(out_png), "PNG", 1280, 720)
    finally:
        pres.Close()


if __name__ == "__main__":
    anim_plan = build_presentation()
    preview = pathlib.Path(r"C:\Users\pandi\.gemini\antigravity\brain\6e4a28d2-db1b-4e53-aa66-a5b64fca47fb\scratch\ppt_preview")
    apply_powerpoint_animations_and_export(OUT_PPTX, anim_plan, preview)
    print(f"PPTX CREATED: {OUT_PPTX} ({OUT_PPTX.stat().st_size} bytes)")
    for p in sorted(preview.glob("*.png")):
        print("PREVIEW:", p.name, p.stat().st_size)
