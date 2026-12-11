import sys

import pytest

from tidy_downloads import autostart
from tidy_downloads.cli import main

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


@pytest.fixture
def appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    return tmp_path


@windows_only
def test_install_creates_startup_script(appdata):
    path = autostart.install_autostart()
    assert path.parent == appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    text = path.read_text(encoding="utf-16")
    assert "tidy_downloads" in text or sys.executable in text
    assert ", 0, False" in text  # hidden window


@windows_only
def test_install_passes_folder(appdata, tmp_path):
    path = autostart.install_autostart(tmp_path / "My Downloads")
    assert "My Downloads" in path.read_text(encoding="utf-16")


@windows_only
def test_uninstall(appdata):
    path = autostart.install_autostart()
    assert autostart.uninstall_autostart() is True
    assert not path.exists()
    assert autostart.uninstall_autostart() is False


@windows_only
def test_launch_command_uses_pythonw(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert "pythonw" in autostart.launch_command().lower()


@windows_only
def test_launch_command_frozen_exe(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Tools\tidy-downloads.exe")
    assert autostart.launch_command() == r'"C:\Tools\tidy-downloads.exe"'


@pytest.mark.skipif(sys.platform == "win32", reason="non-Windows behaviour")
def test_not_windows_raises():
    with pytest.raises(NotImplementedError):
        autostart.install_autostart()


@windows_only
def test_cli_install_and_uninstall(appdata, tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    assert main(["--install-autostart"]) == 0
    assert (autostart.startup_dir() / autostart.SCRIPT_NAME).exists()
    assert main(["--uninstall-autostart"]) == 0
    assert not (autostart.startup_dir() / autostart.SCRIPT_NAME).exists()
