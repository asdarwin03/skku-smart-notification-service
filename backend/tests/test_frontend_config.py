from pathlib import Path


def test_vite_proxy_matches_env_backend_port():
    config = Path("frontend/vite.config.js").read_text(encoding="utf-8")

    assert "8001" in config
    assert "8000" not in config


def test_login_copy_is_demo_login_not_real_sso():
    app = Path("frontend/src/App.jsx").read_text(encoding="utf-8")

    assert "데모 계정으로 시작하기" in app
    assert "데모 로그인에 실패했습니다" in app
    assert "SKKU SSO로 로그인" not in app
    assert "SSO 인증에 실패했습니다" not in app


def test_notice_card_displays_summary_without_dropping_first_line():
    app = Path("frontend/src/App.jsx").read_text(encoding="utf-8")

    assert "notice.ai_summary.split" not in app
    assert "{notice.ai_summary}" in app


def test_frontend_renders_structured_summary_rows():
    app = Path("frontend/src/App.jsx").read_text(encoding="utf-8")

    assert "parseSummary" in app
    assert "SummaryBlock" in app
    assert "summary-row" in app
    assert "핵심" in app
    assert "할일" in app
