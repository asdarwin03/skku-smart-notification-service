const API_BASES = ["/api", "http://127.0.0.1:8001/api"];

export async function request(path, options = {}, token = "") {
  let lastError;
  for (const base of API_BASES) {
    try {
      const response = await fetch(`${base}${path}`, {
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
    } catch (error) {
      lastError = error;
      if (base === API_BASES[API_BASES.length - 1]) break;
    }
  }
  throw new Error(lastError?.message || "요청 처리에 실패했습니다.");
}
