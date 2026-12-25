import sys
from pathlib import Path

import pytest

from tools.install_autostart import (
    install,
    linux_desktop_entry,
    venv_python,
    windows_startup_cmd,
    write_linux_autostart,
    write_windows_startup,
)


def test_venv_python_uses_scripts_on_windows_and_bin_elsewhere():
    root = Path("/proj")
    assert venv_python(root, "win32") == root / ".venv" / "Scripts" / "python.exe"
    assert venv_python(root, "linux") == root / ".venv" / "bin" / "python"
    assert venv_python(root, "darwin") == root / ".venv" / "bin" / "python"


@pytest.mark.skipif(sys.platform == "win32", reason="Linux paths")
def test_linux_autostart_runs_the_module_once(tmp_path: Path):
    project = tmp_path / "06 interest" / "susato-desktop-companion"
    python = project / ".venv" / "bin" / "python"
    written = write_linux_autostart(tmp_path / "susato-desktop-companion.desktop", python, project)
    text = written.read_text(encoding="utf-8")
    assert text == linux_desktop_entry(python, project)
    assert "-m app.main" in text
    assert f'"{python}"' in text
    assert f"Path={project}\n" in text
    assert "Restart=" not in text


def test_windows_startup_cmd_runs_the_module_once(tmp_path: Path):
    python = tmp_path / ".venv" / "Scripts" / "python.exe"
    project = tmp_path / "susato-desktop-companion"
    written = write_windows_startup(tmp_path / "Susato Desktop Companion.cmd", python, project)
    text = written.read_text(encoding="utf-8", newline="")
    assert text == windows_startup_cmd(python, project)
    assert "-m app.main" in text
    assert f'start "" "{python.with_name("pythonw.exe")}"' in text
    assert "goto" not in text.lower()


def test_install_dispatches_by_platform(tmp_path: Path):
    project = tmp_path / "project"
    python = project / ".venv" / "bin" / "python"
    dest = tmp_path / "susato-desktop-companion.desktop"
    written = install(dest, python, platform="linux", working_directory=project)
    assert written == dest
    assert "-m app.main" in dest.read_text(encoding="utf-8")

    windows_python = project / ".venv" / "Scripts" / "python.exe"
    cmd = tmp_path / "Susato Desktop Companion.cmd"
    written = install(cmd, windows_python, platform="win32", working_directory=project)
    assert "-m app.main" in cmd.read_text(encoding="utf-8")
    assert written == cmd

    with pytest.raises(RuntimeError, match="install_login_item"):
        install(tmp_path / "ignored", python, platform="darwin", working_directory=project)
