# EVIDENCE — MahaDBT Scholarship Document Pre-Check Assistant

> **Chosen Vertical:** Campus — **Nutan Maharashtra Institute of Engineering and Technology (NMIET), Pune**

**EVIDENCE** is a free, zero-retention, multilingual (**English**, **मराठी**, **हिंदी**) Progressive Web App (PWA) and FastAPI verification engine that helps Maharashtra scholarship applicants catch avoidable MahaDBT document rejection triggers **before** submitting their applications.

---

## 1. Problem Identified

Engineering and post-matric students applying on the **MahaDBT Portal** frequently suffer months-long scholarship holds or outright rejections due to preventable document defects discovered only after college/department clerk scrutiny:

- **Expired or Financial-Year-Invalid Income Certificates** (issued >365 days ago or past March 31 validity).
- **Parent's Name on Bank Passbook** instead of the applicant's own bank account.
- **Missing Conditional Documents** such as **Caste Validity** (mandatory for professional engineering courses like B.E./B.Tech) or a **Gap Certificate** when an academic gap exists.
- **Name Order Variations** across SSC/HSC marksheets (`PATIL RAHUL SURESH`) vs Aadhaar (`Rahul Suresh Patil`) causing confusion or false manual flags.
- **Blurry, Low-Resolution, Password-Protected, or Oversized (>250 KB)** uploads rejected by the MahaDBT portal.
- **Non-OCR Blockers** like unverified Aadhaar–Bank NPCI DBT seeding or minor-KYC account restrictions.

---

## 2. Target Audience

- **Primary Persona:** Undergraduate engineering students (B.E./B.Tech, Direct Second Year, EBC/OBC/EWS/SEBC applicants) at **Nutan Maharashtra Institute of Engineering and Technology, Pune** and colleges across Maharashtra, many uploading smartphone scans from rural or semi-urban areas.
- **Secondary Persona:** Campus scholarship facilitation cell clerks and student mentors who pre-verify dozens of hard-copy and portal dossiers before final institutional forwarding.

---

## 3. Proposed Solution & 3-Part Architecture

EVIDENCE provides a **4-step privacy-first pre-check pipeline** organized into three cleanly separated architectural layers:

1. **Frontend (`frontend/`):** React 18 + Vite + Tailwind CSS v4 + `i18next` (`en`, `mr`, `hi`) + `vite-plugin-pwa`. Stores all uploaded files, Blob URLs, and OCR fields strictly in ephemeral React memory (`useState`)—never in `localStorage`, `sessionStorage`, or `IndexedDB`. Compresses smartphone photos client-side and exports `<250 KB` MahaDBT-ready JPEGs.
2. **Backend (`backend/`):** Python 3.11 + FastAPI + Pydantic v2 + PyMuPDF (`fitz`) + OpenCV + Tesseract OCR (`eng+mar+hin`) + RapidFuzz + SlowAPI. Processes uploaded PDFs/images strictly in RAM (`BytesIO` / NumPy arrays) with zero disk persistence and zero PII logging.
3. **Connections (`frontend/src/api/client.js`, `backend/main.py`, `schemes/mahadbt/*.json`):**
   - REST API contract (`/health`, `/api/v1/schemes`, `/api/v1/extract`, `/api/v1/verify`) with CORS origin allowlisting and rate limiting.
   - Declarative JSON scheme definitions (`schemes/mahadbt/`) decoupling Maharashtra scholarship rules from verification engine code.
   - Infrastructure & deployment connectors (`Dockerfile`, `docker-compose.yml`, `render.yaml`, `frontend/vercel.json`, `.github/workflows/ci.yml`).

---

## 4. Approach & Decision-Making Logic

### 4-Step Workflow (`Load → Extract → Review → Explain`)

1. **Load (`StepSchemeSelect`):** Fetches declarative schemes from `GET /api/v1/schemes`, collects applicant category, course type (`professional` / `non_professional`), and academic year, or launches **1-Click Synthetic Demos** (High-Risk OBC vs Clean EBC).
2. **Extract (`StepDocUploader` → `POST /api/v1/extract`):**
   - Enforces a **6 MB** chunked RAM limit (`HTTP 413 FILE_TOO_LARGE`) and magic-byte validation (`PDF`, `JPG`, `PNG`), rejecting encrypted PDFs (`HTTP 422 PASSWORD_PROTECTED_PDF`) and corrupted files (`HTTP 422 CORRUPTED_FILE`).
   - Renders PDFs in RAM at 300 DPI via PyMuPDF, runs OpenCV checks (`min(h, w) < 800` → `LOW_RESOLUTION`, Laplacian variance `< 100.0` → `BLURRY_SCAN`), applies CLAHE (`clipLimit=2.0`) and `fastNlMeansDenoising`.
   - Runs Tesseract (`--oem 3 --psm 6`) intersecting installed packs with `["eng", "mar", "hin"]` and masks Aadhaar numbers immediately (`XXXX-XXXX-1234`) inside `parsers/aadhaar.py`.
3. **Review (`StepOcrReview`):** Displays uploaded image/PDF previews alongside editable OCR fields, highlighting low-confidence (`< 70%`) or quality-warned scans in amber for human-in-the-loop verification.
4. **Explain (`StepRiskDashboard` → `POST /api/v1/verify`):**
   - **Education Gap Detector:** `max(0, (current_academic_year - previous_exam_year) - 1)`. Gaps `> 0` make `gap_certificate` mandatory (`CRITICAL`).
   - **Conditional Document Detector:** Evaluates `required_if` rules (e.g., `caste_validity` required when `course_type == "professional"` for OBC).
   - **Temporal Validity Checker:** Prioritizes `valid_until` over `issue_date + max_age_days`; flags `CERT_EXPIRED` (`CRITICAL`), `CERT_EXPIRING_SOON` (`<= 30 days`, `WARNING`), `CERT_TOO_OLD` (`CRITICAL`), or `DATE_UNREADABLE` (`WARNING`).
   - **Cross-Document Name Matcher (`RapidFuzz`):** Strips honorifics (`MR/MRS/MS/KUM/SHRI/SMT`) and punctuation. Uses `token_sort_ratio >= 92` (passes surname-first swaps like `PATIL RAHUL SURESH` vs `Rahul Suresh Patil`) and `token_set_ratio` + token conflict detection (`NAME_PARTIAL_MISMATCH` `WARNING` vs `NAME_CRITICAL_MISMATCH` `CRITICAL` for parent-owned bank passbooks).
   - **Eligibility & Format Rules:** Income cap check, social category eligibility, Maharashtra domicile state verification, and IFSC regex validation (with automatic 5th-char `O → 0` OCR correction).
   - **Risk Aggregation:** `HIGH_RISK` if `critical_count > 0`, `MEDIUM_RISK` if `warning_count > 0`, else `LOW_RISK`. Backend returns purely machine-readable `code + meta` payloads translated instantly in the browser across English, Marathi, and Hindi.

---

## 5. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), `i18next`, `react-i18next`, `lucide-react`, `browser-image-compression`, `vite-plugin-pwa` |
| **Backend** | Python 3.11, FastAPI, Uvicorn, Pydantic v2, SlowAPI, `python-multipart` |
| **Computer Vision & OCR** | PyMuPDF (`fitz`), `opencv-python-headless`, NumPy, `pytesseract`, Tesseract OCR (`eng`, `mar`, `hin`), Pillow |
| **Rule Engine & Matching** | `rapidfuzz`, Declarative JSON Scheme Engine |
| **Testing & CI/CD** | `pytest`, FastAPI `TestClient`, GitHub Actions, Docker, Render, Vercel |

---

## 6. How It Works (Main Features & Usage)

1. **Instant Cold-Start Ping:** Opening the app triggers a silent `GET /health` check showing OCR readiness.
2. **1-Click Synthetic Evaluation:** Click **Demo 1 (High-Risk OBC)** or **Demo 2 (Clean EBC)** on Step 1 to explore the full pipeline without uploading files.
3. **Smart Compression & `<250 KB` Export:** Any smartphone photo uploaded in Step 2 is compressed in-browser and provides a one-click **"Download MahaDBT-Ready (<250 KB)"** button.
4. **Live Multilingual Switching:** Toggle **EN ↔ मराठी ↔ हिंदी** in the header at any step; Step 4 explanations re-render instantaneously without re-calling the API.
5. **Non-OCR Checklist & Session Wipe:** Complete the manual NPCI DBT seeding, Major-KYC, and college clerk checklist, then click **Wipe Session Data** to clear all memory and revoke Blob URLs.

---

## 7. Deployment Instructions

### Running Locally (Development)

**Backend (Python 3.11+ & Tesseract OCR):**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_synthetic_docs.py
uvicorn main:app --reload --port 8000
```

**Frontend (Node 20+):**
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open `http://localhost:5173`.

### Running with Docker Compose

```bash
docker compose up --build
```
The backend runs with `read_only: true`, `tmpfs: /tmp:size=64M`, `1g` memory cap, and a `/health` check.

### Cloud Deployment (Render + Vercel)

1. **Backend on Render:** Connect the GitHub repository and deploy via the root [`render.yaml`](render.yaml) Blueprint (uses the root [`Dockerfile`](Dockerfile) with `tesseract-ocr-eng`, `tesseract-ocr-mar`, and `tesseract-ocr-hin`).
2. **Frontend on Vercel:** Import the `frontend/` directory in Vercel, set `VITE_API_BASE_URL` to your Render service URL, and deploy (SPA fallback handled by [`frontend/vercel.json`](frontend/vercel.json)).
3. **Update CORS:** Set `ALLOWED_ORIGINS` on Render to your live Vercel URL.

---

## 8. Assumptions & Limitations

- **Independent Assistant:** EVIDENCE is an open-source pre-check tool and is **not affiliated with the Government of Maharashtra or MahaDBT**. Passing all checks does not guarantee scholarship sanction.
- **OCR Limits:** Tesseract accuracy degrades on handwritten certificates, stamped/creased paper, or heavy glare; the Step 3 human-in-the-loop editor is mandatory before final verification.
- **Non-OCR Dependencies:** Aadhaar–Bank NPCI DBT mapper status, minor-KYC status, and physical signed hard-copy submission at your college scholarship desk (e.g., NMIET Pune) cannot be verified from document scans and must be confirmed manually.
- **Synthetic Fixtures Only:** All test fixtures and 1-click demo profiles use purely synthetic non-PII data.

---

## 9. Live Application Link

- **Frontend (Vercel):** _Pending deployment — set `VITE_API_BASE_URL` and deploy `frontend/` via Vercel_
- **Backend API (Render):** _Pending deployment — deploy root `render.yaml` Blueprint on Render_
