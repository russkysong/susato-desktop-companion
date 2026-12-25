"""Remember settings the app changes in ~/.coding-pet/settings.toml."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from app.config import settings


def _write_whole(path: Path, text: str) -> None:
    """Swap the finished file in, so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, path)


def _update_toml_value(path: Path, key: str, value: str | int | bool) -> None:
    """Update a simple assignment while preserving its inline comment."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    scalar = r'"(?:\\.|[^"\\])*"|[-+]?\d+|true|false'
    pattern = re.compile(rf'(?m)^([ \t]*{re.escape(key)}[ \t]*=[ \t]*)(?:{scalar})([ \t]*(?:#.*)?)$')
    encoded = json.dumps(value, ensure_ascii=False)
    if pattern.search(text):
        _write_whole(path, pattern.sub(lambda match: match[1] + encoded + match[2], text, count=1))
        return
    suffix = "" if text.endswith("\n") or not text else "\n"
    _write_whole(path, text + suffix + f'{key} = {encoded}\n')


def update_toml_string(path: Path, key: str, value: str) -> None:
    _update_toml_value(path, key, value)


def update_toml_int(path: Path, key: str, value: int) -> None:
    _update_toml_value(path, key, value)


def persist_show_enabled(enabled: bool, path: Path | None = None) -> None:
    _update_toml_value(path or settings.SAVED_SETTINGS_PATH, "show_enabled", enabled)


def persist_scale(scale: int, path: Path | None = None) -> None:
    update_toml_int(path or settings.SAVED_SETTINGS_PATH, "sprite_scale", scale)


def persist_tea_break(minutes: int, path: Path | None = None) -> None:
    update_toml_int(path or settings.SAVED_SETTINGS_PATH, "tea_break_minutes", minutes)


def persist_skin(skin: str, path: Path | None = None) -> None:
    update_toml_string(path or settings.SAVED_SETTINGS_PATH, "skin", skin)


def persist_position(pos_x: int, pos_y: int, path: Path | None = None) -> None:
    target = path or settings.SAVED_SETTINGS_PATH
    update_toml_int(target, "pos_x", pos_x)
    update_toml_int(target, "pos_y", pos_y)
