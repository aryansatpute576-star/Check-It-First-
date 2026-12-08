"""Tesseract OCR wrapper with dynamic language discovery and safe fallback."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass

import numpy as np
import pytesseract
from pytesseract import Output

PREFERRED_LANGUAGES = ("eng", "mar", "hin")
MANUAL_REVIEW_CONFIDENCE_THRESHOLD = 70.0


def _configure_tesseract_cmd() -> None:
    """Locate tesseract binary on Windows if not already on PATH."""
    if shutil.which("tesseract"):
        return
    windows_candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for candidate in windows_candidates:
        if os.path.isfile(candidate):
            pytesseract.pytesseract.tesseract_cmd = candidate
            return


@dataclass(frozen=True)
class OcrResult:
    text: str
    avg_confidence: float
    languages_used: list[str]
    ocr_available: bool


def get_available_ocr_languages() -> tuple[bool, list[str]]:
    """Return (ocr_available, intersected_languages) safely without raising."""
    _configure_tesseract_cmd()
    try:
        installed = set(pytesseract.get_languages(config=""))
    except Exception:
        return False, []
    supported = [lang for lang in PREFERRED_LANGUAGES if lang in installed]
    if not supported and "eng" in installed:
        supported = ["eng"]
    return True, supported


def run_ocr_on_pages(pages: list[np.ndarray]) -> OcrResult:
    """Run Tesseract OCR (--oem 3 --psm 6) on preprocessed grayscale pages."""
    ocr_available, languages = get_available_ocr_languages()
    if not ocr_available or not languages:
        return OcrResult(
            text="",
            avg_confidence=0.0,
            languages_used=[],
            ocr_available=False,
        )

    lang_arg = "+".join(languages)
    all_text_parts: list[str] = []
    confidences: list[float] = []

    for page in pages:
        data = pytesseract.image_to_data(
            page,
            lang=lang_arg,
            config="--oem 3 --psm 6",
            output_type=Output.DICT,
        )
        words: list[str] = []
        raw_texts = data.get("text", [])
        raw_confs = data.get("conf", [])
        for word, conf in zip(raw_texts, raw_confs):
            token = str(word).strip()
            if token:
                words.append(token)
            try:
                conf_val = float(conf)
                if conf_val >= 0 and token:
                    confidences.append(conf_val)
            except (TypeError, ValueError):
                continue

        # Preserve line structure via image_to_string when available for regex parsers
        page_text = pytesseract.image_to_string(
            page, lang=lang_arg, config="--oem 3 --psm 6"
        )
        all_text_parts.append(page_text if page_text.strip() else " ".join(words))

    avg_conf = round(sum(confidences) / len(confidences), 1) if confidences else 0.0
    return OcrResult(
        text="\n".join(all_text_parts),
        avg_confidence=avg_conf,
        languages_used=languages,
        ocr_available=True,
    )
