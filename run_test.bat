@echo off
REM Fast Test Version

cd /d "%~dp0"
call venv\Scripts\activate.bat

echo Running test pipeline (no audio)...
python scripts\master_pipeline.py --test --skip-audio

pause