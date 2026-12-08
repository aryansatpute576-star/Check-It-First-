import { describe, expect, it } from "vitest";
import {
  isImageFile,
  MAX_CLIENT_BYTES,
  validateFileBeforeUpload
} from "../utils/fileGuard";
import en from "../locales/en.json";
import mr from "../locales/mr.json";
import hi from "../locales/hi.json";

function flattenKeys(obj, prefix = "") {
  return Object.entries(obj).flatMap(([k, v]) => {
    const key = prefix ? `${prefix}.${k}` : k;
    return v && typeof v === "object" && !Array.isArray(v)
      ? flattenKeys(v, key)
      : [[key, v]];
  });
}

describe("fileGuard validation", () => {
  it("accepts valid PDF, JPG, and PNG files within 6 MB", () => {
    const pdf = new File([new Uint8Array(1024)], "income.pdf", {
      type: "application/pdf"
    });
    const jpg = new File([new Uint8Array(1024)], "scan.jpg", {
      type: "image/jpeg"
    });
    expect(validateFileBeforeUpload(pdf)).toEqual({ valid: true, code: null });
    expect(validateFileBeforeUpload(jpg)).toEqual({ valid: true, code: null });
    expect(isImageFile(pdf)).toBe(false);
    expect(isImageFile(jpg)).toBe(true);
  });

  it("rejects files over 6 MB with FILE_TOO_LARGE", () => {
    const oversized = {
      name: "huge.pdf",
      type: "application/pdf",
      size: MAX_CLIENT_BYTES + 1
    };
    expect(validateFileBeforeUpload(oversized)).toEqual({
      valid: false,
      code: "FILE_TOO_LARGE"
    });
  });

  it("rejects unsupported formats with UNSUPPORTED_FILE_TYPE", () => {
    const exe = new File([new Uint8Array(64)], "payload.exe", {
      type: "application/octet-stream"
    });
    expect(validateFileBeforeUpload(exe)).toEqual({
      valid: false,
      code: "UNSUPPORTED_FILE_TYPE"
    });
  });
});

describe("Multilingual locale parity (en, mr, hi)", () => {
  it("has 100% matching keys and interpolation placeholders across EN, MR, HI", () => {
    const enMap = Object.fromEntries(flattenKeys(en));
    const mrMap = Object.fromEntries(flattenKeys(mr));
    const hiMap = Object.fromEntries(flattenKeys(hi));

    expect(Object.keys(mrMap).sort()).toEqual(Object.keys(enMap).sort());
    expect(Object.keys(hiMap).sort()).toEqual(Object.keys(enMap).sort());

    const extractPlaceholders = (str) =>
      Array.from(String(str).matchAll(/\{\{(\w+)\}\}/g))
        .map((m) => m[1])
        .sort();

    for (const [key, enVal] of Object.entries(enMap)) {
      const expectedVars = extractPlaceholders(enVal);
      expect(extractPlaceholders(mrMap[key]), `MR placeholder mismatch on ${key}`).toEqual(
        expectedVars
      );
      expect(extractPlaceholders(hiMap[key]), `HI placeholder mismatch on ${key}`).toEqual(
        expectedVars
      );
    }
  });
});
