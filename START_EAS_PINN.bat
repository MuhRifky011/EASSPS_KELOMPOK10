@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo First launch: installing required packages ...
  call setup_windows.bat
  if errorlevel 1 exit /b 1
)
if not exist "data_archives\gas+sensor+array+under+dynamic+gas+mixtures.zip" (
 echo Dataset UCI322 is missing from data_archives.
 pause
 exit /b 1
)
echo Starting native PySide6 dashboard (NO Streamlit or localhost) ...
start "EAS SPS PINN" ".venv\Scripts\pythonw.exe" main.py
exit /b 0
