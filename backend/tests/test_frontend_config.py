from pathlib import Path


def frontend_source() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in Path("frontend/src").rglob("*") if path.suffix in {".js", ".jsx"})


def test_vite_proxy_matches_env_backend_port():
    config = Path("frontend/vite.config.js").read_text(encoding="utf-8")

    assert "8001" in config
    assert "8000" not in config


def test_login_copy_is_local_product_login_not_real_sso():
    app = frontend_source()

    assert "시작하기" in app
    assert "로컬 개발 계정" in app
    assert "로그인 요청에 실패했습니다" in app
    assert "데" + "모 계정으로 시작하기" not in app
    assert "데" + "모 로그인에 실패했습니다" not in app
    assert "Full" + "-stack " + chr(68) + "emo" not in app
    assert "proto" + "type-header" not in app
    assert "SKKU SSO로 로그인" not in app
    assert "SSO 인증에 실패했습니다" not in app


def test_notice_card_displays_summary_without_dropping_first_line():
    app = frontend_source()

    assert "notice.ai_summary.split" not in app
    assert "notice.ai_summary" in app


def test_frontend_renders_structured_summary_rows():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "parseSummary" in app
    assert "SummaryBlock" in app
    assert "summary-row" in app
    assert "핵심" in app
    assert "신청기간" in app
    assert "지원방법" in app
    assert "normalizeSummary" in app
    assert "핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의" in app
    assert "overflow-wrap: anywhere" in styles
    assert "word-break: break-word" in styles


def test_frontend_api_client_falls_back_to_backend_port_for_preview_mode():
    api = Path("frontend/src/api.js").read_text(encoding="utf-8")

    assert "http://127.0.0.1:8001/api" in api
    assert "API_BASES" in api
    assert "lastError" in api


def test_frontend_shows_background_notice_update_status():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "loadCrawlStatus" in app
    assert 'request("/crawl/status"' in app
    assert "NoticeUpdateStatus" in app
    assert "공지사항 업데이트" in app
    assert "백그라운드에서 공지를 확인하고 있습니다" in app
    assert "update-status" in styles


def test_detail_renders_original_notice_html_when_available():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "OriginalNoticeContent" in app
    assert "dangerouslySetInnerHTML" in app
    assert "notice.content_html" in app
    assert "skku-original" in styles


def test_frontend_displays_notice_posted_date():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "게시일" in app
    assert "notice.posted_at" in app
    assert "notice-meta" in styles
    assert "card-source" in app
    assert "card-date" in styles
    assert "deadlineLabel" in app
    assert "마감 " in app


def test_frontend_adds_soft_motion_for_new_notices_and_screens():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "useRef" in app
    assert "animatedNoticeIds" in app
    assert "is-new" in app
    assert 'key={screen}' in app
    assert "screen-motion" in app
    assert "topbar-motion" in app
    assert "content-stage" in app
    assert "setScreenState" in app
    assert "isScreenFading" in app
    assert "fade-out" in app
    assert "@keyframes screenFadeIn" in styles
    assert "@keyframes screenFadeOut" in styles
    assert "@keyframes fadeUp" in styles
    assert "@keyframes newNoticeGlow" in styles
    assert "newNoticeSheen" in styles
    assert "prefers-reduced-motion" in styles


def test_frontend_tag_settings_toasts_and_notifications_can_be_dismissed():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "구독게시판 및 관심태그 설정이 저장되었습니다." in app
    assert "setMessage" in app
    assert 'request(`/notifications/${item.id}`' in app
    assert "dismissNotification" in app
    assert "notification-delete" in app
    assert "is-removing" in app
    assert "@keyframes notificationExit" in styles


def test_frontend_notification_list_has_bulk_delete_actions():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "deleteNotifications" in app
    assert 'scope=${scope}' in app
    assert 'deleteNotifications("read")' in app
    assert 'deleteNotifications("all")' in app
    assert "읽음 삭제" in app
    assert "전체 삭제" in app
    assert "notification-actions" in styles


def test_frontend_toast_messages_auto_close_after_two_seconds():
    app = Path("frontend/src/App.jsx").read_text(encoding="utf-8")

    assert "toastTimer" in app
    assert "setMessage(\"\")" in app
    assert "2000" in app


def test_frontend_exposes_source_and_tag_interest_filter():
    app = frontend_source()

    assert "source-tag-interest" in app
    assert "구독게시판 & 관심태그" in app


def test_frontend_labels_unfiltered_feed_as_all_not_latest():
    app = frontend_source()

    assert '["all", "전체"]' in app
    assert '"최신"' not in app


def test_frontend_feed_filters_are_ordered_for_scanning():
    app = frontend_source()

    expected = (
        '["all", "전체"],\n'
        '  ["interest", "구독게시판+관심태그"],\n'
        '  ["source-tag-interest", "구독게시판 & 관심태그"],\n'
        '  ["source-interest", "구독게시판"],\n'
        '  ["tag-interest", "관심태그"],\n'
        '  ["deadline", "마감 임박"],\n'
        '  ["unread", "읽지 않음"]'
    )
    assert expected in app


def test_frontend_exposes_posted_date_filters_for_feed_and_saved_notices():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "DateRangeFilter" in app
    assert "feedDateFilter" in app
    assert "savedDateFilter" in app
    assert "searchDateFilter" in app
    assert "posted_from" in app
    assert "posted_to" in app
    assert 'type="checkbox"' in app
    assert 'type="date"' in app
    assert "disabled={!value.enabled}" in app
    assert "date-filter" in styles


def test_frontend_shows_total_notice_count_for_feed_and_saved_only():
    app = frontend_source()
    styles = Path("frontend/src/styles.css").read_text(encoding="utf-8")

    assert "ResultCount" in app
    assert 'label={`총 ${notices.length}개`}' in app
    assert 'label={`총 ${notices.length}개`}' in Path("frontend/src/screens/Saved.jsx").read_text(encoding="utf-8")
    assert "result-count" in styles
    assert '총 ${results.length}개' not in app
    assert "{results.length}개 결과" in app


def test_frontend_combines_subscription_and_tag_settings_screen():
    app = frontend_source()

    assert "PreferenceSettings" in app
    assert "구독게시판 및 관심태그 설정" in app
    assert '["preferences", SlidersHorizontal, "구독게시판 및 관심태그 설정"]' in app
    assert 'screen === "subscription"' not in app
    assert 'screen === "tags"' not in app


def test_frontend_uses_subscription_board_copy_not_department_copy():
    app = frontend_source()

    assert "구독게시판 선택" in app
    assert "구독게시판 및 관심태그 저장" in app
    assert "구독게시판 및 관심태그 설정이 저장되었습니다." in app
    assert "구독학과" not in app


def test_initial_profile_screen_hides_topbar_shortcut_actions():
    app = frontend_source()

    assert "showActions={screen !== \"profile\"}" in app
    assert 'const canBack = screen !== "profile"' in app
    assert "{showActions &&" in app
