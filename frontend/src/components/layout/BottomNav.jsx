import { Bookmark, Home, Search, User } from "lucide-react";

const tabs = [
  ["feed", Home, "홈"],
  ["search", Search, "검색"],
  ["saved", Bookmark, "저장"],
  ["mypage", User, "마이"]
];

export function BottomNav({ current, setScreen }) {
  return (
    <nav className="bottomnav">
      {tabs.map(([id, Icon, label]) => (
        <button key={id} className={current === id ? "active" : ""} onClick={() => setScreen(id)}>
          <Icon size={21} />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  );
}
