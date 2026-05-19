$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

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

Set-Location (Join-Path $PSScriptRoot "..\backend")
$env:PYTHONPATH = "..\ai;."
& $VenvPython -m uvicorn app.main:app --host 127.0.0.1 --port 8000
