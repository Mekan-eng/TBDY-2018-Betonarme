"""Kiriş çizim modülü — TBDY 2018 Madde 7.4 tam boykesit, A-A enkesit, 135° kanca ve ölçülendirme."""

from __future__ import annotations

import math
from typing import Any, Dict

from core.constants import LayerName
from core.drawing_ir import (
    AxisMarker,
    Circle,
    Dimension,
    DrawingScene,
    Leader,
    Line,
    Polyline,
    Text,
)
from core.elements.base import BaseElementBuilder
from core.tbdy_rules import ComplianceReport


class BeamBuilder(BaseElementBuilder):
    element_type = "beam"
    element_type_tr = "Betonarme Kiriş"

    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        bw = float(data.get("bw_mm", 300.0))
        h = float(data.get("h_mm", 500.0))
        hf = float(data.get("slab_thickness_mm", 120.0))
        ln = float(data.get("clear_span_mm", 5000.0))

        # Geriye dönük uyumluluk: tek support_width_mm veya ayrı sol/sağ mesnet
        default_sup = float(data.get("support_width_mm", 400.0))
        sup_l = float(data.get("left_support_width_mm", default_sup))
        sup_r = float(data.get("right_support_width_mm", default_sup))

        cover = float(data.get("cover_mm", 30.0))
        top_n = int(data.get("top_bar_count", 3))
        top_d = int(data.get("top_bar_dia_mm", 14))
        bot_n = int(data.get("bot_bar_count", 4))
        bot_d = int(data.get("bot_bar_dia_mm", 14))
        web_n = int(data.get("web_bar_count", 0))
        web_d = int(data.get("web_bar_dia_mm", 10))
        st_d = int(data.get("stirrup_dia_mm", 8))
        s_conf = int(data.get("stirrup_spacing_conf_mm", 100))
        s_mid = int(data.get("stirrup_spacing_mid_mm", 180))

        total_l = sup_l + ln + sup_r
        ls = min(2.0 * h, ln / 2.0)  # TBDY 2018 §7.4.4 sarılma bölgesi ls = 2h
        mid_len = max(ln - 2.0 * ls, 0.0)

        tb = self._base_title_block(
            data,
            section_summary=f"{int(bw)}×{int(h)} mm | ln={int(ln)} mm",
            report=report,
            scale_text="1/50 — 1/20",
        )
        scene = DrawingScene(title_block=tb, unit_display=str(data.get("unit_display", "cm")))

        # =====================================================================
        # 1. BOYKESİT (ELEVATION) — [0 .. total_l] x [0 .. h]
        # =====================================================================
        col_ext_bot = 320.0
        col_ext_top = 260.0

        # Yapısal akslar (A ve B)
        ax_l = sup_l / 2.0
        ax_r = sup_l + ln + sup_r / 2.0
        scene.add(Line(ax_l, -col_ext_bot - 140.0, ax_l, h + col_ext_top + 240.0, LayerName.AKS))
        scene.add(Line(ax_r, -col_ext_bot - 140.0, ax_r, h + col_ext_top + 240.0, LayerName.AKS))
        scene.add(AxisMarker(ax_l, h + col_ext_top + 390.0, "A", radius=145.0))
        scene.add(AxisMarker(ax_r, h + col_ext_top + 390.0, "B", radius=145.0))

        # Beton dış konturları (sol mesnet kolonu, kiriş gövdesi, sağ mesnet kolonu)
        scene.add(
            Polyline(
                [
                    (0.0, -col_ext_bot),
                    (sup_l, -col_ext_bot),
                    (sup_l, 0.0),
                    (sup_l + ln, 0.0),
                    (sup_l + ln, -col_ext_bot),
                    (total_l, -col_ext_bot),
                    (total_l, h + col_ext_top),
                    (sup_l + ln, h + col_ext_top),
                    (sup_l + ln, h),
                    (sup_l, h),
                    (sup_l, h + col_ext_top),
                    (0.0, h + col_ext_top),
                ],
                LayerName.BETON,
                closed=True,
            )
        )
        # Mesnet yüzü düşey ayrım çizgileri (ince referans)
        scene.add(Line(sup_l, 0.0, sup_l, h, LayerName.BETON, dashed=True, lineweight_override=0.18))
        scene.add(Line(sup_l + ln, 0.0, sup_l + ln, h, LayerName.BETON, dashed=True, lineweight_override=0.18))
        # Bağlı döşeme alt yüzeyi (hf) kesikli çizgisi
        if 0.0 < hf < h:
            scene.add(Line(sup_l, h - hf, sup_l + ln, h - hf, LayerName.BETON, dashed=True, lineweight_override=0.18))

        # Boyuna donatılar (mesnet içi 90° ankraj gönyeleriyle)
        y_top = h - cover - st_d - top_d / 2.0
        y_bot = cover + st_d + bot_d / 2.0
        hook_len = min(max(12.0 * max(top_d, bot_d), 180.0), max(h - 2.0 * cover - 60.0, 120.0))

        # Üst boyuna donatı (Poz 1) — uçlarda aşağı gönye
        scene.add(
            Polyline(
                [
                    (cover, y_top - hook_len),
                    (cover, y_top),
                    (total_l - cover, y_top),
                    (total_l - cover, y_top - hook_len),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # Alt boyuna donatı (Poz 2) — uçlarda yukarı gönye
        alt_inset = cover + 22.0
        scene.add(
            Polyline(
                [
                    (alt_inset, y_bot + hook_len),
                    (alt_inset, y_bot),
                    (total_l - alt_inset, y_bot),
                    (total_l - alt_inset, y_bot + hook_len),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # Opsiyonel gövde donatısı (Poz 3)
        web_rows = max(web_n // 2, 0) if web_n >= 2 else 0
        if web_rows > 0:
            for r_idx in range(1, web_rows + 1):
                wy = y_bot + (y_top - y_bot) * (r_idx / (web_rows + 1))
                scene.add(
                    Line(
                        max(sup_l - 150.0, cover),
                        wy,
                        min(sup_l + ln + 150.0, total_l - cover),
                        wy,
                        LayerName.DONATI_BOYUNA,
                        lineweight_override=0.35,
                    )
                )

        # Etriyeler (TBDY 2018 §7.4.4: ilk etriye mesnet yüzünden 50 mm, ls=2h sıklaştırma + orta bölge)
        x_left_conf_end = sup_l + ls
        x_right_conf_start = sup_l + ln - ls

        # Sol sıklaştırma bölgesi etriyeleri
        x_cur = sup_l + 50.0
        while x_cur <= x_left_conf_end + 1e-3 and x_cur < sup_l + ln - 40.0:
            scene.add(Line(x_cur, cover, x_cur, h - cover, LayerName.ETRIYE_CIROZ))
            x_cur += max(float(s_conf), 40.0)

        # Orta bölge etriyeleri
        if mid_len > 20.0:
            x_cur = x_left_conf_end + max(float(s_mid), 50.0)
            while x_cur < x_right_conf_start - 20.0:
                scene.add(Line(x_cur, cover, x_cur, h - cover, LayerName.ETRIYE_CIROZ))
                x_cur += max(float(s_mid), 50.0)

        # Sağ sıklaştırma bölgesi etriyeleri (sağ mesnet yüzünden 50 mm başlayarak içeri)
        x_cur = sup_l + ln - 50.0
        while x_cur >= x_right_conf_start - 1e-3 and x_cur > sup_l + 40.0:
            scene.add(Line(x_cur, cover, x_cur, h - cover, LayerName.ETRIYE_CIROZ))
            x_cur -= max(float(s_conf), 40.0)

        # Sıklaştırma bölge sınır çizgileri (AKS kesikli)
        scene.add(Line(x_left_conf_end, -110.0, x_left_conf_end, h + 150.0, LayerName.AKS))
        scene.add(Line(x_right_conf_start, -110.0, x_right_conf_start, h + 150.0, LayerName.AKS))

        # A — A Kesit alma çizgisi (açıklık ortasında)
        x_sec = sup_l + ln * 0.50
        scene.add(Line(x_sec, -150.0, x_sec, h + 210.0, LayerName.AKS, lineweight_override=0.25))
        # Üst ve alt kesit yön okları
        scene.add(Polyline([(x_sec, h + 210.0), (x_sec + 110.0, h + 210.0), (x_sec + 70.0, h + 240.0)], LayerName.YAZI_ANTET))
        scene.add(Polyline([(x_sec, -150.0), (x_sec + 110.0, -150.0), (x_sec + 70.0, -180.0)], LayerName.YAZI_ANTET))
        scene.add(Text(x_sec + 135.0, h + 210.0, "A", LayerName.YAZI_ANTET, height=110.0, align="left", valign="middle", bold=True))
        scene.add(Text(x_sec + 135.0, -150.0, "A", LayerName.YAZI_ANTET, height=110.0, align="left", valign="middle", bold=True))

        # Etriye bölge etiketleri (boykesitin üstünde)
        scene.add(
            Text(
                sup_l + ls / 2.0,
                h + 95.0,
                f"Ø{st_d}/{s_conf} (ls={int(ls)})",
                LayerName.YAZI_ANTET,
                height=85.0,
                align="center",
            )
        )
        if mid_len > 200.0:
            scene.add(
                Text(
                    sup_l + ln / 2.0,
                    h + 95.0,
                    f"Ø{st_d}/{s_mid} (Orta)",
                    LayerName.YAZI_ANTET,
                    height=85.0,
                    align="center",
                )
            )
        scene.add(
            Text(
                sup_l + ln - ls / 2.0,
                h + 95.0,
                f"Ø{st_d}/{s_conf} (ls={int(ls)})",
                LayerName.YAZI_ANTET,
                height=85.0,
                align="center",
            )
        )

        # Donatı poz çağrı okları (boykesit üst/alt)
        scene.add(
            Leader(
                [(sup_l + ln * 0.28, y_top), (sup_l + ln * 0.32, h + 310.0), (sup_l + ln * 0.36, h + 310.0)],
                f"Poz 1: {top_n}Ø{top_d} Üst Donatı",
                LayerName.YAZI_ANTET,
                text_height=90.0,
            )
        )
        scene.add(
            Leader(
                [(sup_l + ln * 0.68, y_bot), (sup_l + ln * 0.72, -170.0), (sup_l + ln * 0.76, -170.0)],
                f"Poz 2: {bot_n}Ø{bot_d} Alt Donatı",
                LayerName.YAZI_ANTET,
                text_height=90.0,
            )
        )
        if web_rows > 0:
            scene.add(
                Leader(
                    [(sup_l + ln * 0.22, h / 2.0), (sup_l + ln * 0.26, -170.0), (sup_l + ln * 0.30, -170.0)],
                    f"Poz 3: {web_n}Ø{web_d} Gövde",
                    LayerName.YAZI_ANTET,
                    text_height=85.0,
                )
            )

        # Boykesit kademeli ölçülendirmeleri (OLCU katmanı — gerçek AutoCAD DIM)
        # Seviye 1 (alt): Mesnetler, sıklaştırma bölgeleri ve orta bölge
        scene.add(Dimension(0.0, 0.0, sup_l, 0.0, offset=-390.0, text_height=85.0))
        scene.add(Dimension(sup_l, 0.0, x_left_conf_end, 0.0, offset=-390.0, text_height=85.0))
        if mid_len > 1.0:
            scene.add(Dimension(x_left_conf_end, 0.0, x_right_conf_start, 0.0, offset=-390.0, text_height=85.0))
        scene.add(Dimension(x_right_conf_start, 0.0, sup_l + ln, 0.0, offset=-390.0, text_height=85.0))
        scene.add(Dimension(sup_l + ln, 0.0, total_l, 0.0, offset=-390.0, text_height=85.0))

        # Seviye 2 (alt): Net açıklık ln
        scene.add(Dimension(sup_l, 0.0, sup_l + ln, 0.0, offset=-610.0, text_height=90.0))
        # Seviye 3 (alt): Toplam kiriş uzunluğu
        scene.add(Dimension(0.0, 0.0, total_l, 0.0, offset=-830.0, text_height=90.0))
        # Sol düşey: Kiriş yüksekliği h
        scene.add(Dimension(0.0, 0.0, 0.0, h, offset=250.0, text_height=90.0))

        # Boykesit ana başlığı
        scene.add(
            Text(
                total_l / 2.0,
                h + col_ext_top + 430.0,
                f"{tb.element_code} KİRİŞ BOYKESİTİ ({int(bw)}×{int(h)} mm | {tb.concrete_class} / {tb.steel_class})",
                LayerName.YAZI_ANTET,
                height=120.0,
                align="center",
                bold=True,
            )
        )

        # =====================================================================
        # 2. A-A ENKESİTİ (TRUE 1:1 MM) — Boykesitin sağında
        # =====================================================================
        sx0 = total_l + 1050.0
        sy0 = 0.0
        flange_ext = 110.0

        # Kiriş kesiti + bağlı döşeme kanat uçları (BETON)
        scene.add(
            Polyline(
                [(sx0, sy0), (sx0 + bw, sy0), (sx0 + bw, sy0 + h), (sx0, sy0 + h)],
                LayerName.BETON,
                closed=True,
            )
        )
        if 0.0 < hf < h:
            # Sol döşeme kanadı
            scene.add(
                Polyline(
                    [(sx0, sy0 + h), (sx0 - flange_ext, sy0 + h), (sx0 - flange_ext, sy0 + h - hf), (sx0, sy0 + h - hf)],
                    LayerName.BETON,
                    closed=False,
                )
            )
            # Sağ döşeme kanadı
            scene.add(
                Polyline(
                    [(sx0 + bw, sy0 + h), (sx0 + bw + flange_ext, sy0 + h), (sx0 + bw + flange_ext, sy0 + h - hf), (sx0 + bw, sy0 + h - hf)],
                    LayerName.BETON,
                    closed=False,
                )
            )

        # Etriye çerçevesi + 135° Deprem Kancaları (TBDY 2018 §7.2.8)
        ex0 = sx0 + cover
        ex1 = sx0 + bw - cover
        ey0 = sy0 + cover
        ey1 = sy0 + h - cover
        scene.add(
            Polyline(
                [(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)],
                LayerName.ETRIYE_CIROZ,
                closed=True,
                lineweight_override=0.30,
            )
        )

        # 135° kanca kolları (sağ üst köşeden içeriye 45° açıyla giren iki paralel kanca)
        hook_135_len = min(max(6.0 * st_d, 75.0), min(bw, h) * 0.28)
        d45 = hook_135_len / math.sqrt(2.0)
        # Üst kol uzantısı (sol-aşağı 225° yönü -> 135° büküm)
        scene.add(Line(ex1 - 6.0, ey1, ex1 - 6.0 - d45, ey1 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))
        # Sağ kol uzantısı (sol-aşağı 225° yönü -> 135° büküm)
        scene.add(Line(ex1, ey1 - 16.0, ex1 - d45, ey1 - 16.0 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))

        # Üst boyuna donatı daireleri
        top_r = max(top_d / 2.0, 6.5)
        bar_x0 = ex0 + st_d + top_r
        bar_x1 = ex1 - st_d - top_r
        top_cy = ey1 - st_d - top_r
        for i in range(max(top_n, 2)):
            cx = bar_x0 + i * (bar_x1 - bar_x0) / max(top_n - 1, 1)
            scene.add(Circle(cx, top_cy, top_r, LayerName.DONATI_BOYUNA, filled=True))

        # Alt boyuna donatı daireleri
        bot_r = max(bot_d / 2.0, 6.5)
        b_x0 = ex0 + st_d + bot_r
        b_x1 = ex1 - st_d - bot_r
        bot_cy = ey0 + st_d + bot_r
        for i in range(max(bot_n, 2)):
            cx = b_x0 + i * (b_x1 - b_x0) / max(bot_n - 1, 1)
            scene.add(Circle(cx, bot_cy, bot_r, LayerName.DONATI_BOYUNA, filled=True))

        # Gövde donatısı daireleri (varsa sol ve sağ yüzde simetrik)
        if web_rows > 0:
            web_r = max(web_d / 2.0, 5.5)
            for r_idx in range(1, web_rows + 1):
                wcy = bot_cy + (top_cy - bot_cy) * (r_idx / (web_rows + 1))
                scene.add(Circle(ex0 + st_d + web_r, wcy, web_r, LayerName.DONATI_BOYUNA, filled=True))
                scene.add(Circle(ex1 - st_d - web_r, wcy, web_r, LayerName.DONATI_BOYUNA, filled=True))

        # A-A Enkesit ölçülendirmeleri (gerçek mm DIM)
        scene.add(Dimension(sx0, sy0, sx0 + bw, sy0, offset=-240.0, text_height=85.0))
        scene.add(Dimension(sx0 + bw, sy0, sx0 + bw, sy0 + h, offset=-240.0, text_height=85.0))
        if 0.0 < hf < h:
            scene.add(Dimension(sx0 - flange_ext, sy0 + h - hf, sx0 - flange_ext, sy0 + h, offset=150.0, text_height=75.0))

        # A-A Enkesit başlık ve çağrı etiketleri
        scene.add(
            Text(
                sx0 + bw / 2.0,
                sy0 + h + 260.0,
                "A-A ENKESİTİ",
                LayerName.YAZI_ANTET,
                height=115.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(sx0 + bw * 0.55, top_cy), (sx0 + bw + 180.0, sy0 + h + 95.0), (sx0 + bw + 260.0, sy0 + h + 95.0)],
                f"Üst: {top_n}Ø{top_d}",
                LayerName.YAZI_ANTET,
                text_height=80.0,
            )
        )
        scene.add(
            Leader(
                [(sx0 + bw * 0.55, bot_cy), (sx0 + bw + 180.0, sy0 - 95.0), (sx0 + bw + 260.0, sy0 - 95.0)],
                f"Alt: {bot_n}Ø{bot_d}",
                LayerName.YAZI_ANTET,
                text_height=80.0,
            )
        )
        scene.add(
            Leader(
                [(ex1 - d45 * 0.6, ey1 - d45 * 0.6), (sx0 + bw + 180.0, sy0 + h * 0.56), (sx0 + bw + 260.0, sy0 + h * 0.56)],
                f"Ø{st_d}/{s_conf}/{s_mid} (135° Kanca)",
                LayerName.YAZI_ANTET,
                text_height=80.0,
            )
        )
        scene.add(
            Text(
                sx0 + bw / 2.0,
                sy0 - 440.0,
                f"Paspayı c = {int(cover)} mm",
                LayerName.YAZI_ANTET,
                height=80.0,
                align="center",
            )
        )

        return scene
