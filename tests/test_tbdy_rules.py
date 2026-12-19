"""TBDY 2018 & TS 500 kural motoru birim testleri."""

from core.tbdy_rules import ComplianceStatus, evaluate_element


def test_beam_default_compliant():
    report = evaluate_element("beam", {
        "concrete_class": "C25",
        "steel_class": "S420",
        "cover_mm": 30,
        "bw_mm": 300,
        "h_mm": 500,
        "slab_thickness_mm": 120,
        "clear_span_mm": 5000,
        "top_bar_count": 3,
        "top_bar_dia_mm": 14,
        "bot_bar_count": 4,
        "bot_bar_dia_mm": 14,
        "web_bar_count": 0,
        "stirrup_dia_mm": 8,
        "stirrup_spacing_conf_mm": 100,
        "stirrup_spacing_mid_mm": 180,
    })
    assert report.overall_status == ComplianceStatus.PASS
    assert report.fail_count == 0


def test_beam_h_over_600_requires_web_bars_and_h_max_check():
    report = evaluate_element("beam", {
        "concrete_class": "C30",
        "steel_class": "B420C",
        "cover_mm": 30,
        "bw_mm": 300,
        "h_mm": 700,
        "slab_thickness_mm": 120,
        "clear_span_mm": 2400,  # ln/4 = 600 < 700
        "web_bar_count": 0,
        "stirrup_spacing_mid_mm": 220,  # > 200
    })
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "BEAM_H_MAX" in failed_codes
    assert "BEAM_WEB_BARS" in failed_codes
    assert "BEAM_STIRRUP_MID" in failed_codes


def test_beam_fails_narrow_width_and_c20():
    report = evaluate_element("beam", {
        "concrete_class": "C20",
        "steel_class": "B420C",
        "cover_mm": 30,
        "bw_mm": 200,
        "h_mm": 600,
    })
    assert report.overall_status == ComplianceStatus.FAIL
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "MAT_CONCRETE" in failed_codes
    assert "BEAM_BW" in failed_codes


def test_column_s101_compliant():
    report = evaluate_element("column", {
        "concrete_class": "C30",
        "steel_class": "S420",
        "cover_mm": 35,
        "bx_mm": 400,
        "by_mm": 600,
        "clear_height_mm": 3000,
        "ndm_kn": 1800,
        "bar_count": 12,
        "bar_dia_mm": 16,
        "stirrup_dia_mm": 8,
        "stirrup_spacing_conf_mm": 90,
        "stirrup_spacing_mid_mm": 180,
    })
    assert report.overall_status == ComplianceStatus.PASS
    assert report.fail_count == 0


def test_column_fails_under_min_rho_and_dimension():
    report = evaluate_element("column", {
        "concrete_class": "C30",
        "steel_class": "B420C",
        "cover_mm": 30,
        "bx_mm": 250,
        "by_mm": 500,
        "ndm_kn": 3000,  # Ac=1250 cm2 < 3000/(0.4*30)*10=2500 cm2
        "bar_count": 4,
        "bar_dia_mm": 14,
        "stirrup_dia_mm": 8,
    })
    assert report.overall_status == ComplianceStatus.FAIL
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "COL_MIN_DIM" in failed_codes
    assert "COL_AXIAL_AREA" in failed_codes
    assert "COL_MIN_BARS" in failed_codes
    assert "COL_RHO" in failed_codes
    assert "COL_CROSSTIE_A" in failed_codes


def test_slab_d101_two_way_compliant():
    report = evaluate_element("slab", {
        "concrete_class": "C30",
        "steel_class": "S420",
        "cover_mm": 20,
        "lsn_mm": 4200,
        "lln_mm": 5400,
        "support_bw_mm": 300,
        "alpha_s": 0.50,
        "thickness_mm": 130,
        "main_bar_dia_mm": 10,
        "main_bar_spacing_mm": 150,
        "dist_bar_dia_mm": 10,
        "dist_bar_spacing_mm": 180,
    })
    assert report.overall_status == ComplianceStatus.PASS
    assert report.fail_count == 0


def test_slab_one_way_and_thickness_failure():
    report = evaluate_element("slab", {
        "concrete_class": "C30",
        "steel_class": "S420",
        "cover_mm": 20,
        "lsn_mm": 3000,
        "lln_mm": 7000,  # m = 2.33 > 2.0 (Tek Doğrultulu)
        "alpha_s": 0.0,
        "thickness_mm": 90,  # < 3000/25 = 120 mm
        "main_bar_dia_mm": 8,
        "main_bar_spacing_mm": 220,  # > min(1.5*90, 200) = 135 mm
        "dist_bar_dia_mm": 8,
        "dist_bar_spacing_mm": 220,
    })
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "SLAB_THICKNESS" in failed_codes
    assert "SLAB_MAIN_SPACING" in failed_codes
    assert "SLAB_LONG_SPACING" in failed_codes


def test_slab_cantilever_thickness():
    report = evaluate_element("slab", {
        "concrete_class": "C30",
        "steel_class": "B420C",
        "cover_mm": 20,
        "slab_type": "cantilever",
        "lsn_mm": 1500,
        "lln_mm": 4000,
        "thickness_mm": 100,
    })
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "SLAB_THICKNESS" in failed_codes


def test_shear_wall_p101_compliant():
    report = evaluate_element("shear_wall", {
        "concrete_class": "C30",
        "steel_class": "S420",
        "cover_mm": 30,
        "bw_mm": 300,
        "lw_mm": 3000,
        "story_height_mm": 3000,
        "total_height_mm": 18000,
        "ndm_kn": 3200,
        "wall_zone": "critical",
        "boundary_length_mm": 600,
        "boundary_bar_count": 10,
        "boundary_bar_dia_mm": 16,
        "boundary_stirrup_dia_mm": 10,
        "boundary_stirrup_spacing_mm": 90,
        "web_vert_dia_mm": 10,
        "web_vert_spacing_mm": 200,
        "web_horiz_dia_mm": 10,
        "web_horiz_spacing_mm": 200,
        "web_crosstie_density": 10,
    })
    assert report.overall_status == ComplianceStatus.PASS
    assert report.fail_count == 0


def test_shear_wall_aspect_ratio_check():
    report = evaluate_element("shear_wall", {
        "concrete_class": "C30",
        "steel_class": "B420C",
        "cover_mm": 25,
        "lw_mm": 1500,
        "bw_mm": 300,
        "ndm_kn": 6000,  # Ndm/(Ac*fck) = 6000000/(450000*30) = 0.444 > 0.35
        "wall_zone": "critical",
        "web_crosstie_density": 6,  # < 10
    })
    failed_codes = {item.code for item in report.items if item.status == ComplianceStatus.FAIL}
    assert "WALL_ASPECT" in failed_codes
    assert "WALL_AXIAL" in failed_codes
    assert "WALL_WEB_CROSSTIE" in failed_codes


def test_stair_m101_compliant():
    report = evaluate_element("stair", {
        "concrete_class": "C30",
        "steel_class": "S420",
        "cover_mm": 20,
        "flight_rise_mm": 1500,
        "riser_count": 9,
        "tread_mm": 290,
        "bottom_landing_mm": 1200,
        "top_landing_mm": 1200,
        "flight_width_mm": 1200,
        "waist_thickness_mm": 160,
        "main_bar_dia_mm": 12,
        "main_bar_spacing_mm": 150,
        "dist_bar_dia_mm": 8,
        "dist_bar_spacing_mm": 200,
    })
    assert report.overall_status == ComplianceStatus.PASS
    assert report.fail_count == 0
    items = {i.code: i for i in report.items}
    assert "lb = 420" in items["STAIR_INNER_CORNER_LB"].actual or "lb = 421" in items["STAIR_INNER_CORNER_LB"].actual


def test_stair_ergonomy_warning():
    report = evaluate_element("stair", {
        "concrete_class": "C30",
        "steel_class": "B420C",
        "cover_mm": 20,
        "waist_thickness_mm": 150,
        "riser_mm": 220,
        "tread_mm": 230,
        "main_bar_dia_mm": 12,
        "main_bar_spacing_mm": 150,
        "dist_bar_dia_mm": 8,
        "dist_bar_spacing_mm": 200,
    })
    assert report.overall_status == ComplianceStatus.WARN
    warn_codes = {item.code for item in report.items if item.status == ComplianceStatus.WARN}
    assert "STAIR_ERGONOMY" in warn_codes
