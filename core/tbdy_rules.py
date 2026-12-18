"""TBDY 2018 ve TS 500 betonarme yapı elemanı uygunluk kural motoru.

Süneklik Düzeyi Yüksek (varsayılan) betonarme yapı elemanları için kesit boyutları,
malzeme sınıfları, boyuna donatı oranları, sarılma bölgesi ve enine donatı (etriye/çiroz)
koşullarını denetler.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from core.constants import CONCRETE_GRADES, STEEL_GRADES, rebar_area_mm2


class ComplianceStatus(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


@dataclass
class ComplianceItem:
    code: str
    regulation_ref: str
    title: str
    actual: str
    limit: str
    status: ComplianceStatus
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "regulation_ref": self.regulation_ref,
            "title": self.title,
            "actual": self.actual,
            "limit": self.limit,
            "status": self.status.value,
            "message": self.message,
        }


@dataclass
class ComplianceReport:
    element_type: str
    items: List[ComplianceItem] = field(default_factory=list)

    def add(self, item: ComplianceItem) -> None:
        self.items.append(item)

    @property
    def pass_count(self) -> int:
        return sum(1 for i in self.items if i.status == ComplianceStatus.PASS)

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.items if i.status == ComplianceStatus.WARN)

    @property
    def fail_count(self) -> int:
        return sum(1 for i in self.items if i.status == ComplianceStatus.FAIL)

    @property
    def overall_status(self) -> ComplianceStatus:
        if self.fail_count > 0:
            return ComplianceStatus.FAIL
        if self.warn_count > 0:
            return ComplianceStatus.WARN
        return ComplianceStatus.PASS

    @property
    def summary_tr(self) -> str:
        if self.overall_status == ComplianceStatus.FAIL:
            return f"AYKIRI ({self.fail_count} ihlal)"
        if self.overall_status == ComplianceStatus.WARN:
            return f"UYARI ({self.warn_count} uyarı)"
        return "UYGUN"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "element_type": self.element_type,
            "overall_status": self.overall_status.value,
            "summary_tr": self.summary_tr,
            "pass_count": self.pass_count,
            "warn_count": self.warn_count,
            "fail_count": self.fail_count,
            "items": [item.to_dict() for item in self.items],
        }


def _check_common_materials(report: ComplianceReport, data: Dict[str, Any], min_cover_mm: float = 25.0) -> None:
    concrete_name = str(data.get("concrete_class", "C30")).upper()
    steel_name = str(data.get("steel_class", "B420C")).upper()
    cover = float(data.get("cover_mm", 30.0))

    concrete = CONCRETE_GRADES.get(concrete_name)
    if concrete is None or concrete.fck < 25.0:
        report.add(
            ComplianceItem(
                code="MAT_CONCRETE",
                regulation_ref="TBDY 2018 §7.2.5.1",
                title="Minimum Beton Sınıfı",
                actual=concrete_name,
                limit="≥ C25",
                status=ComplianceStatus.FAIL,
                message="TBDY 2018 kapsamında betonarme binalarda en düşük beton sınıfı C25 olmalıdır.",
            )
        )
    else:
        report.add(
            ComplianceItem(
                code="MAT_CONCRETE",
                regulation_ref="TBDY 2018 §7.2.5.1",
                title="Minimum Beton Sınıfı",
                actual=f"{concrete.name} (fck={concrete.fck:.0f} MPa)",
                limit="≥ C25",
                status=ComplianceStatus.PASS,
                message="Beton sınıfı yönetmelik alt sınırını sağlamaktadır.",
            )
        )

    if steel_name not in ("B420C", "B500C", "S420"):
        report.add(
            ComplianceItem(
                code="MAT_STEEL",
                regulation_ref="TBDY 2018 §7.2.5.2",
                title="Donatı Çeliği Sınıfı",
                actual=steel_name,
                limit="S420 / B420C / B500C",
                status=ComplianceStatus.FAIL,
                message="Betonarme yapı elemanlarında S420, B420C veya B500C nervürlü donatı çeliği kullanılmalıdır.",
            )
        )
    else:
        report.add(
            ComplianceItem(
                code="MAT_STEEL",
                regulation_ref="TBDY 2018 §7.2.5.2",
                title="Donatı Çeliği Sınıfı",
                actual=steel_name,
                limit="S420 / B420C / B500C",
                status=ComplianceStatus.PASS,
                message="Donatı çeliği sınıfı TBDY 2018 / TS 500 ile uyumludur.",
            )
        )

    if cover < min_cover_mm:
        report.add(
            ComplianceItem(
                code="MAT_COVER",
                regulation_ref="TS 500 §9.5",
                title="Net Paspayı",
                actual=f"{cover:.0f} mm",
                limit=f"≥ {min_cover_mm:.0f} mm",
                status=ComplianceStatus.FAIL,
                message=f"Net beton örtüsü en az {min_cover_mm:.0f} mm olmalıdır.",
            )
        )
    else:
        report.add(
            ComplianceItem(
                code="MAT_COVER",
                regulation_ref="TS 500 §9.5",
                title="Net Paspayı",
                actual=f"{cover:.0f} mm",
                limit=f"≥ {min_cover_mm:.0f} mm",
                status=ComplianceStatus.PASS,
                message="Net paspayı değeri yeterlidir.",
            )
        )


def check_beam(data: Dict[str, Any]) -> ComplianceReport:
    """TBDY 2018 §7.4 ve TS 500 kiriş uygunluk denetimleri."""
    report = ComplianceReport(element_type="beam")
    _check_common_materials(report, data, min_cover_mm=25.0)

    bw = float(data.get("bw_mm", 300.0))
    h = float(data.get("h_mm", 500.0))
    hf = float(data.get("slab_thickness_mm", 120.0))
    ln = float(data.get("clear_span_mm", 5000.0))
    cover = float(data.get("cover_mm", 30.0))
    top_count = int(data.get("top_bar_count", 3))
    top_dia = float(data.get("top_bar_dia_mm", 14.0))
    bot_count = int(data.get("bot_bar_count", 4))
    bot_dia = float(data.get("bot_bar_dia_mm", 14.0))
    web_count = int(data.get("web_bar_count", 0))
    web_dia = float(data.get("web_bar_dia_mm", 10.0))
    stirrup_dia = float(data.get("stirrup_dia_mm", 8.0))
    s_conf = float(data.get("stirrup_spacing_conf_mm", 100.0))
    s_mid = float(data.get("stirrup_spacing_mid_mm", 180.0))

    concrete = CONCRETE_GRADES.get(str(data.get("concrete_class", "C30")).upper(), CONCRETE_GRADES["C30"])
    steel = STEEL_GRADES.get(str(data.get("steel_class", "B420C")).upper(), STEEL_GRADES["B420C"])

    # 1. Kiriş genişliği (bw >= 250 mm)
    report.add(
        ComplianceItem(
            code="BEAM_BW",
            regulation_ref="TBDY 2018 §7.4.1.1",
            title="Kiriş Gövde Genişliği (bw)",
            actual=f"{bw:.0f} mm",
            limit="≥ 250 mm",
            status=ComplianceStatus.PASS if bw >= 250.0 else ComplianceStatus.FAIL,
            message="Kiriş gövde genişliği en az 250 mm olmalıdır." if bw < 250.0 else "Kiriş genişliği koşulu sağlanıyor.",
        )
    )

    # 2. Kiriş yüksekliği (h >= 300 mm ve h >= 3*hf)
    h_min = max(300.0, 3.0 * hf)
    report.add(
        ComplianceItem(
            code="BEAM_H",
            regulation_ref="TBDY 2018 §7.4.1.1",
            title="Minimum Kiriş Yüksekliği (h)",
            actual=f"{h:.0f} mm",
            limit=f"≥ max(300, 3·hf) = {h_min:.0f} mm",
            status=ComplianceStatus.PASS if h >= h_min else ComplianceStatus.FAIL,
            message=f"Kiriş yüksekliği en az 300 mm ve 3·hf ({h_min:.0f} mm) olmalıdır." if h < h_min else "Minimum kiriş yüksekliği koşulu sağlanıyor.",
        )
    )

    # 3. Maksimum kiriş yüksekliği (h <= ln / 4)
    h_max = ln / 4.0
    report.add(
        ComplianceItem(
            code="BEAM_H_MAX",
            regulation_ref="TBDY 2018 §7.4.1.1",
            title="Maksimum Kiriş Yüksekliği (h ≤ ln/4)",
            actual=f"{h:.0f} mm",
            limit=f"≤ ln/4 = {h_max:.0f} mm",
            status=ComplianceStatus.PASS if h <= h_max else ComplianceStatus.FAIL,
            message=f"Kiriş yüksekliği net açıklığın 1/4'ünü ({h_max:.0f} mm) aşmamalıdır." if h > h_max else "Yükseklik / açıklık oranı uygundur.",
        )
    )

    # 4. Minimum donatı çapı & adedi
    min_long_dia = min(top_dia, bot_dia)
    min_bars_ok = top_count >= 2 and bot_count >= 2 and min_long_dia >= 12.0
    report.add(
        ComplianceItem(
            code="BEAM_MIN_BARS",
            regulation_ref="TBDY 2018 §7.4.2.1",
            title="Asgari Boyuna Donatı",
            actual=f"Üst {top_count}Ø{top_dia:.0f} / Alt {bot_count}Ø{bot_dia:.0f}",
            limit="≥ 2Ø12 (üst ve alt)",
            status=ComplianceStatus.PASS if min_bars_ok else ComplianceStatus.FAIL,
            message="Kiriş üstünde ve altında en az 2Ø12 sürekli boyuna donatı bulunmalıdır." if not min_bars_ok else "Asgari sürekli boyuna donatı koşulu sağlanıyor.",
        )
    )

    # 5. Çekme donatı oranı (rho_min <= rho <= 0.02)
    d_eff = max(h - cover - stirrup_dia - bot_dia / 2.0, 50.0)
    as_top = rebar_area_mm2(top_dia, top_count)
    as_bot = rebar_area_mm2(bot_dia, bot_count)
    rho_min_req = 0.8 * concrete.fctd / steel.fyd
    rho_top = as_top / (bw * d_eff)
    rho_bot = as_bot / (bw * d_eff)
    rho_actual_min = min(rho_top, rho_bot)
    rho_actual_max = max(rho_top, rho_bot)

    if rho_actual_min < rho_min_req:
        rho_status = ComplianceStatus.FAIL
        rho_msg = f"En küçük boyuna donatı oranı ({rho_actual_min:.4f}) sınırın ({rho_min_req:.4f}) altında."
    elif rho_actual_max > 0.02:
        rho_status = ComplianceStatus.FAIL
        rho_msg = f"Maksimum donatı oranı ({rho_actual_max:.4f}) TBDY üst sınırını (0.0200) aşıyor."
    else:
        rho_status = ComplianceStatus.PASS
        rho_msg = "Üst ve alt boyuna donatı oranları yönetmelik sınırları içerisindedir."

    report.add(
        ComplianceItem(
            code="BEAM_RHO",
            regulation_ref="TBDY 2018 §7.4.2.2",
            title="Boyuna Donatı Oranı (ρ)",
            actual=f"Üst {rho_top:.4f} / Alt {rho_bot:.4f}",
            limit=f"{rho_min_req:.4f} ≤ ρ ≤ 0.0200",
            status=rho_status,
            message=rho_msg,
        )
    )

    # 6. Gövde donatısı kontrolü (h > 600 mm ise zorunlu)
    if h > 600.0:
        web_ok = web_count >= 2 and web_dia >= 10.0
        report.add(
            ComplianceItem(
                code="BEAM_WEB_BARS",
                regulation_ref="TS 500 §7.3 / TBDY §7.4.2",
                title="Gövde Donatısı (h > 600 mm)",
                actual=f"{web_count}Ø{web_dia:.0f}" if web_count > 0 else "Yok",
                limit="≥ 2Ø10 (her iki yüzde)",
                status=ComplianceStatus.PASS if web_ok else ComplianceStatus.FAIL,
                message=(
                    "Kiriş yüksekliği 600 mm'yi aştığından her iki yan yüzde en az 2Ø10 gövde donatısı konulmalıdır."
                    if not web_ok
                    else "h > 600 mm için gövde donatısı sağlanıyor."
                ),
            )
        )
    else:
        report.add(
            ComplianceItem(
                code="BEAM_WEB_BARS",
                regulation_ref="TS 500 §7.3 / TBDY §7.4.2",
                title="Gövde Donatısı (h ≤ 600 mm)",
                actual=f"{web_count}Ø{web_dia:.0f}" if web_count > 0 else "Gerekmiyor",
                limit="h > 600 mm'de zorunlu",
                status=ComplianceStatus.PASS,
                message="Kiriş yüksekliği ≤ 600 mm olduğundan gövde donatısı zorunlu değildir.",
            )
        )

    # 7. Sarılma (sıklaştırma) bölgesi uzunluğu ve etriye aralığı
    ls = 2.0 * h
    s_conf_limit = min(h / 4.0, 8.0 * min_long_dia, 150.0)
    s_conf_ok = stirrup_dia >= 8.0 and s_conf <= s_conf_limit
    report.add(
        ComplianceItem(
            code="BEAM_STIRRUP_CONF",
            regulation_ref="TBDY 2018 §7.4.4",
            title="Sıklaştırma Bölgesi Etriyesi (ls = 2h)",
            actual=f"Ø{stirrup_dia:.0f}/{s_conf:.0f} mm (ls={ls:.0f} mm)",
            limit=f"Ø≥8, s_sık ≤ {s_conf_limit:.0f} mm",
            status=ComplianceStatus.PASS if s_conf_ok else ComplianceStatus.FAIL,
            message=(
                f"Sıklaştırma bölgesinde (ls=2h={ls:.0f} mm) etriye çapı ≥ Ø8 ve aralık ≤ min(h/4, 8·Øl, 150) = {s_conf_limit:.0f} mm olmalıdır."
                if not s_conf_ok
                else f"Sıklaştırma bölgesi (ls={ls:.0f} mm) etriye aralığı uygundur."
            ),
        )
    )

    # 8. Orta bölge etriye aralığı (s_orta <= min(d/2, 200))
    s_mid_limit = min(d_eff / 2.0, 200.0)
    report.add(
        ComplianceItem(
            code="BEAM_STIRRUP_MID",
            regulation_ref="TS 500 §8.1 / TBDY §7.4.4",
            title="Orta Bölge Etriye Aralığı (s_orta)",
            actual=f"Ø{stirrup_dia:.0f}/{s_mid:.0f} mm",
            limit=f"s_orta ≤ min(d/2, 200) = {s_mid_limit:.0f} mm",
            status=ComplianceStatus.PASS if s_mid <= s_mid_limit else ComplianceStatus.FAIL,
            message=f"Orta bölge etriye aralığı min(d/2, 200) = {s_mid_limit:.0f} mm değerini aşmamalıdır." if s_mid > s_mid_limit else "Orta bölge etriye aralığı uygundur.",
        )
    )

    return report


def distribute_column_bars(
    bx: float,
    by: float,
    cover: float,
    stirrup_dia: float,
    bar_dia: float,
    bar_count: int,
) -> Dict[str, Any]:
    """Dikdörtgen kolon çevresine boyuna donatıları simetrik dağıtır ve maksimum çiroz aralığını hesaplar."""
    total = max(int(bar_count), 4)
    if total % 2 == 1:
        total += 1

    edge_offset = cover + stirrup_dia + bar_dia / 2.0
    x_span = max(bx - 2.0 * edge_offset, 40.0)
    y_span = max(by - 2.0 * edge_offset, 40.0)

    # 2*nx + 2*ny - 4 = total => nx + ny = (total + 4) / 2, nx >= 2, ny >= 2
    target_sum = (total + 4) // 2
    best_nx, best_ny = 2, max(target_sum - 2, 2)
    best_max_gap = float("inf")
    for nx in range(2, target_sum - 1):
        ny = target_sum - nx
        if ny < 2:
            continue
        gx = x_span / (nx - 1)
        gy = y_span / (ny - 1)
        worst = max(gx, gy)
        if worst < best_max_gap:
            best_max_gap = worst
            best_nx, best_ny = nx, ny

    gap_x = x_span / max(best_nx - 1, 1)
    gap_y = y_span / max(best_ny - 1, 1)
    return {
        "nx": best_nx,
        "ny": best_ny,
        "total": 2 * best_nx + 2 * best_ny - 4,
        "gap_x": gap_x,
        "gap_y": gap_y,
        "max_spacing_a": max(gap_x, gap_y),
        "edge_offset": edge_offset,
    }


def check_column(data: Dict[str, Any]) -> ComplianceReport:
    """TBDY 2018 §7.3 kolon uygunluk denetimleri."""
    report = ComplianceReport(element_type="column")
    _check_common_materials(report, data, min_cover_mm=30.0)

    bx = float(data.get("bx_mm", 400.0))
    by = float(data.get("by_mm", 600.0))
    ln = float(data.get("clear_height_mm", 3000.0))
    ndm_kn = float(data.get("ndm_kn", 1800.0))
    cover = float(data.get("cover_mm", 35.0))
    bar_count = int(data.get("bar_count", 12))
    bar_dia = float(data.get("bar_dia_mm", 16.0))
    stirrup_dia = float(data.get("stirrup_dia_mm", 8.0))
    s_conf = float(data.get("stirrup_spacing_conf_mm", 90.0))
    s_mid = float(data.get("stirrup_spacing_mid_mm", 180.0))

    concrete = CONCRETE_GRADES.get(str(data.get("concrete_class", "C30")).upper(), CONCRETE_GRADES["C30"])
    b_min = min(bx, by)
    b_max = max(bx, by)
    ac = bx * by

    # 1. Enkesit alt sınırı (b_min >= 300 mm)
    report.add(
        ComplianceItem(
            code="COL_MIN_DIM",
            regulation_ref="TBDY 2018 §7.3.1.1",
            title="Minimum Kolon Kenarı (b_min)",
            actual=f"{bx:.0f}×{by:.0f} mm",
            limit="b_min ≥ 300 mm",
            status=ComplianceStatus.PASS if b_min >= 300.0 else ComplianceStatus.FAIL,
            message="Dikdörtgen kolonun en küçük enkesit boyutu 300 mm'den az olamaz." if b_min < 300.0 else "Kolon enkesit boyutları yönetmeliğe uygundur.",
        )
    )

    # 2. Eksenel yük enkesit alanı koşulu (Ac >= Ndm / (0.40 * fck))
    ac_req = (ndm_kn * 1000.0) / max(0.40 * concrete.fck, 1.0)
    ac_ok = ac >= ac_req
    report.add(
        ComplianceItem(
            code="COL_AXIAL_AREA",
            regulation_ref="TBDY 2018 §7.3.1.2",
            title="Eksenel Yük Alan Koşulu (Ac)",
            actual=f"Ac = {ac/100.0:.0f} cm² (Ndm={ndm_kn:.0f} kN)",
            limit=f"≥ Ndm/(0.40·fck) = {ac_req/100.0:.0f} cm²",
            status=ComplianceStatus.PASS if ac_ok else ComplianceStatus.FAIL,
            message=(
                f"Kolon enkesit alanı ({ac/100.0:.0f} cm²), eksenel yük sınırının ({ac_req/100.0:.0f} cm²) altında kalıyor."
                if not ac_ok
                else "Kolon enkesit alanı tasarım eksenel yükü için yeterlidir."
            ),
        )
    )

    # 3. Asgari boyuna donatı adedi ve çapı (min 4Ø16 veya 6Ø14)
    min_bars_ok = (bar_dia >= 16.0 and bar_count >= 4) or (bar_dia >= 14.0 and bar_count >= 6)
    report.add(
        ComplianceItem(
            code="COL_MIN_BARS",
            regulation_ref="TBDY 2018 §7.3.2.1",
            title="Asgari Boyuna Donatı",
            actual=f"{bar_count}Ø{bar_dia:.0f}",
            limit="≥ 4Ø16 veya 6Ø14",
            status=ComplianceStatus.PASS if min_bars_ok else ComplianceStatus.FAIL,
            message="Kolonlarda en az 4Ø16 veya 6Ø14 boyuna donatı bulunmalıdır." if not min_bars_ok else "Asgari boyuna donatı sayısı ve çapı uygundur.",
        )
    )

    # 4. Boyuna donatı oranı (0.01 <= rho_t <= 0.04)
    as_total = rebar_area_mm2(bar_dia, bar_count)
    rho = as_total / ac if ac > 0 else 0.0
    if rho < 0.01:
        rho_status = ComplianceStatus.FAIL
        rho_msg = f"Boyuna donatı oranı ({rho:.4f}) minimum 0.0100 sınırının altında."
    elif rho > 0.04:
        rho_status = ComplianceStatus.FAIL
        rho_msg = f"Boyuna donatı oranı ({rho:.4f}) maksimum 0.0400 sınırını aşıyor."
    else:
        rho_status = ComplianceStatus.PASS
        rho_msg = "Kolon boyuna donatı oranı 0.01 – 0.04 aralığındadır."

    report.add(
        ComplianceItem(
            code="COL_RHO",
            regulation_ref="TBDY 2018 §7.3.2.1",
            title="Boyuna Donatı Oranı (ρt)",
            actual=f"{rho:.4f} (%{rho*100:.2f})",
            limit="0.0100 ≤ ρt ≤ 0.0400",
            status=rho_status,
            message=rho_msg,
        )
    )

    # 5. Sarılma bölgesi uzunluğu (lc >= max(b_max, ln/6, 500))
    lc_req = max(b_max, ln / 6.0, 500.0)
    report.add(
        ComplianceItem(
            code="COL_LC",
            regulation_ref="TBDY 2018 §7.3.4.1",
            title="Sarılma Bölgesi Uzunluğu (lc)",
            actual=f"lc = {lc_req:.0f} mm",
            limit=f"≥ max(b_max, ln/6, 500) = {lc_req:.0f} mm",
            status=ComplianceStatus.PASS,
            message=f"Kolon alt ve üst uçlarında lc = {lc_req:.0f} mm boyunca sarılma bölgesi uygulanacaktır.",
        )
    )

    # 6. Sarılma bölgesi etriye aralığı (50 <= sc <= min(b_min/3, 6*phi_l, 150))
    s_conf_max = min(b_min / 3.0, 6.0 * bar_dia, 150.0)
    s_conf_ok = stirrup_dia >= 8.0 and 50.0 <= s_conf <= s_conf_max
    report.add(
        ComplianceItem(
            code="COL_STIRRUP_CONF",
            regulation_ref="TBDY 2018 §7.3.4.1",
            title="Sarılma Etriye Aralığı (sc)",
            actual=f"Ø{stirrup_dia:.0f}/{s_conf:.0f} mm",
            limit=f"Ø≥8, 50 ≤ sc ≤ {s_conf_max:.0f} mm",
            status=ComplianceStatus.PASS if s_conf_ok else ComplianceStatus.FAIL,
            message=(
                f"Sarılma etriye aralığı 50 mm ile min(b_min/3, 6·Øl, 150) = {s_conf_max:.0f} mm arasında ve Ø≥8 olmalıdır."
                if not s_conf_ok
                else "Sarılma bölgesi enine donatısı TBDY 2018'e uygundur."
            ),
        )
    )

    # 7. Orta bölge etriye aralığı (so <= min(b_min/2, 200))
    s_mid_max = min(b_min / 2.0, 200.0)
    report.add(
        ComplianceItem(
            code="COL_STIRRUP_MID",
            regulation_ref="TBDY 2018 §7.3.4.2",
            title="Orta Bölge Etriye Aralığı (so)",
            actual=f"Ø{stirrup_dia:.0f}/{s_mid:.0f} mm",
            limit=f"so ≤ min(b_min/2, 200) = {s_mid_max:.0f} mm",
            status=ComplianceStatus.PASS if s_mid <= s_mid_max else ComplianceStatus.FAIL,
            message=f"Kolon orta bölgesinde etriye aralığı {s_mid_max:.0f} mm'yi aşmamalıdır." if s_mid > s_mid_max else "Orta bölge etriye aralığı uygundur.",
        )
    )

    # 8. Çiroz mesafe kontrolü (a <= 25 * phi_etriye)
    dist_info = distribute_column_bars(bx, by, cover, stirrup_dia, bar_dia, bar_count)
    a_actual = dist_info["max_spacing_a"]
    a_limit = 25.0 * stirrup_dia
    report.add(
        ComplianceItem(
            code="COL_CROSSTIE_A",
            regulation_ref="TBDY 2018 §7.3.4.1",
            title="Çiroz Mesafe Kontrolü (a ≤ 25·Øe)",
            actual=f"a = {a_actual:.0f} mm ({dist_info['nx']}×{dist_info['ny']} dizilim)",
            limit=f"≤ 25·Ø{stirrup_dia:.0f} = {a_limit:.0f} mm",
            status=ComplianceStatus.PASS if a_actual <= a_limit else ComplianceStatus.FAIL,
            message=(
                f"Etriye/çiroz kolları arasındaki yatay mesafe ({a_actual:.0f} mm) 25·Øetriye ({a_limit:.0f} mm) sınırını aşıyor."
                if a_actual > a_limit
                else "Etriye ve çiroz kolları arasındaki mesafe yönetmelik sınırındadır."
            ),
        )
    )

    return report


def check_slab(data: Dict[str, Any]) -> ComplianceReport:
    """TS 500 §11 ve TBDY 2018 §7.11 döşeme uygunluk denetimleri."""
    report = ComplianceReport(element_type="slab")
    _check_common_materials(report, data, min_cover_mm=15.0)

    lsn = float(data.get("lsn_mm", data.get("lx_mm", 4200.0)))
    lln = float(data.get("lln_mm", data.get("ly_mm", 5400.0)))
    if lsn > lln:
        lsn, lln = lln, lsn

    alpha_s = min(max(float(data.get("alpha_s", 0.50)), 0.0), 1.0)
    hf = float(data.get("thickness_mm", 130.0))
    cover = float(data.get("cover_mm", 20.0))
    phi_x = float(data.get("main_bar_dia_mm", 10.0))
    s_x = float(data.get("main_bar_spacing_mm", 150.0))
    phi_y = float(data.get("dist_bar_dia_mm", 10.0))
    s_y = float(data.get("dist_bar_spacing_mm", 180.0))
    legacy_type = data.get("slab_type")

    m = lln / max(lsn, 1.0)
    is_two_way = m <= 2.0 and legacy_type != "cantilever"

    # 1. Çalışma Doğrultusu (m = l_ln / l_sn)
    behavior_tr = "Çift Doğrultulu" if is_two_way else "Tek Doğrultulu"
    report.add(
        ComplianceItem(
            code="SLAB_BEHAVIOR",
            regulation_ref="TS 500 §11.1",
            title="Döşeme Çalışma Tipi (m = l_ln/l_sn)",
            actual=f"m = {m:.2f} ({behavior_tr})",
            limit="m ≤ 2.0 Çift | m > 2.0 Tek",
            status=ComplianceStatus.PASS,
            message=f"Açıklık oranı m = {m:.2f} olduğundan döşeme {behavior_tr.lower()} olarak değerlendirilmiştir.",
        )
    )

    # 2. Minimum döşeme kalınlığı (TS 500 §11.2.2 / §11.4.2)
    if legacy_type == "cantilever":
        hf_min = max(120.0, lsn / 12.0)
        hf_ref = "TS 500 §11.2.2"
    elif is_two_way:
        hf_min = max(80.0, (lsn / (15.0 + 20.0 / m)) * (1.0 - alpha_s / 4.0))
        hf_ref = "TS 500 §11.4.2 / TBDY §7.11"
    else:
        divisor = 25.0 if alpha_s < 0.25 else (30.0 if alpha_s < 0.75 else 35.0)
        hf_min = max(80.0, lsn / divisor)
        hf_ref = "TS 500 §11.2.2 / TBDY §7.11"

    report.add(
        ComplianceItem(
            code="SLAB_THICKNESS",
            regulation_ref=hf_ref,
            title="Minimum Döşeme Kalınlığı (hf)",
            actual=f"{hf:.0f} mm",
            limit=f"≥ hf_min = {hf_min:.1f} mm",
            status=ComplianceStatus.PASS if hf >= hf_min else ComplianceStatus.FAIL,
            message=(
                f"Döşeme kalınlığı ({hf:.0f} mm), TS 500 minimum sınırının ({hf_min:.1f} mm) altındadır."
                if hf < hf_min
                else f"Döşeme kalınlığı TS 500 alt sınırını ({hf_min:.1f} mm) sağlamaktadır."
            ),
        )
    )

    # 3. Faydalı yükseklikler (dx, dy) ve 1 m şerit donatı alanları (Asx, Asy)
    dx = max(hf - cover - phi_x / 2.0, 25.0)
    dy = max(hf - cover - phi_x - phi_y / 2.0, 20.0)
    as_x = rebar_area_mm2(phi_x, 1) * (1000.0 / max(s_x, 1.0))
    as_y = rebar_area_mm2(phi_y, 1) * (1000.0 / max(s_y, 1.0))
    rho_x = as_x / (1000.0 * dx)
    rho_y = as_y / (1000.0 * dy)
    rho_tot = rho_x + rho_y

    if is_two_way:
        # Çift doğrultulu: her yön >= 0.0015 ve toplam >= 0.0035
        dir_ok = rho_x >= 0.0015 and rho_y >= 0.0015
        report.add(
            ComplianceItem(
                code="SLAB_RHO_DIR",
                regulation_ref="TS 500 §11.4.5",
                title="Her Yönde Min. Donatı Oranı",
                actual=f"ρx={rho_x:.4f} (dx={dx:.0f}), ρy={rho_y:.4f} (dy={dy:.0f})",
                limit="ρx, ρy ≥ 0.0015",
                status=ComplianceStatus.PASS if dir_ok else ComplianceStatus.FAIL,
                message=(
                    "Çift doğrultulu döşemede her iki yönde minimum donatı oranı 0.0015 olmalıdır."
                    if not dir_ok
                    else f"Asx={as_x:.0f} mm²/m, Asy={as_y:.0f} mm²/m — yön oranları uygundur."
                ),
            )
        )
        tot_ok = rho_tot >= 0.0035
        report.add(
            ComplianceItem(
                code="SLAB_RHO_TOTAL",
                regulation_ref="TS 500 §11.4.5",
                title="Toplam Min. Donatı Oranı (ρx+ρy)",
                actual=f"{rho_tot:.4f}",
                limit="≥ 0.0035",
                status=ComplianceStatus.PASS if tot_ok else ComplianceStatus.FAIL,
                message=(
                    f"Çift doğrultulu döşemede toplam donatı oranı ({rho_tot:.4f}) en az 0.0035 olmalıdır."
                    if not tot_ok
                    else "İki yön toplam donatı oranı TS 500 sınırını sağlamaktadır."
                ),
            )
        )
    else:
        # Tek doğrultulu: asal >= 0.0020 ve dağıtma >= 0.20 * Asx
        report.add(
            ComplianceItem(
                code="SLAB_RHO_MIN",
                regulation_ref="TS 500 §11.2.3",
                title="Asal Donatı Oranı (ρx)",
                actual=f"ρx={rho_x:.4f} (Asx={as_x:.0f} mm²/m)",
                limit="≥ 0.0020",
                status=ComplianceStatus.PASS if rho_x >= 0.0020 else ComplianceStatus.FAIL,
                message="Tek doğrultulu döşemede asal donatı oranı en az 0.0020 olmalıdır." if rho_x < 0.0020 else "Asal donatı oranı uygundur.",
            )
        )
        dist_ok = as_y >= 0.20 * as_x
        report.add(
            ComplianceItem(
                code="SLAB_DIST_BAR",
                regulation_ref="TS 500 §11.2.3",
                title="Dağıtma Donatısı Alanı (Asy)",
                actual=f"Asy={as_y:.0f} mm²/m",
                limit=f"≥ 0.20·Asx = {0.20 * as_x:.0f} mm²/m",
                status=ComplianceStatus.PASS if dist_ok else ComplianceStatus.FAIL,
                message="Dağıtma donatısı alanı asal donatının en az %20'si olmalıdır." if not dist_ok else "Dağıtma donatısı alanı uygundur.",
            )
        )

    # 4. Maksimum kısa yön donatı aralığı: s_x <= min(1.5*hf, 200)
    sx_max = min(1.5 * hf, 200.0)
    sx_ok = phi_x >= 8.0 and s_x <= sx_max
    report.add(
        ComplianceItem(
            code="SLAB_MAIN_SPACING",
            regulation_ref="TS 500 §11.4.5",
            title="Kısa Yön Donatı Aralığı (sx)",
            actual=f"Ø{phi_x:.0f}/{s_x:.0f} mm",
            limit=f"Ø≥8, sx ≤ min(1.5·hf, 200) = {sx_max:.0f} mm",
            status=ComplianceStatus.PASS if sx_ok else ComplianceStatus.FAIL,
            message=f"Kısa yön donatı çapı ≥ Ø8 ve aralığı ≤ {sx_max:.0f} mm olmalıdır." if not sx_ok else "Kısa yön donatı aralığı uygundur.",
        )
    )

    # 5. Maksimum uzun yön donatı aralığı: s_y <= min(1.5*hf, 250)
    sy_max = min(1.5 * hf, 250.0)
    sy_ok = phi_y >= 8.0 and s_y <= sy_max
    report.add(
        ComplianceItem(
            code="SLAB_LONG_SPACING",
            regulation_ref="TS 500 §11.4.5",
            title="Uzun Yön Donatı Aralığı (sy)",
            actual=f"Ø{phi_y:.0f}/{s_y:.0f} mm",
            limit=f"Ø≥8, sy ≤ min(1.5·hf, 250) = {sy_max:.0f} mm",
            status=ComplianceStatus.PASS if sy_ok else ComplianceStatus.FAIL,
            message=f"Uzun yön donatı çapı ≥ Ø8 ve aralığı ≤ {sy_max:.0f} mm olmalıdır." if not sy_ok else "Uzun yön donatı aralığı uygundur.",
        )
    )

    # 6. 1 Düz + 1 Pilye aralıkları ve pilye kırılma mesafeleri (0.20*ln)
    sx_duz = 2.0 * s_x
    sy_duz = 2.0 * s_y
    bend_x = 0.20 * lsn
    bend_y = 0.20 * lln
    report.add(
        ComplianceItem(
            code="SLAB_BENTUP_LAYOUT",
            regulation_ref="TS 500 §11.4.5",
            title="1 Düz + 1 Pilye & Kırılma Mesafesi",
            actual=f"X: Ø{phi_x:.0f}/{sx_duz:.0f} D+P (0.20·lsn={bend_x:.0f}) | Y: Ø{phi_y:.0f}/{sy_duz:.0f} D+P (0.20·lln={bend_y:.0f})",
            limit="s_düz = s_pilye = 2·s, kırık = 0.20·ln",
            status=ComplianceStatus.PASS,
            message="Her iki yönde 1 Düz + 1 Pilye aralığı (2·s) ve 0.20·ln kırılma noktaları otomatik hesaplandı.",
        )
    )

    # 7. Düşük Döşeme (Kot Farkı) yük analizi ve süreklilik uyarısı
    if bool(data.get("is_sunken_slab", False)):
        delta_h = float(data.get("drop_height_mm", 200.0))
        gamma_dolgu = float(data.get("fill_unit_weight_kn_m3", 14.0))
        g_kaplama = float(data.get("coating_load_kn_m2", 1.5))
        q_live = float(data.get("live_load_kn_m2", 2.0))

        g_oz = (hf / 1000.0) * 25.0
        g_dolgu = (delta_h / 1000.0) * gamma_dolgu
        g_toplam = g_oz + g_dolgu + g_kaplama
        p_d = 1.4 * g_toplam + 1.6 * q_live

        report.add(
            ComplianceItem(
                code="SLAB_SUNKEN_LOAD",
                regulation_ref="TS 498 / TS 500 §6.2",
                title="Düşük Döşeme Yük Analizi (pd)",
                actual=f"pd = {p_d:.2f} kN/m² (g={g_toplam:.2f}, q={q_live:.2f})",
                limit=f"g_öz={g_oz:.2f} + g_dolgu={g_dolgu:.2f} + g_kap={g_kaplama:.2f}",
                status=ComplianceStatus.PASS,
                message=f"Tasarım yükü pd = 1.4·{g_toplam:.2f} + 1.6·{q_live:.2f} = {p_d:.2f} kN/m² olarak hesaplandı.",
            )
        )

        if delta_h >= hf:
            report.add(
                ComplianceItem(
                    code="SLAB_SUNKEN_CONTINUITY",
                    regulation_ref="TBDY 2018 §7.11 / TS 500",
                    title="Düşük Döşeme Süreklilik & Ankraj",
                    actual=f"Δh = {delta_h:.0f} mm ≥ hf = {hf:.0f} mm",
                    limit="Δh < hf (süreklilik için)",
                    status=ComplianceStatus.WARN,
                    message="Süreklilik kesilir, düşük döşeme donatıları kiriş gövdesine tam ankrajlanmalıdır.",
                )
            )
        else:
            report.add(
                ComplianceItem(
                    code="SLAB_SUNKEN_CONTINUITY",
                    regulation_ref="TBDY 2018 §7.11 / TS 500",
                    title="Düşük Döşeme Süreklilik & Ankraj",
                    actual=f"Δh = {delta_h:.0f} mm < hf = {hf:.0f} mm",
                    limit="Δh < hf",
                    status=ComplianceStatus.PASS,
                    message="Kot farkı döşeme kalınlığından küçük olduğundan kısmi süreklilik korunur.",
                )
            )

    return report


def check_shear_wall(data: Dict[str, Any]) -> ComplianceReport:
    """TBDY 2018 §7.6 betonarme perde uygunluk denetimleri."""
    report = ComplianceReport(element_type="shear_wall")
    _check_common_materials(report, data, min_cover_mm=25.0)

    lw = float(data.get("lw_mm", 3000.0))
    bw = float(data.get("bw_mm", 300.0))
    hk = float(data.get("story_height_mm", 3000.0))
    hw = float(data.get("total_height_mm", 18000.0))
    ndm_kn = float(data.get("ndm_kn", 3200.0))
    cover = float(data.get("cover_mm", 30.0))
    wall_zone = str(data.get("wall_zone", "critical"))
    is_critical = wall_zone == "critical"

    be_len = float(data.get("boundary_length_mm", 600.0))
    be_count = int(data.get("boundary_bar_count", 10))
    be_dia = float(data.get("boundary_bar_dia_mm", 16.0))
    be_st_dia = float(data.get("boundary_stirrup_dia_mm", 10.0))
    be_s = float(data.get("boundary_stirrup_spacing_mm", 90.0))

    web_v_dia = float(data.get("web_vert_dia_mm", 10.0))
    web_v_s = float(data.get("web_vert_spacing_mm", 200.0))
    web_h_dia = float(data.get("web_horiz_dia_mm", 10.0))
    web_h_s = float(data.get("web_horiz_spacing_mm", 200.0))
    crosstie_density = int(data.get("web_crosstie_density", 10))

    concrete = CONCRETE_GRADES.get(str(data.get("concrete_class", "C30")).upper(), CONCRETE_GRADES["C30"])
    ac = lw * bw

    # 1. Perde uzunluk / kalınlık oranı (lw/bw >= 6)
    ratio = lw / max(bw, 1.0)
    report.add(
        ComplianceItem(
            code="WALL_ASPECT",
            regulation_ref="TBDY 2018 §7.6.1.1",
            title="Perde Uzunluk/Kalınlık Oranı (lw/bw)",
            actual=f"{ratio:.2f}",
            limit="≥ 6.00",
            status=ComplianceStatus.PASS if ratio >= 6.0 else ComplianceStatus.FAIL,
            message="Perde tanımı için plandaki uzun kenarın kalınlığa oranı en az 6 olmalıdır." if ratio < 6.0 else "Perde kesit oranı sağlanıyor.",
        )
    )

    # 2. Minimum perde kalınlığı (bw >= max(hk/16, lw/30, 250))
    bw_min = max(hk / 16.0, lw / 30.0, 250.0)
    report.add(
        ComplianceItem(
            code="WALL_BW",
            regulation_ref="TBDY 2018 §7.6.1.2",
            title="Minimum Perde Kalınlığı (bw)",
            actual=f"{bw:.0f} mm",
            limit=f"≥ max(hk/16, lw/30, 250) = {bw_min:.0f} mm",
            status=ComplianceStatus.PASS if bw >= bw_min else ComplianceStatus.FAIL,
            message=f"Perde gövde kalınlığı en az {bw_min:.0f} mm olmalıdır." if bw < bw_min else "Perde kalınlığı yönetmeliğe uygundur.",
        )
    )

    # 3. Eksenel yük oranı (Ndm / (Ac * fck) <= 0.35)
    axial_ratio = (ndm_kn * 1000.0) / max(ac * concrete.fck, 1.0)
    report.add(
        ComplianceItem(
            code="WALL_AXIAL",
            regulation_ref="TBDY 2018 §7.6.1.2",
            title="Eksenel Yük Oranı (Ndm/Ac·fck)",
            actual=f"{axial_ratio:.3f} (Ndm={ndm_kn:.0f} kN)",
            limit="≤ 0.350",
            status=ComplianceStatus.PASS if axial_ratio <= 0.35 else ComplianceStatus.FAIL,
            message="Perde eksenel yük oranı 0.35 üst sınırını aşıyor; kesit artırılmalıdır." if axial_ratio > 0.35 else "Eksenel yük oranı sınır içerisindedir.",
        )
    )

    # 4. Kritik perde yüksekliği hesabı (Hcr = min(max(lw, Hw/6), 2*lw))
    h_cr = min(max(lw, hw / 6.0), 2.0 * lw)
    zone_tr = "Kritik Yükseklik İçi (z ≤ Hcr)" if is_critical else "Kritik Yükseklik Dışı (z > Hcr)"
    report.add(
        ComplianceItem(
            code="WALL_HCR",
            regulation_ref="TBDY 2018 §7.6.2.2",
            title="Kritik Perde Yüksekliği (Hcr)",
            actual=f"Hcr = {h_cr:.0f} mm | {zone_tr}",
            limit="max(lw, Hw/6) ≤ Hcr ≤ 2·lw",
            status=ComplianceStatus.PASS,
            message=f"Hw={hw:.0f} mm ve lw={lw:.0f} mm için Hcr = {h_cr:.0f} mm hesaplandı.",
        )
    )

    # 5. Bölgeye göre minimum uç bölgesi uzunluğu (lu_min)
    be_req = max(0.20 * lw, 2.0 * bw) if is_critical else max(0.10 * lw, bw)
    be_lim_str = f"≥ max(0.20·lw, 2·bw) = {be_req:.0f} mm" if is_critical else f"≥ max(0.10·lw, bw) = {be_req:.0f} mm"
    report.add(
        ComplianceItem(
            code="WALL_BOUNDARY_LEN",
            regulation_ref="TBDY 2018 §7.6.5.1",
            title="Uç Bölgesi Uzunluğu (lu)",
            actual=f"{be_len:.0f} mm",
            limit=be_lim_str,
            status=ComplianceStatus.PASS if be_len >= be_req else ComplianceStatus.FAIL,
            message=f"Seçilen bölgede her uç bölgesi en az {be_req:.0f} mm olmalıdır." if be_len < be_req else "Perde uç bölgesi uzunluğu uygundur.",
        )
    )

    # 6. Her bir uçtaki boyuna donatı (rho_u >= 0.002/0.001 ve min 4Ø14)
    rho_u = rebar_area_mm2(be_dia, be_count) / max(ac, 1.0)
    rho_u_min = 0.0020 if is_critical else 0.0010
    min_u_bars_ok = be_count >= 4 and be_dia >= 14.0
    u_rebar_ok = rho_u >= rho_u_min and min_u_bars_ok
    report.add(
        ComplianceItem(
            code="WALL_BOUNDARY_REBAR",
            regulation_ref="TBDY 2018 §7.6.5.2",
            title="Uç Bölgesi Boyuna Donatısı (ρu)",
            actual=f"{be_count}Ø{be_dia:.0f} (ρu={rho_u:.4f})",
            limit=f"ρu ≥ {rho_u_min:.4f}, min 4Ø14",
            status=ComplianceStatus.PASS if u_rebar_ok else ComplianceStatus.FAIL,
            message=f"Her uç bölgesinde en az 4Ø14 ve ρu ≥ {rho_u_min:.4f} boyuna donatı gereklidir." if not u_rebar_ok else "Uç bölgesi boyuna donatısı uygundur.",
        )
    )

    # 7. Uç bölgesi sargı etriyesi aralığı (su)
    su_max = min(bw / 3.0, 6.0 * be_dia, 100.0) if is_critical else min(bw / 2.0, 200.0)
    su_ok = be_st_dia >= 8.0 and 50.0 <= be_s <= su_max
    report.add(
        ComplianceItem(
            code="WALL_BOUNDARY_STIRRUP",
            regulation_ref="TBDY 2018 §7.6.5.2",
            title="Uç Bölgesi Etriye Aralığı (su)",
            actual=f"Ø{be_st_dia:.0f}/{be_s:.0f} mm",
            limit=f"Ø≥8, 50 ≤ su ≤ {su_max:.0f} mm",
            status=ComplianceStatus.PASS if su_ok else ComplianceStatus.FAIL,
            message=f"Uç bölgesi sargı etriyesi Ø≥8 ve 50 ≤ su ≤ {su_max:.0f} mm olmalıdır." if not su_ok else "Uç bölgesi etriye aralığı uygundur.",
        )
    )

    # 8. Uç bölgesi çiroz mesafesi (a <= 25 * phi_etr)
    be_dist = distribute_column_bars(be_len, bw, cover, be_st_dia, be_dia, be_count)
    a_actual = be_dist["max_spacing_a"]
    a_limit = 25.0 * be_st_dia
    report.add(
        ComplianceItem(
            code="WALL_BOUNDARY_A",
            regulation_ref="TBDY 2018 §7.6.5.2",
            title="Uç Bölgesi Çiroz Mesafesi (a)",
            actual=f"a = {a_actual:.0f} mm ({be_dist['nx']}×{be_dist['ny']})",
            limit=f"≤ 25·Ø{be_st_dia:.0f} = {a_limit:.0f} mm",
            status=ComplianceStatus.PASS if a_actual <= a_limit else ComplianceStatus.FAIL,
            message=f"Uç bölgesi çiroz kolları arası ({a_actual:.0f} mm) 25·Øetr ({a_limit:.0f} mm) sınırını aşıyor." if a_actual > a_limit else "Uç bölgesi çiroz mesafesi uygundur.",
        )
    )

    # 9. Gövde düşey donatısı (rho_sv >= 0.0025 ve sv <= 250 mm)
    rho_sv = (2.0 * rebar_area_mm2(web_v_dia, 1) * (1000.0 / max(web_v_s, 1.0))) / (bw * 1000.0)
    wv_ok = rho_sv >= 0.0025 and web_v_s <= 250.0 and web_v_dia >= 8.0
    report.add(
        ComplianceItem(
            code="WALL_WEB_VERT",
            regulation_ref="TBDY 2018 §7.6.3.1",
            title="Gövde Düşey Donatısı (ρsv, sv)",
            actual=f"Ø{web_v_dia:.0f}/{web_v_s:.0f} (ρsv={rho_sv:.4f})",
            limit="ρsv ≥ 0.0025, sv ≤ 250 mm",
            status=ComplianceStatus.PASS if wv_ok else ComplianceStatus.FAIL,
            message="Gövde düşey donatı oranı ≥ 0.0025 ve aralığı ≤ 250 mm olmalıdır." if not wv_ok else "Gövde düşey donatısı uygundur.",
        )
    )

    # 10. Gövde yatay donatısı (rho_sh >= 0.0025 ve sh <= 250 mm)
    rho_sh = (2.0 * rebar_area_mm2(web_h_dia, 1) * (1000.0 / max(web_h_s, 1.0))) / (bw * 1000.0)
    wh_ok = rho_sh >= 0.0025 and web_h_s <= 250.0 and web_h_dia >= 8.0
    report.add(
        ComplianceItem(
            code="WALL_WEB_HORIZ",
            regulation_ref="TBDY 2018 §7.6.3.1",
            title="Gövde Yatay Donatısı (ρsh, sh)",
            actual=f"Ø{web_h_dia:.0f}/{web_h_s:.0f} (ρsh={rho_sh:.4f})",
            limit="ρsh ≥ 0.0025, sh ≤ 250 mm",
            status=ComplianceStatus.PASS if wh_ok else ComplianceStatus.FAIL,
            message="Gövde yatay donatı oranı ≥ 0.0025 ve aralığı ≤ 250 mm olmalıdır." if not wh_ok else "Gövde yatay donatısı uygundur.",
        )
    )

    # 11. Gövde çiroz yoğunluğu (>= 10 kritik içi, >= 4 kritik dışı)
    min_crosstie = 10 if is_critical else 4
    report.add(
        ComplianceItem(
            code="WALL_WEB_CROSSTIE",
            regulation_ref="TBDY 2018 §7.6.3.2",
            title="Gövde Çiroz Yoğunluğu",
            actual=f"{crosstie_density} adet/m²",
            limit=f"≥ {min_crosstie} adet/m²",
            status=ComplianceStatus.PASS if crosstie_density >= min_crosstie else ComplianceStatus.FAIL,
            message=f"Seçilen bölgede gövde çirozu en az {min_crosstie} adet/m² olmalıdır." if crosstie_density < min_crosstie else "Gövde çiroz yoğunluğu uygundur.",
        )
    )

    return report


def check_stair(data: Dict[str, Any]) -> ComplianceReport:
    """TS 500 ve betonarme detaylandırma kurallarına göre merdiven denetimi."""
    report = ComplianceReport(element_type="stair")
    _check_common_materials(report, data, min_cover_mm=20.0)

    # Yeni girdi alanları (H_kol, n_r) veya geriye dönük (riser_mm, step_count) desteği
    if "flight_rise_mm" in data or "riser_count" in data:
        h_kol = float(data.get("flight_rise_mm", 1500.0))
        n_r = max(int(data.get("riser_count", 9)), 2)
        riser = h_kol / n_r
    elif "riser_mm" in data:
        riser = float(data.get("riser_mm", 175.0))
        n_r = max(int(data.get("step_count", 10)), 2)
        h_kol = riser * n_r
    else:
        h_kol = 1500.0
        n_r = 9
        riser = h_kol / n_r

    n_b = max(n_r - 1, 1)
    tread = float(data.get("tread_mm", 290.0))
    l_s1 = float(data.get("bottom_landing_mm", 1200.0))
    l_s2 = float(data.get("top_landing_mm", 1200.0))
    hp = float(data.get("waist_thickness_mm", 160.0))
    cover = float(data.get("cover_mm", 20.0))
    main_dia = float(data.get("main_bar_dia_mm", 12.0))
    main_s = float(data.get("main_bar_spacing_mm", 150.0))
    dist_dia = float(data.get("dist_bar_dia_mm", 8.0))
    dist_s = float(data.get("dist_bar_spacing_mm", 200.0))

    concrete = CONCRETE_GRADES.get(str(data.get("concrete_class", "C30")).upper(), CONCRETE_GRADES["C30"])
    steel = STEEL_GRADES.get(str(data.get("steel_class", "S420")).upper(), STEEL_GRADES["S420"])

    l_kol = n_b * tread
    l_top = l_s1 + l_kol + l_s2
    slope_deg = math.degrees(math.atan2(riser, max(tread, 1.0)))
    blondel_cm = (2.0 * riser + tread) / 10.0

    # 1. Blondel ergonomi kontrolü (60 <= 2r + b <= 64 cm)
    blondel_ok = 60.0 <= blondel_cm <= 64.0
    report.add(
        ComplianceItem(
            code="STAIR_ERGONOMY",
            regulation_ref="Blondel Ergonomi (2r+b)",
            title="Basamak Ergonomisi (2r + b)",
            actual=f"2r+b = {blondel_cm:.1f} cm (r={riser/10:.2f}, b={tread/10:.1f} cm)",
            limit="60.0 – 64.0 cm",
            status=ComplianceStatus.PASS if blondel_ok else ComplianceStatus.WARN,
            message="Basamak oranı (2r+b) 60–64 cm konfor aralığının dışında." if not blondel_ok else "Basamak oranları (2r+b) ergonomik sınırlar içerisindedir.",
        )
    )

    # 2. Merdiven eğim açısı kontrolü (25° <= alpha <= 38°)
    slope_ok = 25.0 <= slope_deg <= 38.0
    report.add(
        ComplianceItem(
            code="STAIR_SLOPE",
            regulation_ref="Mimari/Yapısal Standart",
            title="Merdiven Eğim Açısı (α)",
            actual=f"α = {slope_deg:.1f}° (L_kol={l_kol:.0f}, L_top={l_top:.0f} mm)",
            limit="25.0° – 38.0°",
            status=ComplianceStatus.PASS if slope_ok else ComplianceStatus.WARN,
            message="Merdiven eğim açısı 25°–38° aralığının dışındadır." if not slope_ok else "Merdiven eğim açısı ideal aralıktadır.",
        )
    )

    # 3. Minimum plak kalınlığı (hp >= max(120, L_top / 30))
    hp_min = max(120.0, l_top / 30.0)
    report.add(
        ComplianceItem(
            code="STAIR_WAIST",
            regulation_ref="TS 500 §11.2.2",
            title="Plak Kalınlığı (hp)",
            actual=f"{hp:.0f} mm",
            limit=f"≥ max(120, L_top/30) = {hp_min:.1f} mm",
            status=ComplianceStatus.PASS if hp >= hp_min else ComplianceStatus.FAIL,
            message=f"Merdiven plak kalınlığı en az max(120, L_top/30) = {hp_min:.1f} mm olmalıdır." if hp < hp_min else "Plak kalınlığı TS 500 sınırını sağlamaktadır.",
        )
    )

    # 4. Asal donatı oranı ve aralığı (rho >= 0.0020, s <= min(1.5*hp, 200))
    d_eff = max(hp - cover - main_dia / 2.0, 40.0)
    as_main = rebar_area_mm2(main_dia, 1) * (1000.0 / max(main_s, 1.0))
    rho_main = as_main / (1000.0 * d_eff)
    s_max = min(1.5 * hp, 200.0)
    main_ok = rho_main >= 0.0020 and main_s <= s_max and main_dia >= 10.0
    report.add(
        ComplianceItem(
            code="STAIR_MAIN_REBAR",
            regulation_ref="TS 500 §11.2.3",
            title="Asal Çekme Donatısı",
            actual=f"Ø{main_dia:.0f}/{main_s:.0f} (ρ={rho_main:.4f}, d={d_eff:.0f} mm)",
            limit=f"Ø≥10, ρ ≥ 0.0020, s ≤ {s_max:.0f} mm",
            status=ComplianceStatus.PASS if main_ok else ComplianceStatus.FAIL,
            message=f"Asal donatı ≥ Ø10, ρ ≥ 0.0020 ve aralık ≤ {s_max:.0f} mm olmalıdır." if not main_ok else f"Asal donatı (As={as_main:.0f} mm²/m) uygundur.",
        )
    )

    # 5. Dağıtma donatısı (As_dag >= 0.20 * As_asal, s <= 250 mm)
    as_dist = rebar_area_mm2(dist_dia, 1) * (1000.0 / max(dist_s, 1.0))
    dist_ok = dist_dia >= 8.0 and dist_s <= 250.0 and as_dist >= 0.20 * as_main
    report.add(
        ComplianceItem(
            code="STAIR_DIST_REBAR",
            regulation_ref="TS 500 §11.2.3",
            title="Dağıtma Donatısı",
            actual=f"Ø{dist_dia:.0f}/{dist_s:.0f} (As={as_dist:.0f} mm²/m)",
            limit=f"s ≤ 250 mm, As ≥ {0.20 * as_main:.0f} mm²/m",
            status=ComplianceStatus.PASS if dist_ok else ComplianceStatus.FAIL,
            message="Dağıtma donatısı ≥ Ø8, s ≤ 250 mm ve en az 0.20·As_asal olmalıdır." if not dist_ok else "Dağıtma donatısı TS 500 sınırlarına uygundur.",
        )
    )

    # 6. TS 500 İç köşe kenetlenme boyu lb = 0.12 * (fyd / fctd) * phi_asal
    lb_mm = 0.12 * (steel.fyd / max(concrete.fctd, 0.1)) * main_dia
    report.add(
        ComplianceItem(
            code="STAIR_INNER_CORNER_LB",
            regulation_ref="TS 500 §9.1.2",
            title="İç Köşe Kenetlenme Boyu (lb)",
            actual=f"lb = {lb_mm:.0f} mm (Ø{main_dia:.0f} çapraz uzatma)",
            limit="lb = 0.12·(fyd/fctd)·Øasal",
            status=ComplianceStatus.PASS,
            message=f"İç bükey kırık köşede alt çekme donatıları kırılmadan çapraz geçip en az lb = {lb_mm:.0f} mm kenetlenmelidir.",
        )
    )

    return report


def evaluate_element(element_type: str, data: Dict[str, Any]) -> ComplianceReport:
    """Eleman tipine göre TBDY 2018 & TS 500 kural denetleyicisini çalıştırır."""
    evaluators = {
        "beam": check_beam,
        "column": check_column,
        "slab": check_slab,
        "shear_wall": check_shear_wall,
        "stair": check_stair,
    }
    fn = evaluators.get(element_type)
    if fn is None:
        raise ValueError(f"Desteklenmeyen yapı elemanı türü: {element_type}")
    return fn(data)
