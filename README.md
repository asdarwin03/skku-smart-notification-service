# SKKU:SNS Demo

SRS 기반 SKKU:SNS 풀스택 로컬 데모입니다. `ai/`, `backend/`, `frontend/`가 분리되어 있으며 실제 SSO, MongoDB, LLM, 푸시 서비스는 로컬 목 구현으로 대체했습니다.

This repository is safe to publish as a demo: all users, student IDs, notices, URLs, and authentication tokens are fictional examples.

## Demo Account

The login button calls a local demo auth endpoint. It does not implement real SSO and returns this sample user:

```json
{
  "student_id": "2026000000",
  "name": "Demo Student",
  "college": "소프트웨어융합대학",
  "department": "소프트웨어학과"
}
```

The demo token is `demo-token`. It is intentionally simple and must not be used as a production authentication pattern.

## Backend

Recommended:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1
```

The script creates `.venv`, installs `backend/requirements.txt`, and runs Uvicorn with the virtual environment Python. This avoids accidentally using the Windows Store Python launcher.

If port `8000` is already in use, either stop the existing backend process or run on another port:

```powershell
$env:BACKEND_PORT=8001
powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1
```

Manual:

```powershell
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH="..\ai;."
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`

## AI Configuration

By default the app uses local deterministic fallback logic, so it runs without an API key. To use a real LLM, copy `.env.example` to `.env` at the repository root and fill in the settings:

```powershell
Copy-Item .env.example .env
```

```env
AI_PROVIDER=openai-compatible
AI_API_KEY=replace-with-your-api-key
AI_API_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
AI_TIMEOUT_SECONDS=20
```

The AI module calls a Chat Completions compatible endpoint at:

```text
{AI_API_BASE_URL}/chat/completions
```

If the API key is missing, `AI_PROVIDER=local`, or the remote request fails, the backend falls back to local summary and keyword tag classification so the demo remains usable.

## Crawler Configuration

The backend serves notices from its current in-memory store. It does not crawl during normal feed/search requests. A background scheduler can periodically crawl configured SKKU source URLs and upsert new or changed notices:

```env
CRAWLER_ENABLED=true
CRAWLER_INTERVAL_SECONDS=3600
CRAWLER_MAX_ITEMS_PER_SOURCE=10
```

Manual endpoints are also available for demos:

```text
GET  /api/crawl/status
POST /api/crawl/run
POST /api/crawl/rebuild
```

`/api/crawl/rebuild` clears the current in-memory notices, bookmarks, notifications, and read state, then crawls the configured sources again. New summaries and tags are generated as the crawled notices are inserted.

## JSON Storage

Generated notices and AI summaries are persisted to:

```text
backend/storage/notices.json
```

You can override the directory with:

```env
SKKU_SNS_STORAGE_DIR=backend/storage
```

The JSON file is ignored by Git because it is generated runtime data. The `backend/storage/.gitkeep` file keeps the directory in the repository.

Shortcut:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1
```

## Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open the Vite local URL and use the demo login button.

Shortcut:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-frontend.ps1
```

## Verification

```powershell
$env:PYTHONPATH="backend;ai"
python -m pytest backend/tests ai/tests -q

cd frontend
npm.cmd run build
```

## Example API Calls

Login:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/auth/login
```

Search notices:

```powershell
Invoke-RestMethod `
  -Headers @{ Authorization = "Bearer demo-token" } `
  "http://127.0.0.1:8000/api/search?q=%23AI%20%26%20!%EC%9E%A5%ED%95%99%EA%B8%88"
```

Update subscriptions:

```powershell
Invoke-RestMethod `
  -Method Put `
  -ContentType "application/json" `
  -Headers @{ Authorization = "Bearer demo-token" } `
  -Body '{"source_ids":["src-sw","src-global-business"]}' `
  http://127.0.0.1:8000/api/settings/subscriptions
```

## Public Repository Notes

- Seed data is fictional and intended only for UI/API demonstration.
- The backend persists generated notice summaries to local JSON for demo use.
- Production integrations would replace the simulated SSO, local AI functions, JSON storage, and mock notifications.
