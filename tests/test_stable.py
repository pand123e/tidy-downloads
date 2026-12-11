import threading
import time

from tidy_downloads.stable import wait_until_stable

FAST = dict(quiet_seconds=0.3, poll=0.05)


def test_unchanged_file_is_stable(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"x")
    assert wait_until_stable(f, **FAST) is True


def test_waits_while_file_grows(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"")
    growth = 0.6

    def grow():
        end = time.monotonic() + growth
        with open(f, "ab") as fh:
            while time.monotonic() < end:
                fh.write(b"x" * 100)
                fh.flush()
                time.sleep(0.05)

    start = time.monotonic()
    t = threading.Thread(target=grow)
    t.start()
    assert wait_until_stable(f, **FAST) is True
    assert time.monotonic() - start >= growth
    t.join()


def test_deleted_file_is_not_stable(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"x")
    threading.Timer(0.1, f.unlink).start()
    assert wait_until_stable(f, quiet_seconds=1.0, poll=0.05) is False


def test_timeout_while_still_growing(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"")
    stop = threading.Event()

    def grow():
        with open(f, "ab") as fh:
            while not stop.is_set():
                fh.write(b"x")
                fh.flush()
                time.sleep(0.02)

    t = threading.Thread(target=grow)
    t.start()
    try:
        assert wait_until_stable(f, quiet_seconds=0.3, poll=0.05, timeout=0.5) is False
    finally:
        stop.set()
        t.join()
