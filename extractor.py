"""
extractor.py – Extract key fields from OCR text of shipping documents.

Fields extracted:
  document_no   – Document / B/L number
  date          – Issue date of the document
  shipper       – Shipper / exporter name
  invoice_no    – Invoice number
  po_no         – Purchase-order number
  total_qty     – Total quantity (units)
  gross_weight  – Gross weight
  net_weight    – Net weight
  total_amount  – Total monetary amount
"""
from __future__ import annotations

import re


# ---------------------------------------------------------------------------
# Individual field extractors
# ---------------------------------------------------------------------------

def _first_match(patterns: list[str], text: str) -> str:
    """Return the first captured group from the first matching pattern."""
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


def extract_document_no(text: str) -> str:
    patterns = [
        r"(?:document\s*no\.?|doc\.?\s*no\.?|b/?l\s*no\.?)[:\s#]*([A-Z0-9\-/]+)",
        r"(?:invoice|inv)[\s#]*(?:no\.?)?[:\s]*([A-Z0-9\-/]+)",
    ]
    return _first_match(patterns, text)


def extract_date(text: str) -> str:
    patterns = [
        r"(?:date|issued)[:\s]*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
        r"(?:date|issued)[:\s]*(\d{1,2}\s+\w+\s+\d{4})",
        r"(?:date|issued)[:\s]*(\w+\s+\d{1,2},?\s+\d{4})",
        # ISO format
        r"(?:date|issued)[:\s]*(\d{4}[\/\-]\d{2}[\/\-]\d{2})",
    ]
    return _first_match(patterns, text)


def extract_shipper(text: str) -> str:
    patterns = [
        r"shipper[:\s]+([^\n]+)",
        r"exporter[:\s]+([^\n]+)",
        r"from[:\s]+([^\n]+)",
    ]
    return _first_match(patterns, text)


def extract_invoice_no(text: str) -> str:
    patterns = [
        r"invoice\s*no\.?[:\s#]*([A-Z0-9\-/]+)",
        r"inv\.?\s*no\.?[:\s#]*([A-Z0-9\-/]+)",
    ]
    return _first_match(patterns, text)


def extract_po_no(text: str) -> str:
    patterns = [
        r"p\.?o\.?\s*no\.?[:\s#]*([A-Z0-9\-/]+)",
        r"purchase\s*order\s*(?:no\.?)?[:\s#]*([A-Z0-9\-/]+)",
        r"order\s*(?:no\.?|#)[:\s]*([A-Z0-9\-/]+)",
    ]
    return _first_match(patterns, text)


def extract_total_qty(text: str) -> str:
    patterns = [
        r"total\s*(?:quantity|qty)\.?[:\s]*([0-9,]+(?:\.\d+)?)\s*(?:pcs|units?|ctns?|pkgs?|bags?|sets?)?",
        r"(?:quantity|qty)\.?\s*total[:\s]*([0-9,]+(?:\.\d+)?)",
        r"total\s*(?:no\.?\s*of\s*)?(?:cartons?|packages?|pieces?)[:\s]*([0-9,]+(?:\.\d+)?)",
    ]
    return _first_match(patterns, text)


def extract_gross_weight(text: str) -> str:
    patterns = [
        r"gross\s*weight[:\s]*([0-9,]+(?:\.\d+)?)\s*(?:kgs?|lbs?|kg|lb)?",
        r"g\.?w\.?[:\s]*([0-9,]+(?:\.\d+)?)\s*(?:kgs?|lbs?|kg|lb)?",
    ]
    return _first_match(patterns, text)


def extract_net_weight(text: str) -> str:
    patterns = [
        r"net\s*weight[:\s]*([0-9,]+(?:\.\d+)?)\s*(?:kgs?|lbs?|kg|lb)?",
        r"n\.?w\.?[:\s]*([0-9,]+(?:\.\d+)?)\s*(?:kgs?|lbs?|kg|lb)?",
    ]
    return _first_match(patterns, text)


def extract_total_amount(text: str) -> str:
    patterns = [
        r"total\s*amount[:\s]*([A-Z]{0,3}\s*[\$¥€£]?\s*[0-9,]+(?:\.\d+)?)",
        r"grand\s*total[:\s]*([A-Z]{0,3}\s*[\$¥€£]?\s*[0-9,]+(?:\.\d+)?)",
        r"amount\s*(?:due|payable)?[:\s]*([A-Z]{0,3}\s*[\$¥€£]?\s*[0-9,]+(?:\.\d+)?)",
        r"total[:\s]*([A-Z]{0,3}\s*[\$¥€£]?\s*[0-9,]+(?:\.\d+)?)",
    ]
    return _first_match(patterns, text)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_fields(text: str) -> dict[str, str]:
    """Extract all key fields from OCR *text* and return them as a dict."""
    return {
        "document_no": extract_document_no(text),
        "date": extract_date(text),
        "shipper": extract_shipper(text),
        "invoice_no": extract_invoice_no(text),
        "po_no": extract_po_no(text),
        "total_qty": extract_total_qty(text),
        "gross_weight": extract_gross_weight(text),
        "net_weight": extract_net_weight(text),
        "total_amount": extract_total_amount(text),
    }
