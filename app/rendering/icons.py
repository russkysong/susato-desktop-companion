"""Tray and Dock icons for the susato-desktop-companion app (brand mark, not the active skin).

Icons are UI chrome, not sprites, so smooth scaling is fine here.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPixmap

ICON_SIZES = (16, 32, 64, 128, 256)
# The menu bar draws 18-22 points, on Retina twice that.
MENU_BAR_SIZES = (16, 18, 22, 32, 36, 44, 64)
# Her head inside the 1024-pixel icon, without the card's empty rim.
MENU_BAR_CROP = QRect(88, 60, 868, 868)
# Sprites taller than this many widths show only their head square.
TALL_SPRITE_RATIO = 1.5

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_ICON_PATH = PROJECT_ROOT / "assets" / "app" / "icon.png"


def _first_opaque_row(image: QImage) -> int:
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y).alpha() > 0:
                return y
    return 0


def icon_source_rect(image: QImage) -> QRect:
    width, height = image.width(), image.height()
    if height <= width * TALL_SPRITE_RATIO:
        return QRect(0, 0, width, height)
    top = min(_first_opaque_row(image), max(height - width, 0))
    return QRect(0, top, width, width)


def _fit_square(source: QImage, size: int) -> QImage:
    scaled = source.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    square = QImage(size, size, QImage.Format.Format_ARGB32)
    square.fill(QColor(0, 0, 0, 0))
    painter = QPainter(square)
    painter.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    painter.end()
    return square


def icon_from_image(image: QImage) -> QIcon:
    source = image.convertToFormat(QImage.Format.Format_ARGB32).copy(icon_source_rect(image))
    icon = QIcon()
    for size in ICON_SIZES:
        icon.addPixmap(QPixmap.fromImage(_fit_square(source, size)))
    return icon


def load_app_icon(fallback: QImage | None = None) -> QIcon:
    """Fixed brand mark for tray/Dock; independent of the active character skin."""
    image = QImage(str(APP_ICON_PATH))
    if image.isNull() and fallback is not None:
        image = fallback
    if image.isNull():
        placeholder = QImage(64, 64, QImage.Format.Format_ARGB32)
        placeholder.fill(QColor(232, 120, 96, 255))
        image = placeholder
    return icon_from_image(image)


def load_menu_bar_icon(fallback: QImage | None = None) -> QIcon:
    """The app icon cropped to her head, so she stays readable at menu-bar size."""
    image = QImage(str(APP_ICON_PATH))
    if image.width() != 1024 or image.height() != 1024:
        return load_app_icon(fallback)
    side = MENU_BAR_CROP.width()
    card = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    card.fill(Qt.GlobalColor.transparent)
    shape = QPainterPath()
    shape.addRoundedRect(QRectF(0, 0, side, side), side * 0.22, side * 0.22)
    painter = QPainter(card)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.fillPath(shape, QColor("#fdfdfd"))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
    painter.drawImage(0, 0, image.copy(MENU_BAR_CROP))
    painter.end()
    icon = QIcon()
    for size in MENU_BAR_SIZES:
        icon.addPixmap(QPixmap.fromImage(_fit_square(card, size)))
    return icon
