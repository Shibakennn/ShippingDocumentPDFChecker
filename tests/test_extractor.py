"""
tests/test_extractor.py – Unit tests for the extractor module.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from extractor import (
    extract_fields,
    extract_document_no,
    extract_date,
    extract_shipper,
    extract_invoice_no,
    extract_po_no,
    extract_total_qty,
    extract_gross_weight,
    extract_net_weight,
    extract_total_amount,
)

SAMPLE_TEXT = """
COMMERCIAL INVOICE

Document No.: INV-2024-0042
Date: 15/03/2024
Shipper: ABC Trading Co., Ltd.
Invoice No.: INV-2024-0042
PO No.: PO-9876
Total Quantity: 500 pcs
Gross Weight: 1200.50 KGS
Net Weight: 1100.00 KGS
Total Amount: USD 15,000.00
"""


def test_extract_fields_returns_all_keys():
    fields = extract_fields(SAMPLE_TEXT)
    expected_keys = {
        "document_no", "date", "shipper", "invoice_no", "po_no",
        "total_qty", "gross_weight", "net_weight", "total_amount",
    }
    assert set(fields.keys()) == expected_keys


def test_extract_date():
    assert extract_date(SAMPLE_TEXT) == "15/03/2024"


def test_extract_shipper():
    result = extract_shipper(SAMPLE_TEXT)
    assert "ABC Trading" in result


def test_extract_invoice_no():
    result = extract_invoice_no(SAMPLE_TEXT)
    assert result == "INV-2024-0042"


def test_extract_po_no():
    result = extract_po_no(SAMPLE_TEXT)
    assert result == "PO-9876"


def test_extract_total_qty():
    result = extract_total_qty(SAMPLE_TEXT)
    assert result == "500"


def test_extract_gross_weight():
    result = extract_gross_weight(SAMPLE_TEXT)
    assert result == "1200.50"


def test_extract_net_weight():
    result = extract_net_weight(SAMPLE_TEXT)
    assert result == "1100.00"


def test_extract_total_amount():
    result = extract_total_amount(SAMPLE_TEXT)
    assert "15,000.00" in result or "15000" in result


def test_empty_text_returns_empty_strings():
    fields = extract_fields("")
    for v in fields.values():
        assert v == "", f"Expected empty string, got: {v!r}"


def test_partial_text():
    text = "PO No.: ABC-123\nGross Weight: 500 kgs"
    fields = extract_fields(text)
    assert fields["po_no"] == "ABC-123"
    assert fields["gross_weight"] == "500"
    assert fields["date"] == ""
    assert fields["shipper"] == ""
