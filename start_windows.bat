@echo off
setlocal
cd /d "%~dp0"

echo ==============================================
echo   ARBITRAGE MARKET TERMINAL - LOCAL PAPER MODE
echo ==============================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating isolated Python environment...
    py -3 -m venv .venv
    if errorlevel 1 (
        echo Python launcher failed. Trying python...
        python -m venv .venv
        if errorlevel 1 goto :failed
    )
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :failed

python -m pip install -r requirements.txt
if errorlevel 1 goto :failed

python -m streamlit run app.py --server.address 127.0.0.1
exit /b %errorlevel%

:failed
echo.
echo Startup failed. Check Python installation and internet connection.
pause
exit /b 1
