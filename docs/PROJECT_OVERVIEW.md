# SKKU:SNS Project Overview

SKKU:SNS는 성균관대학교 공지 게시판을 주기적으로 수집하고, AI 요약과 태그를 붙여 모바일 앱 형태의 웹 인터페이스로 보여주는 로컬 풀스택 서비스입니다.

현재 공개용 구현 범위에서는 실제 SKKU SSO와 외부 데이터베이스 서버를 연결하지 않습니다. 인증은 로컬 개발 토큰으로 대체하고, 런타임 데이터는 `backend/storage/*.json`에 저장합니다.

## Goals

- 여러 학과/단과대학/성균광장 공지를 한 화면에서 확인합니다.
- 사용자의 구독게시판과 관심태그를 기준으로 공지를 필터링합니다.
- 공지 원문을 그대로 나열하지 않고 AI가 핵심 정보를 구조화합니다.
- 백엔드가 백그라운드에서 공지를 갱신하고, 프론트엔드는 저장된 최신 상태를 조회합니다.
- 같은 공지가 여러 게시판에 올라온 경우 현재 화면의 결과 안에서 하나만 보여줍니다.

## Directory Layout

```text
ai/
  skku_sns_ai/
    config.py              # AI provider and model settings from .env
    llm_client.py          # Chat Completions compatible client
    summarizer.py          # structured notice summary generation
    tagger.py              # notice tag classification
    deduplicator.py        # storage-level similarity helper
    prompts/
      notice_summary.md    # AI summary format prompt

backend/
  app/
    main.py                # FastAPI routes
    repository.py          # in-memory state and JSON persistence bridge
    storage.py             # JSON storage path/load/save helpers
    seed_data.py           # public demo user and SKKU source registry
    services/
      auth_service.py
      crawl_runner.py
      crawler_service.py
      dedupe_view.py
      feed_filters.py
      notice_service.py
      notice_status.py
      notice_views.py
      notification_service.py
      search_service.py
      user_service.py
  storage/
    .gitkeep               # runtime JSON files are ignored by Git
  tests/

frontend/
  src/
    App.jsx                # app state, data loading, screen orchestration
    api.js                 # backend API client
    components/            # reusable layout, common, and notice UI
    constants/             # default settings and filter definitions
    screens/               # screen-level components
    utils/                 # date and summary parsing helpers
    styles.css             # app UI and animation styles
```

## Backend Architecture

The backend is a FastAPI application with a small service layer:

- `repository.py` owns runtime state and persistence to JSON files.
- `crawler_service.py` fetches and parses SKKU notice list/detail pages.
- `crawl_runner.py` runs crawls on startup and at a fixed interval.
- `notice_service.py` builds feed and saved notice result sets.
- `search_service.py` searches title, content, tags, and source names.
- `notice_views.py` converts stored notices into frontend-facing `NoticeView` objects.
- `dedupe_view.py` removes duplicates only inside the current result view.
- `notification_service.py` manages new-notice and deadline reminder notifications.

This separation keeps the original crawled data intact while allowing each API result to be shaped for the UI.

## AI Architecture

The AI package can run in two modes:

- `AI_PROVIDER=local`: deterministic local fallback for development and tests.
- `AI_PROVIDER=openai-compatible`: calls a Chat Completions compatible endpoint using `.env` settings.

AI output is generated when notices are inserted or updated by the backend. The frontend does not call the AI package directly.

## Frontend Architecture

The frontend is a Vite React app styled as a compact mobile web app. `App.jsx` owns top-level state, screen transitions, and API loading, while screen and reusable UI components live under `screens/` and `components/`.

It provides:

- onboarding with local development login
- home feed filters
- search with date filters
- saved notices
- profile settings for subscribed sources and tags
- notification list and bulk deletion
- notice detail view with AI summary and original page link

The frontend talks to the backend through `/api/*` routes. It does not crawl SKKU pages directly.

## Runtime Data

The following files are created locally and ignored by Git:

```text
backend/storage/notices.json
backend/storage/user.json
backend/storage/bookmarks.json
backend/storage/notifications.json
backend/storage/read_notices.json
```

Delete these files only when you intentionally want to reset local runtime state.
