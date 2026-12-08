"""Unit tests for EVIDENCE parsers, temporal rules, name matching, and scheme evaluation."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import fitz
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from core import ocr_engine  # noqa: E402
from core.ingestion import _resize_if_large, decode_document_pages  # noqa: E402
from core.preprocess import preprocess_page  # noqa: E402
from engine.evaluator import evaluate_application, load_all_schemes  # noqa: E402
from engine.matcher import compare_names, normalize_name  # noqa: E402
from engine.temporal import (  # noqa: E402
    calculate_education_gap,
    check_document_validity,
    get_indian_fy_end,
)
from parsers import parse_document  # noqa: E402
from parsers.aadhaar import parse_aadhaar  # noqa: E402
from parsers.bank_passbook import parse_bank_passbook  # noqa: E402
from schemas import ApplicantProfile, VerifyRequest  # noqa: E402


def test_surname_first_name_match_passes():
    res = compare_names("Rahul Suresh Patil", "PATIL RAHUL SURESH")
    assert res.status == "PASSED"
    assert res.sort_score >= 92.0


def test_partial_middle_name_mismatch_warns():
    res = compare_names("Rahul Suresh Patil", "Rahul Patil")
    assert res.status == "WARNING"
    assert res.code == "NAME_PARTIAL_MISMATCH"


def test_parent_name_on_bank_passbook_is_critical():
    res_full_parent = compare_names("Rahul Suresh Patil", "Suresh Tukaram Patil")
    assert res_full_parent.status == "CRITICAL"
    assert res_full_parent.code == "NAME_CRITICAL_MISMATCH"

    res_short_parent = compare_names("Rahul Suresh Patil", "Suresh Patil")
    assert res_short_parent.status == "CRITICAL"
    assert res_short_parent.code == "NAME_CRITICAL_MISMATCH"


def test_aadhaar_masking_never_leaks_full_digits():
    raw = """
    Unique Identification Authority of India
    Name: Rahul Suresh Patil
    DOB: 14/08/2004
    Gender: Male
    Aadhaar No: 9999 8888 1234
    """
    parsed = parse_aadhaar(raw)
    assert parsed["aadhaar_last4"] == "XXXX-XXXX-1234"
    assert "9999" not in str(parsed)
    assert "8888" not in str(parsed)


def test_ifsc_auto_corrects_fifth_char_o_to_zero():
    raw = """
    Account Holder Name: Rahul Suresh Patil
    IFSC Code: SBINO001234
    Account Number: 102030405060
    """
    parsed = parse_bank_passbook(raw)
    assert parsed["ifsc_code"] == "SBIN0001234"
    assert parsed["account_last4"] == "5060"
    assert "10203040" not in str(parsed)


def test_temporal_expiry_and_expiring_soon():
    ref = date(2026, 12, 1)
    expired = check_document_validity(
        "income_certificate", "2026-03-31", "2025-05-01", max_age_days=365, reference_date=ref
    )
    assert expired.status == "CRITICAL"
    assert expired.code == "CERT_EXPIRED"

    soon = check_document_validity(
        "non_creamy_layer",
        (ref + timedelta(days=15)).isoformat(),
        "2024-04-01",
        check_expiry=True,
        reference_date=ref,
    )
    assert soon.status == "WARNING"
    assert soon.code == "CERT_EXPIRING_SOON"

    too_old = check_document_validity(
        "income_certificate", None, "2025-01-01", max_age_days=365, reference_date=ref
    )
    assert too_old.status == "CRITICAL"
    assert too_old.code == "CERT_TOO_OLD"


def test_education_gap_calculator():
    assert calculate_education_gap(2026, 2025) == 0
    assert calculate_education_gap(2026, 2024) == 1
    assert calculate_education_gap(2026, 2022) == 3


def test_obc_professional_missing_caste_validity_and_expired_income():
    req = VerifyRequest(
        scheme_id="mahadbt_obc_post_matric",
        applicant_profile=ApplicantProfile(
            category="OBC",
            course_type="professional",
            current_academic_year=2026,
        ),
        documents={
            "aadhaar": {"full_name": "Rahul Suresh Patil", "aadhaar_last4": "XXXX-XXXX-1234"},
            "income_certificate": {
                "applicant_or_parent_name": "Rahul Suresh Patil",
                "annual_income_inr": 120000,
                "issue_date": "2025-05-10",
                "valid_until": "2026-03-31",
            },
            "domicile": {"holder_name": "Rahul Suresh Patil", "state": "Maharashtra"},
            "caste_certificate": {"holder_name": "Rahul Suresh Patil", "caste_category": "OBC"},
            "non_creamy_layer": {"holder_name": "Rahul Suresh Patil", "valid_until": "2028-03-31"},
            "marksheet_previous": {
                "student_name": "PATIL RAHUL SURESH",
                "exam_year": 2025,
                "percentage": 84.5,
                "result_status": "PASS",
            },
            "bank_passbook": {
                "account_holder_name": "Suresh Tukaram Patil",
                "ifsc_code": "SBIN0001234",
                "account_last4": "5060",
            },
        },
    )
    res = evaluate_application(req, reference_date=date(2026, 12, 1))
    codes = {f.code for f in res.findings}
    assert res.overall_risk == "HIGH_RISK"
    assert "CERT_EXPIRED" in codes
    assert "MISSING_CONDITIONAL_DOCUMENT" in codes
    assert "NAME_CRITICAL_MISMATCH" in codes


def test_education_gap_triggers_mandatory_gap_certificate():
    req = VerifyRequest(
        scheme_id="mahadbt_ebc_rajarshi_shahu",
        applicant_profile=ApplicantProfile(
            category="OPEN",
            course_type="professional",
            current_academic_year=2026,
        ),
        documents={
            "aadhaar": {"full_name": "Sneha Vikas Kulkarni", "aadhaar_last4": "XXXX-XXXX-4321"},
            "income_certificate": {
                "applicant_or_parent_name": "Sneha Vikas Kulkarni",
                "annual_income_inr": 450000,
                "issue_date": "2026-06-15",
                "valid_until": "2027-03-31",
            },
            "domicile": {"holder_name": "Sneha Vikas Kulkarni", "state": "Maharashtra"},
            "marksheet_previous": {
                "student_name": "KULKARNI SNEHA VIKAS",
                "exam_year": 2024,
                "percentage": 88.0,
                "result_status": "PASS",
            },
            "bank_passbook": {
                "account_holder_name": "Sneha Vikas Kulkarni",
                "ifsc_code": "HDFC0001234",
                "account_last4": "9876",
            },
        },
    )
    res = evaluate_application(req, reference_date=date(2026, 12, 1))
    gap_findings = [f for f in res.findings if f.code == "MISSING_CONDITIONAL_DOCUMENT"]
    assert len(gap_findings) == 1
    assert gap_findings[0].meta["doc_type"] == "gap_certificate"
    assert gap_findings[0].severity == "CRITICAL"


def test_income_cap_exceeded_is_critical():
    req = VerifyRequest(
        scheme_id="mahadbt_obc_post_matric",
        applicant_profile=ApplicantProfile(
            category="OBC",
            course_type="non_professional",
            current_academic_year=2026,
        ),
        documents={
            "aadhaar": {"full_name": "Aarav Rajesh Shinde"},
            "income_certificate": {
                "applicant_or_parent_name": "Aarav Rajesh Shinde",
                "annual_income_inr": 250000,
                "issue_date": "2026-06-01",
                "valid_until": "2027-03-31",
            },
            "domicile": {"holder_name": "Aarav Rajesh Shinde", "state": "Maharashtra"},
            "caste_certificate": {"holder_name": "Aarav Rajesh Shinde", "caste_category": "OBC"},
            "non_creamy_layer": {"holder_name": "Aarav Rajesh Shinde", "valid_until": "2028-03-31"},
            "marksheet_previous": {
                "student_name": "Aarav Rajesh Shinde",
                "exam_year": 2025,
                "percentage": 78.0,
                "result_status": "PASS",
            },
            "bank_passbook": {
                "account_holder_name": "Aarav Rajesh Shinde",
                "ifsc_code": "SBIN0001234",
            },
        },
    )
    res = evaluate_application(req, reference_date=date(2026, 12, 1))
    assert any(f.code == "INCOME_EXCEEDS_LIMIT" and f.severity == "CRITICAL" for f in res.findings)


def test_clean_ebc_application_passes_low_risk():
    req = VerifyRequest(
        scheme_id="mahadbt_ebc_rajarshi_shahu",
        applicant_profile=ApplicantProfile(
            category="EWS",
            course_type="professional",
            current_academic_year=2026,
        ),
        documents={
            "aadhaar": {"full_name": "Ananya Pradeep Deshmukh", "aadhaar_last4": "XXXX-XXXX-7788"},
            "income_certificate": {
                "applicant_or_parent_name": "Ananya Pradeep Deshmukh",
                "annual_income_inr": 380000,
                "issue_date": "2026-07-01",
                "valid_until": "2027-03-31",
            },
            "domicile": {"holder_name": "Ananya Pradeep Deshmukh", "state": "Maharashtra"},
            "marksheet_previous": {
                "student_name": "DESHMUKH ANANYA PRADEEP",
                "exam_year": 2025,
                "percentage": 91.2,
                "result_status": "PASS",
            },
            "bank_passbook": {
                "account_holder_name": "Ananya Pradeep Deshmukh",
                "ifsc_code": "MAHB0000123",
                "account_last4": "4455",
            },
        },
    )
    res = evaluate_application(req, reference_date=date(2026, 12, 1))
    assert res.overall_risk == "LOW_RISK"
    assert res.critical_count == 0
    assert res.warning_count == 0
    assert "name_match_marksheet_previous" in res.passed_checks


def test_remaining_parsers_extract_expected_fields():
    income = parse_document(
        "income_certificate",
        "Applicant Name: Rahul Suresh Patil\nAnnual Income: Rs. 1,10,000/-\nIssue Date: 15/06/2026\nValid Until: 31/03/2027\nIssuing Authority: Tehsildar Maval",
    )
    assert income["applicant_or_parent_name"] == "Rahul Suresh Patil"
    assert income["annual_income_inr"] == 110000
    assert income["issue_date"] == "2026-06-15"
    assert income["valid_until"] == "2027-03-31"

    marksheet = parse_document(
        "marksheet_previous",
        "Student Name: PATIL RAHUL SURESH\nExam Year: 2025\nPercentage: 84.50%\nResult Status: PASSED",
    )
    assert marksheet["student_name"] == "PATIL RAHUL SURESH"
    assert marksheet["exam_year"] == 2025
    assert marksheet["percentage"] == 84.5
    assert marksheet["result_status"] == "PASS"

    domicile = parse_document(
        "domicile",
        "Holder Name: Rahul Suresh Patil\nState: Maharashtra\nIssue Date: 12/07/2023\nCertificate No: SYN-DOM-01",
    )
    assert domicile["state"] == "Maharashtra"
    assert domicile["certificate_number"] == "SYN-DOM-01"

    gap = parse_document(
        "gap_certificate",
        "Holder Name: Sneha Kulkarni\nGap Years: 1\nIssue Date: 05/07/2026",
    )
    assert gap["gap_years"] == 1


def test_resize_if_large_and_single_page_pdf_render():
    oversized = np.zeros((2400, 3200, 3), dtype=np.uint8)
    resized = _resize_if_large(oversized, max_dim=1600)
    assert max(resized.shape[:2]) == 1600
    assert resized.shape[:2] == (1200, 1600)

    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i + 1}")
    pdf_bytes = doc.tobytes()
    doc.close()

    pages = decode_document_pages(pdf_bytes, content_type="application/pdf")
    assert len(pages) == 1
    processed, warnings = preprocess_page(pages[0])
    assert processed.ndim == 2
    assert isinstance(warnings, list)


def test_single_pass_image_to_data_line_reconstruction(monkeypatch):
    monkeypatch.setattr(ocr_engine, "get_available_ocr_languages", lambda: (True, ["eng"]))

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("image_to_string must not be called")

    monkeypatch.setattr(ocr_engine.pytesseract, "image_to_string", fail_if_called)
    monkeypatch.setattr(
        ocr_engine.pytesseract,
        "image_to_data",
        lambda *_args, **_kwargs: {
            "block_num": [1, 1, 1, 1, 1, 1, 1, 1],
            "par_num": [1, 1, 1, 1, 1, 1, 1, 1],
            "line_num": [1, 1, 1, 2, 2, 2, 3, 3],
            "text": ["Student", "Name:", "PATIL RAHUL SURESH", "Exam", "Year:", "2025", "Result:", "PASS"],
            "conf": [92, 95, 90, 91, 94, 96, 89, 93],
        },
    )

    dummy_page = np.zeros((100, 100), dtype=np.uint8)
    res = ocr_engine.run_ocr_on_pages([dummy_page])
    assert res.ocr_available is True
    assert res.avg_confidence == 92.5
    parsed = parse_document("marksheet_previous", res.text)
    assert parsed["student_name"] == "PATIL RAHUL SURESH"
    assert parsed["exam_year"] == 2025
    assert parsed["result_status"] == "PASS"


def test_honorifics_date_unreadable_fy_end_and_cache_isolation():
    assert normalize_name("Shri. Rahul S. Patil") == "rahul s patil"
    assert compare_names("Kum. Ananya Pradeep Deshmukh", "DESHMUKH ANANYA PRADEEP").status == "PASSED"

    assert get_indian_fy_end(date(2026, 5, 1)) == date(2027, 3, 31)
    assert get_indian_fy_end(date(2026, 2, 15)) == date(2026, 3, 31)

    unreadable = check_document_validity("income_certificate", "invalid-date", "", check_expiry=True)
    assert unreadable.status == "WARNING"
    assert unreadable.code == "DATE_UNREADABLE"

    # Mutating returned scheme dict must not poison cached scheme definitions
    first = load_all_schemes()
    first[0]["eligibility"]["max_annual_income_inr"] = 1
    second = load_all_schemes()
    assert second[0]["eligibility"]["max_annual_income_inr"] != 1
