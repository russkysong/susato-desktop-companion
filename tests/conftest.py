"""Keep GUI QA away from the user's config."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def isolate_companion_settings(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.SAVED_SETTINGS_PATH", tmp_path / "saved" / "settings.toml")
