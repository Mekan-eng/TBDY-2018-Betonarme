"""Perde çizim modülü — TBDY 2018 Madde 7.6 (Şekil 7.11) Boykesit ve A-A Enkesiti."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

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
from core.tbdy_rules import ComplianceReport, distribute_column_bars


class ShearWallBuilder(BaseElementBuilder):
    element_type = "shear_wall"
    element_type_tr = "Betonarme Perde"

    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        lw = float(data.get("lw_mm", 3000.0))
        bw = float(data.get("bw_mm", 300.0))
        hk = float(data.get("story_height_mm", 3000.0))
        hw = float(data.get("total_height_mm", 18000.0))
        ndm_kn = float(data.get("ndm_kn", 3200.0))
        cover = float(data.get("cover_mm", 30.0))
        wall_zone = str(data.get("wall_zone", "critical"))
        is_critical = wall_zone == "critical"

        be_len = float(data.get("boundary_length_mm", 600.0))
        be_n = int(data.get("boundary_bar_count", 10))
        be_d = int(data.get("boundary_bar_dia_mm", 16))
        be_st_d = int(data.get("boundary_stirrup_dia_mm", 10))
        be_s = int(data.get("boundary_stirrup_spacing_mm", 90))

        wv_d = int(data.get("web_vert_dia_mm", 10))
        wv_s = int(data.get("web_vert_spacing_mm", 200))
        wh_d = int(data.get("web_horiz_dia_mm", 10))
        wh_s = int(data.get("web_horiz_spacing_mm", 200))
        crosstie_density = int(data.get("web_crosstie_density", 10))

        lu = min(be_len, lw * 0.45)
        web_len = max(lw - 2.0 * lu, 0.0)
        h_cr = min(max(lw, hw / 6.0), 2.0 * lw)
        zone_short = "Kritik İçi" if is_critical else "Kritik Dışı"

        tb = self._base_title_block(
            data,
            section_summary=f"{int(bw)}×{int(lw)} mm | hk={int(hk)} mm | {zone_short} | Ndm={int(ndm_kn)} kN",
            report=report,
            scale_text="1/50 — 1/20",
        )
        scene = DrawingScene(title_block=tb, unit_display=str(data.get("unit_display", "cm")))

        # =====================================================================
        # 1. ÜSTTE — PERDE BOYKESİTİ ([0 .. lw] x [y_elev .. y_elev + hk])
        # =====================================================================
        y_elev = bw + 1750.0
        slab_h = 220.0
        slab_wing = 240.0

        # Sol ve sağ perde uç aksları
        scene.add(Line(0.0, y_elev - slab_h - 140.0, 0.0, y_elev + hk + slab_h + 230.0, LayerName.AKS))
        scene.add(Line(lw, y_elev - slab_h - 140.0, lw, y_elev + hk + slab_h + 230.0, LayerName.AKS))
        scene.add(AxisMarker(0.0, y_elev + hk + slab_h + 365.0, "P1", radius=125.0))
        scene.add(AxisMarker(lw, y_elev + hk + slab_h + 365.0, "P2", radius=125.0))

        # Beton konturu (alt döşeme + perde gövdesi + üst döşeme)
        scene.add(
            Polyline(
                [
                    (-slab_wing, y_elev - slab_h),
                    (lw + slab_wing, y_elev - slab_h),
                    (lw + slab_wing, y_elev),
                    (lw, y_elev),
                    (lw, y_elev + hk),
                    (lw + slab_wing, y_elev + hk),
                    (lw + slab_wing, y_elev + hk + slab_h),
                    (-slab_wing, y_elev + hk + slab_h),
                    (-slab_wing, y_elev + hk),
                    (0.0, y_elev + hk),
                    (0.0, y_elev),
                    (-slab_wing, y_elev),
                ],
                LayerName.BETON,
                closed=True,
            )
        )
        scene.add(Line(0.0, y_elev, lw, y_elev, LayerName.BETON, dashed=True, lineweight_override=0.16))
        scene.add(Line(0.0, y_elev + hk, lw, y_elev + hk, LayerName.BETON, dashed=True, lineweight_override=0.16))

        # Sol ve sağ uç bölgesi sınır çizgileri (AKS)
        scene.add(Line(lu, y_elev - 90.0, lu, y_elev + hk + 90.0, LayerName.AKS))
        scene.add(Line(lw - lu, y_elev - 90.0, lw - lu, y_elev + hk + 90.0, LayerName.AKS))

        # Kritik Perde Yüksekliği (H_cr) sınırı
        h_cr_y = y_elev + min(h_cr, hk)
        scene.add(Line(-140.0, h_cr_y, lw + 360.0, h_cr_y, LayerName.AKS, lineweight_override=0.22))
        hcr_note = f"Hcr = {int(h_cr)} mm" if h_cr <= hk else f"Hcr = {int(h_cr)} mm (üst katta devam)"
        scene.add(Text(lw + 390.0, h_cr_y, hcr_note, LayerName.YAZI_ANTET, height=74.0, align="left", valign="middle", bold=True))

        # Sol ve sağ uç bölgesi boyuna donatıları + sıklaştırılmış etriyeler
        be_dist = distribute_column_bars(lu, bw, cover, be_st_d, be_d, be_n)
        nx_u = be_dist["nx"]
        edge_off = cover + be_st_d + be_d / 2.0
        for bx_start, bx_end in ((0.0, lu), (lw - lu, lw)):
            # Uç bölgesi düşey boyuna donatıları
            for i in range(nx_u):
                xb = bx_start + edge_off + i * max(lu - 2.0 * edge_off, 20.0) / max(nx_u - 1, 1)
                scene.add(Line(xb, y_elev - slab_h + 40.0, xb, y_elev + hk + slab_h + 180.0, LayerName.DONATI_BOYUNA))
            # Uç bölgesi sargı etriyeleri (su aralığıyla)
            y_cur = y_elev + 50.0
            while y_cur <= y_elev + hk - 30.0:
                scene.add(Line(bx_start + cover, y_cur, bx_end - cover, y_cur, LayerName.ETRIYE_CIROZ))
                y_cur += max(float(be_s), 45.0)

        # Gövde bölgesi düşey ve yatay ızgara donatıları
        x_cur = lu + max(float(wv_s), 80.0)
        while x_cur < lw - lu - 30.0:
            scene.add(
                Line(x_cur, y_elev - slab_h + 40.0, x_cur, y_elev + hk + slab_h + 140.0, LayerName.DONATI_BOYUNA, lineweight_override=0.28)
            )
            x_cur += max(float(wv_s), 80.0)

        y_cur = y_elev + max(float(wh_s), 80.0)
        while y_cur < y_elev + hk - 30.0:
            scene.add(Line(cover, y_cur, lw - cover, y_cur, LayerName.ETRIYE_CIROZ, lineweight_override=0.22))
            y_cur += max(float(wh_s), 80.0)

        # Yatay A — A kesit alma çizgisi
        y_sec_mark = y_elev + hk * 0.50
        scene.add(Line(-220.0, y_sec_mark, lw + 220.0, y_sec_mark, LayerName.AKS, lineweight_override=0.25))
        scene.add(Polyline([(-220.0, y_sec_mark), (-220.0, y_sec_mark - 95.0), (-250.0, y_sec_mark - 55.0)], LayerName.YAZI_ANTET))
        scene.add(Polyline([(lw + 220.0, y_sec_mark), (lw + 220.0, y_sec_mark - 95.0), (lw + 250.0, y_sec_mark - 55.0)], LayerName.YAZI_ANTET))
        scene.add(Text(-220.0, y_sec_mark - 155.0, "A", LayerName.YAZI_ANTET, height=100.0, align="center", bold=True))
        scene.add(Text(lw + 220.0, y_sec_mark - 155.0, "A", LayerName.YAZI_ANTET, height=100.0, align="center", bold=True))

        # Boykesit ölçülendirmeleri (OLCU — gerçek AutoCAD DIM)
        scene.add(Dimension(0.0, y_elev, 0.0, y_elev + hk, offset=360.0, text_height=82.0))
        scene.add(Dimension(0.0, y_elev - slab_h, lu, y_elev - slab_h, offset=-210.0, text_height=76.0))
        if web_len > 1.0:
            scene.add(Dimension(lu, y_elev - slab_h, lw - lu, y_elev - slab_h, offset=-210.0, text_height=78.0))
        scene.add(Dimension(lw - lu, y_elev - slab_h, lw, y_elev - slab_h, offset=-210.0, text_height=76.0))
        scene.add(Dimension(0.0, y_elev - slab_h, lw, y_elev - slab_h, offset=-420.0, text_height=82.0))

        # Boykesit başlık ve bölge etiketleri
        scene.add(
            Text(
                lw / 2.0,
                y_elev + hk + slab_h + 610.0,
                f"{tb.element_code} PERDE BOYKESİTİ ({int(bw)}×{int(lw)} mm | {tb.concrete_class} / {tb.steel_class} | {zone_short})",
                LayerName.YAZI_ANTET,
                height=105.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(lu * 0.50, y_elev + hk * 0.72), (lw + 240.0, y_elev + hk * 0.72), (lw + 320.0, y_elev + hk * 0.72)],
                f"Uç Bölgesi: {be_n}Ø{be_d} | Ø{be_st_d}/{be_s}",
                LayerName.YAZI_ANTET,
                text_height=76.0,
            )
        )
        scene.add(
            Leader(
                [(lw * 0.50, y_elev + hk * 0.30), (lw + 240.0, y_elev + hk * 0.30), (lw + 320.0, y_elev + hk * 0.30)],
                f"Gövde: Ø{wv_d}/{wv_s} Düşey, Ø{wh_d}/{wh_s} Yatay | {crosstie_density} ad/m² Çiroz",
                LayerName.YAZI_ANTET,
                text_height=74.0,
            )
        )

        # =====================================================================
        # 2. ALTTA — A-A ENKESİTİ (TBDY 2018 ŞEKİL 7.11, TRUE 1:1 MM)
        # =====================================================================
        y_sec = 0.0
        scene.add(Polyline([(0.0, y_sec), (lw, y_sec), (lw, y_sec + bw), (0.0, y_sec + bw)], LayerName.BETON, closed=True))
        scene.add(Line(-220.0, y_sec + bw / 2.0, lw + 220.0, y_sec + bw / 2.0, LayerName.AKS))
        scene.add(AxisMarker(-360.0, y_sec + bw / 2.0, "P", radius=115.0))

        # Sol ve sağ uç bölgesi sargı etriyeleri (135° kancalı), boyuna donatıları ve iç çirozları
        ny_u = be_dist["ny"]
        bar_r = max(be_d / 2.0, 6.5)
        hook_135 = min(max(6.0 * be_st_d, 70.0), min(lu, bw) * 0.30)
        d45 = hook_135 / math.sqrt(2.0)
        tie_hook = 22.0

        for idx_side, (ex0, ex1) in enumerate(((cover, lu), (lw - lu, lw - cover))):
            ey0 = y_sec + cover
            ey1 = y_sec + bw - cover
            # 135° kancalı dış sargı etriyesi
            scene.add(Polyline([(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)], LayerName.ETRIYE_CIROZ, closed=True, lineweight_override=0.30))
            if idx_side == 0:
                scene.add(Line(ex1 - 6.0, ey1, ex1 - 6.0 - d45, ey1 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))
                scene.add(Line(ex1, ey1 - 14.0, ex1 - d45, ey1 - 14.0 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))
            else:
                scene.add(Line(ex0 + 6.0, ey1, ex0 + 6.0 + d45, ey1 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))
                scene.add(Line(ex0, ey1 - 14.0, ex0 + d45, ey1 - 14.0 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))

            # Simetrik boyuna donatı daireleri
            eo = be_st_d + bar_r
            xs_u = [ex0 + eo + i * max((ex1 - ex0) - 2.0 * eo, 10.0) / max(nx_u - 1, 1) for i in range(nx_u)]
            ys_u = [ey0 + eo + j * max((ey1 - ey0) - 2.0 * eo, 10.0) / max(ny_u - 1, 1) for j in range(ny_u)]
            placed: List[Tuple[float, float]] = []
            for cx in xs_u:
                placed.append((cx, ys_u[0]))
                placed.append((cx, ys_u[-1]))
            for cy in ys_u[1:-1]:
                placed.append((xs_u[0], cy))
                placed.append((xs_u[-1], cy))
            for cx, cy in placed:
                scene.add(Circle(cx, cy, bar_r, LayerName.DONATI_BOYUNA, filled=True))

            # İç çirozlar (ara donatılar arasında)
            for cx in xs_u[1:-1]:
                scene.add(Line(cx, ey0, cx, ey1, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
                scene.add(Line(cx, ey1, cx + tie_hook * 0.7, ey1 - tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
                scene.add(Line(cx, ey0, cx - tie_hook * 0.7, ey0 + tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
            for cy in ys_u[1:-1]:
                scene.add(Line(ex0, cy, ex1, cy, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))

        # Gövde yatay donatıları: uç bölgelerine 90° gönye ile kenetlenen çift sıra
        y_hz_bot = y_sec + cover + 10.0
        y_hz_top = y_sec + bw - cover - 10.0
        gonye_len = min(max(bw - 2.0 * cover - 45.0, 80.0), 160.0)
        x_h0 = cover + 18.0
        x_h1 = lw - cover - 18.0
        # Alt sıra yatay donatı (uçlarda 90° yukarı gönye)
        scene.add(
            Polyline(
                [(x_h0, y_hz_bot + gonye_len), (x_h0, y_hz_bot), (x_h1, y_hz_bot), (x_h1, y_hz_bot + gonye_len)],
                LayerName.ETRIYE_CIROZ,
                closed=False,
                lineweight_override=0.30,
            )
        )
        # Üst sıra yatay donatı (uçlarda 90° aşağı gönye)
        scene.add(
            Polyline(
                [(x_h0, y_hz_top - gonye_len), (x_h0, y_hz_top), (x_h1, y_hz_top), (x_h1, y_hz_top - gonye_len)],
                LayerName.ETRIYE_CIROZ,
                closed=False,
                lineweight_override=0.30,
            )
        )

        # Gövde çift sıra düşey donatı daireleri + S-çirozları
        web_r = max(wv_d / 2.0, 5.5)
        y_wb_bot = y_hz_bot + web_r + 6.0
        y_wb_top = y_hz_top - web_r - 6.0
        x_cur = lu + max(float(wv_s), 80.0)
        step_idx = 0
        while x_cur < lw - lu - 30.0:
            scene.add(Circle(x_cur, y_wb_bot, web_r, LayerName.DONATI_BOYUNA, filled=True))
            scene.add(Circle(x_cur, y_wb_top, web_r, LayerName.DONATI_BOYUNA, filled=True))
            # S-çiroz (her iki gövde düşey çubuğunda bir 135°/90° kancalı S-bağ)
            if step_idx % 2 == 0:
                scene.add(Line(x_cur, y_hz_bot, x_cur, y_hz_top, LayerName.ETRIYE_CIROZ, lineweight_override=0.22))
                scene.add(Line(x_cur, y_hz_top, x_cur + 20.0, y_hz_top - 20.0, LayerName.ETRIYE_CIROZ, lineweight_override=0.22))
                scene.add(Line(x_cur, y_hz_bot, x_cur - 20.0, y_hz_bot + 20.0, LayerName.ETRIYE_CIROZ, lineweight_override=0.22))
            x_cur += max(float(wv_s), 80.0)
            step_idx += 1

        # A-A Enkesit ölçülendirmeleri (OLCU — gerçek AutoCAD DIM)
        scene.add(Dimension(0.0, y_sec, lu, y_sec, offset=-210.0, text_height=76.0))
        if web_len > 1.0:
            scene.add(Dimension(lu, y_sec, lw - lu, y_sec, offset=-210.0, text_height=78.0))
        scene.add(Dimension(lw - lu, y_sec, lw, y_sec, offset=-210.0, text_height=76.0))
        scene.add(Dimension(0.0, y_sec, lw, y_sec, offset=-420.0, text_height=82.0))
        scene.add(Dimension(lw, y_sec, lw, y_sec + bw, offset=-220.0, text_height=80.0))

        # A-A Enkesit başlık ve çağrı etiketleri
        scene.add(
            Text(
                lw / 2.0,
                y_sec + bw + 490.0,
                f"A-A ENKESİTİ (TBDY 2018 ŞEKİL 7.11 | lu={int(lu)} mm | Gövde={int(web_len)} mm | c={int(cover)} mm)",
                LayerName.YAZI_ANTET,
                height=96.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(lu * 0.55, y_sec + bw - cover), (lu * 0.72, y_sec + bw + 260.0), (lu * 0.85, y_sec + bw + 260.0)],
                f"Uç Sargı: Ø{be_st_d}/{be_s} (135°) + {be_n}Ø{be_d}",
                LayerName.YAZI_ANTET,
                text_height=72.0,
            )
        )
        scene.add(
            Leader(
                [(lw * 0.58, y_hz_top), (lw * 0.62, y_sec + bw + 150.0), (lw * 0.68, y_sec + bw + 150.0)],
                f"Gövde Yatay: Ø{wh_d}/{wh_s} (90° Gönye) + S-Çiroz",
                LayerName.YAZI_ANTET,
                text_height=72.0,
            )
        )

        return scene
