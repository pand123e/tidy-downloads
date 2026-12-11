"""Start tidy-downloads automatically when Windows starts.

A tiny VBScript in the user's Startup folder launches the watcher without a
console window. No registry changes, no admin rights.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

SCRIPT_NAME = "tidy-downloads.vbs"
_NOT_WINDOWS = "Autostart is only automated on Windows; see README"


def _require_windows() -> None:
    if sys.platform != "win32":
        raise NotImplementedError(_NOT_WINDOWS)


def startup_dir() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def launch_command() -> str:
    """The command line that starts the watcher without a console."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    return f'"{pythonw if pythonw.exists() else exe}" -m tidy_downloads'


def install_autostart(folder: Path | None = None) -> Path:
    _require_windows()
    command = launch_command()
    if folder is not None:
        command += f' --folder "{Path(folder).resolve()}"'
    vbs_string = command.replace('"', '""')
    script = f'CreateObject("WScript.Shell").Run "{vbs_string}", 0, False\r\n'
    target = startup_dir() / SCRIPT_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    # UTF-16 with BOM so paths with umlauts etc. survive in Windows Script Host.
    target.write_text(script, encoding="utf-16")
    return target


def uninstall_autostart() -> bool:
    _require_windows()
    target = startup_dir() / SCRIPT_NAME
    if target.exists():
        target.unlink()
        return True
    return False
