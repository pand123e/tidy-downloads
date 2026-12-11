"""Which file goes into which folder."""

from __future__ import annotations

import tomllib
from pathlib import Path

OTHER = "Other"

DEFAULT_RULES: dict[str, list[str]] = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".heic", ".ico", ".tif", ".tiff", ".avif", ".jfif"],
    "Documents": [".pdf", ".doc", ".docx", ".odt", ".txt", ".rtf", ".xls", ".xlsx", ".ods", ".csv",
                  ".ppt", ".pptx", ".odp", ".md", ".epub", ".json", ".xml"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".m4v", ".flv"],
    "Audio": [".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".wma"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz", ".iso"],
    "Programs": [".exe", ".msi", ".msix", ".appx", ".dmg", ".pkg", ".deb", ".rpm", ".appimage", ".apk", ".jar"],
}

# Files that are still being downloaded by a browser.
PARTIAL_EXTENSIONS = {".crdownload", ".part", ".tmp", ".download", ".opdownload"}

# OS bookkeeping files that must never be moved.
SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}


class ConfigError(Exception):
    """The config file could not be read."""


def load_rules(config_path: Path | None) -> dict[str, str]:
    """Return a map of extension -> category, merged with the user's config."""
    user: dict[str, list[str]] = {}
    if config_path is not None and config_path.is_file():
        try:
            data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            raise ConfigError(f"{config_path}: {exc}") from exc
        user = data.get("categories", {})
        if not isinstance(user, dict) or not all(
            isinstance(v, list) and all(isinstance(e, str) for e in v) for v in user.values()
        ):
            raise ConfigError(f"{config_path}: [categories] must map names to lists of extensions")

    # User categories replace defaults of the same name; user extensions win.
    defaults = {k: v for k, v in DEFAULT_RULES.items() if k not in user}
    ext_map: dict[str, str] = {}
    for categories in (defaults, user):
        for name, exts in categories.items():
            for ext in exts:
                ext = ext.lower()
                ext_map[ext if ext.startswith(".") else "." + ext] = name
    return ext_map


def category_for(filename: str, ext_map: dict[str, str]) -> str | None:
    """Return the target folder name, or None if the file must be left alone."""
    lower = filename.lower()
    # "~$" = Office lock files, e.g. "~$invoice.docx"
    if lower in SYSTEM_FILES or lower.startswith((".", "~$")):
        return None
    suffix = Path(lower).suffix
    if suffix in PARTIAL_EXTENSIONS:
        return None
    return ext_map.get(suffix, OTHER)
