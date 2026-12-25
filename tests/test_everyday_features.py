"""Click greeting, right-click menu, hide for an hour, tea break, start at login, install.py."""

from __future__ import annotations

from pathlib import Path
import tomllib

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import app.main as main_module
from app.config import persist
from app.config.settings import Settings, load_settings
from app.main import FOCUS_TEA, HIDE_HOUR_S, TEA_BREAK_S, TIME_UP, WAITING_POSES, WORK_MOMENTS, Companion
from app.platform import login
from app.rendering.menu_panel import MenuPanel
import install


@pytest.fixture
def companion(tmp_path):
    gui = QApplication.instance() or QApplication([])
    instance = Companion(Settings(state_dir=tmp_path, pos_x=300, pos_y=200))
    instance._frame_timer.stop()
    instance._focus_timer.stop()
    yield instance
    if instance.tray is not None:
        instance.tray.hide()
    instance.overlay.close()
    _ = gui


def _run(companion, seconds: float, step: float = 0.1) -> list[str]:
    """Advance her by hand; returns the poses seen."""
    seen = []
    for _ in range(round(seconds / step)):
        companion._tick_tea(step)
        companion._tick_idle(step)
        companion.player.update(step)
        clip = companion.player.current_clip
        name = clip.variant if clip.name == "idle" else clip.name
        if not seen or seen[-1] != name:
            seen.append(name)
    return seen


def _on_her(companion) -> QPoint:
    return companion.overlay.mask().boundingRect().center()


def test_a_click_greets_and_a_drag_does_not(companion):
    greeted, moved = [], []
    companion.overlay.clicked.connect(lambda: greeted.append(True))
    companion.overlay.position_changed.connect(lambda x, y: moved.append((x, y)))
    spot = _on_her(companion)
    QTest.mouseClick(companion.overlay, Qt.MouseButton.LeftButton, pos=spot)
    assert greeted == [True] and moved == []
    before = companion.overlay.pos()
    QTest.mousePress(companion.overlay, Qt.MouseButton.LeftButton, pos=spot)
    assert not companion.overlay.is_dragging()
    QTest.mouseMove(companion.overlay, spot + QPoint(60, 0))
    assert companion.overlay.is_dragging()
    QTest.mouseRelease(companion.overlay, Qt.MouseButton.LeftButton, pos=spot)
    assert greeted == [True] and len(moved) == 1
    assert companion.overlay.x() > before.x()


def test_a_click_makes_her_smile_and_the_smile_ends(companion):
    companion.greet()
    companion.greet()  # an impatient second click is ignored
    seen = _run(companion, 8)
    assert "happy" in seen
    assert companion._smile_left == 0 and companion._requested is None


def test_right_click_opens_the_menu_beside_her_and_on_screen(companion):
    asked = []
    companion.overlay.menu_requested.connect(lambda: asked.append(True))
    spot = _on_her(companion)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, spot, companion.overlay.mapToGlobal(spot))
    QApplication.sendEvent(companion.overlay, event)
    assert asked == [True] and companion._menu.isVisible()
    companion._menu.hide()

    panel = MenuPanel(companion._tray_callbacks(), lambda: None)
    screen = QApplication.primaryScreen().availableGeometry()
    her = QRect(screen.right() - 200, screen.bottom() - 260, 192, 256)
    panel.popup_beside(her)
    assert screen.contains(panel.geometry())
    assert not panel.geometry().intersects(her)
    panel.hide()


def test_one_section_unfolds_at_a_time(companion):
    panel = MenuPanel(companion._tray_callbacks(), lambda: None)
    panel.popup(QPoint(300, 0))
    panel.button("Tea break").click()
    assert panel.button("Tea every hour").isVisible()
    panel.button("Motions").click()
    assert panel.button("Walk").isVisible() and not panel.button("Tea every hour").isVisible()
    panel.hide()


def test_hide_for_an_hour_ends_by_itself_or_with_show(companion, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(main_module.time, "time", lambda: clock[0])
    companion.poll_focus()
    companion.hide_for_hour()
    assert not companion.overlay.isVisible() and companion.hidden_until()
    clock[0] += HIDE_HOUR_S - 1
    companion.poll_focus()
    assert not companion.overlay.isVisible()
    clock[0] += 1
    companion.poll_focus()
    assert companion.overlay.isVisible() and companion.hidden_until() == ""

    companion.hide_for_hour()
    companion.set_show_enabled(True)
    assert companion.overlay.isVisible()
    companion._frame_timer.stop()


def test_tea_break_is_off_until_chosen_and_is_remembered(companion):
    assert Settings().tea_break_minutes == 0
    companion.set_tea_break(30)
    saved = load_settings(persist.settings.SAVED_SETTINGS_PATH)
    assert saved.tea_break_minutes == 30
    assert tomllib.loads(persist.settings.SAVED_SETTINGS_PATH.read_text(encoding="utf-8"))["tea_break_minutes"] == 30


def test_tea_break_has_her_sit_with_tea_for_a_minute_then_carry_on(companion):
    companion.set_tea_break(30)
    companion._tick_tea(30 * 60)
    assert companion._tea_left == TEA_BREAK_S
    seen = _run(companion, TEA_BREAK_S)
    assert "tea" in seen and "sit" in seen
    assert not any(name.startswith("walk") for name in seen)
    assert companion._tea_left == 0 and companion._tea_wait == 30 * 60
    _run(companion, 60)  # finish the pose she is in
    assert "tea" not in _run(companion, 300)  # otherwise tea would not mean a break


def _on_screen_tea(companion) -> set[str]:
    return set(_run(companion, 60)) - {"cream"}


@pytest.mark.parametrize("work, tea", FOCUS_TEA.items())
def test_a_focus_round_waits_for_a_click_at_each_turn(companion, work, tea):
    companion.set_tea_break(work)
    assert companion.tea_note() == f"{work} min left"
    seen = set(_run(companion, work * 60 - 1))
    assert seen <= {"cream", "happy", "seiza", "walk_right", "walk_left", *WORK_MOMENTS}
    assert {"reading", "think"} <= seen

    _run(companion, 15)  # she puts her book down first
    assert companion.tea_note() == "Click her"
    waiting = _on_screen_tea(companion) | _on_screen_tea(companion)
    assert waiting and waiting <= set(WAITING_POSES[TIME_UP])

    companion.greet()
    assert companion.tea_note() == f"Tea, {tea} min"
    _run(companion, 15)
    assert _on_screen_tea(companion) == {"tea"}
    _run(companion, tea * 60 - 60)  # the last sip ends in here
    assert companion.tea_note() == "Click her"
    assert _on_screen_tea(companion) == {"determined"}

    companion.greet()
    assert companion.tea_note() == f"{work} min left"
    assert "happy" in _run(companion, 10)
    companion.set_tea_break(0)
    assert companion.tea_note() == "Off"


def test_she_mostly_reads_and_thinks_while_you_work(companion):
    companion._moment_rng.seed(1)
    companion.set_tea_break(50)
    poses = _run(companion, 50 * 60 - 1)
    busy = poses.count("reading") + poses.count("think")
    assert busy > 2 * sum(poses.count(pose) for pose in ("yawn", "bigyawn", "concern"))
    assert "walk_right" in poses or "walk_left" in poses


@pytest.mark.parametrize("busy", WORK_MOMENTS)
def test_she_reacts_soon_when_time_is_up(companion, busy):
    companion.set_tea_break(25)
    companion.play_motion(busy)
    _run(companion, 4)
    companion._tick_tea(25 * 60)
    assert set(_run(companion, 12)) & set(WAITING_POSES[TIME_UP])


def test_turning_the_round_off_frees_her_while_she_waits(companion):
    companion.set_tea_break(25)
    companion._tick_tea(25 * 60)
    companion.set_tea_break(0)
    _run(companion, 10)
    assert "happy" not in _run(companion, 1)
    companion.greet()
    assert "happy" in _run(companion, 10)


def test_a_click_during_a_tea_break_still_gets_its_smile(companion):
    companion.set_tea_break(30)
    companion._tick_tea(30 * 60)
    companion.greet()
    seen = _run(companion, 30)
    assert seen.index("happy") < seen.index("tea")


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_start_at_login_switch_writes_and_removes_the_entry(tmp_path, monkeypatch, platform):
    entry = tmp_path / "startup" / "susato"
    monkeypatch.setattr(login.sys, "platform", platform)
    monkeypatch.setattr(login.install_autostart, "linux_autostart_path", lambda: entry)
    monkeypatch.setattr(login.install_autostart, "windows_startup_path", lambda: entry)
    assert login.login_available() and not login.login_enabled()
    login.set_login(True)
    assert login.login_enabled() and "app.main" in entry.read_text(encoding="utf-8")
    login.set_login(False)
    login.set_login(False)
    assert not login.login_enabled()


def test_start_at_login_on_a_mac_needs_the_app_and_never_starts_a_second_copy(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(login.sys, "platform", "darwin")
    monkeypatch.setattr(login.install_login_item, "DEFAULT_PLIST", tmp_path / "agent.plist")
    monkeypatch.setattr(login.install_login_item, "APP_EXECUTABLE", tmp_path / "missing")
    monkeypatch.setattr(login.install_login_item, "install", lambda path, load: calls.append((path, load)))
    assert not login.login_available()
    login.set_login(True)
    assert calls == [(tmp_path / "agent.plist", False)]


def test_installer_starts_her_the_right_way_on_each_system():
    assert install.start_command(True, "darwin")[0] == "open"
    assert Path(install.start_command(False, "darwin")[0]).parts[-2:] == ("bin", "python")
    assert install.start_command(False, "win32")[0].endswith("pythonw.exe")
    assert install.start_command(False, "linux")[1:] == ["-m", "app.main"]
    assert install.MAC_APP.name == f"{main_module.APP_NAME}.app"
    assert Path(install.ROOT, "requirements.txt").is_file()


def test_codex_is_an_optional_extra_and_skipped_without_codex(tmp_path, monkeypatch, capsys):
    ran = []
    monkeypatch.setattr(install, "run", lambda *command: ran.append(command))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    install.add_to_codex()
    assert ran == [] and "Skipping Codex" in capsys.readouterr().out
    (tmp_path / "codex").mkdir()
    install.add_to_codex()
    assert ran[0][-2:] == ("tools.export_codex_companion", tmp_path / "codex" / "pets" / "susato")
