@echo off
echo ==========================================
echo   SmartGrade - Backend Server Startup
echo ==========================================
echo.

cd /d "%~dp0server"

echo Checking if virtual environment exists...
if exist venv (
    echo Activating virtual environment...
    call venv\Scripts\activate
) else (
    echo No virtual environment found, using system Python
)

echo.
echo Starting FastAPI server...
echo Server will be available at http://localhost:8000
echo Press Ctrl+C to stop the server
echo.

python run.py
