"""Decide when a download is finished."""

from __future__ import annotations

import time
from pathlib import Path


def wait_until_stable(
    path: Path, quiet_seconds: float = 3.0, poll: float = 0.5, timeout: float = 600.0
) -> bool:
    """Block until the file has not changed for `quiet_seconds`.

    Returns False if the file disappears or `timeout` is reached first.
    """
    deadline = time.monotonic() + timeout
    last = None
    last_change = time.monotonic()
    while True:
        try:
            st = path.stat()
        except FileNotFoundError:
            return False
        current = (st.st_size, st.st_mtime_ns)
        now = time.monotonic()
        if current != last:
            last, last_change = current, now
        elif now - last_change >= quiet_seconds:
            return True
        if now >= deadline:
            return False
        time.sleep(poll)
