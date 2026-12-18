"""Canlı SVG önizleme ve TBDY 2018 uygunluk kontrolü uç noktaları."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Body, HTTPException
from pydantic import ValidationError

from backend.schemas.common import PreviewResponse
from backend.schemas.elements import ELEMENT_SCHEMA_MAP
from core.elements import get_element_builder
from core.svg_engine import render_svg

router = APIRouter(prefix="/api/preview", tags=["Önizleme"])


def validate_element_payload(element_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    schema_cls = ELEMENT_SCHEMA_MAP.get(element_type)
    if schema_cls is None:
        raise HTTPException(status_code=404, detail=f"Geçersiz eleman türü: {element_type}")
    try:
        model = schema_cls.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    return model.model_dump()


@router.post("/{element_type}", response_model=PreviewResponse)
def preview_element(element_type: str, payload: Dict[str, Any] = Body(default_factory=dict)) -> PreviewResponse:
    """Seçilen betonarme eleman için canlı SVG önizleme ve TBDY 2018 raporu üretir."""
    validated = validate_element_payload(element_type, payload)
    builder = get_element_builder(element_type)
    scene, report = builder.generate(validated)
    svg_markup = render_svg(scene, theme=validated.get("theme", "dark"))

    return PreviewResponse(
        element_type=element_type,
        svg=svg_markup,
        compliance=report.to_dict(),
        section_summary=scene.title_block.section_summary,
    )
