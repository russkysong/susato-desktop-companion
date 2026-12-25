from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.config.settings import Settings
from app.main import Companion


def _companion(tmp_path: Path) -> Companion:
    app = QApplication.instance() or QApplication([])
    companion = Companion(Settings(state_dir=tmp_path))
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    _ = app
    return companion


def _finish(companion: Companion) -> None:
    if companion.tray is not None:
        companion.tray.hide()
    companion.overlay.close()


def test_show_companion_on_keeps_overlay_up(tmp_path: Path):
    companion = _companion(tmp_path)
    companion.overlay.hide()
    companion._frame_timer.stop()
    companion.poll_focus()
    assert companion.overlay.isVisible()
    assert companion._frame_timer.isActive()
    _finish(companion)


def test_show_companion_off_stays_hidden(tmp_path: Path):
    companion = _companion(tmp_path)
    companion._show_enabled = False
    companion.overlay.show()
    companion._frame_timer.start()
    companion.poll_focus()
    assert not companion.overlay.isVisible()
    assert not companion._frame_timer.isActive()
    _finish(companion)
