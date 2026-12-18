"""Ortak Pydantic v2 şemaları (malzeme, antet, uygunluk ve sistem durumu)."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class CommonElementInput(BaseModel):
    """Tüm 5 betonarme yapı elemanında ortak olan malzeme, birim ve antet girdileri."""

    project_name: str = Field(default="TBDY 2018 Betonarme Uygulama Projesi", max_length=120)
    element_code: str = Field(default="E101", max_length=32)
    designer: str = Field(default="İnş. Müh.", max_length=64)
    sheet_no: str = Field(default="S-01", max_length=24)
    concrete_class: Literal["C20", "C25", "C30", "C35", "C40", "C45", "C50"] = "C30"
    steel_class: Literal["B420C", "B500C", "S420"] = "B420C"
    cover_mm: float = Field(default=30.0, ge=5.0, le=100.0)
    unit_display: Literal["cm", "mm"] = "cm"
    theme: Literal["dark", "light"] = "dark"


class ComplianceItemOut(BaseModel):
    code: str
    regulation_ref: str
    title: str
    actual: str
    limit: str
    status: Literal["PASS", "WARN", "FAIL"]
    message: str
    formula: str = ""
    steps: List[str] = Field(default_factory=list)
    tip: str = ""


class ComplianceReportOut(BaseModel):
    element_type: str
    overall_status: Literal["PASS", "WARN", "FAIL"]
    summary_tr: str
    pass_count: int
    warn_count: int
    fail_count: int
    items: List[ComplianceItemOut]


class PreviewResponse(BaseModel):
    element_type: str
    svg: str
    compliance: ComplianceReportOut
    section_summary: str


class CapabilitiesResponse(BaseModel):
    dwg_available: bool
    oda_path: Optional[str] = None
    message: str
    supported_elements: List[str]
    cad_layers: List[str]
