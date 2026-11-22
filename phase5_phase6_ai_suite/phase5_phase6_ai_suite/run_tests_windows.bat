@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup_and_run_windows.bat first.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
pip install -r requirements-dev.txt
python -m pytest -q
pause
