import { DateRangeFilter } from "../components/notices/DateRangeFilter";
import { NoticeList } from "../components/notices/NoticeList";
import { ResultCount } from "../components/notices/ResultCount";

export function SavedScreen({ notices, dateFilter, setDateFilter, openDetail, toggleBookmark }) {
  return (
    <div className="stack">
      <DateRangeFilter value={dateFilter} onChange={setDateFilter} />
      <ResultCount label={`총 ${notices.length}개`} />
      <NoticeList notices={notices} openDetail={openDetail} toggleBookmark={toggleBookmark} empty="저장한 공지가 없습니다." />
    </div>
  );
}
