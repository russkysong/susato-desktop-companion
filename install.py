#!/usr/bin/env python3
"""Set up Susato on macOS, Windows or Linux, then start her.

    python3 install.py           macOS and Linux
    py install.py                Windows

Everything goes into this folder. Safe to run again, for example after moving it.

    --login      also start her at login (the menu has the same switch)
    --cursor     also start her when Cursor starts a session
    --codex      also add her to Codex's own companions
    --no-start   set up only
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
OLDEST_PYTHON = (3, 12)
MAC_APP = ROOT / "build" / "Susato Desktop Companion.app"


def venv_python(root: Path = ROOT, platform: str = sys.platform, *, windowed: bool = False) -> Path:
    if platform == "win32":
        return root / ".venv" / "Scripts" / ("pythonw.exe" if windowed else "python.exe")
    return root / ".venv" / "bin" / "python"


def run(*command: object) -> None:
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def make_environment() -> None:
    print("Setting up Python (the first time takes a minute) ...", flush=True)
    try:
        # --clear: an environment copied or moved from elsewhere does not work.
        run(sys.executable, "-m", "venv", "--clear", ROOT / ".venv")
    except subprocess.CalledProcessError:
        raise SystemExit("Python could not make an environment. On Debian or Ubuntu: sudo apt install python3-venv")
    run(venv_python(), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt")


def environment_works() -> bool:
    python = venv_python()
    if not python.is_file():
        return False
    # The prefix check catches a folder that was moved after setup.
    check = "import sys, PySide6.QtWidgets; print(sys.prefix)"
    result = subprocess.run([str(python), "-c", check], capture_output=True, text=True, cwd=ROOT)
    return result.returncode == 0 and Path(result.stdout.strip()).resolve() == (ROOT / ".venv").resolve()


def build_mac_app() -> bool:
    if subprocess.run(["xcode-select", "-p"], capture_output=True).returncode != 0:
        print("Skipping the Mac app: it needs Apple's Command Line Tools (xcode-select --install).")
        print("Susato still runs, but Start at login stays off until you install them and run this again.")
        return False
    print("Building the Mac app ...", flush=True)
    run(venv_python(), "-m", "tools.build_macos_app")
    return True


def codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def add_to_codex() -> None:
    if not codex_home().is_dir():
        print("Skipping Codex: it is not set up on this computer. Open Codex once, then run this again.")
        return
    run(venv_python(), "-m", "tools.export_codex_companion", codex_home() / "pets" / "susato")
    print("Susato is in Codex. Choose her with /pets; restart Codex if she is not listed.")


def start_command(has_mac_app: bool, platform: str = sys.platform) -> list[str]:
    if platform == "darwin" and has_mac_app:
        return ["open", str(MAC_APP)]
    return [str(venv_python(platform=platform, windowed=True)), "-m", "app.main"]


def start(has_mac_app: bool) -> None:
    options = {"creationflags": subprocess.DETACHED_PROCESS} if sys.platform == "win32" else {"start_new_session": True}
    subprocess.Popen(
        start_command(has_mac_app), cwd=ROOT,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up Susato, then start her.")
    parser.add_argument("--login", action="store_true", help="start her at login")
    parser.add_argument("--cursor", action="store_true", help="start her when Cursor starts a session")
    parser.add_argument("--codex", action="store_true", help="add her to Codex's own companions")
    parser.add_argument("--no-start", action="store_true", help="set up only")
    options = parser.parse_args()
    if sys.version_info < OLDEST_PYTHON:
        raise SystemExit("Susato needs Python {}.{} or newer: https://www.python.org/downloads/".format(*OLDEST_PYTHON))

    if not environment_works():
        make_environment()
    has_mac_app = sys.platform == "darwin" and build_mac_app()
    if options.login:
        run(venv_python(), "-c", "from app.platform.login import login_available, set_login\n"
                                 "if login_available(): set_login(True)")
    if options.cursor:
        run(venv_python(), "-m", "tools.install_cursor_hook")
    if options.codex:
        add_to_codex()
    if not options.no_start:
        start(has_mac_app)
        print("Susato is on her way. Click her to say hello; right-click her for the menu.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Setup stopped: {' '.join(error.cmd)} failed. The message above says why.")
