@echo off
TITLE Wi-Fi IDS Launcher
color 0A

echo ============================================================
echo      Wi-Fi Intrusion Detection System (IDS) SETUP
echo ============================================================
echo.

:: 1. Setup Virtual Environment
IF NOT EXIST ".venv" (
    echo [*] Creating new Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. Ensure Python is installed.
        pause
        exit /b %errorlevel%
    )
) ELSE (
    echo [*] Found existing virtual environment.
)

:: 2. Install dependencies
echo [*] Installing/Verifying dependencies...
call .venv\Scripts\activate
pip install -r requirements.txt --quiet

:: 3. Prompt for COM Port
echo.
echo [*] Available Serial Ports:
python -c "from serial.tools import list_ports; [print('  - ' + p.device) for p in list_ports.comports()]"
echo.

set /p COMPORT="Enter your ESP32/ESP8266 COM port (e.g., COM3) or press Enter for COM3: "
if "%COMPORT%"=="" set COMPORT=COM3

echo.
echo ============================================================
echo  Starting System...
echo ============================================================
echo.

:: 4. Start the Flask Dashboard in a new window
echo [*] Starting Flask Dashboard (http://localhost:5000)...
start "Wi-Fi IDS Dashboard (Flask)" cmd /k "call .venv\Scripts\activate && python app.py"

:: 5. Wait a second so dashboard can initiate
timeout /t 2 >nul

:: 6. Start the IDS Serial Script in a new window
echo [*] Starting IDS Packet Sniffer on %COMPORT%...
start "Wi-Fi IDS Sniffer (%COMPORT%)" cmd /k "call .venv\Scripts\activate && python wifi_ids.py %COMPORT%"

echo.
echo [*] Setup Complete! 
echo [*] A web browser will open shortly...
timeout /t 3 >nul
start http://localhost:5000

echo.
echo You can close this window now. The system is running in the background windows.
pause
