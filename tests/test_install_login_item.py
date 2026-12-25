import plistlib
import sys
from pathlib import Path

import pytest

from tools.install_login_item import LABEL, install, launch_agent, write_launch_agent


def test_launch_agent_starts_at_login_without_keepalive(tmp_path: Path):
    executable = tmp_path / "Susato Desktop Companion.app" / "Contents" / "MacOS" / "Susato Desktop Companion"
    agent = launch_agent(executable, tmp_path)
    assert agent["Label"] == LABEL
    assert agent["ProgramArguments"] == [str(executable)]
    assert agent["WorkingDirectory"] == str(tmp_path)
    assert agent["RunAtLoad"] is True
    assert agent["LimitLoadToSessionType"] == "Aqua"
    assert "KeepAlive" not in agent


def test_write_launch_agent_round_trips_plist(tmp_path: Path):
    executable = tmp_path / "Susato Desktop Companion"
    plist_path = tmp_path / "agents" / "com.codingpet.desktop.plist"
    written = write_launch_agent(plist_path, executable, tmp_path / "project")
    with written.open("rb") as handle:
        loaded = plistlib.load(handle)
    assert loaded == launch_agent(executable, tmp_path / "project")


@pytest.mark.skipif(sys.platform != "darwin", reason="The Mac login item")
def test_install_refuses_missing_app(tmp_path: Path):
    missing = tmp_path / "missing-executable"
    with pytest.raises(FileNotFoundError):
        install(tmp_path / "com.codingpet.desktop.plist", missing, load=False)
