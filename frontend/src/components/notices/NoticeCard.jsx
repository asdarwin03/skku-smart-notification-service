import { Bookmark, BookmarkCheck } from "lucide-react";

import { dateLabel, deadlineLabel } from "../../utils/dates";
import { SummaryBlock } from "./SummaryBlock";

export function NoticeCard({ notice, index = 0, isNew = false, openDetail, toggleBookmark }) {
  return (
    <article className={`notice-card ${isNew ? "is-new" : ""}`} style={{ "--stagger": index }} onClick={() => openDetail(notice.id)}>
      <div className="card-top">
        <span className="card-source">{notice.source_name}</span>
        <span className="card-date">게시일 {dateLabel(notice.posted_at)}</span>
        {notice.is_deadline_soon && <b>D-day</b>}
      </div>
      <h2>{notice.title}</h2>
      {notice.ai_summary && <SummaryBlock summary={notice.ai_summary} compact />}
      <div className="tag-row">
        {notice.tags.map((tag) => (
          <span key={tag}>#{tag}</span>
        ))}
      </div>
      <div className="card-bottom">
        <span>{deadlineLabel(notice.deadline)}</span>
        <button
          className="icon-btn"
          onClick={(event) => {
            event.stopPropagation();
            toggleBookmark(notice.id);
          }}
        >
          {notice.is_bookmarked ? <BookmarkCheck size={18} /> : <Bookmark size={18} />}
        </button>
      </div>
    </article>
  );
}
