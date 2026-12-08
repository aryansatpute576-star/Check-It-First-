"""Generate zero-PII synthetic MahaDBT test documents and teal PWA brand icons."""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
REPO_ROOT = BACKEND_DIR.parent
SYNTHETIC_DIR = BACKEND_DIR / "tests" / "synthetic_docs"
PWA_PUBLIC_DIR = REPO_ROOT / "frontend" / "public"


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return _load_font(size)


def _render_text_card(
    output_path: Path,
    title: str,
    lines: list[str],
    size: tuple[int, int] = (1200, 900),
    blur_radius: float = 0.0,
) -> None:
    img = Image.new("RGB", size, color=(250, 252, 252))
    draw = ImageDraw.Draw(img)
    title_font = _load_bold_font(36)
    body_font = _load_font(28)

    # Subtle header band and border for clean OCR contrast
    draw.rectangle([(30, 30), (size[0] - 30, size[1] - 30)], outline=(15, 118, 110), width=4)
    draw.rectangle([(30, 30), (size[0] - 30, 110)], fill=(15, 118, 110))
    draw.text((60, 52), title, fill=(255, 255, 255), font=title_font)

    y = 155
    for line in lines:
        draw.text((60, y), line, fill=(15, 23, 42), font=body_font)
        y += 62

    draw.text(
        (60, size[1] - 80),
        "SYNTHETIC TEST DOCUMENT - ZERO REAL PII",
        fill=(100, 116, 139),
        font=_load_font(20),
    )

    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")


def _generate_encrypted_pdf(output_path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Synthetic Encrypted Income Certificate")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(
        str(output_path),
        encryption=fitz.PDF_ENCRYPT_AES_256,
        owner_pw="synthetic-owner",
        user_pw="synthetic-user",
    )
    doc.close()


def _generate_pwa_icon(output_path: Path, px: int) -> None:
    img = Image.new("RGBA", (px, px), (15, 118, 110, 255))
    draw = ImageDraw.Draw(img)

    margin = int(px * 0.14)
    # Crisp white shield outline
    shield = [
        (px // 2, margin),
        (px - margin, int(px * 0.28)),
        (px - margin, int(px * 0.56)),
        (px // 2, px - margin),
        (margin, int(px * 0.56)),
        (margin, int(px * 0.28)),
    ]
    draw.polygon(shield, fill=(255, 255, 255, 255))

    inner_margin = int(px * 0.21)
    inner_shield = [
        (px // 2, inner_margin),
        (px - inner_margin, int(px * 0.32)),
        (px - inner_margin, int(px * 0.54)),
        (px // 2, px - inner_margin),
        (inner_margin, int(px * 0.54)),
        (inner_margin, int(px * 0.32)),
    ]
    draw.polygon(inner_shield, fill=(15, 118, 110, 255))

    # Checkmark inside shield
    stroke = max(6, px // 16)
    p1 = (int(px * 0.35), int(px * 0.51))
    p2 = (int(px * 0.46), int(px * 0.63))
    p3 = (int(px * 0.66), int(px * 0.39))
    draw.line([p1, p2, p3], fill=(240, 253, 250, 255), width=stroke, joint="curve")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")


def generate_all() -> None:
    SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)
    PWA_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

    _render_text_card(
        SYNTHETIC_DIR / "valid_aadhaar.png",
        "UNIQUE IDENTIFICATION AUTHORITY (SYNTHETIC)",
        [
            "Name: Rahul Suresh Patil",
            "DOB: 14/08/2004",
            "Gender: Male",
            "Aadhaar Number: 9999 8888 1234",
            "Address: Talegaon Dabhade, Pune, Maharashtra 410507",
        ],
    )

    _render_text_card(
        SYNTHETIC_DIR / "valid_income_cert.png",
        "GOVERNMENT OF MAHARASHTRA - INCOME CERTIFICATE",
        [
            "Applicant Name: Rahul Suresh Patil",
            "Annual Income: Rs. 1,10,000/-",
            "Issue Date: 15/06/2026",
            "Valid Until: 31/03/2027",
            "Issuing Authority: Tehsildar Maval, Pune",
        ],
    )

    _render_text_card(
        SYNTHETIC_DIR / "expired_income_cert.png",
        "GOVERNMENT OF MAHARASHTRA - INCOME CERTIFICATE",
        [
            "Applicant Name: Rahul Suresh Patil",
            "Annual Income: Rs. 1,20,000/-",
            "Issue Date: 10/05/2025",
            "Valid Until: 31/03/2026",
            "Issuing Authority: Tehsildar Maval, Pune",
        ],
    )

    _render_text_card(
        SYNTHETIC_DIR / "surname_first_marksheet.png",
        "SAVITRIBAI PHULE PUNE UNIVERSITY - STATEMENT OF MARKS",
        [
            "Student Name: PATIL RAHUL SURESH",
            "Exam Year: 2026",
            "Percentage: 84.50%",
            "Result Status: PASS",
        ],
    )

    _render_text_card(
        SYNTHETIC_DIR / "parent_bank_passbook.png",
        "STATE BANK OF INDIA - PASSBOOK (SYNTHETIC)",
        [
            "Account Holder Name: Suresh Tukaram Patil",
            "IFSC Code: SBINO001234",
            "Account Number: 102030405060",
            "Branch: Talegaon Dabhade, Pune",
        ],
    )

    _render_text_card(
        SYNTHETIC_DIR / "blurry_scan.png",
        "BLURRY LOW RES TEST SCAN",
        [
            "Name: Rahul Suresh Patil",
            "Annual Income: Rs. 95,000",
            "Issue Date: 01/07/2026",
        ],
        size=(640, 480),
        blur_radius=4.5,
    )

    _generate_encrypted_pdf(SYNTHETIC_DIR / "encrypted_doc.pdf")
    _generate_pwa_icon(PWA_PUBLIC_DIR / "pwa-192x192.png", 192)
    _generate_pwa_icon(PWA_PUBLIC_DIR / "pwa-512x512.png", 512)
    print(f"Generated synthetic fixtures in {SYNTHETIC_DIR}")
    print(f"Generated PWA icons in {PWA_PUBLIC_DIR}")


if __name__ == "__main__":
    generate_all()
