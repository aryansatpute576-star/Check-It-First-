"""Parser for previous academic marksheets (SSC/HSC/Semester)."""

from __future__ import annotations

import re
from typing import Any

from parsers.base import extract_labeled_value, normalize_ocr_text

YEAR_PATTERN = re.compile(r"\b(19\d{2}|20\d{2})\b")
PERCENTAGE_PATTERN = re.compile(r"(\d{2,3}(?:\.\d{1,2})?)\s*%")
STATUS_PATTERN = re.compile(r"\b(PASS(?:ED)?|FAIL(?:ED)?|ATKT|PROMOTED)\b", re.IGNORECASE)


def parse_marksheet(raw_text: str) -> dict[str, Any]:
    """Extract student_name, exam_year, percentage, and result_status."""
    text = normalize_ocr_text(raw_text)

    student_name = extract_labeled_value(
        text, [r"Student\s*Name", r"Candidate\s*Name", r"Name\s*of\s*Student", r"Name"]
    )

    exam_year: int | None = None
    year_raw = extract_labeled_value(
        text, [r"Exam\s*Year", r"Year\s*of\s*Passing", r"Passing\s*Year", r"Academic\s*Year"]
    )
    if year_raw:
        ym = YEAR_PATTERN.search(year_raw)
        if ym:
            exam_year = int(ym.group(1))
    if exam_year is None:
        years = [int(y) for y in YEAR_PATTERN.findall(text) if 1995 <= int(y) <= 2035]
        if years:
            exam_year = max(years)

    percentage: float | None = None
    pct_raw = extract_labeled_value(
        text, [r"Percentage", r"Aggregate\s*%", r"Marks\s*%", r"CGPA\s*/\s*%"]
    )
    if pct_raw:
        pm = re.search(r"(\d{1,3}(?:\.\d{1,2})?)", pct_raw)
        if pm:
            val = float(pm.group(1))
            if 0.0 <= val <= 100.0:
                percentage = val
    if percentage is None:
        pm2 = PERCENTAGE_PATTERN.search(text)
        if pm2:
            val = float(pm2.group(1))
            if 0.0 <= val <= 100.0:
                percentage = val

    result_raw = extract_labeled_value(text, [r"Result\s*Status", r"Result", r"Status"])
    result_status = ""
    if result_raw:
        sm = STATUS_PATTERN.search(result_raw)
        result_status = sm.group(1).upper() if sm else result_raw.upper()
    else:
        sm2 = STATUS_PATTERN.search(text)
        if sm2:
            result_status = sm2.group(1).upper()

    if result_status == "PASSED":
        result_status = "PASS"
    elif result_status == "FAILED":
        result_status = "FAIL"

    return {
        "student_name": student_name or "",
        "exam_year": exam_year if exam_year is not None else 0,
        "percentage": percentage if percentage is not None else 0.0,
        "result_status": result_status,
    }
