/**
 * 1-Click Synthetic Demo Profiles (Zero Real PII).
 * Demo 1 triggers realistic rejection risks (expired income cert, parent's name on bank passbook, missing caste validity).
 * Demo 2 demonstrates a clean LOW_RISK EBC application with surname-first marksheet normalization.
 */
export const DEMO_PROFILES = {
  highRiskObc: {
    id: "highRiskObc",
    schemeId: "mahadbt_obc_post_matric",
    applicantProfile: {
      category: "OBC",
      course_type: "professional",
      current_academic_year: 2026
    },
    extractedMeta: {
      aadhaar: { avg_confidence: 94.2, quality_warnings: [], needs_manual_review: false },
      income_certificate: { avg_confidence: 88.5, quality_warnings: [], needs_manual_review: false },
      domicile: { avg_confidence: 92.0, quality_warnings: [], needs_manual_review: false },
      caste_certificate: { avg_confidence: 91.4, quality_warnings: [], needs_manual_review: false },
      non_creamy_layer: { avg_confidence: 89.8, quality_warnings: [], needs_manual_review: false },
      marksheet_previous: { avg_confidence: 93.1, quality_warnings: [], needs_manual_review: false },
      bank_passbook: { avg_confidence: 76.0, quality_warnings: ["BLURRY_SCAN"], needs_manual_review: true }
    },
    documents: {
      aadhaar: {
        full_name: "Rahul Suresh Patil",
        dob: "2004-08-14",
        gender: "Male",
        aadhaar_last4: "XXXX-XXXX-1234"
      },
      income_certificate: {
        applicant_or_parent_name: "Rahul Suresh Patil",
        annual_income_inr: 120000,
        issue_date: "2025-05-10",
        valid_until: "2026-03-31",
        issuing_authority: "Tehsildar Maval, Pune"
      },
      domicile: {
        holder_name: "Rahul Suresh Patil",
        state: "Maharashtra",
        issue_date: "2023-07-12",
        valid_until: "",
        certificate_number: "SYN-DOM-2023-4412",
        issuing_authority: "Tahsildar Maval"
      },
      caste_certificate: {
        holder_name: "Rahul Suresh Patil",
        caste_category: "OBC",
        issue_date: "2022-08-18",
        valid_until: "",
        certificate_number: "SYN-CST-2022-8821",
        issuing_authority: "Sub Divisional Officer Maval"
      },
      non_creamy_layer: {
        holder_name: "Rahul Suresh Patil",
        caste_category: "OBC",
        issue_date: "2025-06-01",
        valid_until: "2028-03-31",
        certificate_number: "SYN-NCL-2025-3309",
        issuing_authority: "Sub Divisional Officer Maval"
      },
      marksheet_previous: {
        student_name: "PATIL RAHUL SURESH",
        exam_year: 2025,
        percentage: 84.5,
        result_status: "PASS"
      },
      bank_passbook: {
        account_holder_name: "Suresh Tukaram Patil",
        ifsc_code: "SBIN0001234",
        account_last4: "5060"
      }
    }
  },
  cleanEbc: {
    id: "cleanEbc",
    schemeId: "mahadbt_ebc_rajarshi_shahu",
    applicantProfile: {
      category: "EWS",
      course_type: "professional",
      current_academic_year: 2026
    },
    extractedMeta: {
      aadhaar: { avg_confidence: 96.1, quality_warnings: [], needs_manual_review: false },
      income_certificate: { avg_confidence: 94.0, quality_warnings: [], needs_manual_review: false },
      domicile: { avg_confidence: 95.3, quality_warnings: [], needs_manual_review: false },
      marksheet_previous: { avg_confidence: 95.0, quality_warnings: [], needs_manual_review: false },
      bank_passbook: { avg_confidence: 93.4, quality_warnings: [], needs_manual_review: false }
    },
    documents: {
      aadhaar: {
        full_name: "Ananya Pradeep Deshmukh",
        dob: "2005-03-21",
        gender: "Female",
        aadhaar_last4: "XXXX-XXXX-7788"
      },
      income_certificate: {
        applicant_or_parent_name: "Ananya Pradeep Deshmukh",
        annual_income_inr: 380000,
        issue_date: "2026-07-01",
        valid_until: "2027-03-31",
        issuing_authority: "Tehsildar Pune City"
      },
      domicile: {
        holder_name: "Ananya Pradeep Deshmukh",
        state: "Maharashtra",
        issue_date: "2024-06-15",
        valid_until: "",
        certificate_number: "SYN-DOM-2024-1102",
        issuing_authority: "Tahsildar Pune City"
      },
      marksheet_previous: {
        student_name: "DESHMUKH ANANYA PRADEEP",
        exam_year: 2025,
        percentage: 91.2,
        result_status: "PASS"
      },
      bank_passbook: {
        account_holder_name: "Ananya Pradeep Deshmukh",
        ifsc_code: "MAHB0000123",
        account_last4: "4455"
      }
    }
  }
};
