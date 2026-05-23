const summaryLabels = ["핵심", "대상", "신청기간", "신청", "제출", "지원방법", "참석", "확인", "유의"];

function normalizeSummary(summary = "") {
  return summary
    .replace(/\s+(핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의|할일)\s*:/g, "\n$1:")
    .replace(/^\n/, "");
}

export function parseSummary(summary = "") {
  const rows = normalizeSummary(summary)
    .split("\n")
    .map((line) => line.match(/^(핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의|할일)\s*:\s*(?:\[(.*)\]|(.+))\s*$/))
    .filter(Boolean)
    .map((match) => ({
      label: match[1].trim() === "할일" ? "확인" : match[1].trim(),
      value: (match[2] || match[3] || "").trim()
    }))
    .filter((row) => summaryLabels.includes(row.label) && row.value && row.value !== "해당 없음");
  return rows.length ? rows : [{ label: "핵심", value: summary }];
}
