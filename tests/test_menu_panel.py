"""The menu panel used on macOS and Windows."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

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
    companion.tray = companion.tray or QSystemTrayIcon()  # without one she cannot be hidden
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
    assert not panel.button("Walk").isVisible()  # pictures open from Motions
    panel.button("Motions").click()
    assert panel.button("Walk").isVisible()
    for motion in MOTIONS:
        assert not panel.button(motion.label).isHidden()
        panel.button(motion.label).click()
        assert not panel.isVisible()  # out of the way, so she can be seen
    assert played == [motion.play for motion in MOTIONS]
    panel.button("Show companion").click()
    assert not companion._show_enabled
    panel.refresh()
    assert not panel.button("Walk").isEnabled()
    panel.button("Half size").click()
    assert companion.settings.sprite_scale == (2 if not panel.button("Half size").isChecked() else 1)
    panel.button("About").click()
    panel.button("Quit").click()
    assert panel.about == [True] and quits == [True]


def test_going_to_another_app_closes_it_on_windows(panel, monkeypatch):
    monkeypatch.setattr("app.rendering.menu_panel.sys.platform", "win32")
    panel.popup(QPoint(300, 0))
    panel._on_focus_window(None)
    assert not panel.isVisible()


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


@pytest.mark.parametrize("edge", ["left", "right"])
def test_motions_open_beside_the_menu_without_moving_it(panel, edge):
    screen = QApplication.primaryScreen().availableGeometry()
    panel.popup(QPoint(getattr(screen, edge)(), 0))
    menu = panel._content
    corner, size = menu.mapToGlobal(QPoint(0, 0)), menu.size()
    panel.button("Motions").click()
    assert menu.mapToGlobal(QPoint(0, 0)) == corner and menu.size() == size
    first, second = panel._cards()
    assert second.size() == panel._pictures.sizeHint() and panel.rect().contains(second)
    assert (second.left() > first.right()) if edge == "left" else (second.right() < first.left())
    assert panel.height() == size.height()  # the pictures never make the menu taller
    assert screen.contains(panel.geometry())
    panel.button("Motions").click()
    assert menu.mapToGlobal(QPoint(0, 0)) == corner and panel.width() == WIDTH


def test_motions_open_away_from_her(panel):
    screen = QApplication.primaryScreen().availableGeometry()
    her = QRect(screen.right() - 100, screen.bottom() - 160, 96, 128)
    panel.popup_beside(her)
    panel.button("Motions").click()
    assert not panel.geometry().intersects(her)


def test_a_click_between_the_cards_closes_it(panel):
    panel.popup(QPoint(0, 0))
    panel.button("Motions").click()
    QTest.mouseClick(panel, Qt.MouseButton.LeftButton, pos=QPoint(WIDTH + 100, 2))
    assert not panel.isVisible()
    panel._hidden_at = 0.0
    panel.popup(QPoint(0, 0))
    assert panel.width() == WIDTH  # the motions start closed


def test_both_menus_list_the_same_rows_in_the_same_order(companion, panel):
    panel.build()
    menu = build_tray_menu(companion._tray_callbacks())
    plain = [a.text() for a in menu.actions() if a.text()][1:]
    drawn = [b for b in panel._content.findChildren(_Row) if not b.tick]
    drawn.sort(key=lambda b: panel._content.layout().indexOf(b))
    assert [b.text() for b in drawn] == plain
