import { Bell, ChevronLeft, Search } from "lucide-react";

export function TopBar({ title, screen, showActions = true, unreadCount, goBack, goSearch, goNotifications }) {
  const canBack = screen !== "profile" && !["feed", "search", "saved", "mypage"].includes(screen);
  return (
    <div className="topbar">
      {canBack && (
        <button className="icon-btn" onClick={goBack}>
          <ChevronLeft size={20} />
        </button>
      )}
      <h1>{title}</h1>
      {showActions && (
        <button className="icon-btn" onClick={goSearch}>
          <Search size={19} />
        </button>
      )}
      {showActions && (
        <button className="icon-btn" onClick={goNotifications}>
          <Bell size={19} />
          {unreadCount > 0 && <span className="dot" />}
        </button>
      )}
    </div>
  );
}
