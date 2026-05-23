import { parseSummary } from "../../utils/summary";

export function SummaryBlock({ summary, compact = false }) {
  return (
    <div className={`summary-list ${compact ? "compact" : ""}`}>
      {parseSummary(summary).map((row) => (
        <div className="summary-row" key={row.label}>
          <b>{row.label}</b>
          <span>{row.value}</span>
        </div>
      ))}
    </div>
  );
}
