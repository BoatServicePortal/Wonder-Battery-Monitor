"""Reinstall the upstream BatMON dependency and set up the Wonder desktop app."""
from pathlib import Path, PurePosixPath
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://github.com/fl4p/batmon-ha/archive/refs/heads/master.zip"
SOURCE_ARCHIVE = ROOT / "BatMON-Quelle.zip"
TARGET = Path(r"C:\BatMON")

def run(args, cwd=None):
    subprocess.run([str(x) for x in args], cwd=cwd, check=True)

def get_source_zip():
    if SOURCE_ARCHIVE.is_file():
        print(f"Vorhandenes Quellarchiv wird verwendet: {SOURCE_ARCHIVE.name}", flush=True)
        return SOURCE_ARCHIVE
    print("Lade BatMON direkt von GitHub herunter ...", flush=True)
    tmp = SOURCE_ARCHIVE.with_suffix(".download")
    try:
        request = urllib.request.Request(SOURCE_URL, headers={"User-Agent":"Wonder-Battery-Monitor-Installer"})
        with urllib.request.urlopen(request, timeout=60) as response, tmp.open("wb") as file:
            shutil.copyfileobj(response, file)
        with zipfile.ZipFile(tmp) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("Das heruntergeladene Archiv ist beschädigt.")
        tmp.replace(SOURCE_ARCHIVE)
    finally:
        if tmp.exists():
            tmp.unlink()
    return SOURCE_ARCHIVE

def extract_source(archive_path, destination):
    """Use one staging folder, validate archive layout, preserve existing programs."""
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise RuntimeError(f"{destination} ist nicht leer. Bestehende Dateien werden nicht überschrieben.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wonder-install-", dir=destination.parent) as temp:
        staging = Path(temp)
        with zipfile.ZipFile(archive_path) as archive:
            for info in archive.infolist():
                name = PurePosixPath(info.filename)
                mode = info.external_attr >> 16
                if name.is_absolute() or ".." in name.parts or "\\" in info.filename or ":" in info.filename or stat.S_ISLNK(mode):
                    raise RuntimeError("Unsicherer Pfad im BatMON-Archiv.")
                if not name.parts:
                    raise RuntimeError("Leerer Pfad im BatMON-Archiv.")
            archive.extractall(staging)
        roots = [p for p in staging.iterdir()
                 if p.is_dir() and (p/"main.py").is_file() and (p/"requirements.txt").is_file()
                 and (p/"bmslib"/"models"/"daly.py").is_file()]
        if len(roots) != 1:
            raise RuntimeError("Das Archiv enthält keinen eindeutigen gültigen BatMON-Quellordner.")
        if destination.exists():
            destination.rmdir()
        roots[0].rename(destination)

def main():
    if os.name != "nt":
        raise RuntimeError("Dieses Installationsskript ist für Windows vorgesehen.")
    if sys.version_info < (3,10):
        raise RuntimeError("Python ab Version 3.10 erforderlich; empfohlen wird Python 3.12.")
    if not (ROOT/"monitor.py").is_file():
        raise RuntimeError("ZIP vollständig entpacken; monitor.py fehlt.")
    target = TARGET
    if not (target/"bmslib"/"models"/"daly.py").is_file():
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            raise RuntimeError("C:\\BatMON existiert, ist aber keine vollständige Installation. "
                               "Sichere/benenne den Ordner zunächst manuell um und starte erneut.")
        extract_source(get_source_zip(),target)
        print(f"BatMON wiederhergestellt: {target}",flush=True)
    else:
        print("BatMON-Installation vorhanden; Quelldateien bleiben unverändert.",flush=True)
    py = target/"venv"/"Scripts"/"python.exe"
    if not py.is_file():
        alternate = target/".venv"/"Scripts"/"python.exe"
        if alternate.is_file():
            py = alternate
        else:
            print("Erstelle Python-Umgebung ...",flush=True)
            run([sys.executable,"-m","venv",target/"venv"])
    if not py.is_file():
        raise RuntimeError("Python-Umgebung konnte nicht erstellt werden.")
    check = subprocess.run([str(py),"-c","import bleak; from bmslib.models.daly import DalyBt"],
                           cwd=target,capture_output=True)
    if check.returncode:
        print("Installiere BatMON-Abhängigkeiten ...",flush=True)
        run([py,"-m","pip","install","-r",target/"requirements.txt"],cwd=target)
        run([py,"-c","import bleak; from bmslib.models.daly import DalyBt"],cwd=target)
    else:
        print("BatMON-Abhängigkeiten sind bereits vorhanden.",flush=True)
    print("Installiere Desktop-Fensterbibliothek ...",flush=True)
    run([py,"-m","pip","install","pywebview>=5,<7"])
    run([py,ROOT/"Setup-Fenster.py",target],cwd=ROOT)
    print("\nFERTIG: Starte Wonder Battery Monitor über die neue Desktop-Verknüpfung.",flush=True)
    if SOURCE_ARCHIVE.is_file():
        print("Das heruntergeladene BatMON-Quellarchiv liegt zur Sicherung im Programmordner.",flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as error:
        print(f"\nINSTALLATION ABGEBROCHEN: {error}",file=sys.stderr,flush=True)
        sys.exit(1)
