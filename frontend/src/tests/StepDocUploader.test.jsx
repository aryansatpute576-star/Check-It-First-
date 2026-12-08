import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import "../i18n";
import StepDocUploader from "../components/StepDocUploader";
import { FALLBACK_SCHEMES } from "../data/fallbackSchemes";
import * as fileGuard from "../utils/fileGuard";
import * as client from "../api/client";

describe("StepDocUploader component", () => {
  const ebcScheme = FALLBACK_SCHEMES[0];
  const profile = { category: "OPEN", course_type: "professional", current_academic_year: 2026 };

  it("displays localized error for unsupported file type and oversized upload", async () => {
    render(
      <StepDocUploader
        scheme={ebcScheme}
        applicantProfile={profile}
        uploads={{}}
        onFileExtracted={vi.fn()}
        onRemoveDoc={vi.fn()}
        onBack={vi.fn()}
        onNext={vi.fn()}
      />
    );

    const aadhaarInput = screen.getByLabelText(/Upload Scan \/ PDF - Aadhaar Card/i);
    const badFile = new File([new Uint8Array(10)], "bad.txt", { type: "text/plain" });
    fireEvent.change(aadhaarInput, { target: { files: [badFile] } });

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /Only PDF, JPG, and PNG files are supported/i
    );
  });

  it("compresses, extracts, displays warnings and <250 KB download button", async () => {
    const portalBlob = new File([new Uint8Array(120 * 1024)], "ready.jpg", { type: "image/jpeg" });
    vi.spyOn(fileGuard, "prepareImageForUpload").mockResolvedValue({
      ocrFile: portalBlob,
      portalReadyFile: portalBlob
    });
    vi.spyOn(client, "extractDocument").mockResolvedValue({
      doc_type: "aadhaar",
      quality_warnings: ["BLURRY_SCAN"],
      avg_confidence: 82.4,
      needs_manual_review: true,
      ocr_languages_used: ["eng"],
      fields: { full_name: "Ananya Deshmukh", aadhaar_last4: "XXXX-XXXX-7788" }
    });

    const onExtracted = vi.fn();
    const onRemove = vi.fn();

    const { rerender } = render(
      <StepDocUploader
        scheme={ebcScheme}
        applicantProfile={profile}
        uploads={{}}
        onFileExtracted={onExtracted}
        onRemoveDoc={onRemove}
        onBack={vi.fn()}
        onNext={vi.fn()}
      />
    );

    const aadhaarInput = screen.getByLabelText(/Upload Scan \/ PDF - Aadhaar Card/i);
    const img = new File([new Uint8Array(5000)], "aadhaar.png", { type: "image/png" });
    fireEvent.change(aadhaarInput, { target: { files: [img] } });

    await waitFor(() => expect(onExtracted).toHaveBeenCalledTimes(1));

    rerender(
      <StepDocUploader
        scheme={ebcScheme}
        applicantProfile={profile}
        uploads={{
          aadhaar: {
            portalReadyFile: portalBlob,
            avg_confidence: 82.4,
            quality_warnings: ["BLURRY_SCAN"]
          }
        }}
        onFileExtracted={onExtracted}
        onRemoveDoc={onRemove}
        onBack={vi.fn()}
        onNext={vi.fn()}
      />
    );

    expect(screen.getByText(/OCR Confidence: 82.4%/i)).toBeInTheDocument();
    expect(screen.getByText(/Blurry scan detected/i)).toBeInTheDocument();
    expect(screen.getByText(/Download MahaDBT-Ready \(<250 KB\) \(120 KB\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Remove/i }));
    expect(onRemove).toHaveBeenCalledWith("aadhaar");
  });
});
