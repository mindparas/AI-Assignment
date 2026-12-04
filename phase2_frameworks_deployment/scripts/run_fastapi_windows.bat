@echo off
cd /d "%~dp0\.."
if not exist ".venv\Scripts\python.exe" (echo Run setup_and_run_windows.bat first.& exit /b 1)
.venv\Scripts\python.exe -m uvicorn --app-dir apps\fastapi app:app --reload --host 127.0.0.1 --port 8001
