@echo off
cd /d "%~dp0\.."
if not exist output mkdir output
.venv\Scripts\python.exe -m universal_file_engine.cli examples\data\sample.csv output\sample.normalized.json --format json
pause
