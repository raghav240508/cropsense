@echo off
cd /d "%~dp0"
echo ============================================================
echo   CropSense Online Ollama Tunnel (Free Cloudflare -> Vercel)
echo ============================================================
".venv\Scripts\python.exe" scripts\start_online_ollama.py %*
pause
