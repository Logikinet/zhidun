param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"
$envExample = Join-Path $root ".env.example"
$envFile = Join-Path $root ".env"

if (-not (Test-Path $envFile) -and (Test-Path $envExample)) {
    Copy-Item $envExample $envFile
    Write-Host "Created .env from .env.example" -ForegroundColor Yellow
}

$backendCmd = if ($SkipInstall) {
    "cd `"$backendDir`"; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
} else {
    "cd `"$backendDir`"; python -m pip install -r requirements.txt; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
}

$frontendCmd = if ($SkipInstall) {
    "cd `"$frontendDir`"; npm run dev -- --host 0.0.0.0 --port 5173"
} else {
    "cd `"$frontendDir`"; npm install; npm run dev -- --host 0.0.0.0 --port 5173"
}

Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", $backendCmd | Out-Null
Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", $frontendCmd | Out-Null

Write-Host ""
Write-Host "Started. Two terminals were opened." -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173"
Write-Host "Backend : http://localhost:8000"
Write-Host "Docs    : http://localhost:8000/docs"
