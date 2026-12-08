"""Temporal validity checks (expiry, max age, Indian FY) and education gap detection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from parsers.base import parse_iso_date

EXPIRING_SOON_DAYS = 30


@dataclass(frozen=True)
class ValidityResult:
    status: str  # "PASSED" | "WARNING" | "CRITICAL"
    code: str | None
    meta: dict


def calculate_education_gap(
    current_academic_year: int,
    previous_exam_year: int | None,
) -> int:
    """Compute education gap years: max(0, (current_academic_year - previous_exam_year) - 1)."""
    if not previous_exam_year or previous_exam_year <= 0:
        return 0
    return max(0, (current_academic_year - previous_exam_year) - 1)


def get_indian_fy_end(issue_date: date) -> date:
    """Return March 31 of the Indian Financial Year in which issue_date falls."""
    fy_end_year = issue_date.year + 1 if issue_date.month >= 4 else issue_date.year
    return date(fy_end_year, 3, 31)


def check_document_validity(
    doc_type: str,
    valid_until_raw: str | None,
    issue_date_raw: str | None,
    max_age_days: int | None = None,
    check_expiry: bool = False,
    reference_date: date | None = None,
) -> ValidityResult:
    """Evaluate certificate expiry prioritizing valid_until over issue_date + max_age_days."""
    today = reference_date or date.today()
    valid_until = parse_iso_date(valid_until_raw)
    issue_date = parse_iso_date(issue_date_raw)

    if valid_until is not None:
        days_remaining = (valid_until - today).days
        if days_remaining < 0:
            return ValidityResult(
                status="CRITICAL",
                code="CERT_EXPIRED",
                meta={
                    "doc_type": doc_type,
                    "expiry_date": valid_until.isoformat(),
                },
            )
        if days_remaining <= EXPIRING_SOON_DAYS:
            return ValidityResult(
                status="WARNING",
                code="CERT_EXPIRING_SOON",
                meta={
                    "doc_type": doc_type,
                    "expiry_date": valid_until.isoformat(),
                    "days_remaining": days_remaining,
                },
            )
        return ValidityResult(status="PASSED", code=None, meta={})

    if max_age_days is not None and issue_date is not None:
        age_days = (today - issue_date).days
        if age_days > max_age_days:
            return ValidityResult(
                status="CRITICAL",
                code="CERT_TOO_OLD",
                meta={
                    "doc_type": doc_type,
                    "issue_date": issue_date.isoformat(),
                    "age_days": age_days,
                    "max_age_days": max_age_days,
                },
            )
        days_remaining = max_age_days - age_days
        if days_remaining <= EXPIRING_SOON_DAYS:
            expiry_approx = issue_date + timedelta(days=max_age_days)
            return ValidityResult(
                status="WARNING",
                code="CERT_EXPIRING_SOON",
                meta={
                    "doc_type": doc_type,
                    "expiry_date": expiry_approx.isoformat(),
                    "days_remaining": days_remaining,
                },
            )
        return ValidityResult(status="PASSED", code=None, meta={})

    if check_expiry or max_age_days is not None:
        return ValidityResult(
            status="WARNING",
            code="DATE_UNREADABLE",
            meta={"doc_type": doc_type},
        )

    return ValidityResult(status="PASSED", code=None, meta={})
