"""DXF motoru ve 6 standart CAD katmanı doğrulama testleri."""

import io
import ezdxf

from core.constants import CAD_LAYERS, LayerName
from core.dxf_engine import render_dxf_bytes
from core.elements import ELEMENT_BUILDERS


def test_dxf_contains_all_six_standard_layers():
    builder = ELEMENT_BUILDERS["beam"]
    scene, _ = builder.generate({"bw_mm": 300, "h_mm": 600, "clear_span_mm": 5000})
    dxf_bytes = render_dxf_bytes(scene)

    doc = ezdxf.read(io.StringIO(dxf_bytes.decode("utf-8")))
    for layer_name, style in CAD_LAYERS.items():
        assert layer_name.value in doc.layers
        layer = doc.layers.get(layer_name.value)
        assert layer.color == style.aci_color
        assert layer.dxf.linetype.upper() == style.linetype.upper()
        assert layer.dxf.lineweight == style.dxf_lineweight

    dims = list(doc.modelspace().query("DIMENSION"))
    assert len(dims) >= 8, "Kiriş DXF dosyasında gerçek AutoCAD DIMENSION nesneleri bulunmalıdır"
    assert all(d.dxf.layer == LayerName.OLCU.value for d in dims)


def test_all_five_elements_render_valid_dxf():
    for elem_type, builder in ELEMENT_BUILDERS.items():
        scene, _ = builder.generate({})
        dxf_bytes = render_dxf_bytes(scene)
        doc = ezdxf.read(io.StringIO(dxf_bytes.decode("utf-8")))
        assert len(list(doc.modelspace())) > 5, f"{elem_type} için yeterli DXF varlığı üretilmedi"
        assert LayerName.BETON.value in doc.layers
        if elem_type in ("column", "slab", "shear_wall", "stair"):
            dims = list(doc.modelspace().query("DIMENSION"))
            assert len(dims) >= 6, f"{elem_type} DXF dosyasında gerçek AutoCAD DIMENSION nesneleri bulunmalıdır"
