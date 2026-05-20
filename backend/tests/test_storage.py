import json
from datetime import date, datetime

from app.models import Notice
from app.repository import get_notice, initialize_state, list_notices, reset_state, upsert_crawled_notices
from app.services.crawler_service import parse_notice_detail
from app.storage import load_notices, save_notices, storage_dir, storage_file


def test_storage_path_defaults_to_backend_storage(monkeypatch):
    monkeypatch.delenv("SKKU_SNS_STORAGE_DIR", raising=False)

    assert storage_dir().as_posix().endswith("backend/storage")
    assert storage_file("notices.json").as_posix().endswith("backend/storage/notices.json")


def test_storage_relative_env_path_resolves_from_project_root(monkeypatch):
    monkeypatch.setenv("SKKU_SNS_STORAGE_DIR", "backend/storage")

    path = storage_file("notices.json")

    assert path.as_posix().endswith("skku-sns-fullstack-demo/backend/storage/notices.json")
    assert "backend/backend" not in path.as_posix()


def test_save_and_load_notices_json(tmp_path, monkeypatch):
    monkeypatch.setenv("SKKU_SNS_STORAGE_DIR", str(tmp_path))
    notice = Notice(
        id="notice-storage",
        source_id="src-sw",
        title="저장 테스트 공지",
        content="요약 저장 테스트입니다.",
        source_url="https://example.test/notice",
        posted_at=date(2026, 5, 21),
        ai_summary="핵심: 저장 테스트 공지\n내용: 요약 저장 테스트입니다.",
        tags=["AI"],
        dedup_hash="src-sw:https://example.test/notice",
        created_at=datetime(2026, 5, 21, 9, 0, 0),
    )

    save_notices([notice])

    raw = json.loads((tmp_path / "notices.json").read_text(encoding="utf-8"))
    assert raw[0]["ai_summary"] == "핵심: 저장 테스트 공지\n내용: 요약 저장 테스트입니다."
    assert load_notices()[0].id == "notice-storage"


def test_upsert_crawled_notices_persists_generated_summary(tmp_path, monkeypatch):
    monkeypatch.setenv("SKKU_SNS_STORAGE_DIR", str(tmp_path))
    reset_state()
    incoming = parse_notice_detail(
        """
        <html><body>
          <h4>[학사] 캡스톤디자인 설명회 신청 안내</h4>
          <span>2026-05-21</span>
          <div class="board-view-content">신청 기간: 5/21 ~ 5/30 설명회 참석 신청을 제출하세요.</div>
        </body></html>
        """,
        source_id="src-sw",
        source_url="https://example.test/new-notice",
    )

    upsert_crawled_notices([incoming])

    saved = json.loads((tmp_path / "notices.json").read_text(encoding="utf-8"))
    assert any(item["id"] == incoming.id for item in saved)
    persisted = next(item for item in saved if item["id"] == incoming.id)
    assert persisted["ai_summary"].startswith("핵심:")


def test_initialize_state_loads_persisted_notices(tmp_path, monkeypatch):
    monkeypatch.setenv("SKKU_SNS_STORAGE_DIR", str(tmp_path))
    reset_state()
    notice = Notice(
        id="persisted-notice",
        source_id="src-sw",
        title="저장된 공지",
        content="서버 재시작 후에도 남아야 합니다.",
        source_url="https://example.test/persisted",
        posted_at=date(2026, 5, 21),
        ai_summary="핵심: 저장된 공지\n내용: 서버 재시작 후에도 남아야 합니다.",
        tags=["AI"],
        dedup_hash="src-sw:https://example.test/persisted",
        created_at=datetime(2026, 5, 21, 9, 0, 0),
    )
    save_notices([notice])

    initialize_state(load_storage=True)

    assert len(list_notices()) == 1
    assert get_notice("persisted-notice").ai_summary == "핵심: 저장된 공지\n내용: 서버 재시작 후에도 남아야 합니다."
