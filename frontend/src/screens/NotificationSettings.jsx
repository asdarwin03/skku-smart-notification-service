import { useState } from "react";

import { request } from "../api";
import { ChipGrid } from "../components/common/ChipGrid";
import { Section } from "../components/common/Section";

export function NotificationSettings({ user, tags, token, refresh }) {
  const [enabled, setEnabled] = useState(user.notification_settings.enabled);
  const [tagFilters, setTagFilters] = useState(user.notification_settings.tag_filters.length ? user.notification_settings.tag_filters : user.subscribed_tags);
  const [dndStart, setDndStart] = useState(user.notification_settings.dnd_start);
  const [dndEnd, setDndEnd] = useState(user.notification_settings.dnd_end);
  const toggleTag = (tag) => setTagFilters(tagFilters.includes(tag) ? tagFilters.filter((item) => item !== tag) : [...tagFilters, tag]);

  async function save() {
    await request(
      "/settings/notifications",
      { method: "PUT", body: JSON.stringify({ enabled, tag_filters: tagFilters, dnd_start: dndStart, dnd_end: dndEnd }) },
      token
    );
    await refresh();
  }

  return (
    <div className="stack">
      <Section title="푸시 알림">
        <label className="toggle-row">
          <span>신규 공지 알림</span>
          <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
        </label>
        <p className="muted">선택한 관심태그 공지와 마감 리마인더를 알림 목록에 표시합니다.</p>
      </Section>
      <Section title="알림 관심태그">
        <ChipGrid items={tags} selected={tagFilters} label={(item) => item} id={(item) => item} onToggle={toggleTag} />
      </Section>
      <Section title="방해 금지 시간">
        <div className="time-row">
          <input type="time" value={dndStart} onChange={(e) => setDndStart(e.target.value)} />
          <span>부터</span>
          <input type="time" value={dndEnd} onChange={(e) => setDndEnd(e.target.value)} />
          <span>까지</span>
        </div>
      </Section>
      <button className="primary" onClick={save}>알림 설정 저장</button>
    </div>
  );
}
