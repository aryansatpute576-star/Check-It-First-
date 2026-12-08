export const FALLBACK_SCHEMES = [
  {
    scheme_id: "mahadbt_ebc_rajarshi_shahu",
    scheme_name: "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavritti (EBC)",
    department: "Directorate of Higher Education / Technical Education, Government of Maharashtra",
    source_url: "https://mahadbt.maharashtra.gov.in/",
    last_verified: "2026-12-01",
    eligibility: {
      domicile_state: "Maharashtra",
      allowed_categories: ["OPEN", "EWS", "SEBC"],
      max_annual_income_inr: 800000
    },
    required_documents: [
      { doc_type: "aadhaar", required: true, label_key: "docs.aadhaar" },
      { doc_type: "income_certificate", required: true, max_age_days: 365, check_expiry: true, label_key: "docs.income_certificate" },
      { doc_type: "domicile", required: true, label_key: "docs.domicile" },
      { doc_type: "marksheet_previous", required: true, label_key: "docs.marksheet_previous" },
      { doc_type: "bank_passbook", required: true, label_key: "docs.bank_passbook" },
      { doc_type: "gap_certificate", required: false, required_if: { education_gap_years_gt: 0 }, label_key: "docs.gap_certificate" }
    ]
  },
  {
    scheme_id: "mahadbt_obc_post_matric",
    scheme_name: "Post Matric Scholarship to OBC Students",
    department: "OBC, SEBC, VJNT & SBC Welfare Department, Government of Maharashtra",
    source_url: "https://mahadbt.maharashtra.gov.in/",
    last_verified: "2026-12-01",
    eligibility: {
      domicile_state: "Maharashtra",
      allowed_categories: ["OBC"],
      max_annual_income_inr: 150000
    },
    required_documents: [
      { doc_type: "aadhaar", required: true, label_key: "docs.aadhaar" },
      { doc_type: "income_certificate", required: true, max_age_days: 365, check_expiry: true, label_key: "docs.income_certificate" },
      { doc_type: "domicile", required: true, label_key: "docs.domicile" },
      { doc_type: "caste_certificate", required: true, label_key: "docs.caste_certificate" },
      { doc_type: "non_creamy_layer", required: true, check_expiry: true, label_key: "docs.non_creamy_layer" },
      { doc_type: "caste_validity", required: false, required_if: { course_type: "professional" }, label_key: "docs.caste_validity" },
      { doc_type: "gap_certificate", required: false, required_if: { education_gap_years_gt: 0 }, label_key: "docs.gap_certificate" },
      { doc_type: "marksheet_previous", required: true, label_key: "docs.marksheet_previous" },
      { doc_type: "bank_passbook", required: true, label_key: "docs.bank_passbook" }
    ]
  }
];
