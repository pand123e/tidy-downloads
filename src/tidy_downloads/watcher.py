"""Watch the Downloads folder and sort files as they arrive."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .mover import move_file
from .rules import category_for
from .stable import wait_until_stable

log = logging.getLogger("tidy_downloads")

RESCAN_SECONDS = 60.0


def sort_existing(downloads: Path, ext_map: dict[str, str], dry_run: bool = False) -> list[Path]:
    """Sort every top-level file right now. Returns the target paths."""
    targets = []
    for path in sorted(downloads.iterdir()):
        target = move_file(path, downloads, ext_map, dry_run=dry_run)
        if target is not None:
            targets.append(target)
    return targets


class _Sorter(FileSystemEventHandler):
    def __init__(self, downloads: Path, ext_map: dict[str, str], quiet_seconds: float):
        self.downloads = downloads
        self.ext_map = ext_map
        self.quiet_seconds = quiet_seconds
        self._busy: set[Path] = set()
        self._lock = threading.Lock()

    def submit(self, path: Path) -> None:
        if path.parent != self.downloads or category_for(path.name, self.ext_map) is None:
            return
        with self._lock:
            if path in self._busy:
                return
            self._busy.add(path)
        threading.Thread(target=self._handle, args=(path,), daemon=True).start()

    def _handle(self, path: Path) -> None:
        try:
            if wait_until_stable(path, quiet_seconds=self.quiet_seconds, poll=min(0.5, self.quiet_seconds / 3)):
                move_file(path, self.downloads, self.ext_map)
        except Exception:  # never let one file kill the watcher
            log.exception("error while sorting %s", path.name)
        finally:
            with self._lock:
                self._busy.discard(path)

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self.submit(Path(event.src_path))

    def on_modified(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self.submit(Path(event.src_path))

    def on_moved(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self.submit(Path(event.dest_path))

    def rescan(self) -> None:
        for path in self.downloads.iterdir():
            if path.is_file():
                self.submit(path)


def watch(
    downloads: Path,
    ext_map: dict[str, str],
    quiet_seconds: float = 3.0,
    stop_event: threading.Event | None = None,
) -> None:
    """Sort what is there, then keep sorting new files until stopped."""
    downloads = Path(downloads).resolve()
    stop_event = stop_event or threading.Event()
    sorter = _Sorter(downloads, ext_map, quiet_seconds)
    observer = Observer()
    observer.schedule(sorter, str(downloads), recursive=False)
    observer.start()
    log.info("watching %s", downloads)
    try:
        # Periodic rescan retries files that were locked or missed.
        while True:
            try:
                sorter.rescan()
            except OSError as exc:  # e.g. drive disconnected; try again next round
                log.warning("could not scan %s: %s", downloads, exc)
            if stop_event.wait(RESCAN_SECONDS):
                break
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()
        log.info("stopped")
