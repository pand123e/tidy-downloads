"""Command line entry point."""

from __future__ import annotations

import argparse
import logging
import sys
import threading
from pathlib import Path

from . import __version__
from .rules import ConfigError, load_rules
from .watcher import sort_existing, watch

log = logging.getLogger("tidy_downloads")


def config_dir() -> Path:
    return Path.home() / ".config" / "tidy-downloads"


def _setup_logging() -> None:
    log.setLevel(logging.INFO)
    for handler in list(log.handlers):
        handler.close()
        log.removeHandler(handler)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    # sys.stderr is None when started without a console (pythonw / .exe).
    if sys.stderr is not None:
        stream = logging.StreamHandler(sys.stderr)
        stream.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(stream)
    config_dir().mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(config_dir() / "tidy-downloads.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    log.addHandler(file_handler)

    # Without a console a crash would vanish silently; put it in the log file.
    def log_uncaught(exc_type, exc, tb):
        log.critical("unexpected error", exc_info=(exc_type, exc, tb))

    sys.excepthook = log_uncaught
    threading.excepthook = lambda a: log_uncaught(a.exc_type, a.exc_value, a.exc_traceback)


def _error(message: str) -> int:
    if sys.stderr is not None:
        print(f"error: {message}", file=sys.stderr)
    log.error(message)
    return 2


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tidy-downloads",
        description="Sort every finished download into a category folder. Never deletes, never overwrites.",
    )
    p.add_argument("--folder", type=Path, default=None, help="folder to tidy (default: ~/Downloads)")
    p.add_argument("--config", type=Path, default=None,
                   help="config file (default: ~/.config/tidy-downloads/config.toml)")
    p.add_argument("--once", action="store_true", help="sort once and exit instead of watching")
    p.add_argument("--dry-run", action="store_true", help="only show what would be moved (implies --once)")
    p.add_argument("--install-autostart", action="store_true",
                   help="start tidy-downloads automatically when Windows starts")
    p.add_argument("--uninstall-autostart", action="store_true", help="remove the Windows autostart entry")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _autostart(args: argparse.Namespace) -> int:
    from . import autostart

    try:
        if args.uninstall_autostart:
            removed = autostart.uninstall_autostart()
            log.info("autostart removed" if removed else "autostart was not installed")
        else:
            path = autostart.install_autostart(args.folder)
            log.info("autostart installed: %s", path)
    except NotImplementedError as exc:
        return _error(str(exc))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    folder = args.folder or Path.home() / "Downloads"
    config = args.config or config_dir() / "config.toml"

    _setup_logging()
    if args.install_autostart or args.uninstall_autostart:
        return _autostart(args)
    try:
        ext_map = load_rules(config)
    except ConfigError as exc:
        return _error(f"invalid config {exc}")
    if not folder.is_dir():
        return _error(f"folder not found: {folder}")

    if args.once or args.dry_run:
        sort_existing(folder, ext_map, dry_run=args.dry_run)
    else:
        watch(folder, ext_map)
    return 0
