"""Move one file into its category folder. Never deletes, never overwrites."""

from __future__ import annotations

import errno
import logging
import os
import shutil
import stat
import sys
from pathlib import Path

from .rules import PARTIAL_EXTENSIONS, category_for

log = logging.getLogger("tidy_downloads")

_ERROR_NOT_SAME_DEVICE = 17  # Windows
_HIDDEN_OR_SYSTEM = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 2) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 4)


def unique_target(dest_dir: Path, name: str) -> Path:
    """Return the first free path: name, 'stem (1)suffix', 'stem (2)suffix', ..."""
    candidate = dest_dir / name
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 1
    while candidate.exists():
        candidate = dest_dir / f"{stem} ({n}){suffix}"
        n += 1
    return candidate


def _copy_exclusive(src: Path, target: Path) -> None:
    """Cross-device fallback: copy into a newly created target, then remove src."""
    with open(src, "rb") as fin, open(target, "xb") as fout:  # "x": fails if target exists
        try:
            shutil.copyfileobj(fin, fout)
        except BaseException:
            fout.close()
            target.unlink(missing_ok=True)
            raise
    try:
        shutil.copystat(src, target)
        os.unlink(src)
    except BaseException:
        target.unlink(missing_ok=True)  # never leave a duplicate behind
        raise


def _move_exclusive(src: Path, target: Path) -> None:
    """Move src to target. Raises FileExistsError instead of ever overwriting."""
    if sys.platform == "win32":
        try:
            os.rename(src, target)  # fails if target exists or src is open
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) != _ERROR_NOT_SAME_DEVICE:
                raise
    else:
        try:
            os.link(src, target)  # atomic, fails if target exists
            os.unlink(src)
            return
        except (FileExistsError, FileNotFoundError):
            raise
        except OSError as exc:
            if exc.errno not in (errno.EXDEV, errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EMLINK):
                raise
    _copy_exclusive(src, target)


def _is_hidden(path: Path) -> bool:
    attrs = getattr(path.stat(), "st_file_attributes", 0)
    return bool(attrs & _HIDDEN_OR_SYSTEM)


def _has_partial_sibling(path: Path) -> bool:
    """Firefox keeps an empty 'x.pdf' next to 'x.pdf.part' while downloading."""
    return any(path.with_name(path.name + ext).exists() for ext in PARTIAL_EXTENSIONS)


def move_file(
    path: Path, downloads: Path, ext_map: dict[str, str], dry_run: bool = False
) -> Path | None:
    """Move a top-level file of `downloads` into its category folder.

    Returns the target path, or None if the file was skipped.
    """
    try:
        if path.parent.resolve() != downloads.resolve() or not path.is_file():
            return None
        category = category_for(path.name, ext_map)
        if category is None or _is_hidden(path) or _has_partial_sibling(path):
            return None
    except FileNotFoundError:
        return None

    dest_dir = downloads / category
    if dest_dir.exists() and not dest_dir.is_dir():
        log.warning("skipped %s: '%s' exists but is not a folder", path.name, category)
        return None
    if dry_run:
        target = unique_target(dest_dir, path.name)
        log.info("would move %s -> %s/%s", path.name, category, target.name)
        return target

    try:
        dest_dir.mkdir(exist_ok=True)
        while True:
            target = unique_target(dest_dir, path.name)
            try:
                _move_exclusive(path, target)
                break
            except FileExistsError:
                continue  # someone else took this name in the meantime; pick the next
    except FileNotFoundError:
        log.debug("skipped %s: file disappeared", path.name)
        return None
    except PermissionError:
        log.warning("skipped %s: file is in use, will retry later", path.name)
        return None
    except OSError as exc:
        log.warning("skipped %s: %s", path.name, exc)
        return None
    log.info("moved %s -> %s/%s", path.name, category, target.name)
    return target
