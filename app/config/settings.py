from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import tomllib

from app.rendering.placement import BOTTOM_RIGHT

MIN_SPRITE_SCALE = 1
MAX_SPRITE_SCALE = 2

DEFAULT_SETTINGS_PATH = Path(__file__).resolve().parents[2] / "config" / "settings.toml"
STATE_DIR = Path.home() / ".coding-pet"
# What the app remembers (position, size, menu choices); it wins over the project's file.
SAVED_SETTINGS_PATH = STATE_DIR / "settings.toml"

logger = logging.getLogger("desktop_companion")


def clamp_sprite_scale(value: float | int) -> int:
    return max(MIN_SPRITE_SCALE, min(MAX_SPRITE_SCALE, int(value)))


@dataclass(frozen=True)
class Settings:
    sprite_scale: int = 1
    show_enabled: bool = True
    skin: str = "susato-chibi"
    corner: str = BOTTOM_RIGHT
    margin_x: int = 16
    margin_y: int = 16
    # Free placement (window top-left). When both set, corner/margins are ignored.
    pos_x: int | None = None
    pos_y: int | None = None
    # Where runtime.json goes; tests point it elsewhere.
    state_dir: Path = STATE_DIR
    # Minutes on screen between tea breaks; 0 is off, 25 and 50 are focus rounds.
    tea_break_minutes: int = 0
    animation_speed_multiplier: float = 1.0
    always_on_top: bool = True
    click_through: bool = True
    debug: bool = False


def _optional_int(data: dict, key: str) -> int | None:
    if key not in data or data[key] is None:
        return None
    return int(data[key])


def _read_saved() -> dict:
    try:
        return tomllib.loads(SAVED_SETTINGS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        logger.warning("Could not read %s; using the defaults", SAVED_SETTINGS_PATH)
        return {}


def load_settings(path: Path | None = None) -> Settings:
    """The project's settings with the remembered ones on top, or just ``path``."""
    settings_path = path or DEFAULT_SETTINGS_PATH
    data: dict = {}
    if settings_path.is_file():
        with settings_path.open("rb") as handle:
            data = tomllib.load(handle)
    if path is None:
        data |= _read_saved()
    defaults = Settings()
    return Settings(
        sprite_scale=clamp_sprite_scale(data.get("sprite_scale", defaults.sprite_scale)),
        show_enabled=bool(data.get("show_enabled", defaults.show_enabled)),
        skin=str(data.get("skin", defaults.skin)),
        corner=str(data.get("corner", defaults.corner)),
        margin_x=int(data.get("margin_x", defaults.margin_x)),
        margin_y=int(data.get("margin_y", defaults.margin_y)),
        pos_x=_optional_int(data, "pos_x"),
        pos_y=_optional_int(data, "pos_y"),
        tea_break_minutes=max(0, int(data.get("tea_break_minutes", defaults.tea_break_minutes))),
        animation_speed_multiplier=float(
            data.get("animation_speed_multiplier", defaults.animation_speed_multiplier)
        ),
        always_on_top=bool(data.get("always_on_top", defaults.always_on_top)),
        click_through=bool(data.get("click_through", defaults.click_through)),
        debug=bool(data.get("debug", defaults.debug)),
    )
