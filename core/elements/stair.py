"""Merdiven çizim modülü — TS 500 Boykesit (iç köşe lb çapraz kenetlenme) ve A-A Kol Enkesiti."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

from core.constants import CONCRETE_GRADES, LayerName, STEEL_GRADES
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


class StairBuilder(BaseElementBuilder):
    element_type = "stair"
    element_type_tr = "Betonarme Merdiven"

    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        if "flight_rise_mm" in data or "riser_count" in data:
            h_kol = float(data.get("flight_rise_mm", 1500.0))
            n_r = max(int(data.get("riser_count", 9)), 2)
            riser = h_kol / n_r
        elif "riser_mm" in data:
            riser = float(data.get("riser_mm", 175.0))
            n_r = max(int(data.get("step_count", 10)), 2)
            h_kol = riser * n_r
        else:
            h_kol = 1500.0
            n_r = 9
            riser = h_kol / n_r

        n_b = max(n_r - 1, 1)
        tread = float(data.get("tread_mm", 290.0))
        l_s1 = float(data.get("bottom_landing_mm", 1200.0))
        l_s2 = float(data.get("top_landing_mm", 1200.0))
        col_w = float(data.get("flight_width_mm", 1200.0))
        hp = float(data.get("waist_thickness_mm", 160.0))
        cover = float(data.get("cover_mm", 20.0))
        main_d = int(data.get("main_bar_dia_mm", 12))
        main_s = int(data.get("main_bar_spacing_mm", 150))
        dist_d = int(data.get("dist_bar_dia_mm", 8))
        dist_s = int(data.get("dist_bar_spacing_mm", 200))

        concrete = CONCRETE_GRADES.get(str(data.get("concrete_class", "C30")).upper(), CONCRETE_GRADES["C30"])
        steel = STEEL_GRADES.get(str(data.get("steel_class", "S420")).upper(), STEEL_GRADES["S420"])

        l_kol = n_b * tread
        l_top = l_s1 + l_kol + l_s2
        slope = riser / max(tread, 1.0)
        alpha_rad = math.atan(slope)
        alpha_deg = math.degrees(alpha_rad)
        cos_a = math.cos(alpha_rad)
        sin_a = math.sin(alpha_rad)
        hv = hp / max(cos_a, 0.2)
        lb_mm = 0.12 * (steel.fyd / max(concrete.fctd, 0.1)) * main_d

        tb = self._base_title_block(
            data,
            section_summary=f"{n_r} Rıht ({riser:.1f}/{int(tread)} mm) | L={int(l_top)} mm | hp={int(hp)} mm",
            report=report,
            scale_text="1/50 — 1/20",
        )
        scene = DrawingScene(title_block=tb, unit_display=str(data.get("unit_display", "cm")))

        # =====================================================================
        # 1. ÜSTTE — MERDİVEN BOYKESİTİ ([0 .. l_top], taban y_elev)
        # =====================================================================
        y_elev = hp + 1350.0

        # Alt ve üst sahanlık alt yüzlerinin eğimli bel ile kesişim noktaları
        x_bot_kink = min(max(l_s1 + (hv - hp) / max(slope, 0.05), l_s1 - 40.0), l_s1 + l_kol * 0.40)
        x_top_kink = min(max(l_s1 + (h_kol - hp + hv) / max(slope, 0.05), l_s1 + l_kol), l_top - 100.0)

        # Beton boykesit poligonu (alt sahanlık + basamaklar + üst sahanlık + eğimli alt yüz)
        pts: List[Tuple[float, float]] = [(0.0, y_elev), (l_s1, y_elev)]
        cx, cy = l_s1, y_elev
        for _ in range(n_b):
            pts.append((cx, cy + riser))
            cy += riser
            pts.append((cx + tread, cy))
            cx += tread
        # Son rıht -> üst sahanlık üst yüzüne çıkış
        pts.append((cx, y_elev + h_kol))
        pts.append((l_top, y_elev + h_kol))
        pts.append((l_top, y_elev + h_kol - hp))
        pts.append((x_top_kink, y_elev + h_kol - hp))
        pts.append((x_bot_kink, y_elev - hp))
        pts.append((0.0, y_elev - hp))
        scene.add(Polyline(pts, LayerName.BETON, closed=True))

        # Sol ve sağ mesnet aksları (AKS)
        scene.add(Line(0.0, y_elev - hp - 260.0, 0.0, y_elev + h_kol + 340.0, LayerName.AKS))
        scene.add(Line(l_top, y_elev - hp - 260.0, l_top, y_elev + h_kol + 340.0, LayerName.AKS))
        scene.add(AxisMarker(0.0, y_elev + h_kol + 470.0, "M1", radius=120.0))
        scene.add(AxisMarker(l_top, y_elev + h_kol + 470.0, "M2", radius=120.0))

        # Donatı kotları ve kritik iç köşe (lb çapraz kenetlenme) donatıları (DONATI_BOYUNA)
        off_c = cover + main_d / 2.0
        y_s1_bot = y_elev - hp + off_c
        y_s1_top = y_elev - off_c
        y_s2_bot = y_elev + h_kol - hp + off_c
        y_s2_top = y_elev + h_kol - off_c
        hook_v = min(max(hp - 2.0 * cover - 14.0, 45.0), 100.0)

        # 1a. Alt sahanlık alt donatısı (sol mesnette gönyeli, kırık noktada eğimli kola lb*0.65 uzatılmış)
        x_s1_ext = min(x_bot_kink + lb_mm * 0.65 * cos_a, l_s1 + l_kol * 0.45)
        y_s1_ext = y_s1_bot + (x_s1_ext - x_bot_kink) * slope
        scene.add(
            Polyline(
                [(cover, y_s1_bot + hook_v), (cover, y_s1_bot), (x_bot_kink, y_s1_bot), (x_s1_ext, y_s1_ext)],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # 1b. Eğimli kol alt çekme donatısı — ÜST İÇ KÖŞEDE KIRILMADAN ÇAPRAZ GEÇİP lb KADAR ÜST SAHANLIĞA UZATILIR!
        # Eğimli kol alt donatı hattı: y = y_elev + (x - l_s1)*slope - hv + off_c/cos_a
        dx_bot_start = max(x_bot_kink - lb_mm * 0.55, cover + 35.0)
        # Üst iç köşede üst sahanlık üst donatı kotuna (y_s2_top) ulaştığı x noktası:
        x_cross_top = l_s1 + (y_s2_top - y_elev + hv - off_c / max(cos_a, 0.2)) / max(slope, 0.05)
        x_cross_top = min(max(x_cross_top, x_top_kink + 20.0), l_top - cover - 80.0)
        x_cross_end = min(x_cross_top + lb_mm, l_top - cover - 15.0)
        y_waist_start = y_elev + (x_bot_kink - l_s1) * slope - hv + off_c / max(cos_a, 0.2)
        scene.add(
            Polyline(
                [
                    (dx_bot_start, y_s1_bot + 14.0),
                    (x_bot_kink, y_waist_start),
                    (x_cross_top, y_s2_top),
                    (x_cross_end, y_s2_top),
                    (x_cross_end, y_s2_top - hook_v * 0.65),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # 1c. Üst sahanlık alt donatısı — İÇ KÖŞEDE ÇAPRAZ GEÇİP EĞİMLİ KOL ÜSTÜNE lb KADAR UZATILIR!
        x_s2_cross_left = max(x_top_kink - lb_mm * 0.75 * cos_a, l_s1 + l_kol * 0.45)
        y_s2_cross_left = y_s2_bot - (x_top_kink - x_s2_cross_left) * slope
        scene.add(
            Polyline(
                [
                    (l_top - cover, y_s2_bot + hook_v),
                    (l_top - cover, y_s2_bot),
                    (x_top_kink, y_s2_bot),
                    (x_s2_cross_left, y_s2_cross_left),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # 1d. Mesnet üst donatıları (sol alt sahanlık üstü ve sağ üst sahanlık üstü)
        scene.add(
            Polyline(
                [(cover + 14.0, y_s1_top - hook_v), (cover + 14.0, y_s1_top), (min(l_s1 * 0.90, l_s1 - 40.0), y_s1_top)],
                LayerName.DONATI_BOYUNA,
                closed=False,
                lineweight_override=0.38,
            )
        )
        scene.add(
            Polyline(
                [(max(l_top - l_s2 * 0.85, x_top_kink + 40.0), y_s2_top - 12.0), (l_top - cover - 14.0, y_s2_top - 12.0), (l_top - cover - 14.0, y_s2_top - hook_v)],
                LayerName.DONATI_BOYUNA,
                closed=False,
                lineweight_override=0.38,
            )
        )

        # 1e. Boykesit içinde dağıtma donatısı noktasal daireleri (ETRIYE_CIROZ)
        dot_r = max(dist_d / 2.0, 4.8)
        step_d = max(float(dist_s), 90.0)
        # Alt sahanlık
        xd = cover + 120.0
        while xd < x_bot_kink - 40.0:
            scene.add(Circle(xd, y_s1_bot + main_d / 2.0 + dot_r + 2.0, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
            xd += step_d
        # Eğimli kol boyunca
        s_len = math.hypot(x_top_kink - x_bot_kink, (y_elev + h_kol - hp) - (y_elev - hp))
        n_dots = max(int(s_len / step_d), 2)
        for k in range(1, n_dots):
            t = k / n_dots
            px_d = x_bot_kink + t * (x_top_kink - x_bot_kink)
            py_d = y_waist_start + t * ((y_s2_bot) - y_waist_start) + main_d / 2.0 + dot_r + 4.0
            scene.add(Circle(px_d, py_d, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
        # Üst sahanlık
        xd = x_top_kink + 90.0
        while xd < l_top - cover - 60.0:
            scene.add(Circle(xd, y_s2_bot + main_d / 2.0 + dot_r + 2.0, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
            xd += step_d

        # A — A Kesit alma işareti (eğimli kol ortasında)
        xm_c = l_s1 + l_kol * 0.50
        ym_c = y_elev + h_kol * 0.50
        nx_c, ny_c = -sin_a, cos_a
        p_top_a = (xm_c + nx_c * 240.0, ym_c + ny_c * 240.0)
        p_bot_a = (xm_c - nx_c * (hp + 160.0), ym_c - ny_c * (hp + 160.0))
        scene.add(Line(p_top_a[0], p_top_a[1], p_bot_a[0], p_bot_a[1], LayerName.AKS, lineweight_override=0.24))
        scene.add(Text(p_top_a[0] - 40.0, p_top_a[1] + 40.0, "A", LayerName.YAZI_ANTET, height=95.0, align="center", bold=True))
        scene.add(Text(p_bot_a[0] + 40.0, p_bot_a[1] - 90.0, "A", LayerName.YAZI_ANTET, height=95.0, align="center", bold=True))

        # Boykesit ölçülendirmeleri (OLCU — gerçek AutoCAD DIM)
        scene.add(Dimension(0.0, y_elev - hp, l_s1, y_elev - hp, offset=-210.0, text_height=78.0))
        scene.add(Dimension(l_s1, y_elev - hp, l_s1 + l_kol, y_elev - hp, offset=-210.0, text_height=80.0))
        scene.add(Dimension(l_s1 + l_kol, y_elev - hp, l_top, y_elev - hp, offset=-210.0, text_height=78.0))
        scene.add(Dimension(0.0, y_elev - hp, l_top, y_elev - hp, offset=-430.0, text_height=82.0))
        scene.add(Dimension(l_top, y_elev, l_top, y_elev + h_kol, offset=-260.0, text_height=82.0))
        scene.add(Dimension(0.0, y_elev - hp, 0.0, y_elev, offset=230.0, text_height=76.0))

        # Boykesit başlık ve çağrı etiketleri (YAZI_ANTET)
        scene.add(
            Text(
                l_top / 2.0,
                y_elev + h_kol + 620.0,
                f"{tb.element_code} MERDİVEN BOYKESİTİ ({n_r} Rıht×{riser/10:.1f} / {n_b} Bas.×{int(tread/10)} cm | α={alpha_deg:.1f}° | hp={int(hp)} mm)",
                LayerName.YAZI_ANTET,
                height=100.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(x_cross_top + lb_mm * 0.35, y_s2_top), (x_cross_top + lb_mm * 0.45, y_elev + h_kol + 260.0), (x_cross_top + lb_mm * 0.55, y_elev + h_kol + 260.0)],
                f"İç Köşe Çapraz Kenetlenme (lb={int(round(lb_mm))} mm)",
                LayerName.YAZI_ANTET,
                text_height=74.0,
            )
        )
        scene.add(
            Leader(
                [(l_s1 + l_kol * 0.62, y_waist_start + 0.62 * (y_s2_bot - y_waist_start)), (l_s1 + l_kol * 0.72, y_elev + h_kol * 0.28), (l_s1 + l_kol * 0.80, y_elev + h_kol * 0.28)],
                f"Asal: Ø{main_d}/{main_s} | Dağıtma: Ø{dist_d}/{dist_s}",
                LayerName.YAZI_ANTET,
                text_height=74.0,
            )
        )

        # =====================================================================
        # 2. ALTTA — A-A MERDİVEN KOLU ENKESİTİ (B x hp, TRUE 1:1 MM)
        # =====================================================================
        sx0 = (l_top - col_w) / 2.0
        sy0 = 0.0
        scene.add(Polyline([(sx0, sy0), (sx0 + col_w, sy0), (sx0 + col_w, sy0 + hp), (sx0, sy0 + hp)], LayerName.BETON, closed=True))

        # Asal donatı daireleri (s_asal aralığıyla) + yatay dağıtma donatısı
        bar_r = max(main_d / 2.0, 5.5)
        y_sec_bar = sy0 + cover + bar_r
        y_sec_dist = y_sec_bar + bar_r + dist_d / 2.0 + 3.0
        n_bars_sec = max(int((col_w - 2.0 * cover) / max(float(main_s), 50.0)) + 1, 3)
        for i in range(n_bars_sec):
            bx = sx0 + cover + bar_r + i * (col_w - 2.0 * (cover + bar_r)) / max(n_bars_sec - 1, 1)
            scene.add(Circle(bx, y_sec_bar, bar_r, LayerName.DONATI_BOYUNA, filled=True))

        # Yatay dağıtma donatısı çubuğu (uç gönyeli)
        scene.add(
            Polyline(
                [
                    (sx0 + cover, y_sec_dist + 35.0),
                    (sx0 + cover, y_sec_dist),
                    (sx0 + col_w - cover, y_sec_dist),
                    (sx0 + col_w - cover, y_sec_dist + 35.0),
                ],
                LayerName.ETRIYE_CIROZ,
                closed=False,
                lineweight_override=0.28,
            )
        )

        # A-A Enkesit ölçüleri ve başlık
        scene.add(Dimension(sx0, sy0, sx0 + col_w, sy0, offset=-210.0, text_height=78.0))
        scene.add(Dimension(sx0 + col_w, sy0, sx0 + col_w, sy0 + hp, offset=-210.0, text_height=78.0))
        scene.add(
            Text(
                sx0 + col_w / 2.0,
                sy0 + hp + 260.0,
                f"A-A MERDİVEN KOLU ENKESİTİ (B={int(col_w)} mm × hp={int(hp)} mm | c={int(cover)} mm)",
                LayerName.YAZI_ANTET,
                height=92.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(sx0 + col_w * 0.78, y_sec_bar), (sx0 + col_w + 180.0, sy0 + 35.0), (sx0 + col_w + 250.0, sy0 + 35.0)],
                f"Asal: Ø{main_d}/{main_s} | Dağıtma: Ø{dist_d}/{dist_s}",
                LayerName.YAZI_ANTET,
                text_height=74.0,
            )
        )

        return scene
