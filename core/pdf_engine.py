"""A4 Yatay (Landscape) vektörel PDF pafta ve mühendislik anteti motoru (ReportLab)."""

from __future__ import annotations

import io
import math
from pathlib import Path
from typing import Tuple

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from core.constants import CAD_LAYERS, LayerName, STANDARD_SCALES
from core.drawing_ir import (
    Arc,
    AxisMarker,
    Circle,
    Dimension,
    DrawingScene,
    Leader,
    Line,
    Polyline,
    Text,
    decompose_dimension,
)

_FONT_CACHE: Tuple[str, str, bool] | None = None


def _ensure_fonts() -> Tuple[str, str, bool]:
    """Türkçe karakter destekli TrueType font kaydeder; bulunamazsa Helvetica'ya düşer."""
    global _FONT_CACHE
    if _FONT_CACHE is not None:
        return _FONT_CACHE

    candidates = [
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf", "TBDY-Sans", "TBDY-Sans-Bold"),
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf", "TBDY-Sans", "TBDY-Sans-Bold"),
        (r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\calibrib.ttf", "TBDY-Sans", "TBDY-Sans-Bold"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "TBDY-Sans", "TBDY-Sans-Bold"),
    ]

    for reg_path, bold_path, reg_name, bold_name in candidates:
        if Path(reg_path).is_file():
            try:
                pdfmetrics.registerFont(TTFont(reg_name, reg_path))
                if Path(bold_path).is_file():
                    pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                else:
                    bold_name = reg_name
                _FONT_CACHE = (reg_name, bold_name, True)
                return _FONT_CACHE
            except Exception:
                continue

    _FONT_CACHE = ("Helvetica", "Helvetica-Bold", False)
    return _FONT_CACHE


def _safe_text(text: str, unicode_supported: bool) -> str:
    if unicode_supported:
        return text
    replacements = {
        "ğ": "g", "Ğ": "G", "ş": "s", "Ş": "S", "ı": "i", "İ": "I",
        "ö": "o", "Ö": "O", "ü": "u", "Ü": "U", "ç": "c", "Ç": "C",
        "Ø": "Q", "≥": ">=", "≤": "<=", "—": "-", "·": "*",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def _pick_standard_scale(scene_w_mm: float, scene_h_mm: float, avail_w_mm: float, avail_h_mm: float) -> int:
    """Çizimi kullanılabilir pafta alanına sığdıran en küçük standart ölçek paydasını (1/N) seçer."""
    req_scale = max(scene_w_mm / max(avail_w_mm, 1.0), scene_h_mm / max(avail_h_mm, 1.0))
    for scale_denom in STANDARD_SCALES:
        if scale_denom >= req_scale:
            return scale_denom
    return int(math.ceil(req_scale / 50.0) * 50)


def render_pdf_bytes(scene: DrawingScene) -> bytes:
    """DrawingScene nesnesini A4 yatay tam vektörel PDF pafta baytlarına dönüştürür."""
    font_reg, font_bold, unicode_ok = _ensure_fonts()
    page_w, page_h = landscape(A4)  # 297 mm x 210 mm

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(page_w, page_h))
    c.setTitle(_safe_text(f"{scene.title_block.element_code} - {scene.title_block.element_type_tr}", unicode_ok))
    c.setAuthor(_safe_text(scene.title_block.designer, unicode_ok))

    # 1. Standart teknik resim çerçevesi (sol 15 mm cilt payı, diğer kenarlar 10 mm)
    left_m = 15 * mm
    right_m = 10 * mm
    top_m = 10 * mm
    bottom_m = 10 * mm

    frame_x = left_m
    frame_y = bottom_m
    frame_w = page_w - left_m - right_m
    frame_h = page_h - top_m - bottom_m

    c.setStrokeColorRGB(0.10, 0.13, 0.18)
    c.setLineWidth(1.4)
    c.rect(frame_x, frame_y, frame_w, frame_h, stroke=1, fill=0)
    c.setLineWidth(0.5)
    c.rect(frame_x + 1.5 * mm, frame_y + 1.5 * mm, frame_w - 3.0 * mm, frame_h - 3.0 * mm, stroke=1, fill=0)

    # 2. Çizim alanı ve otomatik standart ölçek hesabı (sağ alttaki 112x42 mm anteti koru)
    tb_w = 112 * mm
    tb_h = 42 * mm
    tb_x = frame_x + frame_w - 1.5 * mm - tb_w
    tb_y = frame_y + 1.5 * mm

    min_x, min_y, max_x, max_y = scene.bounds()
    scene_w_mm = max(max_x - min_x, 300.0)
    scene_h_mm = max(max_y - min_y, 200.0)

    # Kullanılabilir net çizim bölgesi (antetin üstünde güvenli alan)
    draw_x0 = frame_x + 8 * mm
    draw_y0 = tb_y + tb_h + 4 * mm
    draw_w = frame_w - 16 * mm
    draw_h = (frame_y + frame_h - 8 * mm) - draw_y0

    scale_denom = _pick_standard_scale(scene_w_mm, scene_h_mm, draw_w / mm, draw_h / mm)
    mm_to_pt = mm / float(scale_denom)

    rendered_w_pt = scene_w_mm * mm_to_pt
    rendered_h_pt = scene_h_mm * mm_to_pt
    origin_x = draw_x0 + (draw_w - rendered_w_pt) / 2.0 - min_x * mm_to_pt
    origin_y = draw_y0 + (draw_h - rendered_h_pt) / 2.0 - min_y * mm_to_pt

    def px(x_mm: float) -> float:
        return origin_x + x_mm * mm_to_pt

    def py(y_mm: float) -> float:
        return origin_y + y_mm * mm_to_pt

    # 3. Tüm vektörel varlıkları katman renkleri ve çizgi kalınlıklarıyla çiz
    for ent in scene.entities:
        style = CAD_LAYERS[ent.layer]
        r, g, b = style.pdf_rgb
        c.setStrokeColorRGB(r, g, b)
        c.setFillColorRGB(r, g, b)

        if isinstance(ent, Line):
            lw_mm = ent.lineweight_override if ent.lineweight_override is not None else style.lineweight_mm
            c.setLineWidth(max(lw_mm * 2.1, 0.35))
            if ent.dashed or style.linetype != "CONTINUOUS":
                c.setDash([6, 3, 1.5, 3], 0)
            else:
                c.setDash([], 0)
            c.line(px(ent.x1), py(ent.y1), px(ent.x2), py(ent.y2))
            c.setDash([], 0)

        elif isinstance(ent, Polyline):
            if len(ent.points) < 2:
                continue
            lw_mm = ent.lineweight_override if ent.lineweight_override is not None else style.lineweight_mm
            c.setLineWidth(max(lw_mm * 2.1, 0.35))
            c.setDash([], 0)
            path = c.beginPath()
            path.moveTo(px(ent.points[0][0]), py(ent.points[0][1]))
            for x_pt, y_pt in ent.points[1:]:
                path.lineTo(px(x_pt), py(y_pt))
            if ent.closed:
                path.close()
            c.drawPath(path, stroke=1, fill=0)

        elif isinstance(ent, Circle):
            c.setLineWidth(max(style.lineweight_mm * 2.0, 0.35))
            c.circle(px(ent.cx), py(ent.cy), max(ent.r * mm_to_pt, 0.6), stroke=1, fill=1 if ent.filled else 0)

        elif isinstance(ent, Arc):
            c.setLineWidth(max(style.lineweight_mm * 2.0, 0.35))
            rad = ent.r * mm_to_pt
            extent = (ent.end_angle_deg - ent.start_angle_deg) % 360.0
            c.arc(px(ent.cx) - rad, py(ent.cy) - rad, px(ent.cx) + rad, py(ent.cy) + rad, ent.start_angle_deg, extent)

        elif isinstance(ent, Text):
            font_name = font_bold if ent.bold else font_reg
            font_size = max(min(ent.height * mm_to_pt, 12.0), 5.5)
            c.setFont(font_name, font_size)
            txt = _safe_text(ent.content, unicode_ok)
            c.saveState()
            c.translate(px(ent.x), py(ent.y))
            if abs(ent.rotation) > 1e-3:
                c.rotate(ent.rotation)
            dy = 0.0
            if ent.valign == "middle":
                dy = -font_size * 0.35
            elif ent.valign == "top":
                dy = -font_size * 0.85
            if ent.align == "center":
                c.drawCentredString(0, dy, txt)
            elif ent.align == "right":
                c.drawRightString(0, dy, txt)
            else:
                c.drawString(0, dy, txt)
            c.restoreState()

        elif isinstance(ent, Dimension):
            dg = decompose_dimension(ent, scene)
            c.setDash([], 0)
            c.setLineWidth(0.45)
            c.line(px(dg.ext1_start[0]), py(dg.ext1_start[1]), px(dg.ext1_end[0]), py(dg.ext1_end[1]))
            c.line(px(dg.ext2_start[0]), py(dg.ext2_start[1]), px(dg.ext2_end[0]), py(dg.ext2_end[1]))
            c.setLineWidth(0.60)
            c.line(px(dg.dim_start[0]), py(dg.dim_start[1]), px(dg.dim_end[0]), py(dg.dim_end[1]))
            c.setLineWidth(0.95)
            c.line(px(dg.tick1_start[0]), py(dg.tick1_start[1]), px(dg.tick1_end[0]), py(dg.tick1_end[1]))
            c.line(px(dg.tick2_start[0]), py(dg.tick2_start[1]), px(dg.tick2_end[0]), py(dg.tick2_end[1]))

            font_size = max(min(ent.text_height * mm_to_pt, 9.0), 5.5)
            c.setFont(font_reg, font_size)
            c.saveState()
            c.translate(px(dg.text_pos[0]), py(dg.text_pos[1]))
            if abs(dg.text_angle_deg) > 1e-3:
                c.rotate(dg.text_angle_deg)
            c.drawCentredString(0, -font_size * 0.3, _safe_text(dg.label, unicode_ok))
            c.restoreState()

        elif isinstance(ent, Leader):
            if len(ent.points) < 2:
                continue
            c.setLineWidth(0.55)
            path = c.beginPath()
            path.moveTo(px(ent.points[0][0]), py(ent.points[0][1]))
            for x_pt, y_pt in ent.points[1:]:
                path.lineTo(px(x_pt), py(y_pt))
            c.drawPath(path, stroke=1, fill=0)
            c.circle(px(ent.points[0][0]), py(ent.points[0][1]), 1.3, stroke=1, fill=1)
            font_size = max(min(ent.text_height * mm_to_pt, 9.0), 5.5)
            c.setFont(font_reg, font_size)
            p_end = ent.points[-1]
            c.drawString(px(p_end[0]) + 2.0, py(p_end[1]) - font_size * 0.3, _safe_text(ent.text, unicode_ok))

        elif isinstance(ent, AxisMarker):
            c.setLineWidth(0.65)
            rad_pt = max(ent.radius * mm_to_pt, 5.0)
            c.circle(px(ent.x), py(ent.y), rad_pt, stroke=1, fill=0)
            font_size = max(rad_pt * 1.15, 6.0)
            c.setFont(font_bold, font_size)
            c.drawCentredString(px(ent.x), py(ent.y) - font_size * 0.35, _safe_text(ent.label, unicode_ok))

    # 4. Sol altta TBDY 2018 & TS 500 Kontrol Özet Tablosu + Sağ altta Mühendislik Anteti
    compliance_report = scene.metadata.get("compliance_report")
    if isinstance(compliance_report, dict) and compliance_report.get("items"):
        comp_x = frame_x + 1.5 * mm
        comp_w = (tb_x - comp_x) - 4.0 * mm
        _draw_compliance_table(c, comp_x, tb_y, comp_w, tb_h, compliance_report, font_reg, font_bold, unicode_ok)
    else:
        c.setFillColorRGB(0.35, 0.40, 0.48)
        c.setFont(font_reg, 6.5)
        c.drawString(
            frame_x + 5 * mm,
            frame_y + 4 * mm,
            _safe_text(f"Birim: {scene.unit_display} | A4 Yatay Vektörel Mühendislik Paftası | TBDY 2018 & TS 500", unicode_ok),
        )

    _draw_title_block(c, tb_x, tb_y, tb_w, tb_h, scene, scale_denom, font_reg, font_bold, unicode_ok)

    c.showPage()
    c.save()
    return buffer.getvalue()


def _draw_compliance_table(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    report: dict,
    font_reg: str,
    font_bold: str,
    unicode_ok: bool,
) -> None:
    """A4 yatay paftanın sol altına vektörel TBDY 2018 & TS 500 kontrol özet tablosu çizer."""
    items = report.get("items", [])
    if not items:
        return

    c.setFillColorRGB(0.985, 0.99, 1.0)
    c.setStrokeColorRGB(0.10, 0.13, 0.18)
    c.setLineWidth(0.9)
    c.rect(x, y, w, h, stroke=1, fill=1)

    header_h = 5.4 * mm
    header_y = y + h - header_h
    c.setFillColorRGB(0.12, 0.17, 0.26)
    c.rect(x, header_y, w, header_h, stroke=1, fill=1)

    col_ref = x + w * 0.34
    col_val = x + w * 0.56
    col_stat = x + w * 0.87

    c.setFillColorRGB(1.0, 1.0, 1.0)
    c.setFont(font_bold, 5.6)
    c.drawString(x + 2.0 * mm, header_y + 1.8 * mm, _safe_text("TBDY 2018 & TS 500 KONTROL ÖZETİ", unicode_ok))
    c.drawString(col_ref + 1.5 * mm, header_y + 1.8 * mm, _safe_text("MADDE", unicode_ok))
    c.drawString(col_val + 1.5 * mm, header_y + 1.8 * mm, _safe_text("HESAP / SINIR", unicode_ok))
    c.drawCentredString((col_stat + x + w) / 2.0, header_y + 1.8 * mm, _safe_text("DURUM", unicode_ok))

    max_rows = min(len(items), 15)
    row_h = (h - header_h) / max(max_rows, 1)
    font_sz = min(max(row_h * 0.56, 3.8), 5.6)

    c.setStrokeColorRGB(0.76, 0.80, 0.86)
    c.setLineWidth(0.35)
    for col_x in (col_ref, col_val, col_stat):
        c.line(col_x, y, col_x, header_y)

    for idx, item in enumerate(items[:max_rows]):
        ry = header_y - (idx + 1) * row_h
        if idx % 2 == 1:
            c.setFillColorRGB(0.95, 0.965, 0.985)
            c.rect(x + 0.3, ry, w - 0.6, row_h, stroke=0, fill=1)
        c.setStrokeColorRGB(0.82, 0.85, 0.90)
        c.line(x, ry, x + w, ry)

        ty = ry + row_h * 0.28
        c.setFillColorRGB(0.10, 0.14, 0.22)
        c.setFont(font_reg, font_sz)
        c.drawString(x + 1.8 * mm, ty, _safe_text(str(item.get("title", ""))[:30], unicode_ok))
        c.drawString(col_ref + 1.4 * mm, ty, _safe_text(str(item.get("regulation_ref", ""))[:22], unicode_ok))

        val_text = f"{item.get('actual', '')} | {item.get('limit', '')}"
        c.drawString(col_val + 1.4 * mm, ty, _safe_text(val_text[:34], unicode_ok))

        status = str(item.get("status", "PASS"))
        if status == "FAIL":
            c.setFillColorRGB(0.78, 0.12, 0.12)
            st_lbl = "İHLAL"
        elif status == "WARN":
            c.setFillColorRGB(0.72, 0.45, 0.02)
            st_lbl = "UYARI"
        else:
            c.setFillColorRGB(0.02, 0.47, 0.34)
            st_lbl = "UYGUN"
        c.setFont(font_bold, font_sz)
        c.drawCentredString((col_stat + x + w) / 2.0, ty, _safe_text(st_lbl, unicode_ok))


def _draw_title_block(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    scene: DrawingScene,
    scale_denom: int,
    font_reg: str,
    font_bold: str,
    unicode_ok: bool,
) -> None:
    tb = scene.title_block

    c.setFillColorRGB(0.98, 0.99, 1.0)
    c.setStrokeColorRGB(0.10, 0.13, 0.18)
    c.setLineWidth(1.0)
    c.rect(x, y, w, h, stroke=1, fill=1)

    # Satır bölmeleri (4 yatay bant)
    r1 = y + h * 0.74
    r2 = y + h * 0.48
    r3 = y + h * 0.24
    c.setLineWidth(0.55)
    c.line(x, r1, x + w, r1)
    c.line(x, r2, x + w, r2)
    c.line(x, r3, x + w, r3)

    # Alt iki satırda düşey bölmeler
    c1 = x + w * 0.45
    c2 = x + w * 0.74
    c.line(c1, y, c1, r2)
    c.line(c2, y, c2, r2)

    # Üst bant (Proje adı)
    c.setFillColorRGB(0.08, 0.12, 0.20)
    c.setFont(font_bold, 8.5)
    c.drawString(x + 3 * mm, r1 + 3.2 * mm, _safe_text(tb.project_name[:52], unicode_ok))

    # İkinci bant (Eleman & Kesit)
    c.setFont(font_bold, 8.0)
    c.drawString(
        x + 3 * mm,
        r2 + 3.4 * mm,
        _safe_text(f"{tb.element_code} — {tb.element_type_tr} ({tb.section_summary})", unicode_ok),
    )

    # Üçüncü bant (Malzeme | Yönetmelik | Ölçek)
    c.setFillColorRGB(0.35, 0.40, 0.48)
    c.setFont(font_reg, 5.5)
    c.drawString(x + 2.5 * mm, r2 - 3.0 * mm, _safe_text("MALZEME", unicode_ok))
    c.drawString(c1 + 2.5 * mm, r2 - 3.0 * mm, _safe_text("YÖNETMELİK", unicode_ok))
    c.drawString(c2 + 2.5 * mm, r2 - 3.0 * mm, _safe_text("ÖLÇEK", unicode_ok))

    c.setFillColorRGB(0.08, 0.12, 0.20)
    c.setFont(font_bold, 7.2)
    c.drawString(x + 2.5 * mm, r3 + 2.0 * mm, _safe_text(f"{tb.concrete_class} / {tb.steel_class}", unicode_ok))
    c.drawString(c1 + 2.5 * mm, r3 + 2.0 * mm, _safe_text(tb.regulation, unicode_ok))
    c.drawString(c2 + 2.5 * mm, r3 + 2.0 * mm, _safe_text(f"1/{scale_denom}", unicode_ok))

    # Dördüncü bant (Tasarlayan & Tarih | TBDY Durum | Pafta No)
    c.setFillColorRGB(0.35, 0.40, 0.48)
    c.setFont(font_reg, 5.5)
    c.drawString(x + 2.5 * mm, r3 - 3.0 * mm, _safe_text("TASARLAYAN / TARİH", unicode_ok))
    c.drawString(c1 + 2.5 * mm, r3 - 3.0 * mm, _safe_text("TBDY UYGUNLUK", unicode_ok))
    c.drawString(c2 + 2.5 * mm, r3 - 3.0 * mm, _safe_text("PAFTA NO", unicode_ok))

    c.setFillColorRGB(0.08, 0.12, 0.20)
    c.setFont(font_reg, 6.8)
    c.drawString(x + 2.5 * mm, y + 2.0 * mm, _safe_text(f"{tb.designer} | {tb.date_str}", unicode_ok))

    if "AYKIRI" in tb.compliance_summary:
        c.setFillColorRGB(0.78, 0.12, 0.12)
    elif "UYARI" in tb.compliance_summary:
        c.setFillColorRGB(0.72, 0.45, 0.02)
    else:
        c.setFillColorRGB(0.02, 0.47, 0.34)
    c.setFont(font_bold, 7.0)
    c.drawString(c1 + 2.5 * mm, y + 2.0 * mm, _safe_text(tb.compliance_summary, unicode_ok))

    c.setFillColorRGB(0.08, 0.12, 0.20)
    c.setFont(font_bold, 8.0)
    c.drawString(c2 + 2.5 * mm, y + 2.0 * mm, _safe_text(tb.sheet_no, unicode_ok))
