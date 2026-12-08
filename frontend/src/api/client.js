const RAW_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
export const API_BASE_URL = RAW_BASE.replace(/\/+$/, "");

async function parseErrorResponse(res) {
  let code = "NETWORK_ERROR";
  try {
    const data = await res.json();
    if (data?.code) {
      code = data.code;
    } else if (data?.detail?.code) {
      code = data.detail.code;
    }
  } catch {
    if (res.status === 413) code = "FILE_TOO_LARGE";
    else if (res.status === 429) code = "RATE_LIMITED";
  }
  const err = new Error(code);
  err.code = code;
  err.status = res.status;
  return err;
}

export async function pingHealth() {
  const res = await fetch(`${API_BASE_URL}/health`, { method: "GET" });
  if (!res.ok) throw await parseErrorResponse(res);
  return res.json();
}

export async function fetchSchemes() {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes`, { method: "GET" });
  if (!res.ok) throw await parseErrorResponse(res);
  return res.json();
}

export async function extractDocument(docType, file) {
  const form = new FormData();
  form.append("doc_type", docType);
  form.append("file", file);

  const res = await fetch(`${API_BASE_URL}/api/v1/extract`, {
    method: "POST",
    body: form
  });
  if (!res.ok) throw await parseErrorResponse(res);
  return res.json();
}

export async function verifyApplication(payload) {
  const res = await fetch(`${API_BASE_URL}/api/v1/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw await parseErrorResponse(res);
  return res.json();
}
