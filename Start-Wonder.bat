@echo off
setlocal
cd /d "%~dp0"
title Wonder Battery Monitor
set "BATMON=C:\BatMON"
if not exist "%BATMON%\bmslib\" (
  echo BatMON wurde nicht in C:\BatMON gefunden.
  set /p "BATMON=Bitte den vollstaendigen Pfad zum BatMON-Ordner eingeben: "
)
if not exist "%BATMON%\bmslib\" (
  echo FEHLER: bmslib fehlt. Bitte den Ordner mit main.py und bmslib angeben.
  pause
  exit /b 1
)
set "PY=%BATMON%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%BATMON%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo.
echo BatMON: %BATMON%
echo Bitte die alte BatMON-Anwendung und die SMART BMS Handy-App beenden.
echo Das Fenster muss waehrend der Messung geoeffnet bleiben.
echo.
"%PY%" -c "import bleak" 
if errorlevel 1 (
  echo FEHLER: Bleak fehlt in der gewaehlten Python-Umgebung.
  echo Siehe README.txt oder installiere BatMON-Abhaengigkeiten im bestehenden venv.
  pause
  exit /b 1
)
"%PY%" monitor.py --batmon "%BATMON%"
echo.
echo Monitor beendet. Bei einem Fehler siehe die Meldung oben.
pause
