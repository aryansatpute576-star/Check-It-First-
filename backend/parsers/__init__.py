"""Document-specific OCR text parsers with automatic PII masking."""

from __future__ import annotations

from typing import Any

from parsers.aadhaar import parse_aadhaar
from parsers.bank_passbook import parse_bank_passbook
from parsers.generic_cert import parse_generic_certificate
from parsers.income_cert import parse_income_certificate
from parsers.marksheet import parse_marksheet

SUPPORTED_DOC_TYPES = {
    "aadhaar",
    "income_certificate",
    "marksheet_previous",
    "bank_passbook",
    "domicile",
    "caste_certificate",
    "caste_validity",
    "non_creamy_layer",
    "gap_certificate",
}


def parse_document(doc_type: str, raw_text: str) -> dict[str, Any]:
    """Dispatch OCR raw text to the appropriate document parser."""
    normalized_type = doc_type.strip().lower()
    if normalized_type == "aadhaar":
        return parse_aadhaar(raw_text)
    if normalized_type == "income_certificate":
        return parse_income_certificate(raw_text)
    if normalized_type in {"marksheet_previous", "marksheet"}:
        return parse_marksheet(raw_text)
    if normalized_type == "bank_passbook":
        return parse_bank_passbook(raw_text)
    return parse_generic_certificate(normalized_type, raw_text)
