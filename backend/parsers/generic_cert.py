"""Parser for domicile, caste, caste validity, non-creamy layer, and gap certificates."""

from __future__ import annotations

import re
from typing import Any

from parsers.base import (
    extract_all_dates,
    extract_labeled_value,
    normalize_ocr_text,
    parse_date_to_iso,
)

CATEGORY_PATTERN = re.compile(r"\b(OBC|SEBC|EWS|OPEN|SC|ST|VJNT|SBC|NT)\b", re.IGNORECASE)


def parse_generic_certificate(doc_type: str, raw_text: str) -> dict[str, Any]:
    """Parse domicile, caste_certificate, caste_validity, non_creamy_layer, gap_certificate."""
    text = normalize_ocr_text(raw_text)

    holder_name = extract_labeled_value(
        text,
        [
            r"Holder\s*Name",
            r"Applicant\s*Name",
            r"Candidate\s*Name",
            r"Student\s*Name",
            r"Full\s*Name",
            r"Name",
        ],
    )

    issue_raw = extract_labeled_value(
        text, [r"Issue\s*Date", r"Date\s*of\s*Issue", r"Issued\s*On"]
    )
    valid_raw = extract_labeled_value(
        text, [r"Valid\s*Until", r"Valid\s*Upto", r"Validity\s*Date", r"Expiry\s*Date"]
    )
    issue_date = parse_date_to_iso(issue_raw)
    valid_until = parse_date_to_iso(valid_raw)

    if not issue_date or not valid_until:
        dates = extract_all_dates(text)
        if not issue_date and dates:
            issue_date = dates[0]
        if not valid_until and len(dates) > 1:
            valid_until = dates[1]

    state = extract_labeled_value(text, [r"Domicile\s*State", r"State"])
    if not state and re.search(r"\bMaharashtra\b", text, re.IGNORECASE):
        state = "Maharashtra"

    caste_category = extract_labeled_value(text, [r"Category", r"Caste\s*Category"])
    if not caste_category:
        cm = CATEGORY_PATTERN.search(text)
        if cm:
            caste_category = cm.group(1).upper()
    elif caste_category:
        caste_category = caste_category.upper()

    cert_number = extract_labeled_value(
        text, [r"Certificate\s*(?:No\.?|Number)", r"Validity\s*(?:No\.?|Number)", r"Reg\.?\s*No\.?"]
    )
    authority = extract_labeled_value(
        text, [r"Issuing\s*Authority", r"Issued\s*By", r"Authority"]
    )

    fields: dict[str, Any] = {
        "holder_name": holder_name or "",
        "issue_date": issue_date or "",
        "valid_until": valid_until or "",
        "certificate_number": cert_number or "",
        "issuing_authority": authority or "",
    }

    if doc_type == "domicile":
        fields["state"] = state or ""
    if doc_type in {"caste_certificate", "caste_validity", "non_creamy_layer"}:
        fields["caste_category"] = caste_category or ""
    if doc_type == "gap_certificate":
        gap_raw = extract_labeled_value(text, [r"Gap\s*Years", r"Education\s*Gap"])
        gap_years = 0
        if gap_raw:
            gm = re.search(r"(\d+)", gap_raw)
            if gm:
                gap_years = int(gm.group(1))
        fields["gap_years"] = gap_years

    return fields
