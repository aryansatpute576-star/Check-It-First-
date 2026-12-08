"""Strict RAM-only document ingestion with size, magic-byte, and encryption guards."""

from __future__ import annotations

import cv2
import fitz  # PyMuPDF
import numpy as np
from fastapi import UploadFile

from config import MAX_UPLOAD_BYTES

ALLOWED_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png"}


class IngestionError(Exception):
    """Base error with machine-readable HTTP status and error code."""

    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code


async def read_upload_in_ram(
    upload: UploadFile,
    max_bytes: int = MAX_UPLOAD_BYTES,
    chunk_size: int = 65536,
) -> bytes:
    """Read an UploadFile strictly into RAM while enforcing a hard size limit."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise IngestionError(413, "FILE_TOO_LARGE")
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise IngestionError(422, "CORRUPTED_FILE")
    return data


def _detect_magic_format(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image"
    return None


def _resize_if_large(img: np.ndarray, max_dim: int = 1600) -> np.ndarray:
    """Downscale oversized images using INTER_AREA to cap RAM and CPU usage."""
    height, width = img.shape[:2]
    largest = max(height, width)
    if largest <= max_dim:
        return img
    scale = max_dim / float(largest)
    new_width = max(1, int(round(width * scale)))
    new_height = max(1, int(round(height * scale)))
    return cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)


def decode_document_pages(
    data: bytes,
    content_type: str | None = None,
    max_pages: int = 1,
    dpi: int = 180,
) -> list[np.ndarray]:
    """Decode PDF or image bytes in RAM into BGR NumPy arrays."""
    magic_fmt = _detect_magic_format(data)
    if magic_fmt is None:
        if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
            raise IngestionError(422, "UNSUPPORTED_FILE_TYPE")
        raise IngestionError(422, "CORRUPTED_FILE")

    if magic_fmt == "pdf":
        return _decode_pdf_bytes(data, dpi=dpi)
    return [_decode_image_bytes(data)]


def _decode_pdf_bytes(data: bytes, dpi: int = 180) -> list[np.ndarray]:
    doc: fitz.Document | None = None
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise IngestionError(422, "CORRUPTED_FILE") from exc

    try:
        if doc.is_encrypted or doc.needs_pass:
            raise IngestionError(422, "PASSWORD_PROTECTED_PDF")
        if len(doc) == 0:
            raise IngestionError(422, "CORRUPTED_FILE")

        zoom = 180 / 72.0 if dpi == 180 else dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        page = doc[0]
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n
        )
        if pix.n == 3:
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        elif pix.n == 1:
            bgr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
        else:
            bgr = cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR)
        return [_resize_if_large(bgr)]
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError(422, "CORRUPTED_FILE") from exc
    finally:
        if doc is not None:
            doc.close()


def _decode_image_bytes(data: bytes) -> np.ndarray:
    buf = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None or img.size == 0:
        raise IngestionError(422, "CORRUPTED_FILE")
    return _resize_if_large(img)
