"""The menu panel used on macOS."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.config.settings import Settings
from app.main import Companion
from app.rendering.menu_panel import FRAMES, MOTIONS, WIDTH, MenuPanel, _Row
from app.rendering.tray import build_tray_menu


@pytest.fixture
def companion(tmp_path):
    gui = QApplication.instance() or QApplication([])
    instance = Companion(Settings(state_dir=tmp_path))
    instance._frame_timer.stop()
    instance._focus_timer.stop()
    yield instance
    if instance.tray is not None:
        instance.tray.hide()
    instance.overlay.close()
    _ = gui


@pytest.fixture
def panel(companion):
    about = []
    result = MenuPanel(companion._tray_callbacks(), lambda: about.append(True))
    result.about = about
    yield result
    result.hide()


def test_every_control_works(companion, panel):
    played, quits = [], []
    companion.play_motion = played.append
    companion.quit_app = lambda: quits.append(True)
    panel.callbacks = companion._tray_callbacks()
    panel.popup(QPoint(300, 0))
    assert panel.isVisible() and panel.width() == WIDTH
    assert not panel.button("Walk").isVisible()  # pictures unfold from Motions
    closed = panel.sizeHint().height()
    panel.button("Motions").click()
    assert panel.sizeHint().height() > closed
    for motion in MOTIONS:
        assert not panel.button(motion.label).isHidden()
        panel.button(motion.label).click()
        assert not panel.isVisible()  # out of the way, so she can be seen
    assert played == [motion.play for motion in MOTIONS]
    panel.button("Show companion").click()
    assert not companion._show_enabled
    panel.refresh()
    assert not panel.button("Walk").isEnabled()
    panel.button("Compact size").click()
    assert companion.settings.sprite_scale == (2 if not panel.button("Compact size").isChecked() else 1)
    panel.button("About").click()
    panel.button("Quit").click()
    assert panel.about == [True] and quits == [True]


def test_every_motion_has_its_picture(panel):
    panel.build()
    for motion in MOTIONS:
        assert (FRAMES / motion.picture).is_file(), motion.picture
        assert not panel.button(motion.label)._pixmap.isNull()


def test_clicking_the_icon_again_closes_it(panel):
    panel.popup(QPoint(300, 0))
    panel.popup(QPoint(300, 0))
    assert not panel.isVisible()
    panel.popup(QPoint(300, 0))  # the same click that closed it
    assert not panel.isVisible()


def test_escape_closes_and_panel_stays_on_screen(panel):
    screen = QApplication.primaryScreen().availableGeometry()
    panel.popup(QPoint(screen.right(), 0))
    assert screen.contains(panel.geometry())
    QTest.keyClick(panel, Qt.Key.Key_Escape)
    assert not panel.isVisible()


def test_open_motions_still_leave_quit_on_a_short_screen(panel):
    screen = QApplication.primaryScreen().availableGeometry()
    panel.popup(QPoint(300, 0))
    assert panel._portrait_shown
    panel.button("Motions").click()
    assert panel._portrait_shown == (panel.height() <= screen.height() - 12 and panel.height() > 800)
    assert panel.height() <= 911
    assert screen.contains(panel.geometry())
    panel.button("Motions").click()
    assert panel._portrait_shown  # she comes back when the pictures fold away


def test_both_menus_list_the_same_rows_in_the_same_order(companion, panel):
    panel.build()
    menu = build_tray_menu(companion._tray_callbacks())
    plain = [a.text() for a in menu.actions() if a.text()][1:]
    drawn = [b for b in panel._content.findChildren(_Row) if not b.tick]
    drawn.sort(key=lambda b: panel._content.layout().indexOf(b))
    assert [b.text() for b in drawn] == plain
