"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent

ENV: str = os.getenv("ENV", "development").strip().lower()
IS_PRODUCTION: bool = ENV == "production"

_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",")
    if origin.strip()
]

_default_schemes_dir = str(REPO_ROOT / "schemes" / "mahadbt")
SCHEMES_DIR: Path = Path(os.getenv("SCHEMES_DIR", _default_schemes_dir)).resolve()

MAX_UPLOAD_BYTES: int = int(os.getenv("MAX_UPLOAD_BYTES", str(6 * 1024 * 1024)))
MAX_PDF_PAGES: int = int(os.getenv("MAX_PDF_PAGES", "1"))
PDF_RENDER_DPI: int = int(os.getenv("PDF_RENDER_DPI", "180"))
