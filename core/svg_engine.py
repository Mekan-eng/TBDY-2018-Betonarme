"""DrawingScene -> Canlı vektörel SVG önizleme motoru."""

from __future__ import annotations

import math
from typing import Dict, List
from xml.sax.saxutils import escape

from core.constants import CAD_LAYERS, LayerName
from core.drawing_ir import (
    Arc,
    AxisMarker,
    Circle,
    Dimension,
    DrawingScene,
    Entity,
    Leader,
    Line,
    Polyline,
    Text,
    decompose_dimension,
)


def _layer_color(layer: LayerName, theme: str) -> str:
    style = CAD_LAYERS[layer]
    return style.svg_dark if theme == "dark" else style.svg_light


def render_svg(scene: DrawingScene, theme: str = "dark") -> str:
    """DrawingScene nesnesini katman gruplu, zoom/pan uyumlu SVG metnine dönüştürür."""
    min_x, min_y, max_x, max_y = scene.bounds()
    width = max(max_x - min_x, 500.0)
    height = max(max_y - min_y, 350.0)
    pad = max(width, height) * 0.08

    vb_x = min_x - pad
    vb_y = -pad
    vb_w = width + 2.0 * pad
    vb_h = height + 2.0 * pad

    # Çizgi kalınlıklarını sahne ölçeğine göre tutarlı ve okunaklı tut
    base_unit = max(vb_w, vb_h) / 900.0

    def sy(y: float) -> float:
        return max_y - y

    def sw(layer: LayerName, override: float | None = None) -> float:
        lw = override if override is not None else CAD_LAYERS[layer].lineweight_mm
        return max(lw * 4.2 * base_unit, base_unit * 0.75)

    groups: Dict[LayerName, List[str]] = {layer: [] for layer in LayerName}

    for ent in scene.entities:
        _append_entity_svg(ent, scene, groups, theme, sy, sw, base_unit)

    bg_color = "#0B1120" if theme == "dark" else "#FFFFFF"
    grid_color = "rgba(148, 163, 184, 0.08)" if theme == "dark" else "rgba(15, 23, 42, 0.06)"
    grid_step = _nice_grid_step(max(width, height))

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{vb_x:.2f} {vb_y:.2f} {vb_w:.2f} {vb_h:.2f}" '
        f'width="100%" height="100%" preserveAspectRatio="xMidYMid meet" '
        f'data-theme="{escape(theme)}">',
        "<defs>",
        f'  <pattern id="cadGrid" width="{grid_step:.2f}" height="{grid_step:.2f}" patternUnits="userSpaceOnUse">',
        f'    <path d="M {grid_step:.2f} 0 L 0 0 0 {grid_step:.2f}" fill="none" stroke="{grid_color}" stroke-width="{base_unit * 0.7:.2f}"/>',
        "  </pattern>",
        "</defs>",
        f'<rect x="{vb_x - vb_w:.2f}" y="{vb_y - vb_h:.2f}" width="{vb_w * 3:.2f}" height="{vb_h * 3:.2f}" fill="{bg_color}"/>',
        f'<rect x="{vb_x - vb_w:.2f}" y="{vb_y - vb_h:.2f}" width="{vb_w * 3:.2f}" height="{vb_h * 3:.2f}" fill="url(#cadGrid)"/>',
    ]

    # Katman çizim sırası: AKS -> BETON -> ETRIYE_CIROZ -> DONATI_BOYUNA -> OLCU -> YAZI_ANTET
    draw_order = [
        LayerName.AKS,
        LayerName.BETON,
        LayerName.ETRIYE_CIROZ,
        LayerName.DONATI_BOYUNA,
        LayerName.OLCU,
        LayerName.YAZI_ANTET,
    ]
    for layer in draw_order:
        items = groups[layer]
        parts.append(f'<g class="cad-layer" data-layer="{layer.value}">')
        parts.extend(items)
        parts.append("</g>")

    parts.append("</svg>")
    return "\n".join(parts)


def _nice_grid_step(span: float) -> float:
    raw = span / 18.0
    magnitude = 10.0 ** math.floor(math.log10(max(raw, 1.0)))
    for factor in (1.0, 2.0, 5.0, 10.0):
        step = magnitude * factor
        if step >= raw:
            return step
    return magnitude * 10.0


def _append_entity_svg(
    ent: Entity,
    scene: DrawingScene,
    groups: Dict[LayerName, List[str]],
    theme: str,
    sy,
    sw,
    base_unit: float,
) -> None:
    if isinstance(ent, Line):
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer, ent.lineweight_override)
        dash = ""
        if ent.dashed or CAD_LAYERS[ent.layer].linetype != "CONTINUOUS":
            dash = f' stroke-dasharray="{base_unit * 14:.1f} {base_unit * 6:.1f} {base_unit * 3:.1f} {base_unit * 6:.1f}"'
        groups[ent.layer].append(
            f'  <line x1="{ent.x1:.2f}" y1="{sy(ent.y1):.2f}" x2="{ent.x2:.2f}" y2="{sy(ent.y2):.2f}" '
            f'stroke="{color}" stroke-width="{stroke_w:.2f}" stroke-linecap="round"{dash}/>'
        )

    elif isinstance(ent, Polyline):
        if len(ent.points) < 2:
            return
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer, ent.lineweight_override)
        pts_str = " ".join(f"{px:.2f},{sy(py):.2f}" for px, py in ent.points)
        fill = ent.fill_color if ent.fill_color else "none"
        tag = "polygon" if ent.closed else "polyline"
        groups[ent.layer].append(
            f'  <{tag} points="{pts_str}" fill="{fill}" stroke="{color}" '
            f'stroke-width="{stroke_w:.2f}" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    elif isinstance(ent, Circle):
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer)
        fill = color if ent.filled else "none"
        groups[ent.layer].append(
            f'  <circle cx="{ent.cx:.2f}" cy="{sy(ent.cy):.2f}" r="{ent.r:.2f}" '
            f'fill="{fill}" stroke="{color}" stroke-width="{stroke_w:.2f}"/>'
        )

    elif isinstance(ent, Arc):
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer)
        a1 = math.radians(ent.start_angle_deg)
        a2 = math.radians(ent.end_angle_deg)
        x1 = ent.cx + ent.r * math.cos(a1)
        y1 = sy(ent.cy + ent.r * math.sin(a1))
        x2 = ent.cx + ent.r * math.cos(a2)
        y2 = sy(ent.cy + ent.r * math.sin(a2))
        delta = (ent.end_angle_deg - ent.start_angle_deg) % 360.0
        large_arc = 1 if delta > 180.0 else 0
        # Y ekseni ters çevrildiği için CAD CCW yayı SVG'de sweep-flag=0 olur
        groups[ent.layer].append(
            f'  <path d="M {x1:.2f} {y1:.2f} A {ent.r:.2f} {ent.r:.2f} 0 {large_arc} 0 {x2:.2f} {y2:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="{stroke_w:.2f}" stroke-linecap="round"/>'
        )

    elif isinstance(ent, Text):
        color = _layer_color(ent.layer, theme)
        anchor = {"left": "start", "center": "middle", "right": "end"}.get(ent.align, "start")
        baseline = {"bottom": "auto", "middle": "central", "top": "hanging"}.get(ent.valign, "auto")
        weight = "700" if ent.bold else "500"
        tx, ty = ent.x, sy(ent.y)
        rot_attr = f' transform="rotate({-ent.rotation:.2f} {tx:.2f} {ty:.2f})"' if abs(ent.rotation) > 1e-3 else ""
        groups[ent.layer].append(
            f'  <text x="{tx:.2f}" y="{ty:.2f}" fill="{color}" font-size="{ent.height:.2f}" '
            f'font-family="JetBrains Mono, Consolas, Segoe UI, sans-serif" font-weight="{weight}" '
            f'text-anchor="{anchor}" dominant-baseline="{baseline}"{rot_attr}>{escape(ent.content)}</text>'
        )

    elif isinstance(ent, Dimension):
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer)
        dg = decompose_dimension(ent, scene)
        for (ax, ay), (bx, by), mult in (
            (dg.ext1_start, dg.ext1_end, 0.75),
            (dg.ext2_start, dg.ext2_end, 0.75),
            (dg.dim_start, dg.dim_end, 1.0),
            (dg.tick1_start, dg.tick1_end, 1.6),
            (dg.tick2_start, dg.tick2_end, 1.6),
        ):
            groups[ent.layer].append(
                f'  <line x1="{ax:.2f}" y1="{sy(ay):.2f}" x2="{bx:.2f}" y2="{sy(by):.2f}" '
                f'stroke="{color}" stroke-width="{stroke_w * mult:.2f}" stroke-linecap="round"/>'
            )
        tx, ty = dg.text_pos[0], sy(dg.text_pos[1])
        rot_attr = f' transform="rotate({-dg.text_angle_deg:.2f} {tx:.2f} {ty:.2f})"' if abs(dg.text_angle_deg) > 1e-3 else ""
        groups[ent.layer].append(
            f'  <text x="{tx:.2f}" y="{ty:.2f}" fill="{color}" font-size="{ent.text_height:.2f}" '
            f'font-family="JetBrains Mono, Consolas, sans-serif" font-weight="600" '
            f'text-anchor="middle" dominant-baseline="central"{rot_attr}>{escape(dg.label)}</text>'
        )

    elif isinstance(ent, Leader):
        if len(ent.points) < 2:
            return
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer, 0.20)
        pts_str = " ".join(f"{px:.2f},{sy(py):.2f}" for px, py in ent.points)
        p0 = ent.points[0]
        p_end = ent.points[-1]
        groups[ent.layer].append(
            f'  <polyline points="{pts_str}" fill="none" stroke="{color}" stroke-width="{stroke_w:.2f}" stroke-linejoin="round"/>'
        )
        groups[ent.layer].append(
            f'  <circle cx="{p0[0]:.2f}" cy="{sy(p0[1]):.2f}" r="{base_unit * 3.0:.2f}" fill="{color}"/>'
        )
        groups[ent.layer].append(
            f'  <text x="{p_end[0] + ent.text_height * 0.25:.2f}" y="{sy(p_end[1]):.2f}" fill="{color}" '
            f'font-size="{ent.text_height:.2f}" font-family="JetBrains Mono, Consolas, sans-serif" '
            f'font-weight="600" text-anchor="start" dominant-baseline="central">{escape(ent.text)}</text>'
        )

    elif isinstance(ent, AxisMarker):
        color = _layer_color(ent.layer, theme)
        stroke_w = sw(ent.layer, 0.22)
        groups[ent.layer].append(
            f'  <circle cx="{ent.x:.2f}" cy="{sy(ent.y):.2f}" r="{ent.radius:.2f}" '
            f'fill="none" stroke="{color}" stroke-width="{stroke_w:.2f}"/>'
        )
        groups[ent.layer].append(
            f'  <text x="{ent.x:.2f}" y="{sy(ent.y):.2f}" fill="{color}" '
            f'font-size="{ent.radius * 1.05:.2f}" font-family="JetBrains Mono, Consolas, sans-serif" '
            f'font-weight="700" text-anchor="middle" dominant-baseline="central">{escape(ent.label)}</text>'
        )
