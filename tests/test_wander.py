from app.companion.wander import IdleWander, ScreenBounds, WALK_MIN_PX
from app.rendering.placement import (
    anchor_from_top_left,
    clamp_top_left,
    top_left_from_anchor,
)


def test_idle_wander_takes_horizontal_stroll():
    wander = IdleWander(
        home_x=400,
        home_y=800,
        x=400,
        y=800,
        pause_min=0.5,
        pause_max=0.5,
        walk_min=120,
        walk_max=120,
        speed=80,
        rng=__import__("random").Random(0),
        bounds=ScreenBounds(100, 200, 900, 900),
    )
    wander.update(0.5)  # end pause
    assert wander._target_x is not None
    assert abs(wander._target_x - 400) >= WALK_MIN_PX * 0.4

    saw_walk = False
    prev_x = 400
    for _ in range(80):
        pos, clip = wander.update(0.05)
        dx = pos[0] - prev_x
        if clip in ("walk_left", "walk_right") and abs(dx) >= 1:
            saw_walk = True
            # The v3 master faces right; walk_right is unmirrored, so she
            # always faces the way she moves.
            if dx > 0:
                assert clip == "walk_right"
            else:
                assert clip == "walk_left"
        assert 100 <= pos[0] <= 900
        assert 200 <= pos[1] <= 900
        prev_x = pos[0]
    assert saw_walk


def test_set_home_resets_wander():
    wander = IdleWander.at(10, 10, rng=__import__("random").Random(1))
    wander.update(10.0)
    wander.set_home(50, 60)
    assert (wander.x, wander.y) == (50.0, 60.0)
    assert wander.home_x == 50.0
    assert wander._target_x is None


def test_clamp_top_left_keeps_full_sprite_on_screen():
    screen = (0, 30, 1512, 950)
    left, top = clamp_top_left(screen, 80, 128, -50, -10)
    assert left >= 8
    assert top >= 38
    left, top = clamp_top_left(screen, 80, 128, 2000, 2000)
    assert left + 80 <= 1512 - 8
    assert top + 128 <= 30 + 950 - 8


def test_anchor_round_trip():
    left, top = top_left_from_anchor(400, 900, 52, 128)
    assert anchor_from_top_left(left, top, 52, 128) == (400, 900)
