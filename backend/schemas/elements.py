"""5 betonarme yapı elemanı (Kiriş, Kolon, Döşeme, Perde, Merdiven) Pydantic girdi modelleri."""

from __future__ import annotations

from typing import Dict, Literal, Type
from pydantic import Field

from backend.schemas.common import CommonElementInput


class BeamInput(CommonElementInput):
    element_code: str = Field(default="K101", max_length=32)
    bw_mm: float = Field(default=300.0, ge=100.0, le=1500.0)
    h_mm: float = Field(default=500.0, ge=150.0, le=2500.0)
    clear_span_mm: float = Field(default=5000.0, ge=1000.0, le=20000.0)
    left_support_width_mm: float = Field(default=400.0, ge=200.0, le=1500.0)
    right_support_width_mm: float = Field(default=400.0, ge=200.0, le=1500.0)
    slab_thickness_mm: float = Field(default=120.0, ge=60.0, le=400.0)
    top_bar_count: int = Field(default=3, ge=2, le=12)
    top_bar_dia_mm: int = Field(default=14, ge=8, le=32)
    bot_bar_count: int = Field(default=4, ge=2, le=12)
    bot_bar_dia_mm: int = Field(default=14, ge=8, le=32)
    web_bar_count: int = Field(default=0, ge=0, le=8)
    web_bar_dia_mm: int = Field(default=10, ge=8, le=20)
    stirrup_dia_mm: int = Field(default=8, ge=6, le=16)
    stirrup_spacing_conf_mm: float = Field(default=100.0, ge=40.0, le=400.0)
    stirrup_spacing_mid_mm: float = Field(default=180.0, ge=50.0, le=500.0)


class ColumnInput(CommonElementInput):
    element_code: str = Field(default="S101", max_length=32)
    cover_mm: float = Field(default=35.0, ge=5.0, le=100.0)
    bx_mm: float = Field(default=400.0, ge=150.0, le=2500.0)
    by_mm: float = Field(default=600.0, ge=150.0, le=2500.0)
    clear_height_mm: float = Field(default=3000.0, ge=1500.0, le=12000.0)
    ndm_kn: float = Field(default=1800.0, ge=0.0, le=50000.0)
    bar_count: int = Field(default=12, ge=4, le=32)
    bar_dia_mm: int = Field(default=16, ge=10, le=32)
    stirrup_dia_mm: int = Field(default=8, ge=6, le=16)
    stirrup_spacing_conf_mm: float = Field(default=90.0, ge=40.0, le=300.0)
    stirrup_spacing_mid_mm: float = Field(default=180.0, ge=50.0, le=400.0)


class SlabInput(CommonElementInput):
    element_code: str = Field(default="D101", max_length=32)
    cover_mm: float = Field(default=20.0, ge=5.0, le=80.0)
    lsn_mm: float = Field(default=4200.0, ge=800.0, le=15000.0)
    lln_mm: float = Field(default=5400.0, ge=800.0, le=18000.0)
    support_bw_mm: float = Field(default=300.0, ge=150.0, le=1200.0)
    alpha_s: float = Field(default=0.50, ge=0.0, le=1.0)
    thickness_mm: float = Field(default=130.0, ge=50.0, le=500.0)
    main_bar_dia_mm: int = Field(default=10, ge=6, le=22)
    main_bar_spacing_mm: float = Field(default=150.0, ge=50.0, le=400.0)
    dist_bar_dia_mm: int = Field(default=10, ge=6, le=22)
    dist_bar_spacing_mm: float = Field(default=180.0, ge=50.0, le=450.0)
    is_sunken_slab: bool = Field(default=False)
    drop_height_mm: float = Field(default=200.0, ge=20.0, le=800.0)
    fill_unit_weight_kn_m3: float = Field(default=14.0, ge=4.0, le=24.0)
    coating_load_kn_m2: float = Field(default=1.5, ge=0.0, le=10.0)
    live_load_kn_m2: float = Field(default=2.0, ge=0.0, le=20.0)


class ShearWallInput(CommonElementInput):
    element_code: str = Field(default="P101", max_length=32)
    cover_mm: float = Field(default=30.0, ge=5.0, le=80.0)
    lw_mm: float = Field(default=3000.0, ge=800.0, le=15000.0)
    bw_mm: float = Field(default=300.0, ge=150.0, le=1200.0)
    story_height_mm: float = Field(default=3000.0, ge=2000.0, le=8000.0)
    total_height_mm: float = Field(default=18000.0, ge=2500.0, le=150000.0)
    ndm_kn: float = Field(default=3200.0, ge=0.0, le=100000.0)
    wall_zone: Literal["critical", "non_critical"] = "critical"
    boundary_length_mm: float = Field(default=600.0, ge=200.0, le=4000.0)
    boundary_bar_count: int = Field(default=10, ge=4, le=32)
    boundary_bar_dia_mm: int = Field(default=16, ge=10, le=32)
    boundary_stirrup_dia_mm: int = Field(default=10, ge=6, le=16)
    boundary_stirrup_spacing_mm: float = Field(default=90.0, ge=40.0, le=300.0)
    web_vert_dia_mm: int = Field(default=10, ge=8, le=22)
    web_vert_spacing_mm: float = Field(default=200.0, ge=75.0, le=400.0)
    web_horiz_dia_mm: int = Field(default=10, ge=8, le=22)
    web_horiz_spacing_mm: float = Field(default=200.0, ge=75.0, le=400.0)
    web_crosstie_density: int = Field(default=10, ge=0, le=30)


class StairInput(CommonElementInput):
    element_code: str = Field(default="M101", max_length=32)
    cover_mm: float = Field(default=20.0, ge=5.0, le=80.0)
    flight_rise_mm: float = Field(default=1500.0, ge=500.0, le=5000.0)
    riser_count: int = Field(default=9, ge=3, le=24)
    tread_mm: float = Field(default=290.0, ge=200.0, le=400.0)
    bottom_landing_mm: float = Field(default=1200.0, ge=600.0, le=4000.0)
    top_landing_mm: float = Field(default=1200.0, ge=600.0, le=4000.0)
    flight_width_mm: float = Field(default=1200.0, ge=800.0, le=3500.0)
    waist_thickness_mm: float = Field(default=160.0, ge=80.0, le=400.0)
    main_bar_dia_mm: int = Field(default=12, ge=8, le=22)
    main_bar_spacing_mm: float = Field(default=150.0, ge=60.0, le=350.0)
    dist_bar_dia_mm: int = Field(default=8, ge=6, le=16)
    dist_bar_spacing_mm: float = Field(default=200.0, ge=60.0, le=400.0)


ELEMENT_SCHEMA_MAP: Dict[str, Type[CommonElementInput]] = {
    "beam": BeamInput,
    "column": ColumnInput,
    "slab": SlabInput,
    "shear_wall": ShearWallInput,
    "stair": StairInput,
}
