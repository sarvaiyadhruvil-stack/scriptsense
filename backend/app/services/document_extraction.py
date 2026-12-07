"""Text extraction that preserves page boundaries and character offsets.

Returns the full text plus ``page_starts`` (character offset where each page begins),
so analysis spans can be mapped back to pages. OCR is used only for image uploads or
PDF pages with no extractable text layer.
"""
from __future__ import annotations

import os
import zipfile
from dataclasses import dataclass, field

PAGE_SEPARATOR = "\n\n"
MAX_PDF_PAGES = 300
MAX_DOCX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024  # zip-bomb guard


class ExtractionError(ValueError):
    pass


@dataclass
class ExtractedDocument:
    text: str
    page_starts: list[int]
    method: str
    ocr_pages: list[int] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _join_pages(pages: list[str]) -> tuple[str, list[int]]:
    starts, parts, pos = [], [], 0
    for i, p in enumerate(pages):
        if i:
            parts.append(PAGE_SEPARATOR)
            pos += len(PAGE_SEPARATOR)
        starts.append(pos)
        parts.append(p)
        pos += len(p)
    return "".join(parts), starts


def extract_pdf(path: str, ocr_fn=None) -> ExtractedDocument:
    import pdfplumber

    pages, ocr_pages, warnings = [], [], []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_PDF_PAGES:
            raise ExtractionError(f"PDF has {len(pdf.pages)} pages; limit is {MAX_PDF_PAGES}")
        for i, page in enumerate(pdf.pages):
            txt = (page.extract_text() or "").strip()
            if len(txt) < 20 and ocr_fn is not None:
                try:
                    img_path = f"{path}.p{i}.png"
                    page.to_image(resolution=200).save(img_path)
                    try:
                        txt = (ocr_fn(img_path) or "").strip()
                        ocr_pages.append(i + 1)
                    finally:
                        if os.path.exists(img_path):
                            os.remove(img_path)
                except Exception as exc:  # OCR is best effort; record it
                    warnings.append(f"OCR failed on page {i + 1}: {type(exc).__name__}")
            pages.append(txt)
    text, starts = _join_pages(pages)
    return ExtractedDocument(text, starts, "pdf_text_layer" + ("+ocr" if ocr_pages else ""), ocr_pages, warnings)


def extract_docx(path: str) -> ExtractedDocument:
    with zipfile.ZipFile(path) as zf:
        if sum(i.file_size for i in zf.infolist()) > MAX_DOCX_UNCOMPRESSED_BYTES:
            raise ExtractionError("DOCX expands beyond the allowed size")
    import docx

    d = docx.Document(path)
    paras = [p.text for p in d.paragraphs]
    text = "\n\n".join(p for p in paras if p.strip())
    return ExtractedDocument(text, [0], "docx", warnings=["DOCX has no fixed pages; all offsets report page 1"])


def extract_txt(path: str) -> ExtractedDocument:
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return ExtractedDocument(raw.decode(enc), [0], f"txt:{enc}")
        except UnicodeDecodeError:
            continue
    raise ExtractionError("text file is not UTF-8 or Windows-1252")


def extract_image(path: str, ocr_fn) -> ExtractedDocument:
    return ExtractedDocument((ocr_fn(path) or "").strip(), [0], "image_ocr", ocr_pages=[1])


def extract(path: str, ext: str, ocr_fn=None) -> ExtractedDocument:
    ext = ext.lower()
    if ext == "pdf":
        return extract_pdf(path, ocr_fn)
    if ext == "docx":
        return extract_docx(path)
    if ext == "txt":
        return extract_txt(path)
    if ext in ("png", "jpg", "jpeg"):
        if ocr_fn is None:
            raise ExtractionError("OCR engine unavailable")
        return extract_image(path, ocr_fn)
    raise ExtractionError(f"unsupported type {ext}")
