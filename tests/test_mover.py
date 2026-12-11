import shutil

import pytest

from tidy_downloads import mover
from tidy_downloads.mover import move_file, unique_target
from tidy_downloads.rules import load_rules


@pytest.fixture
def m():
    return load_rules(None)


def test_moves_to_category(tmp_path, m):
    src = tmp_path / "a.pdf"
    src.write_text("x")
    target = move_file(src, tmp_path, m)
    assert target == tmp_path / "Documents" / "a.pdf"
    assert target.read_text() == "x"
    assert not src.exists()


def test_never_overwrites(tmp_path, m):
    (tmp_path / "Documents").mkdir()
    old = tmp_path / "Documents" / "a.pdf"
    old.write_text("old")

    (tmp_path / "a.pdf").write_text("new1")
    assert move_file(tmp_path / "a.pdf", tmp_path, m) == tmp_path / "Documents" / "a (1).pdf"
    (tmp_path / "a.pdf").write_text("new2")
    assert move_file(tmp_path / "a.pdf", tmp_path, m) == tmp_path / "Documents" / "a (2).pdf"

    assert old.read_text() == "old"
    assert (tmp_path / "Documents" / "a (1).pdf").read_text() == "new1"
    assert (tmp_path / "Documents" / "a (2).pdf").read_text() == "new2"


def test_unique_target_without_clash(tmp_path):
    assert unique_target(tmp_path, "x.zip") == tmp_path / "x.zip"


def test_dry_run_moves_nothing(tmp_path, m):
    src = tmp_path / "a.jpg"
    src.write_text("x")
    assert move_file(src, tmp_path, m, dry_run=True) == tmp_path / "Images" / "a.jpg"
    assert src.exists()
    assert not (tmp_path / "Images").exists()


def test_ignores_directories(tmp_path, m):
    (tmp_path / "folder.zip").mkdir()
    assert move_file(tmp_path / "folder.zip", tmp_path, m) is None
    assert (tmp_path / "folder.zip").is_dir()


def test_ignores_files_in_subfolders(tmp_path, m):
    (tmp_path / "sub").mkdir()
    f = tmp_path / "sub" / "a.pdf"
    f.write_text("x")
    assert move_file(f, tmp_path, m) is None
    assert f.exists()


def test_ignored_file_returns_none(tmp_path, m):
    f = tmp_path / "x.crdownload"
    f.write_text("x")
    assert move_file(f, tmp_path, m) is None
    assert f.exists()


def test_vanished_file_returns_none(tmp_path, m):
    assert move_file(tmp_path / "gone.pdf", tmp_path, m) is None


def test_locked_file_returns_none(tmp_path, m, monkeypatch):
    f = tmp_path / "open.pdf"
    f.write_text("x")

    def locked(*args, **kwargs):
        raise PermissionError("in use")

    monkeypatch.setattr(mover.shutil, "move", locked)
    assert move_file(f, tmp_path, m) is None
    assert f.exists()


def test_vanishing_during_move_returns_none(tmp_path, m, monkeypatch):
    f = tmp_path / "a.pdf"
    f.write_text("x")

    def vanished(*args, **kwargs):
        raise FileNotFoundError("gone")

    monkeypatch.setattr(mover.shutil, "move", vanished)
    assert move_file(f, tmp_path, m) is None
