import pytest

from app.rendering.placement import CORNERS, SLOT_HALF_WIDTH, corner_position

SCREEN = (0, 0, 1440, 900)  # x, y, width, height
SPRITE = (48, 96)  # scaled width, height
MARGIN = 16


@pytest.mark.parametrize("corner", CORNERS)
def test_window_stays_inside_screen_with_margin(corner: str):
    left, top = corner_position(SCREEN, SPRITE, corner, MARGIN, MARGIN, scale=1)
    assert left >= MARGIN
    assert top >= MARGIN
    assert left + SPRITE[0] <= SCREEN[2] - MARGIN
    assert top + SPRITE[1] <= SCREEN[3] - MARGIN


def test_bottom_right_puts_feet_on_baseline_and_centers_on_slot():
    left, top = corner_position(SCREEN, SPRITE, "bottom_right", MARGIN, MARGIN, scale=1)
    assert top + SPRITE[1] == SCREEN[3] - MARGIN
    # center line sits half a slot in from the margin
    assert left + SPRITE[0] // 2 == SCREEN[2] - MARGIN - SLOT_HALF_WIDTH


def test_wider_frame_keeps_the_same_center_line():
    narrow_left, _ = corner_position(SCREEN, (40, 96), "bottom_left", MARGIN, MARGIN, scale=1)
    wide_left, _ = corner_position(SCREEN, (56, 96), "bottom_left", MARGIN, MARGIN, scale=1)
    assert narrow_left + 20 == wide_left + 28


def test_scale_widens_the_slot_and_screen_origin_is_respected():
    left, top = corner_position((100, 50, 800, 600), (40, 80), "top_left", 10, 12, scale=2)
    assert top == 50 + 12
    assert left + 20 == 100 + 10 + SLOT_HALF_WIDTH * 2


def test_unknown_corner_falls_back_to_bottom_right():
    assert corner_position(SCREEN, SPRITE, "middle", MARGIN, MARGIN, scale=1) == corner_position(
        SCREEN, SPRITE, "bottom_right", MARGIN, MARGIN, scale=1
    )
