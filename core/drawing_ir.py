"""Tek kaynaklı vektörel ara gösterim (Single Source of Truth — DrawingScene).

Tüm yapı elemanı modülleri geometrilerini mm cinsinden (sol-alt orijin, +X sağa, +Y yukarı)
bu ara gösterime aktarır. SVG, DXF ve PDF motorları aynı DrawingScene nesnesini tüketir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Tuple, Union

from core.constants import LayerName

Point2D = Tuple[float, float]


@dataclass
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    layer: LayerName
    dashed: bool = False
    lineweight_override: Optional[float] = None


@dataclass
class Polyline:
    points: List[Point2D]
    layer: LayerName
    closed: bool = False
    fill_color: Optional[str] = None
    lineweight_override: Optional[float] = None


@dataclass
class Circle:
    cx: float
    cy: float
    r: float
    layer: LayerName
    filled: bool = False


@dataclass
class Arc:
    cx: float
    cy: float
    r: float
    start_angle_deg: float  # 0 = +X, saat yönünün tersi (CAD standardı)
    end_angle_deg: float
    layer: LayerName


@dataclass
class Text:
    x: float
    y: float
    content: str
    layer: LayerName = LayerName.YAZI_ANTET
    height: float = 120.0
    align: str = "left"      # left | center | right
    valign: str = "bottom"   # bottom | middle | top
    rotation: float = 0.0    # derece (saat yönünün tersi)
    bold: bool = False


@dataclass
class Dimension:
    """Doğrusal ölçülendirme ilkel nesnesi (mimari tik/ok ile render edilir)."""

    x1: float
    y1: float
    x2: float
    y2: float
    offset: float = 300.0         # Ölçü çizgisinin ölçülen hattan dik mesafesi (+: sola/yukarı)
    text: Optional[str] = None    # Boş bırakılırsa mesafe unit_display'e göre otomatik yazılır
    layer: LayerName = LayerName.OLCU
    text_height: float = 100.0
    extension_gap: float = 40.0
    extension_overshoot: float = 70.0


@dataclass
class Leader:
    """Oklu donatı poz veya detay çağrı çizgisi."""

    points: List[Point2D]
    text: str
    layer: LayerName = LayerName.YAZI_ANTET
    text_height: float = 100.0


@dataclass
class AxisMarker:
    """Yapısal aks balonu ve etiketi."""

    x: float
    y: float
    label: str
    radius: float = 160.0
    layer: LayerName = LayerName.AKS


Entity = Union[Line, Polyline, Circle, Arc, Text, Dimension, Leader, AxisMarker]


@dataclass
class TitleBlock:
    project_name: str = "TBDY 2018 Betonarme Uygulama Projesi"
    element_type_tr: str = "Betonarme Eleman"
    element_code: str = "E101"
    section_summary: str = "-"
    concrete_class: str = "C30"
    steel_class: str = "B420C"
    regulation: str = "TBDY 2018 / TS 500"
    scale_text: str = "1/50"
    designer: str = "İnş. Müh."
    sheet_no: str = "S-01"
    date_str: str = field(default_factory=lambda: date.today().strftime("%d.%m.%Y"))
    compliance_summary: str = "UYGUN"


@dataclass
class DrawingScene:
    """SVG, DXF ve PDF motorlarının ortak girdisi."""

    title_block: TitleBlock
    entities: List[Entity] = field(default_factory=list)
    unit_display: str = "cm"  # "cm" veya "mm"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add(self, entity: Entity) -> None:
        self.entities.append(entity)

    def extend(self, entities: List[Entity]) -> None:
        self.entities.extend(entities)

    def format_length(self, mm_value: float) -> str:
        """mm uzunluğu seçili gösterim birimine (cm veya mm) biçimlendirir."""
        if self.unit_display == "cm":
            cm_val = mm_value / 10.0
            if abs(cm_val - round(cm_val)) < 1e-3:
                return f"{int(round(cm_val))}"
            return f"{cm_val:.1f}"
        if abs(mm_value - round(mm_value)) < 1e-3:
            return f"{int(round(mm_value))}"
        return f"{mm_value:.1f}"

    def bounds(self) -> Tuple[float, float, float, float]:
        """Sahnedeki tüm varlıkların (min_x, min_y, max_x, max_y) sınır kutusunu hesaplar."""
        if not self.entities:
            return (0.0, 0.0, 1000.0, 1000.0)

        xs: List[float] = []
        ys: List[float] = []

        for ent in self.entities:
            if isinstance(ent, Line):
                xs.extend([ent.x1, ent.x2])
                ys.extend([ent.y1, ent.y2])
            elif isinstance(ent, Polyline):
                for px, py in ent.points:
                    xs.append(px)
                    ys.append(py)
            elif isinstance(ent, Circle):
                xs.extend([ent.cx - ent.r, ent.cx + ent.r])
                ys.extend([ent.cy - ent.r, ent.cy + ent.r])
            elif isinstance(ent, Arc):
                xs.extend([ent.cx - ent.r, ent.cx + ent.r])
                ys.extend([ent.cy - ent.r, ent.cy + ent.r])
            elif isinstance(ent, Text):
                approx_w = max(len(ent.content), 1) * ent.height * 0.6
                if ent.align == "center":
                    xs.extend([ent.x - approx_w / 2.0, ent.x + approx_w / 2.0])
                elif ent.align == "right":
                    xs.extend([ent.x - approx_w, ent.x])
                else:
                    xs.extend([ent.x, ent.x + approx_w])
                ys.extend([ent.y - ent.height * 0.3, ent.y + ent.height * 1.2])
            elif isinstance(ent, Dimension):
                dx = ent.x2 - ent.x1
                dy = ent.y2 - ent.y1
                length = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / length, dx / length
                p1x = ent.x1 + nx * ent.offset
                p1y = ent.y1 + ny * ent.offset
                p2x = ent.x2 + nx * ent.offset
                p2y = ent.y2 + ny * ent.offset
                pad = ent.text_height * 1.6
                xs.extend([ent.x1, ent.x2, p1x - pad, p1x + pad, p2x - pad, p2x + pad])
                ys.extend([ent.y1, ent.y2, p1y - pad, p1y + pad, p2y - pad, p2y + pad])
            elif isinstance(ent, Leader):
                for px, py in ent.points:
                    xs.append(px)
                    ys.append(py)
                if ent.points:
                    lx, ly = ent.points[-1]
                    xs.append(lx + len(ent.text) * ent.text_height * 0.6)
                    ys.extend([ly - ent.text_height, ly + ent.text_height * 1.2])
            elif isinstance(ent, AxisMarker):
                xs.extend([ent.x - ent.radius, ent.x + ent.radius])
                ys.extend([ent.y - ent.radius, ent.y + ent.radius])

        if not xs or not ys:
            return (0.0, 0.0, 1000.0, 1000.0)

        return (min(xs), min(ys), max(xs), max(ys))


@dataclass(frozen=True)
class DimensionGeometry:
    """Ölçü çizgisinin tüm render motorları için ortak ayrıştırılmış geometrisi."""

    ext1_start: Point2D
    ext1_end: Point2D
    ext2_start: Point2D
    ext2_end: Point2D
    dim_start: Point2D
    dim_end: Point2D
    tick1_start: Point2D
    tick1_end: Point2D
    tick2_start: Point2D
    tick2_end: Point2D
    text_pos: Point2D
    text_angle_deg: float
    label: str


def decompose_dimension(dim: Dimension, scene: DrawingScene) -> DimensionGeometry:
    """Bir Dimension nesnesini uzatma çizgileri, ölçü hattı, 45° tikler ve metin konumuna ayırır."""
    dx = dim.x2 - dim.x1
    dy = dim.y2 - dim.y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        length = 1.0
        ux, uy = 1.0, 0.0
    else:
        ux, uy = dx / length, dy / length

    nx, ny = -uy, ux
    sign = 1.0 if dim.offset >= 0 else -1.0

    ext1_start = (dim.x1 + nx * sign * dim.extension_gap, dim.y1 + ny * sign * dim.extension_gap)
    ext1_end = (
        dim.x1 + nx * (dim.offset + sign * dim.extension_overshoot),
        dim.y1 + ny * (dim.offset + sign * dim.extension_overshoot),
    )
    ext2_start = (dim.x2 + nx * sign * dim.extension_gap, dim.y2 + ny * sign * dim.extension_gap)
    ext2_end = (
        dim.x2 + nx * (dim.offset + sign * dim.extension_overshoot),
        dim.y2 + ny * (dim.offset + sign * dim.extension_overshoot),
    )

    p1 = (dim.x1 + nx * dim.offset, dim.y1 + ny * dim.offset)
    p2 = (dim.x2 + nx * dim.offset, dim.y2 + ny * dim.offset)

    # 45 derece mimari tik işareti
    tx = (ux + nx) / math.sqrt(2.0)
    ty = (uy + ny) / math.sqrt(2.0)
    tick_half = dim.text_height * 0.45

    tick1_start = (p1[0] - tx * tick_half, p1[1] - ty * tick_half)
    tick1_end = (p1[0] + tx * tick_half, p1[1] + ty * tick_half)
    tick2_start = (p2[0] - tx * tick_half, p2[1] - ty * tick_half)
    tick2_end = (p2[0] + tx * tick_half, p2[1] + ty * tick_half)

    angle_deg = math.degrees(math.atan2(dy, dx))
    text_nx, text_ny = nx, ny
    if angle_deg > 90.0:
        angle_deg -= 180.0
        text_nx, text_ny = -nx, -ny
    elif angle_deg <= -90.0:
        angle_deg += 180.0
        text_nx, text_ny = -nx, -ny

    mid_x = (p1[0] + p2[0]) / 2.0 + text_nx * (dim.text_height * 0.45)
    mid_y = (p1[1] + p2[1]) / 2.0 + text_ny * (dim.text_height * 0.45)

    label = dim.text if dim.text is not None else scene.format_length(length)

    return DimensionGeometry(
        ext1_start=ext1_start,
        ext1_end=ext1_end,
        ext2_start=ext2_start,
        ext2_end=ext2_end,
        dim_start=p1,
        dim_end=p2,
        tick1_start=tick1_start,
        tick1_end=tick1_end,
        tick2_start=tick2_start,
        tick2_end=tick2_end,
        text_pos=(mid_x, mid_y),
        text_angle_deg=angle_deg,
        label=label,
    )

