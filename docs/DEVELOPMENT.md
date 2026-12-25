# Development guide

[Back to the front page](../README.md)

## Running from source

`install.py` makes a private Python environment in `.venv`, builds the Mac app on macOS, and starts her. `python3 install.py --no-start` sets up without starting her, and `--login` also starts her at login.

| Task | macOS, Linux | Windows |
| --- | --- | --- |
| Start her by hand | `.venv/bin/python -m app.main` | `.\.venv\Scripts\python.exe -m app.main` |
| Start at login | `.venv/bin/python -m tools.install_login_item` (macOS)<br>`.venv/bin/python -m tools.install_autostart` (Linux) | `.\.venv\Scripts\python.exe -m tools.install_autostart` |
| Rebuild the Mac app | `.venv/bin/python -m tools.build_macos_app` | |

The login start runs her once. It does not restart her after **Quit**.

### macOS

The app is `build/Susato Desktop Companion.app`. It stays out of the Dock and Cmd-Tab. Rebuild it after moving the folder or upgrading Python.

### Linux

- Login start writes `~/.config/autostart/susato-desktop-companion.desktop`.
- X11 may need `libxcb-cursor0`.
- On Wayland she runs through XWayland, because Wayland does not let a window place itself. Staying on top and click-through may not work there.
- GNOME hides tray icons without an extension. Right-click her for the menu instead.

### Windows

Login start writes `Susato Desktop Companion.cmd` in the Startup folder (`shell:startup`).

## Building the installers

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m tools.build_release_app
```

Each installer is built on its own system and written to `dist/`. macOS makes `Susato-Mac.dmg`. Windows makes `Susato-Windows-Setup.exe` and needs [Inno Setup 6](https://jrsoftware.org/isdl.php).

## Settings

`config/settings.toml` holds the starting values: skin, corner, margins and speed. What you choose in the menu, and where you drag her, is kept in `~/.coding-pet/settings.toml`, which wins over it. Delete that file to start fresh.

## Behaviour

- She takes a short walk every 22 to 48 seconds, and plays one random moment for every 12 to 25 seconds of standing.
- The random set is the `once` variants of `idle` plus `idle.moments` in the skin's `animations.json`.
- Tea breaks count only the time she is on screen. While they are on, she has no tea at other times.
- When she is hidden, her animation timer stops. Frames that do not change are not repainted.
- If her display is disconnected, she moves to the primary display.

## Artwork

A skin is `assets/skins/<character>-<style>/animations.json` plus `frames/<mood>/<clip>/NNN.webp`. Frames are 384 × 512 pixels and are shown at 192 × 256 points, so she stays sharp on Retina screens. `durations_ms` gives the time of each frame.

## Codex

`--codex` builds a companion package from the same frames and puts it in `~/.codex/pets/susato/`, replacing an earlier Susato there. After an artwork update, choose her again with `/pets`. Codex draws its own companion, so with both on you can see two of her.

## Tests

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

The macOS tests also build the launcher and check that it stays out of the Dock. Tests use temporary settings and do not touch a running Susato.
