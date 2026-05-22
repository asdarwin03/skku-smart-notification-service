import { Bell, Bookmark, BookmarkCheck, ChevronLeft, Home, Search, Settings, User, School, SlidersHorizontal, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { request } from "./api";

const defaultNotification = { enabled: true, tag_filters: ["AI"], dnd_start: "23:00", dnd_end: "07:00" };
const defaultDateFilter = { enabled: false, from: "", to: "" };
const tabs = [
  ["feed", Home, "홈"],
  ["search", Search, "검색"],
  ["saved", Bookmark, "저장"],
  ["mypage", User, "마이"]
];
const summaryLabels = ["핵심", "대상", "신청기간", "신청", "제출", "지원방법", "참석", "확인", "유의"];
const feedFilters = [
  ["all", "전체"],
  ["interest", "구독학과+관심태그"],
  ["source-tag-interest", "구독학과 & 관심태그"],
  ["source-interest", "구독학과"],
  ["tag-interest", "관심태그"],
  ["deadline", "마감 임박"],
  ["unread", "읽지 않음"]
];

function fmt(value) {
  return value ? value.replaceAll("-", ".") : "";
}

function deadlineLabel(value) {
  return value ? `마감 ${fmt(value)}` : "마감 없음";
}

function dateLabel(value) {
  return value ? value.replaceAll("-", ".") : "날짜 없음";
}

function dateRangeQuery(value) {
  if (!value.enabled) return "";
  const params = new URLSearchParams();
  if (value.from) params.set("posted_from", value.from);
  if (value.to) params.set("posted_to", value.to);
  return params.toString() ? `&${params.toString()}` : "";
}

function normalizeSummary(summary = "") {
  return summary
    .replace(/\s+(핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의|할일)\s*:/g, "\n$1:")
    .replace(/^\n/, "");
}

function parseSummary(summary = "") {
  const rows = normalizeSummary(summary)
    .split("\n")
    .map((line) => line.match(/^(핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의|할일)\s*:\s*(?:\[(.*)\]|(.+))\s*$/))
    .filter(Boolean)
    .map((match) => ({ label: match[1].trim() === "할일" ? "확인" : match[1].trim(), value: (match[2] || match[3] || "").trim() }))
    .filter((row) => summaryLabels.includes(row.label) && row.value && row.value !== "해당 없음");
  return rows.length ? rows : [{ label: "핵심", value: summary }];
}

function App() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState(null);
  const [screen, setScreenState] = useState("login");
  const [isScreenFading, setIsScreenFading] = useState(false);
  const [previous, setPrevious] = useState("feed");
  const [sources, setSources] = useState([]);
  const [tags, setTags] = useState([]);
  const [notices, setNotices] = useState([]);
  const [saved, setSaved] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [message, setMessage] = useState("");
  const [feedFilter, setFeedFilter] = useState("interest");
  const [feedDateFilter, setFeedDateFilter] = useState(defaultDateFilter);
  const [savedDateFilter, setSavedDateFilter] = useState(defaultDateFilter);
  const [searchDateFilter, setSearchDateFilter] = useState(defaultDateFilter);
  const [crawlStatus, setCrawlStatus] = useState(null);
  const [animatedNoticeIds, setAnimatedNoticeIds] = useState([]);
  const previousNoticeIds = useRef(new Set());
  const previousFeedFilter = useRef(feedFilter);
  const screenTransitionTimer = useRef(null);

  const authed = Boolean(token);

  function setScreen(nextScreen) {
    if (nextScreen === screen) return;
    if (screenTransitionTimer.current) {
      window.clearTimeout(screenTransitionTimer.current);
    }
    setIsScreenFading(true);
    screenTransitionTimer.current = window.setTimeout(() => {
      setScreenState(nextScreen);
      setIsScreenFading(false);
      screenTransitionTimer.current = null;
    }, 180);
  }

  async function loadBase(nextToken = token) {
    const [sourceData, tagData, me] = await Promise.all([
      request("/sources", {}, nextToken),
      request("/tags", {}, nextToken),
      request("/me", {}, nextToken)
    ]);
    setSources(sourceData.items);
    setTags(tagData.items);
    setUser(me);
  }

  async function loadFeed(filter = feedFilter) {
    if (!token) return;
    const data = await request(`/notices?filter=${filter}${dateRangeQuery(feedDateFilter)}`, {}, token);
    const nextIds = new Set(data.items.map((item) => item.id));
    const addedIds = data.items.map((item) => item.id).filter((id) => !previousNoticeIds.current.has(id));
    const sameFilter = previousFeedFilter.current === filter;
    if (sameFilter && previousNoticeIds.current.size > 0 && addedIds.length) {
      setAnimatedNoticeIds(addedIds);
    } else if (!sameFilter) {
      setAnimatedNoticeIds([]);
    }
    previousNoticeIds.current = nextIds;
    previousFeedFilter.current = filter;
    setNotices(data.items);
  }

  async function loadSaved(nextToken = token) {
    const query = dateRangeQuery(savedDateFilter).replace(/^&/, "?");
    const data = await request(`/bookmarks${query}`, {}, nextToken);
    setSaved(data.items);
  }

  async function loadNotifications(nextToken = token) {
    const data = await request("/notifications", {}, nextToken);
    setNotifications(data.items);
  }

  async function loadCrawlStatus(nextToken = token) {
    if (!nextToken) return;
    try {
      const data = await request("/crawl/status", {}, nextToken);
      setCrawlStatus(data);
    } catch (error) {
      setCrawlStatus({ enabled: false, last_error: error.message });
    }
  }

  async function login() {
    try {
      const data = await request("/auth/login", { method: "POST" });
      setToken(data.token);
      setUser(data.user);
      await loadBase(data.token);
      await loadCrawlStatus(data.token);
      await loadNotifications(data.token);
      setScreen(data.is_new_user ? "profile" : "feed");
    } catch (error) {
      setMessage(error.message || "로그인 요청에 실패했습니다. 백엔드 서버가 실행 중인지 확인해주세요.");
    }
  }

  useEffect(() => {
    if (screen === "feed") loadFeed();
    if (screen === "saved") loadSaved();
    if (screen === "notiflist") loadNotifications();
  }, [screen, feedFilter, feedDateFilter, savedDateFilter, token]);

  useEffect(() => {
    if (!animatedNoticeIds.length) return;
    const timer = window.setTimeout(() => setAnimatedNoticeIds([]), 1800);
    return () => window.clearTimeout(timer);
  }, [animatedNoticeIds]);

  useEffect(() => {
    if (!message) return;
    const toastTimer = window.setTimeout(() => setMessage(""), 2000);
    return () => window.clearTimeout(toastTimer);
  }, [message]);

  useEffect(() => {
    return () => {
      if (screenTransitionTimer.current) window.clearTimeout(screenTransitionTimer.current);
    };
  }, []);

  useEffect(() => {
    if (screen !== "feed" || !token) return;
    loadCrawlStatus();
    loadNotifications();
    const timer = window.setInterval(() => {
      loadCrawlStatus();
      loadNotifications();
    }, 15000);
    return () => window.clearInterval(timer);
  }, [screen, token]);

  useEffect(() => {
    if (screen === "results" && query) doSearch(query);
  }, [searchDateFilter]);

  async function refreshHome() {
    await Promise.all([loadCrawlStatus(), loadFeed(), loadNotifications()]);
  }

  async function openDetail(id) {
    const detail = await request(`/notices/${id}`, {}, token);
    setSelected(detail);
    setPrevious(screen);
    setScreen("detail");
  }

  async function toggleBookmark(id = selected?.id) {
    await request(`/notices/${id}/bookmark`, { method: "POST" }, token);
    await loadFeed();
    await loadSaved();
    if (selected?.id === id) setSelected(await request(`/notices/${id}`, {}, token));
    setMessage("공지사항이 저장 상태로 변경되었습니다.");
  }

  async function toggleDeadlineAlert() {
    try {
      await request(`/notices/${selected.id}/deadline-alert`, { method: "POST" }, token);
      setSelected(await request(`/notices/${selected.id}`, {}, token));
      await loadNotifications();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function doSearch(text = query) {
    try {
      const data = await request(`/search?q=${encodeURIComponent(text)}${dateRangeQuery(searchDateFilter)}`, {}, token);
      setResults(data.items);
      setQuery(text);
      setScreen("results");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function saveProfile(sourceIds, selectedTags, notificationSettings = defaultNotification) {
    try {
      const updated = await request(
        "/me/profile",
        { method: "PUT", body: JSON.stringify({ source_ids: sourceIds, tags: selectedTags, notification_settings: notificationSettings }) },
        token
      );
      setUser(updated);
      setMessage("프로필 설정이 완료되었습니다.");
      setScreen("feed");
    } catch (error) {
      setMessage(error.message);
    }
  }

  const shellTitle = useMemo(() => {
    const titles = { feed: "SKKU:SNS", search: "통합 검색", results: "검색 결과", saved: "저장 공지", preferences: "구독학과 및 관심태그 설정", notifications: "알림 설정", notiflist: "알림 목록", mypage: "마이페이지", appsettings: "앱 설정", detail: "공지 상세", profile: "초기 프로필 설정" };
    return titles[screen] || "SKKU:SNS";
  }, [screen]);

  return (
    <div className="page">
      <div className="app-header">
        <div>
          <div className="app-title">SKKU:SNS</div>
          <div className="app-sub">성균관대학교 통합 공지 서비스</div>
        </div>
      </div>
      <main className="phone-frame">
        <div className="phone-notch" />
        <section className="phone-screen">
          {screen !== "login" && (
            <>
              <StatusBar />
              <div className={`topbar-motion ${isScreenFading ? "fade-out" : ""}`} key={`topbar-${screen}`}>
                <TopBar title={shellTitle} screen={screen} showActions={screen !== "profile"} unreadCount={notifications.filter((item) => !item.is_read).length} goBack={() => setScreen(previous)} goSearch={() => setScreen("search")} goNotifications={() => setScreen("notiflist")} />
              </div>
            </>
          )}
          {message && <button className="toast" onClick={() => setMessage("")}>{message}</button>}
          <div className="content">
            <div className="content-stage">
              <div className={`screen-motion ${isScreenFading ? "fade-out" : ""}`} key={screen}>
            {screen === "login" && <Login onLogin={login} />}
            {screen === "profile" && <Profile user={user} sources={sources} tags={tags} onSave={saveProfile} />}
            {screen === "feed" && <Feed notices={notices} filter={feedFilter} setFilter={setFeedFilter} dateFilter={feedDateFilter} setDateFilter={setFeedDateFilter} openDetail={openDetail} toggleBookmark={toggleBookmark} crawlStatus={crawlStatus} refreshStatus={refreshHome} animatedNoticeIds={animatedNoticeIds} />}
            {screen === "detail" && selected && <Detail notice={selected} toggleBookmark={toggleBookmark} toggleDeadlineAlert={toggleDeadlineAlert} />}
            {screen === "search" && <SearchScreen query={query} setQuery={setQuery} tags={tags} doSearch={doSearch} />}
            {screen === "results" && <SearchResults query={query} results={results} dateFilter={searchDateFilter} setDateFilter={setSearchDateFilter} openDetail={openDetail} toggleBookmark={toggleBookmark} setScreen={setScreen} />}
            {screen === "saved" && <SavedScreen notices={saved} dateFilter={savedDateFilter} setDateFilter={setSavedDateFilter} openDetail={openDetail} toggleBookmark={toggleBookmark} />}
            {screen === "preferences" && <PreferenceSettings user={user} sources={sources} tags={tags} token={token} refresh={loadBase} setMessage={setMessage} />}
            {screen === "notifications" && <NotificationSettings user={user} tags={tags} token={token} refresh={loadBase} />}
            {screen === "notiflist" && <NotificationList notifications={notifications} token={token} reload={loadNotifications} openDetail={openDetail} setMessage={setMessage} />}
            {screen === "mypage" && <MyPage user={user} setScreen={setScreen} />}
            {screen === "appsettings" && <AppSettings user={user} token={token} refresh={async () => { await loadBase(); await loadFeed(); }} />}
              </div>
            </div>
          </div>
          {authed && screen !== "profile" && screen !== "login" && <BottomNav current={screen} setScreen={setScreen} />}
        </section>
      </main>
    </div>
  );
}

function StatusBar() {
  return <div className="status-bar"><span>13:23</span><span>LTE 82%</span></div>;
}

function TopBar({ title, screen, showActions = true, unreadCount, goBack, goSearch, goNotifications }) {
  const canBack = screen !== "profile" && !["feed", "search", "saved", "mypage"].includes(screen);
  return (
    <div className="topbar">
      {canBack && <button className="icon-btn" onClick={goBack}><ChevronLeft size={20} /></button>}
      <h1>{title}</h1>
      {showActions && <button className="icon-btn" onClick={goSearch}><Search size={19} /></button>}
      {showActions && <button className="icon-btn" onClick={goNotifications}><Bell size={19} />{unreadCount > 0 && <span className="dot" />}</button>}
    </div>
  );
}

function Login({ onLogin }) {
  return (
    <div className="login">
      <div className="logo"><School size={34} /></div>
      <h2>SKKU:SNS</h2>
      <p>태그 기반 개인화 통합 공지 서비스</p>
      <button className="primary" onClick={onLogin}>시작하기</button>
      <small>로컬 개발 계정으로 개인화 공지 기능을 사용합니다.</small>
    </div>
  );
}

function Profile({ user, sources, tags, onSave }) {
  const [sourceIds, setSourceIds] = useState(user?.subscribed_sources || ["src-sw"]);
  const [selectedTags, setSelectedTags] = useState(user?.subscribed_tags || ["AI"]);
  const toggle = (value, list, setter) => setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  return (
    <div className="stack">
      <Info user={user} />
      <Section title="구독학과 선택">
        <ChipGrid items={sources} selected={sourceIds} label={(item) => item.name} id={(item) => item.id} onToggle={(id) => toggle(id, sourceIds, setSourceIds)} />
      </Section>
      <Section title="관심태그 선택">
        <ChipGrid items={tags} selected={selectedTags} label={(item) => item} id={(item) => item} onToggle={(id) => toggle(id, selectedTags, setSelectedTags)} />
      </Section>
      <button className="primary sticky-action" onClick={() => onSave(sourceIds, selectedTags)}>완료 - SKKU:SNS 시작하기</button>
    </div>
  );
}

function Info({ user }) {
  return <Section title="기본 정보 (자동 입력)">
    {["student_id", "name", "college", "department"].map((key) => <div className="info-row" key={key}><span>{({ student_id: "학번", name: "이름", college: "단과대학", department: "학과" })[key]}</span><b>{user?.[key]}</b></div>)}
  </Section>;
}

function Section({ title, children }) {
  return <section className="section"><h3>{title}</h3>{children}</section>;
}

function ChipGrid({ items, selected, label, id, onToggle }) {
  return <div className="chips">{items.map((item) => <button key={id(item)} className={`chip ${selected.includes(id(item)) ? "sel" : ""}`} onClick={() => onToggle(id(item))}>{label(item)}</button>)}</div>;
}

function Feed({ notices, filter, setFilter, dateFilter, setDateFilter, openDetail, toggleBookmark, crawlStatus, refreshStatus, animatedNoticeIds }) {
  return (
    <div className="stack">
      <NoticeUpdateStatus status={crawlStatus} refreshStatus={refreshStatus} />
      <div className="filter-row">{feedFilters.map(([id, label]) => <button key={id} className={`chip ${filter === id ? "sel" : ""}`} onClick={() => setFilter(id)}>{label}</button>)}</div>
      <DateRangeFilter value={dateFilter} onChange={setDateFilter} />
      <NoticeList notices={notices} openDetail={openDetail} toggleBookmark={toggleBookmark} empty="현재 조건에 해당하는 공지사항이 없습니다." animatedNoticeIds={animatedNoticeIds} />
    </div>
  );
}

function SavedScreen({ notices, dateFilter, setDateFilter, openDetail, toggleBookmark }) {
  return (
    <div className="stack">
      <DateRangeFilter value={dateFilter} onChange={setDateFilter} />
      <NoticeList notices={notices} openDetail={openDetail} toggleBookmark={toggleBookmark} empty="저장한 공지가 없습니다." />
    </div>
  );
}

function DateRangeFilter({ value, onChange }) {
  const update = (patch) => onChange({ ...value, ...patch });
  return (
    <section className={`date-filter ${value.enabled ? "enabled" : ""}`}>
      <label><input type="checkbox" checked={value.enabled} onChange={(event) => update({ enabled: event.target.checked })} />게시일 기간 필터</label>
      <div className="date-filter-fields">
        <input type="date" value={value.from} disabled={!value.enabled} onChange={(event) => update({ from: event.target.value })} aria-label="게시일 시작" />
        <span>부터</span>
        <input type="date" value={value.to} disabled={!value.enabled} onChange={(event) => update({ to: event.target.value })} aria-label="게시일 종료" />
        <span>까지</span>
      </div>
    </section>
  );
}

function NoticeUpdateStatus({ status, refreshStatus }) {
  const running = status?.running;
  const lastResult = status?.last_result;
  const lastRun = status?.last_run_at?.replace("T", " ");
  const countText = lastResult ? `최근 ${lastResult.fetched}개 확인 · ${lastResult.added}개 추가` : "백엔드 시작 후 자동 갱신 대기 중";
  const detail = running
    ? "백그라운드에서 공지를 확인하고 있습니다"
    : status?.last_error
      ? `최근 업데이트 확인 필요: ${status.last_error}`
      : `${countText}${lastRun ? ` · ${lastRun}` : ""}`;
  return (
    <button className={`update-status ${running ? "running" : ""}`} onClick={refreshStatus}>
      <span>공지사항 업데이트</span>
      <b>{detail}</b>
    </button>
  );
}

function NoticeList({ notices, openDetail, toggleBookmark, empty, animatedNoticeIds = [] }) {
  if (!notices.length) return <div className="empty">{empty}</div>;
  return <div className="notice-list">{notices.map((notice, index) => <NoticeCard key={notice.id} notice={notice} index={index} isNew={animatedNoticeIds.includes(notice.id)} openDetail={openDetail} toggleBookmark={toggleBookmark} />)}</div>;
}

function NoticeCard({ notice, index = 0, isNew = false, openDetail, toggleBookmark }) {
  return (
    <article className={`notice-card ${isNew ? "is-new" : ""}`} style={{ "--stagger": index }} onClick={() => openDetail(notice.id)}>
      <div className="card-top"><span className="card-source">{notice.source_name}</span><span className="card-date">게시일 {dateLabel(notice.posted_at)}</span>{notice.is_deadline_soon && <b>D-day</b>}</div>
      <h2>{notice.title}</h2>
      {notice.ai_summary && <SummaryBlock summary={notice.ai_summary} compact />}
      <div className="tag-row">{notice.tags.map((tag) => <span key={tag}>#{tag}</span>)}</div>
      <div className="card-bottom"><span>{deadlineLabel(notice.deadline)}</span><button className="icon-btn" onClick={(event) => { event.stopPropagation(); toggleBookmark(notice.id); }}>{notice.is_bookmarked ? <BookmarkCheck size={18} /> : <Bookmark size={18} />}</button></div>
    </article>
  );
}

function Detail({ notice, toggleBookmark, toggleDeadlineAlert }) {
  return <div className="detail stack">
    <div className="detail-head"><div className="detail-source-row"><span>{notice.source_name}</span><span>게시일 {dateLabel(notice.posted_at)}</span></div><h2>{notice.title}</h2><div className="notice-meta"><span>{deadlineLabel(notice.deadline)}</span></div><div className="tag-row">{notice.tags.map((tag) => <span key={tag}>#{tag}</span>)}</div></div>
    <Section title="AI 요약">{notice.ai_summary ? <SummaryBlock summary={notice.ai_summary} /> : <p>요약 생성 대기 중입니다.</p>}</Section>
    <Section title="원문 내용"><OriginalNoticeContent notice={notice} /><a href={notice.source_url} target="_blank">원문 페이지 열기</a></Section>
    <div className="dual-actions"><button onClick={() => toggleBookmark(notice.id)}>{notice.is_bookmarked ? "저장 해제" : "공지 저장"}</button><button onClick={toggleDeadlineAlert}>{notice.deadline_alert ? "마감 알림 해제" : "마감 알림"}</button></div>
  </div>;
}

function OriginalNoticeContent({ notice }) {
  if (notice.content_html) {
    return <div className="skku-original" dangerouslySetInnerHTML={{ __html: notice.content_html }} />;
  }
  return <p>{notice.content}</p>;
}

function SummaryBlock({ summary, compact = false }) {
  return <div className={`summary-list ${compact ? "compact" : ""}`}>{parseSummary(summary).map((row) => <div className="summary-row" key={row.label}><b>{row.label}</b><span>{row.value}</span></div>)}</div>;
}

function SearchScreen({ query, setQuery, tags, doSearch }) {
  return <div className="stack"><div className="search-box"><Search size={18} /><input value={query} placeholder="검색어를 입력하세요" onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && doSearch()} /></div><button className="primary" onClick={() => doSearch()}>검색</button><Section title="추천 태그"><div className="chips">{tags.map((tag) => <button className="chip" key={tag} onClick={() => doSearch(`#${tag}`)}>#{tag}</button>)}</div></Section><Section title="최근 검색어"><button className="list-row" onClick={() => doSearch("#AI & !장학금")}>#AI & !장학금</button><button className="list-row" onClick={() => doSearch("인턴 | 교환학생")}>인턴 | 교환학생</button></Section></div>;
}

function SearchResults({ query, results, dateFilter, setDateFilter, openDetail, toggleBookmark, setScreen }) {
  return <div className="stack"><div className="result-summary"><span>검색어</span><b>{query}</b><em>{results.length}개 결과</em><button onClick={() => setScreen("search")}>검색 수정</button></div><DateRangeFilter value={dateFilter} onChange={setDateFilter} /><NoticeList notices={results} openDetail={openDetail} toggleBookmark={toggleBookmark} empty="검색 결과가 없습니다." /></div>;
}

function PreferenceSettings({ user, sources, tags, token, refresh, setMessage }) {
  const [sourceIds, setSourceIds] = useState(user.subscribed_sources);
  const [selectedTags, setSelectedTags] = useState(user.subscribed_tags);
  const toggle = (value, list, setter) => setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  async function save() {
    try {
      await request("/settings/subscriptions", { method: "PUT", body: JSON.stringify({ source_ids: sourceIds }) }, token);
      await request("/settings/tags", { method: "PUT", body: JSON.stringify({ tags: selectedTags }) }, token);
      await refresh();
      setMessage("구독학과 및 관심태그 설정이 저장되었습니다.");
    } catch (error) { setMessage(error.message); }
  }
  return <div className="stack"><Section title="구독학과 선택"><ChipGrid items={sources} selected={sourceIds} label={(item) => `${item.name} · ${item.college}`} id={(item) => item.id} onToggle={(id) => toggle(id, sourceIds, setSourceIds)} /></Section><Section title="관심태그 선택"><ChipGrid items={tags} selected={selectedTags} label={(item) => item} id={(item) => item} onToggle={(id) => toggle(id, selectedTags, setSelectedTags)} /></Section><button className="primary" onClick={save}>구독학과 및 관심태그 저장</button></div>;
}

function NotificationSettings({ user, tags, token, refresh }) {
  const [enabled, setEnabled] = useState(user.notification_settings.enabled);
  const [tagFilters, setTagFilters] = useState(user.notification_settings.tag_filters.length ? user.notification_settings.tag_filters : user.subscribed_tags);
  const [dndStart, setDndStart] = useState(user.notification_settings.dnd_start);
  const [dndEnd, setDndEnd] = useState(user.notification_settings.dnd_end);
  const toggleTag = (tag) => setTagFilters(tagFilters.includes(tag) ? tagFilters.filter((item) => item !== tag) : [...tagFilters, tag]);
  return <div className="stack"><Section title="푸시 알림"><label className="toggle-row"><span>신규 공지 알림</span><input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} /></label><p className="muted">선택한 관심태그 공지와 마감 리마인더를 알림 목록에 표시합니다.</p></Section><Section title="알림 관심태그"><ChipGrid items={tags} selected={tagFilters} label={(item) => item} id={(item) => item} onToggle={toggleTag} /></Section><Section title="방해 금지 시간"><div className="time-row"><input type="time" value={dndStart} onChange={(e) => setDndStart(e.target.value)} /><span>부터</span><input type="time" value={dndEnd} onChange={(e) => setDndEnd(e.target.value)} /><span>까지</span></div></Section><button className="primary" onClick={async () => { await request("/settings/notifications", { method: "PUT", body: JSON.stringify({ enabled, tag_filters: tagFilters, dnd_start: dndStart, dnd_end: dndEnd }) }, token); await refresh(); }}>알림 설정 저장</button></div>;
}

function NotificationList({ notifications, token, reload, openDetail, setMessage }) {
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
  return <div className="stack"><div className="notification-actions"><button onClick={() => deleteNotifications("read")}>읽음 삭제</button><button onClick={() => deleteNotifications("all")}>전체 삭제</button></div>{notifications.map((item) => <div role="button" tabIndex={0} className={`notification ${item.is_read ? "" : "unread"} ${removingIds.includes(item.id) ? "is-removing" : ""}`} key={item.id} onClick={() => openNotification(item)} onKeyDown={(event) => { if (event.key === "Enter") openNotification(item); }}><span><b>{item.type === "new_notice" ? "신규 공지" : "마감 리마인더"}</b><small>{item.notice_source_name}</small><strong>{item.notice_title}</strong>{item.notice_deadline && <em>{deadlineLabel(item.notice_deadline)}</em>}</span><i>{item.is_read ? "읽음" : "읽지 않음"}</i><button className="notification-delete" aria-label="알림 삭제" onClick={(event) => dismissNotification(event, item)}><X size={14} /></button></div>)}</div>;
}

function MyPage({ user, setScreen }) {
  return <div className="stack"><Info user={user} />{[["preferences", SlidersHorizontal, "구독학과 및 관심태그 설정"], ["notifications", Bell, "알림 설정"], ["appsettings", Settings, "앱 설정"]].map(([id, Icon, label]) => <button className="menu-row" key={id} onClick={() => setScreen(id)}><Icon size={18} />{label}</button>)}</div>;
}

function AppSettings({ user, token, refresh }) {
  const [showExpired, setShowExpired] = useState(user.app_settings.show_expired);
  return <div className="stack"><Section title="공지 표시"><label className="toggle-row"><span>만료된 공지 표시</span><input type="checkbox" checked={showExpired} onChange={(e) => setShowExpired(e.target.checked)} /></label></Section><button className="primary" onClick={async () => { await request("/settings/app", { method: "PUT", body: JSON.stringify({ show_expired: showExpired }) }, token); await refresh(); }}>앱 설정 저장</button></div>;
}

function BottomNav({ current, setScreen }) {
  return <nav className="bottomnav">{tabs.map(([id, Icon, label]) => <button key={id} className={current === id ? "active" : ""} onClick={() => setScreen(id)}><Icon size={21} /><span>{label}</span></button>)}</nav>;
}

export default App;
