"""A4 Yatay (Landscape) vektörel PDF pafta motoru testleri."""

from core.elements import ELEMENT_BUILDERS
from core.pdf_engine import render_pdf_bytes


def test_all_five_elements_generate_a4_landscape_pdf():
    for elem_type, builder in ELEMENT_BUILDERS.items():
        scene, _ = builder.generate({})
        pdf_bytes = render_pdf_bytes(scene)
        assert pdf_bytes.startswith(b"%PDF-"), f"{elem_type} geçerli PDF başlığı üretmedi"
        # A4 landscape MediaBox: ~841.89 x 595.28 pt
        assert b"841.889" in pdf_bytes or b"841.89" in pdf_bytes
        assert b"595.275" in pdf_bytes or b"595.28" in pdf_bytes
