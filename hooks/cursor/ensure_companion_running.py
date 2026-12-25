#!/usr/bin/env python3
"""Cursor sessionStart: start the desktop companion if it is not already running.

Never blocks Cursor. Always exits 0 and prints a valid JSON object.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_EXECUTABLE = PROJECT_ROOT / "build" / "Susato Desktop Companion.app" / "Contents" / "MacOS" / "Susato Desktop Companion"
LOG_PATH = Path.home() / ".coding-pet" / "pet.log"
PID_PATH = Path.home() / ".coding-pet" / "pet.pid"


def _pid_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _already_running() -> bool:
    if sys.platform == "win32":
        # os.kill(pid, 0) sends Ctrl-C there. A second copy sees the app's lock and quits by itself.
        return False
    if PID_PATH.is_file():
        try:
            pid = int(PID_PATH.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pid = -1
        if pid > 0 and _pid_is_alive(pid):
            return True
    # Fallback: another copy started without a pid file.
    try:
        result = subprocess.run(
            ["pgrep", "-f", f"{PROJECT_ROOT}.*-m app.main"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return False
    return bool((result.stdout or "").strip())


def venv_python(project_root: Path, platform: str | None = None) -> Path:
    """Interpreter inside a venv. Windows uses Scripts; other systems use bin."""
    system = sys.platform if platform is None else platform
    if system == "win32":
        return project_root / ".venv" / "Scripts" / "python.exe"
    return project_root / ".venv" / "bin" / "python"


def _python() -> Path:
    candidate = venv_python(PROJECT_ROOT)
    if candidate.is_file():
        return candidate
    return Path(sys.executable)


def ensure_running() -> None:
    if _already_running():
        return
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    venv = PROJECT_ROOT / ".venv"
    python = _python()
    env = {
        **os.environ,
        "QT_MAC_WANTS_LAYER": "1",
        "VIRTUAL_ENV": str(venv),
        "PYTHONPATH": str(PROJECT_ROOT),
    }
    env.pop("PYTHONHOME", None)
    command = (
        [str(APP_EXECUTABLE)]
        if sys.platform == "darwin" and APP_EXECUTABLE.is_file()
        else [str(python), "-m", "app.main"]
    )
    with LOG_PATH.open("a", encoding="utf-8") as log:
        subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=log,
            stderr=log,
            start_new_session=True,
            env=env,
        )
    # The app owns its PID file and lock; the hook must not overwrite them.


def main() -> None:
    try:
        ensure_running()
    except OSError:
        pass
    print(json.dumps({}))


if __name__ == "__main__":
    main()
