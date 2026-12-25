"""Package the current Susato frames for native Codex: python -m tools.export_codex_companion."""
from pathlib import Path
import argparse
import json
import math

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

from app.character.animation import AnimationCatalog, PROJECT_ROOT, skin_catalog_path

# Native Codex v1 row order and required frame counts.
ROWS = (("idle/cream", 6), ("walk_right", 8), ("walk_left", 8), ("idle/giggle", 4),
        ("idle/delighted", 5), ("failed", 8), ("idle/surprised", 6), ("thinking/chin", 6),
        ("thinking/reading", 6))
# Codex loops each row in about a second, so these rows keep to the heart of the motion.
PICKS = {
    "idle/giggle": (37, 62, 100, 150),
    "idle/delighted": (29, 36, 42, 48, 54),  # she parts her hands, claps and sways back
    "failed": (30, 42, 54, 66, 76, 90, 102, 114),
    "idle/surprised": (50, 60, 70, 80, 90, 30),
    "thinking/chin": (115, 153, 190, 227, 264, 301),
}

SWAY = {"failed": 2.5}  # px at her head; the film itself is almost still


def export_codex_companion(output: Path) -> Path:
    catalog = AnimationCatalog.load(skin_catalog_path("susato-chibi"))
    atlas = QImage(1536, 1872, QImage.Format.Format_ARGB32)
    atlas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(atlas)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    for row, (mood, count) in enumerate(ROWS):
        name, _, variant = mood.partition("/")
        if variant:
            clip = next((c for c in catalog.variants_for(name) if c.variant == variant), None)
        else:
            clip = catalog.resolve(name)
        if clip is None or not clip.frames:
            raise ValueError(f"Missing Susato clip: {mood}")
        for column in range(count):
            # Sample evenly; a walk or a long film skips its way in, which Codex would loop.
            start = clip.loop_start if mood.startswith("walk") or clip.exit_at else 0
            end = clip.loop_end or len(clip.frames)  # a walk's trailing stop frames are not part of the loop
            index = PICKS[mood][column] if mood in PICKS else start + column * (end - start) // count
            frame = QImage(str(clip.frames[index]))
            if frame.isNull():
                raise ValueError(f"Unreadable Susato frame: {clip.frames[index]}")
            if clip.mirror:
                frame = frame.flipped(Qt.Orientation.Horizontal)
            frame = frame.scaled(120, 160, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
            lean = SWAY.get(mood, 0) * math.sin(math.tau * column / count) / frame.height()
            painter.save()
            painter.translate(column * 192 + (192 - frame.width()) // 2, row * 208 + 40 + frame.height())
            painter.shear(-lean, 0)
            painter.drawImage(0, -frame.height(), frame)
            painter.restore()
    painter.end()
    output.mkdir(parents=True, exist_ok=True)
    if not atlas.save(str(output / "spritesheet.png")):
        raise OSError("Could not save Susato spritesheet")
    manifest = output / "pet.json"
    manifest.write_text(json.dumps({
        "id": "susato", "displayName": "Susato",
        "description": "Susato Mikotoba — desktop companion; cream ribbon, smaller-head chibi",
        "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.png",
    }, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path,
                        default=PROJECT_ROOT / "assets" / "codex" / "susato")
    print(export_codex_companion(parser.parse_args().output.expanduser()))
