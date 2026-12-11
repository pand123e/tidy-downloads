"""Regression tests for problems found in the final review (real files, no mocks where possible)."""

import logging
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tidy_downloads import watcher
from tidy_downloads.cli import main
from tidy_downloads.mover import move_file
from tidy_downloads.rules import category_for, load_rules

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


@pytest.fixture
def m():
    return load_rules(None)


# 1: concurrent moves must never overwrite ---------------------------------

def test_concurrent_moves_never_lose_a_file(tmp_path, m):
    for trial in range(30):
        d = tmp_path / f"t{trial}"
        (d / "Documents").mkdir(parents=True)
        (d / "Documents" / "invoice.pdf").write_text("existing")
        (d / "invoice.pdf").write_text("A")
        (d / "invoice (1).pdf").write_text("B")
        barrier = threading.Barrier(2)

        def go(name):
            barrier.wait()
            move_file(d / name, d, m)

        threads = [threading.Thread(target=go, args=(n,)) for n in ("invoice.pdf", "invoice (1).pdf")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        contents = sorted(p.read_text() for p in (d / "Documents").iterdir())
        assert contents == ["A", "B", "existing"], f"trial {trial}: {contents}"


# 2: a locked file must not be copied ------------------------------------

@windows_only
def test_locked_file_is_not_copied(tmp_path, m):
    f = tmp_path / "invoice.docx"
    f.write_text("x")
    with open(f, "rb"):  # Python's open() on Windows blocks rename/delete
        for _ in range(3):
            assert move_file(f, tmp_path, m) is None
    docs = tmp_path / "Documents"
    assert not docs.exists() or list(docs.iterdir()) == []
    assert f.exists()
    # once closed it is moved normally
    assert move_file(f, tmp_path, m) == tmp_path / "Documents" / "invoice.docx"


# 3: Firefox placeholder next to a .part file ----------------------------

def test_placeholder_with_partial_sibling_is_left_alone(tmp_path, m):
    (tmp_path / "file.pdf").write_bytes(b"")
    (tmp_path / "file.pdf.part").write_bytes(b"data")
    assert move_file(tmp_path / "file.pdf", tmp_path, m) is None
    assert (tmp_path / "file.pdf").exists()


# 4: watcher must survive errors during rescan ---------------------------

def test_watcher_survives_rescan_error(tmp_path, m, monkeypatch):
    monkeypatch.setattr(watcher, "RESCAN_SECONDS", 0.1)
    real_rescan = watcher._Sorter.rescan
    calls = {"n": 0}

    def flaky(self):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("drive went away")
        real_rescan(self)

    monkeypatch.setattr(watcher._Sorter, "rescan", flaky)
    stop = threading.Event()
    t = threading.Thread(target=watcher.watch, args=(tmp_path, m),
                         kwargs=dict(quiet_seconds=0.2, stop_event=stop))
    t.start()
    try:
        time.sleep(0.6)
        assert t.is_alive()
        assert calls["n"] >= 3
    finally:
        stop.set()
        t.join(timeout=5)


def test_uncaught_errors_go_to_log_file(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    dl = tmp_path / "dl"
    dl.mkdir()
    try:
        main(["--folder", str(dl), "--once"])
        try:
            raise ValueError("boom")
        except ValueError:
            sys.excepthook(*sys.exc_info())
        log = home / ".config" / "tidy-downloads" / "tidy-downloads.log"
        assert "boom" in log.read_text(encoding="utf-8")
    finally:
        lg = logging.getLogger("tidy_downloads")
        for h in list(lg.handlers):
            h.close()
            lg.removeHandler(h)


# 5: a file occupying the category folder name ---------------------------

def test_file_named_like_category_does_not_crash(tmp_path, m):
    (tmp_path / "Other").write_text("i am a file")
    (tmp_path / "weird.xyz").write_text("x")
    assert move_file(tmp_path / "weird.xyz", tmp_path, m) is None
    assert (tmp_path / "weird.xyz").exists()


# 7: Windows hidden files and Office lock files --------------------------

def test_office_lock_file_is_left_alone(m):
    assert category_for("~$invoice.docx", m) is None


@windows_only
def test_windows_hidden_file_is_left_alone(tmp_path, m):
    f = tmp_path / "secret.pdf"
    f.write_text("x")
    subprocess.run(["attrib", "+h", str(f)], check=True)
    assert move_file(f, tmp_path, m) is None
    assert f.exists()
