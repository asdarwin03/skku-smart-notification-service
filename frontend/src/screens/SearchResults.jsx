import { DateRangeFilter } from "../components/notices/DateRangeFilter";
import { NoticeList } from "../components/notices/NoticeList";

export function SearchResults({ query, results, dateFilter, setDateFilter, openDetail, toggleBookmark, setScreen }) {
  return (
    <div className="stack">
      <div className="result-summary">
        <span>검색어</span>
        <b>{query}</b>
        <em>{results.length}개 결과</em>
        <button onClick={() => setScreen("search")}>검색 수정</button>
      </div>
      <DateRangeFilter value={dateFilter} onChange={setDateFilter} />
      <NoticeList notices={results} openDetail={openDetail} toggleBookmark={toggleBookmark} empty="검색 결과가 없습니다." />
    </div>
  );
}
