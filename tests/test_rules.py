import pytest

from tidy_downloads.rules import ConfigError, category_for, load_rules


@pytest.fixture
def m():
    return load_rules(None)


def test_known_extension_case_insensitive(m):
    assert category_for("Photo.JPG", m) == "Images"


def test_program(m):
    assert category_for("setup.exe", m) == "Programs"


def test_unknown_extension_goes_to_other(m):
    assert category_for("weird.xyz", m) == "Other"


def test_no_extension_goes_to_other(m):
    assert category_for("README", m) == "Other"


@pytest.mark.parametrize(
    "name", ["a.crdownload", "a.PART", "a.tmp", "a.download", "a.opdownload"]
)
def test_partial_downloads_are_left_alone(m, name):
    assert category_for(name, m) is None


@pytest.mark.parametrize("name", ["desktop.ini", "Thumbs.db", ".hidden"])
def test_system_and_hidden_files_are_left_alone(m, name):
    assert category_for(name, m) is None


def test_user_category_from_config(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('[categories]\nEbooks = [".epub"]\n', encoding="utf-8")
    m = load_rules(cfg)
    assert category_for("b.epub", m) == "Ebooks"
    assert category_for("a.jpg", m) == "Images"  # defaults still there


def test_user_category_replaces_default_with_same_name(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('[categories]\nImages = [".png"]\n', encoding="utf-8")
    m = load_rules(cfg)
    assert category_for("a.png", m) == "Images"
    assert category_for("a.jpg", m) == "Other"


def test_invalid_toml_raises_config_error(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text("[categories\nnope", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_rules(cfg)


def test_missing_config_gives_defaults(tmp_path, m):
    assert load_rules(tmp_path / "missing.toml") == m
