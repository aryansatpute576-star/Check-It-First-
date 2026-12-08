"""Pydantic v2 request and response schemas for the EVIDENCE API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class HealthResponse(BaseModel):
    status: str
    ocr_available: bool
    ocr_languages: list[str]


class ExtractResponse(BaseModel):
    doc_type: str
    quality_warnings: list[str] = Field(default_factory=list)
    avg_confidence: float
    needs_manual_review: bool
    ocr_languages_used: list[str] = Field(default_factory=list)
    fields: dict[str, Any] = Field(default_factory=dict)


class ApplicantProfile(BaseModel):
    category: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_ -]+$")
    course_type: Literal["professional", "non_professional"]
    current_academic_year: int = Field(ge=2000, le=2100)


class VerifyRequest(BaseModel):
    scheme_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9_]+$")
    applicant_profile: ApplicantProfile
    documents: dict[str, dict[str, Any]] = Field(default_factory=dict)

    @field_validator("documents")
    @classmethod
    def validate_documents_bounds(
        cls, value: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, Any]]:
        if len(value) > 20:
            raise ValueError("Too many document entries")
        for doc_key, fields in value.items():
            if len(doc_key) > 64 or len(fields) > 30:
                raise ValueError("Document payload exceeds field limits")
            for field_key, field_val in fields.items():
                if len(str(field_key)) > 64:
                    raise ValueError("Document field key too long")
                if isinstance(field_val, str) and len(field_val) > 512:
                    raise ValueError("Document field value too long")
        return value


class FindingItem(BaseModel):
    check: str
    severity: Literal["CRITICAL", "WARNING", "INFO"]
    code: str
    meta: dict[str, Any] = Field(default_factory=dict)


class VerifyResponse(BaseModel):
    scheme_id: str
    scheme_name: str
    source_url: str
    scheme_last_verified: str
    overall_risk: Literal["HIGH_RISK", "MEDIUM_RISK", "LOW_RISK"]
    critical_count: int
    warning_count: int
    passed_checks: list[str] = Field(default_factory=list)
    findings: list[FindingItem] = Field(default_factory=list)


class SchemeListResponse(BaseModel):
    schemes: list[dict[str, Any]] = Field(default_factory=list)
