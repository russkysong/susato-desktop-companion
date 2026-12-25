from pathlib import Path
import tomllib

import pytest

from app.config import settings
from app.config.persist import persist_position, persist_show_enabled, persist_skin, update_toml_string


def test_update_toml_string_replaces_existing_key(tmp_path: Path):
    path = tmp_path / "settings.toml"
    path.write_text('skin = "kay-chibi"\ncorner = "bottom_right"\n', encoding="utf-8")
    update_toml_string(path, "skin", "yuni-chibi")
    text = path.read_text(encoding="utf-8")
    assert 'skin = "yuni-chibi"' in text
    assert 'corner = "bottom_right"' in text


def test_persist_skin_appends_when_missing(tmp_path: Path):
    path = tmp_path / "settings.toml"
    path.write_text("debug = false\n", encoding="utf-8")
    persist_skin("susato-chibi", path)
    assert 'skin = "susato-chibi"' in path.read_text(encoding="utf-8")


def test_persist_position_writes_and_updates_ints(tmp_path: Path):
    path = tmp_path / "settings.toml"
    path.write_text("debug = false\n", encoding="utf-8")
    persist_position(10, 20, path)
    text = path.read_text(encoding="utf-8")
    assert "pos_x = 10" in text
    assert "pos_y = 20" in text
    persist_position(30, 40, path)
    text = path.read_text(encoding="utf-8")
    assert "pos_x = 30" in text
    assert "pos_y = 40" in text
    assert text.count("pos_x") == 1


def test_persist_handles_inline_comments_and_escaped_strings(tmp_path: Path):
    path = tmp_path / "settings.toml"
    path.write_text('skin = "susato-chibi" # favorite\npos_x = 10 # left\npos_y = 20\n')
    persist_skin('quoted "companion" \\ skin', path)
    persist_position(30, 40, path)
    data = tomllib.loads(path.read_text())
    assert data["skin"] == 'quoted "companion" \\ skin'
    assert (data["pos_x"], data["pos_y"]) == (30, 40)
    assert "# favorite" in path.read_text()
    assert "# left" in path.read_text()


def test_choices_are_remembered_outside_the_project():
    before = settings.DEFAULT_SETTINGS_PATH.read_bytes()
    persist_position(30, 40)
    persist_show_enabled(False)
    loaded = settings.load_settings()
    assert (loaded.pos_x, loaded.pos_y, loaded.show_enabled) == (30, 40, False)
    assert loaded.margin_x == settings.load_settings(settings.DEFAULT_SETTINGS_PATH).margin_x
    assert settings.DEFAULT_SETTINGS_PATH.read_bytes() == before
    assert [path.name for path in settings.SAVED_SETTINGS_PATH.parent.iterdir()] == ["settings.toml"]


def test_a_damaged_saved_file_does_not_stop_her():
    settings.SAVED_SETTINGS_PATH.parent.mkdir(parents=True)
    settings.SAVED_SETTINGS_PATH.write_text("pos_x = ", encoding="utf-8")
    assert settings.load_settings() == settings.load_settings(settings.DEFAULT_SETTINGS_PATH)


def test_a_failed_save_keeps_the_old_file(monkeypatch):
    persist_position(30, 40)
    before = settings.SAVED_SETTINGS_PATH.read_bytes()

    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr("app.config.persist.os.replace", fail)
    with pytest.raises(OSError):
        persist_position(1, 2)
    assert settings.SAVED_SETTINGS_PATH.read_bytes() == before
