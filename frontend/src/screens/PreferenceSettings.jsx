import { useState } from "react";

import { request } from "../api";
import { ChipGrid } from "../components/common/ChipGrid";
import { Section } from "../components/common/Section";

export function PreferenceSettings({ user, sources, tags, token, refresh, setMessage }) {
  const [sourceIds, setSourceIds] = useState(user.subscribed_sources);
  const [selectedTags, setSelectedTags] = useState(user.subscribed_tags);
  const toggle = (value, list, setter) => setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);

  async function save() {
    try {
      await request("/settings/subscriptions", { method: "PUT", body: JSON.stringify({ source_ids: sourceIds }) }, token);
      await request("/settings/tags", { method: "PUT", body: JSON.stringify({ tags: selectedTags }) }, token);
      await refresh();
      setMessage("구독게시판 및 관심태그 설정이 저장되었습니다.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <div className="stack">
      <Section title="구독게시판 선택">
        <ChipGrid items={sources} selected={sourceIds} label={(item) => `${item.name} · ${item.college}`} id={(item) => item.id} onToggle={(id) => toggle(id, sourceIds, setSourceIds)} />
      </Section>
      <Section title="관심태그 선택">
        <ChipGrid items={tags} selected={selectedTags} label={(item) => item} id={(item) => item} onToggle={(id) => toggle(id, selectedTags, setSelectedTags)} />
      </Section>
      <button className="primary" onClick={save}>구독게시판 및 관심태그 저장</button>
    </div>
  );
}
