const baseUrl = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
let reviewerCode = "";

export function setReviewerCode(code) {
  reviewerCode = code;
}

export async function requestApi(path, { method = "GET", body, responseType = "json", headers } = {}) {
  let response;
  try {
    response = await fetch(`${baseUrl}/api/v1${path}`, {
      method,
      headers: {
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        ...(reviewerCode ? { "X-APM-Demo-Key": reviewerCode } : {}),
        ...headers,
      },
      ...(body === undefined ? {} : {
        body: JSON.stringify(body),
      }),
    });
  } catch {
    throw new Error("Koneksi ke layanan APM gagal. Periksa jaringan dan coba lagi.");
  }
  if (response.ok && responseType === "blob") return response.blob();
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const error = new Error(data?.detail || data?.error?.message || "Layanan APM tidak dapat dihubungi. Coba lagi.");
    error.status = response.status;
    error.code = data?.code;
    if (error.code === "demo_access_required" && path !== "/access") {
      setReviewerCode("");
      window.dispatchEvent(new Event("apm:reviewer-access-required"));
    }
    throw error;
  }
  return data;
}

export function createOrderId() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
}
