# SKKU:SNS

성균관대학교 학과/단과대학/성균광장 공지사항을 주기적으로 수집하고, AI로 핵심 정보를 구조화해 보여주는 로컬 풀스택 웹앱입니다.

현재 공개용 범위에서는 실제 SKKU SSO와 외부 DB 서버 연결을 제외합니다. 대신 로컬 개발 인증과 `backend/storage/*.json` 파일 저장소를 사용합니다.

## SKKU:SNS가 무엇인가요?

SKKU:SNS는 성균관대학교 학생들이 여러 학과, 단과대학, 성균광장 공지사항을 한곳에서 확인할 수 있도록 만든 통합 공지 서비스입니다.

학교 공지사항은 게시판마다 흩어져 있고, 같은 내용이 여러 곳에 올라오거나 긴 원문 안에서 중요한 신청 대상, 기간, 장소, 제출 방법을 직접 찾아야 하는 경우가 많습니다. SKKU:SNS는 백엔드가 정기적으로 공지사항을 수집해 서버에 저장하고, AI가 각 공지를 `핵심`, `대상`, `신청기간`, `지원방법`, `유의` 같은 구조화된 정보로 정리합니다. 프론트엔드는 저장된 공지를 모바일 앱 형태의 화면으로 보여주며, 사용자는 구독게시판과 관심태그를 기준으로 필요한 공지만 빠르게 확인할 수 있습니다.

주요 흐름은 다음과 같습니다.

- 백엔드가 SKKU 공지 게시판을 주기적으로 크롤링합니다.
- 새 공지는 JSON 저장소에 저장되고, AI 요약과 태그가 생성됩니다.
- 사용자는 구독게시판, 관심태그, 날짜, 검색어, 저장 여부로 공지를 필터링합니다.
- 공지 상세 화면에서는 AI 요약과 정리된 원문, 원본 페이지 링크를 함께 확인합니다.
- 중복 공지는 현재 보고 있는 결과 안에서 하나만 보이도록 정리합니다.

이 저장소는 실제 제품에 가까운 동작을 목표로 하지만, 공개용 데모 범위에서는 SKKU SSO와 서버 DB 연결을 구현하지 않습니다. 대신 로컬 개발 계정과 파일 기반 저장소를 사용해 크롤링, 요약, 검색, 저장, 알림, 필터링 흐름을 확인할 수 있게 구성했습니다.

## Documentation

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Features](docs/FEATURES.md)
- [Service Flow](docs/SERVICE_FLOW.md)

## Stack

- `ai/`: Chat Completions 호환 AI 요약/태그 모듈과 로컬 fallback
- `backend/`: FastAPI, SKKU 공지 크롤러, JSON 저장소, API
- `frontend/`: Vite React 모바일 스타일 웹앱

## Environment

처음 실행할 때 저장소 루트에 `.env`를 만듭니다.

```powershell
Copy-Item .env.example .env
```

주요 설정:

```env
AI_PROVIDER=local
AI_API_KEY=
AI_API_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
AI_TIMEOUT_SECONDS=20
LOCAL_AUTH_TOKEN=local-dev-token
BACKEND_PORT=8001
SKKU_SNS_STORAGE_DIR=backend/storage
CRAWLER_ENABLED=true
CRAWLER_STARTUP_REFRESH=true
CRAWLER_INTERVAL_SECONDS=3600
CRAWLER_MAX_ITEMS_PER_SOURCE=10
```

실제 AI API를 쓰려면 `.env`에서 `AI_PROVIDER=openai-compatible`과 `AI_API_KEY`를 설정합니다. API 키가 없거나 `AI_PROVIDER=local`이면 로컬 fallback으로 동작합니다.

## Run Backend

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1
```

API 문서:

```text
http://127.0.0.1:8001/docs
```

## Run Frontend

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-frontend.ps1
```

Vite 개발 서버에서 `시작하기` 버튼을 누르면 로컬 개발 계정으로 로그인합니다.

## Useful API Endpoints

```text
POST /api/auth/login
GET  /api/health
GET  /api/system/status
GET  /api/notices
GET  /api/search
GET  /api/bookmarks
GET  /api/notifications
GET  /api/crawl/status
POST /api/crawl/run
POST /api/crawl/rebuild
```

## Local Storage

런타임 데이터는 기본적으로 아래 파일에 저장되며 Git에 포함되지 않습니다.

```text
backend/storage/notices.json
backend/storage/user.json
backend/storage/bookmarks.json
backend/storage/notifications.json
backend/storage/read_notices.json
```

## Verification

```powershell
$env:PYTHONPATH="backend;ai"
.\.venv\Scripts\python.exe -m pytest backend/tests ai/tests -q

cd frontend
npm.cmd run build
```
