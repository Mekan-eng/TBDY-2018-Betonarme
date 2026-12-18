"""Yapı elemanı çizim üreticileri kayıt defteri."""

from __future__ import annotations

from typing import Dict

from core.elements.base import BaseElementBuilder
from core.elements.beam import BeamBuilder
from core.elements.column import ColumnBuilder
from core.elements.shear_wall import ShearWallBuilder
from core.elements.slab import SlabBuilder
from core.elements.stair import StairBuilder

ELEMENT_BUILDERS: Dict[str, BaseElementBuilder] = {
    "beam": BeamBuilder(),
    "column": ColumnBuilder(),
    "slab": SlabBuilder(),
    "shear_wall": ShearWallBuilder(),
    "stair": StairBuilder(),
}


def get_element_builder(element_type: str) -> BaseElementBuilder:
    builder = ELEMENT_BUILDERS.get(element_type)
    if builder is None:
        raise KeyError(f"Bilinmeyen yapı elemanı: {element_type}")
    return builder
