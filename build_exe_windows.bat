@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  call setup_windows.bat
  if errorlevel 1 exit /b 1
)
echo Building a *native desktop* EXE with PyInstaller for this Windows machine ...
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6.11"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name EAS_SPS_PINN --icon assets\enose_icon.ico --add-data "assets;assets" --collect-all torch --collect-all PySide6 --hidden-import eas_app.part1 --hidden-import eas_app.part2 --hidden-import eas_app.part3 --hidden-import eas_app.part4 --hidden-import eas_app.bonus --hidden-import eas_app.steps main.py
if errorlevel 1 goto fail
mkdir dist\EAS_SPS_PINN\data_archives 2>nul
copy /Y data_archives\*.zip dist\EAS_SPS_PINN\data_archives\ >nul
copy /Y README_PANDUAN.md dist\EAS_SPS_PINN\ >nul
echo.
echo [SUCCESS] Native EXE output: dist\EAS_SPS_PINN\EAS_SPS_PINN.exe
echo Please keep the entire dist\EAS_SPS_PINN folder: 3 dataset ZIPs are external to the EXE.
pause
exit /b 0
:fail
echo [ERROR] Windows build failed; use START_WITH_LOG.bat to diagnose.
pause
exit /b 1
