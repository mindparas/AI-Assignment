@echo off
setlocal
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Creating virtual environment...
    py -3.14 -m venv .venv 2>nul
    if errorlevel 1 py -3.13 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 (
        echo Could not create virtual environment. Install Python 3.13 or 3.14 first.
        exit /b 1
    )
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -e .
if errorlevel 1 (
    echo Dependency installation failed. Check your Python version and internet connection.
    exit /b 1
)

if not exist .env copy .env.example .env >nul

echo.
echo Running Phase 3 projects...
python -m learning_lab.cli run-all
if errorlevel 1 exit /b 1

echo.
echo Setup and Phase 3 run completed.
echo To enable transformer embeddings: python -m pip install -e ".[embeddings]"
echo To run Phase 4: configure .env, then run python -m learning_lab.cli llm-benchmark
pause
