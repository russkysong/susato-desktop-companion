import json
from pathlib import Path

from app.character.animation import append_exported_frame


def test_append_exported_frame_creates_animation_and_source_rect(tmp_path: Path):
    catalog_path = tmp_path / "animations.json"
    frame_path = tmp_path / "assets" / "processed" / "pixel" / "idle" / "000.png"
    frame_path.parent.mkdir(parents=True)
    frame_path.write_bytes(b"png")
    append_exported_frame(
        catalog_path,
        animation_name="idle",
        frame_path=frame_path,
        root=tmp_path,
        source_rect={"x": 10, "y": 20, "w": 50, "h": 150},
        fps=4,
    )
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    clip = data["animations"]["idle"]
    assert clip["fps"] == 4
    assert clip["loop"] is True
    assert clip["anchor"] == {"x": 0.5, "y": 1.0}
    assert clip["frames"][0]["file"] == "assets/processed/pixel/idle/000.png"
    assert clip["frames"][0]["source_rect"] == {"x": 10, "y": 20, "w": 50, "h": 150}


def test_append_exported_frame_preserves_other_clips(tmp_path: Path):
    catalog_path = tmp_path / "animations.json"
    catalog_path.write_text(
        json.dumps(
            {
                "version": 1,
                "skin": "pixel",
                "chroma_key": [182, 0, 124],
                "animations": {
                    "walk_right": {"frames": ["walk.png"], "fps": 8, "loop": True}
                },
            }
        ),
        encoding="utf-8",
    )
    frame_path = tmp_path / "idle" / "000.png"
    frame_path.parent.mkdir()
    frame_path.write_bytes(b"png")
    append_exported_frame(
        catalog_path,
        animation_name="idle",
        frame_path=frame_path,
        root=tmp_path,
        source_rect={"x": 0, "y": 0, "w": 8, "h": 8},
    )
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    assert "walk_right" in data["animations"]
    assert len(data["animations"]["idle"]["frames"]) == 1
