import imageCompression from "browser-image-compression";

export const MAX_CLIENT_BYTES = 6 * 1024 * 1024;
export const MAHADBT_TARGET_MB = 0.23; // < 250 KB target for MahaDBT portal uploads
export const ALLOWED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png"];
export const ALLOWED_MIME_TYPES = ["application/pdf", "image/jpeg", "image/png"];

export function validateFileBeforeUpload(file) {
  if (!file) {
    return { valid: false, code: "CORRUPTED_FILE" };
  }
  const lowerName = (file.name || "").toLowerCase();
  const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
  const hasValidMime = ALLOWED_MIME_TYPES.includes(file.type);
  if (!hasValidExt && !hasValidMime) {
    return { valid: false, code: "UNSUPPORTED_FILE_TYPE" };
  }
  if (file.size > MAX_CLIENT_BYTES) {
    return { valid: false, code: "FILE_TOO_LARGE" };
  }
  return { valid: true, code: null };
}

export function isImageFile(file) {
  if (!file) return false;
  const lower = (file.name || "").toLowerCase();
  return (
    file.type === "image/jpeg" ||
    file.type === "image/png" ||
    lower.endsWith(".jpg") ||
    lower.endsWith(".jpeg") ||
    lower.endsWith(".png")
  );
}

/**
 * Compress smartphone photos for OCR while preserving readability,
 * and generate a <250 KB MahaDBT portal-ready version for download.
 */
export async function prepareImageForUpload(file) {
  if (!isImageFile(file)) {
    return { ocrFile: file, portalReadyFile: null };
  }

  // OCR copy: high clarity under 1.5 MB
  const ocrFile = await imageCompression(file, {
    maxSizeMB: 1.5,
    maxWidthOrHeight: 1800,
    useWebWorker: true
  });

  // MahaDBT portal copy: strictly under 250 KB
  const portalReadyFile = await imageCompression(file, {
    maxSizeMB: MAHADBT_TARGET_MB,
    maxWidthOrHeight: 1200,
    useWebWorker: true,
    fileType: "image/jpeg"
  });

  return { ocrFile, portalReadyFile };
}

export function triggerBlobDownload(blobOrFile, filename) {
  const url = URL.createObjectURL(blobOrFile);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
