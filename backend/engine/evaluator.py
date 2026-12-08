"""Declarative JSON scheme loader and verification rule evaluator."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from config import SCHEMES_DIR
from engine.matcher import compare_names
from engine.temporal import calculate_education_gap, check_document_validity
from parsers.base import is_valid_ifsc, normalize_ifsc, parse_inr_amount
from schemas import FindingItem, VerifyRequest, VerifyResponse

DOC_NAME_FIELD_MAP = {
    "aadhaar": "full_name",
    "marksheet_previous": "student_name",
    "bank_passbook": "account_holder_name",
    "income_certificate": "applicant_or_parent_name",
    "domicile": "holder_name",
    "caste_certificate": "holder_name",
    "caste_validity": "holder_name",
    "non_creamy_layer": "holder_name",
    "gap_certificate": "holder_name",
}


class SchemeNotFoundError(Exception):
    """Raised when the requested scheme_id does not exist."""


def load_all_schemes(schemes_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all declarative scheme JSON definitions from disk."""
    target_dir = schemes_dir or SCHEMES_DIR
    if not target_dir.exists():
        return []
    schemes: list[dict[str, Any]] = []
    for path in sorted(target_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as fh:
            schemes.append(json.load(fh))
    return schemes


def get_scheme_by_id(scheme_id: str, schemes_dir: Path | None = None) -> dict[str, Any]:
    """Retrieve a single scheme definition by scheme_id."""
    for scheme in load_all_schemes(schemes_dir):
        if scheme.get("scheme_id") == scheme_id:
            return scheme
    raise SchemeNotFoundError(scheme_id)


def _is_doc_provided(documents: dict[str, dict[str, Any]], doc_type: str) -> bool:
    doc = documents.get(doc_type)
    if not isinstance(doc, dict) or not doc:
        return False
    if doc.get("_missing") is True:
        return False
    # At least one non-empty value other than internal flags
    return any(
        v not in (None, "", 0, 0.0, False)
        for k, v in doc.items()
        if not str(k).startswith("_")
    )


def _evaluate_required_if(
    condition: dict[str, Any],
    course_type: str,
    education_gap_years: int,
) -> tuple[bool, str | None]:
    if "course_type" in condition:
        if course_type == condition["course_type"]:
            return True, "professional_course"
    if "education_gap_years_gt" in condition:
        threshold = int(condition["education_gap_years_gt"])
        if education_gap_years > threshold:
            return True, "education_gap"
    return False, None


def evaluate_application(
    payload: VerifyRequest,
    schemes_dir: Path | None = None,
    reference_date: date | None = None,
) -> VerifyResponse:
    """Run all declarative eligibility, document, temporal, and cross-check rules."""
    scheme = get_scheme_by_id(payload.scheme_id, schemes_dir=schemes_dir)
    profile = payload.applicant_profile
    documents = payload.documents
    findings: list[FindingItem] = []
    passed_checks: list[str] = []

    marksheet = documents.get("marksheet_previous") or {}
    prev_year_raw = marksheet.get("exam_year")
    prev_exam_year: int | None = None
    if prev_year_raw not in (None, ""):
        try:
            prev_exam_year = int(prev_year_raw)
        except (TypeError, ValueError):
            prev_exam_year = None

    education_gap_years = calculate_education_gap(
        profile.current_academic_year, prev_exam_year
    )
    if prev_exam_year is not None:
        if education_gap_years > 0:
            findings.append(
                FindingItem(
                    check="education_gap",
                    severity="INFO",
                    code="EDUCATION_GAP_DETECTED",
                    meta={
                        "gap_years": education_gap_years,
                        "previous_exam_year": prev_exam_year,
                        "current_academic_year": profile.current_academic_year,
                    },
                )
            )
        else:
            passed_checks.append("education_gap_none")

    # 1. Missing & conditional document detection + temporal validity checks
    for doc_rule in scheme.get("required_documents", []):
        doc_type = doc_rule["doc_type"]
        base_required = bool(doc_rule.get("required", False))
        cond_required = False
        cond_reason: str | None = None
        if doc_rule.get("required_if"):
            cond_required, cond_reason = _evaluate_required_if(
                doc_rule["required_if"], profile.course_type, education_gap_years
            )

        is_required = base_required or cond_required
        is_present = _is_doc_provided(documents, doc_type)

        if is_required and not is_present:
            code = (
                "MISSING_CONDITIONAL_DOCUMENT"
                if cond_required and not base_required
                else "MISSING_REQUIRED_DOCUMENT"
            )
            findings.append(
                FindingItem(
                    check=f"presence_{doc_type}",
                    severity="CRITICAL",
                    code=code,
                    meta={
                        "doc_type": doc_type,
                        "reason": cond_reason or "mandatory",
                        "gap_years": education_gap_years,
                        "course_type": profile.course_type,
                    },
                )
            )
            continue

        if is_present and (doc_rule.get("check_expiry") or doc_rule.get("max_age_days")):
            doc_fields = documents[doc_type]
            validity = check_document_validity(
                doc_type=doc_type,
                valid_until_raw=doc_fields.get("valid_until"),
                issue_date_raw=doc_fields.get("issue_date"),
                max_age_days=doc_rule.get("max_age_days"),
                check_expiry=bool(doc_rule.get("check_expiry", False)),
                reference_date=reference_date,
            )
            if validity.status == "PASSED":
                passed_checks.append(f"validity_{doc_type}")
            else:
                findings.append(
                    FindingItem(
                        check=f"validity_{doc_type}",
                        severity=validity.status,
                        code=validity.code or "DATE_UNREADABLE",
                        meta=validity.meta,
                    )
                )

    eligibility = scheme.get("eligibility", {})
    cross_checks = scheme.get("cross_checks", {})

    # 2. Category eligibility check
    if cross_checks.get("check_category", True):
        allowed_cats = [c.upper() for c in eligibility.get("allowed_categories", [])]
        user_cat = profile.category.strip().upper()
        if allowed_cats and user_cat not in allowed_cats:
            findings.append(
                FindingItem(
                    check="category_eligibility",
                    severity="CRITICAL",
                    code="CATEGORY_NOT_ELIGIBLE",
                    meta={
                        "category": user_cat,
                        "allowed_categories": ", ".join(allowed_cats),
                    },
                )
            )
        else:
            caste_doc = documents.get("caste_certificate") or {}
            doc_cat = str(caste_doc.get("caste_category") or "").strip().upper()
            if doc_cat and allowed_cats and doc_cat not in allowed_cats:
                findings.append(
                    FindingItem(
                        check="category_eligibility",
                        severity="CRITICAL",
                        code="CATEGORY_NOT_ELIGIBLE",
                        meta={
                            "category": doc_cat,
                            "allowed_categories": ", ".join(allowed_cats),
                        },
                    )
                )
            else:
                passed_checks.append("category_eligibility")

    # 3. Income cap check
    if cross_checks.get("check_income_cap", True) and _is_doc_provided(
        documents, "income_certificate"
    ):
        income_doc = documents["income_certificate"]
        raw_income = income_doc.get("annual_income_inr")
        income_val = (
            raw_income
            if isinstance(raw_income, int)
            else parse_inr_amount(str(raw_income) if raw_income is not None else "")
        )
        max_income = int(eligibility.get("max_annual_income_inr", 0))
        if income_val is None or income_val <= 0:
            findings.append(
                FindingItem(
                    check="income_limit",
                    severity="WARNING",
                    code="INCOME_UNREADABLE",
                    meta={"max_annual_income_inr": max_income},
                )
            )
        elif max_income > 0 and income_val > max_income:
            findings.append(
                FindingItem(
                    check="income_limit",
                    severity="CRITICAL",
                    code="INCOME_EXCEEDS_LIMIT",
                    meta={
                        "annual_income_inr": income_val,
                        "max_annual_income_inr": max_income,
                    },
                )
            )
        else:
            passed_checks.append("income_limit")

    # 4. Domicile state check
    if cross_checks.get("check_domicile_state", True) and _is_doc_provided(
        documents, "domicile"
    ):
        dom_doc = documents["domicile"]
        required_state = str(eligibility.get("domicile_state", "Maharashtra"))
        found_state = str(dom_doc.get("state") or "").strip()
        if not found_state:
            findings.append(
                FindingItem(
                    check="domicile_state",
                    severity="WARNING",
                    code="DOMICILE_STATE_UNREADABLE",
                    meta={"required_state": required_state},
                )
            )
        elif found_state.lower() != required_state.lower():
            findings.append(
                FindingItem(
                    check="domicile_state",
                    severity="CRITICAL",
                    code="DOMICILE_STATE_MISMATCH",
                    meta={
                        "found_state": found_state,
                        "required_state": required_state,
                    },
                )
            )
        else:
            passed_checks.append("domicile_state")

    # 5. IFSC validation
    if cross_checks.get("validate_ifsc", True) and _is_doc_provided(
        documents, "bank_passbook"
    ):
        bank_doc = documents["bank_passbook"]
        raw_ifsc = str(bank_doc.get("ifsc_code") or "")
        norm_ifsc = normalize_ifsc(raw_ifsc)
        if not is_valid_ifsc(norm_ifsc):
            findings.append(
                FindingItem(
                    check="ifsc_format",
                    severity="CRITICAL",
                    code="INVALID_IFSC_FORMAT",
                    meta={"ifsc_code": raw_ifsc or "MISSING"},
                )
            )
        else:
            passed_checks.append("ifsc_format")

    # 6. Marksheet result status check
    if _is_doc_provided(documents, "marksheet_previous"):
        status = str(marksheet.get("result_status") or "").strip().upper()
        if status in {"FAIL", "FAILED"}:
            findings.append(
                FindingItem(
                    check="marksheet_result",
                    severity="CRITICAL",
                    code="MARKSHEET_FAILED",
                    meta={"result_status": status},
                )
            )
        elif status in {"PASS", "PASSED", "PROMOTED"}:
            passed_checks.append("marksheet_result")

    # 7. Cross-document name matching
    anchor_doc_type = cross_checks.get("name_match_anchor", "aadhaar")
    anchor_field = DOC_NAME_FIELD_MAP.get(anchor_doc_type, "full_name")
    anchor_name = str((documents.get(anchor_doc_type) or {}).get(anchor_field) or "").strip()
    if not anchor_name:
        anchor_name = str(marksheet.get("student_name") or "").strip()
        anchor_doc_type = "marksheet_previous"

    if anchor_name:
        for target_type in cross_checks.get("name_match_targets", []):
            if target_type == anchor_doc_type or not _is_doc_provided(documents, target_type):
                continue
            target_field = DOC_NAME_FIELD_MAP.get(target_type, "holder_name")
            target_name = str((documents.get(target_type) or {}).get(target_field) or "").strip()
            match = compare_names(anchor_name, target_name)

            if match.status == "PASSED":
                passed_checks.append(f"name_match_{target_type}")
            elif target_type == "income_certificate" and match.status == "CRITICAL":
                # Income certificate in Maharashtra may be issued in a parent's name
                findings.append(
                    FindingItem(
                        check=f"name_match_{target_type}",
                        severity="WARNING",
                        code="INCOME_HOLDER_NAME_DIFFERS",
                        meta={
                            "doc_type": target_type,
                            "anchor_doc": anchor_doc_type,
                            "score": match.set_score,
                        },
                    )
                )
            else:
                findings.append(
                    FindingItem(
                        check=f"name_match_{target_type}",
                        severity=match.status,
                        code=match.code or "NAME_PARTIAL_MISMATCH",
                        meta={
                            "doc_type": target_type,
                            "anchor_doc": anchor_doc_type,
                            "score": match.sort_score if match.status == "PASSED" else match.set_score,
                        },
                    )
                )

    critical_count = sum(1 for item in findings if item.severity == "CRITICAL")
    warning_count = sum(1 for item in findings if item.severity == "WARNING")
    if critical_count > 0:
        overall_risk = "HIGH_RISK"
    elif warning_count > 0:
        overall_risk = "MEDIUM_RISK"
    else:
        overall_risk = "LOW_RISK"

    return VerifyResponse(
        scheme_id=scheme["scheme_id"],
        scheme_name=scheme["scheme_name"],
        source_url=scheme["source_url"],
        scheme_last_verified=scheme["last_verified"],
        overall_risk=overall_risk,
        critical_count=critical_count,
        warning_count=warning_count,
        passed_checks=passed_checks,
        findings=findings,
    )
