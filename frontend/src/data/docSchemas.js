export const DOC_FIELD_SCHEMAS = {
  aadhaar: { full_name: "", dob: "", gender: "", aadhaar_last4: "" },
  income_certificate: {
    applicant_or_parent_name: "",
    annual_income_inr: "",
    issue_date: "",
    valid_until: "",
    issuing_authority: ""
  },
  domicile: { holder_name: "", state: "", issue_date: "", certificate_number: "" },
  marksheet_previous: { student_name: "", exam_year: "", percentage: "", result_status: "" },
  bank_passbook: { account_holder_name: "", ifsc_code: "", account_last4: "" },
  caste_certificate: { holder_name: "", caste_category: "", issue_date: "", certificate_number: "" },
  caste_validity: { holder_name: "", caste_category: "", issue_date: "", certificate_number: "" },
  non_creamy_layer: { holder_name: "", caste_category: "", issue_date: "", valid_until: "" },
  gap_certificate: { holder_name: "", gap_years: "", issue_date: "", certificate_number: "" }
};

export const NUMERIC_FIELDS = new Set(["annual_income_inr", "exam_year", "percentage", "gap_years"]);

export const FIELD_HINTS = {
  dob: { placeholder: "2004-08-14" },
  issue_date: { placeholder: "2026-06-15" },
  valid_until: { placeholder: "2027-03-31" },
  aadhaar_last4: { placeholder: "XXXX-XXXX-1234", maxLength: 16 },
  ifsc_code: { placeholder: "SBIN0001234", maxLength: 11 },
  account_last4: { placeholder: "5060", maxLength: 8, inputMode: "numeric" },
  annual_income_inr: { placeholder: "120000", inputMode: "numeric" },
  exam_year: { placeholder: "2025", inputMode: "numeric" },
  percentage: { placeholder: "84.5", inputMode: "decimal" },
  gap_years: { placeholder: "1", inputMode: "numeric" },
  result_status: { placeholder: "PASS" },
  state: { placeholder: "Maharashtra" }
};
