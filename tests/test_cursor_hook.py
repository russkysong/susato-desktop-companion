from pathlib import Path

from tools.install_cursor_hook import ENSURE_SCRIPT, hook_entries, merge_hooks

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENSURE_HOOK = PROJECT_ROOT / "hooks" / "cursor" / "ensure_companion_running.py"


def test_merge_hooks_preserves_existing_and_is_idempotent():
    existing = {
        "version": 1,
        "hooks": {
            "sessionStart": [{"command": "./hooks/ponytail/cursor-activate.sh", "timeout": 10}],
            "beforeSubmitPrompt": [{"command": "./hooks/ponytail/cursor-mode-tracker.sh"}],
        },
    }
    merged = merge_hooks(existing, "python3")
    assert merged["hooks"]["sessionStart"][0] == existing["hooks"]["sessionStart"][0]
    assert any(str(ENSURE_SCRIPT) in item.get("command", "") for item in merged["hooks"]["sessionStart"])
    assert merged["hooks"]["beforeSubmitPrompt"][0]["command"] == "./hooks/ponytail/cursor-mode-tracker.sh"
    assert len(merged["hooks"]["beforeSubmitPrompt"]) == 1
    assert "stop" not in merged["hooks"]

    again = merge_hooks(merged, "python3")
    assert again == merged


def test_merge_hooks_starts_from_empty_config():
    merged = merge_hooks({}, "py -3")
    assert merged["version"] == 1
    assert list(merged["hooks"]) == ["sessionStart"]
    assert str(ENSURE_SCRIPT) in merged["hooks"]["sessionStart"][0]["command"]


def test_ensure_companion_running_is_idempotent_and_exits_zero(tmp_path: Path, monkeypatch, capsys):
    import hooks.cursor.ensure_companion_running as ensure

    monkeypatch.setattr(ensure, "PID_PATH", tmp_path / "pet.pid")
    monkeypatch.setattr(ensure, "LOG_PATH", tmp_path / "pet.log")
    monkeypatch.setattr(ensure, "_already_running", lambda: True)
    def unexpected_launch(*args, **kwargs):
        raise AssertionError("An already-running companion must not launch another copy")

    monkeypatch.setattr(ensure.subprocess, "Popen", unexpected_launch)
    ensure.main()
    ensure.main()
    assert capsys.readouterr().out == "{}\n{}\n"
    assert not (tmp_path / "pet.pid").exists()
    assert not (tmp_path / "pet.log").exists()


def test_venv_python_is_scripts_on_windows_and_bin_elsewhere(tmp_path: Path, monkeypatch):
    import hooks.cursor.ensure_companion_running as ensure

    root = tmp_path / "proj"
    windows = root / ".venv" / "Scripts" / "python.exe"
    posix = root / ".venv" / "bin" / "python"
    windows.parent.mkdir(parents=True)
    posix.parent.mkdir(parents=True)
    windows.touch()
    posix.touch()
    monkeypatch.setattr(ensure, "PROJECT_ROOT", root)

    monkeypatch.setattr(ensure.sys, "platform", "win32")
    assert ensure.venv_python(root) == windows
    assert ensure._python() == windows

    monkeypatch.setattr(ensure.sys, "platform", "linux")
    assert ensure.venv_python(root) == posix
    assert ensure._python() == posix


def test_ensure_launches_named_macos_bundle(tmp_path, monkeypatch):
    import hooks.cursor.ensure_companion_running as ensure
    from types import SimpleNamespace

    executable = tmp_path / "Susato Desktop Companion.app" / "Contents" / "MacOS" / "Susato Desktop Companion"
    executable.parent.mkdir(parents=True)
    executable.touch()
    monkeypatch.setattr(ensure, "APP_EXECUTABLE", executable, raising=False)
    monkeypatch.setattr(ensure, "PID_PATH", tmp_path / "pet.pid")
    monkeypatch.setattr(ensure, "LOG_PATH", tmp_path / "pet.log")
    monkeypatch.setattr(ensure, "_already_running", lambda: False)
    monkeypatch.setattr(ensure.sys, "platform", "darwin")
    launches = []

    def launch(command, **kwargs):
        launches.append((command, kwargs))
        return SimpleNamespace(pid=123)

    monkeypatch.setattr(ensure.subprocess, "Popen", launch)
    ensure.ensure_running()
    assert launches[0][0] == [str(executable)]
    assert launches[0][1]["stdout"].closed


def test_merge_hooks_replaces_legacy_names_without_duplicate_callbacks():
    root = PROJECT_ROOT / 'hooks' / 'cursor'
    existing = {'hooks': {
        'sessionStart': [{'command': f'python3 "{root / "ensure_pet_running.py"}"', 'timeout': 10}],
        'beforeSubmitPrompt': [{'command': f'python3 "{root / "pet_status.py"}" thinking', 'timeout': 5}],
        'stop': [{'command': f'python3 "{root / "companion_status.py"}" done', 'timeout': 5}, {'command': 'mine'}],
    }}
    merged = merge_hooks(existing)
    assert 'ensure_companion_running.py' in merged['hooks']['sessionStart'][0]['command']
    assert merged['hooks']['stop'] == [{'command': 'mine'}]
    assert 'beforeSubmitPrompt' not in merged['hooks']
    for event, entry in hook_entries().items():
        assert merged['hooks'][event] == [entry]
    assert merge_hooks(merged) == merged


def test_windows_check_never_signals_the_running_app(tmp_path, monkeypatch):
    import hooks.cursor.ensure_companion_running as ensure

    pid_file = tmp_path / "pet.pid"
    pid_file.write_text("123", encoding="utf-8")
    monkeypatch.setattr(ensure, "PID_PATH", pid_file)
    monkeypatch.setattr(ensure.sys, "platform", "win32")

    def unexpected_signal(*args):
        raise AssertionError("os.kill sends Ctrl-C on Windows")

    monkeypatch.setattr(ensure.os, "kill", unexpected_signal)
    assert ensure._already_running() is False
