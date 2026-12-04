@echo off
setlocal
cd /d "%~dp0\.."

echo ================================================
echo Python Engineering - Phase 1 and Phase 2 setup
echo ================================================

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if not errorlevel 1 py -3.14 -m venv .venv 2>nul
    if not exist ".venv\Scripts\python.exe" python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (echo Could not create the virtual environment.& goto :failed)

call .venv\Scripts\activate.bat
python -c "import sys; v=sys.version_info; print('Using Python', sys.version.split()[0]); assert (3,12) <= (v.major,v.minor) < (3,15), 'Use Python 3.12, 3.13, or 3.14.'" || goto :failed
python -m pip install --upgrade pip || goto :failed
python -m pip install -e ".[all-frameworks,dev]" || goto :failed

echo.
echo Running the automated tests...
python -m pytest -q || goto :failed

echo.
echo Setup and tests completed. Select a POC to launch:
echo 1. FastAPI  - http://127.0.0.1:8001/docs
echo 2. Flask    - http://127.0.0.1:8002
echo 3. Django   - http://127.0.0.1:8004
echo 4. Streamlit - http://127.0.0.1:8501
echo 5. Gradio   - http://127.0.0.1:7860
echo 6. Exit
set /p choice="Enter choice (1-6): "
if "%choice%"=="1" call scripts\run_fastapi_windows.bat
if "%choice%"=="2" call scripts\run_flask_windows.bat
if "%choice%"=="3" call scripts\run_django_windows.bat
if "%choice%"=="4" call scripts\run_streamlit_windows.bat
if "%choice%"=="5" call scripts\run_gradio_windows.bat
if "%choice%"=="6" exit /b 0
exit /b 0

:failed
echo.
echo Setup failed. Check the error above. Ensure Python 3.12-3.14 and internet access are available.
pause
exit /b 1
