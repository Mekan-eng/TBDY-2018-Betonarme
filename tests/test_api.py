"""FastAPI uç noktaları entegrasyon testleri."""

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_and_capabilities():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

    cap = client.get("/api/system/capabilities")
    assert cap.status_code == 200
    body = cap.json()
    assert set(body["supported_elements"]) == {"beam", "column", "slab", "shear_wall", "stair"}
    assert set(body["cad_layers"]) == {"BETON", "DONATI_BOYUNA", "ETRIYE_CIROZ", "OLCU", "YAZI_ANTET", "AKS"}


def test_preview_and_exports_for_all_elements():
    for elem in ("beam", "column", "slab", "shear_wall", "stair"):
        prev = client.post(f"/api/preview/{elem}", json={})
        assert prev.status_code == 200
        data = prev.json()
        assert "<svg" in data["svg"]
        assert data["compliance"]["element_type"] == elem

        pdf_res = client.post(f"/api/export/{elem}/pdf", json={})
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")

        dxf_res = client.post(f"/api/export/{elem}/dxf", json={})
        assert dxf_res.status_code == 200
        assert b"SECTION" in dxf_res.content
        assert b"DONATI_BOYUNA" in dxf_res.content


def test_dwg_endpoint_handles_oda_availability():
    res = client.post("/api/export/stair/dwg", json={})
    assert res.status_code in (200, 503)
    if res.status_code == 503:
        assert "ODA File Converter" in res.json().get("detail", "")


def test_student_mode_steps_and_report_pdf_for_all_elements():
    for elem in ("beam", "column", "slab", "shear_wall", "stair"):
        prev = client.post(f"/api/preview/{elem}", json={})
        assert prev.status_code == 200
        items = prev.json()["compliance"]["items"]
        assert len(items) >= 7
        assert all(item.get("formula") and item.get("steps") and item.get("tip") for item in items)

        rep = client.post(f"/api/export/{elem}/report-pdf", json={})
        assert rep.status_code == 200
        assert rep.headers["content-type"] == "application/pdf"
        assert rep.content.startswith(b"%PDF-")
