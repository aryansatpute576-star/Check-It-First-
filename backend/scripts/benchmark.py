"""Run OCR extraction benchmark over generated synthetic documents."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from core.ingestion import decode_document_pages  # noqa: E402
from core.ocr_engine import run_ocr_on_pages  # noqa: E402
from core.preprocess import preprocess_page  # noqa: E402
from parsers import parse_document  # noqa: E402

FIXTURES: list[tuple[str, str]] = [
    ("valid_aadhaar.png", "aadhaar"),
    ("valid_income_cert.png", "income_certificate"),
    ("expired_income_cert.png", "income_certificate"),
    ("surname_first_marksheet.png", "marksheet_previous"),
    ("parent_bank_passbook.png", "bank_passbook"),
    ("blurry_scan.png", "income_certificate"),
]


def main() -> None:
    docs_dir = BACKEND_DIR / "tests" / "synthetic_docs"
    results = []
    for filename, doc_type in FIXTURES:
        path = docs_dir / filename
        if not path.is_file():
            print(f"SKIP missing {path}")
            continue
        start = time.perf_counter()
        raw_bytes = path.read_bytes()
        pages = decode_document_pages(raw_bytes, content_type="image/png")
        processed = []
        warnings = []
        for p in pages:
            proc, w = preprocess_page(p)
            processed.append(proc)
            warnings.extend(x for x in w if x not in warnings)
        ocr = run_ocr_on_pages(processed)
        fields = parse_document(doc_type, ocr.text)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        results.append(
            {
                "file": filename,
                "doc_type": doc_type,
                "ocr_available": ocr.ocr_available,
                "avg_confidence": ocr.avg_confidence,
                "warnings": warnings,
                "elapsed_ms": elapsed_ms,
                "fields": fields,
            }
        )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
