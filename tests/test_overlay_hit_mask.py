"""The overlay's clickable area follows Susato's outline, not the whole frame."""

from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from app.rendering.overlay import silhouette_region


def test_silhouette_region_covers_sprite_plus_margin_only():
    _ = QApplication.instance() or QApplication([])
    image = QImage(192, 256, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    for y in range(100, 200):
        for x in range(80, 110):
            image.setPixelColor(x, y, QColor(200, 100, 100, 255))
    region = silhouette_region(image, margin=3)
    assert region.contains(QPoint(95, 150))  # on her
    assert region.contains(QPoint(78, 150))  # within the grab margin
    assert not region.contains(QPoint(10, 10))  # empty corner of the frame
    assert not region.contains(QPoint(150, 150))


def test_silhouette_region_of_2x_frame_is_in_logical_points():
    _ = QApplication.instance() or QApplication([])
    image = QImage(384, 512, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    for y in range(200, 400):
        for x in range(160, 220):
            image.setPixelColor(x, y, QColor(200, 100, 100, 255))
    image.setDevicePixelRatio(2.0)
    region = silhouette_region(image, margin=3)
    assert region.boundingRect().width() <= 30 + 2 * 3 + 2  # 60 px wide = 30 points
    assert region.contains(QPoint(95, 150))  # pixel (190, 300) in points
    assert not region.contains(QPoint(190, 300))  # the pixel coordinate itself
