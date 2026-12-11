"""Move one file into its category folder. Never deletes, never overwrites."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from .rules import category_for

log = logging.getLogger("tidy_downloads")


def unique_target(dest_dir: Path, name: str) -> Path:
    """Return the first free path: name, 'stem (1)suffix', 'stem (2)suffix', ..."""
    candidate = dest_dir / name
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 1
    while candidate.exists():
        candidate = dest_dir / f"{stem} ({n}){suffix}"
        n += 1
    return candidate


def move_file(
    path: Path, downloads: Path, ext_map: dict[str, str], dry_run: bool = False
) -> Path | None:
    """Move a top-level file of `downloads` into its category folder.

    Returns the target path, or None if the file was skipped.
    """
    if path.parent.resolve() != downloads.resolve() or not path.is_file():
        return None
    category = category_for(path.name, ext_map)
    if category is None:
        return None

    dest_dir = downloads / category
    target = unique_target(dest_dir, path.name)
    if dry_run:
        log.info("would move %s -> %s/%s", path.name, category, target.name)
        return target

    try:
        dest_dir.mkdir(exist_ok=True)
        shutil.move(str(path), str(target))
    except FileNotFoundError:
        log.debug("skipped %s: file disappeared", path.name)
        return None
    except PermissionError:
        log.warning("skipped %s: file is in use, will retry later", path.name)
        return None
    log.info("moved %s -> %s/%s", path.name, category, target.name)
    return target
