from __future__ import annotations

from PySide6.QtGui import QImage
from PySide6.QtCore import Qt

from app.config.settings import MAX_SPRITE_SCALE, clamp_sprite_scale

DEFAULT_CHROMA_KEY = (182, 0, 124)


def integer_scale(value: float | int) -> int:
    return clamp_sprite_scale(value)


def frame_display_scale(sprite_scale: int) -> float:
    """Compact is half the 192×256 artwork. Full is the artwork itself, and the largest size."""
    if integer_scale(sprite_scale) >= MAX_SPRITE_SCALE:
        return 1.0
    return 0.5


def frame_pixel_size(width: int, height: int, sprite_scale: int, ratio: float = 1.0) -> tuple[int, int]:
    """On-screen size in logical points of a ``width`` x ``height`` px frame.

    ``ratio`` is the frame's pixel ratio: 2x artwork (384x512) has ratio 2 and
    shows at the same size as 1x artwork, just sharper on Retina screens.
    """
    factor = frame_display_scale(sprite_scale) / max(ratio, 1.0)
    return max(round(width * factor), 1), max(round(height * factor), 1)


def image_display_size(image: QImage, sprite_scale: int) -> tuple[int, int]:
    """Logical on-screen size of a loaded frame (honours its device pixel ratio)."""
    return frame_pixel_size(image.width(), image.height(), sprite_scale, image.devicePixelRatio())


def apply_chroma_key(
    image: QImage,
    chroma: tuple[int, int, int] = DEFAULT_CHROMA_KEY,
) -> QImage:
    keyed = image.convertToFormat(QImage.Format.Format_ARGB32)
    chroma_r, chroma_g, chroma_b = chroma
    for y in range(keyed.height()):
        for x in range(keyed.width()):
            color = keyed.pixelColor(x, y)
            if (
                color.red() == chroma_r
                and color.green() == chroma_g
                and color.blue() == chroma_b
            ):
                color.setAlpha(0)
                keyed.setPixelColor(x, y, color)
    return keyed


def crop_frame(
    sheet: QImage,
    x: int,
    y: int,
    width: int,
    height: int,
    chroma: tuple[int, int, int] = DEFAULT_CHROMA_KEY,
) -> QImage:
    return apply_chroma_key(sheet.copy(x, y, width, height), chroma)


def scale_frame(image: QImage, sprite_scale: int) -> QImage:
    """The frame at its display size, keeping its pixel ratio (crisp on Retina)."""
    ratio = max(image.devicePixelRatio(), 1.0)
    width, height = image_display_size(image, sprite_scale)
    px_w, px_h = round(width * ratio), round(height * ratio)
    if px_w == image.width() and px_h == image.height():
        return image
    if ratio == 1.0 and image.width() == 2 * width and image.height() == 2 * height:
        # Shrunk for display when loaded: already the pixels a Retina screen shows.
        sprite = image.copy()
        sprite.setDevicePixelRatio(2.0)
        return sprite
    scaled = image.scaled(
        px_w,
        px_h,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    scaled.setDevicePixelRatio(ratio)
    return scaled
