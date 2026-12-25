import json
import random
from pathlib import Path

from app.character.animation import AnimationCatalog, AnimationPlayer


def _write_png(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 1x1 opaque red PNG
    path.write_bytes(
        bytes.fromhex(
            "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
            "890000000d4944415478da6368f8cfc00000030101005f9b0e0000000049454e"
            "44ae426082"
        )
    )


def test_missing_animation_returns_none(tmp_path: Path):
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "chroma_key": [182, 0, 124],
                "animations": {},
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    assert catalog.get("idle") is None
    assert catalog.resolve("walk_right") is None


def test_missing_frame_file_is_dropped(tmp_path: Path):
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "animations": {
                    "idle": {
                        "frames": ["missing/000.png"],
                        "fps": 4,
                        "loop": True,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    clip = catalog.get("idle")
    assert clip is not None
    assert clip.frames == []
    assert catalog.resolve("idle") is None


def test_loads_existing_frames_and_anchor(tmp_path: Path):
    frame = tmp_path / "assets" / "processed" / "pixel" / "idle" / "000.png"
    _write_png(frame)
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "animations": {
                    "idle": {
                        "frames": ["assets/processed/pixel/idle/000.png"],
                        "fps": 4,
                        "loop": True,
                        "anchor": {"x": 0.5, "y": 1.0},
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    clip = catalog.resolve("idle")
    assert clip is not None
    assert clip.frames == [frame.resolve()]
    assert clip.fps == 4
    assert clip.loop is True
    assert clip.anchor.x == 0.5
    assert clip.anchor.y == 1.0


def test_mirror_uses_source_frames(tmp_path: Path):
    frame = tmp_path / "walk_right" / "000.png"
    _write_png(frame)
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "animations": {
                    "walk_right": {"frames": ["walk_right/000.png"], "fps": 8, "loop": True},
                    "walk_left": {"mirror": "walk_right", "fps": 8, "loop": True},
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    left = catalog.resolve("walk_left")
    assert left is not None
    assert left.mirror is True
    assert left.frames == [frame.resolve()]


def test_run_falls_back_to_walk_then_idle(tmp_path: Path):
    idle = tmp_path / "idle.png"
    walk = tmp_path / "walk.png"
    _write_png(idle)
    _write_png(walk)
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "animations": {
                    "idle": {"frames": ["idle.png"], "fps": 4, "loop": True},
                    "walk_right": {"frames": ["walk.png"], "fps": 8, "loop": True},
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    run = catalog.resolve("run_right")
    assert run is not None
    assert run.name == "walk_right"
    missing_dir = catalog.resolve("run_up")
    assert missing_dir is not None
    assert missing_dir.name == "idle"


def test_per_frame_durations_drive_playback(tmp_path: Path):
    for index in range(3):
        _write_png(tmp_path / "idle" / f"{index:03d}.png")
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "test",
                "animations": {
                    "idle": {
                        "frames": ["idle/000.png", "idle/001.png", "idle/002.png"],
                        "durations_ms": [300, 100, 600],
                        "loop": True,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path)
    clip = catalog.resolve("idle")
    assert clip is not None
    assert clip.durations == [0.3, 0.1, 0.6]
    player = AnimationPlayer(catalog)
    player.play("idle")
    player.update(0.25)
    assert player.current_frame_index == 0
    player.update(0.1)  # 0.35 s: past the 300 ms first frame
    assert player.current_frame_index == 1
    player.update(0.1)  # 0.45 s: past the 100 ms second frame
    assert player.current_frame_index == 2
    player.update(0.5)  # 0.95 s: still inside the 600 ms third frame
    assert player.current_frame_index == 2
    player.update(0.2)  # 1.15 s: wrapped to the first frame
    assert player.current_frame_index == 0


def test_null_chroma_key_disables_keying(tmp_path: Path):
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps({"version": 1, "skin": "test", "chroma_key": None, "animations": {}}),
        encoding="utf-8",
    )
    assert AnimationCatalog.load(catalog_path).chroma_key is None
    catalog_path.write_text(
        json.dumps({"version": 1, "skin": "test", "animations": {}}), encoding="utf-8"
    )
    assert AnimationCatalog.load(catalog_path).chroma_key == (182, 0, 124)


def test_skin_catalog_path_is_self_contained():
    from app.character.animation import SKINS_ROOT, skin_catalog_path

    path = skin_catalog_path("first-skin")
    assert path == SKINS_ROOT / "first-skin" / "animations.json"
    assert SKINS_ROOT.name == "skins"
    assert SKINS_ROOT.parent.name == "assets"


def test_player_keeps_last_frame_when_clip_missing(tmp_path: Path):
    frame = tmp_path / "idle.png"
    _write_png(frame)
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "animations": {"idle": {"frames": ["idle.png"], "fps": 4, "loop": True}},
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    player = AnimationPlayer(catalog)
    player.play("idle")
    assert player.current_name == "idle"
    player.play("spin")
    assert player.current_name == "idle"
    player.update(0.5)
    assert player.current_frame_index == 0


def test_variant_folders_load_and_pick_random_on_mood_change(tmp_path: Path):
    for variant in ("a", "b"):
        _write_png(tmp_path / "frames" / "idle" / variant / "000.png")
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "test",
                "chroma_key": None,
                "animations": {
                    "idle": {
                        "loop": True,
                        "anchor": {"x": 0.5, "y": 1.0},
                        "variants": {
                            "a": {
                                "frames": [{"file": "frames/idle/a/000.png"}],
                                "durations_ms": [500],
                            },
                            "b": {
                                "frames": [{"file": "frames/idle/b/000.png"}],
                                "durations_ms": [500],
                            },
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    catalog = AnimationCatalog.load(catalog_path, tmp_path)
    assert {clip.variant for clip in catalog.variants_for("idle")} == {"a", "b"}

    player = AnimationPlayer(catalog, rng=random.Random(0))
    player.play("idle")
    first = player.current_clip
    assert first is not None
    first_variant = first.variant
    player.play("idle")
    assert player.current_clip is first

    # Force a mood change to a missing clip → idle fallback, may re-pick
    player.play("spin")
    assert player.current_name == "idle"

    picks: set[str] = set()
    for seed in range(40):
        p = AnimationPlayer(catalog, rng=random.Random(seed))
        p.play("idle")
        assert p.current_clip is not None
        picks.add(p.current_clip.variant)
    assert picks == {"a", "b"}
    assert first_variant in picks


def test_play_freeze_holds_first_frame(tmp_path: Path):
    for index in range(3):
        _write_png(tmp_path / "idle" / f"{index:03d}.png")
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "test",
                "animations": {
                    "idle": {
                        "frames": ["idle/000.png", "idle/001.png", "idle/002.png"],
                        "fps": 10,
                        "loop": True,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    player = AnimationPlayer(AnimationCatalog.load(catalog_path, tmp_path))
    player.play("idle", freeze=True)
    player.update(1.0)
    assert player.current_frame_index == 0
    player.play("idle", freeze=False)
    player.update(0.25)
    assert player.current_frame_index >= 1


def test_detailed_susato_actions_are_playable_and_transparent():
    from PySide6.QtGui import QImage
    from app.character.animation import skin_catalog_path

    catalog = AnimationCatalog.load(skin_catalog_path("susato-chibi"))
    # HD skin: 384x512 frames shown at 192x256 points (pixel_ratio 2).
    ratio = int(catalog.pixel_ratio)
    for mood, variant, count in (("idle", "cream", 366), ("idle", "happy", None),
                                ("walk_right", "cream", None), ("thinking", "reading", None),
                                ("failed", "concern", None)):
        clip = next((c for c in catalog.variants_for(mood) if c.variant == variant), None)
        assert clip is not None, f"Missing Susato action: {variant}"
        # v3 thinking/failed lengths follow their drawn keys (entry + loop).
        if count is not None:
            assert len(clip.frames) == count
        assert clip.durations and len(clip.durations) == len(clip.frames)
        images = [QImage(str(path)) for path in clip.frames]
        assert all(not image.isNull() and image.hasAlphaChannel() for image in images)
        assert all(image.size() == images[0].size() for image in images)
        assert all(image.height() == 256 * ratio for image in images)
        assert all(image.pixelColor(0, 0).alpha() == 0 for image in images)
        unique = len({image.constBits().tobytes() for image in images})
        assert unique >= 3, f"{variant} looks frozen: unique={unique}"
        soft = sum(
            1
            for image in images[:2]
            for y in range(image.height())
            for x in range(image.width())
            if 0 < image.pixelColor(x, y).alpha() < 96
        )
        assert soft == 0, f"Soft alpha fringe remains in {variant}: {soft}"
        player = AnimationPlayer(AnimationCatalog({mood: clip}, catalog.root))
        player.play(mood)
        for index in range(clip.loop_end or len(clip.frames)):
            assert player.current_frame_index == index
            player.update(clip.frame_duration(index) + 0.00001)
        assert player.current_frame_index == clip.loop_start  # entry plays once


def test_susato_keeps_the_cream_design_across_mood_changes():
    from app.character.animation import skin_catalog_path

    catalog = AnimationCatalog.load(skin_catalog_path("susato-chibi"))
    loops = {clip.variant for clip in catalog.variants_for("idle") if not clip.once and not clip.rest}
    assert loops == {"cream", "happy"}
    assert sorted(catalog.moments_for("idle")) == ["bigyawn", "concern", "delighted", "determined", "giggle", "reading", "sit", "surprised", "tea", "think", "yawn"]
    for mood, variant in (("walk_right", "cream"), ("thinking", "reading"), ("failed", "concern")):
        assert [clip.variant for clip in catalog.variants_for(mood) if not clip.rest] == [variant]
    for dropped in ("done", "waving", "giggle"):  # dropped after review
        assert not catalog.variants_for(dropped)
    assert catalog.resolve("walk_left").mirror
    left, right = catalog.resolve("walk_left"), catalog.resolve("walk_right")
    turn = len(left.frames) - len(right.frames)
    assert turn == 0  # a plain mirror: she just walks off the other way
    assert left.frames[turn:] == right.frames
    assert left.loop_start == right.loop_start + turn
    assert left.exit_half == right.exit_half + turn and left.half_contact == right.half_contact + turn
    assert len(left.durations) == len(left.frames)


def test_susato_is_the_only_installed_skin():
    from app.character.animation import SKINS_ROOT
    assert [path.parent.name for path in SKINS_ROOT.glob("*/animations.json")] == ["susato-chibi"]


def test_catalog_reads_pixel_ratio(tmp_path):
    import json as _json

    (tmp_path / "animations.json").write_text(_json.dumps({"pixel_ratio": 2, "animations": {}}), encoding="utf-8")
    catalog = AnimationCatalog.load(tmp_path / "animations.json", tmp_path)
    assert catalog.pixel_ratio == 2.0
    (tmp_path / "animations.json").write_text(_json.dumps({"animations": {}}), encoding="utf-8")
    assert AnimationCatalog.load(tmp_path / "animations.json", tmp_path).pixel_ratio == 1.0


def _walk_catalog(tmp_path):
    import json
    from PIL import Image

    names = []
    for i in range(14):
        path = tmp_path / f"w{i}.png"
        Image.new("RGBA", (4, 4), (i, 0, 0, 255)).save(path)
        names.append({"file": path.name})
    idle = tmp_path / "i.png"
    Image.new("RGBA", (4, 4), (0, 0, 9, 255)).save(idle)
    spec = {
        "animations": {
            "idle": {"loop": True, "fps": 10, "frames": [{"file": "i.png"}]},
            # 0-1 entry, 2-9 cycle (landings at 2 and 6), 10-13 exit from the half landing.
            "walk_right": {
                "loop": True,
                "fps": 10,
                "frames": names,
                "loop_start": 2,
                "loop_end": 10,
                "half_contact": 6,
                "exit_half": 10,
            },
        }
    }
    (tmp_path / "animations.json").write_text(json.dumps(spec))
    return AnimationCatalog.load(tmp_path / "animations.json")


def test_walk_stop_runs_to_next_landing_then_eases_out(tmp_path):
    player = AnimationPlayer(_walk_catalog(tmp_path))
    player.play("walk_right")
    for _ in range(4):  # entry, then into the cycle: index 4
        player.update(0.1)
    assert player.current_frame_index == 4
    player.play("idle")
    assert player.in_transition
    seen = []
    for _ in range(12):
        player.update(0.1)
        seen.append(player.current_frame_index)
        if player.current_name == "idle":
            break
    # Walks on to the half landing (6), then plays the exit frames backwards (13 -> 10).
    assert seen[:2] == [5, 6] or seen[0] == 5
    assert 13 in seen and 10 in seen
    assert player.current_name == "idle"


def test_walk_stop_can_be_cancelled_while_settling(tmp_path):
    player = AnimationPlayer(_walk_catalog(tmp_path))
    player.play("walk_right")
    for _ in range(4):
        player.update(0.1)
    player.play("idle")
    player.play("walk_right")
    assert not player.in_transition
    player.update(0.1)
    assert player.current_name == "walk_right"


def test_walk_stop_on_the_first_landing_plays_its_own_stop_frames(tmp_path):
    import json
    from PIL import Image

    names = []
    for i in range(18):
        path = tmp_path / f"w{i}.png"
        Image.new("RGBA", (4, 4), (i, 0, 0, 255)).save(path)
        names.append({"file": path.name})
    idle = tmp_path / "i.png"
    Image.new("RGBA", (4, 4), (0, 0, 9, 255)).save(idle)
    spec = {"animations": {
        "idle": {"loop": True, "fps": 10, "frames": [{"file": "i.png"}]},
        # 0-1 entry, 2-9 cycle (landings at 2 and 6), 10-13 half-landing stop, 14-17 stop from landing 2.
        "walk_right": {"loop": True, "fps": 10, "frames": names, "loop_start": 2, "loop_end": 10,
                       "half_contact": 6, "exit_half": 10, "exit_full": 14},
    }}
    (tmp_path / "animations.json").write_text(json.dumps(spec))
    catalog = AnimationCatalog.load(tmp_path / "animations.json")
    player = AnimationPlayer(catalog)
    player.play("walk_right")
    for _ in range(8):  # past the half landing, on the way round to the first landing
        player.update(0.1)
    player.play("idle")
    seen = []
    for _ in range(14):
        player.update(0.1)
        seen.append(player.current_frame_index)
        if player.current_name == "idle":
            break
    assert 17 in seen and 14 in seen  # the dedicated stop frames, last to first
    assert 1 not in seen  # not the entry played backwards
    assert player.current_name == "idle"
