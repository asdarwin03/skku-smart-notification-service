import { Bell, Settings, SlidersHorizontal } from "lucide-react";

import { Info } from "../components/common/Info";

export function MyPage({ user, setScreen }) {
  return (
    <div className="stack">
      <Info user={user} />
      {[
        ["preferences", SlidersHorizontal, "구독게시판 및 관심태그 설정"],
        ["notifications", Bell, "알림 설정"],
        ["appsettings", Settings, "앱 설정"]
      ].map(([id, Icon, label]) => (
        <button className="menu-row" key={id} onClick={() => setScreen(id)}>
          <Icon size={18} />
          {label}
        </button>
      ))}
    </div>
  );
}
