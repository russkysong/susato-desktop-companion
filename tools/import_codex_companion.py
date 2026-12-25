"""Import a Codex v2 companion atlas (8x11 grid of 192x208 cells) as a skin.

    python -m tools.import_codex_companion ~/.codex/pets/susato/pet.json --skin susato-chibi --height 96

Every used cell is cropped with one shared bounding box (no per-frame jitter) and,
when --height is given, resized once here so the runtime can keep drawing at 1x
nearest-neighbor. Look-direction rows 9-10 are not imported.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import sys

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from app.character.animation import CATALOG_FILENAME, FRAMES_DIRNAME, SKINS_ROOT

CELL_WIDTH = 192
CELL_HEIGHT = 208
COLUMNS = 8
ROWS = 11
ATLAS_WIDTH = CELL_WIDTH * COLUMNS
ATLAS_HEIGHT = CELL_HEIGHT * ROWS
DEFAULT_SKIN = "susato-chibi"


@dataclass(frozen=True)
class CodexRow:
    index: int
    codex_state: str
    clip: str
    frames: int
    durations_ms: tuple[int, ...]


def _steady(count: int, each: int, last: int) -> tuple[int, ...]:
    return tuple([each] * (count - 1) + [last])


# Codex row contract -> this engine's clip names.
CODEX_ROWS = (
    CodexRow(0, "idle", "idle", 6, (280, 110, 110, 140, 140, 320)),
    CodexRow(1, "running-right", "walk_right", 8, _steady(8, 120, 220)),
    CodexRow(2, "running-left", "walk_left", 8, _steady(8, 120, 220)),
    CodexRow(3, "waving", "waving", 4, _steady(4, 140, 280)),
    CodexRow(4, "jumping", "done", 5, _steady(5, 140, 280)),
    CodexRow(5, "failed", "failed", 8, _steady(8, 140, 240)),
    CodexRow(6, "waiting", "waiting", 6, _steady(6, 150, 260)),
    CodexRow(7, "running", "thinking", 6, _steady(6, 120, 220)),
    CodexRow(8, "review", "review", 6, _steady(6, 150, 280)),
)


def cell_rect(row: int, column: int) -> QRect:
    return QRect(column * CELL_WIDTH, row * CELL_HEIGHT, CELL_WIDTH, CELL_HEIGHT)


def resolve_atlas_path(source: Path) -> Path:
    if source.suffix.lower() == ".json":
        manifest = json.loads(source.read_text(encoding="utf-8"))
        return (source.parent / manifest.get("spritesheetPath", "spritesheet.webp")).resolve()
    return source


def load_atlas(source: Path) -> QImage:
    atlas = QImage(str(resolve_atlas_path(source))).convertToFormat(QImage.Format.Format_ARGB32)
    if atlas.isNull():
        raise SystemExit(f"Could not read atlas from {source}")
    if (atlas.width(), atlas.height()) != (ATLAS_WIDTH, ATLAS_HEIGHT):
        raise SystemExit(
            f"Expected a {ATLAS_WIDTH}x{ATLAS_HEIGHT} v2 atlas, got {atlas.width()}x{atlas.height()}"
        )
    return atlas


def _opaque_bounds(image: QImage) -> QRect | None:
    left, top, right, bottom = image.width(), image.height(), -1, -1
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y).alpha() == 0:
                continue
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
    if right < 0:
        return None
    return QRect(left, top, right - left + 1, bottom - top + 1)


def shared_bounding_box(atlas: QImage) -> QRect:
    union = QRect()
    for row in CODEX_ROWS:
        for column in range(row.frames):
            bounds = _opaque_bounds(atlas.copy(cell_rect(row.index, column)))
            if bounds is not None:
                union = bounds if union.isNull() else union.united(bounds)
    if union.isNull():
        raise SystemExit("Atlas has no opaque pixels in the standard rows")
    return union


def _bake(frame: QImage, height: int | None) -> QImage:
    if height is None or frame.height() == height:
        return frame
    width = max(1, round(frame.width() * height / frame.height()))
    return frame.scaled(
        width,
        height,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def import_codex_companion(
    source: Path,
    skin: str,
    height: int | None,
    skins_root: Path = SKINS_ROOT,
) -> Path:
    atlas = load_atlas(source)
    box = shared_bounding_box(atlas)
    skin_root = skins_root / skin
    animations: dict[str, dict] = {}
    for row in CODEX_ROWS:
        folder = skin_root / FRAMES_DIRNAME / row.clip
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
        frames: list[str] = []
        for column in range(row.frames):
            cell = cell_rect(row.index, column)
            frame = atlas.copy(box.translated(cell.x(), cell.y()))
            out = folder / f"{column:03d}.png"
            if not _bake(frame, height).save(str(out), "PNG"):
                raise SystemExit(f"Could not write {out}")
            frames.append(out.relative_to(skin_root).as_posix())
        animations[row.clip] = {
            "frames": frames,
            "durations_ms": list(row.durations_ms),
            "loop": True,
            "anchor": {"x": 0.5, "y": 1.0},
            "codex_state": row.codex_state,
        }
    catalog = {
        "version": 1,
        "skin": skin,
        "source": str(resolve_atlas_path(source)),
        "chroma_key": None,
        "display_height": height,
        "animations": animations,
    }
    catalog_path = skin_root / CATALOG_FILENAME
    catalog_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    return catalog_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path, help="pet.json or the spritesheet image")
    parser.add_argument("--skin", default=DEFAULT_SKIN)
    parser.add_argument("--height", type=int, default=None, help="on-screen height in px at 1x")
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    catalog_path = import_codex_companion(args.source.expanduser(), args.skin, args.height)
    print(f"Imported skin {args.skin!r} -> {catalog_path}")
    _ = app


if __name__ == "__main__":
    main()
