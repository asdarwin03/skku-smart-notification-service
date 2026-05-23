import { Section } from "../components/common/Section";
import { OriginalNoticeContent } from "../components/notices/OriginalNoticeContent";
import { SummaryBlock } from "../components/notices/SummaryBlock";
import { dateLabel, deadlineLabel } from "../utils/dates";

export function Detail({ notice, toggleBookmark, toggleDeadlineAlert }) {
  return (
    <div className="detail stack">
      <div className="detail-head">
        <div className="detail-source-row">
          <span>{notice.source_name}</span>
          <span>게시일 {dateLabel(notice.posted_at)}</span>
        </div>
        <h2>{notice.title}</h2>
        <div className="notice-meta">
          <span>{deadlineLabel(notice.deadline)}</span>
        </div>
        <div className="tag-row">
          {notice.tags.map((tag) => (
            <span key={tag}>#{tag}</span>
          ))}
        </div>
      </div>
      <Section title="AI 요약">{notice.ai_summary ? <SummaryBlock summary={notice.ai_summary} /> : <p>요약 생성 대기 중입니다.</p>}</Section>
      <Section title="원문 내용">
        <OriginalNoticeContent notice={notice} />
        <a href={notice.source_url} target="_blank">원문 페이지 열기</a>
      </Section>
      <div className="dual-actions">
        <button onClick={() => toggleBookmark(notice.id)}>{notice.is_bookmarked ? "저장 해제" : "공지 저장"}</button>
        <button onClick={toggleDeadlineAlert}>{notice.deadline_alert ? "마감 알림 해제" : "마감 알림"}</button>
      </div>
    </div>
  );
}
