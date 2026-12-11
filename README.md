# tidy-downloads

[![CI](https://github.com/pand123e/tidy-downloads/actions/workflows/ci.yml/badge.svg)](https://github.com/pand123e/tidy-downloads/actions/workflows/ci.yml)

🇩🇪 [Deutsche Version](README.de.md)

**Keeps your Downloads folder tidy, automatically.** tidy-downloads runs quietly in the background and moves every finished download into a folder for its type.

```
Downloads/                      Downloads/
├── holiday.jpg                 ├── Images/
├── invoice.pdf       ──►       │   └── holiday.jpg
├── setup.exe                   ├── Documents/
├── song.mp3                    │   └── invoice.pdf
└── movie.mkv.crdownload        ├── Programs/
                                │   └── setup.exe
                                ├── Audio/
                                │   └── song.mp3
                                └── movie.mkv.crdownload   ← still downloading, left alone
```

## Safe by design

- **Never deletes anything.** Files are only moved.
- **Never overwrites.** If `Documents/invoice.pdf` already exists, the new file becomes `invoice (1).pdf`.
- **Leaves unfinished downloads alone** (`.crdownload`, `.part`, `.tmp`, `.download`, `.opdownload`) and waits until a file has stopped growing before moving it.
- **Leaves folders, hidden files and system files** (`desktop.ini`, `Thumbs.db`, `.DS_Store`, Office `~$` lock files) alone.
- Files that are open in another program are retried later.
- Every move is written to a log file, so you can always find where a file went.

## Install

**Windows, no Python needed:** download `tidy-downloads.exe` from the [latest release](https://github.com/pand123e/tidy-downloads/releases/latest).

**With Python 3.11+ (Windows, macOS, Linux):**

```
pip install git+https://github.com/pand123e/tidy-downloads
```

## Usage

| Command | What it does |
|---|---|
| `tidy-downloads` | Sort what's there, then keep watching for new downloads |
| `tidy-downloads --dry-run` | Only show what would be moved; nothing changes |
| `tidy-downloads --once` | Sort once and exit |
| `tidy-downloads --folder D:\Downloads` | Use a different folder |
| `tidy-downloads --install-autostart` | Start automatically with Windows (no admin rights needed) |
| `tidy-downloads --uninstall-autostart` | Remove the autostart entry |

With the `.exe`, run the same commands in a terminal, e.g. `tidy-downloads.exe --install-autostart`.
Double-clicking the `.exe` opens a small window that keeps sorting until you close it.
To run it invisibly every time you log in, use `--install-autostart` once.

**Tip:** try `--dry-run` first to see what would happen.

## Categories

| Folder | Extensions (examples) |
|---|---|
| Images | jpg, png, gif, webp, heic, svg … |
| Documents | pdf, docx, xlsx, pptx, txt, csv, epub … |
| Videos | mp4, mkv, mov, avi, webm … |
| Audio | mp3, wav, flac, ogg, m4a … |
| Archives | zip, rar, 7z, tar, gz, iso … |
| Programs | exe, msi, dmg, deb, apk, jar … |
| Other | everything else |

### Your own rules

Create `~/.config/tidy-downloads/config.toml` (on Windows: `C:\Users\<you>\.config\tidy-downloads\config.toml`):

```toml
[categories]
# add a new folder
Ebooks = [".epub", ".mobi"]
# replace a built-in one (this also lets you rename it, e.g. "Bilder")
Images = [".jpg", ".png"]
```

Your extensions win over the built-in ones. Restart tidy-downloads after changing the config.

## Log file

`~/.config/tidy-downloads/tidy-downloads.log`

## Autostart on macOS / Linux

`--install-autostart` is Windows only. On other systems:

- **Linux (systemd):** create `~/.config/systemd/user/tidy-downloads.service` with `ExecStart=%h/.local/bin/tidy-downloads`, then run `systemctl --user enable --now tidy-downloads`.
- **macOS:** add a LaunchAgent in `~/Library/LaunchAgents/` that runs `tidy-downloads` with `RunAtLoad` set to `true`.

## Development

```
git clone https://github.com/pand123e/tidy-downloads
cd tidy-downloads
pip install -e ".[dev]"
pytest
```

Contributions are welcome! Please open an issue or pull request.

## License

[MIT](LICENSE): free to use, change and share.
