from pathlib import Path

from PySide6.QtGui import QColor, QImage

from app.rendering.sprite_renderer import apply_chroma_key, frame_pixel_size, integer_scale


def test_integer_scale_clamps_to_1_through_2():
    assert integer_scale(1) == 1
    assert integer_scale(1.7) == 1
    assert integer_scale(0) == 1
    assert integer_scale(5) == 2


def test_full_is_native_frame_and_compact_is_half():
    assert frame_pixel_size(192, 256, 1) == (96, 128)
    assert frame_pixel_size(192, 256, 2) == (192, 256)


def test_chroma_key_makes_magenta_transparent():
    image = QImage(2, 1, QImage.Format.Format_ARGB32)
    image.setPixelColor(0, 0, QColor(182, 0, 124, 255))
    image.setPixelColor(1, 0, QColor(40, 80, 120, 255))
    keyed = apply_chroma_key(image, (182, 0, 124))
    assert keyed.pixelColor(0, 0).alpha() == 0
    assert keyed.pixelColor(1, 0).alpha() == 255
    assert keyed.pixelColor(1, 0).red() == 40


def test_crop_frame_keys_magenta_in_selection():
    from app.rendering.sprite_renderer import crop_frame

    sheet = QImage(4, 2, QImage.Format.Format_ARGB32)
    sheet.fill(QColor(182, 0, 124, 255))
    sheet.setPixelColor(1, 1, QColor(10, 20, 30, 255))
    cropped = crop_frame(sheet, 1, 1, 2, 1)
    assert cropped.width() == 2
    assert cropped.height() == 1
    assert cropped.pixelColor(0, 0).red() == 10
    assert cropped.pixelColor(1, 0).alpha() == 0


def test_2x_frames_show_at_the_same_size_as_1x():
    from app.rendering.sprite_renderer import image_display_size, scale_frame

    assert frame_pixel_size(384, 512, 2, ratio=2.0) == (192, 256)
    assert frame_pixel_size(384, 512, 1, ratio=2.0) == (96, 128)
    image = QImage(384, 512, QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(2.0)
    assert image_display_size(image, 2) == (192, 256)
    full = scale_frame(image, 2)
    assert (full.width(), full.height()) == (384, 512)  # untouched: every pixel drawn
    compact = scale_frame(image, 1)
    # Compact keeps the pixel ratio, so it is 96x128 points but 192x256 pixels.
    assert (compact.width(), compact.height()) == (192, 256)
    assert compact.devicePixelRatio() == 2.0
    assert image_display_size(compact, 2) == (96, 128)
