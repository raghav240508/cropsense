"""Generate the professional, animated CropSense PowerPoint deck (docs/CropSense_Presentation.pptx)."""

from __future__ import annotations

import json
import os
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
C_BG2 = RGBColor(0x0B, 0x1A, 0x14)
C_CARD = RGBColor(0x0F, 0x22, 0x1A)
C_CARD_DARK = RGBColor(0x0A, 0x17, 0x11)
C_BORDER = RGBColor(0x27, 0x52, 0x3E)
C_BORDER_GOLD = RGBColor(0x96, 0x67, 0x27)
C_GREEN = RGBColor(0x3D, 0xDC, 0x84)
C_GREEN_SOFT = RGBColor(0x8D, 0xF0, 0x8D)
C_GOLD = RGBColor(0xF5, 0xA6, 0x42)
C_GOLD_SOFT = RGBColor(0xFF, 0xD6, 0x8A)
C_CYAN = RGBColor(0x38, 0xBD, 0xF8)
C_CORAL = RGBColor(0xF8, 0x71, 0x71)
C_WHITE = RGBColor(0xF4, 0xF9, 0xF5)
C_MUTED = RGBColor(0xA6, 0xC2, 0xB2)

FONT_MAIN = "Segoe UI"
FONT_MONO = "Consolas"


def generate_charts(asset_dir: pathlib.Path, meta: dict) -> tuple[pathlib.Path, pathlib.Path]:
    """Render high-DPI dark-mode Matplotlib charts from real model_metadata.json."""
    asset_dir.mkdir(parents=True, exist_ok=True)

    # 1. Feature Importances Horizontal Bar Chart
    imps = meta.get("feature_importances", {})
    labels_map = {
        "rainfall": "Rainfall (mm)",
        "humidity": "Humidity (%)",
        "K": "Potassium (K)",
        "P": "Phosphorus (P)",
        "N": "Nitrogen (N)",
        "temperature": "Temp (°C)",
        "ph": "Soil pH",
    }
    ordered = sorted(imps.items(), key=lambda kv: kv[1])
    names = [labels_map.get(k, k) for k, _ in ordered]
    vals = [round(v * 100, 2) for _, v in ordered]
    colors = ["#526b60", "#4f866a", "#3da372", "#34bd7c", "#3ddc84", "#9be15d", "#f5a642"]

    fig, ax = plt.subplots(figsize=(6.2, 4.1), dpi=280)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#0c1c15")
    bars = ax.barh(names, vals, color=colors[: len(names)], height=0.58, edgecolor="none")
    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_width() + 0.55,
            bar.get_y() + bar.get_height() / 2,
            f"{v:.2f}%",
            va="center",
            ha="left",
            color="#f4f9f5",
            fontsize=10.5,
            fontweight="bold",
        )
    ax.set_xlim(0, max(vals) + 5.0)
    ax.tick_params(colors="#d4e8dc", labelsize=10.5)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#27523e")
    ax.xaxis.grid(True, linestyle="--", alpha=0.22, color="#7ca890")
    ax.set_axisbelow(True)
    ax.set_xlabel("Gini Feature Importance (%)", color="#a6c2b2", fontsize=10, labelpad=8)
    ax.set_title("Random Forest Feature Weights (cropRF.pkl)", color="#ffd68a", fontsize=11.5, fontweight="bold", pad=12)
    plt.tight_layout()
    imp_path = asset_dir / "chart_importances.png"
    plt.savefig(imp_path, dpi=280, transparent=True)
    plt.close(fig)

    # 2. 7-Axis Soil Profile Radar Chart for Hero Slide
    feats = ["N", "P", "K", "pH", "Temp", "Humidity", "Rainfall"]
    rice_vals = [0.64, 0.30, 0.21, 0.45, 0.50, 0.82, 0.78]
    field_vals = [0.72, 0.42, 0.35, 0.55, 0.58, 0.76, 0.85]
    angles = np.linspace(0, 2 * np.pi, len(feats), endpoint=False).tolist()
    angles += angles[:1]
    rice_vals += rice_vals[:1]
    field_vals += field_vals[:1]

    fig = plt.figure(figsize=(4.7, 4.5), dpi=280)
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
    ax.tick_params(axis="x", pad=12)
    ax.set_ylim(0, 1.0)
    ax.set_yticklabels([])
    ax.yaxis.grid(True, color="#27523e", linestyle="-", linewidth=0.8)
    ax.xaxis.grid(True, color="#27523e", linestyle="-", linewidth=0.8)
    ax.spines["polar"].set_color("#2f634b")
    leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False, fontsize=9.5)
    for t in leg.get_texts():
        t.set_color("#d7eadf")
    plt.tight_layout()
    radar_path = asset_dir / "chart_hero_radar.png"
    plt.savefig(radar_path, dpi=280, transparent=True)
    plt.close(fig)

    return imp_path, radar_path


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_bg(slide, slide_num: int | None = None, total: int = 10) -> None:
    """Apply dark background scaffold + top bar accent + subtle footer."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = C_BG

    # Top sleek accent bar (left emerald + right gold)
    bar_l = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(9.2), Inches(0.06))
    bar_l.fill.solid()
    bar_l.fill.fore_color.rgb = C_GREEN
    bar_l.line.fill.background()

    bar_r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.2), Inches(0), Inches(4.133), Inches(0.06))
    bar_r.fill.solid()
    bar_r.fill.fore_color.rgb = C_GOLD
    bar_r.line.fill.background()

    if slide_num is not None:
        ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.02), Inches(8.5), Inches(0.32))
        tf = ft.text_frame
        tf.margin_left = tf.margin_top = 0
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = "CROPSENSE AI  ·  FASTAPI · SCIKIT-LEARN · THREE.JS · MYSQL 8.0"
        r.font.name = FONT_MONO
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x6D, 0x8C, 0x7B)

        pg = slide.shapes.add_textbox(Inches(11.3), Inches(7.02), Inches(1.4), Inches(0.32))
        ptf = pg.text_frame
        ptf.margin_right = ptf.margin_top = 0
        pp = ptf.paragraphs[0]
        pp.alignment = PP_ALIGN.RIGHT
        pr = pp.add_run()
        pr.text = f"{slide_num:02d} / {total:02d}"
        pr.font.name = FONT_MONO
        pr.font.size = Pt(10)
        pr.font.bold = True
        pr.font.color.rgb = C_GOLD_SOFT


def add_header(slide, kicker: str, title: str, anim_shapes: list) -> None:
    """Create unified top section badge + crisp slide headline."""
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.35), Inches(3.2), Inches(0.34))
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(0x13, 0x2F, 0x22)
    pill.line.color.rgb = C_GREEN
    pill.line.width = Pt(1)
    ptf = pill.text_frame
    ptf.word_wrap = False
    ptf.margin_left = Inches(0.14)
    ptf.margin_top = ptf.margin_bottom = 0
    p = ptf.paragraphs[0]
    r = p.add_run()
    r.text = kicker.upper()
    r.font.name = FONT_MONO
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = C_GREEN_SOFT

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.75), Inches(12.0), Inches(0.62))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = 0
    tp = tf.paragraphs[0]
    tr = tp.add_run()
    tr.text = title
    tr.font.name = FONT_MAIN
    tr.font.size = Pt(28)
    tr.font.bold = True
    tr.font.color.rgb = C_WHITE
    anim_shapes.append(("fade", tb))


_CARD_STRIPS: dict[int, object] = {}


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
    card.adjustments[0] = 0.06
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
    font_size: float = 14,
):
    """Add crisp styled heading + bold-lead bullets inside a card."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = 0

    hp = tf.paragraphs[0]
    hp.space_after = Pt(10)
    hr = hp.add_run()
    hr.text = heading
    hr.font.name = FONT_MAIN
    hr.font.size = Pt(16.5)
    hr.font.bold = True
    hr.font.color.rgb = heading_color

    for lead, body in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(8)
        p.line_spacing = 1.18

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
    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = 0

    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = value
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = val_color

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(12.5)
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
        imp_png, radar_png = generate_charts(pathlib.Path(tmp), meta)
        prs = new_deck()
        # Track animations grouped by card/element batch so shapes inside the same card animate together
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
        # SLIDE 1 — HERO TITLE SLIDE
        # =====================================================================
        s1 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s1, slide_num=1)

        pill1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.85), Inches(4.55), Inches(0.38))
        pill1.adjustments[0] = 0.5
        pill1.fill.solid()
        pill1.fill.fore_color.rgb = RGBColor(0x13, 0x33, 0x24)
        pill1.line.color.rgb = C_GREEN
        p1tf = pill1.text_frame
        p1tf.margin_left = Inches(0.16)
        p1p = p1tf.paragraphs[0]
        p1r = p1p.add_run()
        p1r.text = "PRECISION AGRICULTURE · AI + 3D + MYSQL 8.0"
        p1r.font.name = FONT_MONO
        p1r.font.size = Pt(10.5)
        p1r.font.bold = True
        p1r.font.color.rgb = C_GREEN_SOFT

        h_box = s1.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(7.3), Inches(2.5))
        htf = h_box.text_frame
        htf.word_wrap = True
        htf.margin_left = htf.margin_top = 0
        hp = htf.paragraphs[0]
        hr = hp.add_run()
        hr.text = "CropSense AI"
        hr.font.name = FONT_MAIN
        hr.font.size = Pt(52)
        hr.font.bold = True
        hr.font.color.rgb = C_WHITE

        sp = htf.add_paragraph()
        sp.space_before = Pt(8)
        sr = sp.add_run()
        sr.text = "Smart Crop Recommendation, 3D Field Simulation & Real-Time Agronomy Platform"
        sr.font.name = FONT_MAIN
        sr.font.size = Pt(20)
        sr.font.color.rgb = C_GOLD_SOFT

        sp2 = htf.add_paragraph()
        sp2.space_before = Pt(10)
        sr2 = sp2.add_run()
        sr2.text = "Random Forest Inference · Interactive Cultivation Blueprint · Full EN / తెలుగు / हिन्दी UX"
        sr2.font.name = FONT_MAIN
        sr2.font.size = Pt(13)
        sr2.font.color.rgb = C_MUTED

        k1_c, k1_t = add_kpi_tile(s1, 0.75, 4.55, 2.32, 1.55, "99.55%", "ML Accuracy", "Random Forest · 5-Fold CV", C_GREEN, C_BORDER)
        k2_c, k2_t = add_kpi_tile(s1, 3.28, 4.55, 2.32, 1.55, "22 Crops", "Best-3 Predictions", "7 Soil & Weather Inputs", C_GOLD, C_BORDER_GOLD)
        k3_c, k3_t = add_kpi_tile(s1, 5.81, 4.55, 2.32, 1.55, "MySQL 8.0", "Live 7-Table DB", "Per-User & Admin Sync", C_CYAN, C_BORDER)

        hero_card = add_card(s1, 8.45, 0.95, 4.25, 5.15, border_color=C_BORDER, bg_color=C_CARD_DARK, accent_top=C_GOLD)
        hero_pic = s1.shapes.add_picture(str(radar_png), Inches(8.62), Inches(1.22), width=Inches(3.92))
        cap = s1.shapes.add_textbox(Inches(8.65), Inches(5.45), Inches(3.85), Inches(0.5))
        ctf = cap.text_frame
        cp = ctf.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = "7-Axis Soil Fit vs Crop Target Profile"
        cr.font.name = FONT_MONO
        cr.font.size = Pt(10)
        cr.font.color.rgb = C_MUTED

        plan.append((1, 3849, reg_anim(s1, [
            ("fade", [h_box]),
            ("fly", [k1_c, k1_t]),
            ("fly", [k2_c, k2_t]),
            ("fly", [k3_c, k3_t]),
            ("fade", [hero_card, hero_pic, cap]),
        ])))

        # =====================================================================
        # SLIDE 2 — PROBLEM & SOLUTION
        # =====================================================================
        s2 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s2, slide_num=2)
        s2_anims = []
        add_header(s2, "01 · Motivation", "Why Traditional Farming Fails & How CropSense Solves It", s2_anims)

        c_prob = add_card(s2, 0.65, 1.65, 5.8, 4.95, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GOLD)
        t_prob = add_bullets_box(
            s2, 0.92, 1.95, 5.25, 4.4,
            "THE AGRICULTURAL GAP",
            [
                ("Static Guesswork:", "Legacy crop habits ignore rapid shifts in soil NPK, pH, and rainfall."),
                ("Missing Prescriptions:", "Generic advice lacks exact Urea, DAP, MOP, or lime kg/ha doses."),
                ("Language Barriers:", "English-only agronomy tools exclude regional Telugu & Hindi farmers."),
                ("Disconnected Updates:", "Static pamphlets cannot push live advisories or crop target updates."),
            ],
            heading_color=C_GOLD,
            font_size=14.5,
        )

        c_sol = add_card(s2, 6.85, 1.65, 5.83, 4.95, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        t_sol = add_bullets_box(
            s2, 7.12, 1.95, 5.28, 4.4,
            "CROPSENSE PRECISION SOLUTION",
            [
                ("Best-3 ML Engine:", "Predicts optimal crops at 99.55% accuracy with safety bound checks."),
                ("Actionable Fertilizer Math:", "Live AI Concierge calculates Urea, DAP, MOP & pH amendments."),
                ("One-Click EN / తె / हि:", "Header selector translates all 9 pages & AI replies instantly."),
                ("Live Admin-to-Farmer Sync:", "Admin crop updates commit to MySQL 8.0 and sync to farmers live."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=14.5,
        )

        plan.append((2, 3853, reg_anim(s2, [
            ("fade", [s2_anims[0][1]]),
            ("fly", [c_prob, t_prob]),
            ("fly", [c_sol, t_sol]),
        ])))

        # =====================================================================
        # SLIDE 3 — 4-TIER SYSTEM ARCHITECTURE
        # =====================================================================
        s3 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s3, slide_num=3)
        s3_anims = []
        add_header(s3, "02 · Architecture", "4-Tier Full-Stack Architecture", s3_anims)

        tiers = [
            ("TIER 1", "3D Multi-Page UI", C_GREEN, [
                ("Frontend:", "9 dedicated HTML5 + CSS3 + ES6 pages"),
                ("3D WebGL:", "Three.js tree hero & 22-crop diorama"),
                ("Navigation:", "Unified 4-link navbar + Voice input"),
                ("i18n:", "Global DOM translator (EN / TE / HI)"),
            ]),
            ("TIER 2", "FastAPI REST API", C_GOLD, [
                ("Server:", "FastAPI + Uvicorn ASGI on :8000"),
                ("Validation:", "Strict Pydantic v2 request models"),
                ("Auth & RBAC:", "Bearer sessions (Farmer vs Admin)"),
                ("AI Engine:", "/api/ai-ask agronomy endpoint"),
            ]),
            ("TIER 3", "ML Inference Core", C_CYAN, [
                ("Classifier:", "GridSearchCV RandomForest (cropRF.pkl)"),
                ("Outputs:", "Top-3 ranked crops + probabilities"),
                ("Guardrails:", "Out-of-bounds & <60% confidence check"),
                ("Metadata:", "Feature bounds & importance scores"),
            ]),
            ("TIER 4", "MySQL 8.0 Storage", C_GREEN_SOFT, [
                ("Database:", "cropsense_db (InnoDB, utf8mb4)"),
                ("7 Tables:", "users, sessions, crops, predictions, AI logs"),
                ("Security:", "Salted PBKDF2-HMAC-SHA256 hashes"),
                ("Isolation:", "Per-user query scoping & admin audit"),
            ]),
        ]

        s3_specs = [("fade", [s3_anims[0][1]])]
        for idx, (tag, head, col, items) in enumerate(tiers):
            left = 0.65 + idx * 3.07
            c = add_card(s3, left, 1.65, 2.86, 4.95, border_color=C_BORDER, bg_color=C_CARD, accent_top=col)
            pill = s3.shapes.add_textbox(Inches(left + 0.18), Inches(1.86), Inches(2.5), Inches(0.28))
            ptf = pill.text_frame
            ptf.margin_left = ptf.margin_top = 0
            pr = ptf.paragraphs[0].add_run()
            pr.text = tag
            pr.font.name = FONT_MONO
            pr.font.size = Pt(10.5)
            pr.font.bold = True
            pr.font.color.rgb = col
            tb = add_bullets_box(s3, left + 0.16, 2.22, 2.54, 4.15, head, items, heading_color=C_WHITE, font_size=12.5)
            s3_specs.append(("fly", [c, pill, tb]))

        plan.append((3, 2819, reg_anim(s3, s3_specs)))

        # =====================================================================
        # SLIDE 4 — END-TO-END WORKFLOW (6 STEPS)
        # =====================================================================
        s4 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s4, slide_num=4)
        s4_anims = []
        add_header(s4, "03 · User & Data Flow", "End-to-End Platform Workflow", s4_anims)

        steps = [
            ("01", "3D Home Discovery (/)", "Scroll Seed → Rain → Tree journey & pick EN / తెలుగు / हिन्दी in header.", C_GREEN),
            ("02", "Role Auth Gate (/login)", "Sign in as Farmer or Admin via PBKDF2 MySQL session tokens.", C_GOLD),
            ("03", "7 Field Inputs", "Enter N, P, K, pH (0–14), Temp (0–100°C), Humidity & Rain via sliders or Voice.", C_GREEN),
            ("04", "Best-3 Prediction", "cropRF.pkl predicts Top-3 crops, grows 3D plant, renders 7-axis radar & saves to DB.", C_CYAN),
            ("05", "AI Plan & Concierge", "View 5 growth stages, AgTech ROI, procurement kit & fertilizer math via /api/ai-ask.", C_GOLD),
            ("06", "Dashboards & Admin", "Isolated Farmer activity log (/dashboard) + 4-page Admin Suite (/admin*).", C_GREEN_SOFT),
        ]

        s4_specs = [("fade", [s4_anims[0][1]])]
        for idx, (num, stitle, desc, col) in enumerate(steps):
            row, col_i = divmod(idx, 3)
            left = 0.65 + col_i * 4.08
            top = 1.65 + row * 2.58
            c = add_card(s4, left, top, 3.86, 2.28, border_color=C_BORDER, bg_color=C_CARD, accent_top=col)
            badge = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left + 0.22), Inches(top + 0.24), Inches(0.58), Inches(0.36))
            badge.adjustments[0] = 0.35
            badge.fill.solid()
            badge.fill.fore_color.rgb = col
            badge.line.fill.background()
            btf = badge.text_frame
            btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
            bp = btf.paragraphs[0]
            bp.alignment = PP_ALIGN.CENTER
            br = bp.add_run()
            br.text = num
            br.font.name = FONT_MONO
            br.font.size = Pt(12)
            br.font.bold = True
            br.font.color.rgb = RGBColor(0x06, 0x11, 0x0B)

            tb = s4.shapes.add_textbox(Inches(left + 0.92), Inches(top + 0.24), Inches(2.74), Inches(1.82))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_top = 0
            p1 = tf.paragraphs[0]
            r1 = p1.add_run()
            r1.text = stitle
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(15)
            r1.font.bold = True
            r1.font.color.rgb = C_WHITE

            p2 = tf.add_paragraph()
            p2.space_before = Pt(6)
            p2.line_spacing = 1.2
            r2 = p2.add_run()
            r2.text = desc
            r2.font.name = FONT_MAIN
            r2.font.size = Pt(12.5)
            r2.font.color.rgb = C_MUTED
            s4_specs.append(("fly", [c, badge, tb]))

        plan.append((4, 3853, reg_anim(s4, s4_specs)))

        # =====================================================================
        # SLIDE 5 — MACHINE LEARNING MODEL PERFORMANCE
        # =====================================================================
        s5 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s5, slide_num=5)
        s5_anims = []
        add_header(s5, "04 · Machine Learning", "Random Forest Engine & Feature Intelligence", s5_anims)

        chart_card = add_card(s5, 0.65, 1.65, 6.75, 5.05, border_color=C_BORDER, bg_color=C_CARD_DARK, accent_top=C_GREEN)
        chart_pic = s5.shapes.add_picture(str(imp_png), Inches(0.82), Inches(2.04), width=Inches(6.42))

        t1_c, t1_t = add_kpi_tile(s5, 7.65, 1.65, 2.42, 1.48, "99.55%", "Test Accuracy", "80/20 Stratified Split", C_GREEN, C_BORDER)
        t2_c, t2_t = add_kpi_tile(s5, 10.26, 1.65, 2.42, 1.48, "99.60%", "5-Fold CV", "GridSearchCV Tuned", C_GOLD, C_BORDER_GOLD)

        ml_card = add_card(s5, 7.65, 3.35, 5.03, 3.35, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GOLD)
        ml_tb = add_bullets_box(
            s5, 7.9, 3.58, 4.55, 2.95,
            "Model Architecture & Guardrails",
            [
                ("Dataset:", "2,200 agricultural samples across 22 balanced crops."),
                ("Hyperparameters:", "100 decision trees · max_depth=10 · min_samples_split=5."),
                ("Range Guard:", "Flags inputs outside trained min/max bounds clearly."),
                ("Low-Confidence Guard:", "Warns below 60% certainty and surfaces Top-3 alternatives."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=13,
        )

        plan.append((5, 3849, reg_anim(s5, [
            ("fade", [s5_anims[0][1]]),
            ("fade", [chart_card, chart_pic]),
            ("fly", [t1_c, t1_t, t2_c, t2_t]),
            ("fly", [ml_card, ml_tb]),
        ])))

        # =====================================================================
        # SLIDE 6 — TECH STACK (4 CLEAN QUADRANTS)
        # =====================================================================
        s6 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s6, slide_num=6)
        s6_anims = []
        add_header(s6, "05 · Technology Stack", "Modern Full-Stack & Data Tooling", s6_anims)

        quads = [
            ("FRONTEND & 3D GRAPHICS", C_GREEN, [
                ("HTML5 / CSS3:", "9 modular views & Windows desktop UI"),
                ("Vanilla ES6 JS:", "Zero framework bloat · shared modules"),
                ("Three.js r128:", "WebGL tree, rain & 22-crop diorama"),
                ("Speech & i18n:", "Voice fill + EN / తెలుగు / हिन्दी UX"),
            ]),
            ("BACKEND & AI SERVICE", C_GOLD, [
                ("FastAPI + Uvicorn:", "Async Python REST API on port 8000"),
                ("Pydantic v2:", "Typed schemas for ML & Admin edits"),
                ("Concierge Core:", "NPK dosages & live crop comparison"),
                ("Cache Control:", "no-store real-time Admin sync"),
            ]),
            ("MACHINE LEARNING", C_CYAN, [
                ("Scikit-Learn 1.9:", "RandomForest + GridSearchCV model"),
                ("Pandas & NumPy:", "Ordered features & Top-3 sorting"),
                ("Joblib Cache:", "cropRF.pkl + model_metadata.json"),
                ("Live Sandbox:", "Admin /predict testing (non-DB)"),
            ]),
            ("DATABASE, SECURITY & QA", C_GREEN_SOFT, [
                ("MySQL 8.0.46:", "7 InnoDB tables via PyMySQL + .env"),
                ("Security:", "PBKDF2 hashes & Bearer tokens"),
                ("pytest Suite:", "API, RBAC, isolation & schema tests"),
                ("Chrome CDP:", "Live browser E2E · 0 console errors"),
            ]),
        ]

        s6_specs = [("fade", [s6_anims[0][1]])]
        for idx, (qtitle, col, items) in enumerate(quads):
            row, col_i = divmod(idx, 2)
            left = 0.65 + col_i * 6.18
            top = 1.62 + row * 2.65
            c = add_card(s6, left, top, 5.86, 2.42, border_color=C_BORDER, bg_color=C_CARD, accent_top=col)
            tb = add_bullets_box(s6, left + 0.24, top + 0.20, 5.38, 2.08, qtitle, items, heading_color=col, font_size=12.5)
            s6_specs.append(("fly", [c, tb]))

        plan.append((6, 3855, reg_anim(s6, s6_specs)))

        # =====================================================================
        # SLIDE 7 — MYSQL 8.0 SCHEMA & SECURITY ISOLATION
        # =====================================================================
        s7 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s7, slide_num=7)
        s7_anims = []
        add_header(s7, "06 · Database & Security", "MySQL 8.0 Persistence & Multi-User Isolation", s7_anims)

        db_card = add_card(s7, 0.65, 1.65, 7.35, 5.0, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        db_tb = add_bullets_box(
            s7, 0.92, 1.88, 6.8, 4.6,
            "7 NORMALIZED TABLES IN cropsense_db (InnoDB · utf8mb4)",
            [
                ("users:", "Salted PBKDF2 accounts, roles (farmer/admin), region & preferred language."),
                ("sessions:", "7-day persistent Bearer tokens linked via foreign key cascade."),
                ("crops:", "Master agronomy guides & 7 ideal NPK/weather benchmarks for 22 crops."),
                ("predictions:", "Field readings, predicted crop, confidence & Top-3 alternatives JSON."),
                ("crop_statuses:", "Regional crop health advisories published by Admins."),
                ("teams & ai_consultations:", "Agronomy field units and saved AI Concierge Q&A logs."),
            ],
            heading_color=C_CYAN,
            font_size=13.2,
        )

        sec_card = add_card(s7, 8.28, 1.65, 4.4, 5.0, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK, accent_top=C_GOLD)
        sec_tb = add_bullets_box(
            s7, 8.54, 1.88, 3.88, 4.6,
            "SECURITY & PRIVACY",
            [
                ("Role Guardrails:", "require_admin() blocks Farmer edits with HTTP 403."),
                ("Strict Data Isolation:", "_resolve_history_email() scopes API queries to caller."),
                ("Email-Keyed Browser:", "User field states stay separated per login account."),
                ("Safe Reseeding:", "INSERT IGNORE protects custom Admin edits on init."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=13.5,
        )

        plan.append((7, 2819, reg_anim(s7, [
            ("fade", [s7_anims[0][1]]),
            ("fly", [db_card, db_tb]),
            ("fly", [sec_card, sec_tb]),
        ])))

        # =====================================================================
        # SLIDE 8 — AI CROP SEARCH, CONCIERGE & MULTILINGUAL UX
        # =====================================================================
        s8 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s8, slide_num=8)
        s8_anims = []
        add_header(s8, "07 · Farmer Intelligence", "AI Cultivation Blueprint, Concierge & Full Localization", s8_anims)

        f1_c = add_card(s8, 0.65, 1.65, 3.86, 4.95, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        f1_t = add_bullets_box(
            s8, 0.88, 1.9, 3.4, 4.5,
            "Cultivation & What-If",
            [
                ("5 Growth Stages:", "Land prep, sowing, irrigation, IPM defense & harvest."),
                ("Modern AgTech:", "Drone sprays, IoT moisture sensors & ROI metrics."),
                ("Procurement Kit:", "Interactive checklist mapped to soil deficits."),
                ("Rainfall Simulator:", "Live slider tests crop shifts across rain levels."),
            ],
            heading_color=C_GREEN_SOFT,
            font_size=13,
        )

        f2_c = add_card(s8, 4.73, 1.65, 3.86, 4.95, border_color=C_BORDER_GOLD, bg_color=C_CARD, accent_top=C_GOLD)
        f2_t = add_bullets_box(
            s8, 4.96, 1.9, 3.4, 4.5,
            "AI Concierge (/api/ai-ask)",
            [
                ("Zero External Failures:", "100% server-side engine with zero API key errors."),
                ("Exact NPK Math:", "Computes kg/ha Urea, DAP & MOP from ideal gaps."),
                ("pH Correction:", "Recommends Lime (<5.6) or Gypsum (>7.8) doses."),
                ("ML + MySQL Grounded:", "Compares crops using live MySQL & cropRF.pkl."),
            ],
            heading_color=C_GOLD_SOFT,
            font_size=13,
        )

        f3_c = add_card(s8, 8.81, 1.65, 3.87, 4.95, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_CYAN)
        f3_t = add_bullets_box(
            s8, 9.04, 1.9, 3.4, 4.5,
            "One-Header Localization",
            [
                ("Single Switcher:", "Header dropdown controls English, తెలుగు & हिन्दी."),
                ("Site-Wide Coverage:", "Translates all 9 pages, forms, cards & dashboards."),
                ("DOM Observer:", "i18n.js translates dynamic tables & AI answers live."),
                ("Native Crop Names:", "Maps all 22 crops cleanly across all 3 scripts."),
            ],
            heading_color=C_CYAN,
            font_size=13,
        )

        plan.append((8, 3849, reg_anim(s8, [
            ("fade", [s8_anims[0][1]]),
            ("fly", [f1_c, f1_t]),
            ("fly", [f2_c, f2_t]),
            ("fly", [f3_c, f3_t]),
        ])))

        # =====================================================================
        # SLIDE 9 — ADMIN SUITE & LIVE FARMER SYNC
        # =====================================================================
        s9 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s9, slide_num=9)
        s9_anims = []
        add_header(s9, "08 · Admin Operations", "Dedicated 4-Page Admin Suite & Live Sync", s9_anims)

        adm_cards = [
            ("/admin", "Overview Hub", "MySQL KPIs, advisory & team publisher, cross-user audit tables.", C_GOLD),
            ("/admin-ml", "ML Model Console", "Hyperparameters, bounds, Gini weights & non-DB prediction sandbox.", C_GREEN),
            ("/admin-api", "API & Condition", "Live MySQL latency, 7 table row counts & endpoint HTTP pinger.", C_CYAN),
            ("/admin-crops", "22-Crop Editor", "Edit guides, tech category & 7 ideal targets with live preview.", C_GREEN_SOFT),
        ]

        s9_specs = [("fade", [s9_anims[0][1]])]
        for idx, (route, name, desc, col) in enumerate(adm_cards):
            left = 0.65 + idx * 3.07
            c = add_card(s9, left, 1.65, 2.86, 2.75, border_color=C_BORDER, bg_color=C_CARD, accent_top=col)
            tb = s9.shapes.add_textbox(Inches(left + 0.18), Inches(1.88), Inches(2.5), Inches(2.35))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_top = 0

            pr = tf.paragraphs[0].add_run()
            pr.text = route
            pr.font.name = FONT_MONO
            pr.font.size = Pt(11.5)
            pr.font.bold = True
            pr.font.color.rgb = col

            p2 = tf.add_paragraph()
            p2.space_before = Pt(6)
            r2 = p2.add_run()
            r2.text = name
            r2.font.name = FONT_MAIN
            r2.font.size = Pt(16)
            r2.font.bold = True
            r2.font.color.rgb = C_WHITE

            p3 = tf.add_paragraph()
            p3.space_before = Pt(6)
            p3.line_spacing = 1.2
            r3 = p3.add_run()
            r3.text = desc
            r3.font.name = FONT_MAIN
            r3.font.size = Pt(12.5)
            r3.font.color.rgb = C_MUTED
            s9_specs.append(("fly", [c, tb]))

        sync_banner = add_card(s9, 0.65, 4.72, 12.03, 1.92, border_color=C_BORDER_GOLD, bg_color=C_CARD_DARK, accent_top=C_GOLD)
        sync_tb = add_bullets_box(
            s9, 0.95, 4.92, 11.4, 1.55,
            "ZERO-LAG ADMIN → MYSQL → FARMER PROPAGATION",
            [
                ("Instant Persistence:", "Admin edits via PUT /api/admin/crops/{crop} update MySQL 8.0 immediately."),
                ("Live Hydration:", "Farmer pages pull fresh /api/crops with Cache-Control: no-store via syncLiveCrops() — immediately updating Cultivation Stages, Radar Targets, Soil Delta & Concierge guidance."),
            ],
            heading_color=C_GOLD,
            font_size=13.5,
        )
        s9_specs.append(("fade", [sync_banner, sync_tb]))
        plan.append((9, 3853, reg_anim(s9, s9_specs)))

        # =====================================================================
        # SLIDE 10 — VERIFICATION & CONCLUSION
        # =====================================================================
        s10 = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(s10, slide_num=10)
        s10_anims = []
        add_header(s10, "09 · Verification & Closing", "Production Quality Verification & Impact", s10_anims)

        v1_c, v1_t = add_kpi_tile(s10, 0.65, 1.72, 3.86, 1.75, "11 / 11 Passed", "Pytest API & RBAC Suite", "ML, MySQL isolation, EN/TE/HI AI ask & Admin edits", C_GREEN, C_BORDER)
        v2_c, v2_t = add_kpi_tile(s10, 4.73, 1.72, 3.86, 1.75, "0 Errors", "JS & HTML Validation", "node --check passed across all 4 JS & 9 HTML files", C_GOLD, C_BORDER_GOLD)
        v3_c, v3_t = add_kpi_tile(s10, 8.81, 1.72, 3.87, 1.75, "Live Verified", "Chrome CDP + MySQL 8.0", "Full multi-user, language & crop sync flow verified", C_CYAN, C_BORDER)

        close_card = add_card(s10, 0.65, 3.82, 12.03, 2.75, border_color=C_BORDER, bg_color=C_CARD, accent_top=C_GREEN)
        close_tb = s10.shapes.add_textbox(Inches(1.0), Inches(4.12), Inches(11.33), Inches(2.2))
        ctf = close_tb.text_frame
        ctf.word_wrap = True
        ctf.margin_left = ctf.margin_top = 0

        cp1 = ctf.paragraphs[0]
        cp1.alignment = PP_ALIGN.CENTER
        cr1 = cp1.add_run()
        cr1.text = "Thank You · Questions & Live Demo"
        cr1.font.name = FONT_MAIN
        cr1.font.size = Pt(30)
        cr1.font.bold = True
        cr1.font.color.rgb = C_WHITE

        cp2 = ctf.add_paragraph()
        cp2.alignment = PP_ALIGN.CENTER
        cp2.space_before = Pt(10)
        cr2 = cp2.add_run()
        cr2.text = "CropSense empowers farmers with explainable ML intelligence, exact soil prescriptions, and native-language simplicity — backed by MySQL 8.0 and a real-time Admin Suite."
        cr2.font.name = FONT_MAIN
        cr2.font.size = Pt(14.5)
        cr2.font.color.rgb = C_MUTED

        cp3 = ctf.add_paragraph()
        cp3.alignment = PP_ALIGN.CENTER
        cp3.space_before = Pt(14)
        cr3 = cp3.add_run()
        cr3.text = "LOCAL SERVER: http://127.0.0.1:8000   |   DATABASE: MySQL 8.0.46 (cropsense_db)"
        cr3.font.name = FONT_MONO
        cr3.font.size = Pt(11.5)
        cr3.font.bold = True
        cr3.font.color.rgb = C_GOLD_SOFT

        plan.append((10, 3849, reg_anim(s10, [
            ("fade", [s10_anims[0][1]]),
            ("fly", [v1_c, v1_t]),
            ("fly", [v2_c, v2_t]),
            ("fly", [v3_c, v3_t]),
            ("fade", [close_card, close_tb]),
        ])))

        OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(OUT_PPTX))
        return plan


def apply_powerpoint_animations_and_export(
    pptx_path: pathlib.Path,
    plan: list[tuple[int, int, list[tuple[str, list[int]]]]],
    preview_dir: pathlib.Path,
) -> None:
    """Apply PowerPoint-native transitions & staggered timeline entrance animations, save, and export PNGs."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = app.Presentations.Open(str(pptx_path), WithWindow=False)
    try:
        for slide_idx, trans_effect, groups in plan:
            sl = pres.Slides(slide_idx)
            sl.SlideShowTransition.EntryEffect = trans_effect
            sl.SlideShowTransition.Duration = 0.55

            for group_i, (anim_kind, shape_indices) in enumerate(groups):
                # msoAnimEffectFade = 10, msoAnimEffectFly = 2
                eff_id = 10 if anim_kind == "fade" else 2
                for item_i, shape_idx in enumerate(shape_indices):
                    # First shape in first group starts WithPrevious (2); first shape of subsequent groups waits AfterPrevious (3);
                    # all sibling shapes within the same card group animate WithPrevious (2) together!
                    trigger = 3 if (item_i == 0 and group_i > 0) else 2
                    eff = sl.TimeLine.MainSequence.AddEffect(sl.Shapes(shape_idx), eff_id, 0, trigger)
                    if eff_id == 2:
                        try:
                            eff.EffectParameters.Direction = 1  # From Bottom
                        except Exception:
                            pass
                    eff.Timing.Duration = 0.36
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
