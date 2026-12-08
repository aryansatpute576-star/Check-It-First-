# MASTER ENGINEERING PROMPT: BUILD "EVIDENCE" (MAHADBT DOCUMENT PRE-CHECK WEB APPLICATION)

You are an autonomous Principal Full-Stack, Computer Vision/OCR, and DevOps Engineer. Build the complete, production-ready, open-source web application **EVIDENCE** — a free, privacy-first, multilingual document rejection-prevention assistant for **MahaDBT Scholarship** applicants in Maharashtra, India.

Work methodically from architecture to implementation, write clean modular code, generate synthetic test fixtures, run all automated backend/frontend tests and live end-to-end smoke checks, and fix every single error, warning, or edge case before finishing. When you finish, the repository must be 100% ready to push to GitHub and deploy directly to **Render** (backend) and **Vercel** (frontend).

---

## 1. STRICT PRODUCT & PRIVACY INVARIANTS (NON-NEGOTIABLE)

1. **Zero-Retention Privacy:**
   - Backend MUST process uploaded PDFs/images strictly in RAM (`BytesIO` / NumPy arrays). Never save user uploads to disk, database, or `/tmp`.
   - Backend MUST NEVER log `raw_text`, extracted PII fields, or request bodies in standard logs or exception handlers. Log only HTTP status, `doc_type`, and processing duration.
   - Auto-mask Aadhaar numbers immediately inside the parser (`XXXX-XXXX-1234`) before returning JSON.
   - Frontend MUST store all uploaded files, Blob URLs, and extracted fields strictly in ephemeral React state. NEVER write user data to `localStorage`, `sessionStorage`, or `IndexedDB`.
2. **Synthetic Data Only:** Never use real personal data. Generate all test/demo documents synthetically via code.
3. **Transparent Disclaimers:** Always display a clear notice that EVIDENCE is an independent open-source pre-check assistant (not affiliated with MahaDBT), OCR can misread noisy scans, and it cannot guarantee scholarship approval. Always show each scheme's `last_verified` date and official `source_url`.

---

## 2. MONOREPO STRUCTURE

Create the exact structure below. Notice that `Dockerfile` sits at the repository root (or uses root build context `.`) so `schemes/` is cleanly accessible both locally and on cloud Docker hosts like Render without broken relative paths.

```text
evidence-mahadbt/
├── backend/
│   ├── main.py                      # FastAPI app, CORS, rate limiting, routes
│   ├── config.py                    # Env config (ALLOWED_ORIGINS, SCHEMES_DIR, MAX_UPLOAD_BYTES)
│   ├── schemas.py                   # Pydantic v2 models
│   ├── requirements.txt             # Pinned compatible Python dependencies
│   ├── core/
│   │   ├── __init__.py
│   │   ├── ingestion.py             # RAM-only PDF (PyMuPDF 300 DPI) & Image loader + encryption guard
│   │   ├── preprocess.py            # OpenCV resolution, Laplacian blur check, CLAHE, denoising
│   │   └── ocr_engine.py            # Tesseract wrapper (eng+mar+hin) with confidence & safe lang fallback
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── base.py                  # Shared date, currency, IFSC, text normalization helpers
│   │   ├── aadhaar.py               # Extracts full_name, dob, gender, aadhaar_last4 (masked)
│   │   ├── income_cert.py           # Extracts applicant_or_parent_name, annual_income_inr, issue_date, valid_until, issuing_authority
│   │   ├── marksheet.py             # Extracts student_name, exam_year, percentage, result_status
│   │   ├── bank_passbook.py         # Extracts account_holder_name, ifsc_code (auto-corrects 5th char O->0), account_last4
│   │   └── generic_cert.py          # Parses domicile, caste_certificate, caste_validity, non_creamy_layer, gap_certificate
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── matcher.py               # RapidFuzz token_sort_ratio + token_set_ratio name matching
│   │   ├── temporal.py              # Indian Financial Year expiry checks & education gap calculator
│   │   └── evaluator.py             # Declarative JSON scheme runner, missing/conditional doc detector, risk aggregator
│   ├── scripts/
│   │   ├── generate_synthetic_docs.py  # Generates synthetic PDF/PNG test suite (zero PII) + PWA icons
│   │   └── benchmark.py             # Runs OCR extraction benchmark over synthetic docs
│   └── tests/
│       ├── __init__.py
│       ├── test_engine.py           # Unit tests for all verification rules & edge cases
│       └── test_api.py              # FastAPI TestClient integration tests (including encrypted PDF, >6MB guard, /verify)
├── schemes/
│   └── mahadbt/
│       ├── mahadbt_ebc_rajarshi_shahu.json
│       └── mahadbt_obc_post_matric.json
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js               # React + @tailwindcss/vite (Tailwind v4) + vite-plugin-pwa
│   ├── vercel.json                  # SPA rewrite rules for Vercel
│   ├── .env.example                 # VITE_API_BASE_URL=http://localhost:8000
│   ├── public/
│   │   ├── pwa-192x192.png          # Generated clean teal brand icon
│   │   └── pwa-512x512.png          # Generated clean teal brand icon
│   └── src/
│       ├── main.jsx
│       ├── index.css                # @import "tailwindcss";
│       ├── i18n.js                  # i18next config (en, mr, hi)
│       ├── App.jsx                  # Ephemeral wizard state + cold-start /health ping + Wipe Session
│       ├── api/
│       │   └── client.js            # Fetch wrappers (strips trailing slash on VITE_API_BASE_URL)
│       ├── data/
│       │   └── demoProfiles.js      # 1-click synthetic demo profiles (High-Risk OBC + Low-Risk EBC)
│       ├── utils/
│       │   └── fileGuard.js         # Format/size guard, client-side compression + 250KB MahaDBT download helper
│       ├── locales/
│       │   ├── en.json              # Complete English translations + all error codes
│       │   ├── mr.json              # Complete Marathi (मराठी) translations + all error codes
│       │   └── hi.json              # Complete Hindi (हिंदी) translations + all error codes
│       └── components/
│           ├── Header.jsx           # Brand, step progress bar, LanguageSwitcher (EN/मराठी/हिंदी)
│           ├── PrivacyBanner.jsx    # Zero-storage badge + "Wipe Session Data" button
│           ├── StepSchemeSelect.jsx # Step 1: Fetches /api/v1/schemes, profile inputs, 1-click Demo buttons
│           ├── StepDocUploader.jsx  # Step 2: Dynamic checklist, upload/compress, quality warnings, 250KB export
│           ├── StepOcrReview.jsx    # Step 3: Side-by-side doc preview + editable OCR fields + confidence badges
│           └── StepRiskDashboard.jsx# Step 4: Risk banner, localized findings, NPCI/Clerk checklist, disclaimer
├── .github/
│   └── workflows/
│       └── ci.yml                   # Validates scheme JSONs, runs pytest, runs frontend npm build
├── Dockerfile                       # Root-context Python 3.11-slim with Tesseract (eng+mar+hin) & non-root user
├── docker-compose.yml               # Local full-stack runner (read_only backend, tmpfs /tmp, 1g mem_limit, healthcheck)
├── render.yaml                      # One-click Render Blueprint for backend Docker service
├── .gitignore
├── LICENSE                          # MIT License
├── CONTRIBUTING.md                  # Guide & JSON schema for adding new scholarship schemes
└── README.md                        # Complete documentation, architecture, privacy & quickstart
```

---

## 3. DECLARATIVE SCHEME CONFIGS (`schemes/mahadbt/`)

Create two complete, realistic JSON scheme files:
1. **`mahadbt_ebc_rajarshi_shahu.json`** — *Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavritti (EBC)*:
   - `domicile_state`: `"Maharashtra"`
   - `allowed_categories`: `["OPEN", "EWS", "SEBC"]`
   - `max_annual_income_inr`: `800000`
   - Required docs: `aadhaar`, `income_certificate` (`max_age_days: 365`), `domicile`, `marksheet_previous`, `bank_passbook`, plus conditional `gap_certificate` (`required_if: { "education_gap_years_gt": 0 }`).
2. **`mahadbt_obc_post_matric.json`** — *Post Matric Scholarship to OBC Students*:
   - `domicile_state`: `"Maharashtra"`
   - `allowed_categories`: `["OBC"]`
   - `max_annual_income_inr`: `150000`
   - Required docs: `aadhaar`, `income_certificate` (`max_age_days: 365`), `domicile`, `caste_certificate`, `non_creamy_layer` (`check_expiry: true`), `caste_validity` (`required_if: { "course_type": "professional" }`), `gap_certificate` (`required_if: { "education_gap_years_gt": 0 }`), `marksheet_previous`, `bank_passbook`.

Every scheme JSON MUST include `scheme_id`, `scheme_name`, `department`, `source_url` (`https://mahadbt.maharashtra.gov.in/`), `last_verified` (`2026-12-01`), `eligibility`, `required_documents`, and `cross_checks`.

---

## 4. BACKEND SPECIFICATIONS & API CONTRACTS

Use **Python 3.11+**, **FastAPI**, **Pydantic v2** (use `.model_dump()`, never deprecated `.dict()`), **PyMuPDF (`fitz`)**, **opencv-python-headless**, **pytesseract**, **rapidfuzz**, **slowapi**, and **python-multipart**.

### Exact API Endpoints
1. **`GET /health`** → `{"status": "ok", "ocr_available": true, "ocr_languages": [...]}`
2. **`GET /api/v1/schemes`** → Returns list of all available scheme JSON summaries and full definitions from `SCHEMES_DIR` so the frontend stays 100% data-driven.
3. **`POST /api/v1/extract`** (rate-limited via `slowapi` at `20/minute` — remember to include `request: Request` in the route signature so `slowapi` never throws a runtime error):
   - Form inputs: `doc_type: str`, `file: UploadFile`.
   - Enforce a hard `6 MB` streaming/chunked read limit BEFORE processing (return HTTP `413` with `{"code": "FILE_TOO_LARGE"}`).
   - Validate MIME/magic bytes (`application/pdf`, `image/jpeg`, `image/png`). Reject encrypted PDFs with HTTP `422` (`{"code": "PASSWORD_PROTECTED_PDF"}`) and corrupted files with HTTP `422` (`{"code": "CORRUPTED_FILE"}`).
   - Run OpenCV preprocessing: flag `LOW_RESOLUTION` if `min(h, w) < 800`, flag `BLURRY_SCAN` if Laplacian variance `< 100.0`, apply CLAHE (`clipLimit=2.0`) and `fastNlMeansDenoising`.
   - Run Tesseract OCR (`--oem 3 --psm 6`): dynamically inspect `pytesseract.get_languages()` and intersect with `["eng", "mar", "hin"]` so local environments without `mar`/`hin` traineddata degrade gracefully to `eng` instead of crashing, while Docker installs all three packs (`tesseract-ocr-mar`, `tesseract-ocr-hin`).
   - Parse document-specific fields via `parsers/`.
   - Return:
     ```json
     {
       "doc_type": "income_certificate",
       "quality_warnings": ["BLURRY_SCAN"],
       "avg_confidence": 88.4,
       "needs_manual_review": false,
       "ocr_languages_used": ["eng", "mar", "hin"],
       "fields": { "...": "..." }
     }
     ```
4. **`POST /api/v1/verify`** (rate-limited at `30/minute`):
   - Accepts `{ "scheme_id": str, "applicant_profile": { "category": str, "course_type": "professional" | "non_professional", "current_academic_year": int }, "documents": { "<doc_type>": { ... } } }`.
   - Runs:
     - **Dynamic Education Gap Detector:** `max(0, (current_academic_year - previous_exam_year) - 1)`.
     - **Missing & Conditional Document Detector:** Evaluates `required` and `required_if` conditions.
     - **Expiry & Indian FY Validity Checker:** Parses `DD/MM/YYYY`, `DD-MM-YYYY`, `YYYY-MM-DD`. Prioritizes `valid_until` over `issue_date + max_age_days`. Flags `CERT_EXPIRED` (`CRITICAL`), `CERT_EXPIRING_SOON` (`<= 30 days`, `WARNING`), `CERT_TOO_OLD` (`CRITICAL`), or `DATE_UNREADABLE` (`WARNING`).
     - **Eligibility Rules:** Income cap check (`INCOME_EXCEEDS_LIMIT`), category match (`CATEGORY_NOT_ELIGIBLE`), domicile state check (`DOMICILE_STATE_MISMATCH`), IFSC validation (`INVALID_IFSC_FORMAT`).
     - **Cross-Document Name Matching (`RapidFuzz`):** Normalizes honorifics (`MR/MRS/MS/KUM/KU/SHRI/SMT`) and punctuation. Uses `token_sort_ratio` (passes surname-first swaps like `PATIL RAHUL SURESH` vs `Rahul Suresh Patil` at `>= 92`) and `token_set_ratio` (flags partial/middle-name differences as `WARNING` `NAME_PARTIAL_MISMATCH`, and `< 80` as `CRITICAL` `NAME_CRITICAL_MISMATCH`, e.g., parent's name on bank passbook).
   - Returns:
     ```json
     {
       "scheme_id": "mahadbt_obc_post_matric",
       "scheme_name": "...",
       "source_url": "https://mahadbt.maharashtra.gov.in/",
       "scheme_last_verified": "2026-12-01",
       "overall_risk": "HIGH_RISK",
       "critical_count": 2,
       "warning_count": 1,
       "passed_checks": ["domicile_state", "ifsc_format"],
       "findings": [
         {
           "check": "validity_income_certificate",
           "severity": "CRITICAL",
           "code": "CERT_EXPIRED",
           "meta": { "doc_type": "income_certificate", "expiry_date": "2026-03-31" }
         }
       ]
     }
     ```
   - Never hardcode prose sentences in backend findings—return strictly machine-readable `code` + `meta` payloads so the frontend translates them seamlessly.

### Hardening
- Read `ALLOWED_ORIGINS` from env (defaulting to `http://localhost:5173,http://127.0.0.1:5173`).
- Disable `/docs` and `/redoc` automatically when `ENV=production`.

---

## 5. FRONTEND SPECIFICATIONS (REACT + VITE + TAILWIND V4 + PWA + I18N)

Build a clean, accessible, mobile-first web app (crisp teal `#0f766e` + slate palette, zero clutter, works cleanly on 360px phones and desktop):

1. **Tech Setup:**
   - React + Vite + **Tailwind CSS v4** (`tailwindcss` + `@tailwindcss/vite` plugin, with `@import "tailwindcss";` in `src/index.css` — do not mix Tailwind v3 config syntax).
   - `i18next` + `react-i18next` supporting **English (`en`)**, **Marathi (`mr`)**, and **Hindi (`hi`)**. Every single UI label, document name, error code (`errors.*`), warning code (`warnings.*`), checklist item, and disclaimer MUST exist in all three locale files with zero missing keys.
   - `vite-plugin-pwa` with `registerType: "autoUpdate"`, offline caching of the app shell/locales, and real generated `192x192` and `512x512` PNG icons in `frontend/public/`.
2. **4-Step Wizard UX (`Load → Extract → Review → Explain`):**
   - **Cold-Start Ping:** On mount, call `GET /health` silently to wake up Render free-tier containers and show a subtle status pill ("OCR Engine Ready" / "Waking server...").
   - **Step 1 (`StepSchemeSelect`):** Fetch schemes from `GET /api/v1/schemes`. Let the user pick Scheme, Category, Course Type (`Professional` / `Non-Professional`), and Current Academic Year. Include two prominent **1-Click Synthetic Demo** buttons:
     - *"Demo 1: High-Risk OBC Application (With Errors)"* — populates realistic synthetic extracted data (expired income cert, parent's name on bank passbook, missing Caste Validity) and jumps to Step 3/4 so evaluators can test immediately without uploading files.
     - *"Demo 2: Clean EBC Application (Ready to Submit)"* — demonstrates a passing `LOW_RISK` flow with surname-first marksheet normalization.
   - **Step 2 (`StepDocUploader`):** Dynamically renders upload slots based on the selected scheme. Runs client-side format/size validation (`fileGuard.js`), compresses smartphone images via `browser-image-compression`, calls `POST /api/v1/extract`, displays OpenCV quality warnings immediately, and offers a **"Download MahaDBT-Ready (<250 KB)"** button for compressed images.
   - **Step 3 (`StepOcrReview`):** Human-in-the-loop review screen. Displays the uploaded file preview (image or PDF object URL, properly revoked via `URL.revokeObjectURL` on unmount/reset) next to editable input fields pre-filled from OCR. Highlights any document with `needs_manual_review: true` or `quality_warnings.length > 0` in amber. Clicking "Run Pre-Check" submits the edited fields to `POST /api/v1/verify`.
   - **Step 4 (`StepRiskDashboard`):**
     - Clear color-coded overall verdict (`HIGH_RISK` red, `MEDIUM_RISK` amber, `LOW_RISK` emerald).
     - Localized list of all `findings` rendered via `t('errors.' + item.code, item.meta)` (switching EN ↔ मराठी ↔ हिंदी updates all explanations instantaneously without re-calling the API).
     - Interactive **Non-OCR MahaDBT Pre-Submission Checklist**: (1) Aadhaar-Bank NPCI DBT seeding verified, (2) Bank account active & not minor-KYC restricted, (3) Aware of submitting signed hard copy to the college clerk.
     - Scheme `last_verified` date, official MahaDBT link, disclaimer, and **"Wipe Session Data & Start Over"** button that resets all state and revokes all Blob URLs.

---

## 6. DEPLOYMENT, CI & SYNTHETIC FIXTURES

1. **`backend/scripts/generate_synthetic_docs.py`:** Using Pillow and PyMuPDF (`fitz`), generate clean synthetic test files in `tests/synthetic_docs/` (e.g., `valid_aadhaar.png`, `valid_income_cert.png`, `expired_income_cert.png`, `surname_first_marksheet.png`, `parent_bank_passbook.png`, `blurry_scan.png`, `encrypted_doc.pdf`) plus the two PWA PNG icons in `frontend/public/`.
2. **`Dockerfile` (repo root):** Python 3.11-slim, installs `tesseract-ocr`, `tesseract-ocr-mar`, `tesseract-ocr-hin`, and OpenCV libs, installs `backend/requirements.txt`, copies `backend/` and `schemes/`, creates non-root user `appuser`, sets `TMPDIR=/tmp` and `SCHEMES_DIR=/app/schemes/mahadbt`, runs `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}` from `/app/backend`.
3. **`docker-compose.yml`:** Runs backend (`read_only: true`, `tmpfs: [/tmp:size=64M]`, `mem_limit: 1g`, `healthcheck`) and frontend (`node:20-alpine`).
4. **`render.yaml`:** Blueprint deploying the root `Dockerfile` as a Render Web Service with `healthCheckPath: /health`, `ENV=production`, and placeholder `ALLOWED_ORIGINS`.
5. **`frontend/vercel.json`:** SPA fallback rewrites to `/index.html`.
6. **`.github/workflows/ci.yml`:** Validates all `schemes/**/*.json`, runs `pytest backend/tests/`, and runs `npm ci && npm run build` inside `frontend/`.

---

## 7. MANDATORY AUTONOMOUS VERIFICATION PROTOCOL (DO NOT SKIP)

Before declaring completion, execute EVERY step below and fix any issue until all checks pass 100%:

1. **Generate Fixtures:** Run `python backend/scripts/generate_synthetic_docs.py` and confirm synthetic docs and PWA icons exist.
2. **Backend Tests:** Run `pytest backend/tests/ -v`. Verify 100% pass rate covering:
   - Surname-first name match (`PATIL RAHUL SURESH` vs `Rahul Suresh Patil` → `PASSED`)
   - Parent name on bank passbook (`CRITICAL`)
   - Expired income certificate (`CRITICAL`)
   - Professional course OBC missing Caste Validity (`CRITICAL`)
   - Education gap triggering mandatory Gap Certificate (`CRITICAL`)
   - Income cap exceeded (`CRITICAL`)
   - Password-protected PDF rejected with HTTP `422`
   - Oversized file (`> 6 MB`) rejected with HTTP `413`
   - Aadhaar masking (`XXXX-XXXX-` format, never full 12 digits in response)
   - Zero temporary files left on disk after extraction
3. **Translation Parity Check:** Run a quick Node/Python script comparing all keys across `frontend/src/locales/en.json`, `mr.json`, and `hi.json` to prove 100% key parity across all three languages and every backend error code.
4. **Frontend Build:** Run `cd frontend && npm install && npm run build` and confirm zero Vite/Tailwind/ESLint/PWA build errors.
5. **Live End-to-End Smoke Test:**
   - Start FastAPI backend and Vite frontend locally.
   - Verify `GET /health` and `GET /api/v1/schemes` return HTTP 200.
   - Open the running frontend in your browser tool, click **"Demo 1: High-Risk OBC Application"**, proceed through Step 3 (verify editing a field updates Step 4), reach Step 4 (`HIGH_RISK`), switch languages **English → मराठी → हिंदी** and verify zero raw translation keys appear, click **"Wipe Session Data"**, and verify `localStorage` and `sessionStorage` are completely empty and the browser console has zero errors.
6. **Clean Up:** Stop any background dev servers you started and ensure `git status` contains no stray temp files or `__pycache__` clutter (properly ignored in `.gitignore`).

Output a concise final summary listing all test results and the exact 3 commands I need to push to GitHub and deploy.