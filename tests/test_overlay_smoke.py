import os
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from app.config.settings import Settings
from app.main import Companion


def _make_companion(tmp_path: Path, **overrides) -> Companion:
    settings = replace(Settings(state_dir=tmp_path), **overrides)
    companion = Companion(settings)
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    companion.overlay.show()
    return companion


def _finish(companion: Companion) -> None:
    if companion.tray is not None:
        companion.tray.hide()
    companion.overlay.close()


def test_companion_shows_idle_frame_in_bottom_right_corner(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path)
    companion.tick()
    assert companion.player.current_name == "idle"
    assert not companion.overlay._image.isNull()
    screen = app.primaryScreen().availableGeometry()
    assert companion.overlay.y() + companion.overlay.height() == screen.y() + screen.height() - companion.settings.margin_y
    assert companion.overlay.x() + companion.overlay.width() <= screen.x() + screen.width() - companion.settings.margin_y
    _finish(companion)


def test_top_left_corner_setting_is_respected(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path, corner="top_left", margin_x=10, margin_y=12)
    companion.tick()
    screen = app.primaryScreen().availableGeometry()
    assert companion.overlay.y() == screen.y() + 12
    assert companion.overlay.x() >= screen.x() + 10
    _finish(companion)


def test_debug_hud_tick_does_not_use_qt_text(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path, debug=True)
    companion.tick()
    app.processEvents()
    assert companion.overlay.hud_height == 0
    _finish(companion)
    _ = app


def test_click_through_sets_transparent_for_input_flag(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path, click_through=True)
    companion.overlay.set_move_mode(False)
    flags = companion.overlay.windowFlags()
    assert flags & Qt.WindowType.WindowTransparentForInput
    assert companion.overlay.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    _finish(companion)
    _ = app


def test_poll_focus_places_overlay_when_showing(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = Companion(
        Settings(
            state_dir=tmp_path,
            pos_x=120,
            pos_y=80,
        )
    )
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    companion._show_enabled = True
    companion.overlay.hide()
    companion.overlay.move(0, 0)
    companion.poll_focus()
    assert companion.overlay.isVisible()
    assert companion.overlay.pos().x() != 0 or companion.overlay.pos().y() != 0
    _finish(companion)
    _ = app


def test_saved_position_uses_actual_sprite_size(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path, skin="susato-chibi", pos_x=120, pos_y=80, sprite_scale=2)
    companion.tick()
    assert (companion.overlay.x(), companion.overlay.y()) == (120, 80)
    _finish(companion)
    _ = app


def test_hide_during_drag_cancels_drag_and_stays_hidden(tmp_path):
    app = QApplication.instance() or QApplication([])
    companion = _make_companion(tmp_path)
    companion.tick()
    companion.overlay._drag_offset = QPoint(2, 2)
    assert companion.overlay.is_dragging()
    companion.set_show_enabled(False)
    assert not companion.overlay.is_dragging()
    companion.tick()
    assert not companion.overlay.isVisible()
    _finish(companion)
    _ = app
