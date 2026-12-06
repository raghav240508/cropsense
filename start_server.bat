@echo off
cd /d "%~dp0"
echo ============================================================
echo   Starting CropSense AI Full-Stack Server (FastAPI + ML + MySQL + Ollama)
echo ============================================================

where ollama >nul 2>&1
if %errorlevel%==0 (
    ".venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=1)" >nul 2>&1
    if errorlevel 1 (
        echo Starting local Ollama server in background...
        start "CropSense Ollama" /min ollama serve
        timeout /t 3 /nobreak >nul
    ) else (
        echo Local Ollama daemon is already running on http://127.0.0.1:11434
    )
) else (
    echo [Note] Ollama CLI not found on PATH; AI Concierge will use built-in CropSense engine.
)

echo.
echo Web App:   http://127.0.0.1:8000
echo API Docs:  http://127.0.0.1:8000/docs
echo Ollama AI: http://127.0.0.1:11434
echo.
".venv\Scripts\python.exe" main.py
pause
