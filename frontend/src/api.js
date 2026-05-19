const API_BASE = "/api";

export async function request(path, options = {}, token = "") {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "요청 처리에 실패했습니다." }));
    throw new Error(error.detail || "요청 처리에 실패했습니다.");
  }
  return response.json();
}
