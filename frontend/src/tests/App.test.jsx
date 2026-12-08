import React from "react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import "../i18n";
import i18n from "../i18n";
import App from "../App";
import ErrorBoundary from "../components/ErrorBoundary";
import { FALLBACK_SCHEMES } from "../data/fallbackSchemes";

describe("EVIDENCE 4-step wizard E2E workflow", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    i18n.changeLanguage("en");

    globalThis.fetch = vi.fn(async (url, options) => {
      if (String(url).endsWith("/health")) {
        return {
          ok: true,
          json: async () => ({ status: "ok", ocr_available: true, ocr_languages: ["eng", "mar", "hin"] })
        };
      }
      if (String(url).endsWith("/api/v1/schemes")) {
        return {
          ok: true,
          json: async () => ({ schemes: FALLBACK_SCHEMES })
        };
      }
      if (String(url).endsWith("/api/v1/verify")) {
        const body = JSON.parse(options.body);
        if (body.scheme_id === "mahadbt_ebc_rajarshi_shahu") {
          return {
            ok: true,
            json: async () => ({
              scheme_id: "mahadbt_ebc_rajarshi_shahu",
              scheme_name:
                "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavritti (EBC)",
              source_url: "https://mahadbt.maharashtra.gov.in/",
              scheme_last_verified: "2026-12-01",
              overall_risk: "LOW_RISK",
              critical_count: 0,
              warning_count: 0,
              passed_checks: ["domicile_state", "ifsc_format", "name_match_marksheet_previous"],
              findings: []
            })
          };
        }
        const bankName = body.documents?.bank_passbook?.account_holder_name || "";
        const bankMismatch = bankName.includes("Suresh Tukaram");
        return {
          ok: true,
          json: async () => ({
            scheme_id: "mahadbt_obc_post_matric",
            scheme_name: "Post Matric Scholarship to OBC Students",
            source_url: "https://mahadbt.maharashtra.gov.in/",
            scheme_last_verified: "2026-12-01",
            overall_risk: "HIGH_RISK",
            critical_count: bankMismatch ? 3 : 2,
            warning_count: 0,
            passed_checks: bankMismatch
              ? ["domicile_state", "ifsc_format"]
              : ["domicile_state", "ifsc_format", "name_match_bank_passbook"],
            findings: [
              {
                check: "validity_income_certificate",
                severity: "CRITICAL",
                code: "CERT_EXPIRED",
                meta: { doc_type: "income_certificate", expiry_date: "2026-03-31" }
              },
              {
                check: "presence_caste_validity",
                severity: "CRITICAL",
                code: "MISSING_CONDITIONAL_DOCUMENT",
                meta: { doc_type: "caste_validity", reason: "professional_course" }
              },
              ...(bankMismatch
                ? [
                    {
                      check: "name_match_bank_passbook",
                      severity: "CRITICAL",
                      code: "NAME_CRITICAL_MISMATCH",
                      meta: { doc_type: "bank_passbook", score: 62.5 }
                    }
                  ]
                : [])
            ]
          })
        };
      }
      throw new Error(`Unexpected fetch URL: ${url}`);
    });
  });

  it("runs Demo 1 -> Step 3 review & Aadhaar masking -> Step 4 multilingual switching -> Wipe Session", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("OCR Engine Ready")).toBeInTheDocument();
    });

    // Launch Demo 1
    fireEvent.click(screen.getByText(/Demo 1: High-Risk OBC Application/i));

    // Step 3 shows manual review alert and allows editing Bank Passbook & masking Aadhaar
    expect(screen.getByText(/Human-in-the-Loop OCR Verification/i)).toBeInTheDocument();
    const aadhaarInput = document.getElementById("aadhaar-aadhaar_last4");
    fireEvent.change(aadhaarInput, { target: { value: "9999 8888 1234" } });
    expect(aadhaarInput.value).toBe("XXXX-XXXX-1234");

    const bankInput = document.getElementById("bank_passbook-account_holder_name");
    fireEvent.change(bankInput, { target: { value: "Rahul Suresh Patil" } });

    // Run Pre-Check -> Step 4
    fireEvent.click(screen.getByRole("button", { name: /Run Pre-Check/i }));

    await waitFor(() => {
      expect(screen.getByText(/HIGH RISK — Likely Rejection/i)).toBeInTheDocument();
    });

    // Verify localized finding without raw error keys
    expect(screen.getByText(/expired on 2026-03-31/i)).toBeInTheDocument();
    expect(screen.queryByText(/errors\.CERT_EXPIRED/i)).not.toBeInTheDocument();

    // Switch EN -> मराठी -> हिंदी and verify <html lang> + localized text
    fireEvent.click(screen.getByRole("button", { name: "मराठी" }));
    expect(document.documentElement.lang).toBe("mr");
    expect(screen.getByText(/उच्च जोखीम/i)).toBeInTheDocument();
    expect(screen.queryByText(/errors\./i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "हिंदी" }));
    expect(document.documentElement.lang).toBe("hi");
    expect(screen.getByText(/उच्च जोखिम/i)).toBeInTheDocument();
    expect(screen.queryByText(/errors\./i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(document.documentElement.lang).toBe("en");

    // Wipe Session Data -> returns to Step 1 and keeps storage completely empty
    fireEvent.click(screen.getByRole("button", { name: /Wipe Session Data & Start Over/i }));
    expect(screen.getByText(/Select MahaDBT Scheme & Student Profile/i)).toBeInTheDocument();
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("runs Demo 2 (Clean EBC) -> LOW_RISK and tracks Non-OCR checklist progress", async () => {
    render(<App />);
    fireEvent.click(screen.getByText(/Demo 2: Clean EBC Application/i));
    fireEvent.click(screen.getByRole("button", { name: /Run Pre-Check/i }));

    await waitFor(() => {
      expect(screen.getByText(/LOW RISK — Ready for Submission/i)).toBeInTheDocument();
    });
    expect(screen.getByText("0 / 3")).toBeInTheDocument();

    const boxes = screen.getAllByRole("checkbox");
    expect(boxes).toHaveLength(3);
    boxes.forEach((box) => fireEvent.click(box));
    expect(screen.getByText("3 / 3")).toBeInTheDocument();
  });

  it("renders accessible ErrorBoundary fallback when a child component throws", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const Broken = () => {
      throw new Error("boom");
    };
    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>
    );
    expect(screen.getByRole("alert")).toHaveTextContent(/unexpected server error/i);
    spy.mockRestore();
  });
});
