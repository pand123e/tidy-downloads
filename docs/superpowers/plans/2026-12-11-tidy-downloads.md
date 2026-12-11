# tidy-downloads Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A background tool that moves every finished download into a category subfolder of the Downloads folder, never deleting or overwriting anything.

**Architecture:** Small pure modules (rules, mover, stability check) that are unit-tested in temp dirs, plus a thin watcher on top of `watchdog` and a CLI. Windows autostart via a small hidden-launch `.vbs` file in the user's Startup folder (no registry, no admin rights). GitHub Actions runs tests on 3 OSes and builds a PyInstaller `.exe` on version tags.

**Tech Stack:** Python 3.11+, watchdog, tomllib (stdlib), pytest, PyInstaller, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-11-tidy-downloads-design.md`

## Global Constraints

- Python `>=3.11`; only runtime dependency: `watchdog`.
- Never delete, never overwrite. Name clashes become `name (1).ext`, `name (2).ext`, …
- Temp extensions ignored (case-insensitive): `.crdownload`, `.part`, `.tmp`, `.download`, `.opdownload`.
- Categories: `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Programs`, `Other`.
- Only top-level files of the Downloads folder are touched; never folders.
- Stability: a file counts as finished after `3` seconds without size change.
- Code, CLI help and `README.md` in English; `README.de.md` short German version. License MIT.
- Package/CLI name: `tidy-downloads`, import name `tidy_downloads`.
- Config path: `~/.config/tidy-downloads/config.toml` (all OSes); missing file → built-in defaults.
- Log file: `~/.config/tidy-downloads/tidy-downloads.log`.

## Review Focus

1. **Windows system files** (`desktop.ini`, `Thumbs.db`) and hidden dotfiles in Downloads must be left alone — moving `desktop.ini` breaks the folder icon. → test in Task 1.
2. **File vanishes before the move** (user deletes it, browser renames it) → skip quietly, no crash. → test in Task 2.
3. **File locked by another program** (Windows `PermissionError`) → not moved now, logged, retried on next event / next start; watcher keeps running. → test in Task 2.
4. **Broken config TOML** → clear one-line error naming the file and exit code 2, no traceback. → test in Task 5.
5. **Files without an extension** → go to `Other`, not crash. → test in Task 1.

---

### Task 1: Project scaffold + rules

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `LICENSE` (MIT, year 2026), `src/tidy_downloads/__init__.py` (`__version__ = "0.1.0"`), `src/tidy_downloads/rules.py`
- Test: `tests/test_rules.py`

**Interfaces:**
- Produces:
  - `DEFAULT_RULES: dict[str, list[str]]` — category → extensions (lowercase, with dot)
  - `load_rules(config_path: Path | None) -> dict[str, str]` — returns extension → category map; raises `ConfigError(message)` on invalid TOML
  - `class ConfigError(Exception)`
  - `category_for(filename: str, ext_map: dict[str, str]) -> str | None` — `None` means "leave alone"

Config format:
```toml
[categories]
Images = [".jpg", ".png"]
Ebooks = [".epub"]
```
User categories replace defaults with the same name and add new ones; an extension listed by the user wins over the default.

Default extensions (implementer may add common ones):
Images `.jpg .jpeg .png .gif .webp .bmp .svg .heic .ico`; Documents `.pdf .doc .docx .odt .txt .rtf .xls .xlsx .ods .csv .ppt .pptx .odp .md .epub`; Videos `.mp4 .mkv .avi .mov .webm .wmv`; Audio `.mp3 .wav .flac .ogg .m4a .aac`; Archives `.zip .rar .7z .tar .gz .bz2 .xz`; Programs `.exe .msi .msix .appx .dmg .pkg .deb .rpm .appimage .apk .jar`.

- [ ] **Step 1:** `git init` in `E:\opensource\tidy-downloads`, create `pyproject.toml` (setuptools, src layout, `[project.scripts] tidy-downloads = "tidy_downloads.cli:main"`, optional dep group `dev = ["pytest"]`), `.gitignore` (Python + `dist/ build/ *.spec`), `LICENSE`. Create venv and `pip install -e .[dev]`.
- [ ] **Step 2: Write failing tests** in `tests/test_rules.py`:
  - `category_for("Photo.JPG", m) == "Images"`
  - `category_for("setup.exe", m) == "Programs"`
  - `category_for("weird.xyz", m) == "Other"`
  - `category_for("README", m) == "Other"` (no extension)
  - for each of `a.crdownload, a.PART, a.tmp, a.download, a.opdownload`: `is None`
  - `category_for("desktop.ini", m) is None`, `category_for("Thumbs.db", m) is None`, `category_for(".hidden", m) is None`
  - config with `Ebooks = [".epub"]` → `category_for("b.epub", m) == "Ebooks"`
  - invalid TOML file → `pytest.raises(ConfigError)`
  - `load_rules(None)` and `load_rules(missing_path)` → defaults
- [ ] **Step 3:** Run `pytest tests/test_rules.py -v` → FAIL (module missing).
- [ ] **Step 4:** Implement `rules.py`.
- [ ] **Step 5:** Run `pytest -v` → PASS.
- [ ] **Step 6:** Commit `feat: project scaffold and sorting rules`.

### Task 2: Mover

**Files:**
- Create: `src/tidy_downloads/mover.py`
- Test: `tests/test_mover.py`

**Interfaces:**
- Consumes: `category_for`, rules map from Task 1
- Produces:
  - `unique_target(dest_dir: Path, name: str) -> Path` — first free of `name`, `stem (1)suffix`, `stem (2)suffix`, …
  - `move_file(path: Path, downloads: Path, ext_map: dict[str, str], dry_run: bool = False) -> Path | None` — returns target path, or `None` if skipped (not a top-level file, ignored, vanished, locked). Creates category dir if needed. Logs via `logging.getLogger("tidy_downloads")`.

- [ ] **Step 1: Write failing tests** (all in `tmp_path`):
  - `test_moves_to_category`: `a.pdf` → `Documents/a.pdf` exists, source gone
  - `test_never_overwrites`: existing `Documents/a.pdf` with content `old` + new `a.pdf` → result `Documents/a (1).pdf`; old content unchanged; a third one → `a (2).pdf`
  - `test_dry_run_moves_nothing`: returns target path, source still exists, no folder created
  - `test_ignores_directories` and `test_ignores_files_in_subfolders` → `None`
  - `test_ignored_file_returns_none`: `x.crdownload` stays
  - `test_vanished_file_returns_none`: path that doesn't exist → `None`, no exception
  - `test_locked_file_returns_none`: monkeypatch `shutil.move` to raise `PermissionError` → `None`, no exception, source still there
- [ ] **Step 2:** Run `pytest tests/test_mover.py -v` → FAIL.
- [ ] **Step 3:** Implement `mover.py` with `shutil.move`; catch `FileNotFoundError` and `PermissionError` (log warning).
- [ ] **Step 4:** Run `pytest -v` → PASS.
- [ ] **Step 5:** Commit `feat: safe file mover that never overwrites`.

### Task 3: Stability check

**Files:**
- Create: `src/tidy_downloads/stable.py`
- Test: `tests/test_stable.py`

**Interfaces:**
- Produces: `wait_until_stable(path: Path, quiet_seconds: float = 3.0, poll: float = 0.5, timeout: float = 600.0) -> bool` — `True` once size unchanged for `quiet_seconds`; `False` if file vanished or timeout hit.

- [ ] **Step 1: Write failing tests** (use small values, e.g. `quiet_seconds=0.3, poll=0.05`):
  - unchanged file → `True`
  - file grown by a background thread for ~0.5 s, then stops → `True`, and returns only after the growth stopped (elapsed ≥ growth time)
  - file deleted during wait → `False`
  - file growing forever with `timeout=0.5` → `False`
- [ ] **Step 2:** Run → FAIL.  **Step 3:** Implement (poll `stat().st_size`, `time.monotonic`).  **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit `feat: wait until download is finished`.

### Task 4: Watcher

**Files:**
- Create: `src/tidy_downloads/watcher.py`
- Test: `tests/test_watcher.py`

**Interfaces:**
- Consumes: `move_file`, `wait_until_stable`
- Produces:
  - `sort_existing(downloads: Path, ext_map: dict[str, str], dry_run: bool = False) -> list[Path]` — moves all current top-level files, returns targets
  - `watch(downloads: Path, ext_map: dict[str, str], quiet_seconds: float = 3.0, stop_event: threading.Event | None = None) -> None` — non-recursive `watchdog` Observer on `downloads`; handles `on_created` and `on_moved` (use `dest_path` — browsers rename `.crdownload` → final name); each candidate handled in a worker thread: `wait_until_stable` then `move_file`. Dedupe paths already in progress. Runs until `stop_event` is set or KeyboardInterrupt.

- [ ] **Step 1: Write failing tests:**
  - `sort_existing` on a dir with `a.jpg, b.pdf, c.crdownload, sub/` → `a.jpg` in `Images`, `b.pdf` in `Documents`, `c.crdownload` and `sub/` untouched
  - integration: start `watch(tmp, m, quiet_seconds=0.3, stop_event=ev)` in a thread; write `x.crdownload`, then rename to `x.zip`; poll up to 5 s for `Archives/x.zip`; set `ev`, join thread
- [ ] **Step 2:** Run → FAIL.  **Step 3:** Implement.  **Step 4:** Run → PASS (run the integration test 3× to check it isn't flaky).
- [ ] **Step 5:** Commit `feat: background watcher`.

### Task 5: CLI + logging

**Files:**
- Create: `src/tidy_downloads/cli.py`, `src/tidy_downloads/__main__.py` (calls `main()`)
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `load_rules`, `ConfigError`, `sort_existing`, `watch`, autostart functions from Task 6 (import lazily; add flags in Task 6)
- Produces: `main(argv: list[str] | None = None) -> int`

Flags: `--folder PATH` (default `Path.home() / "Downloads"`), `--config PATH` (default per Global Constraints), `--once`, `--dry-run` (implies `--once`), `--version`.
Logging: INFO to stderr and to the log file (create dir). Each move logs `moved <src name> -> <category>/<target name>`; dry run logs `would move …`.
Exit codes: `0` ok, `2` config error or missing folder (message `error: …` on stderr, no traceback).

- [ ] **Step 1: Write failing tests** (pass `--folder tmp --config tmp/cfg.toml`; monkeypatch `Path.home` to `tmp_path` so the log goes there):
  - `--once` sorts and returns 0
  - `--dry-run` returns 0, files untouched, stderr/log contains `would move`
  - broken TOML → returns 2, captured stderr starts with `error:` and contains the config path
  - non-existent `--folder` → returns 2
- [ ] **Step 2:** Run → FAIL.  **Step 3:** Implement.  **Step 4:** Run → PASS.
- [ ] **Step 5:** Manual check: `python -m tidy_downloads --dry-run` on the real Downloads folder prints planned moves only.
- [ ] **Step 6:** Commit `feat: command line interface`.

### Task 6: Windows autostart

**Files:**
- Create: `src/tidy_downloads/autostart.py`
- Modify: `src/tidy_downloads/cli.py` (add `--install-autostart`, `--uninstall-autostart`)
- Test: `tests/test_autostart.py`

**Interfaces:**
- Produces:
  - `startup_dir() -> Path` — `Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup"`
  - `launch_command() -> str` — frozen exe: `"<sys.executable>"`; otherwise `"<pythonw.exe next to sys.executable>" -m tidy_downloads` (pythonw → no console window)
  - `install_autostart(folder: Path | None = None) -> Path` — writes `tidy-downloads.vbs` in `startup_dir()` that runs `launch_command()` (+ `--folder` if given) hidden (`WScript.Shell.Run …, 0, False`); returns path
  - `uninstall_autostart() -> bool` — removes it; `True` if something was removed
  - On non-Windows both raise `NotImplementedError("Autostart is only automated on Windows; see README")`; CLI turns that into exit 2 with message.

- [ ] **Step 1: Write failing tests** (monkeypatch `APPDATA` to `tmp_path`, skip non-Windows with `pytest.mark.skipif`): install creates file containing `tidy_downloads` or exe path; uninstall removes it and returns `True`; second uninstall returns `False`. On non-Windows: raises `NotImplementedError`.
- [ ] **Step 2:** Run → FAIL.  **Step 3:** Implement + CLI flags.  **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit `feat: windows autostart`.

### Task 7: CI, release, docs

**Files:**
- Create: `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `README.md`, `README.de.md`

- [ ] **Step 1:** `ci.yml`: on push + pull_request; matrix `windows-latest, ubuntu-latest, macos-latest` × Python `3.11, 3.13`; `pip install -e .[dev]`; `pytest -v`.
- [ ] **Step 2:** `release.yml`: on tag `v*`; `windows-latest`; run tests; `pyinstaller --onefile --noconsole --name tidy-downloads src/tidy_downloads/__main__.py`; upload `dist/tidy-downloads.exe` to the GitHub release (`softprops/action-gh-release@v2`, `permissions: contents: write`).
- [ ] **Step 3:** `README.md`: what it does (one paragraph + before/after folder tree), safety guarantees (never deletes/overwrites, ignores partial downloads), install (download `.exe` from Releases, or `pip install git+https://github.com/<user>/tidy-downloads`), usage (`--once`, `--dry-run`, `--install-autostart`), config example, log location, macOS/Linux autostart hints (launchd / systemd user unit / desktop autostart), license. CI badge. `README.de.md`: short German version, linked from the top of `README.md`.
- [ ] **Step 4:** Validate YAML locally (`python -c "import yaml,sys;[yaml.safe_load(open(f)) for f in sys.argv[1:]]" .github/workflows/*.yml` with pyyaml in a throwaway venv) and run full `pytest -v` → PASS.
- [ ] **Step 5:** Commit `docs: readme, ci and release workflows`.

Publishing to GitHub (`gh repo create … --public --push`) is **not** part of this plan; it needs the user's explicit go-ahead after `gh auth login`.
