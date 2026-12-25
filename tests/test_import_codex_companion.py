import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from app.character.animation import AnimationCatalog
from tools.import_codex_companion import (
    ATLAS_HEIGHT,
    ATLAS_WIDTH,
    CELL_HEIGHT,
    CELL_WIDTH,
    CODEX_ROWS,
    import_codex_companion,
    shared_bounding_box,
)

BODY = QColor(120, 40, 200, 255)


def _synthetic_atlas() -> QImage:
    atlas = QImage(ATLAS_WIDTH, ATLAS_HEIGHT, QImage.Format.Format_ARGB32)
    atlas.fill(QColor(0, 0, 0, 0))
    for row in CODEX_ROWS:
        for column in range(row.frames):
            left = column * CELL_WIDTH
            top = row.index * CELL_HEIGHT
            # body occupies x 60..131, y 48..199 inside every used cell
            for y in range(48, 200):
                for x in range(60, 132):
                    atlas.setPixelColor(left + x, top + y, BODY)
    # one wide pose in idle column 1 pushes the shared box out to x 40..151
    for y in range(120, 200):
        for x in list(range(40, 60)) + list(range(132, 152)):
            atlas.setPixelColor(CELL_WIDTH + x, 0 * CELL_HEIGHT + y, BODY)
    return atlas


def test_shared_bounding_box_covers_every_used_cell():
    app = QApplication.instance() or QApplication([])
    box = shared_bounding_box(_synthetic_atlas())
    assert (box.x(), box.y(), box.width(), box.height()) == (40, 48, 112, 152)
    _ = app


def test_import_writes_all_clips_with_durations_and_baked_height(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    companion_dir = tmp_path / "pets" / "kay"
    companion_dir.mkdir(parents=True)
    assert _synthetic_atlas().save(str(companion_dir / "spritesheet.png"))
    (companion_dir / "pet.json").write_text(
        json.dumps({"id": "kay", "spriteVersionNumber": 2, "spritesheetPath": "spritesheet.png"}),
        encoding="utf-8",
    )
    skins_root = tmp_path / "skins"
    catalog_path = import_codex_companion(companion_dir / "pet.json", "kay-chibi", 76, skins_root)
    assert catalog_path == skins_root / "kay-chibi" / "animations.json"

    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    assert data["skin"] == "kay-chibi"
    assert data["chroma_key"] is None
    names = {row.clip for row in CODEX_ROWS}
    assert set(data["animations"]) == names
    assert data["animations"]["idle"]["durations_ms"] == [280, 110, 110, 140, 140, 320]
    assert data["animations"]["thinking"]["durations_ms"] == [120, 120, 120, 120, 120, 220]
    assert len(data["animations"]["failed"]["frames"]) == 8

    catalog = AnimationCatalog.load(catalog_path)
    idle = catalog.resolve("idle")
    assert idle is not None and len(idle.frames) == 6
    frame = QImage(str(idle.frames[0]))
    assert frame.height() == 76
    assert frame.width() == 56  # 112 * 76 / 152
    done = catalog.resolve("done")
    assert done is not None and len(done.frames) == 5
    assert QImage(str(done.frames[0])).height() == 76
    _ = app


def test_import_accepts_a_bare_image_and_keeps_native_size(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    atlas_path = tmp_path / "spritesheet.png"
    assert _synthetic_atlas().save(str(atlas_path))
    catalog_path = import_codex_companion(atlas_path, "test-skin", None, tmp_path / "skins")
    catalog = AnimationCatalog.load(catalog_path)
    frame = QImage(str(catalog.resolve("idle").frames[0]))
    assert (frame.width(), frame.height()) == (112, 152)
    _ = app
