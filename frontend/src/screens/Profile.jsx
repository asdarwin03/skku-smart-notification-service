import { useState } from "react";

import { ChipGrid } from "../components/common/ChipGrid";
import { Info } from "../components/common/Info";
import { Section } from "../components/common/Section";

export function Profile({ user, sources, tags, onSave }) {
  const [sourceIds, setSourceIds] = useState(user?.subscribed_sources || ["src-sw"]);
  const [selectedTags, setSelectedTags] = useState(user?.subscribed_tags || ["AI"]);
  const toggle = (value, list, setter) => setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  return (
    <div className="stack">
      <Info user={user} />
      <Section title="구독게시판 선택">
        <ChipGrid items={sources} selected={sourceIds} label={(item) => item.name} id={(item) => item.id} onToggle={(id) => toggle(id, sourceIds, setSourceIds)} />
      </Section>
      <Section title="관심태그 선택">
        <ChipGrid items={tags} selected={selectedTags} label={(item) => item} id={(item) => item} onToggle={(id) => toggle(id, selectedTags, setSelectedTags)} />
      </Section>
      <button className="primary sticky-action" onClick={() => onSave(sourceIds, selectedTags)}>완료 - SKKU:SNS 시작하기</button>
    </div>
  );
}
