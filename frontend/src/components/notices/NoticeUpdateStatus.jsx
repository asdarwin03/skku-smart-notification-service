export function NoticeUpdateStatus({ status, refreshStatus }) {
  const running = status?.running;
  const lastResult = status?.last_result;
  const lastRun = status?.last_run_at?.replace("T", " ");
  const countText = lastResult ? `최근 ${lastResult.fetched}개 확인 · ${lastResult.added}개 추가` : "백엔드 시작 후 자동 갱신 대기 중";
  const detail = running
    ? "백그라운드에서 공지를 확인하고 있습니다"
    : status?.last_error
      ? `최근 업데이트 확인 필요: ${status.last_error}`
      : `${countText}${lastRun ? ` · ${lastRun}` : ""}`;
  return (
    <button className={`update-status ${running ? "running" : ""}`} onClick={refreshStatus}>
      <span>공지사항 업데이트</span>
      <b>{detail}</b>
    </button>
  );
}
