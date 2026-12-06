@echo off
cd /d "%~dp0"
echo ============================================================
echo   CropSense MySQL 8.0 Database Initialization
echo ============================================================
echo This creates cropsense_db, 7 tables, 22 crops, and demo users.
echo.
".venv\Scripts\python.exe" scripts\db_setup.py --save-env
echo.
pause
