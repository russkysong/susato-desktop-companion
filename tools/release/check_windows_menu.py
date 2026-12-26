"""Right-click the running companion on Windows, picture her menu, then click away from it.

    python tools/release/check_windows_menu.py dist
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import time

from PIL import ImageGrab

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()
LEFT, RIGHT = (0x02, 0x04), (0x08, 0x10)
MENU_WIDTH = 240


def windows() -> dict[int, tuple[int, int, int, int]]:
    """The companion's visible windows and where they are."""
    found = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, _):
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(handle, name, 64)
        if user32.IsWindowVisible(handle) and name.value.startswith("Qt"):
            box = wintypes.RECT()
            user32.GetWindowRect(handle, ctypes.byref(box))
            if box.right - box.left > 50 and box.bottom - box.top > 50:
                found[handle] = (box.left, box.top, box.right, box.bottom)
        return True

    user32.EnumWindows(visit, 0)
    return found


def click(x: int, y: int, button: tuple[int, int]) -> None:
    user32.SetCursorPos(x, y)
    time.sleep(0.2)
    for action in button:
        user32.mouse_event(action, 0, 0, 0, 0)
        time.sleep(0.05)
    time.sleep(1.5)


def open_menu() -> tuple[int, tuple[int, int, int, int]]:
    for _ in range(5):  # she may walk out from under the click
        before = windows()
        for left, top, right, bottom in before.values():
            click((left + right) // 2, top + (bottom - top) * 2 // 3, RIGHT)
            for handle, box in windows().items():
                if handle not in before:
                    return handle, box
    raise SystemExit(f"No menu opened. Windows: {windows()}")


def main(folder: Path) -> None:
    handle, box = open_menu()
    ImageGrab.grab().save(folder / "menu.png")
    if box[2] - box[0] != MENU_WIDTH:
        raise SystemExit(f"Not the drawn menu: {box}")
    click(20, 20, LEFT)
    if handle in windows():
        raise SystemExit("The menu stayed open after a click elsewhere")
    print("Menu opened and closed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
