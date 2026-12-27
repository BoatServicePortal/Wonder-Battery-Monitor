@echo off
cd /d "%~dp0"
set "PY=C:\BatMON\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" monitor.py --no-ble
pause
