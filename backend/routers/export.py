"""PDF, DXF ve ODA DWG dışa aktarım uç noktaları."""

from __future__ import annotations

import re
from typing import Any, Dict

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import Response

from backend.routers.preview import validate_element_payload
from backend.schemas.common import CapabilitiesResponse
from core.constants import LayerName
from core.dxf_engine import (
    ODAConversionError,
    ODAConverterNotFoundError,
    convert_dxf_to_dwg,
    get_oda_capabilities,
    render_dxf_bytes,
)
from core.elements import ELEMENT_BUILDERS, get_element_builder
from core.pdf_engine import render_pdf_bytes
from core.report_pdf_engine import render_calculation_report_pdf

router = APIRouter(prefix="/api", tags=["Dışa Aktarım"])


def _safe_filename(raw: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", raw).strip("_")
    return cleaned or fallback


@router.get("/system/capabilities", response_model=CapabilitiesResponse)
def system_capabilities() -> CapabilitiesResponse:
    """Sistemdeki ODA File Converter durumunu ve desteklenen yetenekleri döndürür."""
    oda = get_oda_capabilities()
    return CapabilitiesResponse(
        dwg_available=oda["dwg_available"],
        oda_path=oda["oda_path"],
        message=oda["message"],
        supported_elements=list(ELEMENT_BUILDERS.keys()),
        cad_layers=[layer.value for layer in LayerName],
    )


@router.post("/export/{element_type}/pdf")
def export_pdf(element_type: str, payload: Dict[str, Any] = Body(default_factory=dict)) -> Response:
    validated = validate_element_payload(element_type, payload)
    builder = get_element_builder(element_type)
    scene, _ = builder.generate(validated)
    pdf_bytes = render_pdf_bytes(scene)
    fname = _safe_filename(f"{scene.title_block.element_code}_{element_type}", element_type)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}.pdf"'},
    )


@router.post("/export/{element_type}/report-pdf")
def export_report_pdf(element_type: str, payload: Dict[str, Any] = Body(default_factory=dict)) -> Response:
    """Öğrenciler için A4 dikey, formüllü ve adım adım çözümlü hesap raporu PDF indirir."""
    validated = validate_element_payload(element_type, payload)
    builder = get_element_builder(element_type)
    scene, report = builder.generate(validated)
    pdf_bytes = render_calculation_report_pdf(scene, report, validated)
    fname = _safe_filename(f"{scene.title_block.element_code}_{element_type}_hesap_raporu", f"{element_type}_rapor")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}.pdf"'},
    )


@router.post("/export/{element_type}/dxf")
def export_dxf(element_type: str, payload: Dict[str, Any] = Body(default_factory=dict)) -> Response:
    validated = validate_element_payload(element_type, payload)
    builder = get_element_builder(element_type)
    scene, _ = builder.generate(validated)
    dxf_bytes = render_dxf_bytes(scene)
    fname = _safe_filename(f"{scene.title_block.element_code}_{element_type}", element_type)
    return Response(
        content=dxf_bytes,
        media_type="application/dxf",
        headers={"Content-Disposition": f'attachment; filename="{fname}.dxf"'},
    )


@router.post("/export/{element_type}/dwg")
def export_dwg(element_type: str, payload: Dict[str, Any] = Body(default_factory=dict)) -> Response:
    validated = validate_element_payload(element_type, payload)
    builder = get_element_builder(element_type)
    scene, _ = builder.generate(validated)
    dxf_bytes = render_dxf_bytes(scene)
    fname = _safe_filename(f"{scene.title_block.element_code}_{element_type}", element_type)
    try:
        dwg_bytes = convert_dxf_to_dwg(dxf_bytes, base_name=fname)
    except ODAConverterNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ODAConversionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return Response(
        content=dwg_bytes,
        media_type="application/acad",
        headers={"Content-Disposition": f'attachment; filename="{fname}.dwg"'},
    )
