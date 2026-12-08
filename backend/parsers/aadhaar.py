"""Parser for Indian Aadhaar cards with immediate 12-digit masking."""

from __future__ import annotations

import re
from typing import Any

from parsers.base import (
    extract_all_dates,
    extract_labeled_value,
    mask_aadhaar_from_text,
    normalize_ocr_text,
    parse_date_to_iso,
)

GENDER_PATTERN = re.compile(r"\b(FEMALE|MALE|TRANSGENDER)\b", re.IGNORECASE)


def parse_aadhaar(raw_text: str) -> dict[str, Any]:
    """Extract full_name, dob, gender, and masked aadhaar_last4."""
    text = normalize_ocr_text(raw_text)
    full_name = extract_labeled_value(
        text, [r"Name", r"Full\s*Name", r"Applicant\s*Name", r"नाव"]
    )
    if not full_name:
        lines = text.splitlines()
        for idx, line in enumerate(lines):
            if re.search(r"\b(DOB|Date\s*of\s*Birth|Year\s*of\s*Birth)\b", line, re.I):
                if idx > 0 and not re.search(r"(Government|India|UIDAI|Aadhaar)", lines[idx - 1], re.I):
                    candidate = re.sub(r"[^A-Za-z\s.]", "", lines[idx - 1]).strip()
                    if len(candidate) >= 3:
                        full_name = candidate
                        break

    dob_raw = extract_labeled_value(text, [r"DOB", r"Date\s*of\s*Birth", r"जन्म\s*दिनांक"])
    dob = parse_date_to_iso(dob_raw)
    if not dob:
        dates = extract_all_dates(text)
        if dates:
            dob = dates[0]

    gender_match = GENDER_PATTERN.search(text)
    gender = gender_match.group(1).title() if gender_match else None

    aadhaar_masked = mask_aadhaar_from_text(text)

    return {
        "full_name": full_name or "",
        "dob": dob or "",
        "gender": gender or "",
        "aadhaar_last4": aadhaar_masked or "",
    }
