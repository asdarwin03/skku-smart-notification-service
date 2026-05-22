from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from skku_sns_ai.config import load_ai_settings

from . import repository
from .models import AppSettingsUpdate, NotificationSettingsUpdate, ProfileUpdate, SubscriptionUpdate, TagUpdate, User
from .services import auth_service, crawl_runner, notification_service, notice_service, search_service, user_service
from .storage import storage_dir

@asynccontextmanager
async def lifespan(app: FastAPI):
    crawl_runner.start_scheduler()
    yield


app = FastAPI(title="SKKU:SNS API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/auth/login")
def login():
    return auth_service.login()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "SKKU:SNS",
        "storage": {"type": "json", "path": str(storage_dir())},
        "external_integrations": {
            "sso": "local_development_auth",
            "database": "local_json_storage",
        },
    }


@app.get("/api/system/status")
def system_status(user: User = Depends(auth_service.require_user)):
    ai_settings = load_ai_settings()
    return {
        "storage": repository.state_counts(),
        "crawl": crawl_runner.get_crawl_status(),
        "ai": {
            "provider": ai_settings.provider,
            "model": ai_settings.model,
            "remote_enabled": ai_settings.uses_remote_llm,
        },
    }


@app.get("/api/me")
def me(user: User = Depends(auth_service.require_user)):
    return user


@app.put("/api/me/profile")
def update_profile(payload: ProfileUpdate, user: User = Depends(auth_service.require_user)):
    return user_service.update_profile(user, payload)


@app.get("/api/sources")
def sources(user: User = Depends(auth_service.require_user)):
    return {"items": repository.list_sources()}


@app.get("/api/tags")
def tags(user: User = Depends(auth_service.require_user)):
    return {"items": ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"]}


@app.get("/api/notices")
def notices(
    filter: str = "interest",
    posted_from: date | None = None,
    posted_to: date | None = None,
    user: User = Depends(auth_service.require_user),
):
    return {"items": notice_service.list_feed(user, filter, posted_from, posted_to)}


@app.get("/api/notices/{notice_id}")
def notice_detail(notice_id: str, user: User = Depends(auth_service.require_user)):
    return notice_service.get_detail(notice_id, user)


@app.post("/api/notices/{notice_id}/bookmark")
def toggle_bookmark(notice_id: str, user: User = Depends(auth_service.require_user)):
    return notice_service.toggle_bookmark(notice_id, user)


@app.post("/api/notices/{notice_id}/read")
def mark_notice_read(notice_id: str, user: User = Depends(auth_service.require_user)):
    repository.mark_read(notice_id)
    return {"notice_id": notice_id, "is_read": True}


@app.post("/api/notices/{notice_id}/deadline-alert")
def toggle_deadline_alert(notice_id: str, user: User = Depends(auth_service.require_user)):
    return notice_service.toggle_deadline_alert(notice_id, user)


@app.get("/api/search")
def search(
    q: str,
    source_id: str | None = None,
    deadline: str | None = None,
    posted_from: date | None = None,
    posted_to: date | None = None,
    user: User = Depends(auth_service.require_user),
):
    return {"items": search_service.search(user, q, source_id, deadline, posted_from, posted_to)}


@app.get("/api/bookmarks")
def bookmarks(
    posted_from: date | None = None,
    posted_to: date | None = None,
    user: User = Depends(auth_service.require_user),
):
    return {"items": notice_service.list_saved(user, posted_from, posted_to)}


@app.get("/api/notifications")
def notifications(user: User = Depends(auth_service.require_user)):
    return {"items": notification_service.list_user_notifications(user)}


@app.post("/api/notifications/{notification_id}/read")
def read_notification(notification_id: str, user: User = Depends(auth_service.require_user)):
    return notification_service.mark_read(notification_id)


@app.delete("/api/notifications")
def delete_notifications(scope: str = "read", user: User = Depends(auth_service.require_user)):
    return notification_service.delete_notifications(scope, user)


@app.delete("/api/notifications/{notification_id}")
def delete_notification(notification_id: str, user: User = Depends(auth_service.require_user)):
    return notification_service.delete_notification(notification_id, user)


@app.put("/api/settings/subscriptions")
def update_subscriptions(payload: SubscriptionUpdate, user: User = Depends(auth_service.require_user)):
    return user_service.update_subscriptions(user, payload)


@app.put("/api/settings/tags")
def update_tags(payload: TagUpdate, user: User = Depends(auth_service.require_user)):
    return user_service.update_tags(user, payload)


@app.put("/api/settings/notifications")
def update_notifications(payload: NotificationSettingsUpdate, user: User = Depends(auth_service.require_user)):
    return user_service.update_notification_settings(user, payload)


@app.put("/api/settings/app")
def update_app_settings(payload: AppSettingsUpdate, user: User = Depends(auth_service.require_user)):
    return user_service.update_app_settings(user, payload)


@app.get("/api/crawl/status")
def crawl_status(user: User = Depends(auth_service.require_user)):
    return crawl_runner.get_crawl_status()


@app.post("/api/crawl/run")
def crawl_run(user: User = Depends(auth_service.require_user)):
    return crawl_runner.run_crawl_once()


@app.post("/api/crawl/rebuild")
def crawl_rebuild(user: User = Depends(auth_service.require_user)):
    return crawl_runner.rebuild_notice_cache()
