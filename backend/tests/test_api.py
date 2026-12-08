"""Integration tests for FastAPI endpoints, privacy guards, and synthetic fixtures."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402

SYNTHETIC_DIR = Path(__file__).resolve().parent / "synthetic_docs"
client = TestClient(app)


def test_health_and_schemes_endpoints():
    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert isinstance(body["ocr_available"], bool)
    assert isinstance(body["ocr_languages"], list)

    schemes = client.get("/api/v1/schemes")
    assert schemes.status_code == 200
    scheme_ids = {s["scheme_id"] for s in schemes.json()["schemes"]}
    assert "mahadbt_ebc_rajarshi_shahu" in scheme_ids
    assert "mahadbt_obc_post_matric" in scheme_ids


def test_encrypted_pdf_rejected_with_422():
    pdf_path = SYNTHETIC_DIR / "encrypted_doc.pdf"
    assert pdf_path.is_file(), "Run backend/scripts/generate_synthetic_docs.py first"
    with pdf_path.open("rb") as fh:
        res = client.post(
            "/api/v1/extract",
            data={"doc_type": "income_certificate"},
            files={"file": ("encrypted_doc.pdf", fh, "application/pdf")},
        )
    assert res.status_code == 422
    assert res.json()["code"] == "PASSWORD_PROTECTED_PDF"


def test_oversized_file_rejected_with_413():
    oversized = b"%PDF-1.4\n" + (b"0" * (6 * 1024 * 1024 + 128))
    res = client.post(
        "/api/v1/extract",
        data={"doc_type": "income_certificate"},
        files={"file": ("big.pdf", oversized, "application/pdf")},
    )
    assert res.status_code == 413
    assert res.json()["code"] == "FILE_TOO_LARGE"


def test_corrupted_file_rejected_with_422():
    res = client.post(
        "/api/v1/extract",
        data={"doc_type": "aadhaar"},
        files={"file": ("bad.png", b"\x89PNG\r\n\x1a\ncorrupted-bytes", "image/png")},
    )
    assert res.status_code == 422
    assert res.json()["code"] == "CORRUPTED_FILE"


def test_extract_aadhaar_masks_digits_and_leaves_zero_temp_files(tmp_path, monkeypatch):
    aadhaar_path = SYNTHETIC_DIR / "valid_aadhaar.png"
    assert aadhaar_path.is_file(), "Run backend/scripts/generate_synthetic_docs.py first"

    isolated_tmp = tmp_path / "ram_check_tmp"
    isolated_tmp.mkdir()
    monkeypatch.setenv("TMPDIR", str(isolated_tmp))
    monkeypatch.setenv("TEMP", str(isolated_tmp))
    monkeypatch.setenv("TMP", str(isolated_tmp))
    tempfile.tempdir = str(isolated_tmp)

    with aadhaar_path.open("rb") as fh:
        res = client.post(
            "/api/v1/extract",
            data={"doc_type": "aadhaar"},
            files={"file": ("valid_aadhaar.png", fh, "image/png")},
        )

    assert res.status_code == 200
    payload = res.json()
    assert payload["doc_type"] == "aadhaar"
    # Verify zero temp files were written to disk
    assert list(isolated_tmp.iterdir()) == []
    # Verify unmasked Aadhaar digits never appear in JSON response
    serialized = str(payload)
    assert "9999" not in serialized
    assert "8888" not in serialized
    if payload["fields"].get("aadhaar_last4"):
        assert payload["fields"]["aadhaar_last4"].startswith("XXXX-XXXX-")


def test_verify_endpoint_end_to_end():
    res = client.post(
        "/api/v1/verify",
        json={
            "scheme_id": "mahadbt_obc_post_matric",
            "applicant_profile": {
                "category": "OBC",
                "course_type": "professional",
                "current_academic_year": 2026,
            },
            "documents": {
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
                },
            },
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["overall_risk"] == "HIGH_RISK"
    assert data["critical_count"] >= 3
    codes = {f["code"] for f in data["findings"]}
    assert "CERT_EXPIRED" in codes
    assert "MISSING_CONDITIONAL_DOCUMENT" in codes
    assert "NAME_CRITICAL_MISMATCH" in codes


def test_blurry_scan_flags_quality_warnings_and_manual_review():
    blurry_path = SYNTHETIC_DIR / "blurry_scan.png"
    assert blurry_path.is_file()
    with blurry_path.open("rb") as fh:
        res = client.post(
            "/api/v1/extract",
            data={"doc_type": "income_certificate"},
            files={"file": ("blurry_scan.png", fh, "image/png")},
        )
    assert res.status_code == 200
    body = res.json()
    assert "LOW_RESOLUTION" in body["quality_warnings"]
    assert "BLURRY_SCAN" in body["quality_warnings"]
    assert body["needs_manual_review"] is True


def test_invalid_doc_type_unknown_scheme_and_validation_privacy():
    bad_doc = client.post(
        "/api/v1/extract",
        data={"doc_type": "passport"},
        files={"file": ("x.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert bad_doc.status_code == 422
    assert bad_doc.json()["code"] == "UNSUPPORTED_DOC_TYPE"

    unknown_scheme = client.post(
        "/api/v1/verify",
        json={
            "scheme_id": "nonexistent_scheme",
            "applicant_profile": {
                "category": "OBC",
                "course_type": "professional",
                "current_academic_year": 2026,
            },
            "documents": {},
        },
    )
    assert unknown_scheme.status_code == 404
    assert unknown_scheme.json()["code"] == "SCHEME_NOT_FOUND"

    # Invalid academic year should return generic VALIDATION_ERROR without echoing input PII
    bad_verify = client.post(
        "/api/v1/verify",
        json={
            "scheme_id": "mahadbt_obc_post_matric",
            "applicant_profile": {
                "category": "OBC",
                "course_type": "professional",
                "current_academic_year": 1800,
            },
            "documents": {"aadhaar": {"full_name": "SECRET_SYNTHETIC_NAME"}},
        },
    )
    assert bad_verify.status_code == 422
    assert bad_verify.json() == {"code": "VALIDATION_ERROR"}
    assert "SECRET_SYNTHETIC_NAME" not in bad_verify.text
