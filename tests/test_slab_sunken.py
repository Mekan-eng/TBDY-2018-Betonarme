"""Düşük döşeme (kot farkı) yük analizi, pilye aralığı ve çizim testleri."""

from core.elements import ELEMENT_BUILDERS
from core.tbdy_rules import ComplianceStatus, evaluate_element

D102 = {
    "concrete_class": "C30",
    "steel_class": "S420",
    "cover_mm": 20,
    "lsn_mm": 3000,
    "lln_mm": 3600,
    "support_bw_mm": 300,
    "alpha_s": 0.0,
    "thickness_mm": 120,
    "main_bar_dia_mm": 10,
    "main_bar_spacing_mm": 150,
    "dist_bar_dia_mm": 10,
    "dist_bar_spacing_mm": 180,
    "is_sunken_slab": True,
    "drop_height_mm": 200,
    "fill_unit_weight_kn_m3": 14,
    "coating_load_kn_m2": 1.5,
    "live_load_kn_m2": 2.0,
}


def test_slab_d102_sunken_load_and_continuity_warning():
    report = evaluate_element("slab", D102)
    items = {i.code: i for i in report.items}
    assert "pd = 13.42 kN/m" in items["SLAB_SUNKEN_LOAD"].actual
    assert items["SLAB_SUNKEN_CONTINUITY"].status == ComplianceStatus.WARN
    assert "Süreklilik kesilir" in items["SLAB_SUNKEN_CONTINUITY"].message
    bent = items["SLAB_BENTUP_LAYOUT"].actual
    assert "0.20·lsn=600" in bent and "0.20·lln=720" in bent
    assert "Ø10/300" in bent and "Ø10/360" in bent


def test_slab_sunken_scene_has_plan_and_fill_label():
    builder = ELEMENT_BUILDERS["slab"]
    scene, _ = builder.generate(D102)
    texts = [getattr(e, "content", "") for e in scene.entities]
    assert any("ÜSTTEN GÖRÜNÜŞ" in t for t in texts)
    assert any("Hafif Dolgu" in t for t in texts)
    assert any("DÜŞÜK DÖŞEME" in t for t in texts)
