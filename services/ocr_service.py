"""
OCR service for image and PDF document extraction.
"""

import tempfile
from pathlib import Path

import pytesseract
from pytesseract import TesseractNotFoundError
from pdf2image import convert_from_path
from pdf2image.exceptions import PDFInfoNotInstalledError
from PIL import Image

import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class OCRDependencyError(RuntimeError):
    """Raised when OCR runtime dependencies are not installed properly."""


def extract_text_from_document(file_bytes: bytes, filename: str) -> str:
    """
    Extract text from image or PDF using OCR.
    """
    suffix = Path(filename).suffix.lower()
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_doc:
        temp_doc.write(file_bytes)
        temp_path = Path(temp_doc.name)

    try:
        if suffix == ".pdf":
            return _extract_text_from_pdf(temp_path)
        return _extract_text_from_image(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)


def _extract_text_from_image(image_path: Path) -> str:
    """Run OCR on image file."""
    try:
        with Image.open(image_path) as image:
            return pytesseract.image_to_string(image)
    except TesseractNotFoundError as exc:
        raise OCRDependencyError(
            "Tesseract OCR is not installed or not in PATH. "
            "Install Tesseract and add its install folder to PATH."
        ) from exc


def _extract_text_from_pdf(pdf_path: Path) -> str:
    """
    Convert PDF pages to images and run OCR on each page.
    """
    try:
        pages = convert_from_path(str(pdf_path), dpi=250)
    except PDFInfoNotInstalledError as exc:
        raise OCRDependencyError(
            "Poppler is not installed or not in PATH. "
            "Install Poppler and add its bin folder to PATH for PDF OCR."
        ) from exc

    extracted_chunks = []
    for page in pages:
        try:
            extracted_chunks.append(pytesseract.image_to_string(page))
        except TesseractNotFoundError as exc:
            raise OCRDependencyError(
                "Tesseract OCR is not installed or not in PATH. "
                "Install Tesseract and add its install folder to PATH."
            ) from exc
    return "\n".join(chunk.strip() for chunk in extracted_chunks if chunk.strip())
