@echo off
setlocal
cd /d "%~dp0"
docker info >nul 2>&1
if errorlevel 1 (
  echo Start Docker Desktop with Linux containers, then try again.
  pause
  exit /b 1
)
python scripts\demo_ai.py --open
if errorlevel 1 (
  echo Please review the startup output above.
  pause
  exit /b 1
)
