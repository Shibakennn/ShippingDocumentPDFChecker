"""
ocr.py – Convert a scanned PDF to images and extract text via Tesseract OCR.
"""
from __future__ import annotations

import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io


def pdf_to_images(pdf_path: str, dpi: int = 200) -> list[Image.Image]:
    """Render every page of *pdf_path* to a PIL Image at the given DPI."""
    doc = fitz.open(pdf_path)
    images: list[Image.Image] = []
    for page in doc:
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        images.append(img)
    doc.close()
    return images


def images_to_text(images: list[Image.Image], lang: str = "eng") -> str:
    """Run Tesseract OCR on a list of PIL Images and return concatenated text."""
    pages: list[str] = []
    for img in images:
        text = pytesseract.image_to_string(img, lang=lang)
        pages.append(text)
    return "\n\n".join(pages)


def extract_text_from_pdf(pdf_path: str, dpi: int = 200, lang: str = "eng") -> str:
    """Convert *pdf_path* to images and return OCR text."""
    images = pdf_to_images(pdf_path, dpi=dpi)
    return images_to_text(images, lang=lang)
