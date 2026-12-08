"""In-memory PDF text extraction and validation.

Uploaded resumes are never written to disk and their contents are never logged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pymupdf

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 20

MSG_EMPTY_FILE = "Yüklenen dosya boş."
MSG_TOO_LARGE = "PDF dosyası 5 MB sınırını aşıyor."
MSG_NOT_PDF = "Yüklenen dosya geçerli bir PDF değil."
MSG_ENCRYPTED = "PDF şifre korumalı. Lütfen şifresi kaldırılmış bir dosya yükleyin."
MSG_TOO_MANY_PAGES = "PDF en fazla 20 sayfa olabilir."
MSG_SCANNED = (
    "PDF taranmış bir belge gibi görünüyor. Sayfalarda görüntü var ancak "
    "seçilebilir metin katmanı bulunamadı. Lütfen metni seçilebilen bir PDF yükleyin."
)
MSG_EMPTY_TEXT = (
    "PDF dosyasından metin çıkarılamadı. Belge boş veya metin katmanı içermiyor."
)
MSG_CORRUPT = "PDF okunamadı. Dosya bozuk veya desteklenmeyen bir biçimde olabilir."

_READABLE_TEXT = re.compile(r"[^\W\d_]{2,}", flags=re.UNICODE)


@dataclass(frozen=True)
class PdfText:
    """Text extracted from a PDF and the page count used to produce it."""

    text: str
    page_count: int


class PdfValidationError(Exception):
    """Raised when an uploaded PDF cannot be analyzed safely."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def extract_pdf_text(payload: bytes | bytearray) -> str:
    """Return the text layer of a PDF held entirely in memory.

    Raises:
        PdfValidationError: The file is empty, too large, not a PDF, encrypted,
            too long, corrupt, scanned, or has no readable text.
    """
    return read_pdf(payload).text


def read_pdf(payload: bytes | bytearray) -> PdfText:
    """Validate a PDF in memory and return its text layer plus page count."""
    if not isinstance(payload, (bytes, bytearray)):
        raise PdfValidationError(MSG_NOT_PDF)

    data = bytes(payload)
    if not data:
        raise PdfValidationError(MSG_EMPTY_FILE)
    if len(data) > MAX_PDF_BYTES:
        raise PdfValidationError(MSG_TOO_LARGE, status_code=413)
    if b"%PDF-" not in data[:1024]:
        raise PdfValidationError(MSG_NOT_PDF)

    document: pymupdf.Document | None = None
    try:
        try:
            document = pymupdf.open(stream=data, filetype="pdf")
        except Exception as exc:
            raise PdfValidationError(MSG_CORRUPT) from exc

        if document.needs_pass or document.is_encrypted:
            raise PdfValidationError(MSG_ENCRYPTED)

        page_count = document.page_count
        if page_count > MAX_PDF_PAGES:
            raise PdfValidationError(MSG_TOO_MANY_PAGES)
        if page_count < 1:
            raise PdfValidationError(MSG_EMPTY_TEXT)

        parts: list[str] = []
        has_image = False
        for page in document:
            page_text = page.get_text("text") or ""
            parts.append(page_text)
            if page.get_images():
                has_image = True

        text = "\n".join(parts).strip()
        if _READABLE_TEXT.search(text) is None:
            if has_image:
                raise PdfValidationError(MSG_SCANNED)
            raise PdfValidationError(MSG_EMPTY_TEXT)
        return PdfText(text=text, page_count=page_count)
    finally:
        if document is not None:
            document.close()
