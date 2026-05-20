$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

$EnvPath = Join-Path (Get-Location) ".env"
if (Test-Path $EnvPath) {
  Get-Content .env | ForEach-Object {
    $Line = $_.Trim()
    if (-not $Line -or $Line.StartsWith("#") -or -not $Line.Contains("=")) {
      return
    }
    $Key, $Value = $Line.Split("=", 2)
    $Key = $Key.Trim()
    $Value = $Value.Trim().Trim('"').Trim("'")
    if ($Key -and -not [Environment]::GetEnvironmentVariable($Key, "Process")) {
      [Environment]::SetEnvironmentVariable($Key, $Value, "Process")
    }
  }
}

$VenvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
  $PythonCandidates = @()
  $LocalPythonRoot = Join-Path $env:LOCALAPPDATA "Programs\Python"
  if (Test-Path $LocalPythonRoot) {
    $PythonCandidates += Get-ChildItem $LocalPythonRoot -Recurse -Filter python.exe -ErrorAction SilentlyContinue |
      Where-Object { $_.FullName -notmatch "\\venv\\|\\WindowsApps\\" } |
      Sort-Object FullName -Descending |
      ForEach-Object { $_.FullName }
  }
  $PythonCandidates += @("python", "py")

  $BasePython = $null
  foreach ($Candidate in $PythonCandidates) {
    try {
      & $Candidate -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null
      if ($LASTEXITCODE -eq 0) {
        $BasePython = $Candidate
        break
      }
    } catch {
      continue
    }
  }

  if (-not $BasePython) {
    throw "Python 3.11+ 실행 파일을 찾지 못했습니다. python.org 또는 Microsoft Store가 아닌 일반 Python 설치를 확인해주세요."
  }

  & $BasePython -m venv .venv
}

& $VenvPython -m pip install -r backend\requirements.txt

$BackendPort = if ($env:BACKEND_PORT) { [int]$env:BACKEND_PORT } else { 8000 }
$PortOwner = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $BackendPort -ErrorAction SilentlyContinue |
  Select-Object -First 1
$PortOwnerPid = if ($PortOwner) { $PortOwner.OwningProcess } else { $null }
if (-not $PortOwnerPid) {
  $NetstatLine = netstat -ano | Select-String -Pattern "127\.0\.0\.1:$BackendPort\s+.*\s+LISTENING\s+(\d+)" | Select-Object -First 1
  if ($NetstatLine -and $NetstatLine.Matches.Count -gt 0) {
    $PortOwnerPid = [int]$NetstatLine.Matches[0].Groups[1].Value
  }
}
if ($PortOwnerPid) {
  $Process = Get-Process -Id $PortOwnerPid -ErrorAction SilentlyContinue
  $ProcessLabel = if ($Process) { "$($Process.ProcessName) (PID $($Process.Id))" } else { "PID $PortOwnerPid" }
  throw "127.0.0.1:$BackendPort 는 이미 $ProcessLabel 이 사용 중입니다. 기존 서버를 종료하거나 `$env:BACKEND_PORT=8001; powershell -ExecutionPolicy Bypass -File scripts\run-backend.ps1 처럼 다른 포트를 지정하세요."
}

Set-Location (Join-Path $PSScriptRoot "..\backend")
$env:PYTHONPATH = "..\ai;."
& $VenvPython -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort
