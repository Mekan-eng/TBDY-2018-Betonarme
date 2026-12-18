"""AutoCAD uyumlu DXF motoru (ezdxf) ve ODA File Converter DWG dönüşüm sarmalayıcısı."""

from __future__ import annotations

import glob
import io
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

import ezdxf
from ezdxf.enums import TextEntityAlignment

from core.constants import CAD_LAYERS, LayerName
from core.drawing_ir import (
    Arc,
    AxisMarker,
    Circle,
    Dimension,
    DrawingScene,
    Leader,
    Line,
    Polyline,
    Text,
    decompose_dimension,
)


class ODAConverterNotFoundError(RuntimeError):
    """Sistemde ODA File Converter bulunamadığında fırlatılır."""


class ODAConversionError(RuntimeError):
    """ODA File Converter DXF -> DWG dönüşümü başarısız olduğunda fırlatılır."""


def find_oda_converter() -> Optional[Path]:
    """Sistemde ODA File Converter çalıştırılabilir dosyasını arar."""
    env_path = os.environ.get("ODA_CONVERTER_PATH")
    if env_path:
        candidate = Path(env_path)
        if candidate.is_file():
            return candidate

    for cmd in ("ODAFileConverter", "ODAFileConverter.exe"):
        found = shutil.which(cmd)
        if found:
            return Path(found)

    search_patterns = [
        r"C:\Program Files\ODA\ODAFileConverter*\ODAFileConverter.exe",
        r"C:\Program Files (x86)\ODA\ODAFileConverter*\ODAFileConverter.exe",
        r"C:\Program Files\ODA\*\ODAFileConverter.exe",
    ]
    for pattern in search_patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        for match in matches:
            p = Path(match)
            if p.is_file():
                return p

    return None


def get_oda_capabilities() -> Dict[str, Any]:
    """API ve ön yüz için ODA File Converter durum bilgisini döndürür."""
    oda_path = find_oda_converter()
    return {
        "dwg_available": oda_path is not None,
        "oda_path": str(oda_path) if oda_path else None,
        "message": (
            "ODA File Converter algılandı — otomatik DWG çıktısı etkin."
            if oda_path
            else "ODA File Converter sistemde bulunamadı. DXF ve PDF çıktıları tam uyumludur; DWG için ODA File Converter kurup ODA_CONVERTER_PATH tanımlayabilirsiniz."
        ),
    }


def _setup_standard_layers(doc: ezdxf.document.Drawing) -> None:
    """6 standart mühendislik CAD katmanını tanımlar."""
    # CENTER çizgi tipi yoksa ekle
    if "CENTER" not in doc.linetypes:
        doc.linetypes.add(
            name="CENTER",
            pattern=[1.25, 0.75, -0.15, 0.20, -0.15],
            description="Center ____ _ ____ _ ____",
        )
    if "DASHED" not in doc.linetypes:
        doc.linetypes.add(
            name="DASHED",
            pattern=[0.75, 0.50, -0.25],
            description="Dashed __ __ __ __",
        )

    for layer_name, style in CAD_LAYERS.items():
        if layer_name.value in doc.layers:
            layer = doc.layers.get(layer_name.value)
        else:
            layer = doc.layers.add(layer_name.value)
        layer.color = style.aci_color
        layer.dxf.linetype = style.linetype
        layer.dxf.lineweight = style.dxf_lineweight


def _setup_dimstyle(doc: ezdxf.document.Drawing) -> None:
    """AutoCAD uyumlu mm biriminde TBDY_DIM ölçülendirme stilini tanımlar."""
    if "TBDY_DIM" in doc.dimstyles:
        return
    dimstyle = doc.dimstyles.new("TBDY_DIM")
    dimstyle.dxf.dimtxt = 85.0       # Metin yüksekliği (mm)
    dimstyle.dxf.dimasz = 55.0       # Ok / tik boyutu
    dimstyle.dxf.dimtsz = 30.0       # Mimari tik çizgisi
    dimstyle.dxf.dimexo = 40.0       # Uzatma boşluğu
    dimstyle.dxf.dimexe = 70.0       # Uzatma taşması
    dimstyle.dxf.dimgap = 35.0       # Metin-çizgi boşluğu
    dimstyle.dxf.dimdec = 0          # Tam sayı mm gösterimi
    dimstyle.dxf.dimtad = 1          # Metin ölçü çizgisinin üstünde
    dimstyle.dxf.dimtih = 0          # Metin çizgiye hizalı
    dimstyle.dxf.dimtoh = 0
    dimstyle.dxf.dimclrd = 256       # ByLayer (OLCU -> yeşil)
    dimstyle.dxf.dimclre = 256
    dimstyle.dxf.dimclrt = 256


def render_dxf_document(scene: DrawingScene) -> ezdxf.document.Drawing:
    """DrawingScene nesnesinden katmanlı AutoCAD R2010 DXF belgesi oluşturur."""
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 4  # 4 = Millimeters
    doc.header["$LWDISPLAY"] = 1
    doc.header["$LTSCALE"] = 25.0

    _setup_standard_layers(doc)
    _setup_dimstyle(doc)
    msp = doc.modelspace()

    for ent in scene.entities:
        if isinstance(ent, Line):
            attrs: Dict[str, Any] = {"layer": ent.layer.value}
            if ent.dashed and CAD_LAYERS[ent.layer].linetype == "CONTINUOUS":
                attrs["linetype"] = "DASHED"
            if ent.lineweight_override is not None:
                attrs["lineweight"] = int(round(ent.lineweight_override * 100))
            msp.add_line((ent.x1, ent.y1), (ent.x2, ent.y2), dxfattribs=attrs)

        elif isinstance(ent, Polyline):
            if len(ent.points) < 2:
                continue
            attrs = {"layer": ent.layer.value}
            if ent.lineweight_override is not None:
                attrs["lineweight"] = int(round(ent.lineweight_override * 100))
            msp.add_lwpolyline(ent.points, close=ent.closed, dxfattribs=attrs)

        elif isinstance(ent, Circle):
            attrs = {"layer": ent.layer.value}
            msp.add_circle((ent.cx, ent.cy), ent.r, dxfattribs=attrs)
            if ent.filled:
                hatch = msp.add_hatch(dxfattribs={"layer": ent.layer.value})
                hatch.set_solid_fill()
                edge_path = hatch.paths.add_edge_path()
                edge_path.add_arc(center=(ent.cx, ent.cy), radius=ent.r, start_angle=0.0, end_angle=360.0)

        elif isinstance(ent, Arc):
            msp.add_arc(
                center=(ent.cx, ent.cy),
                radius=ent.r,
                start_angle=ent.start_angle_deg,
                end_angle=ent.end_angle_deg,
                dxfattribs={"layer": ent.layer.value},
            )

        elif isinstance(ent, Text):
            alignment = _map_text_alignment(ent.align, ent.valign)
            txt = msp.add_text(
                ent.content,
                height=ent.height,
                rotation=ent.rotation,
                dxfattribs={"layer": ent.layer.value},
            )
            txt.set_placement((ent.x, ent.y), align=alignment)

        elif isinstance(ent, Dimension):
            dg = decompose_dimension(ent, scene)
            angle_deg = math.degrees(math.atan2(ent.y2 - ent.y1, ent.x2 - ent.x1))
            override = {
                "dimtxt": max(ent.text_height * 0.9, 55.0),
                "dimexo": ent.extension_gap,
                "dimexe": ent.extension_overshoot,
            }
            dim_kwargs: Dict[str, Any] = {
                "base": dg.dim_start,
                "p1": (ent.x1, ent.y1),
                "p2": (ent.x2, ent.y2),
                "angle": angle_deg,
                "dimstyle": "TBDY_DIM",
                "override": override,
                "dxfattribs": {"layer": ent.layer.value},
            }
            if ent.text is not None:
                dim_kwargs["text"] = ent.text
            dim_obj = msp.add_linear_dim(**dim_kwargs)
            dim_obj.render()

        elif isinstance(ent, Leader):
            if len(ent.points) < 2:
                continue
            layer_attr = {"layer": ent.layer.value}
            msp.add_lwpolyline(ent.points, close=False, dxfattribs=layer_attr)
            msp.add_circle(ent.points[0], max(ent.text_height * 0.18, 12.0), dxfattribs=layer_attr)
            p_end = ent.points[-1]
            txt = msp.add_text(
                ent.text,
                height=ent.text_height,
                dxfattribs=layer_attr,
            )
            txt.set_placement(
                (p_end[0] + ent.text_height * 0.25, p_end[1]),
                align=TextEntityAlignment.MIDDLE_LEFT,
            )

        elif isinstance(ent, AxisMarker):
            layer_attr = {"layer": ent.layer.value}
            msp.add_circle((ent.x, ent.y), ent.radius, dxfattribs=layer_attr)
            txt = msp.add_text(
                ent.label,
                height=ent.radius * 0.95,
                dxfattribs=layer_attr,
            )
            txt.set_placement((ent.x, ent.y), align=TextEntityAlignment.MIDDLE_CENTER)

    _add_dxf_title_block(msp, scene)
    return doc


def _add_dxf_title_block(msp, scene: DrawingScene) -> None:
    """Modelspace sağ altına YAZI_ANTET katmanında standart mühendislik anteti ekler."""
    min_x, min_y, max_x, max_y = scene.bounds()
    span = max(max_x - min_x, max_y - min_y, 1000.0)
    tb_w = max(span * 0.36, 1800.0)
    tb_h = tb_w * 0.32
    x0 = max(max_x - tb_w, min_x)
    y0 = min_y - tb_h - span * 0.10

    attr = {"layer": LayerName.YAZI_ANTET.value}
    msp.add_lwpolyline(
        [(x0, y0), (x0 + tb_w, y0), (x0 + tb_w, y0 + tb_h), (x0, y0 + tb_h)],
        close=True,
        dxfattribs=attr,
    )
    row_h = tb_h / 4.0
    for i in range(1, 4):
        msp.add_line((x0, y0 + i * row_h), (x0 + tb_w, y0 + i * row_h), dxfattribs=attr)

    tb = scene.title_block
    lines = [
        f"PROJE: {tb.project_name}",
        f"ELEMAN: {tb.element_code} — {tb.element_type_tr} ({tb.section_summary})",
        f"MALZEME: {tb.concrete_class} / {tb.steel_class} | {tb.regulation} | ÖLÇEK: {tb.scale_text}",
        f"PAFTA: {tb.sheet_no} | TARİH: {tb.date_str} | DURUM: {tb.compliance_summary}",
    ]
    text_h = row_h * 0.38
    for idx, content in enumerate(lines):
        row_y = y0 + (3 - idx) * row_h + row_h * 0.5
        t = msp.add_text(content, height=text_h, dxfattribs=attr)
        t.set_placement((x0 + row_h * 0.35, row_y), align=TextEntityAlignment.MIDDLE_LEFT)


def _map_text_alignment(align: str, valign: str) -> TextEntityAlignment:
    table = {
        ("left", "bottom"): TextEntityAlignment.BOTTOM_LEFT,
        ("center", "bottom"): TextEntityAlignment.BOTTOM_CENTER,
        ("right", "bottom"): TextEntityAlignment.BOTTOM_RIGHT,
        ("left", "middle"): TextEntityAlignment.MIDDLE_LEFT,
        ("center", "middle"): TextEntityAlignment.MIDDLE_CENTER,
        ("right", "middle"): TextEntityAlignment.MIDDLE_RIGHT,
        ("left", "top"): TextEntityAlignment.TOP_LEFT,
        ("center", "top"): TextEntityAlignment.TOP_CENTER,
        ("right", "top"): TextEntityAlignment.TOP_RIGHT,
    }
    return table.get((align, valign), TextEntityAlignment.LEFT)


def render_dxf_bytes(scene: DrawingScene) -> bytes:
    """DrawingScene nesnesini UTF-8 DXF baytlarına dönüştürür."""
    doc = render_dxf_document(scene)
    buffer = io.StringIO()
    doc.write(buffer)
    return buffer.getvalue().encode("utf-8")


def convert_dxf_bytes_to_dwg(dxf_bytes: bytes, base_name: str = "cizim") -> bytes:
    """Sistemdeki ODA File Converter aracılığıyla DXF baytlarını AutoCAD DWG'ye dönüştürür."""
    oda_exe = find_oda_converter()
    if oda_exe is None:
        raise ODAConverterNotFoundError(
            "Sistemde ODA File Converter bulunamadı. DWG çıktısı için ODA File Converter kurulu olmalıdır."
        )

    with tempfile.TemporaryDirectory(prefix="tbdy_oda_") as tmpdir:
        in_dir = Path(tmpdir) / "in"
        out_dir = Path(tmpdir) / "out"
        in_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        dxf_path = in_dir / f"{base_name}.dxf"
        dxf_path.write_bytes(dxf_bytes)

        # ODA CLI: ODAFileConverter <Input Folder> <Output Folder> <Version> <Type> <Recurse> <Audit>
        cmd = [str(oda_exe), str(in_dir), str(out_dir), "ACAD2018", "DWG", "0", "1"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
        dwg_path = out_dir / f"{base_name}.dwg"
        if proc.returncode != 0 or not dwg_path.is_file():
            raise ODAConversionError(
                f"ODA File Converter DWG dönüşümünde hata (kod={proc.returncode}): {proc.stderr or proc.stdout}"
            )
        return dwg_path.read_bytes()


def convert_dxf_to_dwg(dxf_bytes: bytes, base_name: str = "cizim") -> bytes:
    """Tüm 5 eleman için ortak ODA File Converter DXF -> ACAD2018 DWG dönüşüm köprüsü."""
    return convert_dxf_bytes_to_dwg(dxf_bytes, base_name=base_name)
