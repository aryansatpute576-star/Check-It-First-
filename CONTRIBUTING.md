# Contributing to EVIDENCE

Thank you for helping Maharashtra students avoid avoidable MahaDBT scholarship rejections!

## Adding a New Scholarship Scheme

EVIDENCE uses declarative JSON configurations inside `schemes/mahadbt/`. You do not need to modify Python verification code to add a new scheme.

1. Create a new JSON file in `schemes/mahadbt/<scheme_id>.json`.
2. Follow this schema:

```json
{
  "scheme_id": "unique_snake_case_id",
  "scheme_name": "Official Scheme Name",
  "department": "Issuing Government Department",
  "source_url": "https://mahadbt.maharashtra.gov.in/",
  "last_verified": "YYYY-MM-DD",
  "eligibility": {
    "domicile_state": "Maharashtra",
    "allowed_categories": ["OBC"],
    "max_annual_income_inr": 150000
  },
  "required_documents": [
    {
      "doc_type": "income_certificate",
      "required": true,
      "max_age_days": 365,
      "check_expiry": true,
      "label_key": "docs.income_certificate"
    },
    {
      "doc_type": "caste_validity",
      "required": false,
      "required_if": {
        "course_type": "professional"
      },
      "label_key": "docs.caste_validity"
    }
  ],
  "cross_checks": {
    "name_match_anchor": "aadhaar",
    "name_match_targets": ["marksheet_previous", "bank_passbook", "domicile"],
    "validate_ifsc": true,
    "check_income_cap": true,
    "check_domicile_state": true,
    "check_category": true,
    "detect_education_gap": true
  }
}
```

## Privacy & Data Rules

- Never commit real Aadhaar numbers, certificates, or student PII.
- Use `backend/scripts/generate_synthetic_docs.py` for any test fixtures.
- Never write user-uploaded files to disk or log OCR `raw_text`.

## Running Tests Locally

```bash
python backend/scripts/generate_synthetic_docs.py
pytest backend/tests/ -v
cd frontend && npm install && npm run build
```
