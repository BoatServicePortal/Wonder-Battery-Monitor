@echo off
setlocal
cd /d "%~dp0"
title Wonder Battery Monitor - Fenstereinrichtung
if not exist "monitor.py" (
  echo FEHLER: Entpacke diese Dateien direkt in deinen bestehenden WonderBatteryMonitor-Ordner.
  echo Dort muss monitor.py liegen.
  pause
  exit /b 1
)
set "BATMON=C:\BatMON"
if not exist "%BATMON%\bmslib\" set /p "BATMON=Pfad zum vorhandenen BatMON-Ordner: "
if not exist "%BATMON%\bmslib\" (
  echo BatMON nicht gefunden.
  pause
  exit /b 1
)
set "PY=%BATMON%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%BATMON%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo Installiere einmalig die Desktop-Fensterbibliothek pywebview...
"%PY%" -m pip install "pywebview>=5,<7"
if errorlevel 1 goto failed
"%PY%" "%~dp0Setup-Fenster.py" "%BATMON%"
if errorlevel 1 goto failed
echo.
echo Fertig. Starte Wonder Battery Monitor ueber die Desktop-Verknuepfung.
echo Beende vorher die alte CMD-Anwendung mit STRG+C.
pause
exit /b 0
:failed
echo.
echo Einrichtung fehlgeschlagen. Bitte Screenshot von diesem Fenster senden.
pause
exit /b 1
