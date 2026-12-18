"""Öğrenciler için A4 Dikey (Portrait) Adım Adım Hesap Raporu PDF motoru (ReportLab)."""

from __future__ import annotations

import io
import textwrap
from typing import Any, Dict, List

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from core.constants import CONCRETE_GRADES, STEEL_GRADES
from core.drawing_ir import DrawingScene
from core.pdf_engine import _ensure_fonts, _safe_text
from core.tbdy_rules import ComplianceReport


def _wrap(text: str, width: int) -> List[str]:
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False) or [""]


def render_calculation_report_pdf(
    scene: DrawingScene,
    report: ComplianceReport,
    data: Dict[str, Any],
) -> bytes:
    """TBDY 2018 & TS 500 adım adım çözümlü A4 dikey öğrenci hesap raporu PDF üretir."""
    font_reg, font_bold, unicode_ok = _ensure_fonts()
    page_w, page_h = A4  # 210 mm x 297 mm

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(page_w, page_h))
    tb = scene.title_block
    c.setTitle(_safe_text(f"{tb.element_code} - Adım Adım Hesap Raporu", unicode_ok))
    c.setAuthor(_safe_text(tb.designer, unicode_ok))

    margin_x = 16 * mm
    usable_w = page_w - 2.0 * margin_x
    top_y = page_h - 16 * mm
    bottom_limit = 18 * mm
    page_num = 1

    def draw_footer(pno: int) -> None:
        c.setStrokeColorRGB(0.80, 0.84, 0.90)
        c.setLineWidth(0.5)
        c.line(margin_x, 14 * mm, page_w - margin_x, 14 * mm)
        c.setFillColorRGB(0.40, 0.45, 0.54)
        c.setFont(font_reg, 7.2)
        c.drawString(
            margin_x,
            10 * mm,
            _safe_text(f"{tb.project_name} | {tb.element_code} ({tb.element_type_tr}) | TBDY 2018 & TS 500", unicode_ok),
        )
        c.drawRightString(page_w - margin_x, 10 * mm, _safe_text(f"Sayfa {pno}", unicode_ok))

    def new_page() -> float:
        nonlocal page_num
        draw_footer(page_num)
        c.showPage()
        page_num += 1
        # Kısa devam başlığı
        c.setFillColorRGB(0.10, 0.15, 0.24)
        c.setFont(font_bold, 9.0)
        c.drawString(
            margin_x,
            top_y,
            _safe_text(f"{tb.element_code} — {tb.element_type_tr} | Adım Adım Hesap Raporu (Devam)", unicode_ok),
        )
        c.setStrokeColorRGB(0.75, 0.80, 0.88)
        c.setLineWidth(0.6)
        c.line(margin_x, top_y - 3 * mm, page_w - margin_x, top_y - 3 * mm)
        return top_y - 8 * mm

    # --- SAYFA 1 ÜST BAŞLIK BANDI ---
    banner_h = 26 * mm
    y = top_y - banner_h
    c.setFillColorRGB(0.08, 0.13, 0.22)
    c.roundRect(margin_x, y, usable_w, banner_h, 3 * mm, stroke=0, fill=1)

    c.setFillColorRGB(0.22, 0.74, 0.97)
    c.setFont(font_bold, 8.0)
    c.drawString(margin_x + 5 * mm, y + banner_h - 6.5 * mm, _safe_text("TBDY 2018 & TS 500 — ADIM ADIM HESAP RAPORU", unicode_ok))

    c.setFillColorRGB(1.0, 1.0, 1.0)
    c.setFont(font_bold, 13.0)
    c.drawString(margin_x + 5 * mm, y + banner_h - 13.5 * mm, _safe_text(f"{tb.element_code} — {tb.element_type_tr}", unicode_ok))

    c.setFillColorRGB(0.80, 0.86, 0.94)
    c.setFont(font_reg, 8.2)
    c.drawString(
        margin_x + 5 * mm,
        y + 5.0 * mm,
        _safe_text(f"Kesit: {tb.section_summary} | Tasarlayan: {tb.designer} | Tarih: {tb.date_str}", unicode_ok),
    )

    # Sağ üst genel sonuç rozeti
    badge_w = 34 * mm
    badge_h = 8.5 * mm
    bx = margin_x + usable_w - badge_w - 5 * mm
    by = y + banner_h - 13 * mm
    if report.overall_status.value == "FAIL":
        c.setFillColorRGB(0.78, 0.15, 0.15)
    elif report.overall_status.value == "WARN":
        c.setFillColorRGB(0.78, 0.50, 0.05)
    else:
        c.setFillColorRGB(0.05, 0.52, 0.36)
    c.roundRect(bx, by, badge_w, badge_h, 2 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1.0, 1.0, 1.0)
    c.setFont(font_bold, 8.0)
    c.drawCentredString(bx + badge_w / 2.0, by + 2.8 * mm, _safe_text(report.summary_tr, unicode_ok))

    y -= 6 * mm

    # --- BÖLÜM 1: MALZEME ÖZELLİKLERİ (TS 500 TABLO 3.2) ---
    concrete = CONCRETE_GRADES.get(tb.concrete_class.upper(), CONCRETE_GRADES["C30"])
    steel = STEEL_GRADES.get(tb.steel_class.upper(), STEEL_GRADES["B420C"])
    mat_h = 16 * mm
    y -= mat_h
    c.setFillColorRGB(0.96, 0.97, 0.99)
    c.setStrokeColorRGB(0.80, 0.84, 0.90)
    c.setLineWidth(0.6)
    c.roundRect(margin_x, y, usable_w, mat_h, 2 * mm, stroke=1, fill=1)

    c.setFillColorRGB(0.08, 0.13, 0.22)
    c.setFont(font_bold, 8.5)
    c.drawString(margin_x + 4 * mm, y + mat_h - 5.5 * mm, _safe_text("1. Malzeme ve Tasarım Parametreleri (TS 500 Tablo 3.2)", unicode_ok))
    c.setFont(font_reg, 8.0)
    c.drawString(
        margin_x + 4 * mm,
        y + 5.8 * mm,
        _safe_text(
            f"Beton: {concrete.name}  (fck = {concrete.fck:.0f} MPa,  fcd = {concrete.fcd:.1f} MPa,  fctd = {concrete.fctd:.2f} MPa,  Ec = {concrete.ec:.0f} MPa)",
            unicode_ok,
        ),
    )
    c.drawString(
        margin_x + 4 * mm,
        y + 1.8 * mm,
        _safe_text(
            f"Donatı: {steel.name}  (fyk = {steel.fyk:.0f} MPa,  fyd = {steel.fyd:.1f} MPa,  Es = {steel.es:.0f} MPa)  |  Özet: {report.pass_count} Uygun, {report.warn_count} Uyarı, {report.fail_count} İhlal",
            unicode_ok,
        ),
    )

    y -= 7 * mm
    c.setFillColorRGB(0.08, 0.13, 0.22)
    c.setFont(font_bold, 9.5)
    c.drawString(margin_x, y, _safe_text("2. Adım Adım Hesap ve Yönetmelik Kontrolleri", unicode_ok))
    y -= 4 * mm

    # --- BÖLÜM 2: ADIM ADIM ÇÖZÜM KARTLARI ---
    for idx, item in enumerate(report.items, start=1):
        formula_lines = _wrap(f"Formül: {item.formula}", 96) if item.formula else []
        step_lines: List[str] = []
        for s_idx, step_txt in enumerate(item.steps, start=1):
            wrapped = _wrap(f"{s_idx}) {step_txt}", 94)
            step_lines.extend(wrapped)
        res_lines = _wrap(f"Hesap: {item.actual}   |   Sınır: {item.limit}", 96)
        tip_lines = _wrap(f"Mühendislik Notu: {item.tip}", 96) if item.tip else []

        line_h = 3.8 * mm
        card_h = (
            8.5 * mm
            + len(formula_lines) * line_h
            + len(step_lines) * line_h
            + len(res_lines) * line_h
            + len(tip_lines) * line_h
            + 4.5 * mm
        )

        if y - card_h < bottom_limit:
            y = new_page()

        card_y = y - card_h
        c.setFillColorRGB(0.99, 0.995, 1.0)
        c.setStrokeColorRGB(0.82, 0.86, 0.92)
        c.setLineWidth(0.55)
        c.roundRect(margin_x, card_y, usable_w, card_h, 2 * mm, stroke=1, fill=1)

        # Sol durum şeridi
        if item.status.value == "FAIL":
            stripe_rgb = (0.80, 0.14, 0.14)
            status_tr = "İHLAL"
        elif item.status.value == "WARN":
            stripe_rgb = (0.78, 0.50, 0.04)
            status_tr = "UYARI"
        else:
            stripe_rgb = (0.04, 0.52, 0.36)
            status_tr = "UYGUN"

        c.setFillColorRGB(*stripe_rgb)
        c.rect(margin_x, card_y, 2.2 * mm, card_h, stroke=0, fill=1)

        cy = y - 5.2 * mm
        c.setFillColorRGB(0.08, 0.13, 0.22)
        c.setFont(font_bold, 8.6)
        c.drawString(margin_x + 4.5 * mm, cy, _safe_text(f"Adım {idx}: {item.title}", unicode_ok))

        c.setFillColorRGB(0.35, 0.42, 0.52)
        c.setFont(font_reg, 7.2)
        c.drawRightString(margin_x + usable_w - 20 * mm, cy, _safe_text(item.regulation_ref, unicode_ok))

        c.setFillColorRGB(*stripe_rgb)
        c.setFont(font_bold, 7.6)
        c.drawRightString(margin_x + usable_w - 4 * mm, cy, _safe_text(status_tr, unicode_ok))

        cy -= 4.6 * mm
        if formula_lines:
            c.setFillColorRGB(0.05, 0.30, 0.58)
            c.setFont(font_bold, 7.6)
            for fl in formula_lines:
                c.drawString(margin_x + 5.0 * mm, cy, _safe_text(fl, unicode_ok))
                cy -= line_h

        c.setFillColorRGB(0.15, 0.20, 0.28)
        c.setFont(font_reg, 7.6)
        for sl in step_lines:
            c.drawString(margin_x + 6.5 * mm, cy, _safe_text(sl, unicode_ok))
            cy -= line_h

        c.setFillColorRGB(0.08, 0.13, 0.22)
        c.setFont(font_bold, 7.6)
        for rl in res_lines:
            c.drawString(margin_x + 5.0 * mm, cy, _safe_text(rl, unicode_ok))
            cy -= line_h

        if tip_lines:
            c.setFillColorRGB(0.36, 0.42, 0.50)
            c.setFont(font_reg, 7.2)
            for tl in tip_lines:
                c.drawString(margin_x + 5.0 * mm, cy, _safe_text(tl, unicode_ok))
                cy -= line_h

        y = card_y - 3.2 * mm

    draw_footer(page_num)
    c.showPage()
    c.save()
    return buffer.getvalue()
