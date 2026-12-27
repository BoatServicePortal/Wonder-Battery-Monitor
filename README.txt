WONDER BATTERY MONITOR 1.0
========================
Lokale Windows-Webanwendung für Wonderwall. Keine Cloud, kein Emulator,
kein Home Assistant, kein MQTT, kein Docker.

SCHNELLSTART (Windows 10/11)
1. ZIP vollständig entpacken, z.B. nach C:\WonderBatteryMonitor.
2. Altes BatMON-CMD-Fenster mit STRG+C beenden. SMART BMS auf dem
   Handy schließen, Bluetooth am Handy vorübergehend ausschalten.
3. Bluetooth am Windows-PC einschalten.
4. Start-Wonder.bat doppelklicken. Kein Administrator notwendig.
   Es wird die bereits installierte Python-Umgebung von C:\BatMON\venv
   verwendet; bei abweichendem Ordner fragt das Skript nach dem Pfad.
5. Die Oberfläche öffnet sich im Standardbrowser:
   http://127.0.0.1:8765/
   (Falls nicht, Adresse manuell öffnen.) CMD geöffnet lassen.
6. Unter Bluetooth & Einrichtung warten, bis der Scan abgeschlossen ist.
   Wenn beide BMS unter ihrem Namen gefunden werden, werden sie direkt
   angesprochen. Andernfalls für jedes Gerät den passenden Button
   "BMS 1" bzw. "BMS 2" anklicken und Zuordnung speichern.
   Unbedingt unterschiedliche MAC-Adressen auswählen.
   Die Kapazitäten (280 / 560 Ah) sind voreingestellt; bei vertauschter
   Zuordnung korrigieren. Namen sind ebenfalls frei konfigurierbar.
7. Protokoll zunächst auf Automatisch lassen. Beim Fehler wird im nächsten
   Zyklus das andere DALY-Protokoll probiert. Das kann mehrere Minuten dauern.
   Sobald beide Werte liefern, erscheinen die Gesamtwerte.

WENN BMS 2 NICHT SICHTBAR IST
- Handy-Bluetooth aus; altes BatMON beenden. Keine zweite Software soll
  gleichzeitig auf die BMS zugreifen.
- Beide BMS müssen eingeschaltet und in Funkreichweite sein.
- Geräte suchen klicken. Die Suche wartet auf den laufenden Messzyklus.
- Namen können von der Handy-App abweichen: Alle gefundenen BLE-Geräte
  sind mit Adresse und Signalstärke gelistet. Keine fremden Solarregler
  oder andere Nicht-BMS-Geräte zuordnen. Eindeutige MAC im BMS-Handyapp-
  Gerätemenü vergleichen, wenn dort angezeigt.
- Bei bekannter MAC auch direkt eintippen, selbst wenn das Gerät gerade
  nicht in der Liste steht.
- Protokoll manuell DALY klassisch (A5) oder DALY Modbus (D2) testen.
- Diagnose je Batterie und CMD-Meldungen bei Problemen fotografieren.
- Windows-Bluetooth-Treiber ggf. aktualisieren, BMS nicht zurücksetzen
  und keine BMS-Schutzparameter verändern.

VORAUSSETZUNGEN
Die Anwendung nutzt die vorhandene BatMON-Installation (Python 3.10+,
empfohlen das bereits funktionierende venv). Sie startet NICHT BatMON
main.py und verändert NICHT dessen options.json. Der Ordner muss die
Treiber bmslib/models/daly.py und nach Möglichkeit daly2.py enthalten.
Falls Bleak bzw. Abhängigkeiten fehlen, im vorhandenen BatMON-Ordner
mit der bereits eingerichteten Python-Umgebung die Anforderungen
installieren, z.B. in CMD:
  cd /d C:\BatMON
  venv\Scripts\python.exe -m pip install -r requirements.txt
Nur erforderlich wenn BatMON nicht bereits funktioniert.
Wird ein Protokollmodul nicht gefunden, kann das andere weiter verwendet
werden; ggf. BatMON auf kompatible Version aktualisieren:
https://github.com/fl4p/batmon-ha

DATEN UND BERECHNUNGEN
- Nennkapazität = Summe der zwei eingestellten Nennkapazitäten (840 Ah).
- Restladung (Schätzung) = Nenn-Ah * SOC / 100 je Akku; Gesamt = Summe.
- Gesamt-SOC = 100 * Summe Restladung / Gesamtnennkapazität.
- Separat: vom BMS gemeldete Rest-Ah, wenn vorhanden.
- Strom positiv = Laden, negativ = Entladen (BatMON-Konvention umgekehrt).
  Nur wenn die Anzeige bei bekannter Ladung/Entladung falsch herum ist,
  "Stromrichtung umkehren" für das betreffende BMS aktivieren.
- Gesamtspannung = Mittelwert beider Packspannungen, nicht Summe.
  Die Spannungsdifferenz wird ebenfalls angezeigt.
- Leistung = Summe U * I, nicht ein Mittelwert.
- Restenergie: Rest-Ah mal konfigurierte Nennspannung, Schätzung.
- Laufzeit = Rest-Ah / Nettoentladestrom bis rechnerisch 0 % SOC, bei
  konstanter Last; nur bei Entladestrom > 0,2 A. Batterieverluste,
  Abschaltgrenzen, Alterung und Lastschwankungen nicht berücksichtigt.
- Nur wenn BEIDE BMS gültige Livewerte liefern, entstehen Gesamtwerte.
  Bei Verbindungsfehler keine Fortschreibung; Werte älter als 120 s
  werden ausgeblendet. Abfrage erfolgt nacheinander, daher nicht exakt
  zeitgleich. Fehlende Sensoren zeigen "--", nicht Null.
- Die App liest ausschließlich Messdaten. Keine Aufrufe zum Setzen von
  SOC, MOSFETs, Schutzgrenzen oder anderen BMS-Einstellungen.
  BLE-Leseprotokolle senden Abfragen an GATT-Schreibcharakteristiken;
  dies sind keine Änderungen der BMS-Parameter.
- Lokale Historie etwa alle 30 s bei vorhandenen Messdaten (bei langsamer
  BLE-Abfrage später), Aufbewahrung 90 Tage. CSV-Zeitstempel in Unix-
  Sekunden UTC; Anzeige in lokaler Browserzeit. Lücken = fehlende Daten.

DATEIEN
data\settings.json: lokale Zuordnung und Anzeigeeinstellungen
data\history.sqlite3: lokale Messwertdatenbank
Beide Dateien bei Bedarf nach beendetem Programm sichern.
Zum Beenden STRG+C im CMD-Fenster. Keine Deinstallation nötig.
Der HTTP-Server bindet nur an 127.0.0.1, kein Zugriff aus dem WLAN.
Oberflaeche-testen.bat zeigt die Oberfläche ohne Bluetooth und ohne
simulierte Livewerte. Nicht gleichzeitig mit Start-Wonder.bat starten.

TECHNISCHE GRUNDLAGE UND TESTS
BatMON-Quellcode (MIT/LGPL, nicht in diesem ZIP enthalten):
https://github.com/fl4p/batmon-ha
Geprüft: README, doc/GUI.md (REST v1, vorläufig), bmslib/bms.py
(BmsSample), bmslib/models/daly.py (DalyBt),
bmslib/models/daly2.py (Daly2Bt), bmslib/ble/bt.py.
Die Anwendung importiert die Treiber direkt statt die versionsabhängige
GUI-API oder group_parallel zu verwenden. fetch(), fetch_voltages(),
fetch_temperatures(), connect() und disconnect() sind die verwendeten
Methoden. Keine BatMON-Telemetrie (main.py wird nicht gestartet).
Die tatsächliche Windows-BLE-Verbindung mit den beiden Geräten konnte
hier nicht getestet werden. Die Treiber der installierten Version können
vom geprüften Quellstand abweichen. Die Anwendung enthält deshalb
Diagnosemeldungen und eine manuelle Protokoll-/MAC-Auswahl.
