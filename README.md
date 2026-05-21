# SKKU:SNS

성균관대학교 학과/단과대학 공지사항을 주기적으로 수집하고, AI로 핵심 정보를 구조화해 보여주는 로컬 풀스택 서비스입니다. 프로젝트는 `ai/`, `backend/`, `frontend/`로 분리되어 있습니다.

현재 범위에서 제외한 항목은 실제 SKKU SSO와 외부 DB 서버 연결입니다. 대신 로컬 개발 인증과 `backend/storage/*.json` 파일 저장소를 사용합니다.

## Local Account

로그인 버튼은 실제 SSO가 아니라 로컬 개발 인증 엔드포인트를 호출합니다. 기본 사용자 예시는 다음과 같습니다.

```json
{
  "student_id": "2026000000",
  "name": "Local Student",
  "college": "소프트웨어융합대학",
  "department": "소프트웨어학과"
}
```

기본 로컬 토큰은 `local-dev-token`이며, `.env`의 `LOCAL_AUTH_TOKEN`으로 바꿀 수 있습니다.

## Environment

처음 실행할 때 저장소 루트에 `.env`를 만듭니다.

```powershell
Copy-Item .env.example .env
```

주요 설정:

```env
AI_PROVIDER=openai-compatible
AI_API_KEY=replace-with-your-api-key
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

`AI_PROVIDER=local`이거나 API 키가 없으면 로컬 fallback 요약/태그 로직으로 동작합니다. 실제 LLM을 쓰려면 Chat Completions 호환 API 키를 넣으면 됩니다.

## Backend

권장 실행:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1
```

스크립트는 `.venv`를 만들고 `backend/requirements.txt`를 설치한 뒤 Uvicorn을 실행합니다. 기본 포트는 `.env`의 `BACKEND_PORT` 값입니다.

수동 실행:

```powershell
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH="..\ai;."
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

API 문서: `http://127.0.0.1:8001/docs`

상태 확인:

```text
GET /api/health
GET /api/system/status
```

## Crawler

피드/검색 요청 때마다 크롤링하지 않습니다. 백엔드는 현재 저장된 JSON 상태를 제공하고, 백엔드가 켜지면 `CRAWLER_STARTUP_REFRESH=true` 기준으로 백그라운드에서 즉시 1회 갱신한 뒤 지정된 간격마다 SKKU 공지 게시판을 크롤링해 추가/변경 공지를 갱신합니다.

```text
GET  /api/crawl/status
POST /api/crawl/run
POST /api/crawl/rebuild
```

`/api/crawl/rebuild`는 현재 공지, 북마크, 알림, 읽음 상태를 비우고 설정된 소스에서 다시 수집합니다. 수집된 공지는 저장 시점에 AI 요약과 태그가 생성됩니다.

## JSON Storage

런타임 데이터는 기본적으로 아래 위치에 저장됩니다.

```text
backend/storage/notices.json
backend/storage/user.json
backend/storage/bookmarks.json
backend/storage/notifications.json
backend/storage/read_notices.json
```

`backend/storage/*.json`은 Git에서 제외됩니다. 공개 저장소에는 `.env`, API 키, 개인 런타임 데이터가 올라가지 않도록 `.gitignore`에 포함되어 있습니다.

## Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

또는:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-frontend.ps1
```

Vite 개발 서버를 열고 `시작하기` 버튼으로 로컬 계정에 로그인합니다.

## Verification

```powershell
$env:PYTHONPATH="backend;ai"
.\.venv\Scripts\python.exe -m pytest backend/tests ai/tests -q

cd frontend
npm.cmd run build
```

## Example API Calls

로그인:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/api/auth/login
```

검색:

```powershell
Invoke-RestMethod `
  -Headers @{ Authorization = "Bearer local-dev-token" } `
  "http://127.0.0.1:8001/api/search?q=%23AI%20%26%20!%EC%9E%A5%ED%95%99%EA%B8%88"
```

구독 변경:

```powershell
Invoke-RestMethod `
  -Method Put `
  -ContentType "application/json" `
  -Headers @{ Authorization = "Bearer local-dev-token" } `
  -Body '{"source_ids":["src-sw","src-global-business"]}' `
  http://127.0.0.1:8001/api/settings/subscriptions
```
