from fastapi.testclient import TestClient

from app.main import app
from app.repository import reset_state


client = TestClient(app)


def setup_function():
    reset_state()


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


def test_interest_feed_only_uses_subscribed_sources():
    response = client.get("/api/notices", params={"filter": "interest"}, headers=auth_headers())

    assert response.status_code == 200
    source_ids = {notice["source_id"] for notice in response.json()["items"]}
    assert source_ids <= {"src-sw", "src-global-business"}


def test_latest_feed_includes_all_sources_not_only_subscriptions():
    response = client.get("/api/notices", params={"filter": "latest"}, headers=auth_headers())

    assert response.status_code == 200
    source_ids = {notice["source_id"] for notice in response.json()["items"]}
    assert "src-ee" in source_ids
    assert "src-humanities" in source_ids
    assert "src-natural" in source_ids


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


def test_deadline_alert_requires_deadline():
    headers = auth_headers()
    no_deadline = next(item for item in client.get("/api/notices", headers=headers).json()["items"] if item["deadline"] is None)
    response = client.post(f"/api/notices/{no_deadline['id']}/deadline-alert", headers=headers)
    assert response.status_code == 400
    assert "마감일" in response.json()["detail"]


def test_notification_can_be_marked_read():
    headers = auth_headers()
    notification = client.get("/api/notifications", headers=headers).json()["items"][0]
    response = client.post(f"/api/notifications/{notification['id']}/read", headers=headers)
    assert response.status_code == 200
    assert response.json()["is_read"] is True
