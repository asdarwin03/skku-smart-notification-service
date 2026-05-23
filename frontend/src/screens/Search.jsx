import { Search } from "lucide-react";

import { Section } from "../components/common/Section";

export function SearchScreen({ query, setQuery, tags, doSearch }) {
  return (
    <div className="stack">
      <div className="search-box">
        <Search size={18} />
        <input value={query} placeholder="검색어를 입력하세요" onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && doSearch()} />
      </div>
      <button className="primary" onClick={() => doSearch()}>검색</button>
      <Section title="추천 태그">
        <div className="chips">
          {tags.map((tag) => (
            <button className="chip" key={tag} onClick={() => doSearch(`#${tag}`)}>#{tag}</button>
          ))}
        </div>
      </Section>
      <Section title="최근 검색어">
        <button className="list-row" onClick={() => doSearch("#AI & !장학금")}>#AI & !장학금</button>
        <button className="list-row" onClick={() => doSearch("인턴 | 교환학생")}>인턴 | 교환학생</button>
      </Section>
    </div>
  );
}
