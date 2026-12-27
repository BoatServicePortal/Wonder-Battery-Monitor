@echo off
setlocal
cd /d "%~dp0"
title Wonder Battery Monitor - Komplettinstallation
if not exist "monitor.py" (
  echo FEHLER: ZIP komplett entpacken. monitor.py fehlt.
  pause
  exit /b 1
)
echo Wonder Battery Monitor - Komplettinstallation
echo Bitte alte BatMON- und Wonder-Fenster vor der Installation beenden.
echo.
py -3.12 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  py -3.12 "%~dp0Installieren.py"
  goto finished
)
python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  python "%~dp0Installieren.py"
  goto finished
)
py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0Installieren.py"
  goto finished
)
echo Python wurde nicht gefunden. Bitte Python 3.12 fuer Windows installieren.
echo https://www.python.org/downloads/windows/
echo Bei Installation Add python.exe to PATH aktivieren.
pause
exit /b 1
:finished
if errorlevel 1 (
  echo.
  echo Die Einrichtung ist fehlgeschlagen. Bitte Fehlermeldung oben beachten.
  pause
  exit /b 1
)
echo.
echo Fertig. Du kannst dieses Fenster schliessen.
pause
