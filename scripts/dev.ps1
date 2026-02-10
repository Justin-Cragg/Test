Write-Host "Starting Development Environment..." -ForegroundColor Cyan

# Set working directory to project root
if (Test-Path "$PSScriptRoot\..\backend") {
    Set-Location "$PSScriptRoot\.."
}

# 1. Ensure Redis is running
Write-Host "Checking Redis..." -ForegroundColor Yellow
$redisContainer = "corporate-job-cleanser-redis"
$redisRunning = docker inspect -f '{{.State.Running}}' $redisContainer 2>$null

if ($redisRunning -eq "true") {
    Write-Host "Redis is already running." -ForegroundColor Green
} else {
    Write-Host "Starting Redis..." -ForegroundColor Yellow
    docker start $redisContainer
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Redis container not found. Creating it..." -ForegroundColor Yellow
        docker run -d -p 6379:6379 --name $redisContainer redis:7-alpine
    }
}

# 2. Start Django Backend
Write-Host "Launching Backend..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "& .\venv\Scripts\Activate.ps1; cd backend; python manage.py runserver"

# 3. Start Celery Worker
Write-Host "Launching Celery Worker..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "& .\venv\Scripts\Activate.ps1; cd backend; python -m celery -A config worker --loglevel=info --pool=solo"

# 4. Start Frontend
Write-Host "Launching Frontend..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd frontend; npm run dev"

Write-Host "All services launched!" -ForegroundColor Green
