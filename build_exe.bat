@echo off
echo ========================================
echo TallyBot - Build Executables
echo ========================================
echo.

echo Activating virtual environment...
call D:\VENV\gpu_torch\Scripts\Activate.ps1

echo.
echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Building Setup Tool...
pyinstaller setup_tool.spec --clean

echo.
echo Building System Tray Monitor...
pyinstaller monitor_tool.spec --clean

echo.
echo ========================================
echo Build complete!
echo ========================================
echo.
echo Output files:
echo   - dist\TallyBot_Setup.exe
echo   - dist\TallyBot_Monitor.exe
echo.
pause
