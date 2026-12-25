# Changelog

## Unreleased

- Add the MIT licence for the code.
- Add an installer and an uninstaller for macOS and Windows, so nobody needs Python.
- Give each Codex state its own motion: she thinks, reads, looks surprised, claps or worries.
- Redraw standing, walking, sitting, tea, reading, worry and smile as long smooth motions, and add two yawns, a giggle behind her hand, a delighted pose and determined fists.
- Ease her back to standing before the next motion instead of cutting out of a sway.
- Tea and the book appear and disappear in a small puff.
- Take out the hum, which needs sound, the nod and fixing the ribbon.
- Add a surprised moment.
- Group the menu's rows, keep Quit on screen when Motions is open, and draw the menu-bar icon sharper.
- Redraw reading as a long quiet motion: she reads, blinks and turns pages.
- Add her thinking pose: a hand to her chin, eyes lowered, then a look up.
- Let a motion have its own drawn way out instead of playing its way in backwards.
- Make her boots black in every motion, as in the game.
- Clean up the drawings: no stray line beside her boots, an unbroken outline at her neck and shoulders, and the same colours in every pose.
- Remember her position and menu choices in `~/.coding-pet/settings.toml` instead of the project's own settings file, and save them without risk of a half-written file.
- Fix Start at login on Linux when the folder name has a space, and keep the Cursor start on Windows from interrupting a running Susato.
- Add a test that compares every frame's sizes, colours and edges with the standing pose.
- Greet a click with a smile, and open the menu with a right-click on her.
- Add Hide for an hour, Start at login and an optional tea break to the menu.
- Add `install.py`, one setup command for macOS, Windows and Linux; Cursor and Codex are optional extras.
- Install only the Qt parts she uses, and keep Windows from leaving a console window open.
- Rename the project and app to Susato Desktop Companion, preserving existing state paths.
- Redraw Susato at twice the resolution, so she is sharp on Retina screens at the same size.
- Add a lady-like walk: 32 frames per cycle, a swaying skirt, small steps, and a drawn start and stop.
- Add random idle moments (ribbon, tea, sitting down, reading, concern), one every 12-25 seconds.
- Make animation smoother and lighter: precise timing, cached frames, no App Nap while she is shown, and idle ticks only when the frame changes.
- Fix the swapped walk directions in the Codex companion.
- Keep Susato on screen over every app while Show companion is on. Show companion off hides her everywhere.
- Stop reacting to coding sessions; Susato now only walks and moves at random.
- Simplify the menu to Show companion, Compact size, Motions, About and Quit.
- Keep only the current motion in memory, plus standing at Compact size, so standing takes less work.
- Draw the macOS menu around her ink portrait, with a picture of each motion.
- Fix frame glitches: the idle blink no longer paints a skin strip across her hair, the giggle nod no longer shows a see-through line across her face, happy/giggle lose the white edge speckles and holes in outlines, and walking/waving no longer jitter sideways.

## 2026-10-08 checkpoint

- Rename the app and local modules to Coding Companion, preserving existing state paths.
- Keep Susato as the only character and refresh the local and native Codex artwork.
- Use visual-only completion and error reactions; respect the Show companion toggle.
- Simplify the menu with current status, visibility, position lock, size, and Advanced controls.
- Add an About window with a 160px Susato portrait and character credits.
- Replace the app icon with the selected flat black-and-white, left-facing chibi design.
- Improve saved settings, multiple-monitor placement, native macOS focus handling,
  and animation work while hidden or idle.
- Document comparable companion apps and possible next features.
