# Run complete RAG Builder project
# 1. Start PostgreSQL & Redis (Docker)
# 2. Start Backend (FastAPI)
# 3. Start Frontend (Next.js)

Write-Host "Starting RAG Builder..." -ForegroundColor Cyan

# Start Docker services
Write-Host "`n[1/3] Starting PostgreSQL and Redis..." -ForegroundColor Yellow
docker-compose up -d postgres redis 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker not running or docker-compose failed. Ensure Docker Desktop is running." -ForegroundColor Red
    Write-Host "Falling back to existing services..." -ForegroundColor Yellow
}
Start-Sleep -Seconds 3

# Start Backend
Write-Host "`n[2/3] Starting Backend (port 8000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\backend'; .\venv\Scripts\Activate.ps1; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
Start-Sleep -Seconds 5

# Start Frontend
Write-Host "`n[3/3] Starting Frontend (port 3000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\frontend'; npm run dev"

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "RAG Builder is starting!" -ForegroundColor Green
Write-Host "  Frontend: http://localhost:3000" -ForegroundColor White
Write-Host "  Backend:  http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs: http://localhost:8000/api/docs" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Green
Write-Host "`nOpen http://localhost:3000 in your browser" -ForegroundColor Cyan
