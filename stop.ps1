# AI Healthcare Assistant - Docker Stop Script
# Run this script to stop all running Docker services

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Stopping AI Healthcare Assistant" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Stopping Docker Compose services..." -ForegroundColor Yellow
docker-compose down

Write-Host ""
Write-Host "✓ All services stopped" -ForegroundColor Green
Write-Host ""
Write-Host "To remove all data (database), run: docker-compose down -v" -ForegroundColor Yellow
