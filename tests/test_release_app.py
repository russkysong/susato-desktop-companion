"""The ready-made app: start at login, what goes in it, and the Mac uninstaller."""

import plistlib
import subprocess
import sys

import pytest

from app.platform import login
from tools import build_release_app as release


@pytest.fixture
def packaged(tmp_path, monkeypatch):
    app = tmp_path / "Applications" / "Susato Desktop Companion"
    monkeypatch.setattr(login.sys, "frozen", True, raising=False)
    monkeypatch.setattr(login.sys, "executable", str(app))
    return app


@pytest.mark.parametrize("platform", ["win32", "linux", "darwin"])
def test_start_at_login_opens_the_ready_made_app(tmp_path, monkeypatch, packaged, platform):
    if platform == "linux" and sys.platform == "win32":
        pytest.skip("Linux paths")
    entry = tmp_path / "startup" / "entry"
    monkeypatch.setattr(login.sys, "platform", platform)
    monkeypatch.setattr(login, "login_file", lambda: entry)
    assert login.login_available()
    login.set_login(True)
    assert str(packaged).encode() in entry.read_bytes() and b"app.main" not in entry.read_bytes()
    if platform == "darwin":
        assert plistlib.loads(entry.read_bytes())["ProgramArguments"] == [str(packaged)]
    login.set_login(False)
    assert not login.login_enabled()


def test_start_at_login_waits_until_the_app_is_in_applications(monkeypatch, packaged):
    monkeypatch.setattr(login.sys, "platform", "darwin")
    monkeypatch.setattr(login.sys, "executable", "/private/var/folders/x/AppTranslocation/1/d/Susato.app/Contents/MacOS/Susato")
    assert not login.login_available()


def test_everything_packed_into_the_app_exists():
    assert all((release.PROJECT_ROOT / name).exists() for name in release.DATA)


@pytest.fixture
def mac_home(tmp_path):
    if sys.platform != "darwin":
        pytest.skip("The Mac uninstaller")
    app = tmp_path / "Applications" / f"{release.APP_NAME}.app"
    (app / "Contents").mkdir(parents=True)
    (tmp_path / ".coding-pet").mkdir()
    (tmp_path / "Library" / "LaunchAgents").mkdir(parents=True)
    return tmp_path


def uninstall(home):
    script = release.RELEASE / "uninstall_mac.sh"
    return subprocess.run(
        ["/bin/sh", str(script)], capture_output=True, text=True, check=True,
        env={"HOME": str(home), "PATH": "/usr/bin:/bin", "SUSATO_APPLICATIONS": str(home / "None")},
    ).stdout.strip()


def test_mac_uninstaller_removes_app_login_start_and_settings(mac_home):
    app = mac_home / "Applications" / f"{release.APP_NAME}.app"
    agent = mac_home / "Library" / "LaunchAgents" / "com.codingpet.desktop.plist"
    agent.write_text(f"<string>{app}/Contents/MacOS/x</string>")
    assert uninstall(mac_home) == "removed"
    assert not app.exists() and not agent.exists() and not (mac_home / ".coding-pet").exists()
    assert uninstall(mac_home) == "not found"


def test_mac_uninstaller_leaves_a_project_copy_alone(mac_home):
    agent = mac_home / "Library" / "LaunchAgents" / "com.codingpet.desktop.plist"
    agent.write_text("<string>/somewhere/build/Susato Desktop Companion.app/Contents/MacOS/x</string>")
    assert uninstall(mac_home) == "removed"
    assert agent.exists() and (mac_home / ".coding-pet").exists()
