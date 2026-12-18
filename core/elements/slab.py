"""Döşeme çizim modülü — Üstten görünüş (kalıp & donatı planı), X-X (Kısa Yön) ve Y-Y (Uzun Yön) kesitleri, düşük döşeme."""

from __future__ import annotations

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


def _hatch_rect(
    scene: DrawingScene,
    xl: float,
    yb: float,
    xr: float,
    yt: float,
    spacing: float,
    layer: LayerName = LayerName.AKS,
    lineweight: float = 0.13,
) -> None:
    """Dikdörtgen içini 45° eğik tarama çizgileriyle doldurur."""
    c = yb - xr
    c_end = yt - xl
    while c <= c_end:
        x1 = max(xl, yb - c)
        x2 = min(xr, yt - c)
        if x2 - x1 > 1.0:
            scene.add(Line(x1, x1 + c, x2, x2 + c, layer, lineweight_override=lineweight))
        c += spacing


class SlabBuilder(BaseElementBuilder):
    element_type = "slab"
    element_type_tr = "Betonarme Döşeme"

    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        lsn = float(data.get("lsn_mm", data.get("lx_mm", 4200.0)))
        lln = float(data.get("lln_mm", data.get("ly_mm", 5400.0)))
        if lsn > lln:
            lsn, lln = lln, lsn

        bw = float(data.get("support_bw_mm", 300.0))
        hf = float(data.get("thickness_mm", 130.0))
        cover = float(data.get("cover_mm", 20.0))
        alpha_s = float(data.get("alpha_s", 0.50))
        phi_x = int(data.get("main_bar_dia_mm", 10))
        s_x = int(data.get("main_bar_spacing_mm", 150))
        phi_y = int(data.get("dist_bar_dia_mm", 10))
        s_y = int(data.get("dist_bar_spacing_mm", 180))

        is_sunken = bool(data.get("is_sunken_slab", False))
        delta_h = float(data.get("drop_height_mm", 200.0)) if is_sunken else 0.0
        gamma_fill = float(data.get("fill_unit_weight_kn_m3", 14.0))

        m = lln / max(lsn, 1.0)
        behavior_tr = "Çift Doğrultulu" if m <= 2.0 else "Tek Doğrultulu"
        behavior_up = "ÇİFT DOĞRULTULU" if m <= 2.0 else "TEK DOĞRULTULU"

        tb = self._base_title_block(
            data,
            section_summary=f"hf={int(hf)} mm | {int(lsn)}×{int(lln)} mm | {behavior_tr} (m={m:.2f})",
            report=report,
            scale_text="1/50",
        )
        scene = DrawingScene(title_block=tb, unit_display=str(data.get("unit_display", "cm")))

        x_offset_xx = (lln - lsn) / 2.0
        y_base_yy = 0.0
        y_base_xx = 1850.0 + delta_h
        y_plan_base = y_base_xx + 1900.0 + delta_h

        # 1. Üstten Görünüş (Kalıp & Donatı Planı)
        self._draw_top_plan(
            scene=scene,
            x0=x_offset_xx,
            y0=y_plan_base,
            lsn=lsn,
            lln=lln,
            bw=bw,
            hf=hf,
            cover=cover,
            phi_x=phi_x,
            s_x=s_x,
            phi_y=phi_y,
            s_y=s_y,
            is_sunken=is_sunken,
            delta_h=delta_h,
            code=tb.element_code,
        )

        # 2. X-X Kesiti (Kısa Yön)
        self._draw_slab_section(
            scene=scene,
            x0=x_offset_xx,
            y0=y_base_xx,
            ln=lsn,
            bw=bw,
            hf=hf,
            cover=cover,
            in_plane_dia=phi_x,
            in_plane_s=s_x,
            cross_dia=phi_y,
            cross_s=s_y,
            is_outer_layer=True,
            axis_left="A",
            axis_right="B",
            title=f"{tb.element_code} — X-X KESİTİ (KISA YÖN | {behavior_up}, m={m:.2f}, αs={alpha_s:.2f})",
            span_label="lsn",
            in_plane_label="X Yönü",
            cross_label="Y Yönü",
            delta_h=delta_h,
            gamma_fill=gamma_fill,
        )

        # 3. Y-Y Kesiti (Uzun Yön)
        self._draw_slab_section(
            scene=scene,
            x0=0.0,
            y0=y_base_yy,
            ln=lln,
            bw=bw,
            hf=hf,
            cover=cover,
            in_plane_dia=phi_y,
            in_plane_s=s_y,
            cross_dia=phi_x,
            cross_s=s_x,
            is_outer_layer=False,
            axis_left="1",
            axis_right="2",
            title=f"{tb.element_code} — Y-Y KESİTİ (UZUN YÖN | {tb.concrete_class} / {tb.steel_class} | c={int(cover)} mm)",
            span_label="lln",
            in_plane_label="Y Yönü",
            cross_label="X Yönü",
            delta_h=delta_h,
            gamma_fill=gamma_fill,
        )

        return scene

    # ------------------------------------------------------------------
    # ÜSTTEN GÖRÜNÜŞ — KALIP & DONATI PLANI
    # ------------------------------------------------------------------
    def _draw_top_plan(
        self,
        scene: DrawingScene,
        x0: float,
        y0: float,
        lsn: float,
        lln: float,
        bw: float,
        hf: float,
        cover: float,
        phi_x: int,
        s_x: int,
        phi_y: int,
        s_y: int,
        is_sunken: bool,
        delta_h: float,
        code: str,
    ) -> None:
        tot_w = lsn + 2.0 * bw
        tot_h = lln + 2.0 * bw
        xi0, yi0 = x0 + bw, y0 + bw
        xi1, yi1 = xi0 + lsn, yi0 + lln
        xm = xi0 + lsn / 2.0
        ym = yi0 + lln / 2.0

        # Çevre kirişleri (dış kontur + iç net açıklık)
        scene.add(
            Polyline([(x0, y0), (x0 + tot_w, y0), (x0 + tot_w, y0 + tot_h), (x0, y0 + tot_h)], LayerName.BETON, closed=True)
        )
        scene.add(Polyline([(xi0, yi0), (xi1, yi0), (xi1, yi1), (xi0, yi1)], LayerName.BETON, closed=True))

        # Akslar
        ax_l, ax_r = x0 + bw / 2.0, x0 + tot_w - bw / 2.0
        ay_b, ay_t = y0 + bw / 2.0, y0 + tot_h - bw / 2.0
        scene.add(Line(ax_l, y0 - 200.0, ax_l, y0 + tot_h + 240.0, LayerName.AKS))
        scene.add(Line(ax_r, y0 - 200.0, ax_r, y0 + tot_h + 240.0, LayerName.AKS))
        scene.add(Line(x0 - 200.0, ay_b, x0 + tot_w + 240.0, ay_b, LayerName.AKS))
        scene.add(Line(x0 - 200.0, ay_t, x0 + tot_w + 240.0, ay_t, LayerName.AKS))
        scene.add(AxisMarker(ax_l, y0 + tot_h + 380.0, "A", radius=125.0))
        scene.add(AxisMarker(ax_r, y0 + tot_h + 380.0, "B", radius=125.0))
        scene.add(AxisMarker(x0 + tot_w + 380.0, ay_b, "1", radius=125.0))
        scene.add(AxisMarker(x0 + tot_w + 380.0, ay_t, "2", radius=125.0))

        # Ölçüler (gerçek AutoCAD DIM)
        scene.add(Dimension(x0, y0, xi0, y0, offset=-250.0, text_height=78.0))
        scene.add(Dimension(xi0, y0, xi1, y0, offset=-250.0, text_height=82.0))
        scene.add(Dimension(xi1, y0, x0 + tot_w, y0, offset=-250.0, text_height=78.0))
        scene.add(Dimension(x0, y0, x0 + tot_w, y0, offset=-470.0, text_height=82.0))
        scene.add(Dimension(x0, y0, x0, y0 + bw, offset=250.0, text_height=78.0))
        scene.add(Dimension(x0, yi0, x0, yi1, offset=250.0, text_height=82.0))
        scene.add(Dimension(x0, yi1, x0, y0 + tot_h, offset=250.0, text_height=78.0))
        scene.add(Dimension(x0, y0, x0, y0 + tot_h, offset=470.0, text_height=82.0))

        # Düşük döşeme köşe taraması
        if is_sunken:
            patch = min(420.0, lsn * 0.14, lln * 0.14)
            for (xa, ya, xb, yb_) in (
                (xi0, yi0, xi0 + patch, yi0 + patch),
                (xi1 - patch, yi0, xi1, yi0 + patch),
                (xi0, yi1 - patch, xi0 + patch, yi1),
                (xi1 - patch, yi1 - patch, xi1, yi1),
            ):
                _hatch_rect(scene, xa, ya, xb, yb_, spacing=95.0)

        # Ortadaki döşeme adı / kalınlık / kot farkı etiketi
        scene.add(
            Text(xm, ym + 150.0, f"{code} / h={hf / 10.0:g} cm", LayerName.YAZI_ANTET, height=85.0, align="center", valign="middle", bold=True)
        )
        if is_sunken:
            scene.add(Text(xm, ym + 20.0, "DÜŞÜK DÖŞEME", LayerName.YAZI_ANTET, height=80.0, align="center", valign="middle", bold=True))
            scene.add(
                Text(xm, ym - 110.0, f"(-Δh = -{int(delta_h)} mm)", LayerName.YAZI_ANTET, height=80.0, align="center", valign="middle", bold=True)
            )

        hook = 90.0
        sx_d, sy_d = 2 * s_x, 2 * s_y
        bend_x = 0.20 * lsn
        bend_y = 0.20 * lln

        # --- X Yönü (Kısa Yön) donatıları ---
        y_xd = ym - lln * 0.18
        y_xp = ym + lln * 0.18
        xa, xb = x0 + cover, x0 + tot_w - cover
        # Düz donatı
        scene.add(
            Polyline([(xa, y_xd + hook), (xa, y_xd), (xb, y_xd), (xb, y_xd + hook)], LayerName.DONATI_BOYUNA, closed=False)
        )
        scene.add(
            Text(xm, y_xd - 95.0, f"X Düz Ø{phi_x}/{sx_d}", LayerName.YAZI_ANTET, height=70.0, align="center", valign="top")
        )
        # Pilye donatı (45° kırılma sembolleri)
        xbl = xi0 + bend_x
        xbr = xi1 - bend_x
        scene.add(Line(xbl, y_xp, xbr, y_xp, LayerName.DONATI_BOYUNA))
        scene.add(Line(xa, y_xp, xbl, y_xp, LayerName.DONATI_BOYUNA, dashed=True, lineweight_override=0.30))
        scene.add(Line(xbr, y_xp, xb, y_xp, LayerName.DONATI_BOYUNA, dashed=True, lineweight_override=0.30))
        scene.add(Polyline([(xa, y_xp - hook), (xa, y_xp)], LayerName.DONATI_BOYUNA, closed=False))
        scene.add(Polyline([(xb, y_xp - hook), (xb, y_xp)], LayerName.DONATI_BOYUNA, closed=False))
        for xk in (xbl, xbr):
            scene.add(Line(xk - 48.0, y_xp - 48.0, xk + 48.0, y_xp + 48.0, LayerName.DONATI_BOYUNA))
        scene.add(
            Text(
                xm,
                y_xp + 95.0,
                f"X Pilye Ø{phi_x}/{sx_d} (0.20·lsn={int(round(bend_x))})",
                LayerName.YAZI_ANTET,
                height=70.0,
                align="center",
                valign="bottom",
            )
        )

        # --- Y Yönü (Uzun Yön) donatıları ---
        x_yd = xm - lsn * 0.28
        x_yp = xm + lsn * 0.28
        ya, yb2 = y0 + cover, y0 + tot_h - cover
        # Düz donatı
        scene.add(
            Polyline([(x_yd + hook, ya), (x_yd, ya), (x_yd, yb2), (x_yd + hook, yb2)], LayerName.DONATI_BOYUNA, closed=False)
        )
        scene.add(
            Text(x_yd - 60.0, ym, f"Y Düz Ø{phi_y}/{sy_d}", LayerName.YAZI_ANTET, height=70.0, align="center", valign="bottom", rotation=90.0)
        )
        # Pilye donatı
        ybl = yi0 + bend_y
        ybt = yi1 - bend_y
        scene.add(Line(x_yp, ybl, x_yp, ybt, LayerName.DONATI_BOYUNA))
        scene.add(Line(x_yp, ya, x_yp, ybl, LayerName.DONATI_BOYUNA, dashed=True, lineweight_override=0.30))
        scene.add(Line(x_yp, ybt, x_yp, yb2, LayerName.DONATI_BOYUNA, dashed=True, lineweight_override=0.30))
        scene.add(Polyline([(x_yp - hook, ya), (x_yp, ya)], LayerName.DONATI_BOYUNA, closed=False))
        scene.add(Polyline([(x_yp - hook, yb2), (x_yp, yb2)], LayerName.DONATI_BOYUNA, closed=False))
        for yk in (ybl, ybt):
            scene.add(Line(x_yp - 48.0, yk - 48.0, x_yp + 48.0, yk + 48.0, LayerName.DONATI_BOYUNA))
        scene.add(
            Text(
                x_yp + 130.0,
                ym,
                f"Y Pilye Ø{phi_y}/{sy_d} (0.20·lln={int(round(bend_y))})",
                LayerName.YAZI_ANTET,
                height=70.0,
                align="center",
                valign="bottom",
                rotation=90.0,
            )
        )

        # Başlık ve özet bandı
        scene.add(
            Text(
                x0 + tot_w / 2.0,
                y0 + tot_h + 600.0,
                "ÜSTTEN GÖRÜNÜŞ (KALIP & DONATI PLANI)",
                LayerName.YAZI_ANTET,
                height=105.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Text(
                x0 + tot_w / 2.0,
                y0 - 700.0,
                f"X: Ø{phi_x}/{sx_d} Düz + Ø{phi_x}/{sx_d} Pilye | Y: Ø{phi_y}/{sy_d} Düz + Ø{phi_y}/{sy_d} Pilye",
                LayerName.YAZI_ANTET,
                height=80.0,
                align="center",
            )
        )

    # ------------------------------------------------------------------
    # KESİTLER (X-X / Y-Y)
    # ------------------------------------------------------------------
    def _draw_slab_section(
        self,
        scene: DrawingScene,
        x0: float,
        y0: float,
        ln: float,
        bw: float,
        hf: float,
        cover: float,
        in_plane_dia: int,
        in_plane_s: int,
        cross_dia: int,
        cross_s: int,
        is_outer_layer: bool,
        axis_left: str,
        axis_right: str,
        title: str,
        span_label: str,
        in_plane_label: str,
        cross_label: str,
        delta_h: float = 0.0,
        gamma_fill: float = 14.0,
    ) -> None:
        """Sol/sağ mesnet kirişli, 0.25*ln üst donatılı ve noktasal dik donatılı döşeme kesiti çizer."""
        sunken = delta_h > 0.0
        beam_drop = max(320.0, hf * 2.2)
        total_l = bw + ln + bw
        y_top = y0 + hf
        y_bot = y0
        y_beam_bot = y_top - (hf + beam_drop)
        y_beam_top = y_top + delta_h  # Düşük döşemede kiriş üst kotu
        top_ext = 0.25 * ln  # Mesnet yüzünden açıklığa 0.25*ln üst donatı/pilye uzantısı

        # 1. Akslar (AKS)
        ax_l = x0 + bw / 2.0
        ax_r = x0 + bw + ln + bw / 2.0
        scene.add(Line(ax_l, y_beam_bot - 150.0, ax_l, y_beam_top + 430.0, LayerName.AKS))
        scene.add(Line(ax_r, y_beam_bot - 150.0, ax_r, y_beam_top + 430.0, LayerName.AKS))
        scene.add(AxisMarker(ax_l, y_beam_top + 560.0, axis_left, radius=125.0))
        scene.add(AxisMarker(ax_r, y_beam_top + 560.0, axis_right, radius=125.0))

        # 2. Beton konturu
        if sunken:
            outline = [
                (x0, y_beam_bot),
                (x0 + bw, y_beam_bot),
                (x0 + bw, y_bot),
                (x0 + bw + ln, y_bot),
                (x0 + bw + ln, y_beam_bot),
                (x0 + total_l, y_beam_bot),
                (x0 + total_l, y_beam_top),
                (x0 + bw + ln, y_beam_top),
                (x0 + bw + ln, y_top),
                (x0 + bw, y_top),
                (x0 + bw, y_beam_top),
                (x0, y_beam_top),
            ]
        else:
            outline = [
                (x0, y_beam_bot),
                (x0 + bw, y_beam_bot),
                (x0 + bw, y_bot),
                (x0 + bw + ln, y_bot),
                (x0 + bw + ln, y_beam_bot),
                (x0 + total_l, y_beam_bot),
                (x0 + total_l, y_top),
                (x0, y_top),
            ]
        scene.add(Polyline(outline, LayerName.BETON, closed=True))
        scene.add(Line(x0 + bw, y_bot, x0 + bw, y_top, LayerName.BETON, dashed=True, lineweight_override=0.16))
        scene.add(Line(x0 + bw + ln, y_bot, x0 + bw + ln, y_top, LayerName.BETON, dashed=True, lineweight_override=0.16))

        # Düşük döşeme: Hafif dolgu taraması
        if sunken:
            fill_label = f"Hafif Dolgu (Δh={int(delta_h)} mm, γ={gamma_fill:.0f} kN/m³)"
            fill_h = min(60.0, max(delta_h * 0.30, 35.0))
            band_half = (len(fill_label) * fill_h * 0.6 + 120.0) / 2.0
            xl_f, xr_f = x0 + bw, x0 + bw + ln
            xm_f = (xl_f + xr_f) / 2.0
            if xm_f - band_half > xl_f + 80.0:
                # Etiket bandını taramasız bırak (okunabilirlik)
                _hatch_rect(scene, xl_f, y_top, xm_f - band_half, y_beam_top, spacing=140.0)
                _hatch_rect(scene, xm_f + band_half, y_top, xr_f, y_beam_top, spacing=140.0)
            else:
                _hatch_rect(scene, xl_f, y_top, xr_f, y_beam_top, spacing=140.0)
            scene.add(Line(xl_f, y_beam_top, xr_f, y_beam_top, LayerName.BETON, dashed=True, lineweight_override=0.18))
            scene.add(
                Text(
                    xm_f,
                    y_top + delta_h / 2.0,
                    fill_label,
                    LayerName.YAZI_ANTET,
                    height=fill_h,
                    align="center",
                    valign="middle",
                )
            )

        # 3. Donatı kotları
        if is_outer_layer:
            y_bot_bar = y_bot + cover + in_plane_dia / 2.0
            y_top_bar = y_top - cover - in_plane_dia / 2.0
            y_cross_bot = y_bot_bar + in_plane_dia / 2.0 + cross_dia / 2.0 + 3.0
            y_cross_top = y_top_bar - in_plane_dia / 2.0 - cross_dia / 2.0 - 3.0
        else:
            y_bot_bar = y_bot + cover + cross_dia + in_plane_dia / 2.0
            y_top_bar = y_top - cover - cross_dia - in_plane_dia / 2.0
            y_cross_bot = y_bot + cover + cross_dia / 2.0
            y_cross_top = y_top - cover - cross_dia / 2.0

        hook_v = min(max(hf - 2.0 * cover - 15.0, 45.0), 90.0)
        # Düşük döşemede donatılar kiriş gövdesine tam ankrajlanır (daha uzun gönye)
        hook_bot = hook_v * 0.65 if not sunken else min(hf + delta_h - 2.0 * cover - 20.0, 450.0)
        hook_top = hook_v if not sunken else min(hook_v + beam_drop * 0.6, 280.0)

        # Alt düz donatı
        scene.add(
            Polyline(
                [
                    (x0 + cover, y_bot_bar + hook_bot),
                    (x0 + cover, y_bot_bar),
                    (x0 + total_l - cover, y_bot_bar),
                    (x0 + total_l - cover, y_bot_bar + hook_bot),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # Sol mesnet üst donatısı / pilye
        x_left_top_end = x0 + bw + top_ext
        scene.add(
            Polyline(
                [
                    (x0 + cover + 14.0, y_top_bar - hook_top),
                    (x0 + cover + 14.0, y_top_bar),
                    (x_left_top_end, y_top_bar),
                    (x_left_top_end + 45.0, y_top_bar - hook_v * 0.55),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # Sağ mesnet üst donatısı / pilye
        x_right_top_start = x0 + bw + ln - top_ext
        scene.add(
            Polyline(
                [
                    (x_right_top_start - 45.0, y_top_bar - hook_v * 0.55),
                    (x_right_top_start, y_top_bar),
                    (x0 + total_l - cover - 14.0, y_top_bar),
                    (x0 + total_l - cover - 14.0, y_top_bar - hook_top),
                ],
                LayerName.DONATI_BOYUNA,
                closed=False,
            )
        )

        # 4. Diğer yönün noktasal (daire) donatı yerleşimi
        dot_r = max(cross_dia / 2.0, 5.5)
        step_c = max(float(cross_s), 60.0)
        xc = x0 + bw + step_c * 0.5
        while xc < x0 + bw + ln - 30.0:
            scene.add(Circle(xc, y_cross_bot, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
            xc += step_c

        xc = x0 + bw + step_c * 0.5
        while xc <= x_left_top_end - 20.0:
            scene.add(Circle(xc, y_cross_top, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
            xc += step_c

        xc = x0 + bw + ln - step_c * 0.5
        while xc >= x_right_top_start + 20.0:
            scene.add(Circle(xc, y_cross_top, dot_r, LayerName.ETRIYE_CIROZ, filled=True))
            xc -= step_c

        # 5. Ölçülendirmeler
        scene.add(Dimension(x0, y_beam_bot, x0 + bw, y_beam_bot, offset=-210.0, text_height=78.0))
        scene.add(Dimension(x0 + bw, y_beam_bot, x0 + bw + ln, y_beam_bot, offset=-210.0, text_height=82.0))
        scene.add(Dimension(x0 + bw + ln, y_beam_bot, x0 + total_l, y_beam_bot, offset=-210.0, text_height=78.0))
        scene.add(Dimension(x0, y_beam_bot, x0 + total_l, y_beam_bot, offset=-430.0, text_height=82.0))
        top_dim_off = 200.0 if not sunken else 130.0
        scene.add(Dimension(x0 + bw, y_beam_top, x_left_top_end, y_beam_top, offset=top_dim_off, text_height=78.0))
        scene.add(Dimension(x_right_top_start, y_beam_top, x0 + bw + ln, y_beam_top, offset=top_dim_off, text_height=78.0))
        scene.add(Dimension(x0 + total_l, y_bot, x0 + total_l, y_top, offset=-220.0, text_height=80.0))
        if sunken:
            scene.add(Dimension(x0 + total_l, y_top, x0 + total_l, y_beam_top, offset=-220.0, text_height=80.0))

        # 6. Etiketler & Poz Çağrı Okları
        scene.add(
            Text(
                x0 + total_l / 2.0,
                y_beam_top + 790.0,
                title,
                LayerName.YAZI_ANTET,
                height=105.0,
                align="center",
                bold=True,
            )
        )
        scene.add(
            Leader(
                [(x0 + bw + ln * 0.28, y_bot_bar), (x0 + bw + ln * 0.31, y_bot - 135.0), (x0 + bw + ln * 0.35, y_bot - 135.0)],
                f"Alt Düz ({in_plane_label}): Ø{in_plane_dia}/{in_plane_s}",
                LayerName.YAZI_ANTET,
                text_height=76.0,
            )
        )
        scene.add(
            Leader(
                [(x0 + bw + top_ext * 0.65, y_top_bar), (x0 + bw + top_ext * 0.90, y_beam_top + 340.0), (x0 + bw + top_ext * 1.05, y_beam_top + 340.0)],
                f"Üst Mesnet (0.25·{span_label}={int(round(top_ext))}): Ø{in_plane_dia}/{in_plane_s}",
                LayerName.YAZI_ANTET,
                text_height=76.0,
            )
        )
        scene.add(
            Leader(
                [(x0 + bw + ln * 0.56, y_cross_bot), (x0 + bw + ln * 0.59, y_bot - 245.0), (x0 + bw + ln * 0.63, y_bot - 245.0)],
                f"Noktasal ({cross_label}): Ø{cross_dia}/{cross_s}",
                LayerName.YAZI_ANTET,
                text_height=76.0,
            )
        )
