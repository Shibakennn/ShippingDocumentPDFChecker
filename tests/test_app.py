"""
tests/test_app.py – Integration tests for the Flask application.
"""
import sys
import os
import io
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

# Patch OCR before importing app so no real Tesseract call is made in tests
import unittest.mock as mock


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Create a Flask test client with temporary upload/output dirs."""
    monkeypatch.setenv("SECRET_KEY", "test-secret")

    # Redirect upload and output dirs to temp directories
    import app as flask_app
    monkeypatch.setattr(flask_app, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(flask_app, "OUTPUT_DIR", tmp_path / "output")
    (tmp_path / "uploads").mkdir()
    (tmp_path / "output").mkdir()

    flask_app.app.config["TESTING"] = True
    flask_app.app.config["WTF_CSRF_ENABLED"] = False
    with flask_app.app.test_client() as c:
        yield c, tmp_path


def _dummy_pdf_bytes() -> bytes:
    """Return a minimal valid (but blank) PDF in bytes."""
    import fitz
    doc = fitz.open()
    doc.new_page()
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def test_index_page(client):
    c, _ = client
    resp = c.get("/")
    assert resp.status_code == 200
    assert b"Shipping Document" in resp.data


def test_upload_no_file(client):
    c, _ = client
    resp = c.post("/upload", data={}, follow_redirects=True)
    assert resp.status_code == 200
    assert b"No file" in resp.data


def test_upload_wrong_type(client):
    c, _ = client
    data = {"pdf_file": (io.BytesIO(b"hello"), "test.txt")}
    resp = c.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200
    assert b"PDF" in resp.data


def test_upload_valid_pdf_redirects_to_review(client, monkeypatch):
    c, _ = client
    import app as flask_app

    # Mock out OCR so it doesn't require real Tesseract on a blank page
    monkeypatch.setattr(flask_app, "extract_text_from_pdf", lambda *a, **kw: "PO No.: PO-TEST-001")

    pdf_bytes = _dummy_pdf_bytes()
    data = {"pdf_file": (io.BytesIO(pdf_bytes), "test.pdf")}
    resp = c.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=False)
    assert resp.status_code == 302
    assert "/review/" in resp.location


def test_review_then_save(client, monkeypatch):
    c, tmp_path = client
    import app as flask_app

    monkeypatch.setattr(flask_app, "extract_text_from_pdf", lambda *a, **kw: "PO No.: PO-SAVE-001")

    pdf_bytes = _dummy_pdf_bytes()
    data = {"pdf_file": (io.BytesIO(pdf_bytes), "test.pdf")}
    resp = c.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=False)
    assert resp.status_code == 302

    doc_id = resp.location.split("/review/")[1]

    # GET review page
    resp = c.get(f"/review/{doc_id}")
    assert resp.status_code == 200
    assert b"PO-SAVE-001" in resp.data

    # POST save
    form_data = {
        "document_no": "DOC-001",
        "date": "2024-01-01",
        "shipper": "Test Shipper",
        "invoice_no": "INV-001",
        "po_no": "PO-SAVE-001",
        "total_qty": "100",
        "gross_weight": "200",
        "net_weight": "190",
        "total_amount": "5000",
    }
    resp = c.post(f"/save/{doc_id}", data=form_data, follow_redirects=True)
    assert resp.status_code == 200
    assert b"checked_PO-SAVE-001.pdf" in resp.data

    # JSON should have been written
    json_file = tmp_path / "output" / "checked_PO-SAVE-001.json"
    assert json_file.exists()
    saved = json.loads(json_file.read_text())
    assert saved["po_no"] == "PO-SAVE-001"


def test_review_unknown_doc_id(client):
    c, _ = client
    resp = c.get("/review/nonexistent", follow_redirects=True)
    assert resp.status_code == 200
    assert b"expired" in resp.data.lower() or b"unknown" in resp.data.lower()
