import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QSystemTrayIcon

from app.config.settings import Settings
from app.main import Companion
from app.rendering.menu_panel import MenuPanel
from app.rendering.tray import (
    MENU_ABOUT,
    MENU_COMPACT,
    MENU_QUIT,
    MENU_SHOW,
    MOTIONS,
    TrayCallbacks,
    assign_tray_menu,
    build_tray_menu,
    popup_tray_menu,
)


def _callbacks(**overrides) -> TrayCallbacks:
    base = dict(
        set_show=lambda checked: None,
        play_motion=lambda motion: None,
        set_scale=lambda scale: None,
        quit_app=lambda: None,
        show_enabled=lambda: False,
        current_scale=lambda: 1,
        can_hide=lambda: True,
        hide_for_hour=lambda: None,
        hidden_until=lambda: "",
        set_tea_break=lambda minutes: None,
        tea_break=lambda: 0,
        tea_note=lambda: "Off",
        set_login=lambda enabled: None,
        login_enabled=lambda: False,
        login_available=lambda: True,
    )
    base.update(overrides)
    return TrayCallbacks(**base)


def test_menu_holds_only_the_everyday_items():
    app = QApplication.instance() or QApplication([])
    menu = build_tray_menu(_callbacks())
    labels = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert labels == [
        "Susato", MENU_SHOW, "Hide 1 hour", "Motions", "Tea break",
        MENU_COMPACT, "Start at login", "About", "Quit",
    ]
    assert not menu.actions()[0].isEnabled()
    _ = app


def test_motions_menu_offers_every_motion_and_needs_her_shown(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    picked = []
    shown = [True]
    menu = build_tray_menu(_callbacks(play_motion=picked.append, show_enabled=lambda: shown[0]))
    motions = next(a.menu() for a in menu.actions() if a.text() == "Motions")
    for action in motions.actions():
        action.trigger()
    assert picked == [motion.play for motion in MOTIONS]
    companion = Companion(Settings(state_dir=tmp_path))
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    assert set(picked) == {"walk", "happy", *companion.catalog.moments_for("idle")}
    companion.overlay.close()
    shown[0] = False
    menu.aboutToShow.emit()
    assert not motions.isEnabled()
    _ = app


def test_quit_menu_action_calls_callback():
    app = QApplication.instance() or QApplication([])
    called: list[str] = []
    menu = build_tray_menu(_callbacks(quit_app=lambda: called.append("quit"), current_scale=lambda: 2))
    quit_action = next(action for action in menu.actions() if action.text() == MENU_QUIT)
    quit_action.trigger()
    assert called == ["quit"]
    _ = app


def test_about_menu_opens_dialog_with_app_icon_and_character_credits(monkeypatch):
    app = QApplication.instance() or QApplication([])
    dialogs = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: dialogs.append(dialog))
    menu = build_tray_menu(_callbacks())
    next(a for a in menu.actions() if a.text() == MENU_ABOUT).trigger()
    assert len(dialogs) == 1
    dialog = dialogs[0]
    text = "\n".join(label.text() for label in dialog.findChildren(QLabel))
    assert "Susato Mikotoba" in text
    assert "The Great Ace Attorney Chronicles · CAPCOM" in text
    portrait = dialog.findChild(QLabel, "aboutIcon")
    assert not portrait.pixmap().isNull()
    assert portrait.width() == portrait.height() == 160
    assert dialog.findChild(QDialogButtonBox).standardButtons() == QDialogButtonBox.StandardButton.Close
    _ = app


def test_show_companion_menu_action_sets_show_from_checked_state():
    app = QApplication.instance() or QApplication([])
    chosen: list[bool] = []
    menu = build_tray_menu(_callbacks(set_show=lambda checked: chosen.append(checked), show_enabled=lambda: True))
    show_action = next(action for action in menu.actions() if action.text() == MENU_SHOW)
    assert show_action.isCheckable()
    assert show_action.isChecked()
    show_action.trigger()
    assert chosen == [False]
    show_action.trigger()
    assert chosen == [False, True]
    _ = app


def test_duplicate_triggered_signal_does_not_recheck_show_companion():
    app = QApplication.instance() or QApplication([])
    chosen: list[bool] = []
    menu = build_tray_menu(_callbacks(set_show=lambda checked: chosen.append(checked), show_enabled=lambda: True))
    show_action = next(action for action in menu.actions() if action.text() == MENU_SHOW)
    show_action.trigger()
    assert chosen == [False]
    assert show_action.isChecked() is False
    show_action.triggered.emit()
    show_action.triggered.emit()
    assert chosen == [False, False, False]
    _ = app


def test_menu_refreshes_controls_when_reopened():
    app = QApplication.instance() or QApplication([])
    state = {"show": True, "scale": 2}
    chosen = []
    menu = build_tray_menu(_callbacks(show_enabled=lambda: state["show"],
        current_scale=lambda: state["scale"], set_scale=chosen.append))
    compact = next(a for a in menu.actions() if a.text() == MENU_COMPACT)
    assert not compact.isChecked()
    state.update(scale=1, show=False)
    menu.aboutToShow.emit()
    assert compact.isChecked()
    assert not next(a for a in menu.actions() if a.text() == MENU_SHOW).isChecked()
    compact.trigger()
    compact.trigger()
    assert chosen == [2, 1]
    _ = app


def test_debug_and_scale_update_runtime_settings(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = Companion(Settings(state_dir=tmp_path))
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    assert companion.settings.debug is False
    companion.apply_settings(debug=True)
    assert companion.settings.debug is True
    assert companion.overlay.settings.debug is True
    companion.set_scale(2)
    assert companion.settings.sprite_scale == 2
    assert companion.overlay.settings.sprite_scale == 2
    companion.set_scale(99)
    assert companion.settings.sprite_scale == 2
    if companion.tray is not None:
        assert not companion.tray.icon().isNull()
        companion.tray.hide()
    companion.overlay.close()
    _ = app


def test_show_companion_off_hides_everywhere(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = Companion(Settings(state_dir=tmp_path))
    companion._frame_timer.stop()
    companion._focus_timer.stop()

    companion._show_enabled = False
    companion.poll_focus()
    assert not companion.overlay.isVisible()
    companion.poll_focus()
    assert not companion.overlay.isVisible()

    companion._show_enabled = True
    companion.poll_focus()
    assert companion.overlay.isVisible()
    companion.poll_focus()
    assert companion.overlay.isVisible()

    companion.set_show_enabled(False)
    assert companion._show_enabled is False
    assert not companion.overlay.isVisible()

    companion.set_show_enabled(False)
    companion.set_show_enabled(False)
    companion.poll_focus()
    assert companion._show_enabled is False
    assert not companion.overlay.isVisible()
    companion.tick()
    assert not companion.overlay.isVisible()
    if companion.tray is not None:
        companion.tray.hide()
    companion.overlay.close()
    _ = app


def test_free_position(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion = Companion(Settings(state_dir=tmp_path, pos_x=120, pos_y=80))
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    # Saved top-left is converted to feet anchor.
    assert companion._anchor is not None
    companion.tick()
    assert companion.overlay.pos().x() >= 0
    assert companion.overlay._move_mode is True
    companion._on_position_changed(200, 150)
    assert companion._anchor is not None
    assert companion.settings.pos_x == 200
    assert companion.settings.pos_y == 150
    if companion.tray is not None:
        companion.tray.hide()
    companion.overlay.close()
    _ = app


def _icon() -> QIcon:
    pix = QPixmap(16, 16)
    pix.fill()
    return QIcon(pix)


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_mac_and_windows_open_the_drawn_menu(monkeypatch, platform):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr("app.rendering.tray.sys.platform", platform)
    tray = QSystemTrayIcon(_icon())
    menu = assign_tray_menu(tray, _callbacks(show_enabled=lambda: True), None)
    assert isinstance(menu, MenuPanel)
    assert tray.contextMenu() is None
    assert tray._desktop_companion_menu is menu
    tray.hide()
    _ = app


def test_popup_tray_menu_opens_on_click_not_middle(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr("app.rendering.tray.sys.platform", "darwin")
    tray = QSystemTrayIcon(_icon())
    menu = assign_tray_menu(tray, _callbacks(), None)
    shown: list = []
    menu.popup = lambda pos: shown.append(pos)
    popup_tray_menu(tray, QSystemTrayIcon.ActivationReason.MiddleClick)
    assert shown == []
    popup_tray_menu(tray, QSystemTrayIcon.ActivationReason.Trigger)
    assert len(shown) == 1
    tray.hide()
    _ = app


def test_windows_double_click_leaves_the_menu_open(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr("app.rendering.tray.sys.platform", "win32")
    tray = QSystemTrayIcon(_icon())
    menu = assign_tray_menu(tray, _callbacks(), None)
    popup_tray_menu(tray, QSystemTrayIcon.ActivationReason.Trigger)
    popup_tray_menu(tray, QSystemTrayIcon.ActivationReason.DoubleClick)
    assert menu.isVisible()
    menu.hide()
    tray.hide()
    _ = app


def test_companion_labels_are_used_everywhere_in_local_menu():
    from app.main import APP_NAME
    assert APP_NAME == "Susato Desktop Companion"
    assert MENU_SHOW == "Show companion"
