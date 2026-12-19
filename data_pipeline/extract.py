"""Text extraction helpers for HTML, PDF, and OCR (Devanagari + Odia)."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path


class _TextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = False
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self._skip = True
        elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "tr"):
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript"):
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self.chunks.append(data.strip() + " ")


def extract_html_text(html_content: str) -> list[str]:
    """Extract non-empty lines of text from raw HTML (zero external dependencies)."""
    parser = _TextHTMLParser()
    parser.feed(html_content)
    text = "".join(parser.chunks)
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def extract_pdf_text(pdf_path: str | Path) -> list[str]:
    """Extract text lines from a PDF using ``pdfplumber`` (optional ``[data]`` extra)."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise ImportError("Install `halbi-translate[data]` to extract text from PDFs.") from exc

    lines: list[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            for line in page_text.splitlines():
                cleaned = re.sub(r"\s+", " ", line).strip()
                if cleaned:
                    lines.append(cleaned)
    return lines


def extract_image_ocr(image_path: str | Path, *, lang: str = "hin+ori+eng") -> str:
    """Run Tesseract OCR with Devanagari + Odia + English language packs."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise ImportError("Install `halbi-translate[data]` and Tesseract OCR (`hin`, `ori`) for OCR.") from exc

    with Image.open(image_path) as img:
        return str(pytesseract.image_to_string(img, lang=lang)).strip()
