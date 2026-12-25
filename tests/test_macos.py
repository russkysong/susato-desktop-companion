import os
from pathlib import Path
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Native macOS QA")

NATIVE_PROBE = r'''
import ctypes
from app.main import _set_mac_accessory_policy
ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
objc.objc_getClass.argtypes = [ctypes.c_char_p]
objc.objc_getClass.restype = ctypes.c_void_p
objc.sel_registerName.argtypes = [ctypes.c_char_p]
objc.sel_registerName.restype = ctypes.c_void_p
send = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
app = send(objc.objc_getClass(b"NSApplication"), objc.sel_registerName(b"sharedApplication"))
_set_mac_accessory_policy()
policy = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
assert policy(app, objc.sel_registerName(b"activationPolicy")) == 1, "Companion appears in Dock"
'''


def test_dock_hidden_without_pyobjc():
    result = subprocess.run(
        [sys.executable, "-c", NATIVE_PROBE], capture_output=True, text=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, timeout=15,
    )
    assert result.returncode == 0, result.stderr


def test_overlay_stays_up_when_another_app_is_active():
    probe = r'''
import ctypes
from PySide6.QtWidgets import QApplication
from app.config.settings import Settings
from app.platform.frontmost import macos_runtime
from app.rendering.overlay import (
    FULL_SCREEN_AUXILIARY,
    JOIN_ALL_SPACES,
    MOVE_TO_ACTIVE_SPACE,
    OverlayWindow,
)

app = QApplication([])
overlay = OverlayWindow(Settings())
overlay.apply_visibility(True)
app.processEvents()
objc = macos_runtime()
send = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
window = send(ctypes.c_void_p(int(overlay.winId())), objc.sel_registerName(b"window"))
assert window, "Overlay has no NSWindow"
hides = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
assert hides(window, objc.sel_registerName(b"hidesOnDeactivate")) is False
behavior = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
bits = behavior(window, objc.sel_registerName(b"collectionBehavior"))
assert bits & JOIN_ALL_SPACES
assert bits & FULL_SCREEN_AUXILIARY
assert not bits & MOVE_TO_ACTIVE_SPACE
level = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
assert level(window, objc.sel_registerName(b"level")) >= 3
overlay.hide()
'''
    result = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        timeout=20,
        env={**os.environ, "QT_QPA_PLATFORM": "cocoa"},
    )
    assert result.returncode == 0, result.stderr


def test_native_focus_lookup_does_not_launch_applescript():
    probe = r'''
import subprocess
from app.platform.frontmost import frontmost_app_name
def unexpected_process(*args, **kwargs):
    raise AssertionError("Focus polling must not spawn AppleScript")
subprocess.run = unexpected_process
name = frontmost_app_name()
assert isinstance(name, str) and name, repr(name)
'''
    result = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr


def test_native_show_toggle_survives_own_menu_focus(tmp_path):
    bundle = tmp_path / "Susato Desktop Companion.app"
    built = subprocess.run(
        [sys.executable, "-m", "tools.build_macos_app", str(bundle)],
        capture_output=True, text=True, timeout=60,
    )
    assert built.returncode == 0, built.stderr
    probe = r'''
import ctypes
import tempfile
import traceback
from pathlib import Path
from PySide6.QtCore import QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from app.main import Companion, _set_mac_accessory_policy
from app.config.settings import Settings, load_settings
from app.platform.frontmost import frontmost_app_name, macos_runtime
from app.rendering.tray import MENU_SHOW, popup_tray_menu
import app.config.persist as persist

folder = tempfile.TemporaryDirectory()
persist.settings.SAVED_SETTINGS_PATH = Path(folder.name) / "settings.toml"
gui = QApplication([])
gui.setQuitOnLastWindowClosed(False)
_set_mac_accessory_policy()
companion = Companion(Settings(show_enabled=False, skin="susato-chibi",
    state_dir=Path(folder.name)))
assert not companion.overlay.isVisible()

def click_show(attempt=0):
    try:
        # The running companion shares this name, so also ask Qt whether it is us.
        ours = gui.applicationState() == Qt.ApplicationState.ApplicationActive
        if not (ours and frontmost_app_name() == "Susato Desktop Companion") and attempt < 30:
            take_focus()
            QTimer.singleShot(100, lambda: click_show(attempt + 1))
            return
        assert ours and frontmost_app_name() == "Susato Desktop Companion", "Menu did not take native focus"
        menu = companion.tray._desktop_companion_menu
        QTest.mouseClick(menu.button(MENU_SHOW), Qt.MouseButton.LeftButton)
        assert companion._show_enabled
        assert companion.overlay.isVisible(), "Show companion did not show while its menu owned focus"
        QTimer.singleShot(700, finish)
    except BaseException:
        traceback.print_exc()
        gui.exit(1)

def take_focus():
    objc = macos_runtime()
    send = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
    app = send(objc.objc_getClass(b"NSApplication"), objc.sel_registerName(b"sharedApplication"))
    activate = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool)(("objc_msgSend", objc))
    activate(app, objc.sel_registerName(b"activateIgnoringOtherApps:"), True)

def begin():
    popup_tray_menu(companion.tray)
    # Native focus changes are asynchronous; establish the regression's precondition.
    take_focus()
    QTimer.singleShot(200, click_show)

def finish():
    try:
        assert companion.overlay.isVisible(), "Focus polling hid the enabled companion"
        assert companion._frame_timer.isActive()
        assert load_settings(persist.settings.SAVED_SETTINGS_PATH).show_enabled
        companion.set_show_enabled(False)
        assert not companion.overlay.isVisible()
        assert not companion._frame_timer.isActive()
        companion.quit_app()
    except BaseException:
        traceback.print_exc()
        gui.exit(1)

QTimer.singleShot(0, begin)
raise SystemExit(gui.exec())
'''
    result = subprocess.run(
        [str(bundle / "Contents" / "MacOS" / "Susato Desktop Companion"), "-c", probe],
        capture_output=True, text=True, timeout=15,
        env={**os.environ, "QT_QPA_PLATFORM": "cocoa"},
    )
    assert result.returncode == 0, result.stderr


def test_second_instance_does_not_start_gui(tmp_path, monkeypatch):
    from PySide6.QtCore import QLockFile
    import app.main as companion_main

    monkeypatch.setattr(companion_main, "PID_PATH", tmp_path / "pet.pid")
    lock = QLockFile(str(companion_main.PID_PATH.with_suffix(".lock")))
    assert lock.tryLock(0)

    def unexpected_gui(*args):
        raise AssertionError("Duplicate instance created another GUI")

    monkeypatch.setattr(companion_main, "QApplication", unexpected_gui)
    try:
        companion_main.main()
        assert not (tmp_path / "pet.pid").exists()
    finally:
        lock.unlock()


def test_native_bundle_has_companion_name_and_uses_project_venv(tmp_path):
    bundle = tmp_path / "Susato Desktop Companion.app"
    built = subprocess.run(
        [sys.executable, "-m", "tools.build_macos_app", str(bundle)],
        capture_output=True, text=True, timeout=60,
    )
    assert built.returncode == 0, built.stderr
    probe = NATIVE_PROBE + r'''
import sys
import PySide6
from pathlib import Path
assert Path(sys.prefix).name == ".venv", sys.prefix
current = send(objc.objc_getClass(b"NSRunningApplication"), objc.sel_registerName(b"currentApplication"))
name = send(current, objc.sel_registerName(b"localizedName"))
utf8 = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
assert utf8(name, objc.sel_registerName(b"UTF8String")) == b"Susato Desktop Companion"

# Exercise the real Cocoa backend and menu callbacks, using only temporary files.
import tempfile
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
import app.main as companion_main
import app.config.persist as persist
from app.config.settings import Settings, load_settings
from app.rendering.tray import MENU_SHOW, popup_tray_menu
with tempfile.TemporaryDirectory() as folder:
    persist.settings.SAVED_SETTINGS_PATH = Path(folder) / "settings.toml"
    gui = QApplication([])
    gui.setQuitOnLastWindowClosed(False)
    _set_mac_accessory_policy()
    companion = companion_main.Companion(Settings(skin="susato-chibi", state_dir=Path(folder)))
    companion._frame_timer.stop()
    companion._focus_timer.stop()

    def controls():
        try:
            assert companion.tray is not None, "Missing menu-bar icon"
            assert companion.tray.contextMenu() is None
            assert policy(app, objc.sel_registerName(b"activationPolicy")) == 1
            assert companion.overlay.isVisible()
            companion.tick()
            assert not companion.overlay.grab().toImage().isNull()
            menu = companion.tray._desktop_companion_menu
            popup_tray_menu(companion.tray)
            gui.processEvents()
            assert menu.isVisible()
            menu.hide()
            show = menu.button(MENU_SHOW)
            show.click()
            companion.tick()
            gui.processEvents()
            assert not companion.overlay.isVisible()
            show.click()
            assert companion.overlay.isVisible()
            menu.button("Compact size").click()  # starts compact
            assert companion.settings.sprite_scale == 2
            companion.set_skin("susato-chibi")
            companion.tick()
            companion._on_position_changed(100, 100)
            assert companion.settings.pos_x == 100
            assert persist.settings.SAVED_SETTINGS_PATH.is_file()
            companion.set_show_enabled(False)
            assert not companion._frame_timer.isActive()
            restored = companion_main.Companion(load_settings(persist.settings.SAVED_SETTINGS_PATH))
            assert restored.settings.sprite_scale == 2
            assert not restored._show_enabled
            assert not restored.overlay.isVisible()
            assert not restored._frame_timer.isActive()
            restored._focus_timer.stop()
            if restored.tray is not None:
                restored.tray.hide()
            restored.overlay.close()

            ticks = []
            companion._frame_timer.timeout.connect(lambda: ticks.append(True))
            def wait_ms(ms):
                loop = QEventLoop()
                QTimer.singleShot(ms, loop.quit)
                loop.exec()
            wait_ms(300)
            assert not ticks, "Hidden companion still wakes its frame timer"
            companion.set_show_enabled(True)
            wait_ms(600)
            assert 3 <= len(ticks) <= 16, f"Idle ticks: {len(ticks)}"  # 42 ms breathing frames
            companion.set_show_enabled(False)
            companion.poll_focus()
            assert not companion.overlay.isVisible()
            companion.set_show_enabled(True)
            companion.poll_focus()
            assert companion.overlay.isVisible()
            companion.set_show_enabled(False)
            companion.quit_app()
        except BaseException:
            import traceback
            traceback.print_exc()
            gui.exit(1)

    QTimer.singleShot(0, controls)
    assert gui.exec() == 0
'''
    result = subprocess.run(
        [str(bundle / "Contents" / "MacOS" / "Susato Desktop Companion"), "-c", probe],
        capture_output=True, text=True, timeout=15,
        env={**os.environ, "QT_QPA_PLATFORM": "cocoa"},
    )
    assert result.returncode == 0, result.stderr
    assert "could not hide" not in result.stderr, result.stderr
