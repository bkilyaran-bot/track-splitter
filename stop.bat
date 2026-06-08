@echo off
echo Stopping Track Splitter...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000 "') do (
    taskkill /pid %%a /f >nul 2>&1
)
echo Done. Track Splitter has been stopped.
timeout /t 2 /nobreak >nul
