"""Pydantic v2 request and response schemas for the EVIDENCE API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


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
    category: str
    course_type: Literal["professional", "non_professional"]
    current_academic_year: int = Field(ge=2000, le=2100)


class VerifyRequest(BaseModel):
    scheme_id: str
    applicant_profile: ApplicantProfile
    documents: dict[str, dict[str, Any]] = Field(default_factory=dict)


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
