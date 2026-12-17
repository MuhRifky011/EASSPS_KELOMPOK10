@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo  EAS SPS PINN - Install Windows environment
 echo ==========================================
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3.12 -m venv .venv 2>nul
    if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv 2>nul
    if not exist ".venv\Scripts\python.exe" py -3.10 -m venv .venv 2>nul
    if not exist ".venv\Scripts\python.exe" py -m venv .venv
  ) else (
    python -m venv .venv
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python is missing. Install 64-bit Python 3.10+ first.
  pause
  exit /b 1
)
echo Installing required packages (PySide6, NumPy, Pandas, Torch, etc.) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
echo.
echo [SUCCESS] Dependencies installed.
echo Next: double-click START_EAS_PINN.bat
pause
exit /b 0
:fail
echo [ERROR] Installation failed. Check the messages above.
pause
exit /b 1
