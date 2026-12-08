"""Parser for Maharashtra Tehsildar / Aaple Sarkar Income Certificates."""

from __future__ import annotations

import re
from typing import Any

from parsers.base import (
    extract_all_dates,
    extract_labeled_value,
    normalize_ocr_text,
    parse_date_to_iso,
    parse_inr_amount,
)

INCOME_INLINE_PATTERN = re.compile(
    r"(?:Annual\s*Income|Total\s*Annual\s*Income|Income(?:\s*in\s*Rs)?|वार्षिक\s*उत्पन्न)\s*[:\-–=]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


def parse_income_certificate(raw_text: str) -> dict[str, Any]:
    """Extract applicant_or_parent_name, annual_income_inr, issue_date, valid_until, issuing_authority."""
    text = normalize_ocr_text(raw_text)

    name = extract_labeled_value(
        text,
        [
            r"Applicant\s*(?:/|\s*or\s*)?\s*Parent\s*Name",
            r"Applicant\s*Name",
            r"Parent\s*Name",
            r"Name\s*of\s*Applicant",
            r"Holder\s*Name",
            r"Name",
        ],
    )

    annual_income: int | None = None
    income_labeled = extract_labeled_value(
        text,
        [r"Annual\s*Income(?:\s*\(INR\))?", r"Total\s*Annual\s*Income", r"Family\s*Income"],
    )
    if income_labeled:
        annual_income = parse_inr_amount(income_labeled)
    if annual_income is None:
        m = INCOME_INLINE_PATTERN.search(text)
        if m:
            annual_income = parse_inr_amount(m.group(1))

    issue_raw = extract_labeled_value(
        text, [r"Issue\s*Date", r"Date\s*of\s*Issue", r"Issued\s*On", r"दिनांक"]
    )
    valid_raw = extract_labeled_value(
        text, [r"Valid\s*Until", r"Valid\s*Upto", r"Validity\s*Date", r"Expiry\s*Date"]
    )
    issue_date = parse_date_to_iso(issue_raw)
    valid_until = parse_date_to_iso(valid_raw)

    if not issue_date or not valid_until:
        all_dates = extract_all_dates(text)
        if not issue_date and all_dates:
            issue_date = all_dates[0]
        if not valid_until and len(all_dates) > 1:
            valid_until = all_dates[1]

    authority = extract_labeled_value(
        text, [r"Issuing\s*Authority", r"Issued\s*By", r"Authority", r"Office"]
    )
    if not authority:
        auth_match = re.search(
            r"\b(Tehsildar|Tahsildar|Naib\s*Tehsildar|Sub\s*Divisional\s*Officer|Executive\s*Magistrate)\b[^\n]*",
            text,
            re.IGNORECASE,
        )
        if auth_match:
            authority = auth_match.group(0).strip()

    return {
        "applicant_or_parent_name": name or "",
        "annual_income_inr": annual_income if annual_income is not None else 0,
        "issue_date": issue_date or "",
        "valid_until": valid_until or "",
        "issuing_authority": authority or "",
    }
