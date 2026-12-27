"""Create standard Windows shortcuts using Windows Script Host through PowerShell."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

def main():
    root=Path(__file__).resolve().parent
    batmon=Path(sys.argv[1]).resolve()
    pyw=Path(sys.executable).with_name("pythonw.exe")
    if not pyw.is_file():
        fallback=Path(sys.base_prefix)/"pythonw.exe"
        if fallback.is_file() and sys.prefix==sys.base_prefix: pyw=fallback
        else: raise RuntimeError("pythonw.exe fehlt in der gewählten Python-Umgebung.")
    if not (batmon/"bmslib").is_dir(): raise RuntimeError("BatMON-Ordner fehlerhaft.")
    if not (root/"monitor.py").is_file(): raise RuntimeError("monitor.py fehlt.")
    if importlib.util.find_spec("webview") is None: raise RuntimeError("pywebview wurde nicht installiert.")
    env=dict(os.environ,WONDER_PYTHONW=str(pyw),WONDER_DIR=str(root),WONDER_BATMON=str(batmon))
    command=r"""
$ErrorActionPreference = 'Stop'
$ws = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath('Desktop')
foreach ($folder in @($env:WONDER_DIR, $desk)) {
    if (-not (Test-Path -LiteralPath $folder)) { continue }
    $link = $ws.CreateShortcut((Join-Path $folder 'Wonder Battery Monitor.lnk'))
    $link.TargetPath = $env:WONDER_PYTHONW
    $link.Arguments = ('"{0}" --batmon "{1}"' -f (Join-Path $env:WONDER_DIR 'WonderWindow.pyw'), $env:WONDER_BATMON)
    $link.WorkingDirectory = $env:WONDER_DIR
    $link.Description = 'Wonder Battery Monitor - lokale Batterieueberwachung'
    $link.Save()
}
"""
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],env=env,check=True)
    print("Verknuepfungen im Programmordner und auf dem Desktop erstellt.")
if __name__=="__main__": main()
