# Changelog

Alle nennenswerten Änderungen an diesem Projekt werden hier dokumentiert.

## [1.6.3.0] - 2026-12-06
### Ruhigere Oberfläche
- Die Hauptaktion jedes Reiters (**Sicherung starten**, **Wiederherstellen**, **Zusatzbereiche wiederherstellen**, **Zeitplan speichern**) ist blau hervorgehoben und steht vorn; **Sicherung löschen** steht am Ende statt neben **Wiederherstellen**.
- **Sicherung starten** ist ohne Scrollen sichtbar: Ausgabefenster etwas niedriger, Abstände einheitlich, Beschriftungen brechen nicht mehr um.
- Knöpfe passen ihre Breite an den Text an; Kopfzeile ohne doppelte Versionsnummer (steht im Fenstertitel).
- Zeitplan und Bestätigungsdialoge zeigen Ja/Nein statt True/False und Datumsangaben als TT.MM.JJJJ.
- Beim Start, bei **Liste aktualisieren**, **Auswählen …** und **Archiv …** liest die GUI die Sicherungen im Hintergrund ein; Fortschrittsbalken und Statuszeile zeigen „Sicherungen werden gelesen …“. Das Fenster reagiert sofort, statt einige Sekunden zu hängen, während 7-Zip jedes Archiv öffnet.
## [1.6.2.0] - 2026-12-06
### Kein Konsolenfenster mehr
- `Start-GUI.cmd` und die geplante Sicherung starten PowerShell über `conhost.exe --headless`. Unter Windows 11 mit Windows Terminal als Standardkonsole blieb bisher ein schwarzes Fenster offen, weil das Terminal `-WindowStyle Hidden` ignoriert.
- Startfehler der GUI erscheinen als Meldungsfenster statt in der Konsole.
- Eine bestehende geplante Sicherung übernimmt die Änderung erst nach **Zeitplan speichern**.

## [1.6.1.0] - 2026-12-06
### Lange Pfade in benutzerdefinierten Ordnern
- Dateien aus benutzerdefinierten Ordnern liegen im Backup unter kurzen, nummerierten Namen; der echte Pfad steht im Manifest. Bisher scheiterten tief verschachtelte Dateien (z. B. Add-on-Daten im Thunderbird-Profil) an der Grenze von 260 Zeichen mit „Ein Teil des Pfades … konnte nicht gefunden werden“. Ältere Backups lassen sich weiterhin wiederherstellen.

## [1.6.0.0] - 2026-12-06
### Thunderbird sichern
- Mit **WLAN, SSH-Schlüssel, KI-API-Schlüssel, Thunderbird** (`-IncludeSensitiveData`) sichert das Backup den ganzen Ordner `%APPDATA%\Thunderbird` mit Konten, Einstellungen, Mails und gespeicherten Passwörtern, nur in ein passwortgeschütztes 7z.
- Die Wiederherstellung läuft über die Liste der benutzerdefinierten Ordner und bricht ab, solange Thunderbird läuft.

## [1.5.1.0] - 2026-11-29
### Programminstallation erkennt vorhandene Programme zuverlässig
- Ein Programm gilt als vorhanden, wenn sein Befehl gefunden wird (z. B. `node`, `opencode`, `claude`); erst danach fragt das Skript WinGet. Bisher wurden von Hand oder mit anderer Paket-ID installierte Programme erneut installiert (Node.js als `OpenJS.NodeJS.LTS`, OpenCode-CLI per npm).
- WinGet installiert mit `--no-upgrade` und meldet eine vorhandene Version als „bereits installiert“ statt als Fehler; vorhandene Programme werden nie herabgestuft.
- Korrigierte Paket-IDs: Node.js `OpenJS.NodeJS.LTS`, OpenCode-Desktop `Anomaly.OpenCode.Desktop` (vorher `SST.OpenCodeDesktop`, nicht mehr vorhanden), OpenCode-CLI `@opencode/cli` (vorher `opencode-ai`).
- `dev-programs.json` führt Programme jetzt einzeln mit Name, WinGet-ID bzw. npm-Paket und optionalem Befehl.

## [1.5.0.0] - 2026-11-29
### Programme ohne Sicherung installieren
- Neu: `Install-DevSetup.cmd` zum Doppelklicken; installiert Programme direkt aus OneDrive, ohne Sicherung und ohne `Setup.cmd`.
- Die Programmliste steht jetzt in `dev-programs.json`, aufgeteilt in die Gruppen `Basis`, `KI`, `Server` und `Notizen`. Neu dabei: PowerShell 7, Windows Terminal, Python 3.14, Notepad++, Claude Code CLI, Tailscale, PuTTY, Nextcloud und Obsidian.
- `Install-DevSetup.ps1` bekommt `-Groups` und `-ListGroups`; die GUI fragt die Gruppen per Checkbox ab.
- `Setup.cmd` kopiert auch `*.json`-Dateien.

## [1.4.3.0] - 2026-11-29
### Wiederherstellung bricht nicht mehr an Warnungen ab
- npm, VS Code, WinGet und pip schreiben harmlose Warnungen (z. B. Node.js `DEP0169 url.parse()`) nach stderr. Windows PowerShell 5.1 hat das als Fehler gewertet und die Aktion mit „Aktion fehlgeschlagen“ beendet. Die Meldungen landen jetzt im Protokoll; über Erfolg entscheidet nur der Exitcode.

## [1.4.2.0] - 2026-10-10
### Ordnerauswahl
- Die Ordnerauswahl der GUI zeigt versteckte Ordner wie `AppData` immer an und erlaubt die Eingabe eines Pfads in der Adressleiste.

## [1.4.1.0] - 2026-10-10
### OpenCode-Desktop-App
- **Entwicklungsprogramme installieren** installiert zusätzlich die OpenCode-Desktop-App (`SST.OpenCodeDesktop`).

## [1.4.0.0] - 2026-10-10
### Entwicklungsumgebung auf neuem Rechner
- Neue Schaltfläche **Entwicklungsprogramme installieren** (Skript `Install-DevSetup.ps1`) installiert Git, GitHub CLI, Node.js, VS Code, 7-Zip und OpenCode auf einem frischen Windows.
- Mit Entwicklereinstellungen werden global installierte npm-Pakete gesichert und im Reiter Zusatzbereiche wiederhergestellt.
- Neue Schaltfläche **Entwicklungsumgebung wiederherstellen** spielt Einstellungen, VS-Code-Erweiterungen, npm-Pakete, SSH-Schlüssel und KI-Clients in einem Lauf zurück.
- Neues `Setup.cmd` installiert oder aktualisiert eine lokale Kopie unter `C:\Windows Setup Backup`, damit `GuiState` nicht über OneDrive zwischen Rechnern geteilt wird.
- GUI und Hintergrundaufträge starten auch bei der Standard-Ausführungsrichtlinie eines frischen Windows.

## [1.3.0.0] - 2026-10-01
### OpenCode und MCP-Server
- Die Option **KI-Clients** (bisher Claude-Code-Memories) sichert zusätzlich die OpenCode-Konfiguration aus `~\.config\opencode` (ohne `node_modules`, Lock- und `.bak`-Dateien).
- Benutzerweite Claude-Code-MCP-Server aus `~\.claude.json` werden gesichert und bei der Wiederherstellung in die vorhandene Datei zusammengeführt.
- Konfigurationen mit API-Schlüsseln (`opencode.json(c)`, MCP-Server) landen nur im verschlüsselten 7z mit sensiblen Daten.
- Fehlende Listen älterer Sicherungen werden nicht mehr als ein Eintrag gezählt.

## [1.2.1.0] - 2026-09-27
### Claude-Code-Daten
- Neue Option für Claude-Code-Memories und -Einstellungen (ohne Anmeldedaten und Verläufe) mit Wiederherstellung im Reiter Zusatzbereiche.

## [1.2.0.0] - 2026-09-27
### Sicherheit, Aufbewahrung und weitere Bereiche
- Das Archivpasswort muss in der GUI wiederholt werden; nur ein bestätigtes Passwort wird verwendet und gespeichert.
- Aufbewahrung: Nach erfolgreicher Sicherung werden ältere Sicherungen dieses Rechners bis auf die neuesten N gelöscht.
- Geplante Läufe melden Warnungen und Fehler als Windows-Benachrichtigung; der Zeitplan-Reiter warnt bei überfälliger Sicherung.
- Neue Aktion **Sicherung prüfen** vergleicht alle Dateien eines Backups mit den Prüfsummen im Manifest.
- Benutzerschriftarten, optional WLAN-Profile und SSH-Schlüssel (nur verschlüsseltes 7z) werden gesichert und wiederhergestellt; hosts, Energieplan und Standard-App-Zuordnungen liegen als Referenz bei.
- Umlaute in Meldungen des Hintergrundauftrags werden unter Windows PowerShell 5.1 korrekt angezeigt.

## [1.1.1.0] - 2026-09-06
### Stabilisierung von Backup und Restore
- Persistierte Aufträge werden typgeprüft; ältere Zeitpläne erhalten sichere Defaults für später ergänzte Optionen.
- Archive werden auch bei Vorschauen nur temporär entpackt und nicht durch gleichnamige Ordner ersetzt.
- Tatsächliche Restores erhalten vor Änderungen einen vollständigen WhatIf-Prüflauf; Warnungen beeinflussen Status und Exitcode.
- Schema-, Prüfsummen-, Reparse-Point-, Archivpfad- und Größenprüfungen wurden erweitert.
- Backups werden am Ziel zunächst unter einem temporären Namen validiert und erst danach veröffentlicht.
- Versionsdatei, CMD-Exitcode und mehrere Status- und Passwortzustände wurden korrigiert.
- Archivpasswörter mit Anführungszeichen werden vorab abgelehnt, da 7-Zip sie über die Kommandozeile nicht verarbeiten kann; ein Test prüft 7z-Backups mit Leerzeichen, Backslashes und Umlauten im Passwort.

## [1.1.0.4] - 2026-09-06
### Restore-Vorschau korrigiert
- Leere Paket- und Zusatzbereichsauswahlen werden als JSON-Arrays statt als leere Objekte gespeichert.
- Die Auftragsvalidierung ignoriert leere und alte fehlerhaft serialisierte Listenwerte.

## [1.1.0.3] - 2026-09-06
### 7z-Wiederherstellung korrigiert
- Passwortgeschützte 7z-Backups werden im Wiederherstellungsordner erkannt, gelesen und angezeigt.
- Ein separates, DPAPI-geschütztes Wiederherstellungspasswort und das automatische Entpacken vor der Wiederherstellung wurden ergänzt.
- Auswahl und Löschen unterstützen neben ZIP nun auch 7z-Archive.

## [1.1.0.2] - 2026-09-06
### Archivpasswort gespeichert
- Das Archivpasswort wird in den GUI-Einstellungen per Windows-DPAPI für den aktuellen Benutzer verschlüsselt gespeichert und beim nächsten Start wieder geladen.

## [1.1.0.1] - 2026-09-06
### ZIP-Backups löschen
- Gültige ZIP-Backups können nach Sicherheitsprüfung direkt über die GUI gelöscht werden.
- Beim Löschen eines ZIP-Backups bleibt ein separat entpackter Backup-Ordner erhalten und umgekehrt.

## [1.1.0.0] - 2026-09-06
### Backup und Wiederherstellung erweitert
- Benutzerdefinierte Ordner mit Dateiendungsfiltern, Prüfsummen und kontrollierter Wiederherstellung ergänzt.
- Temporären Staging-Ablauf eingeführt: Nur fertige Archive oder abgeschlossene Ordner gelangen ins Sicherungsziel.
- ZIP-Backups werden in der GUI erkannt, direkt gelesen und vor der Wiederherstellung sicher entpackt.
- Optionale AES-256-geschützte 7z-Archive mit benutzergebunden geschützter Passwortablage ergänzt.
- WinGet-Pakete werden mit Version aufgelistet und können einzeln für die Wiederherstellung ausgewählt werden.
- Chocolatey-Inventar und selektive Wiederherstellung für UniGetUI-, Chocolatey-1.x- und Chocolatey-2.x-Installationen ergänzt.
- VS-Code-/VSCodium-Erweiterungen und PowerShellGet-Module werden inventarisiert und optional wiederhergestellt.
- Persistente Benutzer- und System-Umgebungsvariablen einschließlich additiver PATH-Wiederherstellung ergänzt.
- Optionale Windows-Features und Capabilities werden mit Administratorrechten inventarisiert und additiv wiederhergestellt.
- Netzwerkdrucker und persistente Netzlaufwerke werden wiederhergestellt; lokale Drucker bleiben dokumentiertes Inventar.
- Store-Apps werden über WinGet oder vorhandene Appx-Payloads behandelt und ansonsten als manuelle Installation gemeldet.
- Wiederherstellungs-GUI in Standard- und Zusatzbereiche aufgeteilt und sichtbare deutsche Umlaute korrigiert.

## [1.0.0.0] - 2026-09-05
### Erste Version
- Sicherung und Wiederherstellung von WinGet-Programmen, Python-/pip-Paketen, Startmenü-Verknüpfungen und ausgewählten Windows-Einstellungen.
- WinForms-GUI für Sicherung, Wiederherstellung, Vorschau, Löschung und Aufgabenplanung.
