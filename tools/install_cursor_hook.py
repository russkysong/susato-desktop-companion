"""Register susato-desktop-companion hooks in the user-level Cursor hooks.json.

Adds:
- sessionStart → ensure the companion process is running

and removes the status hooks older versions added. Every other hook is left untouched. Re-running is safe.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Reported coding status to earlier versions; no longer read.
RETIRED_SCRIPTS = tuple(
    str(PROJECT_ROOT / "hooks" / "cursor" / name) for name in ("companion_status.py", "pet_status.py")
)
ENSURE_SCRIPT = PROJECT_ROOT / "hooks" / "cursor" / "ensure_companion_running.py"
DEFAULT_HOOKS_FILE = Path.home() / ".cursor" / "hooks.json"
ENSURE_TIMEOUT_SECONDS = 10
HOOKS_VERSION = 1

# event name -> (script, argv suffix, timeout)
EVENT_HOOKS = {
    "sessionStart": (ENSURE_SCRIPT, "", ENSURE_TIMEOUT_SECONDS),
}


def python_command() -> str:
    return "py -3" if sys.platform == "win32" else "python3"


def hook_entries(python_cmd: str | None = None) -> dict[str, dict]:
    cmd = python_cmd or python_command()
    entries: dict[str, dict] = {}
    for event, (script, suffix, timeout) in EVENT_HOOKS.items():
        entries[event] = {
            "command": f'{cmd} "{script}"{suffix}',
            "timeout": timeout,
        }
    return entries


def merge_hooks(existing: dict, python_cmd: str | None = None) -> dict:
    merged = json.loads(json.dumps(existing)) if existing else {}
    merged.setdefault("version", HOOKS_VERSION)
    hooks = merged.setdefault("hooks", {})
    for event in list(hooks):
        kept = [i for i in hooks[event] if not any(s in i.get("command", "") for s in RETIRED_SCRIPTS)]
        if kept or not hooks[event]:
            hooks[event] = kept
        else:
            del hooks[event]
    for event, entry in hook_entries(python_cmd).items():
        script = EVENT_HOOKS[event][0]
        entries = hooks.setdefault(event, [])
        legacy_script = script.with_name("ensure_pet_running.py")
        entries[:] = [item for item in entries if str(legacy_script) not in item.get("command", "")]
        if not any(str(script) in item.get("command", "") for item in entries):
            entries.append(entry)
    return merged


def install(hooks_file: Path = DEFAULT_HOOKS_FILE) -> Path:
    existing: dict = {}
    if hooks_file.is_file():
        existing = json.loads(hooks_file.read_text(encoding="utf-8"))
    merged = merge_hooks(existing)
    hooks_file.parent.mkdir(parents=True, exist_ok=True)
    hooks_file.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    return hooks_file


def main() -> None:
    target = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DEFAULT_HOOKS_FILE
    written = install(target)
    print(f"Registered susato-desktop-companion hooks in {written}")


if __name__ == "__main__":
    main()
