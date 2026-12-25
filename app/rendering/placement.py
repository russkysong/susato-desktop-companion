from __future__ import annotations

BOTTOM_RIGHT = "bottom_right"
BOTTOM_LEFT = "bottom_left"
TOP_RIGHT = "top_right"
TOP_LEFT = "top_left"
CORNERS = (BOTTOM_RIGHT, BOTTOM_LEFT, TOP_RIGHT, TOP_LEFT)

# Half of the Compact on-screen width. Full (scale 2) doubles the slot with the sprite.
SLOT_HALF_WIDTH = 48

# Keep the full sprite inside the screen (logical pixels).
SCREEN_EDGE_MARGIN = 8


def corner_position(
    screen: tuple[int, int, int, int],
    scaled_size: tuple[int, int],
    corner: str,
    margin_x: int,
    margin_y: int,
    scale: int,
) -> tuple[int, int]:
    screen_x, screen_y, screen_w, screen_h = screen
    width, height = scaled_size
    if corner not in CORNERS:
        corner = BOTTOM_RIGHT
    half_slot = SLOT_HALF_WIDTH * scale
    if corner.endswith("right"):
        center_x = screen_x + screen_w - margin_x - half_slot
    else:
        center_x = screen_x + margin_x + half_slot
    left = center_x - width // 2
    if corner.startswith("bottom"):
        top = screen_y + screen_h - margin_y - height
    else:
        top = screen_y + margin_y
    return left, top


def clamp_top_left(
    screen: tuple[int, int, int, int],
    width: int,
    height: int,
    left: int,
    top: int,
    margin: int = SCREEN_EDGE_MARGIN,
) -> tuple[int, int]:
    """Keep the full window rectangle inside the screen available area."""
    screen_x, screen_y, screen_w, screen_h = screen
    min_left = screen_x + margin
    min_top = screen_y + margin
    max_left = screen_x + screen_w - margin - width
    max_top = screen_y + screen_h - margin - height
    if max_left < min_left:
        left = min_left
    else:
        left = min(max(left, min_left), max_left)
    if max_top < min_top:
        top = min_top
    else:
        top = min(max(top, min_top), max_top)
    return left, top


def top_left_from_anchor(
    center_x: int,
    bottom_y: int,
    width: int,
    height: int,
) -> tuple[int, int]:
    """Convert feet anchor (center_x, bottom_y) to window top-left."""
    return center_x - width // 2, bottom_y - height


def anchor_from_top_left(
    left: int,
    top: int,
    width: int,
    height: int,
) -> tuple[int, int]:
    """Convert window top-left to feet anchor (center_x, bottom_y)."""
    return left + width // 2, top + height
