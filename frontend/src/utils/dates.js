export function fmt(value) {
  return value ? value.replaceAll("-", ".") : "";
}

export function deadlineLabel(value) {
  return value ? `마감 ${fmt(value)}` : "마감 없음";
}

export function dateLabel(value) {
  return value ? value.replaceAll("-", ".") : "날짜 없음";
}

export function dateRangeQuery(value) {
  if (!value.enabled) return "";
  const params = new URLSearchParams();
  if (value.from) params.set("posted_from", value.from);
  if (value.to) params.set("posted_to", value.to);
  return params.toString() ? `&${params.toString()}` : "";
}
