const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export function getToken() {
  return localStorage.getItem("token");
}

function errorMessage(body, status) {
  const error = body?.error || body?.detail?.error;
  if (error) return error.message || error.code;
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) return body.detail.map((item) => item.msg).join("; ");
  return `Request failed (${status})`;
}

export async function api(path, { method = "GET", body, form = false } = {}) {
  const headers = {};
  let requestBody;

  if (form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    const params = new URLSearchParams();
    Object.entries(body || {}).forEach(([key, value]) => params.append(key, String(value)));
    requestBody = params.toString();
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    requestBody = JSON.stringify(body);
  }

  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: requestBody,
    });
  } catch {
    throw new Error("Cannot reach FarmLink API. Check that the FastAPI server is running.");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    // empty response / HTTP 204
  }

  if (response.status === 401) {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
  }

  if (!response.ok) throw new Error(errorMessage(data, response.status));
  return data;
}
