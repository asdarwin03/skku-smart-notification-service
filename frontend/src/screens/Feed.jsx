import { feedFilters } from "../constants/filters";
import { DateRangeFilter } from "../components/notices/DateRangeFilter";
import { NoticeList } from "../components/notices/NoticeList";
import { NoticeUpdateStatus } from "../components/notices/NoticeUpdateStatus";
import { ResultCount } from "../components/notices/ResultCount";

export function Feed({ notices, filter, setFilter, dateFilter, setDateFilter, openDetail, toggleBookmark, crawlStatus, refreshStatus, animatedNoticeIds }) {
  return (
    <div className="stack">
      <NoticeUpdateStatus status={crawlStatus} refreshStatus={refreshStatus} />
      <div className="filter-row">
        {feedFilters.map(([id, label]) => (
          <button key={id} className={`chip ${filter === id ? "sel" : ""}`} onClick={() => setFilter(id)}>
            {label}
          </button>
        ))}
      </div>
      <DateRangeFilter value={dateFilter} onChange={setDateFilter} />
      <ResultCount label={`총 ${notices.length}개`} />
      <NoticeList
        notices={notices}
        openDetail={openDetail}
        toggleBookmark={toggleBookmark}
        empty="현재 조건에 해당하는 공지사항이 없습니다."
        animatedNoticeIds={animatedNoticeIds}
      />
    </div>
  );
}
