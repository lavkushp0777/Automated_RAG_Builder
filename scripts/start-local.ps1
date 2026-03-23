# Run RAG Builder locally - Windows PowerShell
# Usage: .\scripts\start-local.ps1

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $projectRoot

Write-Host "=== RAG Builder - Local Setup ===" -ForegroundColor Cyan

# Check Docker
$dockerRunning = $false
try {
    docker ps 2>$null | Out-Null
    $dockerRunning = $true
} catch {}

if ($dockerRunning) {
    Write-Host "`n[1/5] Starting PostgreSQL and Redis (Docker)..." -ForegroundColor Yellow
    docker run -d --name rag-postgres -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=rag_builder postgres:16-alpine 2>$null
    docker run -d --name rag-redis -p 6379:6379 redis:7-alpine 2>$null
    Write-Host "   Done." -ForegroundColor Green
} else {
    Write-Host "`n[1/5] Docker not running. Make sure PostgreSQL and Redis are running on localhost." -ForegroundColor Yellow
}

# Backend setup
Write-Host "`n[2/5] Setting up backend..." -ForegroundColor Yellow
Set-Location backend
if (-not (Test-Path "venv")) {
    python -m venv venv
}
& .\venv\Scripts\Activate.ps1
pip install -q -r requirements-minimal.txt
if (-not (Test-Path ".env")) {
    Copy-Item "..\.env.example" ".env"
    Write-Host "   Created .env - ADD YOUR OPENAI_API_KEY!" -ForegroundColor Red
}
Set-Location $projectRoot

# Frontend setup
Write-Host "`n[3/5] Setting up frontend..." -ForegroundColor Yellow
Set-Location frontend
if (-not (Test-Path "node_modules")) {
    npm install
}
if (-not (Test-Path ".env.local")) {
    "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" | Out-File -FilePath ".env.local" -Encoding utf8
}
Set-Location $projectRoot

Write-Host "`n[4/5] Ready! Start the servers:" -ForegroundColor Green
Write-Host ""
Write-Host "  Terminal 1 - Backend:" -ForegroundColor Cyan
Write-Host "    cd backend"
Write-Host "    .\venv\Scripts\Activate.ps1"
Write-Host "    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
Write-Host ""
Write-Host "  Terminal 2 - Frontend:" -ForegroundColor Cyan
Write-Host "    cd frontend"
Write-Host "    npm run dev"
Write-Host ""
Write-Host "  Then open: http://localhost:3000" -ForegroundColor Green
Write-Host ""
