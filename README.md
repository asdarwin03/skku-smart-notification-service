# SKKU:SNS Demo

SRS 기반 SKKU:SNS 풀스택 로컬 데모입니다. `ai/`, `backend/`, `frontend/`가 분리되어 있으며 실제 SSO, MongoDB, LLM, 푸시 서비스는 로컬 목 구현으로 대체했습니다.

This repository is safe to publish as a demo: all users, student IDs, notices, URLs, and authentication tokens are fictional examples.

## Demo Account

The login button calls a simulated SSO endpoint. It returns this sample user:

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

```powershell
cd backend
python -m pip install -r requirements.txt
$env:PYTHONPATH="..\ai;."
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`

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

Open the Vite local URL and use the SKKU SSO demo login button.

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
- The backend repository is in-memory; data resets when the server restarts.
- Production integrations would replace the simulated SSO, local AI functions, in-memory storage, and mock notifications.
