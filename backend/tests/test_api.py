from fastapi.testclient import TestClient
from datetime import datetime

from app import repository
from app.main import app
from app.models import CrawledNotice, Notification
from app.repository import reset_state, upsert_crawled_notices


client = TestClient(app)


def setup_function():
    reset_state()
    upsert_crawled_notices(
        [
            CrawledNotice(
                id="crawl-sw-ai",
                source_id="src-sw",
                title="2026 AI 세미나 참가 신청 안내",
                content="성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
                source_url="https://skb.skku.edu/cse/notice.do?mode=view&articleNo=218019",
                posted_at="2026-05-18",
                deadline="2026-05-30",
            ),
            CrawledNotice(
                id="crawl-gba-intern",
                source_id="src-global-business",
                title="글로벌 인턴십 및 취업 설명회",
                content="해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.",
                source_url="https://skb.skku.edu/gba/notice.do?mode=view&articleNo=217359",
                posted_at="2026-05-14",
                deadline="2026-06-10",
            ),
            CrawledNotice(
                id="crawl-ee-capstone",
                source_id="src-ee",
                title="글로벌캡스톤디자인 교과목 안내",
                content="전자전기공학부 글로벌캡스톤디자인 수강 신청 안내입니다.",
                source_url="https://eee.skku.edu/eee/notice.do?mode=view&articleNo=217570",
                posted_at="2026-05-17",
            ),
            CrawledNotice(
                id="crawl-humanities-exchange",
                source_id="src-humanities",
                title="2026 가을학기 교환학생 파견 모집",
                content="해외 파견 교환학생 모집을 시작합니다. 지원 자격과 서류 제출 일정을 확인하세요.",
                source_url="https://liberalarts.skku.edu/liberal/community/total_notice.do?mode=view&itemId=159385",
                posted_at="2026-05-13",
                deadline="2026-05-24",
            ),
            CrawledNotice(
                id="crawl-humanities-ai",
                source_id="src-humanities",
                title="인문사회 AI 데이터 분석 특강 안내",
                content="AI 기반 텍스트 분석 세미나를 진행합니다.",
                source_url="https://liberalarts.skku.edu/liberal/community/total_notice.do?mode=view&itemId=159400",
                posted_at="2026-05-19",
                deadline="2026-06-01",
            ),
            CrawledNotice(
                id="crawl-natural-scholarship",
                source_id="src-natural",
                title="이공계 장학금 신청 공지",
                content="2026학년도 이공계 장학금 신청을 접수합니다. 등록금 지원 대상자는 서류를 제출해주세요.",
                source_url="https://cscience.skku.edu/cscience/community/total_notice.do?mode=view&itemId=159391",
                posted_at="2026-05-15",
                deadline="2026-05-25",
            ),
            CrawledNotice(
                id="crawl-sw-research",
                source_id="src-sw",
                title="학부 연구생 학술 포스터 모집",
                content="연구실 학부 연구생과 학술 포스터 발표자를 모집합니다.",
                source_url="https://skb.skku.edu/cse/notice.do?mode=view&articleNo=217717",
                posted_at="2026-05-09",
            ),
            CrawledNotice(
                id="crawl-sw-course",
                source_id="src-sw",
                title="전공 로드맵 설명회 안내",
                content="소프트웨어학과 전공 로드맵과 졸업 요건을 안내합니다.",
                source_url="https://skb.skku.edu/cse/notice.do?mode=view&articleNo=217718",
                posted_at="2026-05-08",
            ),
            CrawledNotice(
                id="crawl-sw-expired",
                source_id="src-sw",
                title="졸업 심사 서류 제출 마감 안내",
                content="학사 졸업 심사 서류 제출이 마감되었습니다.",
                source_url="https://skb.skku.edu/cse/notice.do?mode=view&articleNo=216900",
                posted_at="2026-04-28",
                deadline="2026-05-10",
            ),
        ]
    )


def auth_headers():
    response = client.post("/api/auth/login")
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_login_returns_local_product_profile():
    response = client.post("/api/auth/login")
    assert response.status_code == 200
    body = response.json()
    assert body["token"] == "local-dev-token"
    assert body["user"]["student_id"] == "2026000000"
    assert body["user"]["name"] == "Local Student"
    assert body["user"]["department"] == "소프트웨어학과"
    assert body["is_new_user"] is True


def test_health_reports_local_product_integrations():
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "SKKU:SNS"
    assert body["storage"]["type"] == "json"
    assert body["external_integrations"]["sso"] == "local_development_auth"
    assert body["external_integrations"]["database"] == "local_json_storage"


def test_system_status_requires_auth_and_reports_runtime_state():
    no_auth = client.get("/api/system/status")
    assert no_auth.status_code == 401

    response = client.get("/api/system/status", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert body["storage"]["notices"] >= 0
    assert body["storage"]["sources"] >= 1
    assert "crawl" in body
    assert body["ai"]["provider"] in {"local", "openai"}
    assert "api_key" not in body["ai"]


def test_profile_setup_persists_preferences():
    headers = auth_headers()
    payload = {
        "source_ids": ["src-sw", "src-global-business"],
        "tags": ["AI", "취업·인턴"],
        "notification_settings": {"enabled": True, "tag_filters": ["AI"], "dnd_start": "23:00", "dnd_end": "07:00"},
    }
    response = client.put("/api/me/profile", json=payload, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["is_new_user"] is False
    assert body["subscribed_sources"] == payload["source_ids"]
    assert body["subscribed_tags"] == payload["tags"]
    assert body["notification_settings"]["tag_filters"] == ["AI"]


def test_empty_subscription_list_is_rejected():
    response = client.put("/api/settings/subscriptions", json={"source_ids": []}, headers=auth_headers())
    assert response.status_code == 400
    assert "최소 1개" in response.json()["detail"]


def test_feed_hides_expired_by_default():
    response = client.get("/api/notices", headers=auth_headers())
    assert response.status_code == 200
    assert response.json()["items"]
    assert all(not notice["is_expired"] for notice in response.json()["items"])


def test_interest_feed_uses_subscribed_sources_or_tags():
    response = client.get("/api/notices", params={"filter": "interest"}, headers=auth_headers())

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-sw-ai" in notice_ids
    assert "crawl-gba-intern" in notice_ids
    assert "crawl-humanities-ai" in notice_ids
    assert "crawl-humanities-exchange" not in notice_ids


def test_source_interest_feed_only_uses_subscribed_sources():
    response = client.get("/api/notices", params={"filter": "source-interest"}, headers=auth_headers())

    assert response.status_code == 200
    source_ids = {notice["source_id"] for notice in response.json()["items"]}
    assert source_ids <= {"src-sw", "src-global-business"}
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-humanities-ai" not in notice_ids


def test_source_and_tag_interest_feed_requires_both_conditions():
    response = client.get("/api/notices", params={"filter": "source-tag-interest"}, headers=auth_headers())

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-sw-ai" in notice_ids
    assert "crawl-gba-intern" in notice_ids
    assert "crawl-humanities-ai" not in notice_ids
    assert "crawl-sw-course" not in notice_ids


def test_tag_interest_feed_only_uses_subscribed_tags():
    response = client.get("/api/notices", params={"filter": "tag-interest"}, headers=auth_headers())

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-humanities-ai" in notice_ids
    assert "crawl-humanities-exchange" not in notice_ids


def test_all_feed_includes_all_sources_not_only_subscriptions():
    response = client.get("/api/notices", params={"filter": "all"}, headers=auth_headers())

    assert response.status_code == 200
    source_ids = {notice["source_id"] for notice in response.json()["items"]}
    assert "src-ee" in source_ids
    assert "src-humanities" in source_ids
    assert "src-natural" in source_ids


def test_sources_include_skku_main_notice_board():
    response = client.get("/api/sources", headers=auth_headers())

    assert response.status_code == 200
    sources = {source["id"]: source for source in response.json()["items"]}
    assert sources["src-skku-notice"]["name"] == "성균광장 공지사항"
    assert sources["src-skku-notice"]["college"] == "성균관대학교"
    assert sources["src-skku-notice"]["crawl_url"] == "https://www.skku.edu/skku/campus/skk_comm/notice01.do"


def test_feed_deduplicates_similar_notices_within_current_filter():
    upsert_crawled_notices(
        [
            CrawledNotice(
                id="crawl-ee-ai-duplicate",
                source_id="src-ee",
                title="2026 AI 세미나 참가 신청 안내",
                content="성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
                source_url="https://eee.skku.edu/eee/notice.do?mode=view&articleNo=218019",
                posted_at="2026-05-18",
                deadline="2026-05-30",
            )
        ]
    )

    response = client.get("/api/notices", params={"filter": "all"}, headers=auth_headers())

    assert response.status_code == 200
    duplicate_titles = [notice for notice in response.json()["items"] if notice["title"] == "2026 AI 세미나 참가 신청 안내"]
    assert len(duplicate_titles) == 1
    assert {notice.source_id for notice in repository.list_notices() if notice.title == "2026 AI 세미나 참가 신청 안내"} == {"src-sw", "src-ee"}


def test_feed_can_filter_by_posted_date_range():
    response = client.get(
        "/api/notices",
        params={"filter": "all", "posted_from": "2026-05-14", "posted_to": "2026-05-18"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-sw-ai" in notice_ids
    assert "crawl-gba-intern" in notice_ids
    assert "crawl-humanities-ai" not in notice_ids
    assert "crawl-humanities-exchange" not in notice_ids


def test_deadline_soon_uses_current_day_window():
    response = client.get("/api/notices", params={"filter": "all"}, headers=auth_headers())

    assert response.status_code == 200
    notices = {notice["id"]: notice for notice in response.json()["items"]}
    assert notices["crawl-humanities-exchange"]["is_deadline_soon"] is True


def test_deadline_filter_only_returns_deadline_soon_not_all_future_deadlines():
    response = client.get("/api/notices", params={"filter": "deadline"}, headers=auth_headers())

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-natural-scholarship" in notice_ids
    assert "crawl-humanities-exchange" in notice_ids
    assert "crawl-gba-intern" not in notice_ids
    assert "crawl-sw-ai" not in notice_ids


def test_app_setting_can_show_expired_notices():
    headers = auth_headers()
    response = client.put("/api/settings/app", json={"show_expired": True}, headers=headers)
    assert response.status_code == 200
    feed = client.get("/api/notices", headers=headers).json()["items"]
    assert any(notice["is_expired"] for notice in feed)


def test_search_supports_tag_and_not_operator():
    headers = auth_headers()
    response = client.get("/api/search", params={"q": "#AI & !장학금"}, headers=headers)
    assert response.status_code == 200
    for notice in response.json()["items"]:
        assert "AI" in notice["tags"]
        assert "장학금" not in notice["tags"]


def test_search_matches_split_terms_across_title_and_content():
    response = client.get("/api/search", params={"q": "AI 분석"}, headers=auth_headers())

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-humanities-ai" in notice_ids


def test_search_can_filter_by_posted_date_range():
    response = client.get(
        "/api/search",
        params={"q": "AI", "posted_from": "2026-05-18", "posted_to": "2026-05-18"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert "crawl-sw-ai" in notice_ids
    assert "crawl-humanities-ai" not in notice_ids


def test_search_deduplicates_similar_notices_within_results():
    upsert_crawled_notices(
        [
            CrawledNotice(
                id="crawl-ee-ai-duplicate",
                source_id="src-ee",
                title="2026 AI 세미나 참가 신청 안내",
                content="성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
                source_url="https://eee.skku.edu/eee/notice.do?mode=view&articleNo=218019",
                posted_at="2026-05-18",
                deadline="2026-05-30",
            )
        ]
    )

    response = client.get("/api/search", params={"q": "AI 세미나"}, headers=auth_headers())

    assert response.status_code == 200
    duplicate_titles = [notice for notice in response.json()["items"] if notice["title"] == "2026 AI 세미나 참가 신청 안내"]
    assert len(duplicate_titles) == 1


def test_search_rejects_empty_query():
    response = client.get("/api/search", params={"q": "   "}, headers=auth_headers())
    assert response.status_code == 400
    assert response.json()["detail"] == "검색어를 입력해주세요."


def test_bookmark_toggle_updates_saved_notices():
    headers = auth_headers()
    notice_id = client.get("/api/notices", headers=headers).json()["items"][0]["id"]
    response = client.post(f"/api/notices/{notice_id}/bookmark", headers=headers)
    assert response.status_code == 200
    assert response.json()["is_bookmarked"] is True
    saved = client.get("/api/bookmarks", headers=headers).json()["items"]
    assert any(item["id"] == notice_id for item in saved)


def test_saved_notices_can_filter_by_posted_date_range():
    headers = auth_headers()
    for notice_id in ["crawl-sw-ai", "crawl-gba-intern", "crawl-humanities-ai"]:
        response = client.post(f"/api/notices/{notice_id}/bookmark", headers=headers)
        assert response.status_code == 200

    response = client.get(
        "/api/bookmarks",
        params={"posted_from": "2026-05-14", "posted_to": "2026-05-18"},
        headers=headers,
    )

    assert response.status_code == 200
    notice_ids = {notice["id"] for notice in response.json()["items"]}
    assert notice_ids == {"crawl-sw-ai", "crawl-gba-intern"}


def test_deadline_alert_requires_deadline():
    headers = auth_headers()
    no_deadline = next(item for item in client.get("/api/notices", headers=headers).json()["items"] if item["deadline"] is None)
    response = client.post(f"/api/notices/{no_deadline['id']}/deadline-alert", headers=headers)
    assert response.status_code == 400
    assert "마감일" in response.json()["detail"]


def test_new_notice_notifications_are_generated_for_interest_tags():
    response = client.get("/api/notifications", headers=auth_headers())

    assert response.status_code == 200
    notifications = response.json()["items"]
    notice_ids = {item["notice_id"] for item in notifications if item["type"] == "new_notice"}
    assert "crawl-sw-ai" in notice_ids
    assert "crawl-humanities-ai" in notice_ids
    assert "crawl-humanities-exchange" not in notice_ids
    first = notifications[0]
    assert first["notice_title"]
    assert first["notice_source_name"]


def test_deadline_alert_creates_deadline_reminder_notification():
    headers = auth_headers()
    notice_id = "crawl-natural-scholarship"

    response = client.post(f"/api/notices/{notice_id}/deadline-alert", headers=headers)
    assert response.status_code == 200

    notifications = client.get("/api/notifications", headers=headers).json()["items"]
    reminder = next(item for item in notifications if item["notice_id"] == notice_id and item["type"] == "deadline_reminder")
    assert reminder["notice_title"] == "이공계 장학금 신청 공지"
    assert reminder["notice_deadline"] == "2026-05-25"


def test_notification_can_be_marked_read():
    headers = auth_headers()
    notice = client.get("/api/notices", headers=headers).json()["items"][0]
    repository.notifications["notif-ai"] = Notification(
        id="notif-ai",
        user_id=repository.get_user().id,
        notice_id=notice["id"],
        type="new_notice",
        sent_at=datetime(2026, 5, 21, 9, 0, 0),
        is_read=False,
    )
    notification = client.get("/api/notifications", headers=headers).json()["items"][0]
    response = client.post(f"/api/notifications/{notification['id']}/read", headers=headers)
    assert response.status_code == 200
    assert response.json()["is_read"] is True


def test_notification_can_be_deleted():
    headers = auth_headers()
    notification = client.get("/api/notifications", headers=headers).json()["items"][0]

    response = client.delete(f"/api/notifications/{notification['id']}", headers=headers)

    assert response.status_code == 200
    assert response.json()["deleted"] is True
    remaining = client.get("/api/notifications", headers=headers).json()["items"]
    assert notification["id"] not in {item["id"] for item in remaining}


def test_read_notifications_can_be_bulk_deleted_without_deleting_unread():
    headers = auth_headers()
    notice = client.get("/api/notices", headers=headers).json()["items"][0]
    repository.notifications["notif-read"] = Notification(
        id="notif-read",
        user_id=repository.get_user().id,
        notice_id=notice["id"],
        type="new_notice",
        sent_at=datetime(2026, 5, 21, 9, 0, 0),
        is_read=True,
    )
    repository.notifications["notif-unread"] = Notification(
        id="notif-unread",
        user_id=repository.get_user().id,
        notice_id=notice["id"],
        type="new_notice",
        sent_at=datetime(2026, 5, 21, 10, 0, 0),
        is_read=False,
    )

    response = client.delete("/api/notifications", params={"scope": "read"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["deleted"] >= 1
    remaining_ids = {item["id"] for item in client.get("/api/notifications", headers=headers).json()["items"]}
    assert "notif-read" not in remaining_ids
    assert "notif-unread" in remaining_ids


def test_all_notifications_can_be_bulk_deleted():
    headers = auth_headers()
    response = client.delete("/api/notifications", params={"scope": "all"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["deleted"] >= 1
    assert client.get("/api/notifications", headers=headers).json()["items"] == []


def test_stale_notification_references_are_ignored_and_removed():
    headers = auth_headers()
    repository.notifications["notif-stale"] = Notification(
        id="notif-stale",
        user_id=repository.get_user().id,
        notice_id="missing-notice",
        type="new_notice",
        sent_at=datetime(2026, 5, 21, 9, 0, 0),
        is_read=False,
    )

    response = client.get("/api/notifications", headers=headers)

    assert response.status_code == 200
    assert "notif-stale" not in {item["id"] for item in response.json()["items"]}
    assert "notif-stale" not in repository.notifications
