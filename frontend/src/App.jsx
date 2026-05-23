import { useEffect, useMemo, useRef, useState } from "react";

import { request } from "./api";
import { BottomNav } from "./components/layout/BottomNav";
import { StatusBar } from "./components/layout/StatusBar";
import { TopBar } from "./components/layout/TopBar";
import { defaultDateFilter, defaultNotification, screenTitles } from "./constants/defaults";
import { AppSettings } from "./screens/AppSettings";
import { Detail } from "./screens/Detail";
import { Feed } from "./screens/Feed";
import { Login } from "./screens/Login";
import { MyPage } from "./screens/MyPage";
import { NotificationList } from "./screens/NotificationList";
import { NotificationSettings } from "./screens/NotificationSettings";
import { PreferenceSettings } from "./screens/PreferenceSettings";
import { Profile } from "./screens/Profile";
import { SavedScreen } from "./screens/Saved";
import { SearchScreen } from "./screens/Search";
import { SearchResults } from "./screens/SearchResults";
import { dateRangeQuery } from "./utils/dates";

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
  const [isToastFading, setIsToastFading] = useState(false);
  const [feedFilter, setFeedFilter] = useState("interest");
  const [feedDateFilter, setFeedDateFilter] = useState(defaultDateFilter);
  const [savedDateFilter, setSavedDateFilter] = useState(defaultDateFilter);
  const [searchDateFilter, setSearchDateFilter] = useState(defaultDateFilter);
  const [crawlStatus, setCrawlStatus] = useState(null);
  const [animatedNoticeIds, setAnimatedNoticeIds] = useState([]);
  const previousNoticeIds = useRef(new Set());
  const previousFeedFilter = useRef(feedFilter);
  const screenTransitionTimer = useRef(null);
  const toastTimer = useRef(null);

  const authed = Boolean(token);
  const shellTitle = useMemo(() => screenTitles[screen] || "SKKU:SNS", [screen]);

  function setScreen(nextScreen) {
    if (nextScreen === screen) return;
    if (screenTransitionTimer.current) {
      window.clearTimeout(screenTransitionTimer.current);
      screenTransitionTimer.current = null;
    }
    setIsScreenFading(true);
    screenTransitionTimer.current = window.setTimeout(() => {
      setScreenState(nextScreen);
      setIsScreenFading(false);
      screenTransitionTimer.current = null;
    }, 180);
  }

  function showMessage(nextMessage) {
    if (toastTimer.current) {
      window.clearTimeout(toastTimer.current);
      toastTimer.current = null;
    }
    setMessage(nextMessage);
    setIsToastFading(false);
  }

  function dismissMessage() {
    if (!message) return;
    if (toastTimer.current) {
      window.clearTimeout(toastTimer.current);
      toastTimer.current = null;
    }
    setIsToastFading(true);
    toastTimer.current = window.setTimeout(() => {
      setMessage("");
      setIsToastFading(false);
      toastTimer.current = null;
    }, 260);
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
    const queryString = dateRangeQuery(savedDateFilter).replace(/^&/, "?");
    const data = await request(`/bookmarks${queryString}`, {}, nextToken);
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
      showMessage(error.message || "로그인 요청에 실패했습니다. 백엔드 서버가 실행 중인지 확인해주세요.");
    }
  }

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
    showMessage("공지사항이 저장 상태로 변경되었습니다.");
  }

  async function toggleDeadlineAlert() {
    try {
      await request(`/notices/${selected.id}/deadline-alert`, { method: "POST" }, token);
      setSelected(await request(`/notices/${selected.id}`, {}, token));
      await loadNotifications();
    } catch (error) {
      showMessage(error.message);
    }
  }

  async function doSearch(text = query) {
    try {
      const data = await request(`/search?q=${encodeURIComponent(text)}${dateRangeQuery(searchDateFilter)}`, {}, token);
      setResults(data.items);
      setQuery(text);
      setScreen("results");
    } catch (error) {
      showMessage(error.message);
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
      showMessage("프로필 설정이 완료되었습니다.");
      setScreen("feed");
    } catch (error) {
      showMessage(error.message);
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
    toastTimer.current = window.setTimeout(() => {
      setIsToastFading(true);
      toastTimer.current = window.setTimeout(() => {
        setMessage("");
        setIsToastFading(false);
        toastTimer.current = null;
      }, 260);
    }, 2000);
    return () => {
      if (toastTimer.current) {
        window.clearTimeout(toastTimer.current);
        toastTimer.current = null;
      }
    };
  }, [message]);

  useEffect(() => {
    return () => {
      if (screenTransitionTimer.current) window.clearTimeout(screenTransitionTimer.current);
      if (toastTimer.current) window.clearTimeout(toastTimer.current);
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
                <TopBar
                  title={shellTitle}
                  screen={screen}
                  showActions={screen !== "profile"}
                  unreadCount={notifications.filter((item) => !item.is_read).length}
                  goBack={() => setScreen(previous)}
                  goSearch={() => setScreen("search")}
                  goNotifications={() => setScreen("notiflist")}
                />
              </div>
            </>
          )}
          {message && <button className={`toast ${isToastFading ? "fade-out" : ""}`} onClick={dismissMessage}>{message}</button>}
          <div className="content">
            <div className="content-stage">
              <div className={`screen-motion ${isScreenFading ? "fade-out" : ""}`} key={screen}>
                {screen === "login" && <Login onLogin={login} />}
                {screen === "profile" && <Profile user={user} sources={sources} tags={tags} onSave={saveProfile} />}
                {screen === "feed" && (
                  <Feed
                    notices={notices}
                    filter={feedFilter}
                    setFilter={setFeedFilter}
                    dateFilter={feedDateFilter}
                    setDateFilter={setFeedDateFilter}
                    openDetail={openDetail}
                    toggleBookmark={toggleBookmark}
                    crawlStatus={crawlStatus}
                    refreshStatus={refreshHome}
                    animatedNoticeIds={animatedNoticeIds}
                  />
                )}
                {screen === "detail" && selected && <Detail notice={selected} toggleBookmark={toggleBookmark} toggleDeadlineAlert={toggleDeadlineAlert} />}
                {screen === "search" && <SearchScreen query={query} setQuery={setQuery} tags={tags} doSearch={doSearch} />}
                {screen === "results" && (
                  <SearchResults
                    query={query}
                    results={results}
                    dateFilter={searchDateFilter}
                    setDateFilter={setSearchDateFilter}
                    openDetail={openDetail}
                    toggleBookmark={toggleBookmark}
                    setScreen={setScreen}
                  />
                )}
                {screen === "saved" && <SavedScreen notices={saved} dateFilter={savedDateFilter} setDateFilter={setSavedDateFilter} openDetail={openDetail} toggleBookmark={toggleBookmark} />}
                {screen === "preferences" && <PreferenceSettings user={user} sources={sources} tags={tags} token={token} refresh={loadBase} setMessage={showMessage} />}
                {screen === "notifications" && <NotificationSettings user={user} tags={tags} token={token} refresh={loadBase} />}
                {screen === "notiflist" && <NotificationList notifications={notifications} token={token} reload={loadNotifications} openDetail={openDetail} setMessage={showMessage} />}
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

export default App;
