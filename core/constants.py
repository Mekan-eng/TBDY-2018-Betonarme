"""TS 500 / TBDY 2018 malzeme sabitleri, donatı tabloları ve CAD katman standartları."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Tuple


class LayerName(str, Enum):
    """AutoCAD uyumlu 6 standart mühendislik katmanı."""

    BETON = "BETON"
    DONATI_BOYUNA = "DONATI_BOYUNA"
    ETRIYE_CIROZ = "ETRIYE_CIROZ"
    OLCU = "OLCU"
    YAZI_ANTET = "YAZI_ANTET"
    AKS = "AKS"


@dataclass(frozen=True)
class LayerStyle:
    name: LayerName
    aci_color: int
    linetype: str
    lineweight_mm: float  # mm (ezdxf'te *100 olarak kullanılır: 0.35 -> 35)
    svg_dark: str
    svg_light: str
    pdf_rgb: Tuple[float, float, float]
    description: str

    @property
    def dxf_lineweight(self) -> int:
        return int(round(self.lineweight_mm * 100))


CAD_LAYERS: Dict[LayerName, LayerStyle] = {
    LayerName.BETON: LayerStyle(
        name=LayerName.BETON,
        aci_color=7,
        linetype="CONTINUOUS",
        lineweight_mm=0.35,
        svg_dark="#F1F5F9",
        svg_light="#111827",
        pdf_rgb=(0.07, 0.09, 0.15),
        description="Betonarme dış kontur, kalıp sınırları ve kesit çizgileri",
    ),
    LayerName.DONATI_BOYUNA: LayerStyle(
        name=LayerName.DONATI_BOYUNA,
        aci_color=1,
        linetype="CONTINUOUS",
        lineweight_mm=0.50,
        svg_dark="#FF4D4F",
        svg_light="#C81E1E",
        pdf_rgb=(0.78, 0.12, 0.12),
        description="Boyuna donatılar, kanca/gönyeler ve kesit donatı daireleri",
    ),
    LayerName.ETRIYE_CIROZ: LayerStyle(
        name=LayerName.ETRIYE_CIROZ,
        aci_color=5,
        linetype="CONTINUOUS",
        lineweight_mm=0.25,
        svg_dark="#38BDF8",
        svg_light="#0052CC",
        pdf_rgb=(0.00, 0.32, 0.80),
        description="Etriyeler, çirozlar, 135 derece kancalar ve dağıtma donatıları",
    ),
    LayerName.OLCU: LayerStyle(
        name=LayerName.OLCU,
        aci_color=3,
        linetype="CONTINUOUS",
        lineweight_mm=0.18,
        svg_dark="#4ADE80",
        svg_light="#047857",
        pdf_rgb=(0.02, 0.47, 0.34),
        description="Ölçü çizgileri, tik/ok uçları ve ölçü metinleri",
    ),
    LayerName.YAZI_ANTET: LayerStyle(
        name=LayerName.YAZI_ANTET,
        aci_color=2,
        linetype="CONTINUOUS",
        lineweight_mm=0.25,
        svg_dark="#FACC15",
        svg_light="#1F2937",
        pdf_rgb=(0.12, 0.16, 0.22),
        description="Poz etiketleri, kesit başlıkları, pafta çerçevesi ve antet",
    ),
    LayerName.AKS: LayerStyle(
        name=LayerName.AKS,
        aci_color=8,
        linetype="CENTER",
        lineweight_mm=0.13,
        svg_dark="#94A3B8",
        svg_light="#6B7280",
        pdf_rgb=(0.42, 0.45, 0.50),
        description="Yapısal akslar ve aks balonları",
    ),
}


@dataclass(frozen=True)
class ConcreteGrade:
    name: str
    fck: float   # MPa (karakteristik silindir basınç dayanımı)
    fcd: float   # MPa (fck / 1.5)
    fctk: float  # MPa (0.35 * sqrt(fck))
    fctd: float  # MPa (fctk / 1.5)
    ec: float    # MPa (elastisite modülü)


# TS 500 Tablo 3.2 değerleri (C20 dahil — TBDY 2018 §7.2.5.1 uyarısı/reddi verebilmek için)
CONCRETE_GRADES: Dict[str, ConcreteGrade] = {
    "C20": ConcreteGrade("C20", 20.0, 13.3, 1.6, 1.0, 28500.0),
    "C25": ConcreteGrade("C25", 25.0, 16.7, 1.8, 1.15, 30000.0),
    "C30": ConcreteGrade("C30", 30.0, 20.0, 1.9, 1.25, 32000.0),
    "C35": ConcreteGrade("C35", 35.0, 23.3, 2.1, 1.40, 33000.0),
    "C40": ConcreteGrade("C40", 40.0, 26.7, 2.2, 1.45, 34000.0),
    "C45": ConcreteGrade("C45", 45.0, 30.0, 2.3, 1.55, 36000.0),
    "C50": ConcreteGrade("C50", 50.0, 33.3, 2.5, 1.65, 37000.0),
}


@dataclass(frozen=True)
class SteelGrade:
    name: str
    fyk: float  # MPa
    fyd: float  # MPa (fyk / 1.15)
    es: float   # MPa


STEEL_GRADES: Dict[str, SteelGrade] = {
    "B420C": SteelGrade("B420C", 420.0, 365.0, 200000.0),
    "B500C": SteelGrade("B500C", 500.0, 435.0, 200000.0),
    "S420": SteelGrade("S420", 420.0, 365.0, 200000.0),
}


STANDARD_REBAR_DIAMETERS_MM: Tuple[int, ...] = (8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32)
STANDARD_SCALES: Tuple[int, ...] = (10, 20, 25, 50, 75, 100, 150, 200, 250)


def rebar_area_mm2(diameter_mm: float, count: int = 1) -> float:
    """Belirtilen çap (mm) ve adet için toplam donatı kesit alanı (mm²)."""
    return count * math.pi * (diameter_mm ** 2) / 4.0


def rebar_unit_weight_kg_m(diameter_mm: float) -> float:
    """Donatı birim ağırlığı (kg/m): 0.006165 * d²."""
    return 0.006165 * (diameter_mm ** 2)
