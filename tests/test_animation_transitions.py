"""Entry/exit transitions: clips with loop_start play an entry once, loop the
rest, and play the entry backwards before switching to another mood."""

import json
from pathlib import Path

from app.character.animation import AnimationCatalog, AnimationPlayer

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000d4944415478da6368f8cfc00000030101005f9b0e0000000049454e"
    "44ae426082"
)


def _catalog(tmp_path: Path) -> AnimationCatalog:
    def frames(mood: str, n: int) -> list[str]:
        out = []
        for i in range(n):
            rel = f"frames/{mood}/{i:03d}.png"
            (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / rel).write_bytes(PNG)
            out.append(rel)
        return out

    data = {
        "version": 1,
        "animations": {
            "idle": {"variants": {"cream": {"frames": frames("idle", 2), "durations_ms": [100, 100]}}},
            "thinking": {
                "variants": {
                    "reading": {
                        "frames": frames("thinking", 6),
                        "durations_ms": [100] * 6,
                        "loop_start": 3,
                    }
                }
            },
            "walk_right": {"variants": {"cream": {"frames": frames("walk", 4), "loop_start": 1}}},
            "walk_left": {"mirror": "walk_right"},
        },
    }
    path = tmp_path / "animations.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return AnimationCatalog.load(path, tmp_path)


def _advance(player: AnimationPlayer, steps: int) -> list[tuple[str, int]]:
    seen = []
    for _ in range(steps):
        player.update(0.1)
        seen.append((player.current_name, player.current_frame_index))
    return seen


def test_loop_start_parsed_and_mirrored(tmp_path: Path):
    catalog = _catalog(tmp_path)
    assert catalog.resolve("thinking").loop_start == 3
    assert catalog.resolve("walk_left").loop_start == 1


def test_entry_plays_once_then_loops_from_loop_start(tmp_path: Path):
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("thinking")
    seen = [i for _, i in _advance(player, 9)]
    assert seen == [1, 2, 3, 4, 5, 3, 4, 5, 3]


def test_switching_away_plays_entry_backwards_first(tmp_path: Path):
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("thinking")
    _advance(player, 4)  # now looping (index 4)
    player.play("idle")
    assert player.in_transition
    assert player.current_name == "thinking"
    assert player.current_frame_index == 2  # last entry frame
    seen = _advance(player, 4)
    assert seen[:2] == [("thinking", 1), ("thinking", 0)]
    assert ("idle", 0) in seen
    assert not player.in_transition


def test_returning_during_exit_cancels_it(tmp_path: Path):
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("thinking")
    _advance(player, 4)
    player.play("idle")
    player.update(0.1)
    player.play("thinking")
    assert not player.in_transition
    seen = [i for _, i in _advance(player, 3)]
    assert seen == [2, 3, 4]


def test_clip_without_entry_switches_immediately(tmp_path: Path):
    player = AnimationPlayer(_catalog(tmp_path))
    player.play("idle")
    player.play("thinking")
    assert player.current_name == "thinking"
    assert not player.in_transition


def _film(tmp_path: Path) -> AnimationCatalog:
    names = []
    for i in range(12):
        (tmp_path / f"f{i}.png").write_bytes(b"x")
        names.append({"file": f"f{i}.png"})
    (tmp_path / "animations.json").write_text(json.dumps({"animations": {
        "idle": {"variants": {"cream": {"frames": names[:1]}},
                 "moments": [{"clip": "film/read", "variant": "read", "repeat": 3}]},
        "film": {"variants": {"read": {"frames": names, "fps": 10, "loop_start": 3, "loop_end": 8, "exit_at": [5]}}},
    }}), encoding="utf-8")
    return AnimationCatalog.load(tmp_path / "animations.json", tmp_path)


def _names(player: AnimationPlayer, steps: int) -> list[int]:
    seen = []
    for _ in range(steps):
        path = player.current_frame_path()
        assert path is not None
        seen.append(int(path.stem[1:]))
        player.update(0.1001)
    return seen


def test_way_out_plays_forwards_after_the_loops(tmp_path: Path):
    player = AnimationPlayer(_film(tmp_path))
    player.play("idle", variant="read")
    assert _names(player, 22) == [0, 1, 2] + [3, 4, 5, 6, 7] * 3 + [8, 9, 10, 11]
    assert player.current_clip.variant == "cream"


def test_leaving_early_goes_through_the_way_out_never_backwards(tmp_path: Path):
    for early in (1, 4, 6, 10):
        player = AnimationPlayer(_film(tmp_path))
        player.play("idle", variant="read")
        _names(player, early)
        player.play("idle", variant="cream")
        assert player.in_transition
        seen = _names(player, 20)
        assert seen[seen.index(8) - 1] == 5
        assert seen[seen.index(8):][:4] == [8, 9, 10, 11]
        assert player.current_clip.variant == "cream" and not player.in_transition


def test_film_loops_as_its_own_mood(tmp_path: Path):
    player = AnimationPlayer(_film(tmp_path))
    player.play("film")
    assert _names(player, 13) == [0, 1, 2, 3, 4, 5, 6, 7, 3, 4, 5, 6, 7]
