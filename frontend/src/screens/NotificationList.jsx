import { useState } from "react";
import { X } from "lucide-react";

import { request } from "../api";
import { deadlineLabel } from "../utils/dates";

export function NotificationList({ notifications, token, reload, openDetail, setMessage }) {
  const [removingIds, setRemovingIds] = useState([]);
  if (!notifications.length) return <div className="empty">알림이 없습니다.</div>;

  async function openNotification(item) {
    await request(`/notifications/${item.id}/read`, { method: "POST" }, token);
    await reload();
    await openDetail(item.notice_id);
  }

  async function dismissNotification(event, item) {
    event.stopPropagation();
    setRemovingIds((ids) => ids.includes(item.id) ? ids : [...ids, item.id]);
    window.setTimeout(async () => {
      try {
        await request(`/notifications/${item.id}`, { method: "DELETE" }, token);
        await reload();
        setMessage("알림을 삭제했습니다.");
      } catch (error) {
        setMessage(error.message);
      } finally {
        setRemovingIds((ids) => ids.filter((id) => id !== item.id));
      }
    }, 260);
  }

  async function deleteNotifications(scope) {
    const targets = scope === "read" ? notifications.filter((item) => item.is_read) : notifications;
    if (!targets.length) {
      setMessage(scope === "read" ? "삭제할 읽음 알림이 없습니다." : "삭제할 알림이 없습니다.");
      return;
    }
    setRemovingIds((ids) => [...new Set([...ids, ...targets.map((item) => item.id)])]);
    window.setTimeout(async () => {
      try {
        await request(`/notifications?scope=${scope}`, { method: "DELETE" }, token);
        await reload();
        setMessage(scope === "read" ? "읽음 알림을 삭제했습니다." : "모든 알림을 삭제했습니다.");
      } catch (error) {
        setMessage(error.message);
      } finally {
        setRemovingIds((ids) => ids.filter((id) => !targets.some((item) => item.id === id)));
      }
    }, 260);
  }

  return (
    <div className="stack">
      <div className="notification-actions">
        <button onClick={() => deleteNotifications("read")}>읽음 삭제</button>
        <button onClick={() => deleteNotifications("all")}>전체 삭제</button>
      </div>
      {notifications.map((item) => (
        <div
          role="button"
          tabIndex={0}
          className={`notification ${item.is_read ? "" : "unread"} ${removingIds.includes(item.id) ? "is-removing" : ""}`}
          key={item.id}
          onClick={() => openNotification(item)}
          onKeyDown={(event) => {
            if (event.key === "Enter") openNotification(item);
          }}
        >
          <span>
            <b>{item.type === "new_notice" ? "신규 공지" : "마감 리마인더"}</b>
            <small>{item.notice_source_name}</small>
            <strong>{item.notice_title}</strong>
            {item.notice_deadline && <em>{deadlineLabel(item.notice_deadline)}</em>}
          </span>
          <i>{item.is_read ? "읽음" : "읽지 않음"}</i>
          <button className="notification-delete" aria-label="알림 삭제" onClick={(event) => dismissNotification(event, item)}>
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
