from pathlib import Path

from app.config.settings import Settings, clamp_sprite_scale, load_settings


def test_clamp_sprite_scale_keeps_integer_1_to_2():
    assert clamp_sprite_scale(1) == 1
    assert clamp_sprite_scale(2) == 2
    assert clamp_sprite_scale(2.9) == 2
    assert clamp_sprite_scale(0) == 1
    assert clamp_sprite_scale(99) == 2


def test_load_settings_uses_defaults_when_file_missing(tmp_path: Path):
    settings = load_settings(tmp_path / "missing.toml")
    assert settings.sprite_scale == 1
    assert settings.skin == "susato-chibi"
    assert settings.corner == "bottom_right"
    assert settings.margin_x == 16
    assert settings.margin_y == 16
    assert settings.always_on_top is True
    assert settings.click_through is True
    assert settings.debug is False
    assert settings.show_enabled is True
    assert settings.pos_x is None
    assert settings.pos_y is None


def test_load_settings_reads_toml_and_clamps_scale(tmp_path: Path):
    path = tmp_path / "settings.toml"
    path.write_text(
        "\n".join(
            [
                "sprite_scale = 8",
                'corner = "top_left"',
                "margin_x = 4",
                "done_seconds = 3",  # from an older version; ignored
                "debug = true",
                'skin = "first-skin"',
                "show_enabled = false",
                "pos_x = 42",
                "pos_y = 99",
            ]
        ),
        encoding="utf-8",
    )
    settings = load_settings(path)
    assert settings.sprite_scale == 2
    assert settings.corner == "top_left"
    assert settings.margin_x == 4
    assert settings.margin_y == 16
    assert settings.debug is True
    assert settings.skin == "first-skin"
    assert settings.show_enabled is False
    assert settings.pos_x == 42
    assert settings.pos_y == 99


def test_project_settings_file_loads():
    root = Path(__file__).resolve().parents[1]
    settings = load_settings(root / "config" / "settings.toml")
    assert isinstance(settings, Settings)
    assert settings.sprite_scale in (1, 2)
    assert settings.pos_x is None and settings.pos_y is None
    assert settings.corner == "bottom_right"
    assert isinstance(settings.show_enabled, bool)