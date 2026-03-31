"""
app.py – Flask web application for the Shipping Document OCR Checker.

Routes:
  GET  /            – Upload form
  POST /upload      – Accept PDF, run OCR, redirect to review page
  GET  /review/<id> – Review / edit extracted fields
  POST /save/<id>   – Save checked PDF and JSON, then show confirmation
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import uuid
from pathlib import Path

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from extractor import extract_fields
from ocr import extract_text_from_pdf

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
ALLOWED_EXTENSIONS = {"pdf"}
MAX_CONTENT_MB = 20

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)

_secret_key = os.environ.get("SECRET_KEY")
if not _secret_key:
    logging.warning(
        "SECRET_KEY environment variable is not set. "
        "Using an insecure default – set SECRET_KEY before deploying."
    )
    _secret_key = "change-me-in-production"
app.secret_key = _secret_key

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_MB * 1024 * 1024


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _sanitize_filename(name: str) -> str:
    """Remove / replace characters that are invalid in file names."""
    name = re.sub(r"[^\w\-. ]", "_", name)
    name = name.strip(". ")
    return name or "unknown"


FIELD_LABELS: dict[str, str] = {
    "document_no": "Document No.",
    "date": "Date",
    "shipper": "Shipper",
    "invoice_no": "Invoice No.",
    "po_no": "PO No.",
    "total_qty": "Total Quantity",
    "gross_weight": "Gross Weight",
    "net_weight": "Net Weight",
    "total_amount": "Total Amount",
}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "pdf_file" not in request.files:
        flash("No file part in the request.", "error")
        return redirect(url_for("index"))

    file = request.files["pdf_file"]
    if file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    if not _allowed(file.filename):
        flash("Only PDF files are accepted.", "error")
        return redirect(url_for("index"))

    # Save with a unique ID so concurrent requests don't collide
    doc_id = uuid.uuid4().hex
    safe_name = secure_filename(file.filename)
    upload_path = UPLOAD_DIR / f"{doc_id}_{safe_name}"
    file.save(str(upload_path))

    # Run OCR and extract fields
    try:
        ocr_text = extract_text_from_pdf(str(upload_path))
        fields = extract_fields(ocr_text)
    except Exception as exc:
        flash(f"OCR processing failed: {exc}", "error")
        upload_path.unlink(missing_ok=True)
        return redirect(url_for("index"))

    # Persist temporary state in the server-side session
    session[doc_id] = {
        "upload_path": str(upload_path),
        "original_name": safe_name,
        "fields": fields,
        "ocr_text": ocr_text,
    }

    return redirect(url_for("review", doc_id=doc_id))


@app.route("/review/<doc_id>", methods=["GET"])
def review(doc_id: str):
    data = session.get(doc_id)
    if data is None:
        flash("Session expired or unknown document ID.", "error")
        return redirect(url_for("index"))

    return render_template(
        "review.html",
        doc_id=doc_id,
        fields=data["fields"],
        field_labels=FIELD_LABELS,
        original_name=data["original_name"],
        ocr_text=data["ocr_text"],
    )


@app.route("/save/<doc_id>", methods=["POST"])
def save(doc_id: str):
    data = session.get(doc_id)
    if data is None:
        flash("Session expired or unknown document ID.", "error")
        return redirect(url_for("index"))

    # Collect (possibly edited) field values from the form
    corrected: dict[str, str] = {
        key: request.form.get(key, "").strip()
        for key in FIELD_LABELS
    }

    po_no = _sanitize_filename(corrected.get("po_no") or "unknown")
    upload_path = Path(data["upload_path"])

    # Copy / rename PDF
    pdf_dest = OUTPUT_DIR / f"checked_{po_no}.pdf"
    shutil.copy2(str(upload_path), str(pdf_dest))

    # Save JSON
    json_dest = OUTPUT_DIR / f"checked_{po_no}.json"
    json_dest.write_text(
        json.dumps(corrected, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Clean up session and uploaded file
    session.pop(doc_id, None)
    upload_path.unlink(missing_ok=True)

    flash(
        f"Saved: {pdf_dest.name} and {json_dest.name} in the output folder.",
        "success",
    )
    return render_template(
        "saved.html",
        fields=corrected,
        field_labels=FIELD_LABELS,
        pdf_name=pdf_dest.name,
        json_name=json_dest.name,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    app.run(debug=debug, host="0.0.0.0", port=5000)
