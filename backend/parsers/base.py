"""Shared normalization, date, currency, IFSC, and masking utilities."""

from __future__ import annotations

import re
from datetime import date, datetime

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
IFSC_PATTERN = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
IFSC_CANDIDATE_PATTERN = re.compile(r"\b([A-Z]{4}[0O][A-Z0-9]{6})\b", re.IGNORECASE)
DATE_CANDIDATE_PATTERN = re.compile(
    r"\b(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})\b"
)
AADHAAR_12_PATTERN = re.compile(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b")
AADHAAR_MASKED_PATTERN = re.compile(r"\b[Xx*]{4}[\s-]?[Xx*]{4}[\s-]?(\d{4})\b")


def normalize_ocr_text(text: str) -> str:
    """Normalize Devanagari numerals and whitespace without storing text."""
    if not text:
        return ""
    translated = text.translate(DEVANAGARI_DIGITS)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in translated.splitlines()]
    return "\n".join(line for line in lines if line)


def parse_date_to_iso(raw: str | None) -> str | None:
    """Parse DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY, or YYYY-MM-DD into YYYY-MM-DD."""
    if not raw:
        return None
    cleaned = raw.strip().translate(DEVANAGARI_DIGITS)
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y"):
        try:
            dt = datetime.strptime(cleaned, fmt).date()
            if 1940 <= dt.year <= 2100:
                return dt.isoformat()
        except ValueError:
            continue
    return None


def parse_iso_date(raw: str | None) -> date | None:
    """Convert any supported date string into a datetime.date object."""
    iso = parse_date_to_iso(raw)
    if not iso:
        return None
    try:
        return date.fromisoformat(iso)
    except ValueError:
        return None


def extract_all_dates(text: str) -> list[str]:
    """Find and normalize all dates in OCR text to YYYY-MM-DD order-preserving."""
    results: list[str] = []
    for match in DATE_CANDIDATE_PATTERN.finditer(text):
        iso = parse_date_to_iso(match.group(1))
        if iso and iso not in results:
            results.append(iso)
    return results


def extract_labeled_value(text: str, labels: list[str]) -> str | None:
    """Extract value following any of the given label patterns on a line."""
    for line in text.splitlines():
        for label in labels:
            pattern = re.compile(
                rf"^\s*(?:{label})\s*[:\-–=]\s*(.+?)\s*$",
                re.IGNORECASE,
            )
            m = pattern.match(line)
            if m:
                val = m.group(1).strip(" .|")
                if val:
                    return val
            inline_pattern = re.compile(
                rf"(?:{label})\s*[:\-–=]\s*([^\n|]+)",
                re.IGNORECASE,
            )
            m2 = inline_pattern.search(line)
            if m2:
                val = m2.group(1).strip(" .|")
                if val:
                    return val
    return None


def parse_inr_amount(raw: str | None) -> int | None:
    """Extract integer INR value from strings like 'Rs. 1,20,000/-'."""
    if not raw:
        return None
    cleaned = raw.translate(DEVANAGARI_DIGITS)
    # Remove decimal paise part like .00 if present
    cleaned = re.sub(r"\.\d{1,2}\b", "", cleaned)
    digits = re.sub(r"[^\d]", "", cleaned)
    if not digits:
        return None
    try:
        value = int(digits)
        return value if value >= 0 else None
    except ValueError:
        return None


def normalize_ifsc(raw: str | None) -> str | None:
    """Normalize an IFSC candidate and auto-correct 5th character O -> 0."""
    if not raw:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw).upper()
    if len(cleaned) != 11:
        return cleaned or None
    if cleaned[4] == "O":
        cleaned = cleaned[:4] + "0" + cleaned[5:]
    return cleaned


def is_valid_ifsc(code: str | None) -> bool:
    """Return True if IFSC matches Indian banking format AAAA0XXXXXX."""
    if not code:
        return False
    return bool(IFSC_PATTERN.match(code.strip().upper()))


def find_and_normalize_ifsc(text: str) -> str | None:
    """Search OCR text for an IFSC code and normalize the 5th character."""
    labeled = extract_labeled_value(text, [r"IFSC(?:\s*Code)?", r"RTGS/NEFT\s*IFSC"])
    if labeled:
        token = labeled.split()[0]
        norm = normalize_ifsc(token)
        if norm and len(norm) == 11:
            return norm
    m = IFSC_CANDIDATE_PATTERN.search(text)
    if m:
        return normalize_ifsc(m.group(1))
    return None


def mask_aadhaar_from_text(text: str) -> str | None:
    """Extract only the last 4 digits of Aadhaar and return XXXX-XXXX-1234."""
    masked_match = AADHAAR_MASKED_PATTERN.search(text)
    if masked_match:
        return f"XXXX-XXXX-{masked_match.group(1)}"
    full_match = AADHAAR_12_PATTERN.search(text)
    if full_match:
        return f"XXXX-XXXX-{full_match.group(3)}"
    return None
