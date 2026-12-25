import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from app.rendering.icons import (
    APP_ICON_PATH,
    ICON_SIZES,
    MENU_BAR_SIZES,
    icon_from_image,
    icon_source_rect,
    load_app_icon,
    load_menu_bar_icon,
)


def _sprite(width: int, height: int, transparent_top: int = 0) -> QImage:
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    for y in range(transparent_top, height):
        for x in range(width):
            image.setPixelColor(x, y, QColor(200, 40, 60, 255))
    return image


def test_tall_sprite_uses_its_head_square():
    rect = icon_source_rect(_sprite(44, 152, transparent_top=6))
    assert (rect.x(), rect.y(), rect.width(), rect.height()) == (0, 6, 44, 44)


def test_compact_sprite_is_used_whole():
    rect = icon_source_rect(_sprite(100, 110))
    assert (rect.x(), rect.y(), rect.width(), rect.height()) == (0, 0, 100, 110)


def test_icon_has_every_size_and_is_not_blank():
    app = QApplication.instance() or QApplication([])
    icon = icon_from_image(_sprite(44, 152))
    assert not icon.isNull()
    for size in ICON_SIZES:
        pixmap = icon.pixmap(QSize(size, size))
        assert pixmap.width() == size
        assert pixmap.toImage().pixelColor(size // 2, size // 2).alpha() > 0
    _ = app


def test_app_icon_file_loads_for_tray_and_dock():
    app = QApplication.instance() or QApplication([])
    assert APP_ICON_PATH.is_file()
    icon = load_app_icon()
    assert not icon.isNull()
    pixmap = icon.pixmap(QSize(32, 32))
    assert pixmap.width() == 32
    assert pixmap.toImage().pixelColor(16, 16).alpha() > 0
    _ = app


def test_menu_bar_icon_is_drawn_at_its_own_size_and_fills_it():
    app = QApplication.instance() or QApplication([])
    icon = load_menu_bar_icon()
    for size in MENU_BAR_SIZES:
        image = icon.pixmap(QSize(size, size)).toImage()
        assert image.width() == size
        for x, y in ((0, size // 2), (size - 1, size // 2), (size // 2, 0), (size // 2, size - 1)):
            assert image.pixelColor(x, y).alpha() > 200  # no empty rim
        assert image.pixelColor(0, 0).alpha() < 60  # rounded corners
    _ = app
