export function DateRangeFilter({ value, onChange }) {
  const update = (patch) => onChange({ ...value, ...patch });
  return (
    <section className={`date-filter ${value.enabled ? "enabled" : ""}`}>
      <label>
        <input type="checkbox" checked={value.enabled} onChange={(event) => update({ enabled: event.target.checked })} />
        게시일 기간 필터
      </label>
      <div className="date-filter-fields">
        <input type="date" value={value.from} disabled={!value.enabled} onChange={(event) => update({ from: event.target.value })} aria-label="게시일 시작" />
        <span>부터</span>
        <input type="date" value={value.to} disabled={!value.enabled} onChange={(event) => update({ to: event.target.value })} aria-label="게시일 종료" />
        <span>까지</span>
      </div>
    </section>
  );
}
