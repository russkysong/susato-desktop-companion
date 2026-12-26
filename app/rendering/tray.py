from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
import sys

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QCursor, QIcon
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QLabel, QMenu, QSystemTrayIcon, QVBoxLayout, QWidget,
)

from app.config.settings import MAX_SPRITE_SCALE, MIN_SPRITE_SCALE
from app.rendering.icons import load_app_icon
from app.rendering.menu_panel import MOTIONS, TEA_CHOICES, MenuPanel

logger = logging.getLogger("desktop_companion")

MENU_SHOW = "Show companion"
MENU_HIDE_HOUR = "Hide 1 hour"
MENU_COMPACT = "Half size"
MENU_LOGIN = "Start at login"
MENU_TEA = "Tea break"
MENU_MOTIONS = "Motions"
MENU_ABOUT = "About"
MENU_QUIT = "Quit"


def draws_own_menu() -> bool:
    """Linux keeps the system menu: many of its trays report no clicks to open ours from."""
    return sys.platform in ("darwin", "win32")


def show_about() -> None:
    dialog = QDialog()
    dialog.setWindowTitle(MENU_ABOUT)
    icon = load_app_icon()
    dialog.setWindowIcon(icon)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(28, 24, 28, 20)
    layout.setSpacing(14)
    portrait = QLabel()
    portrait.setObjectName("aboutIcon")
    portrait.setFixedSize(160, 160)
    portrait.setScaledContents(True)
    portrait.setPixmap(icon.pixmap(QSize(160, 160), dialog.devicePixelRatioF()))
    layout.addWidget(portrait, alignment=Qt.AlignmentFlag.AlignHCenter)
    title = QLabel("Susato")
    font = title.font()
    font.setBold(True)
    font.setPointSizeF(font.pointSizeF() + 3)
    title.setFont(font)
    title.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(title)
    description = QLabel(
        "Your quiet desktop companion\n\n"
        "Susato Mikotoba\n"
        "The Great Ace Attorney Chronicles · CAPCOM"
    )
    description.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(description)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.setFixedSize(layout.sizeHint())
    dialog.exec()


@dataclass(frozen=True)
class TrayCallbacks:
    set_show: Callable[[bool], None]
    play_motion: Callable[[str], None]
    set_scale: Callable[[int], None]
    quit_app: Callable[[], None]
    show_enabled: Callable[[], bool]
    current_scale: Callable[[], int]
    can_hide: Callable[[], bool]
    hide_for_hour: Callable[[], None]
    hidden_until: Callable[[], str]
    set_tea_break: Callable[[int], None]
    tea_break: Callable[[], int]
    tea_note: Callable[[], str]
    set_login: Callable[[bool], None]
    login_enabled: Callable[[], bool]
    login_available: Callable[[], bool]


def build_tray_menu(callbacks: TrayCallbacks, parent: QWidget | None = None) -> QMenu:
    menu = QMenu(parent)
    title = menu.addAction(load_app_icon(), "Susato")
    title.setIconVisibleInMenu(True)
    title.setEnabled(False)
    font = title.font()
    font.setBold(True)
    title.setFont(font)
    menu.addSeparator()

    show = menu.addAction(MENU_SHOW)
    show.setCheckable(True)
    # Read checked state so repeated signal emissions cannot toggle twice.
    show.triggered.connect(lambda checked=False: callbacks.set_show(show.isChecked()))

    hide_hour = menu.addAction(MENU_HIDE_HOUR)
    hide_hour.triggered.connect(lambda checked=False: callbacks.hide_for_hour())

    menu.addSeparator()
    motions = menu.addMenu(MENU_MOTIONS)
    for motion in MOTIONS:
        motions.addAction(motion.label).triggered.connect(
            lambda checked=False, play=motion.play: callbacks.play_motion(play)
        )
    tea = menu.addMenu(MENU_TEA)
    tea_choices = {}
    for minutes, label in TEA_CHOICES:
        choice = tea_choices[minutes] = tea.addAction(label)
        choice.setCheckable(True)
        choice.triggered.connect(lambda checked=False, m=minutes: callbacks.set_tea_break(m))
    menu.addSeparator()
    compact = menu.addAction(MENU_COMPACT)
    compact.setCheckable(True)
    compact.triggered.connect(
        lambda checked=False: callbacks.set_scale(MIN_SPRITE_SCALE if compact.isChecked() else MAX_SPRITE_SCALE)
    )
    login = menu.addAction(MENU_LOGIN)
    login.setCheckable(True)
    login.triggered.connect(lambda checked=False: callbacks.set_login(login.isChecked()))
    menu.addSeparator()
    menu.addAction(MENU_ABOUT).triggered.connect(lambda checked=False: show_about())
    menu.addAction(MENU_QUIT).triggered.connect(lambda checked=False: callbacks.quit_app())

    def refresh() -> None:
        shown = callbacks.show_enabled()
        show.setChecked(shown)
        show.setEnabled(callbacks.can_hide())
        until = callbacks.hidden_until()
        hide_hour.setText(f"Hidden until {until}" if until else MENU_HIDE_HOUR)
        hide_hour.setEnabled(shown)
        login.setChecked(callbacks.login_enabled())
        login.setEnabled(callbacks.login_available())
        tea.setTitle(f"{MENU_TEA} ({callbacks.tea_note()})" if callbacks.tea_break() else MENU_TEA)
        for minutes, choice in tea_choices.items():
            choice.setChecked(minutes == callbacks.tea_break())
        motions.setEnabled(shown)
        compact.setChecked(callbacks.current_scale() == MIN_SPRITE_SCALE)

    menu.aboutToShow.connect(refresh)
    refresh()
    return menu


def install_tray(
    parent: QWidget,
    callbacks: TrayCallbacks,
    icon: QIcon,
    tooltip: str,
) -> QSystemTrayIcon | None:
    if not QSystemTrayIcon.isSystemTrayAvailable():
        logger.warning("No system tray; quit from the terminal with Ctrl+C")
        return None
    tray = QSystemTrayIcon(icon, parent)
    tray.setToolTip(tooltip)
    assign_tray_menu(tray, callbacks, parent)
    if draws_own_menu():
        # Qt's cocoa plugin reads -[NSEvent clickCount] while AppKit tracks the
        # native status-item menu. On macOS 14+ that event can be MouseEntered,
        # which raises NSInternalInconsistencyException and kills the process.
        tray.activated.connect(lambda reason: popup_tray_menu(tray, reason))
    tray.setVisible(True)
    return tray


def assign_tray_menu(
    tray: QSystemTrayIcon,
    callbacks: TrayCallbacks,
    parent: QWidget | None,
) -> QMenu | MenuPanel:
    """Attach or update the menu. macOS must not use setContextMenu()."""
    if draws_own_menu():
        panel = getattr(tray, "_desktop_companion_menu", None)
        if panel is None:
            panel = tray._desktop_companion_menu = MenuPanel(callbacks, show_about)
        panel.callbacks = callbacks
        panel.refresh()
        return panel
    menu = build_tray_menu(callbacks, parent)
    tray._desktop_companion_menu = menu
    tray.setContextMenu(menu)
    return menu


def open_menu_beside(tray: QSystemTrayIcon | None, callbacks: TrayCallbacks, widget: QWidget) -> QMenu | MenuPanel:
    """The same menu as the icon's, opened next to her. Works without a tray."""
    menu = getattr(tray, "_desktop_companion_menu", None)
    if menu is None:
        menu = MenuPanel(callbacks, show_about) if draws_own_menu() else build_tray_menu(callbacks, widget)
    if isinstance(menu, MenuPanel):
        menu.popup_beside(widget.frameGeometry())
    else:
        menu.popup(QCursor.pos())
    return menu


def popup_tray_menu(
    tray: QSystemTrayIcon,
    reason: QSystemTrayIcon.ActivationReason | None = None,
) -> None:
    if reason is not None and reason not in (
        QSystemTrayIcon.ActivationReason.Trigger,
        QSystemTrayIcon.ActivationReason.Context,
        QSystemTrayIcon.ActivationReason.Unknown,
        QSystemTrayIcon.ActivationReason.DoubleClick,
    ):
        return
    if sys.platform == "win32" and reason == QSystemTrayIcon.ActivationReason.DoubleClick:
        return  # the first click already opened it
    menu = getattr(tray, "_desktop_companion_menu", None) or tray.contextMenu()
    if menu is None:
        return
    menu.popup(QCursor.pos())
