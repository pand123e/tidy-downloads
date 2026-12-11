import threading
import time

import pytest

from tidy_downloads.rules import load_rules
from tidy_downloads.watcher import sort_existing, watch


@pytest.fixture
def m():
    return load_rules(None)


def wait_for(path, seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists():
            return True
        time.sleep(0.05)
    return False


def test_sort_existing(tmp_path, m):
    (tmp_path / "a.jpg").write_text("x")
    (tmp_path / "b.pdf").write_text("x")
    (tmp_path / "c.crdownload").write_text("x")
    (tmp_path / "sub").mkdir()

    targets = sort_existing(tmp_path, m)

    assert sorted(t.name for t in targets) == ["a.jpg", "b.pdf"]
    assert (tmp_path / "Images" / "a.jpg").exists()
    assert (tmp_path / "Documents" / "b.pdf").exists()
    assert (tmp_path / "c.crdownload").exists()
    assert (tmp_path / "sub").is_dir()


@pytest.fixture
def running_watch(tmp_path, m):
    stop = threading.Event()
    t = threading.Thread(
        target=watch, args=(tmp_path, m), kwargs=dict(quiet_seconds=0.3, stop_event=stop)
    )
    t.start()
    time.sleep(0.5)  # let the observer start
    yield tmp_path
    stop.set()
    t.join(timeout=5)
    assert not t.is_alive()


def test_watch_sorts_renamed_browser_download(running_watch):
    d = running_watch
    part = d / "x.crdownload"
    part.write_bytes(b"data")
    time.sleep(0.2)
    part.rename(d / "x.zip")
    assert wait_for(d / "Archives" / "x.zip")
    assert not part.exists()


def test_watch_sorts_new_file(running_watch):
    d = running_watch
    (d / "song.mp3").write_bytes(b"data")
    assert wait_for(d / "Audio" / "song.mp3")


def test_watch_sorts_existing_files_on_start(tmp_path, m):
    (tmp_path / "old.png").write_text("x")
    stop = threading.Event()
    t = threading.Thread(
        target=watch, args=(tmp_path, m), kwargs=dict(quiet_seconds=0.3, stop_event=stop)
    )
    t.start()
    try:
        assert wait_for(tmp_path / "Images" / "old.png")
    finally:
        stop.set()
        t.join(timeout=5)
