# Susato Desktop Companion

### For AI agents

| Read first | Ignore unless asked |
| --- | --- |
| `README.md` | `archive paths` |
| `AGENTS.md if present` | `scratch` |

![Susato standing, drinking tea, reading, sitting, giggling and delighted](docs/previews/susato-motions.png)

A small desktop companion: Susato stands on your screen, strolls, and now and then does
something at random. She does not follow or react to coding sessions. For **ChatGPT / Codex**,
the native **Show Pet** / `/pets` window is separate — this app does not draw or hide it.
With both enabled, two Susatos can appear while Codex is in front.

While **Show companion** is on, the overlay stays on screen over every app. Unchecking it
hides her everywhere.

## Character

Susato Mikotoba is the only character. The app and native Codex package use the
current smaller-head, pale cream ribbon chibi artwork.

## Motions

She breathes or smiles, takes a short walk every 22-48 seconds, and every 12-25 seconds of
standing plays one random moment: sit, tea, reading, thinking, one of two yawns, a giggle, delighted, determined, surprised or concern.
A click makes her smile. Pick any of
them from **Motions** in the menu to see it now.

The random set is the `once` variants of `idle` plus `idle.moments` in the skin's
`animations.json`, which borrows clips from other moods.

## Setup

Needs Python 3.12 or newer. On a Mac, the current version of Qt (6.12) needs macOS 14 or newer.
From this folder:

| System | Command |
| --- | --- |
| macOS, Linux | `python3 install.py` |
| Windows | `py install.py` |

It makes a private Python environment in this folder, builds the Mac app on macOS, and starts
her. Run it again after moving the folder or upgrading Python.

- `--login` also starts her at login. **Start at login** in the menu does the same.
- `--cursor` also starts her when Cursor begins a session, through one `sessionStart` entry in
  `~/.cursor/hooks.json`.
- `--codex` also adds her to Codex's own companions, where you choose her with `/pets`. This is
  separate from the desktop app, so with both on you can see two of her.
- `--no-start` sets up without starting her.

macOS needs Apple's Command Line Tools for the app (`xcode-select --install`). Linux on X11 may
need `libxcb-cursor0`. On Wayland she runs through XWayland, because Wayland does not let a window
place itself. GNOME hides tray icons without an extension; right-click her for the menu instead.

For development: `.venv/bin/python -m pip install -r requirements-dev.txt`, then
`.venv/bin/python -m pytest`.

## Everyday use

- **Click** her and she smiles. **Drag** her to move her. **Right-click** her for the
  same menu as the icon.
- **Hide for an hour** brings her back by herself. **Show companion** brings her back sooner.
- **Tea break** is off until you choose every 30 minutes, hour or 2 hours. She then spends a
  minute sipping tea and sitting, without sound or a message. Only time she is on screen counts. While it is on
  she has no tea at other times.

## Run

She does not come back after Quit until the next start, login or Cursor session.

### macOS

Build the local named app once (requires Xcode Command Line Tools):

```
.venv/bin/python -m tools.build_macos_app
```

This creates `build/Susato Desktop Companion.app` inside this project. The Cursor startup hook
and the login item both use it. macOS identifies it as **Susato Desktop Companion**, and it stays out of
the Dock and Cmd-Tab; use the menu-bar icon to control or quit it.

Register the login item once, after the app exists:

```
.venv/bin/python -m tools.install_login_item
```

Quit from the menu leaves her stopped until the next login, or until Cursor's startup
hook launches her again. The launcher uses this project's existing Python environment.
Rebuild after moving the project or upgrading Python.

Manual start (optional):

```
open "build/Susato Desktop Companion.app"
```

### Linux

Login start writes `~/.config/autostart/susato-desktop-companion.desktop`. It runs the venv
once; it does not restart her after Quit.

```
.venv/bin/python -m tools.install_autostart
```

Manual start:

```
.venv/bin/python -m app.main
```

Always-on-top and click-through use Qt window flags. An X11 session honors them. A Wayland
session may ignore both; this project does not add a compositor protocol for that.

### Windows

Login start writes `Susato Desktop Companion.cmd` in the Startup folder (`shell:startup`). It runs
the venv once; it does not restart her after Quit.

```
.\.venv\Scripts\python.exe -m tools.install_autostart
```

Manual start:

```
.\.venv\Scripts\python.exe -m app.main
```

Quit from the menu.

### GPT / Codex Show Pet (Susato)

Optional: `python3 install.py --codex` builds the package from the same Susato frames and puts it in
`~/.codex/pets/susato/`, replacing an earlier Susato there. It uses Codex's supported nine-row v1 format
(`1536×1872`), with no cursor-tracking look rows. Waiting reuses concern; review
reuses reading; waving is her smile, and the completion jump lifts and lands her smile.

Use **Show Pet** or choose Susato in Codex's companion picker. After an artwork update,
reselect Susato; restart Codex if the old artwork remains cached.

The menu has **Show companion**, **Hide for an hour**, **Motions**, **Tea break**, **Compact size**, **Start at login**, **About** (Susato's portrait and character credits) and **Quit**.
On macOS the menu opens under her ink portrait, and **Motions** unfolds a picture of each motion
([see the menu](docs/previews/companion-menu.png)).
Uncheck **Show companion** to hide the overlay until you check it again, including after
restarting. What you choose in the menu, and where you drag her, is kept in
`~/.coding-pet/settings.toml`.
Drag Susato to move her. The app icon is `assets/app/icon.png`; the menu bar shows the same drawing, cropped to her head.

Config: `config/settings.toml` holds the starting values (`skin`, `corner`, margins, speed).
What `~/.coding-pet/settings.toml` remembers wins over it; delete that file to start fresh.

The companion stays on the monitor where you drag it and restores that position at
startup. If that display is disconnected, it moves back onto the primary display.
Placement and wandering respect each display's available area, including monitors
with negative coordinates.

When hidden, its animation timer stops. Standing idle ticks only when
the drawn frame changes (about 20 times a second while she breathes); walking,
dragging, and reactions use the faster timer. Unchanged frames skip
repainting. A short timer reapplies **Show companion** so the overlay recovers after
a Space or full-screen change. It does not check which app is in front.

## Skins

`assets/skins/<character>-<style>/animations.json` plus `frames/<clip>/NNN.png`, paths
relative to the skin folder. Optional `durations_ms` per clip overrides `fps`.

- `susato-chibi`: idle (cream, happy), eleven random one-shot idle moments (tea, two yawns, a giggle, delighted, determined, surprised, sit, reading, thinking, concern), thinking, failed, and a lady-like walk. Frames are 384 × 512 (2×,
  `"pixel_ratio": 2` in `animations.json`) so she is sharp on Retina; the app shows
  them at the same 192 × 256-point size. The clips are finished films
  (`"film": true`).

Codex rows map to clips: idle → `idle`, running → `thinking`, jumping → `done`, failed →
`failed`, waiting → `failed` (concern), review → `thinking` (reading), waving → `waving`,
running-right/left → `walk_right`/`walk_left`.

## Tests

```
.venv/bin/python -m pytest
```

The macOS tests also build the launcher and check the native Dock policy and app
name. Tests use temporary settings and do not start the user's background companion.

## Possible next features

See [the desktop companion comparison](docs/2026-10-08-desktop-companion-comparison.md)
for researched alternatives and a short list of additions worth considering.

The existing `~/.coding-pet/` state directory and macOS bundle identifier are kept
for compatibility. Codex requires the external `pet.json`, `/pets`, and **Show Pet**
names; this project calls Susato a companion everywhere else.

## Licence

The code is under the [MIT licence](LICENSE). It covers the code, not Susato or her pictures.
