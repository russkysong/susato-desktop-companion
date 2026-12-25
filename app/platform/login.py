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


def packaged_app() -> Path | None:
    """The ready-made app she runs from, or None when she runs from the project."""
    return Path(sys.executable) if getattr(sys, "frozen", False) else None


def login_available() -> bool:
    app = packaged_app()
    if app is not None:
        # macOS runs a downloaded app from a throwaway copy until it is moved to Applications.
        return login_file() is not None and "AppTranslocation" not in app.parts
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
    app = packaged_app()
    if not enabled:
        path.unlink(missing_ok=True)
    elif app is not None:
        _start_packaged_app_at_login(path, app)
    elif sys.platform == "darwin":
        # Loading the agent now would start a second copy straight away.
        install_login_item.install(path, load=False)
    else:
        install_autostart.install(path)


def _start_packaged_app_at_login(path: Path, app: Path) -> None:
    if sys.platform == "darwin":
        install_login_item.write_launch_agent(path, app, app.parent)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        path.write_text(f'@echo off\r\nstart "" "{app}"\r\n', encoding="utf-8", newline="")
    else:
        path.write_text(install_autostart.linux_entry(install_autostart.desktop_quote(str(app)), app.parent), encoding="utf-8")
