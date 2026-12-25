"""Register Susato Desktop Companion to start at login on macOS.

Writes ~/Library/LaunchAgents/com.codingpet.desktop.plist for the built app and
loads it into the current Aqua session. KeepAlive is omitted, so Quit stays quit
until the next login or the Cursor sessionStart hook.

The program is the executable inside ``build/Susato Desktop Companion.app``. launchd
cannot run the bundle directory itself.

Usage: .venv/bin/python -m tools.install_login_item
"""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LABEL = "com.codingpet.desktop"
APP_BUNDLE = PROJECT_ROOT / "build" / "Susato Desktop Companion.app"
APP_EXECUTABLE = APP_BUNDLE / "Contents" / "MacOS" / "Susato Desktop Companion"
DEFAULT_PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def launch_agent(executable: Path, working_directory: Path) -> dict:
    """launchd job for the companion. No KeepAlive, so a quit is not restarted."""
    return {
        "Label": LABEL,
        "ProgramArguments": [str(executable)],
        "WorkingDirectory": str(working_directory),
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }


def write_launch_agent(plist_path: Path, executable: Path, working_directory: Path) -> Path:
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    with plist_path.open("wb") as handle:
        plistlib.dump(launch_agent(executable, working_directory), handle)
    return plist_path


def load_launch_agent(plist_path: Path) -> None:
    domain = f"gui/{os.getuid()}"
    subprocess.run(
        ["launchctl", "bootout", domain, str(plist_path)],
        check=False,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["launchctl", "bootstrap", domain, str(plist_path)],
        check=True,
        capture_output=True,
        text=True,
    )


def install(
    plist_path: Path = DEFAULT_PLIST,
    executable: Path = APP_EXECUTABLE,
    *,
    load: bool = True,
) -> Path:
    if sys.platform != "darwin":
        raise RuntimeError("Login start is for macOS")
    if not executable.is_file():
        raise FileNotFoundError(
            "Build the app first with: .venv/bin/python -m tools.build_macos_app"
        )
    written = write_launch_agent(plist_path, executable, PROJECT_ROOT)
    if load:
        load_launch_agent(written)
    return written


def main() -> None:
    written = install()
    print(f"Susato Desktop Companion will start at login ({written})")


if __name__ == "__main__":
    main()
