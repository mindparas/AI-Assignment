@echo off
cd /d "%~dp0\.."
if not exist ".venv\Scripts\python.exe" (echo Run setup_and_run_windows.bat first.& exit /b 1)
.venv\Scripts\python.exe apps\django_poc\manage.py migrate --noinput
.venv\Scripts\python.exe apps\django_poc\manage.py runserver 127.0.0.1:8004
