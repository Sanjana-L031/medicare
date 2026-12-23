# AI Healthcare Assistant - Docker Startup Script
# Run this script to start all services with Docker

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "AI Healthcare Assistant - Docker" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "Checking Docker..." -ForegroundColor Yellow
$dockerRunning = docker info 2>$null
if (-not $dockerRunning) {
    Write-Host "ERROR: Docker is not running!" -ForegroundColor Red
    Write-Host "Please start Docker Desktop and try again." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host "✓ Docker is running" -ForegroundColor Green

# Check if .env file exists, if not copy from .env.docker
if (-not (Test-Path ".env")) {
    Write-Host ""
    Write-Host "Creating .env file from .env.docker..." -ForegroundColor Yellow
    Copy-Item ".env.docker" ".env"
    Write-Host "✓ .env file created" -ForegroundColor Green
    Write-Host ""
    Write-Host "IMPORTANT: Edit .env file if you need to change configuration" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Starting services with Docker Compose..." -ForegroundColor Yellow
Write-Host ""

# Start Docker Compose
docker-compose up --build

# If user pressed Ctrl+C, clean up
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Services stopped successfully" -ForegroundColor Green
}
