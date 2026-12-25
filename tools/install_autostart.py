"""Register Susato Desktop Companion to start at login on Linux and Windows.

macOS keeps tools.install_login_item (a LaunchAgent for the built .app).
This writer does not respawn the process: Quit stays quit until the next
login or the Cursor sessionStart hook.

Linux writes an XDG autostart entry. Windows writes a Startup-folder .cmd.
Both run the project venv with ``-m app.main``.

Usage: python -m tools.install_autostart
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LINUX_DESKTOP_NAME = "susato-desktop-companion.desktop"
WINDOWS_CMD_NAME = "Susato Desktop Companion.cmd"


def venv_python(project_root: Path, platform: str | None = None) -> Path:
    """Interpreter inside a venv. Windows uses Scripts; other systems use bin."""
    system = sys.platform if platform is None else platform
    if system == "win32":
        return project_root / ".venv" / "Scripts" / "python.exe"
    return project_root / ".venv" / "bin" / "python"


def linux_autostart_path() -> Path:
    return Path.home() / ".config" / "autostart" / LINUX_DESKTOP_NAME


def windows_startup_path() -> Path:
    return (
        Path.home()
        / "AppData"
        / "Roaming"
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / WINDOWS_CMD_NAME
    )


def desktop_quote(value: str) -> str:
    if any(char in value for char in ' "\\'):
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value


def linux_desktop_entry(python: Path, working_directory: Path) -> str:
    """One-shot XDG login entry. No Restart key, so a quit is not brought back."""
    return linux_entry(f"{desktop_quote(str(python))} -m app.main", working_directory)


def linux_entry(command: str, working_directory: Path) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Susato Desktop Companion\n"
        f"Exec={command}\n"
        # Unlike Exec, Path is taken literally: quotes would become part of the folder name.
        f"Path={str(working_directory).replace(chr(92), chr(92) * 2)}\n"
        "Terminal=false\n"
    )


def windows_startup_cmd(python: Path, working_directory: Path) -> str:
    """One-shot Startup command. No goto loop, so a quit is not brought back."""
    return (
        "@echo off\r\n"
        f'cd /d "{working_directory}"\r\n'
        # pythonw through start: no console window stays open behind her.
        f'start "" "{python.with_name("pythonw.exe")}" -m app.main\r\n'
    )


def write_linux_autostart(
    dest: Path,
    python: Path,
    working_directory: Path = PROJECT_ROOT,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(linux_desktop_entry(python, working_directory), encoding="utf-8")
    return dest


def write_windows_startup(
    dest: Path,
    python: Path,
    working_directory: Path = PROJECT_ROOT,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        windows_startup_cmd(python, working_directory),
        encoding="utf-8",
        newline="",
    )
    return dest


def install(
    dest: Path | None = None,
    python: Path | None = None,
    *,
    platform: str | None = None,
    working_directory: Path = PROJECT_ROOT,
) -> Path:
    system = sys.platform if platform is None else platform
    if system == "darwin":
        raise RuntimeError("On macOS use: python -m tools.install_login_item")
    interpreter = python if python is not None else venv_python(working_directory, system)
    if system == "win32":
        return write_windows_startup(
            dest or windows_startup_path(),
            interpreter,
            working_directory,
        )
    if system == "linux":
        return write_linux_autostart(
            dest or linux_autostart_path(),
            interpreter,
            working_directory,
        )
    raise RuntimeError(f"No login autostart for {system}")


def main() -> None:
    written = install()
    print(f"Susato Desktop Companion will start at login ({written})")


if __name__ == "__main__":
    main()
