"""One-shot idle moments (tea, sit, reading, yawns, concern): play once, exit through
the drawn entry, return to idle/cream; scheduled 12-25 s apart, no repeats,
never while walking."""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import random

from PySide6.QtWidgets import QApplication

from app.character.animation import AnimationCatalog, AnimationPlayer
from app.config.settings import Settings
from app.main import FRAME_CACHE_BYTES, IDLE, Companion

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000d4944415478da6368f8cfc00000030101005f9b0e0000000049454e"
    "44ae426082"
)


def _catalog(tmp_path: Path) -> AnimationCatalog:
    def frames(name: str, n: int) -> list[str]:
        out = []
        for i in range(n):
            rel = f"frames/{name}/{i:03d}.png"
            (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / rel).write_bytes(PNG)
            out.append(rel)
        return out

    data = {
        "animations": {
            "idle": {
                "variants": {
                    "cream": {"frames": frames("cream", 2), "durations_ms": [100, 100]},
                    "happy": {"frames": frames("happy", 2), "durations_ms": [100, 100]},
                    "nod": {
                        "frames": frames("nod", 5),
                        "durations_ms": [100] * 5,
                        "loop_start": 2,
                        "once": True,
                    },
                }
            },
            "thinking": {"variants": {"reading": {"frames": frames("thinking", 3), "loop_start": 1}}},
        }
    }
    path = tmp_path / "animations.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return AnimationCatalog.load(path, tmp_path)


def _step(player: AnimationPlayer, n: int) -> list[tuple[str, int]]:
    seen = []
    for _ in range(n):
        player.update(0.1)
        seen.append((player.current_clip.variant, player.current_frame_index))  # type: ignore[union-attr]
    return seen


def test_once_flag_parsed_and_never_picked_at_random(tmp_path: Path) -> None:
    catalog = _catalog(tmp_path)
    assert catalog.moments_for("idle") == ["nod"]
    assert catalog.rest_variant("idle") == "cream"
    rng = random.Random(1)
    assert {catalog.pick("idle", rng=rng).variant for _ in range(50)} == {"cream", "happy"}  # type: ignore[union-attr]


def test_moment_plays_once_then_exits_backwards_to_cream(tmp_path: Path) -> None:
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("idle", variant="nod")
    assert player.in_moment
    seen = _step(player, 8)
    # Forward 1..4, then the entry backwards (1, 0), then cream from frame 0.
    assert seen[:4] == [("nod", 1), ("nod", 2), ("nod", 3), ("nod", 4)]
    assert seen[4:6] == [("nod", 1), ("nod", 0)]
    assert seen[6] == ("cream", 0)
    assert not player.in_moment


def test_plain_idle_requests_and_rerolls_do_not_cut_a_moment(tmp_path: Path) -> None:
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("idle", variant="nod")
    _step(player, 2)
    player.play("idle")
    player.play("idle", reroll=True)
    assert player.current_clip.variant == "nod"  # type: ignore[union-attr]
    assert player.current_frame_index == 2


def test_other_mood_interrupts_moment_through_its_entry(tmp_path: Path) -> None:
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("idle", variant="nod")
    _step(player, 3)  # in the body
    player.play("thinking")
    assert player.in_transition
    seen = _step(player, 3)
    assert seen[0] == ("nod", 0)
    assert player.current_name == "thinking"


# ---------------------------------------------------------------- scheduling

def _make(tmp_path: Path) -> Companion:
    QApplication.instance() or QApplication([])
    companion = Companion(Settings(state_dir=tmp_path, show_enabled=True))
    companion._frame_timer.stop()
    companion._focus_timer.stop()
    companion._wander = None
    companion._anchor = None
    companion._idle_reroll_cd = 999.0
    return companion


def _finish(companion: Companion) -> None:
    if companion.tray is not None:
        companion.tray.hide()
    companion.overlay.close()


def test_skin_ships_its_idle_moments(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    assert sorted(companion.catalog.moments_for(IDLE)) == ["bigyawn", "concern", "delighted", "determined", "giggle", "reading", "sit", "surprised", "tea", "think", "yawn"]
    _finish(companion)


def test_borrowed_moments_play_their_drawn_frames_then_stand_up(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    catalog = companion.catalog
    for moment, (mood, variant) in {"sit": (IDLE, "seiza"), "reading": ("thinking", "reading"), "think": ("thinking", "chin"), "concern": ("failed", "concern")}.items():
        source = next(c for c in catalog.variants_for(mood) if c.variant == variant)
        assert not source.once  # the original still loops for its own mood
        player = AnimationPlayer(catalog)
        player.play(IDLE, variant=moment)
        assert player.in_moment and player.current_name == IDLE
        shown = set()
        for _ in range(4000):
            shown.add(player.current_frame_path())
            player.update(0.03)
            if not player.in_moment:
                break
        assert shown == set(source.frames)
        assert player.current_clip.variant == "cream"  # type: ignore[union-attr]
    _finish(companion)


def _run(companion: Companion, seconds: float, dt: float = 0.05) -> list[tuple[str, str]]:
    seen: list[tuple[str, str]] = []
    for _ in range(int(seconds / dt)):
        companion._tick_idle(dt)
        companion.player.update(dt)
        clip = companion.player.current_clip
        assert clip is not None
        if not seen or seen[-1] != (clip.name, clip.variant):
            seen.append((clip.name, clip.variant))
    return seen


def test_every_motion_turns_up_at_random_without_repeats(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    random.seed(4)
    companion._moment_rng = random.Random(4)
    companion._idle_reroll_cd = 0.0
    companion._anchor = (400, 400)
    seen = _run(companion, 3600)
    moments = [variant for name, variant in seen if name == IDLE and variant not in ("cream", "happy")]
    assert set(moments) == set(companion.catalog.moments_for(IDLE))
    assert all(a != b for a, b in zip(moments, moments[1:]))
    assert {"walk_left", "walk_right"} <= {name for name, _ in seen}
    assert (IDLE, "happy") in seen
    _finish(companion)


def test_a_picked_motion_plays_from_any_state(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    companion._anchor = (400, 400)
    companion._idle_moment_cd = 1e9

    def start(state: str) -> None:
        companion.player = AnimationPlayer(companion.catalog)
        companion._requested = None
        companion._wander = None  # fresh pause, so no stroll of its own comes due
        companion.player.play(IDLE, variant="cream" if state == "walk" else state)
        if state == "walk":
            companion.play_motion("walk")
        _run(companion, 2)
        name = companion.player.current_name or ""
        assert name.startswith("walk_") if state == "walk" else name == IDLE

    for state in ("cream", "happy", "sit", "walk"):
        for motion in ("tea", "concern", "happy"):
            start(state)
            companion.play_motion(motion)
            companion._idle_moment_cd = companion._idle_reroll_cd = 1e9
            if companion._wander is not None and companion._wander._target_x is None:
                companion._wander._pause_left = 1e9  # no stroll of its own
            seen = [variant for name, variant in _run(companion, 10) if name == IDLE]
            assert motion in seen, (state, motion, seen)
            assert companion._wander is None or companion._wander._target_x is None
    start("sit")
    companion.play_motion("walk")
    assert any(name.startswith("walk_") for name, _ in _run(companion, 10))
    _finish(companion)


def test_moment_finishes_then_returns_to_cream(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    companion._idle_moment_cd = 0.0
    seen = _run(companion, 11)
    assert [variant for _, variant in seen][0] == "cream"
    assert len(seen) >= 2 and companion.player.current_clip is not None
    companion._idle_moment_cd = 1e9
    _run(companion, 60)
    assert companion.player.current_clip.variant == "cream"
    _finish(companion)


def test_no_moment_starts_while_walking(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    companion._idle_moment_cd = 0.0
    companion._anchor = (400, 400)
    wander = companion._ensure_wander()
    assert wander is not None
    wander._target_x, wander._target_y = 900.0, 400.0  # mid-stroll
    companion._tick_idle(0.05)
    assert not companion.player.in_moment and companion._requested is None
    _finish(companion)


def test_only_the_current_clip_and_standing_stay_in_memory(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    standing = set(companion._standing_clip.frames)  # type: ignore[union-attr]
    for clip in companion.catalog.variants_for(IDLE):
        companion.player = AnimationPlayer(companion.catalog)
        companion.player.play(IDLE, variant=clip.variant)
        for _ in range(2000):
            companion._present()
            companion.player.update(0.02)
            if companion.player.current_clip is not clip:
                break
        else:
            assert companion._images and set(companion._images) <= set(clip.frames) | standing
            if clip.variant == "cream":
                assert set(clip.frames[: clip.loop_end]) <= set(companion._images)
        held = sum(image.sizeInBytes() for image in companion._images_by_content.values())
        assert held <= FRAME_CACHE_BYTES + 800_000
        assert len(companion.overlay._sprite_cache) <= len(companion._images_by_content)
    _finish(companion)


def test_reroll_exits_through_entry_and_idle_ticks_do_not_cancel_it(tmp_path: Path) -> None:
    catalog = _catalog(tmp_path)
    # Give happy a drawn entry for this test.
    data = json.loads((tmp_path / "animations.json").read_text())
    data["animations"]["idle"]["variants"]["happy"] = {
        "frames": [f"frames/happy/{i:03d}.png" for i in range(2)] + ["frames/nod/000.png", "frames/nod/001.png"],
        "durations_ms": [100] * 4,
        "loop_start": 2,
    }
    (tmp_path / "animations.json").write_text(json.dumps(data))
    catalog = AnimationCatalog.load(tmp_path / "animations.json", tmp_path)
    player = AnimationPlayer(catalog, rng=random.Random(0))
    player.play("idle", variant="happy")
    _step(player, 3)  # into the loop
    player.play("idle", reroll=True)
    assert player.in_transition
    player.play("idle")  # the app's per-tick request
    assert player.in_transition
    _step(player, 3)
    assert not player.in_transition


def test_idle_variant_reroll_can_switch_cream_and_happy(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    companion = _make(tmp_path)
    companion._wander = None
    companion.player.play(IDLE, variant="cream")
    seen = {companion.player.current_clip.variant}  # type: ignore[union-attr]
    for _ in range(20):
        companion._idle_reroll_cd = 0.0
        companion._idle_moment_cd = 1e9
        companion._maybe_reroll_idle_variant(0.05)
        _run(companion, 6)
        seen.add(companion.player.current_clip.variant)  # type: ignore[union-attr]
    assert "cream" in seen
    assert "happy" in seen
    _finish(companion)
    _ = app


def test_a_size_change_reloads_the_frames_at_the_new_size(tmp_path: Path) -> None:
    companion = _make(tmp_path)
    sizes = {}
    for scale in (1, 2, 1):
        companion.apply_settings(sprite_scale=scale)
        companion._present()
        image, _ = companion._current_image()
        sprite = companion.overlay._sprite()
        sizes[scale] = (image.width(), companion.overlay.width(), sprite.width(), sprite.devicePixelRatio())
    assert sizes == {1: (192, 96, 192, 2.0), 2: (384, 192, 384, 2.0)}
    _finish(companion)
