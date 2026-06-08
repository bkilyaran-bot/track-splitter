@echo off
if not exist venv (
    echo Virtual environment not found. Please run install.bat first.
    pause
    exit /b 1
)

:: Start server in background (no console window)
start "" /b "%~dp0venv\Scripts\pythonw.exe" "%~dp0app.py"

:: Wait 5 seconds then open browser
echo Starting Track Splitter...
timeout /t 5 /nobreak >nul
start "" http://localhost:5000
