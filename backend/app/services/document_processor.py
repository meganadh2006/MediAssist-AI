"""
Document extraction service for digital PDFs (PyMuPDF), scanned PDFs, and images
(Pillow preprocessing + Tesseract OCR).
"""

from dataclasses import dataclass, field
import io
from pathlib import Path
from typing import List, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image, ImageEnhance, ImageOps
import pytesseract

from app.utils.config import Settings


@dataclass
class ExtractedPage:
    page_number: int
    lines: List[str]
    text: str
    method: str
    ocr_confidence: Optional[float] = None


@dataclass
class ExtractionResult:
    full_text: str
    pages: List[ExtractedPage] = field(default_factory=list)
    extraction_method: str = "unknown"
    page_count: int = 1
    ocr_confidence: Optional[float] = None
    warnings: List[str] = field(default_factory=list)


def _reconstruct_pdf_page_lines(page: fitz.Page) -> List[str]:
    """
    Reconstruct visual lines from PyMuPDF word coordinates so multi-column
    laboratory tables keep Test Name, Value, Unit, and Reference Range aligned.
    """
    words = page.get_text("words")  # (x0, y0, x1, y1, word, block_no, line_no, word_no)
    if not words:
        raw_text = page.get_text("text") or ""
        return [line.strip() for line in raw_text.splitlines() if line.strip()]

    # Sort top-to-bottom then left-to-right
    words_sorted = sorted(words, key=lambda w: (round(w[1], 1), w[0]))
    rows: List[List[Tuple[float, float, str]]] = []
    y_tolerance = 3.5

    for w in words_sorted:
        x0, y0, x1, y1, word_text = float(w[0]), float(w[1]), float(w[2]), float(w[3]), str(w[4]).strip()
        if not word_text:
            continue
        placed = False
        for row in rows:
            # Compare against first item's vertical midpoint in this row
            if abs(y0 - row[0][0]) <= y_tolerance:
                row.append((y0, x0, x1, word_text))
                placed = True
                break
        if not placed:
            rows.append([(y0, x0, x1, word_text)])

    reconstructed_lines: List[str] = []
    for row in rows:
        row_sorted = sorted(row, key=lambda item: item[1])
        parts: List[str] = []
        prev_x1: Optional[float] = None
        for _y0, x0, x1, text in row_sorted:
            if prev_x1 is not None:
                gap = x0 - prev_x1
                # Large horizontal gap indicates a column boundary in a lab table
                if gap > 14.0:
                    parts.append(" | ")
                else:
                    parts.append(" ")
            parts.append(text)
            prev_x1 = x1
        line_str = "".join(parts).strip()
        if line_str:
            reconstructed_lines.append(line_str)
    return reconstructed_lines


def _preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Apply lightweight Pillow preprocessing to improve OCR accuracy on medical scans."""
    img = ImageOps.exif_transpose(image)
    img = img.convert("L")  # Grayscale
    width, height = img.size
    if width < 1400:
        scale = min(2.5, 1600.0 / max(width, 1))
        img = img.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Sharpness(img).enhance(1.4)
    return img


def _run_tesseract_ocr(image: Image.Image, settings: Settings) -> Tuple[str, Optional[float]]:
    """Run Tesseract OCR on a preprocessed Pillow image and compute average word confidence."""
    if not settings.TESSERACT_CMD:
        raise RuntimeError(
            "Tesseract OCR executable was not found. Install Tesseract OCR or set TESSERACT_CMD in backend/.env."
        )
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
    processed = _preprocess_image_for_ocr(image)
    config = "--oem 3 --psm 6"

    text = pytesseract.image_to_string(processed, config=config)
    confidences: List[float] = []
    try:
        data = pytesseract.image_to_data(processed, config=config, output_type=pytesseract.Output.DICT)
        for conf_raw, word in zip(data.get("conf", []), data.get("text", [])):
            if str(word).strip():
                try:
                    c = float(conf_raw)
                    if c >= 0:
                        confidences.append(c)
                except (TypeError, ValueError):
                    pass
    except Exception:
        pass

    avg_conf = round(sum(confidences) / len(confidences), 1) if confidences else None
    return text, avg_conf


def extract_document_content(file_path: Path, file_ext: str, settings: Settings) -> ExtractionResult:
    """Extract structured page lines and full text from PDF or image files."""
    ext = file_ext.lower().lstrip(".")
    warnings: List[str] = []

    if ext == "pdf":
        pages: List[ExtractedPage] = []
        used_ocr = False
        used_digital = False
        ocr_conf_values: List[float] = []

        with fitz.open(str(file_path)) as doc:
            page_count = len(doc)
            if page_count == 0:
                raise ValueError("The uploaded PDF contains zero pages.")

            for idx, page in enumerate(doc, start=1):
                lines = _reconstruct_pdf_page_lines(page)
                joined = "\n".join(lines).strip()

                if len(joined) >= 40:
                    used_digital = True
                    pages.append(
                        ExtractedPage(
                            page_number=idx,
                            lines=lines,
                            text=joined,
                            method="PyMuPDF Digital Extraction",
                        )
                    )
                else:
                    # Fallback to OCR for scanned PDF pages
                    pix = page.get_pixmap(matrix=fitz.Matrix(2.3, 2.3))
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text, conf = _run_tesseract_ocr(img, settings)
                    used_ocr = True
                    if conf is not None:
                        ocr_conf_values.append(conf)
                    ocr_lines = [ln.strip() for ln in ocr_text.splitlines() if ln.strip()]
                    pages.append(
                        ExtractedPage(
                            page_number=idx,
                            lines=ocr_lines,
                            text="\n".join(ocr_lines),
                            method="Tesseract OCR (Scanned PDF)",
                            ocr_confidence=conf,
                        )
                    )

        if used_digital and used_ocr:
            method_label = "Hybrid (PyMuPDF + Tesseract OCR)"
        elif used_ocr:
            method_label = "Tesseract OCR (Scanned PDF)"
            warnings.append("Document appeared scanned; Tesseract OCR was used. Please carefully verify extracted values.")
        else:
            method_label = "PyMuPDF (Digital PDF)"

        avg_ocr_conf = round(sum(ocr_conf_values) / len(ocr_conf_values), 1) if ocr_conf_values else None
        if avg_ocr_conf is not None and avg_ocr_conf < 75.0:
            warnings.append(f"Average OCR confidence is {avg_ocr_conf}%. Manual verification is strongly recommended.")

        full_text = "\n\n".join(f"--- Page {p.page_number} ---\n{p.text}" for p in pages if p.text).strip()
        if not full_text:
            warnings.append("No readable text could be extracted from this PDF.")

        return ExtractionResult(
            full_text=full_text,
            pages=pages,
            extraction_method=method_label,
            page_count=page_count,
            ocr_confidence=avg_ocr_conf,
            warnings=warnings,
        )

    if ext in {"png", "jpg", "jpeg"}:
        with Image.open(str(file_path)) as img:
            ocr_text, avg_conf = _run_tesseract_ocr(img, settings)
        lines = [ln.strip() for ln in ocr_text.splitlines() if ln.strip()]
        text = "\n".join(lines)
        if avg_conf is not None and avg_conf < 75.0:
            warnings.append(f"OCR confidence ({avg_conf}%) is moderate/low. Please review every number carefully.")
        if not text:
            warnings.append("Tesseract OCR did not detect readable text in the image.")
        return ExtractionResult(
            full_text=text,
            pages=[
                ExtractedPage(
                    page_number=1,
                    lines=lines,
                    text=text,
                    method="Tesseract OCR (Image)",
                    ocr_confidence=avg_conf,
                )
            ],
            extraction_method="Tesseract OCR (Image)",
            page_count=1,
            ocr_confidence=avg_conf,
            warnings=warnings,
        )

    raise ValueError(f"Unsupported file extension: {file_ext}")


def build_text_chunks(extraction: ExtractionResult, max_chars: int = 850, overlap_lines: int = 2) -> List[Tuple[int, str, str]]:
    """
    Split extracted pages into overlapping text chunks for RAG indexing.
    Returns list of (page_number, source_label, content).
    """
    chunks: List[Tuple[int, str, str]] = []
    for page in extraction.pages:
        lines = page.lines
        if not lines:
            continue
        start = 0
        while start < len(lines):
            current: List[str] = []
            char_count = 0
            idx = start
            while idx < len(lines):
                line = lines[idx]
                if current and (char_count + len(line) + 1) > max_chars:
                    break
                current.append(line)
                char_count += len(line) + 1
                idx += 1
            chunk_text = "\n".join(current).strip()
            if chunk_text:
                source_label = f"{page.method} · Page {page.page_number}, Lines {start + 1}-{idx}"
                chunks.append((page.page_number, source_label, chunk_text))
            if idx >= len(lines):
                break
            start = max(start + 1, idx - overlap_lines)
    return chunks
