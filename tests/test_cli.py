import logging
from pathlib import Path

import pytest

from tidy_downloads.cli import main


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setattr(Path, "home", lambda: h)
    yield h
    # don't leak file handlers between tests
    for handler in list(logging.getLogger("tidy_downloads").handlers):
        handler.close()
        logging.getLogger("tidy_downloads").removeHandler(handler)


@pytest.fixture
def downloads(tmp_path):
    d = tmp_path / "dl"
    d.mkdir()
    (d / "a.jpg").write_text("x")
    return d


def test_once_sorts_and_exits_zero(home, downloads):
    assert main(["--folder", str(downloads), "--once"]) == 0
    assert (downloads / "Images" / "a.jpg").exists()


def test_once_writes_log_file(home, downloads):
    main(["--folder", str(downloads), "--once"])
    log = home / ".config" / "tidy-downloads" / "tidy-downloads.log"
    assert "moved a.jpg -> Images/a.jpg" in log.read_text(encoding="utf-8")


def test_dry_run_changes_nothing(home, downloads, capsys):
    assert main(["--folder", str(downloads), "--dry-run"]) == 0
    assert (downloads / "a.jpg").exists()
    assert not (downloads / "Images").exists()
    assert "would move a.jpg" in capsys.readouterr().err


def test_broken_config_exits_two(home, downloads, tmp_path, capsys):
    cfg = tmp_path / "cfg.toml"
    cfg.write_text("[categories\n", encoding="utf-8")
    assert main(["--folder", str(downloads), "--config", str(cfg), "--once"]) == 2
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert str(cfg) in err
    assert "Traceback" not in err


def test_missing_folder_exits_two(home, tmp_path, capsys):
    assert main(["--folder", str(tmp_path / "nope"), "--once"]) == 2
    assert capsys.readouterr().err.startswith("error:")


def test_default_config_path_is_used(home, downloads):
    cfg_dir = home / ".config" / "tidy-downloads"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "config.toml").write_text('[categories]\nPics = [".jpg"]\n', encoding="utf-8")
    assert main(["--folder", str(downloads), "--once"]) == 0
    assert (downloads / "Pics" / "a.jpg").exists()
