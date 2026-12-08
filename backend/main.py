"""FastAPI application for EVIDENCE — zero-retention MahaDBT document pre-check."""

import gc
import logging
import time

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from config import ALLOWED_ORIGINS, IS_PRODUCTION, MAX_UPLOAD_BYTES
from core.ingestion import IngestionError, decode_document_pages, read_upload_in_ram
from core.ocr_engine import (
    MANUAL_REVIEW_CONFIDENCE_THRESHOLD,
    get_available_ocr_languages,
    run_ocr_on_pages,
)
from core.preprocess import preprocess_page
from engine.evaluator import (
    SchemeNotFoundError,
    evaluate_application,
    load_all_schemes,
)
from parsers import SUPPORTED_DOC_TYPES, parse_document
from schemas import (
    ExtractResponse,
    HealthResponse,
    SchemeListResponse,
    VerifyRequest,
    VerifyResponse,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("evidence.api")

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="EVIDENCE — MahaDBT Document Pre-Check API",
    version="1.0.0",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(_request: Request, _exc: RateLimitExceeded):
    return JSONResponse(status_code=429, content={"code": "RATE_LIMITED"})

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def privacy_safe_request_logger(request: Request, call_next):
    """Log only method, path, status, and duration — never request bodies or PII."""
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "http_request method=%s path=%s status=%s duration_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(IngestionError)
async def ingestion_error_handler(_request: Request, exc: IngestionError):
    return JSONResponse(status_code=exc.status_code, content={"code": exc.code})


@app.exception_handler(SchemeNotFoundError)
async def scheme_not_found_handler(_request: Request, _exc: SchemeNotFoundError):
    return JSONResponse(status_code=404, content={"code": "SCHEME_NOT_FOUND"})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, _exc: RequestValidationError):
    """Return a generic validation code without echoing raw PII inputs."""
    return JSONResponse(status_code=422, content={"code": "VALIDATION_ERROR"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    """Log only exception type — never request bodies, raw OCR text, or PII."""
    logger.error("unhandled_error type=%s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"code": "INTERNAL_ERROR"})


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    ocr_available, languages = get_available_ocr_languages()
    return HealthResponse(
        status="ok",
        ocr_available=ocr_available,
        ocr_languages=languages,
    )


@app.get("/api/v1/schemes", response_model=SchemeListResponse)
async def list_schemes() -> SchemeListResponse:
    return SchemeListResponse(schemes=load_all_schemes())


@app.post("/api/v1/extract", response_model=ExtractResponse)
@limiter.limit("20/minute")
async def extract_document(
    request: Request,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
) -> ExtractResponse:
    start = time.perf_counter()
    normalized_type = doc_type.strip().lower()
    if normalized_type not in SUPPORTED_DOC_TYPES:
        raise IngestionError(422, "UNSUPPORTED_DOC_TYPE")

    raw_bytes = await read_upload_in_ram(file, max_bytes=MAX_UPLOAD_BYTES)
    pages = decode_document_pages(raw_bytes, content_type=file.content_type)
    del raw_bytes

    processed_pages = []
    quality_warnings: list[str] = []
    for page in pages:
        processed, page_warnings = preprocess_page(page)
        processed_pages.append(processed)
        for warning in page_warnings:
            if warning not in quality_warnings:
                quality_warnings.append(warning)
    del pages

    ocr_result = run_ocr_on_pages(processed_pages)
    del processed_pages
    gc.collect()

    fields = parse_document(normalized_type, ocr_result.text)
    needs_manual_review = (
        (not ocr_result.ocr_available)
        or (ocr_result.avg_confidence < MANUAL_REVIEW_CONFIDENCE_THRESHOLD)
        or (len(quality_warnings) > 0)
        or (not ocr_result.text.strip())
    )

    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "extract_complete status=200 doc_type=%s duration_ms=%s",
        normalized_type,
        duration_ms,
    )

    return ExtractResponse(
        doc_type=normalized_type,
        quality_warnings=quality_warnings,
        avg_confidence=ocr_result.avg_confidence,
        needs_manual_review=needs_manual_review,
        ocr_languages_used=ocr_result.languages_used,
        fields=fields,
    )


@app.post("/api/v1/verify", response_model=VerifyResponse)
@limiter.limit("30/minute")
async def verify_application(
    request: Request,
    payload: VerifyRequest,
) -> VerifyResponse:
    start = time.perf_counter()
    result = evaluate_application(payload)
    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "verify_complete status=200 scheme_id=%s risk=%s duration_ms=%s",
        result.scheme_id,
        result.overall_risk,
        duration_ms,
    )
    return result
