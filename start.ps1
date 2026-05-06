# Attempt to kill any hanging backend processes using the database
Write-Host "Cleaning up existing sessions..." -ForegroundColor Gray
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*project69*" } | Stop-Process -Force -ErrorAction SilentlyContinue

# Refresh database if possible (schema protection)
try {
    if (Test-Path "backend/cars.db") { 
        Remove-Item "backend/cars.db" -Force -ErrorAction Stop
        Write-Host "Database refreshed." -ForegroundColor Green
    }
} catch {
    Write-Host "Note: Database is active. Skipping refresh." -ForegroundColor Yellow
}

Write-Host "Checking ports..." -ForegroundColor Gray
$ports = @(3000, 8005)
foreach ($port in $ports) {
    if (Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue) {
        Write-Warning "Port $port is already in use. Please close the other application before running."
    }
}

Write-Host "Starting Backend (activating virtual environment)..." -ForegroundColor Cyan
# Check if venv exists, if not create it (failsafe)
if (-Not (Test-Path "backend\venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Gray
    cd backend
    python -m venv venv
    .\venv\Scripts\activate
    python -m pip install fastapi uvicorn sqlalchemy pydantic python-multipart passlib[bcrypt] "bcrypt==3.2.0" python-jose[cryptography] requests
    cd ..
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd backend; .\venv\Scripts\activate; python -m uvicorn main:app --reload --host 0.0.0.0 --port 8005"

Write-Host "Starting Frontend Server..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd frontend; python -m http.server 3000"

Write-Host "CarInfo Hub is launching at http://127.0.0.1:3000" -ForegroundColor Yellow
Start-Process "http://127.0.0.1:3000"
