# tidy-downloads (Deutsch)

🇬🇧 [English version](README.md)

**Hält deinen Download-Ordner automatisch ordentlich.** tidy-downloads läuft unsichtbar im Hintergrund und verschiebt jeden fertigen Download in einen Ordner für seinen Typ: `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Programs` oder `Other`.

## Sicher

- **Löscht nie etwas.** Dateien werden nur verschoben.
- **Überschreibt nie.** Gibt es `rechnung.pdf` schon, heißt die neue Datei `rechnung (1).pdf`.
- **Lässt laufende Downloads in Ruhe** (`.crdownload`, `.part` …) und wartet, bis eine Datei fertig ist.
- Ordner, versteckte Dateien und Systemdateien wie `desktop.ini` werden nicht angefasst.
- Jede Verschiebung steht in der Logdatei `~/.config/tidy-downloads/tidy-downloads.log`.

## Installieren

- **Windows ohne Python:** `tidy-downloads.exe` aus dem [neuesten Release](https://github.com/pand123e/tidy-downloads/releases/latest) herunterladen.
- **Mit Python 3.11+:** `pip install git+https://github.com/pand123e/tidy-downloads`

## Benutzen

| Befehl | Was passiert |
|---|---|
| `tidy-downloads` | Aufräumen und danach auf neue Downloads warten |
| `tidy-downloads --dry-run` | Nur anzeigen, was verschoben würde |
| `tidy-downloads --once` | Einmal aufräumen und beenden |
| `tidy-downloads --install-autostart` | Mit Windows automatisch starten |
| `tidy-downloads --uninstall-autostart` | Autostart wieder entfernen |

**Tipp:** Probier zuerst `--dry-run` aus.

Ein Doppelklick auf die `.exe` öffnet ein kleines Fenster, das sortiert, bis du es schließt. Für einen unsichtbaren Start bei jeder Anmeldung einmal `--install-autostart` ausführen.

## Eigene Ordner und deutsche Namen

Lege `C:\Users\<du>\.config\tidy-downloads\config.toml` an:

```toml
[categories]
Bilder = [".jpg", ".jpeg", ".png", ".gif", ".webp"]
Dokumente = [".pdf", ".docx", ".txt"]
```

Deine Endungen haben Vorrang vor den eingebauten. Danach tidy-downloads neu starten.

## Lizenz

[MIT](LICENSE): frei nutzen, ändern und weitergeben.
