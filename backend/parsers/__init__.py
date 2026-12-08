"""Document-specific OCR text parsers with automatic PII masking."""

from __future__ import annotations

from typing import Any

from parsers.aadhaar import parse_aadhaar
from parsers.bank_passbook import parse_bank_passbook
from parsers.base import AADHAAR_12_PATTERN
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


def scrub_aadhaar_digits(fields: dict[str, Any], doc_type: str = "") -> dict[str, Any]:
    """Defense-in-depth: mask any 12-digit Aadhaar pattern across extracted text fields."""
    for key, val in fields.items():
        if isinstance(val, str) and key not in {"account_last4", "certificate_number"}:
            if doc_type == "aadhaar" or " " in val or "-" in val:
                fields[key] = AADHAAR_12_PATTERN.sub(r"XXXX-XXXX-\3", val)
    return fields


def parse_document(doc_type: str, raw_text: str) -> dict[str, Any]:
    """Dispatch OCR raw text to the appropriate document parser."""
    normalized_type = doc_type.strip().lower()
    if normalized_type == "aadhaar":
        fields = parse_aadhaar(raw_text)
    elif normalized_type == "income_certificate":
        fields = parse_income_certificate(raw_text)
    elif normalized_type in {"marksheet_previous", "marksheet"}:
        fields = parse_marksheet(raw_text)
    elif normalized_type == "bank_passbook":
        fields = parse_bank_passbook(raw_text)
    else:
        fields = parse_generic_certificate(normalized_type, raw_text)
    return scrub_aadhaar_digits(fields, doc_type=normalized_type)
