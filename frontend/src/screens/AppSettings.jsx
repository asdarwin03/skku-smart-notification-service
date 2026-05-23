import { useState } from "react";

import { request } from "../api";
import { Section } from "../components/common/Section";

export function AppSettings({ user, token, refresh }) {
  const [showExpired, setShowExpired] = useState(user.app_settings.show_expired);

  async function save() {
    await request("/settings/app", { method: "PUT", body: JSON.stringify({ show_expired: showExpired }) }, token);
    await refresh();
  }

  return (
    <div className="stack">
      <Section title="공지 표시">
        <label className="toggle-row">
          <span>만료된 공지 표시</span>
          <input type="checkbox" checked={showExpired} onChange={(e) => setShowExpired(e.target.checked)} />
        </label>
      </Section>
      <button className="primary" onClick={save}>앱 설정 저장</button>
    </div>
  );
}
