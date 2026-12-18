"""Kolon çizim modülü — TBDY 2018 Madde 7.3 tam boykesit, A-A enkesit, 135° etriye ve çiroz detayları."""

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


class ColumnBuilder(BaseElementBuilder):
    element_type = "column"
    element_type_tr = "Betonarme Kolon"

    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        bx = float(data.get("bx_mm", 400.0))
        by = float(data.get("by_mm", 600.0))
        ln = float(data.get("clear_height_mm", 3000.0))
        ndm_kn = float(data.get("ndm_kn", 1800.0))
        cover = float(data.get("cover_mm", 35.0))
        bar_n = int(data.get("bar_count", 12))
        bar_d = int(data.get("bar_dia_mm", 16))
        st_d = int(data.get("stirrup_dia_mm", 8))
        s_conf = int(data.get("stirrup_spacing_conf_mm", 90))
        s_mid = int(data.get("stirrup_spacing_mid_mm", 180))

        lc = min(max(bx, by, ln / 6.0, 500.0), ln / 2.0)
        lo = max(ln - 2.0 * lc, 0.0)
        dist_info = distribute_column_bars(bx, by, cover, st_d, bar_d, bar_n)
        nx = dist_info["nx"]
        ny = dist_info["ny"]
        a_max = dist_info["max_spacing_a"]

        tb = self._base_title_block(
            data,
            section_summary=f"{int(bx)}×{int(by)} mm | ln={int(ln)} mm | Ndm={int(ndm_kn)} kN",
            report=report,
            scale_text="1/50 — 1/20",
        )
        scene = DrawingScene(title_block=tb, unit_display=str(data.get("unit_display", "cm")))

        # =====================================================================
        # 1. SOL TARAF — KOLON BOYKESİTİ ([0 .. bx] x [0 .. ln])
        # =====================================================================
        slab_bot_h = 300.0
        beam_top_h = 420.0
        wing = 280.0
        filiz_ext = 680.0

        # Kolon merkez aksı
        scene.add(Line(bx / 2.0, -slab_bot_h - 160.0, bx / 2.0, ln + beam_top_h + 380.0, LayerName.AKS))
        scene.add(AxisMarker(bx / 2.0, ln + beam_top_h + 530.0, "S1", radius=135.0))

        # Alt döşeme/temel sınırı, kolon gövdesi ve üst kat kiriş/döşeme sınırı (BETON)
        scene.add(
            Polyline(
                [
                    (-wing, -slab_bot_h),
                    (bx + wing, -slab_bot_h),
                    (bx + wing, 0.0),
                    (bx, 0.0),
                    (bx, ln),
                    (bx + wing, ln),
                    (bx + wing, ln + beam_top_h),
                    (-wing, ln + beam_top_h),
                    (-wing, ln),
                    (0.0, ln),
                    (0.0, 0.0),
                    (-wing, 0.0),
                ],
                LayerName.BETON,
                closed=True,
            )
        )
        # Kat yüzü referans çizgileri
        scene.add(Line(0.0, 0.0, bx, 0.0, LayerName.BETON, dashed=True, lineweight_override=0.18))
        scene.add(Line(0.0, ln, bx, ln, LayerName.BETON, dashed=True, lineweight_override=0.18))

        # Boyuna donatılar (nx adet düşey hat — alttan üst kat filizine kadar)
        bar_inset = cover + st_d + bar_d / 2.0
        x_bars: List[float] = [
            bar_inset + i * (bx - 2.0 * bar_inset) / max(nx - 1, 1) for i in range(nx)
        ]
        # Orta bölgede bindirme (ek) bölgesi: TBDY 2018 §7.3.2.2 (kolon orta üçte birlik bölgesi)
        splice_len = min(max(40.0 * bar_d, 500.0), max(lo * 0.75, 450.0))
        splice_y0 = (ln - splice_len) / 2.0
        splice_y1 = (ln + splice_len) / 2.0

        for idx, xb in enumerate(x_bars):
            # Ana boyuna donatı (alt döşeme içinden üst kat filizine)
            scene.add(Line(xb, -slab_bot_h + 50.0, xb, ln + filiz_ext, LayerName.DONATI_BOYUNA))
            # Orta bölgede bindirme çift çizgisi (iç tarafa küçük ofsetle)
            lap_dx = 14.0 if idx < nx / 2.0 else -14.0
            scene.add(
                Polyline(
                    [
                        (xb + lap_dx, splice_y0),
                        (xb + lap_dx, splice_y1 - 35.0),
                        (xb, splice_y1),
                    ],
                    LayerName.DONATI_BOYUNA,
                    closed=False,
                    lineweight_override=0.40,
                )
            )

        # Etriyeler: Alt sarılma (0..lc), Orta bölge (lc..ln-lc), Üst sarılma (ln-lc..ln) + Birleşim bölgesi
        # Alt sarılma bölgesi (ilk etriye döşeme yüzünden 50 mm)
        y_cur = 50.0
        while y_cur <= lc + 1e-3 and y_cur < ln - 40.0:
            scene.add(Line(cover, y_cur, bx - cover, y_cur, LayerName.ETRIYE_CIROZ))
            y_cur += max(float(s_conf), 40.0)

        # Orta bölge etriyeleri
        if lo > 20.0:
            y_cur = lc + max(float(s_mid), 50.0)
            while y_cur < ln - lc - 20.0:
                scene.add(Line(cover, y_cur, bx - cover, y_cur, LayerName.ETRIYE_CIROZ))
                y_cur += max(float(s_mid), 50.0)

        # Üst sarılma bölgesi (üst kiriş yüzünden 50 mm aşağı başlayarak)
        y_cur = ln - 50.0
        while y_cur >= ln - lc - 1e-3 and y_cur > 40.0:
            scene.add(Line(cover, y_cur, bx - cover, y_cur, LayerName.ETRIYE_CIROZ))
            y_cur -= max(float(s_conf), 40.0)

        # Kiriş-kolon birleşim bölgesi etriyeleri (TBDY 2018 §7.5)
        y_cur = ln + 70.0
        while y_cur < ln + beam_top_h - 50.0:
            scene.add(Line(cover, y_cur, bx - cover, y_cur, LayerName.ETRIYE_CIROZ))
            y_cur += max(float(s_conf), 80.0)

        # Sarılma bölge sınır çizgileri (AKS)
        scene.add(Line(-120.0, lc, bx + 140.0, lc, LayerName.AKS))
        scene.add(Line(-120.0, ln - lc, bx + 140.0, ln - lc, LayerName.AKS))

        # A — A Kesit alma çizgisi (kolon orta yüksekliğinde)
        y_sec = ln * 0.50
        scene.add(Line(-190.0, y_sec, bx + 200.0, y_sec, LayerName.AKS, lineweight_override=0.25))
        scene.add(Polyline([(-190.0, y_sec), (-190.0, y_sec + 95.0), (-218.0, y_sec + 60.0)], LayerName.YAZI_ANTET))
        scene.add(Polyline([(bx + 200.0, y_sec), (bx + 200.0, y_sec + 95.0), (bx + 228.0, y_sec + 60.0)], LayerName.YAZI_ANTET))
        scene.add(Text(-190.0, y_sec + 125.0, "A", LayerName.YAZI_ANTET, height=105.0, align="center", bold=True))
        scene.add(Text(bx + 200.0, y_sec + 125.0, "A", LayerName.YAZI_ANTET, height=105.0, align="center", bold=True))

        # Boykesit kademeli ölçülendirmeleri (OLCU — gerçek AutoCAD DIM)
        scene.add(Dimension(0.0, 0.0, 0.0, lc, offset=420.0, text_height=82.0))
        if lo > 1.0:
            scene.add(Dimension(0.0, lc, 0.0, ln - lc, offset=420.0, text_height=82.0))
        scene.add(Dimension(0.0, ln - lc, 0.0, ln, offset=420.0, text_height=82.0))
        scene.add(Dimension(0.0, 0.0, 0.0, ln, offset=680.0, text_height=88.0))
        scene.add(Dimension(0.0, -slab_bot_h, bx, -slab_bot_h, offset=-240.0, text_height=85.0))

        # Boykesit bölge ve filiz etiketleri
        scene.add(
            Leader(
                [(bx - cover, lc * 0.5), (bx + 180.0, lc * 0.5), (bx + 240.0, lc * 0.5)],
                f"Sarılma: Ø{st_d}/{s_conf} (lc={int(lc)})",
                LayerName.YAZI_ANTET,
                text_height=78.0,
            )
        )
        scene.add(
            Leader(
                [(bx - cover, ln * 0.56), (bx + 180.0, ln * 0.56), (bx + 240.0, ln * 0.56)],
                f"Orta: Ø{st_d}/{s_mid} | Bindirme (lb={int(splice_len)})",
                LayerName.YAZI_ANTET,
                text_height=78.0,
            )
        )
        scene.add(
            Leader(
                [(bx - cover, ln - lc * 0.5), (bx + 180.0, ln - lc * 0.5), (bx + 240.0, ln - lc * 0.5)],
                f"Sarılma: Ø{st_d}/{s_conf} (lc={int(lc)})",
                LayerName.YAZI_ANTET,
                text_height=78.0,
            )
        )
        scene.add(
            Leader(
                [(x_bars[-1], ln + filiz_ext * 0.78), (bx + 180.0, ln + filiz_ext * 0.85), (bx + 240.0, ln + filiz_ext * 0.85)],
                f"Üst Kat Filizi ({bar_n}Ø{bar_d})",
                LayerName.YAZI_ANTET,
                text_height=80.0,
            )
        )

        scene.add(
            Text(
                bx / 2.0,
                ln + beam_top_h + 740.0,
                f"{tb.element_code} KOLON BOYKESİTİ ({int(bx)}×{int(by)} mm | {tb.concrete_class} / {tb.steel_class})",
                LayerName.YAZI_ANTET,
                height=110.0,
                align="center",
                bold=True,
            )
        )

        # =====================================================================
        # 2. SAĞ TARAF — A-A ENKESİTİ (TRUE 1:1 MM, bx x by)
        # =====================================================================
        sx0 = bx + 1950.0
        sy0 = (ln - by) / 2.0

        # Beton kesiti (BETON)
        scene.add(
            Polyline(
                [(sx0, sy0), (sx0 + bx, sy0), (sx0 + bx, sy0 + by), (sx0, sy0 + by)],
                LayerName.BETON,
                closed=True,
            )
        )

        # Dış 135° kancalı etriye (ETRIYE_CIROZ)
        ex0 = sx0 + cover
        ex1 = sx0 + bx - cover
        ey0 = sy0 + cover
        ey1 = sy0 + by - cover
        scene.add(
            Polyline(
                [(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)],
                LayerName.ETRIYE_CIROZ,
                closed=True,
                lineweight_override=0.30,
            )
        )

        # 135° deprem kanca kolları (sağ üst köşeden içeriye 45°)
        hook_len = min(max(6.0 * st_d, 75.0), min(bx, by) * 0.25)
        d45 = hook_len / math.sqrt(2.0)
        scene.add(Line(ex1 - 6.0, ey1, ex1 - 6.0 - d45, ey1 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))
        scene.add(Line(ex1, ey1 - 16.0, ex1 - d45, ey1 - 16.0 - d45, LayerName.ETRIYE_CIROZ, lineweight_override=0.30))

        # Boyuna donatıların 4 kenara simetrik yerleşimi
        bar_r = max(bar_d / 2.0, 6.5)
        edge_off = cover + st_d + bar_r
        xs_sec = [sx0 + edge_off + i * (bx - 2.0 * edge_off) / max(nx - 1, 1) for i in range(nx)]
        ys_sec = [sy0 + edge_off + j * (by - 2.0 * edge_off) / max(ny - 1, 1) for j in range(ny)]

        placed: List[Tuple[float, float]] = []
        # Alt ve üst kenarlar
        for cx in xs_sec:
            placed.append((cx, ys_sec[0]))
            placed.append((cx, ys_sec[-1]))
        # Sol ve sağ kenar ara donatıları
        for cy in ys_sec[1:-1]:
            placed.append((xs_sec[0], cy))
            placed.append((xs_sec[-1], cy))

        for cx, cy in placed:
            scene.add(Circle(cx, cy, bar_r, LayerName.DONATI_BOYUNA, filled=True))

        # İç Çirozlar (ETRIYE_CIROZ): ara boyuna donatıları bağlayan yatay/düşey çirozlar
        tie_hook = 26.0
        # Düşey çirozlar (alt-üst ara donatılar için)
        for cx in xs_sec[1:-1]:
            scene.add(Line(cx, ey0, cx, ey1, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
            scene.add(Line(cx, ey1, cx + tie_hook * 0.7, ey1 - tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
            scene.add(Line(cx, ey0, cx - tie_hook * 0.7, ey0 + tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))

        # Yatay çirozlar (sol-sağ ara donatılar için)
        for cy in ys_sec[1:-1]:
            scene.add(Line(ex0, cy, ex1, cy, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
            scene.add(Line(ex1, cy, ex1 - tie_hook * 0.7, cy - tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))
            scene.add(Line(ex0, cy, ex0 + tie_hook * 0.7, cy + tie_hook * 0.7, LayerName.ETRIYE_CIROZ, lineweight_override=0.25))

        # A-A Enkesit ölçülendirmeleri (gerçek AutoCAD DIM)
        scene.add(Dimension(sx0, sy0, sx0 + bx, sy0, offset=-240.0, text_height=85.0))
        scene.add(Dimension(sx0 + bx, sy0, sx0 + bx, sy0 + by, offset=-240.0, text_height=85.0))

        # A-A Enkesit başlık ve çağrı etiketleri
        scene.add(
            Text(
                sx0 + bx / 2.0,
                sy0 + by + 230.0,
                f"A-A ENKESİTİ ({int(bx)}×{int(by)} mm)",
                LayerName.YAZI_ANTET,
                height=105.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(xs_sec[-1], ys_sec[-1]), (sx0 + bx + 170.0, sy0 + by + 70.0), (sx0 + bx + 250.0, sy0 + by + 70.0)],
                f"Boyuna: {bar_n}Ø{bar_d} ({nx}×{ny})",
                LayerName.YAZI_ANTET,
                text_height=78.0,
            )
        )
        scene.add(
            Leader(
                [(ex1 - d45 * 0.6, ey1 - d45 * 0.6), (sx0 + bx + 170.0, sy0 + by * 0.62), (sx0 + bx + 250.0, sy0 + by * 0.62)],
                f"Etriye/Çiroz: Ø{st_d}/{s_conf}/{s_mid} (135°)",
                LayerName.YAZI_ANTET,
                text_height=78.0,
            )
        )
        scene.add(
            Text(
                sx0 + bx / 2.0,
                sy0 - 440.0,
                f"Paspayı c = {int(cover)} mm | Çiroz a = {int(round(a_max))} mm",
                LayerName.YAZI_ANTET,
                height=78.0,
                align="center",
            )
        )

        return scene
