$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Virtual environment not found at $venvPython. See README.md for setup instructions."
}

Write-Host "Starting RootTrace FastAPI backend on http://127.0.0.1:8000 ..."
$backend = Start-Process -FilePath $venvPython `
    -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $repoRoot -PassThru

try {
    Start-Sleep -Seconds 1
    Write-Host "Starting RootTrace Vite dev server on http://127.0.0.1:5173 (proxies /api -> :8000) ..."
    Push-Location (Join-Path $repoRoot "frontend")
    try {
        npm run dev
    } finally {
        Pop-Location
    }
} finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Stopping backend process $($backend.Id) ..."
        Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
    }
}
