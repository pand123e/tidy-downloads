# tidy-downloads – Design

Datum: 2026-12-11

## Warum

Ein kostenloses Open-Source-Tool, das den Download-Ordner automatisch ordentlich hält.
Es ist das erste Projekt in einer Reihe kleiner, nützlicher Scripts, die auf GitHub veröffentlicht werden.

## Ziele

- Läuft im Hintergrund und sortiert **jede neue Datei sofort**, sobald sie fertig heruntergeladen ist.
- Sortiert nach Dateityp in Unterordner im Download-Ordner: `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Programs`, `Other`.
- Die Regeln (Endung → Ordner) stehen in einer einfachen Config-Datei, die jeder anpassen kann.
- Kann beim Windows-Start automatisch mitstarten (`--install-autostart` / `--uninstall-autostart`).
- Einfach für Anfänger: Installation per `pip` **oder** als fertige `.exe` aus den GitHub-Releases.

## Nicht-Ziele (v1)

- Kein Tray-Icon und keine grafische Oberfläche.
- Kein Sortieren nach Datum, Größe oder Inhalt, nur nach Dateiendung.
- Autostart nur für Windows. Auf Mac und Linux läuft das Tool, Autostart wird dort nur in der README erklärt.

## Anti-Ziele (wäre ein Fehlschlag, selbst wenn es „funktioniert“)

- **Löscht oder überschreibt jemals eine Datei.** Es wird nur verschoben. Bei Namensgleichheit wird `name (1).ext` daraus.
- **Greift halb fertige Downloads an** (`.crdownload`, `.part`, `.tmp`, `.download`, `.opdownload`) oder verschiebt eine Datei, die noch geschrieben wird.
- Fasst Ordner oder bereits einsortierte Unterordner an.

## Ansätze

| Ansatz | Vorteil | Nachteil |
|---|---|---|
| **Python + watchdog** (gewählt) | Beliebteste Sprache für Scripts, gut lesbar, plattformübergreifend | Nutzer brauchen Python, wird durch eine `.exe` in den Releases ausgeglichen |
| PowerShell + FileSystemWatcher | Auf jedem Windows ohne Installation | Nur Windows, Execution Policy blockiert fremde Scripts |
| Go/Rust Einzel-Binary | Winzige `.exe`, keine Abhängigkeiten | Für die meisten schwerer zu lesen und beizutragen |

Gewählt hat der Nutzer **Python**, weil es die meisten Leute erreicht und Open-Source-Beiträge leicht macht.

## Verhalten

1. Beim Start einmal alle losen Dateien im Download-Ordner sortieren, danach auf neue Dateien warten.
2. Bei einer neuen oder umbenannten Datei: temporäre Endungen ignorieren. Erst verschieben, wenn sich die Dateigröße ein paar Sekunden lang nicht mehr ändert und die Datei nicht gesperrt ist.
3. Endung (ohne Groß-/Kleinschreibung) in den Regeln nachschlagen, unbekannte Endungen kommen nach `Other`.
4. Jede Aktion in eine Logdatei schreiben, damit man nachsehen kann, wohin eine Datei verschoben wurde.
5. `--once` sortiert nur einmal und beendet sich. `--dry-run` zeigt nur an, was passieren würde.

## Technische Entscheidungen (von Claude getroffen, bitte prüfen)

- **Name:** `tidy-downloads`, Code und README auf **Englisch**, damit es weltweit gefunden wird. Dazu kommt eine kurze deutsche README.
- **Python 3.11+**, Config als **TOML** (seit 3.11 eingebaut). Liegt eine Config im Benutzerordner, wird sie genutzt, sonst die Standardregeln.
- **Lizenz:** MIT.
- **Tests:** pytest mit temporären Ordnern, vor allem für die Anti-Ziele (nie überschreiben, Temp-Dateien ignorieren).
- **GitHub Actions:** Tests bei jedem Push (Windows, Linux, macOS). Bei einem Versions-Tag wird automatisch die `.exe` mit PyInstaller gebaut und an das Release gehängt.
- **Autostart unter Windows:** eine Verknüpfung im Autostart-Ordner des Benutzers, keine Registry und keine Admin-Rechte.

## Offen für die Umsetzung

- Genaue Liste der Dateiendungen pro Kategorie
- Wie lange gewartet wird, bis eine Datei als „fertig“ gilt (Startwert: 3 Sekunden ohne Größenänderung)
