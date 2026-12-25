from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QBitmap, QContextMenuEvent, QImage, QMouseEvent, QPainter, QRegion
from PySide6.QtWidgets import QApplication, QWidget

from app.config.settings import Settings
from app.platform.frontmost import macos_runtime
from app.rendering.sprite_renderer import image_display_size, scale_frame

_logger = logging.getLogger("desktop_companion.overlay")

# NSWindowCollectionBehavior. FullScreenAuxiliary lets the sprite join a
# fullscreen app Space (Brave) instead of staying on the Space it left.
# MoveToActiveSpace cannot be combined with CanJoinAllSpaces.
JOIN_ALL_SPACES = 1 << 0
MOVE_TO_ACTIVE_SPACE = 1 << 1
STATIONARY = 1 << 4
IGNORES_CYCLE = 1 << 6
FULL_SCREEN_AUXILIARY = 1 << 8
OVERLAY_COLLECTION_BEHAVIOR = JOIN_ALL_SPACES | STATIONARY | IGNORES_CYCLE | FULL_SCREEN_AUXILIARY
FLOATING_WINDOW_LEVEL = 3

_WS_EX_LAYERED = 0x00080000
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOOLWINDOW = 0x00000080
_GWL_EXSTYLE = -20


class OverlayWindow(QWidget):
    """Frameless always-on-top sprite window; draggable in move mode."""

    position_changed = Signal(int, int)
    clicked = Signal()
    menu_requested = Signal()

    def __init__(self, settings: Settings) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if settings.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if settings.click_through:
            flags |= Qt.WindowType.WindowTransparentForInput
        super().__init__(None, flags)
        self.settings = settings
        self._image = QImage()
        self._mirror = False
        self._sprite_cache: dict[tuple, QImage] = {}
        self._mask_cache: dict[tuple, QRegion] = {}
        self._mask_key: tuple | None = None
        self._debug_lines: list[str] = []
        self.hud_height = 0
        self._move_mode = False
        self._press_at: QPoint | None = None
        self._drag_offset: QPoint | None = None
        self._drag_dx = 0
        self._click_through_wanted = settings.click_through
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        if sys.platform == "darwin":
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow, True)
        if settings.click_through:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._click_through_wanted and not self._move_mode:
            apply_click_through(self)
        pin_overlay_above_other_apps(self)

    def apply_visibility(self, visible: bool) -> None:
        """Show or hide. Always hide when unwanted so a stale isVisible() cannot skip it.

        On macOS, WA_MacAlwaysShowToolWindow keeps Tool windows on every Space; it
        also fights hide(), so drop it while the overlay should be gone. show()
        on an already-visible Tool window does not undo AppKit's hide-on-deactivate,
        so each show also re-pins the native window.
        """
        if visible:
            if sys.platform == "darwin":
                self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow, True)
            self.show()
            pin_overlay_above_other_apps(self)
            return
        if sys.platform == "darwin":
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow, False)
        self._press_at = None
        self._drag_offset = None
        self._drag_dx = 0
        if self._move_mode:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.hide()

    def set_move_mode(self, enabled: bool) -> None:
        self._move_mode = enabled
        self._press_at = None
        self._drag_offset = None
        self._drag_dx = 0
        if enabled:
            self._apply_input_passthrough(False)
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self._apply_input_passthrough(self._click_through_wanted)
            self.unsetCursor()
        self._update_hit_mask()

    def is_dragging(self) -> bool:
        return self._drag_offset is not None

    def drag_dx(self) -> int:
        return self._drag_dx

    def clear_drag_dx(self) -> None:
        self._drag_dx = 0

    def _apply_input_passthrough(self, enabled: bool) -> None:
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, enabled)
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, enabled)
        if visible:
            self.show()
        if enabled:
            apply_click_through(self)
        else:
            clear_click_through(self)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._move_mode or event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        self._press_at = event.globalPosition().toPoint()
        self._drag_dx = 0
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press_at is None:
            super().mouseMoveEvent(event)
            return
        position = event.globalPosition().toPoint()
        if self._drag_offset is None:
            if (position - self._press_at).manhattanLength() < QApplication.startDragDistance():
                return
            self._drag_offset = self._press_at - self.frameGeometry().topLeft()
        new_top_left = position - self._drag_offset
        self._drag_dx = new_top_left.x() - self.x()
        self.move(new_top_left)
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._press_at is None or event.button() != Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
            return
        dragged = self._drag_offset is not None
        self._press_at = None
        self._drag_offset = None
        self._drag_dx = 0
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if dragged:
            self.position_changed.emit(self.x(), self.y())
        else:
            self.clicked.emit()
        event.accept()

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        self.menu_requested.emit()
        event.accept()

    def set_frame(
        self,
        image: QImage,
        mirror: bool = False,
        debug_lines: list[str] | None = None,
    ) -> None:
        width, height = image_display_size(image, self.settings.sprite_scale)
        unchanged = (
            image.cacheKey() == self._image.cacheKey()
            and mirror == self._mirror
            and (width, height) == (self.width(), self.height())
        )
        self._image = image
        self._mirror = mirror
        self._debug_lines = debug_lines or []
        self.hud_height = 0
        if self.settings.debug and self._debug_lines:
            _logger.debug("%s", " | ".join(self._debug_lines))
        if unchanged:
            return
        self.setFixedSize(width, height)
        self._update_hit_mask()
        self.update()

    def _sprite(self) -> QImage:
        """The frame as drawn: scaled for the size setting and mirrored if needed.

        Cached per source frame, so a repaint never rescales or re-mirrors.
        """
        key = (self._image.cacheKey(), self._mirror, self.settings.sprite_scale)
        sprite = self._sprite_cache.get(key)
        if sprite is None:
            sprite = scale_frame(self._image, self.settings.sprite_scale)
            if self._mirror:
                sprite = _mirrored(sprite)
            if len(self._sprite_cache) >= SPRITE_CACHE_SIZE:
                self._sprite_cache.clear()
            self._sprite_cache[key] = sprite
        return sprite

    def forget_sprites(self) -> None:
        self._sprite_cache.clear()
        self._mask_cache.clear()

    def _update_hit_mask(self) -> None:
        """Only her silhouette takes clicks when the overlay accepts input."""
        if self._image.isNull():
            return
        if not (self._move_mode or not self._click_through_wanted):
            self._mask_key = None
            if not self.mask().isEmpty():
                self.clearMask()
            return
        key = (self._image.cacheKey(), self._mirror, self.settings.sprite_scale)
        region = self._mask_cache.get(key)
        if region is None:
            region = silhouette_region(self._sprite())
            if len(self._mask_cache) >= SPRITE_CACHE_SIZE:
                self._mask_cache.clear()
            self._mask_cache[key] = region
        if key != self._mask_key:
            self._mask_key = key
            self.setMask(region)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        if self._image.isNull():
            return
        # A 2x frame (device pixel ratio 2) draws at its logical size, so
        # Retina screens get every drawn pixel instead of a stretched 1x frame.
        painter.drawImage(0, 0, self._sprite())


SPRITE_CACHE_SIZE = 64  # more than any one clip draws
HIT_MARGIN_PX = 3  # grab area extends this far beyond her outline


def _mirrored(image: QImage) -> QImage:
    flipped = image.flipped(Qt.Orientation.Horizontal)
    flipped.setDevicePixelRatio(image.devicePixelRatio())
    return flipped


def silhouette_region(sprite: QImage, margin: int = HIT_MARGIN_PX) -> QRegion:
    """Window shape that follows her outline, grown by `margin` points.

    Without it the whole 192x256 frame (mostly transparent) takes clicks,
    which at Full size is a large invisible box around her. Window masks are
    in logical points, so a 2x frame is reduced to its logical size first.
    """
    ratio = sprite.devicePixelRatio()
    if ratio > 1.0:
        sprite = sprite.scaled(
            max(round(sprite.width() / ratio), 1),
            max(round(sprite.height() / ratio), 1),
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        sprite.setDevicePixelRatio(1.0)
    region = QRegion(QBitmap.fromImage(sprite.createAlphaMask()))
    grown = QRegion(region)
    for dx in range(-margin, margin + 1, max(margin, 1)):
        for dy in range(-margin, margin + 1, max(margin, 1)):
            grown = grown.united(region.translated(dx, dy))
    return grown


def pin_overlay_above_other_apps(widget: QWidget) -> None:
    """Keep the macOS panel on screen after another app, such as Brave, activates.

    Qt Tool windows are NSPanels. AppKit hides a panel when its app deactivates,
    and a panel without FullScreenAuxiliary stays behind on the previous Space.
    """
    if sys.platform != "darwin":
        return
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None or app.platformName() == "offscreen":
        return
    try:
        _pin_nswindow(widget)
    except (OSError, AttributeError, ValueError):
        if not getattr(pin_overlay_above_other_apps, "warned", False):
            pin_overlay_above_other_apps.warned = True
            _logger.warning("Could not pin the overlay above other apps", exc_info=True)


def _pin_nswindow(widget: QWidget) -> None:
    from ctypes import CFUNCTYPE, c_bool, c_long, c_ulong, c_void_p

    view_id = int(widget.winId())
    if view_id == 0:
        return
    objc = macos_runtime()
    send = CFUNCTYPE(c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
    window = send(c_void_p(view_id), objc.sel_registerName(b"window"))
    if not window:
        return
    send_bool = CFUNCTYPE(None, c_void_p, c_void_p, c_bool)(("objc_msgSend", objc))
    send_bool(window, objc.sel_registerName(b"setHidesOnDeactivate:"), False)
    get_ulong = CFUNCTYPE(c_ulong, c_void_p, c_void_p)(("objc_msgSend", objc))
    set_ulong = CFUNCTYPE(None, c_void_p, c_void_p, c_ulong)(("objc_msgSend", objc))
    behavior = get_ulong(window, objc.sel_registerName(b"collectionBehavior"))
    behavior = (behavior & ~MOVE_TO_ACTIVE_SPACE) | OVERLAY_COLLECTION_BEHAVIOR
    set_ulong(window, objc.sel_registerName(b"setCollectionBehavior:"), behavior)
    get_long = CFUNCTYPE(c_long, c_void_p, c_void_p)(("objc_msgSend", objc))
    set_long = CFUNCTYPE(None, c_void_p, c_void_p, c_long)(("objc_msgSend", objc))
    if get_long(window, objc.sel_registerName(b"level")) < FLOATING_WINDOW_LEVEL:
        set_long(window, objc.sel_registerName(b"setLevel:"), FLOATING_WINDOW_LEVEL)
    send(window, objc.sel_registerName(b"orderFrontRegardless"))


def apply_click_through(widget: QWidget) -> None:
    """Native click-through where Qt's window flag alone is not enough."""
    if sys.platform != "win32":
        return
    _set_windows_exstyle(widget, add_transparent=True)


def clear_click_through(widget: QWidget) -> None:
    if sys.platform != "win32":
        return
    _set_windows_exstyle(widget, add_transparent=False)


def _set_windows_exstyle(widget: QWidget, *, add_transparent: bool) -> None:
    import ctypes

    hwnd = int(widget.winId())
    user32 = ctypes.windll.user32
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        get_long = user32.GetWindowLongPtrW
        set_long = user32.SetWindowLongPtrW
    else:
        get_long = user32.GetWindowLongW
        set_long = user32.SetWindowLongW
    style = get_long(hwnd, _GWL_EXSTYLE)
    if add_transparent:
        style |= _WS_EX_LAYERED | _WS_EX_TRANSPARENT | _WS_EX_TOOLWINDOW
    else:
        style &= ~_WS_EX_TRANSPARENT
    set_long(hwnd, _GWL_EXSTYLE, style)
