"""The menu on macOS and Windows, drawn by the app: her ink portrait over a few rows."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import sys
import time

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QImage, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QApplication, QBoxLayout, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from app.character.animation import skin_catalog_path
from app.config.settings import MAX_SPRITE_SCALE, MIN_SPRITE_SCALE
from app.rendering.icons import APP_ICON_PATH

FRAMES = skin_catalog_path("susato-chibi").parent / "frames"


@dataclass(frozen=True)
class Motion:
    label: str
    play: str  # idle variant, or "walk"
    picture: str


MOTIONS = (
    Motion("Walk", "walk", "walk_right/cream/023.webp"),
    Motion("Sit down", "sit", "idle/seiza/100.webp"),
    Motion("Drink tea", "tea", "idle/tea/140.webp"),
    Motion("Read", "reading", "thinking/reading/060.webp"),
    Motion("Think", "think", "thinking/chin/120.webp"),
    Motion("Sleepy", "yawn", "idle/yawn/071.webp"),
    Motion("Yawn", "bigyawn", "idle/bigyawn/065.webp"),
    Motion("Smile", "happy", "idle/happy/060.webp"),
    Motion("Giggle", "giggle", "idle/giggle/068.webp"),
    Motion("Delighted", "delighted", "idle/delighted/045.webp"),
    Motion("Determined", "determined", "idle/determined/060.webp"),
    Motion("Surprised", "surprised", "idle/surprised/045.webp"),
    Motion("Worried", "concern", "failed/concern/085.webp"),
)

TEA_CHOICES = (
    (0, "Off"),
    (25, "25 min, then 5 min tea"),
    (50, "50 min, then 10 min tea"),
    (60, "Tea every hour"),
    (120, "Tea every 2 hours"),
)

PAPER, INK = "#fdfdfd", "#111111"
WIDTH = 240
PORTRAIT_HEIGHT = 216
COLUMNS = 5
GAP = 6
TILE_COLOR = "#f0eeef"
CORNER = 12
REOPEN_GUARD_S = 0.25


def _font(pixels: int, weight: QFont.Weight = QFont.Weight.Normal, family: str | None = None) -> QFont:
    font = QFont(family) if family else QFont()
    font.setPixelSize(pixels)
    font.setWeight(weight)
    return font


def _faded(color: str, alpha: float) -> QColor:
    result = QColor(color)
    result.setAlphaF(alpha)
    return result


def _picture(path, crop: QRect | None, size: QSize) -> QPixmap:
    """Loaded at twice ``size`` for Retina."""
    image = QImage(str(path))
    if image.isNull():
        return QPixmap()
    if crop is not None:
        image = image.copy(crop)
    pixmap = QPixmap.fromImage(
        image.scaled(size * 2, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    )
    pixmap.setDevicePixelRatio(2.0)
    return pixmap


def _portrait() -> QPixmap:
    """The ink drawing alone: the app icon's rounded card would show as a faint frame."""
    drawing = _picture(APP_ICON_PATH, None, QSize(WIDTH, WIDTH)).toImage()
    drawing = drawing.convertToFormat(QImage.Format.Format_ARGB32)
    paper = QColor(PAPER).rgba()
    for y in range(drawing.height()):
        for x in range(drawing.width()):
            color = drawing.pixelColor(x, y)
            if color.alpha() < 250 or color.lightness() > 236:
                drawing.setPixel(x, y, paper)
    return QPixmap.fromImage(drawing)


class _Button(QAbstractButton):
    def __init__(self, text: str, on_click: Callable[[], None]) -> None:
        super().__init__()
        self.setText(text)
        self.setAccessibleName(text)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.clicked.connect(lambda _checked=False: on_click())

    def painter(self) -> QPainter:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(1.0 if self.isEnabled() else 0.4)
        painter.setFont(self.font())
        return painter

    def highlighted(self) -> bool:
        return self.isEnabled() and (self.underMouse() or self.hasFocus())

    def paint_highlight(self, painter: QPainter) -> None:
        if self.highlighted():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_faded(INK, 0.1))
            painter.drawRoundedRect(QRectF(self.rect()), 6, 6)


class _Row(_Button):
    """A line of text, optionally with a switch, a tick or an arrow to what it opens."""

    def __init__(self, text, on_click, *, switch=False, arrow=False, beside=False, tick=False) -> None:
        super().__init__(text, on_click)
        self.switch, self.arrow, self.beside, self.tick = switch, arrow, beside, tick
        self.note = ""
        self.setCheckable(switch or arrow or tick)
        self.setFont(_font(14))
        self.setFixedHeight(32)

    def sizeHint(self) -> QSize:
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 20, self.height())

    def paintEvent(self, _event) -> None:
        painter = self.painter()
        self.paint_highlight(painter)
        area = self.rect().adjusted(24 if self.tick else 10, 0, -10, 0)
        painter.setPen(QColor(INK))
        painter.drawText(area, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.text())
        middle = self.height() / 2
        if self.note:
            painter.setPen(_faded(INK, 0.6))
            beside = area.adjusted(0, 0, -18 if self.arrow else 0, 0)
            painter.drawText(beside, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self.note)
        if self.tick and self.isChecked():
            painter.setPen(QPen(QColor(INK), 1.6, c=Qt.PenCapStyle.RoundCap, j=Qt.PenJoinStyle.RoundJoin))
            x = area.right() - 8
            painter.drawPolyline([QPointF(x + dx, middle + dy) for dx, dy in ((-4, 0), (-1, 3), (5, -4))])
        if self.arrow:
            painter.setPen(QPen(QColor(INK), 1.6, c=Qt.PenCapStyle.RoundCap, j=Qt.PenJoinStyle.RoundJoin))
            x = area.right() - 6
            points = ((-4, -2), (0, 2), (4, -2)) if self.isChecked() and not self.beside else ((-2, -4), (2, 0), (-2, 4))
            painter.drawPolyline([QPointF(x + dx, middle + dy) for dx, dy in points])
        if self.switch:
            track = QRectF(area.right() - 29, middle - 9, 30, 18)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(INK) if self.isChecked() else _faded(INK, 0.28))
            painter.drawRoundedRect(track, 9, 9)
            painter.setBrush(QColor("white"))
            painter.drawEllipse(QRectF(track.x() + (14 if self.isChecked() else 2), track.y() + 2, 14, 14))


class _Tile(_Button):
    """A motion, shown as a small drawing of it."""

    def __init__(self, motion: Motion, on_click) -> None:
        super().__init__(motion.label, on_click)
        self.setFont(_font(11))
        self.setFixedSize(72, 78)
        self._pixmap = _picture(FRAMES / motion.picture, QRect(40, 60, 304, 452), QSize(68, 54))

    def paintEvent(self, _event) -> None:
        painter = self.painter()
        painter.setPen(QPen(QColor(INK), 1.5) if self.highlighted() else Qt.PenStyle.NoPen)
        painter.setBrush(QColor(TILE_COLOR))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 7, 7)
        width = self._pixmap.deviceIndependentSize().width()
        painter.drawPixmap(QPointF((self.width() - width) / 2, 5), self._pixmap)
        painter.setPen(QColor(INK))
        painter.drawText(QRect(0, 60, self.width(), 16), Qt.AlignmentFlag.AlignCenter, self.text())


class _Line(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(9)

    def paintEvent(self, _event) -> None:
        QPainter(self).fillRect(QRect(10, 4, self.width() - 20, 1), _faded(INK, 0.16))


class MenuPanel(QWidget):
    def __init__(self, callbacks, on_about: Callable[[], None]) -> None:
        super().__init__(None, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.callbacks = callbacks
        self._on_about = on_about
        self._content: QWidget | None = None
        self._portrait = QPixmap()
        self._portrait_shown = True
        self._hidden_at = 0.0
        self._left_first = False
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.setSizeConstraint(QHBoxLayout.SizeConstraint.SetFixedSize)
        QApplication.instance().focusWindowChanged.connect(self._on_focus_window)

    # ------------------------------------------------------------ building

    def refresh(self) -> None:
        """Match the app's state."""
        if self._content is None:
            return  # nothing is built until the menu is first opened
        shown = self.callbacks.show_enabled()
        self._show.setChecked(shown)
        self._show.setEnabled(self.callbacks.can_hide())
        until = self.callbacks.hidden_until()
        self._hide_hour.note = f"until {until}" if until else ""
        self._hide_hour.setEnabled(shown)
        self._compact.setChecked(self.callbacks.current_scale() == MIN_SPRITE_SCALE)
        self._login.setChecked(self.callbacks.login_enabled())
        self._login.setEnabled(self.callbacks.login_available())
        every = self.callbacks.tea_break()
        self._tea.note = self.callbacks.tea_note()
        for minutes, row in self._tea_rows.items():
            row.setChecked(minutes == every)
        for row in (self._hide_hour, self._tea):
            row.update()
        for tile in self._tiles:
            tile.setEnabled(shown)

    def build(self) -> None:
        if self._content is None:
            self._build()
        self.refresh()

    def button(self, text: str) -> QAbstractButton:
        return next(b for b in self.findChildren(QAbstractButton) if b.text() == text)

    def _build(self) -> None:
        self._portrait = _portrait()
        self._content = QWidget()
        self._content.setFixedWidth(WIDTH)
        column = QVBoxLayout(self._content)
        column.setContentsMargins(6, PORTRAIT_HEIGHT, 6, 6)
        column.setSpacing(0)
        self._show = _Row("Show companion", lambda: self.callbacks.set_show(self._show.isChecked()), switch=True)
        self._compact = _Row("Half size", self._toggle_compact, switch=True)
        self._hide_hour = _Row("Hide 1 hour", lambda: self._leave(self.callbacks.hide_for_hour))
        self._login = _Row("Start at login", lambda: self.callbacks.set_login(self._login.isChecked()), switch=True)
        self._tea_list = self._build_tea()
        self._tea = _Row("Tea break", lambda: self._unfold(self._tea), arrow=True)
        self._pictures = self._build_pictures()
        self._motions = _Row("Motions", lambda: self._unfold(self._motions), arrow=True, beside=True)
        about = _Row("About", lambda: self._leave(self._on_about))
        leave = _Row("Quit", lambda: self._leave(self.callbacks.quit_app))
        # Whether she is there, what she does, how she is set up, the app itself.
        for group in (
            (self._show, self._hide_hour),
            (self._motions, self._tea, self._tea_list),
            (self._compact, self._login),
            (about, leave),
        ):
            if group[0] is not self._show:
                column.addWidget(_Line())
            for row in group:
                column.addWidget(row)
        self.layout().addWidget(self._content, alignment=Qt.AlignmentFlag.AlignTop)
        self._side = QWidget()
        side = QVBoxLayout(self._side)
        side.setSpacing(0)
        side.addWidget(self._pictures)
        self._side.hide()
        self.layout().addWidget(self._side, alignment=Qt.AlignmentFlag.AlignTop)

    def _build_tea(self) -> QWidget:
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self._tea_rows: dict[int, _Row] = {}
        for minutes, label in TEA_CHOICES:
            row = _Row(label, lambda m=minutes: self._pick_tea(m), tick=True)
            self._tea_rows[minutes] = row
            column.addWidget(row)
        holder.hide()
        return holder

    def _build_pictures(self) -> QWidget:
        holder = QWidget()
        grid = QGridLayout(holder)
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(2)
        self._tiles: list[_Tile] = []
        for index, motion in enumerate(MOTIONS):
            def on_click(play=motion.play) -> None:
                self._leave(lambda: self.callbacks.play_motion(play))

            tile = _Tile(motion, on_click)
            self._tiles.append(tile)
            row, place = divmod(index, COLUMNS)
            in_row = min(COLUMNS, len(MOTIONS) - row * COLUMNS)
            grid.addWidget(tile, row, place + (COLUMNS - in_row) // 2)
        return holder

    # ------------------------------------------------------------ actions

    def _unfold(self, opened: _Row) -> None:
        """One at a time: tea unfolds below its row, the motions open beside the menu."""
        corner = self._content.mapToGlobal(QPoint(0, 0))
        for row, section in ((self._tea, self._tea_list), (self._motions, self._side)):
            if row is not opened:
                row.setChecked(False)
            section.setVisible(row.isChecked())
        if self.isVisible():
            self._fit(corner)

    def _pick_tea(self, minutes: int) -> None:
        self.callbacks.set_tea_break(minutes)
        self.refresh()

    def _toggle_compact(self) -> None:
        self.callbacks.set_scale(MIN_SPRITE_SCALE if self._compact.isChecked() else MAX_SPRITE_SCALE)

    def _leave(self, action: Callable[[], None]) -> None:
        self.hide()
        action()

    # ------------------------------------------------------------ window

    def popup(self, position: QPoint, *, left_first: bool = False) -> None:
        # Clicking the menu-bar icon closes the popup first; do not reopen it.
        if self.isVisible() or time.monotonic() - self._hidden_at < REOPEN_GUARD_S:
            self.hide()
            return
        self.build()
        self._left_first = left_first
        self._motions.setChecked(False)
        self._side.hide()
        self._fit(position - QPoint(WIDTH // 2, 0))
        self.show()
        if sys.platform == "win32":
            # Windows tells a popup about clicks in other apps only while it is the active window.
            self.activateWindow()

    def _on_focus_window(self, window: object) -> None:
        if sys.platform == "win32" and window is None and self.isVisible():
            self.hide()

    def popup_beside(self, her: QRect) -> None:
        screen = (QApplication.screenAt(her.center()) or QApplication.primaryScreen()).availableGeometry()
        x = her.right() + 8
        left = x + WIDTH + 8 > screen.right()
        if left:
            x = her.left() - WIDTH - 8
        self.popup(QPoint(x + WIDTH // 2, her.top()), left_first=left)

    def _fit(self, corner: QPoint) -> None:
        """Move the menu's top-left to ``corner``, or as near as the screen allows."""
        middle = corner + QPoint(WIDTH // 2, 0)
        screen = (QApplication.screenAt(middle) or QApplication.primaryScreen()).availableGeometry()
        self._show_portrait(True)
        if self._content.height() > screen.height() - 12:
            self._show_portrait(False)  # a short screen: Quit matters more than the drawing
        x = min(max(corner.x(), screen.left() + 8), screen.right() - WIDTH - 8)
        if not self._side.isHidden():
            x = self._place_beside(x, screen)
        y = min(max(corner.y(), screen.top() + 4), screen.bottom() - self.height() - 8)
        self.move(x, max(y, screen.top() + 4))

    def _place_beside(self, x: int, screen: QRect) -> int:
        """Put the motions on the side with room, level with their row; returns the window's left edge."""
        extra = self._pictures.sizeHint().width() + GAP
        fits_left = x - extra >= screen.left() + 8
        fits_right = x + WIDTH + extra <= screen.right() - 8
        left = fits_left and (self._left_first or not fits_right)
        direction = QBoxLayout.Direction.RightToLeft if left else QBoxLayout.Direction.LeftToRight
        self.layout().setDirection(direction)
        top = min(self._motions.y(), self._content.height() - self._pictures.sizeHint().height())
        self._side.layout().setContentsMargins(0 if left else GAP, max(0, top), GAP if left else 0, 0)
        self._settle()
        return x - extra if left else min(x, screen.right() - self.width() - 8)

    def _show_portrait(self, shown: bool) -> None:
        self._portrait_shown = shown
        margins = self._content.layout().contentsMargins()
        margins.setTop(PORTRAIT_HEIGHT if shown else 6)
        self._content.layout().setContentsMargins(margins)
        self._settle()

    def _settle(self) -> None:
        for widget in (self._pictures, self._content, self._side, self):
            widget.layout().activate()
        self.adjustSize()

    def _cards(self) -> list[QRect]:
        cards = [self._content.geometry()]
        if not self._side.isHidden():
            cards.append(self._pictures.geometry().translated(self._side.pos()))
        return cards

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not any(card.contains(event.position().toPoint()) for card in self._cards()):
            self.hide()  # the clear space around the cards counts as outside

    def hideEvent(self, event: QEvent) -> None:
        self._hidden_at = time.monotonic()
        super().hideEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            return
        super().keyPressEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        menu, *beside = self._cards()
        for card in beside:
            path = QPainterPath()
            path.addRoundedRect(QRectF(card), CORNER, CORNER)
            painter.fillPath(path, QColor(PAPER))
        painter.translate(menu.topLeft())
        panel = QPainterPath()
        panel.addRoundedRect(QRectF(0, 0, menu.width(), menu.height()), CORNER, CORNER)
        painter.fillPath(panel, QColor(PAPER))
        painter.setClipPath(panel)
        if self._portrait_shown:
            bottom = PORTRAIT_HEIGHT - 6
            painter.drawPixmap(QPointF(0, 0), self._portrait, QRectF(0, 20, WIDTH * 2, bottom * 2))
            painter.fillRect(QRect(0, bottom, WIDTH, 1), _faded(INK, 0.16))
