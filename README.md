# Wonder Battery Monitor

Lokaler Windows-Monitor für zwei parallel geschaltete Bluetooth-BMS (DALY-kompatibel). Deutsche Dark-Mode-Oberfläche, eigenes Desktop-Fenster und lokale Messwert-Historie. Kein Emulator, Docker oder Home Assistant erforderlich.

## Download und Installation

**[WonderBatteryMonitor-Komplettarchiv.zip herunterladen](https://github.com/BoatServicePortal/Wonder-Battery-Monitor/raw/refs/heads/main/WonderBatteryMonitor-Komplettarchiv.zip)**

1. Das ZIP vollständig nach `C:\WonderBatteryMonitor` entpacken.
2. `LIES-MICH-ZUERST.txt` lesen und `INSTALLIEREN.bat` starten.
3. Die Desktop-Verknüpfung Wonder Battery Monitor öffnen.
4. Bluetooth aktivieren, andere BMS-Apps schließen und beide BMS in der Einrichtung zuordnen.
5. Die tatsächliche Nennkapazität pro Akku und die passende Nennspannung einstellen. Die Werte 280/560 Ah und 12,8 V sind konfigurierbare Beispielwerte, keine automatisch ausgelesenen Nennwerte. Bei zwei 280-Ah-Akkus sind 280/280 Ah einzustellen.

## Funktionen

- BLE-Gerätesuche und Verbindungsdiagnose, Gerätezuordnung per Name oder MAC
- Einzelwerte für Spannung, Strom, Ladezustand, Zellspannungen und Temperatur
- Kapazitätsgewichteter Gesamt-SOC, Gesamtstrom, Leistung, Kapazität und geschätzte Restlaufzeit
- Lokale Historie, keine Cloud; fehlende Live-Daten werden gekennzeichnet
- BMS-Schutzparameter werden nicht verändert

## Voraussetzungen und Tests

Windows, Bluetooth LE, Python und [BatMON (fl4p/batmon-ha)](https://github.com/fl4p/batmon-ha). Die Installation verwendet vorhandene Komponenten oder lädt erforderliche Abhängigkeiten nach; eine Internetverbindung ist dafür erforderlich. Das Archiv enthält den Wonder-Quellcode, die Installationsskripte und Anleitungen, jedoch nicht die externen Abhängigkeiten.

Die Softwaretests sind in [TESTERGEBNIS.txt](TESTERGEBNIS.txt) dokumentiert. Windows-Hardware, WebView2 und reale BLE-Verbindungen wurden in der Entwicklungsumgebung nicht direkt getestet. Kompatibilität hängt vom BMS-Modell ab. Die App dient zur Anzeige und ersetzt keine BMS-Schutzfunktion.

Ausführliche Anleitung: [LIES-MICH-ZUERST.txt](LIES-MICH-ZUERST.txt). Persönliche Einstellungen und Messdaten sind nicht enthalten.
