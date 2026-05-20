from pathlib import Path


def test_backend_run_script_prefers_project_virtualenv():
    script = Path("scripts/run-backend.ps1").read_text(encoding="utf-8")

    assert "$VenvPython" in script
    assert "$PythonCandidates" in script
    assert "WindowsApps" in script
    assert "Get-Content .env" in script
    assert "BACKEND_PORT" in script
    assert "Get-NetTCPConnection" in script
    assert "netstat -ano" in script
    assert "requirements.txt" in script
    assert "python -m uvicorn" not in script
