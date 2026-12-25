"""The menu's Start at login switch. Takes effect from the next login."""

from __future__ import annotations

from pathlib import Path
import sys

from tools import install_autostart, install_login_item


def login_file() -> Path | None:
    if sys.platform == "darwin":
        return install_login_item.DEFAULT_PLIST
    if sys.platform == "win32":
        return install_autostart.windows_startup_path()
    if sys.platform == "linux":
        return install_autostart.linux_autostart_path()
    return None


def login_available() -> bool:
    if sys.platform == "darwin":
        return install_login_item.APP_EXECUTABLE.is_file()
    return login_file() is not None


def login_enabled() -> bool:
    path = login_file()
    return path is not None and path.is_file()


def set_login(enabled: bool) -> None:
    path = login_file()
    if path is None:
        return
    if not enabled:
        path.unlink(missing_ok=True)
    elif sys.platform == "darwin":
        # Loading the agent now would start a second copy straight away.
        install_login_item.install(path, load=False)
    else:
        install_autostart.install(path)
