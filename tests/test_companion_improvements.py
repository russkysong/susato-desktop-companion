from dataclasses import replace
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication

from app.config.settings import Settings, load_settings
from app.main import Companion


@pytest.fixture
def companion(tmp_path):
    app = QApplication.instance() or QApplication([])
    instance = Companion(Settings(skin="susato-chibi", state_dir=tmp_path))
    yield instance
    instance._frame_timer.stop()
    instance._focus_timer.stop()
    if instance.tray is not None:
        instance.tray.hide()
    instance.overlay.close()
    _ = app


def test_hidden_companion_pauses_animation_and_resumes_when_shown(companion):
    companion.set_show_enabled(False)
    assert not companion.overlay.isVisible()
    assert not companion._frame_timer.isActive()
    companion.set_show_enabled(True)
    assert companion.overlay.isVisible()
    assert companion._frame_timer.isActive()
    companion.tick()
    # Breathing idle ticks at least once per drawn frame, so no frame is skipped.
    clip = companion.player.current_clip
    assert companion._frame_timer.interval() <= min(clip.durations) * 1000 + 1
    companion.poll_focus()
    assert companion.overlay.isVisible()
    assert companion._frame_timer.isActive()


def test_show_companion_works_when_its_menu_takes_focus(companion):
    companion.set_show_enabled(False)
    companion.poll_focus()
    companion.set_show_enabled(True)
    companion.poll_focus()
    assert companion.overlay.isVisible()
    assert companion._frame_timer.isActive()
    companion.set_show_enabled(False)
    assert not companion.overlay.isVisible()
    assert not companion._frame_timer.isActive()


def test_idle_tick_uses_elapsed_time_and_activity_resumes_fast_updates(companion, monkeypatch):
    companion.poll_focus()
    companion.tick()
    assert companion._wander is not None
    companion._wander._pause_left = 20.0
    monkeypatch.setattr("app.main.time.monotonic", lambda: 10.1)
    companion._last_tick = 10.0
    companion.tick()
    assert companion._wander._pause_left == pytest.approx(19.9)
    companion._wander._target_x, companion._wander._target_y = companion._wander.x + 60, companion._wander.y
    for _ in range(100):  # ease out of the standing sway first
        companion.player.update(0.02)
        companion.tick()
    assert companion.player.current_name.startswith("walk_")
    assert companion._frame_timer.interval() == 16


def test_visibility_and_scale_survive_restart(companion):
    import app.config.persist as persist

    companion.set_show_enabled(False)
    companion.set_scale(2)
    settings = load_settings(persist.settings.SAVED_SETTINGS_PATH)
    restarted = Companion(replace(settings, state_dir=companion.settings.state_dir))
    try:
        assert restarted.settings.sprite_scale == 2
        assert not restarted._show_enabled
        assert not restarted.overlay.isVisible()
        assert not restarted._frame_timer.isActive()
        restarted.set_show_enabled(True)
        assert load_settings(persist.settings.SAVED_SETTINGS_PATH).show_enabled
    finally:
        restarted._frame_timer.stop()
        restarted._focus_timer.stop()
        if restarted.tray is not None:
            restarted.tray.hide()
        restarted.overlay.close()


@pytest.mark.parametrize("geometry,position", [
    (QRect(800, 0, 800, 600), (1000, 100)),
    (QRect(-800, -200, 800, 600), (-600, -100)),
])
def test_drag_and_restore_use_secondary_display(companion, monkeypatch, geometry, position):
    primary = SimpleNamespace(availableGeometry=lambda: QRect(0, 0, 800, 600))
    secondary = SimpleNamespace(availableGeometry=lambda: geometry)
    monkeypatch.setattr(QApplication, "primaryScreen", lambda: primary)
    monkeypatch.setattr(QApplication, "screenAt", lambda point: secondary if geometry.contains(point) else primary)
    companion.overlay.show()
    companion.tick()
    companion.overlay.move(*position)
    companion._on_position_changed(*position)
    assert (companion.overlay.x(), companion.overlay.y()) == position
    companion.tick()
    assert (companion.overlay.x(), companion.overlay.y()) == position
    bounds = companion._feet_bounds(*companion._sprite_size())
    assert geometry.left() <= bounds.min_x < bounds.max_x <= geometry.right() + 1
    restored = Companion(replace(companion.settings, pos_x=position[0], pos_y=position[1]))
    try:
        restored.overlay.show()
        restored.tick()
        assert (restored.overlay.x(), restored.overlay.y()) == position
    finally:
        restored._frame_timer.stop()
        restored._focus_timer.stop()
        if restored.tray is not None:
            restored.tray.hide()
        restored.overlay.close()

    # A removed screen must recover onto a connected screen rather than disappear.
    monkeypatch.setattr(QApplication, "screenAt", lambda point: None)
    companion.tick()
    assert primary.availableGeometry().contains(companion.overlay.frameGeometry())
    assert primary.availableGeometry().contains(QPoint(companion._anchor[0], companion._anchor[1] - 1))


def test_drag_can_cross_displays_before_release(companion, monkeypatch):
    primary = SimpleNamespace(availableGeometry=lambda: QRect(0, 0, 800, 600))
    secondary = SimpleNamespace(availableGeometry=lambda: QRect(800, 0, 800, 600))
    monkeypatch.setattr(QApplication, "primaryScreen", lambda: primary)
    monkeypatch.setattr(QApplication, "screenAt", lambda point: secondary if point.x() >= 800 else primary)
    companion.overlay.show()
    companion.tick()
    companion.overlay.move(1000, 100)
    companion.overlay._drag_offset = QPoint(2, 2)
    companion.tick()
    assert companion.overlay.x() == 1000
    assert companion.overlay.y() == 100


def test_unchanged_sprite_does_not_request_another_repaint(companion):
    companion.overlay.show()
    companion.tick()
    updates = []
    companion.overlay.update = lambda: updates.append(True)
    image, mirror = companion._current_image()
    companion.overlay.set_frame(image, mirror)
    assert updates == []
    companion.overlay.set_frame(image, not mirror)
    assert updates == [True]


def test_standing_idle_ticks_only_when_the_frame_changes(companion):
    companion.player.play("idle", variant="cream")
    frame_ms = companion.player.current_clip.frame_duration(0) * 1000
    companion.player._elapsed = 0.0
    assert companion._next_tick_ms() == pytest.approx(frame_ms, abs=1)
    companion.player.play("walk_right")
    for _ in range(100):  # ease out of the standing sway first
        companion.player.update(0.02)
    assert companion._next_tick_ms() == 16


def test_hiding_updates_the_runtime_file(companion):
    import json

    companion._show_enabled = True
    companion.poll_focus()
    companion._show_enabled = False
    companion.poll_focus()
    path = companion.settings.state_dir / "runtime.json"
    assert json.loads(path.read_text())["show"] is False
