import { NoticeCard } from "./NoticeCard";

export function NoticeList({ notices, openDetail, toggleBookmark, empty, animatedNoticeIds = [] }) {
  if (!notices.length) return <div className="empty">{empty}</div>;
  return (
    <div className="notice-list">
      {notices.map((notice, index) => (
        <NoticeCard
          key={notice.id}
          notice={notice}
          index={index}
          isNew={animatedNoticeIds.includes(notice.id)}
          openDetail={openDetail}
          toggleBookmark={toggleBookmark}
        />
      ))}
    </div>
  );
}
