from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import hashlib
import json
import logging
import math
import os
import random
import sys
import time

from PySide6.QtCore import QLockFile, QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QImage
from PySide6.QtWidgets import QApplication

from app.character.animation import AnimationCatalog, AnimationClip, AnimationPlayer, available_skins, skin_catalog_path
from app.config.persist import persist_position, persist_scale, persist_show_enabled, persist_skin, persist_tea_break
from app.config.settings import STATE_DIR, Settings, clamp_sprite_scale, load_settings
from app.companion.wander import IdleWander, ScreenBounds
from app.platform.activity import hold_animation_activity
from app.platform.frontmost import macos_runtime
from app.platform.login import login_available, login_enabled, set_login
from app.rendering.icons import load_app_icon, load_menu_bar_icon
from app.rendering.overlay import OverlayWindow
from app.rendering.placement import (
    SCREEN_EDGE_MARGIN,
    anchor_from_top_left,
    clamp_top_left,
    corner_position,
    top_left_from_anchor,
)
from app.rendering.sprite_renderer import apply_chroma_key, frame_display_scale, image_display_size, scale_frame
from app.rendering.tray import TrayCallbacks, assign_tray_menu, install_tray, open_menu_beside

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_NAME = "Susato Desktop Companion"
TICK_MS = 16
IDLE_TICK_MS = 100
IDLE = "idle"
WALK = "walk"
FOCUS_POLL_MS = 500
IDLE_VARIANT_REROLL_S = 22.0
# Gap (s) between random one-shot moments (user asked for them often).
MOMENT_GAP_S = (12.0, 25.0)
# Decoded frames kept: at Compact size all of standing fits, so it is unpacked
# once instead of on every frame; at Full size the last 95 frames do.
FRAME_CACHE_BYTES = 75_000_000
SMALL_FRAME_BYTES = 200_000
GREETING_SMILE_S = 3.0
HIDE_HOUR_S = 3600.0
TEA_BREAK_S = 60.0
TEA_POSES = ("tea", "sit")
# Minutes of work -> minutes of tea. She waits for a click before the tea and
# before the next round; the longer choices are only a reminder to rest.
FOCUS_TEA = {25: 5, 50: 10}
# How often she picks each while you work, and the shorter rest in between.
WORK_MOMENTS = {"reading": 8, "think": 5, "sit": 3, "yawn": 1, "bigyawn": 1, "concern": 1}
WORK_GAP_S = (4.0, 9.0)
POSE_GAP_S = 3.0
WORK, TIME_UP, TEA, READY = "work", "time up", "tea", "ready"
WAITING_POSES = {TIME_UP: ("surprised", "delighted"), READY: ("determined",)}
PID_PATH = STATE_DIR / "pet.pid"
logger = logging.getLogger("desktop_companion")


def placeholder_image() -> QImage:
    image = QImage(16, 32, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    body = QColor(70, 160, 210, 255)
    for y in range(6, 32):
        for x in range(4, 12):
            image.setPixelColor(x, y, body)
    return image


class Companion:
    """Desktop companion: click-through overlay, drag her anywhere."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.catalog = AnimationCatalog.load(skin_catalog_path(self.settings.skin))
        self.player = AnimationPlayer(self.catalog)
        self.overlay = OverlayWindow(self.settings)
        self._images: dict[Path, QImage] = {}
        # Loops repeat drawings under new file names; share one decoded copy.
        self._images_by_content: dict[bytes, QImage] = {}
        self._cached_clip: AnimationClip | None = None
        rest = self.catalog.rest_variant(IDLE)
        self._standing_clip = next((c for c in self.catalog.variants_for(IDLE) if c.variant == rest), None)
        self._placeholder = placeholder_image()
        # Start in the rest pose (cream); happy has a drawn entry of its own.
        self.player.play(IDLE, variant=self.catalog.rest_variant(IDLE))
        # Show companion is the only visibility switch. Off hides her on every app.
        self._show_enabled = self.settings.show_enabled
        # Wall clock, so an hour still means an hour if the computer sleeps.
        self._hidden_until: float | None = None
        if self.settings.pos_x is not None and self.settings.pos_y is not None:
            # Settings historically stored window top-left; convert to feet anchor.
            width, height = self._sprite_size()
            self._anchor: tuple[int, int] | None = anchor_from_top_left(
                self.settings.pos_x,
                self.settings.pos_y,
                width,
                height,
            )
        else:
            self._anchor = None
        self._wander: IdleWander | None = None
        if self._anchor is not None:
            self._wander = IdleWander.at(float(self._anchor[0]), float(self._anchor[1]))
        # Set before anything can call apply_settings (the off-screen snap below
        # saves settings); the real tray is installed at the end of __init__.
        self.tray = None
        self._snap_anchor_onto_visible_screen()
        self._idle_reroll_cd = IDLE_VARIANT_REROLL_S
        self._moment_rng = random.Random()
        self._idle_moment_cd = self._moment_rng.uniform(*MOMENT_GAP_S)
        self._last_moment: str | None = None
        # Motion on its way in: she first stops walking or finishes the clip she is in.
        self._requested: str | None = None
        self._smile_left = 0.0
        self._tea_wait = self.settings.tea_break_minutes * 60.0
        self._tea_left = 0.0
        self._tea_phase = WORK
        self._tea_poses = 0
        self._pose_gap = 0.0
        self._menu = None
        self._fps = 0.0
        self._fps_frames = 0
        self._fps_started = time.monotonic()
        self._last_tick = time.monotonic()
        self._runtime_key: tuple | None = None
        self._runtime_written = 0.0
        self.icon = self._build_icon()
        self.overlay.position_changed.connect(self._on_position_changed)
        self.overlay.clicked.connect(self.greet)
        self.overlay.menu_requested.connect(self.open_menu)
        self.overlay.set_move_mode(True)
        self._frame_timer = QTimer()
        # Precise: the default coarse timer may fire up to 5% late, so 30-50 ms
        # frames would land on uneven ticks and the motion would judder.
        self._frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._frame_timer.timeout.connect(self.tick)
        self._frame_timer.setInterval(TICK_MS)
        self._focus_timer = QTimer()
        self._focus_timer.timeout.connect(self.poll_focus)
        self._focus_timer.start(FOCUS_POLL_MS)
        self.poll_focus()
        bar_icon = load_menu_bar_icon(fallback=self._placeholder)
        self.tray = install_tray(self.overlay, self._tray_callbacks(), bar_icon, APP_NAME)

    def poll_focus(self) -> None:
        # Which app is in front does not matter.
        if self._hidden_until is not None and time.time() >= self._hidden_until:
            self._hidden_until = None
        visible = self.is_shown()
        if visible:
            # Always show (not only on transition) so a Tool window recovers
            # after Spaces / full-screen changes on macOS.
            self.overlay.apply_visibility(True)
            hold_animation_activity(True)
            if not self._frame_timer.isActive():
                self._last_tick = time.monotonic()
                self._frame_timer.start(TICK_MS)
                self.tick()
            else:
                self._present()
        else:
            self.overlay.apply_visibility(False)
            hold_animation_activity(False)
            self._frame_timer.stop()
            self._write_runtime_state()

    def tick(self) -> None:
        now = time.monotonic()
        # Avoid a jump after a suspended event loop; reset this clock on show.
        dt = min(max(now - self._last_tick, 0.0), 0.25)
        self._last_tick = now
        if self.overlay.is_dragging():
            self._play_drag_walk()
        else:
            self._tick_tea(dt)
            self._tick_idle(dt)
        self.player.update(dt, self.settings.animation_speed_multiplier)
        self._frame_timer.setInterval(self._next_tick_ms())
        # Size and position changes can undo macOS Tool-window hide().
        if self.overlay.isVisible() or self.overlay.is_dragging():
            self._present()
        self._count_frame()
        self._write_runtime_state()

    def _next_tick_ms(self) -> int:
        """Standing idle only needs a tick when the drawn frame changes."""
        if self.player.current_name != IDLE or self.overlay.is_dragging():
            return TICK_MS
        wait = self.player.seconds_to_next_frame()
        if wait is None:
            return IDLE_TICK_MS
        speed = max(self.settings.animation_speed_multiplier, 0.01)
        return min(max(math.ceil(wait * 1000 / speed), TICK_MS), IDLE_TICK_MS)

    def _present(self) -> None:
        image, mirror = self._current_image()
        lines = self._debug_lines() if self.settings.debug else []
        self.overlay.set_frame(image, mirror, lines)
        self._place_window(image)

    def _play_drag_walk(self) -> None:
        dx = self.overlay.drag_dx()
        # Same facing rule as wander: the master faces right, so walk_right
        # (unmirrored) is for moving right and walk_left (mirror) for left.
        if dx >= 2:
            self.player.play("walk_right")
        elif dx <= -2:
            self.player.play("walk_left")
        else:
            self.player.play(IDLE, freeze=True)
        self.overlay.clear_drag_dx()
        # Keep feet on-screen while dragging.
        self._sync_anchor_from_overlay()
        self._clamp_overlay_to_screen()

    def _screen_tuple(self, point: QPoint | None = None) -> tuple[int, int, int, int]:
        if point is None and self._anchor is not None:
            point = QPoint(self._anchor[0], self._anchor[1] - 1)
        target = QApplication.screenAt(point) if point is not None else None
        screen = (target or QApplication.primaryScreen()).availableGeometry()
        return (screen.x(), screen.y(), screen.width(), screen.height())

    def _home_screen_tuple(self) -> tuple[int, int, int, int]:
        """Screen for wander bounds — pinned to home so strolls cannot leak to another display."""
        if self._wander is not None:
            point = QPoint(int(self._wander.home_x), int(self._wander.home_y) - 1)
            return self._screen_tuple(point)
        return self._screen_tuple()

    def _snap_anchor_onto_visible_screen(self) -> None:
        """If saved feet sit on no connected display, fall back to primary corner park."""
        if self._anchor is None:
            return
        if QApplication.primaryScreen() is None:
            return
        ax, ay = self._anchor
        if QApplication.screenAt(QPoint(int(ax), int(ay) - 1)) is not None:
            return
        self._anchor = None
        self._wander = None
        self.apply_settings(pos_x=None, pos_y=None)
        logger.info("Free position was on a disconnected display; using corner park")

    def _sprite_size(self, image: QImage | None = None) -> tuple[int, int]:
        scale = self.settings.sprite_scale
        if image is None or image.isNull():
            image, _mirror = self._current_image()
        if image is not None and not image.isNull():
            width, height = image_display_size(image, scale)
            return width, height + self.overlay.hud_height
        return max(self.overlay.width(), 1), max(self.overlay.height(), 1)

    def _feet_bounds(self, width: int, height: int) -> ScreenBounds:
        screen_x, screen_y, screen_w, screen_h = self._home_screen_tuple()
        margin = SCREEN_EDGE_MARGIN
        half_w = width // 2
        return ScreenBounds(
            min_x=float(screen_x + margin + half_w),
            min_y=float(screen_y + margin + height),
            max_x=float(screen_x + screen_w - margin - (width - half_w)),
            max_y=float(screen_y + screen_h - margin),
        )

    def _sync_anchor_from_overlay(self) -> None:
        width, height = self._sprite_size()
        self._anchor = anchor_from_top_left(
            self.overlay.x(),
            self.overlay.y(),
            width,
            height,
        )

    def _clamp_overlay_to_screen(self) -> None:
        width, height = self._sprite_size()
        left, top = clamp_top_left(
            self._screen_tuple(self.overlay.frameGeometry().center()),
            width,
            height,
            self.overlay.x(),
            self.overlay.y(),
        )
        if (left, top) != (self.overlay.x(), self.overlay.y()):
            self.overlay.move(left, top)
            self._sync_anchor_from_overlay()

    def _ensure_wander(self) -> IdleWander | None:
        if self._wander is not None:
            return self._wander
        if self._anchor is None:
            return None
        self._wander = IdleWander.at(float(self._anchor[0]), float(self._anchor[1]))
        return self._wander

    def _maybe_reroll_idle_variant(self, dt: float) -> None:
        """Cream vs happy must re-roll; otherwise play(IDLE) sticks on the first pick."""
        self._idle_reroll_cd = max(0.0, self._idle_reroll_cd - dt)
        if self._idle_reroll_cd > 0:
            return
        self._idle_reroll_cd = IDLE_VARIANT_REROLL_S
        self.player.play(IDLE, reroll=True)

    def _maybe_start_moment(self, dt: float) -> None:
        """Every so often play one random moment once; never the same twice in a row."""
        self._idle_moment_cd = max(0.0, self._idle_moment_cd - dt)
        if self._idle_moment_cd > 0:
            return
        focus = self.settings.tea_break_minutes in FOCUS_TEA
        self._idle_moment_cd = self._moment_rng.uniform(*(WORK_GAP_S if focus else MOMENT_GAP_S))
        moments = self.catalog.moments_for(IDLE)
        if focus:
            moments = [m for m in moments if m in WORK_MOMENTS]
        elif self.settings.tea_break_minutes:
            # Tea then only ever means a break.
            moments = [m for m in moments if m != "tea"]
        if not moments:
            return
        choices = [m for m in moments if m != self._last_moment] or moments
        weights = [WORK_MOMENTS[m] if focus else 1 for m in choices]
        moment = self._moment_rng.choices(choices, weights)[0]
        self._last_moment = moment
        self._requested = moment

    def _write_runtime_state(self) -> None:
        """Tiny status mirror so we can diagnose a stuck clip without attaching.

        Written when something in it changes, else at most once a second (it
        used to be rewritten on every 16 ms tick).
        """
        clip = self.player.current_clip
        payload = {
            "clip": None if clip is None else clip.name,
            "variant": None if clip is None else clip.variant,
            "moment": clip.variant if clip is not None and clip.once else None,
            "show": self.is_shown(),
        }
        key = tuple(payload.values())
        now = time.monotonic()
        if key == self._runtime_key and now - self._runtime_written < 1.0:
            return
        self._runtime_key = key
        self._runtime_written = now
        payload["fps"] = round(self._fps, 1)
        payload["updated_at"] = time.time()
        path = self.settings.state_dir / "runtime.json"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(payload), encoding="utf-8")
            temp.replace(path)
        except OSError:
            pass

    def _tick_idle(self, dt: float) -> None:
        """Stroll now and then; between strolls breathe, smile, or play a moment."""
        if self._requested is not None:
            self._start_requested()
            return
        if self.player.in_moment:
            # Let the moment (and its drawn exit) finish in place.
            return
        if self._smile_left > 0:
            self._smile_left = max(0.0, self._smile_left - dt)
            if self._smile_left == 0:
                self._requested = self.catalog.rest_variant(IDLE)
            return
        if self._tea_phase != WORK:
            return
        self._tick_wander(dt)
        if self._wander is not None and self._wander._target_x is not None:
            return
        self._maybe_reroll_idle_variant(dt)
        self._maybe_start_moment(dt)

    def _start_requested(self) -> None:
        if self._wander is not None:
            self._wander.stop()
        # Asked every tick: a plain idle request would cancel the exit in between.
        self.player.play(IDLE, variant=self._requested)
        clip = self.player.current_clip
        if clip is None or (clip.variant == self._requested and not self.player.in_transition):
            self._requested = None

    def _tick_tea(self, dt: float) -> None:
        """Count time on screen and act out where the round is: work, time up, tea, ready."""
        minutes = self.settings.tea_break_minutes
        if not minutes:
            return
        focus = minutes in FOCUS_TEA
        if self._tea_phase == WORK:
            self._tea_wait -= dt
            if self._tea_wait <= 0:
                self._tea_wait = minutes * 60.0
                if focus:
                    self._wait_for_click(TIME_UP)
                else:
                    self._start_tea(TEA_BREAK_S)
            return
        if self._tea_phase == TEA:
            self._tea_left = max(0.0, self._tea_left - dt)
            if self._tea_left == 0:
                if focus:
                    self._wait_for_click(READY)
                else:
                    self._tea_phase = WORK
                return
        if self._requested or self._smile_left > 0 or self.player.in_moment:
            self._pose_gap = POSE_GAP_S if focus else 0.0
            return
        self._pose_gap -= dt
        if self._pose_gap > 0:
            return
        if self._tea_phase in WAITING_POSES:
            self._requested = self._moment_rng.choice(WAITING_POSES[self._tea_phase])
        else:
            poses = TEA_POSES[:1] if focus else TEA_POSES
            self._requested = poses[self._tea_poses % len(poses)]
            self._tea_poses += 1

    def _wait_for_click(self, phase: str) -> None:
        self._tea_phase = phase
        # At once: a book or a cup may otherwise keep her for a minute.
        self._smile_left = 0.0
        self._requested = self._moment_rng.choice(WAITING_POSES[phase])

    def _start_tea(self, seconds: float) -> None:
        self._tea_phase = TEA
        self._tea_left = seconds
        self._pose_gap = 0.0

    def tea_note(self) -> str:
        """Where the round is, for the menu."""
        minutes = self.settings.tea_break_minutes
        if minutes not in FOCUS_TEA:
            return {0: "Off", 60: "1 hour", 120: "2 hours"}.get(minutes, f"{minutes} min")
        if self._tea_phase == WORK:
            return f"{math.ceil(self._tea_wait / 60)} min left"
        if self._tea_phase == TEA:
            return f"Tea, {math.ceil(self._tea_left / 60)} min"
        return "Click her"

    def set_tea_break(self, minutes: int) -> None:
        self._tea_wait = minutes * 60.0
        self._tea_left = 0.0
        self._tea_phase = WORK
        self.apply_settings(tea_break_minutes=minutes)
        try:
            persist_tea_break(minutes)
        except OSError:
            logger.warning("Could not persist the tea break")

    def greet(self) -> None:
        """A click: she smiles for a moment, or goes on with the round if she is waiting."""
        if self._tea_phase == TIME_UP:
            self._start_tea(FOCUS_TEA[self.settings.tea_break_minutes] * 60.0)
            self.play_motion("tea")
            return
        if self._tea_phase == READY:
            self._tea_phase = WORK
            self._requested = None
        if self._requested is not None or self._smile_left > 0:
            return
        self.play_motion("happy")
        self._smile_left = GREETING_SMILE_S

    def open_menu(self) -> None:
        self._menu = open_menu_beside(self.tray, self._tray_callbacks(), self.overlay)

    def play_motion(self, motion: str) -> None:
        """Play a motion picked in the menu now."""
        self._smile_left = 0.0
        self._idle_moment_cd = self._moment_rng.uniform(*MOMENT_GAP_S)
        self._idle_reroll_cd = IDLE_VARIANT_REROLL_S
        if motion == WALK:
            self._requested = None
            wander = self._ensure_wander()
            if wander is not None:
                wander._pause_left = 0.0
                if self.player.in_moment:
                    self._requested = self.catalog.rest_variant(IDLE)
        else:
            self._requested = motion
        if self.overlay.isVisible():
            self.tick()

    def _tick_wander(self, dt: float) -> None:
        # Wait until the companion has a real on-screen anchor (corner or saved pos).
        if self._anchor is None:
            self.player.play(IDLE)
            return
        wander = self._ensure_wander()
        if wander is None:
            self.player.play(IDLE)
            return
        width, height = self._sprite_size()
        wander.set_bounds(self._feet_bounds(width, height))
        ground_speed = self._walk_ground_speed()
        if ground_speed is not None:
            # Move at the pace her drawn stride pushes the ground, so the feet
            # do not slide.
            wander.speed = ground_speed
        # She stays put until she has eased out of her pose, or she would slide.
        held = wander._target_x is not None and self.player.in_transition
        pos, walk = wander.update(0.0 if held else dt)
        self._anchor = pos
        if walk is not None:
            self.player.play(walk)
        else:
            # Between strolls: breathe / sway on the idle loop.
            self.player.play(IDLE)

    def _walk_ground_speed(self) -> float | None:
        """Screen px/s matching the walk clip's stride at the current size."""
        clip = self.catalog.resolve("walk_right")
        speed = None if clip is None else clip.move_speed
        if not speed:
            return None
        multiplier = max(self.settings.animation_speed_multiplier, 0.01)
        return speed * frame_display_scale(self.settings.sprite_scale) * multiplier

    def _place_window(self, image: QImage) -> None:
        width, height = self._sprite_size(image)
        if self.overlay.is_dragging():
            self._clamp_overlay_to_screen()
            return
        if self._anchor is not None:
            left, top = top_left_from_anchor(
                self._anchor[0],
                self._anchor[1],
                width,
                height,
            )
            left, top = clamp_top_left(self._home_screen_tuple(), width, height, left, top)
            self.overlay.move(left, top)
            self._sync_anchor_from_overlay()
            return
        screen = self._screen_tuple()
        scale = self.settings.sprite_scale
        _sprite_width, sprite_height = image_display_size(image, scale)
        left, top = corner_position(
            screen,
            (width, sprite_height),
            self.settings.corner,
            self.settings.margin_x,
            self.settings.margin_y,
            scale,
        )
        top -= self.overlay.hud_height
        left, top = clamp_top_left(screen, width, height, left, top)
        self.overlay.move(left, top)
        self._sync_anchor_from_overlay()

    def _count_frame(self) -> None:
        self._fps_frames += 1
        elapsed = time.monotonic() - self._fps_started
        if elapsed >= 1.0:
            self._fps = self._fps_frames / elapsed
            self._fps_frames = 0
            self._fps_started = time.monotonic()

    def _load_frame(self, path: Path) -> QImage | None:
        if path not in self._images:
            held = sum(image.sizeInBytes() for image in self._images_by_content.values())
            if held >= FRAME_CACHE_BYTES:
                self._drop_frames()
            try:
                content = path.read_bytes()
            except OSError:
                content = b""
            digest = hashlib.md5(content, usedforsecurity=False).digest()
            if digest in self._images_by_content:
                self._images[path] = self._images_by_content[digest]
                return self._images[path]
            loaded = QImage.fromData(content)
            if loaded.isNull():
                logger.warning("Could not read frame %s", path)
                return None
            if self.catalog.chroma_key is not None:
                loaded = apply_chroma_key(loaded, self.catalog.chroma_key)
            # Premultiplied alpha composites cleanly on translucent macOS windows
            # (avoids light matte fringes around soft AI sprite edges).
            loaded = loaded.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            # 2x skins (384x512 frames) declare "pixel_ratio": 2 and show at
            # the same size as 1x, but sharp on Retina.
            loaded.setDevicePixelRatio(self.catalog.pixel_ratio)
            if self.catalog.pixel_ratio == 2.0 and frame_display_scale(self.settings.sprite_scale) == 0.5:
                loaded = scale_frame(loaded, self.settings.sprite_scale)
                loaded.setDevicePixelRatio(1.0)
            self._images[path] = self._images_by_content[digest] = loaded
        return self._images[path]

    def _forget_other_clips(self, clip: AnimationClip | None) -> None:
        """Keep only the current clip's frames, and at Compact size standing's."""
        if clip is self._cached_clip or clip is None:
            return
        self._cached_clip = clip
        self._drop_frames()

    def _drop_frames(self) -> None:
        # She stands between all other motions, so those frames are worth keeping
        # while they are small.
        standing = set() if self._standing_clip is None else set(self._standing_clip.frames)
        kept = {path: image for path, image in self._images.items()
                if path in standing and image.sizeInBytes() <= SMALL_FRAME_BYTES}
        if sum(image.sizeInBytes() for image in kept.values()) >= FRAME_CACHE_BYTES:
            kept = {}
        images = {id(image) for image in kept.values()}
        self._images = kept
        self._images_by_content = {
            digest: image for digest, image in self._images_by_content.items() if id(image) in images
        }
        self.overlay.forget_sprites()

    def _current_image(self) -> tuple[QImage, bool]:
        clip = self.player.current_clip
        self._forget_other_clips(clip)
        path = self.player.current_frame_path()
        image = self._load_frame(path) if path is not None else None
        if image is None:
            return self._placeholder, False
        return image, bool(clip is not None and clip.mirror)

    def _build_icon(self) -> QIcon:
        return load_app_icon(fallback=self._placeholder)

    def _debug_lines(self) -> list[str]:
        clip = self.player.current_clip
        return [
            f"skin {self.settings.skin}",
            f"clip {self.player.current_name}/{getattr(self.player.current_clip, 'variant', '?')} "
            f"frame {self.player.current_frame_index}",
            f"window {self.overlay.x()},{self.overlay.y()} corner {self.settings.corner}",
            f"fps {self._fps:.1f} anchor {'n/a' if clip is None else f'{clip.anchor.x:.2f},{clip.anchor.y:.2f}'}",
        ]

    def _tray_callbacks(self) -> TrayCallbacks:
        return TrayCallbacks(
            set_show=self.set_show_enabled,
            play_motion=self.play_motion,
            set_scale=self.set_scale,
            quit_app=self.quit_app,
            show_enabled=self.is_shown,
            current_scale=lambda: self.settings.sprite_scale,
            # Without a tray icon there would be no way to bring her back.
            can_hide=lambda: self.tray is not None,
            hide_for_hour=self.hide_for_hour,
            hidden_until=self.hidden_until,
            set_tea_break=self.set_tea_break,
            tea_break=lambda: self.settings.tea_break_minutes,
            tea_note=self.tea_note,
            set_login=self.set_login,
            login_enabled=login_enabled,
            login_available=login_available,
        )

    def apply_settings(self, **changes) -> None:
        if changes.get("sprite_scale", self.settings.sprite_scale) != self.settings.sprite_scale:
            self._images.clear()  # they were loaded for the old size
            self._images_by_content.clear()
            self.overlay.forget_sprites()
        self.settings = replace(self.settings, **changes)
        self.overlay.settings = self.settings
        self.overlay._click_through_wanted = self.settings.click_through
        if self.tray is not None:
            assign_tray_menu(self.tray, self._tray_callbacks(), self.overlay)

    def is_shown(self) -> bool:
        return self._show_enabled and self._hidden_until is None

    def hide_for_hour(self) -> None:
        self._hidden_until = time.time() + HIDE_HOUR_S
        self.poll_focus()

    def hidden_until(self) -> str:
        """Clock time she comes back, or empty."""
        if self._hidden_until is None:
            return ""
        return time.strftime("%H:%M", time.localtime(self._hidden_until))

    def set_login(self, enabled: bool) -> None:
        try:
            set_login(enabled)
        except OSError:
            logger.warning("Could not change Start at login")

    def set_show_enabled(self, enabled: bool) -> None:
        enabled = bool(enabled)
        was_hidden_for_now = self._hidden_until is not None
        self._hidden_until = None
        if self._show_enabled == enabled:
            if was_hidden_for_now:
                self.poll_focus()
            return
        self._show_enabled = enabled
        self.apply_settings(show_enabled=enabled)
        try:
            persist_show_enabled(enabled)
        except OSError:
            logger.warning("Could not persist Show companion setting")
        self.poll_focus()

    def toggle_show(self) -> None:
        self.set_show_enabled(not self._show_enabled)

    def _on_position_changed(self, pos_x: int, pos_y: int) -> None:
        width, height = self._sprite_size()
        point = QPoint(pos_x + width // 2, pos_y + height // 2)
        left, top = clamp_top_left(self._screen_tuple(point), width, height, pos_x, pos_y)
        if (left, top) != (pos_x, pos_y):
            self.overlay.move(left, top)
        self._sync_anchor_from_overlay()
        assert self._anchor is not None
        ax, ay = self._anchor
        if self._wander is None:
            self._wander = IdleWander.at(float(ax), float(ay))
        else:
            self._wander.set_home(float(ax), float(ay))
        # Persist window top-left for compatibility with existing settings keys.
        self.apply_settings(pos_x=left, pos_y=top)
        try:
            persist_position(left, top)
        except OSError:
            logger.warning("Could not persist pos_x=%s pos_y=%s", left, top)

    def toggle_debug(self) -> None:
        self.apply_settings(debug=not self.settings.debug)

    def set_scale(self, scale: int) -> None:
        scale = clamp_sprite_scale(scale)
        if scale == self.settings.sprite_scale:
            return
        self.apply_settings(sprite_scale=scale)
        try:
            persist_scale(scale)
        except OSError:
            logger.warning("Could not persist sprite scale")
        if self.overlay.isVisible():
            self._present()

    def set_skin(self, skin: str) -> None:
        if skin == self.settings.skin:
            return
        if skin not in available_skins():
            logger.warning("Unknown skin %r", skin)
            return
        self.catalog = AnimationCatalog.load(skin_catalog_path(skin))
        self.player = AnimationPlayer(self.catalog)
        self.apply_settings(skin=skin)
        try:
            persist_skin(skin)
        except OSError:
            logger.warning("Could not persist skin=%s", skin)
        self.player.play(IDLE)

    def quit_app(self) -> None:
        self._frame_timer.stop()
        self._focus_timer.stop()
        if self.tray is not None:
            self.tray.hide()
        self.overlay.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    PID_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(PID_PATH.with_suffix(".lock")))
    if not lock.tryLock(0):
        logger.info("Susato Desktop Companion is already running")
        return
    if sys.platform == "darwin":
        os.environ["QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM"] = "1"
    if sys.platform == "linux" and os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
        # Wayland does not let a window place itself, so she could not walk.
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    _set_mac_accessory_policy()
    PID_PATH.write_text(str(os.getpid()), encoding="utf-8")
    try:
        companion = Companion()
        if companion.tray is None:
            companion.set_show_enabled(True)
        # Tray icon only (Dock tile suppressed on macOS via accessory policy).
        app.setWindowIcon(companion.icon)
        raise SystemExit(app.exec())
    finally:
        if PID_PATH.is_file():
            try:
                if PID_PATH.read_text(encoding="utf-8").strip() == str(os.getpid()):
                    PID_PATH.unlink(missing_ok=True)
            except OSError:
                pass
        lock.unlock()


def _set_mac_accessory_policy() -> None:
    """Hide the Dock tile so only the menu-bar tray icon represents the companion."""
    if sys.platform != "darwin":
        return
    # PySide already uses AppKit; call the system runtime without requiring PyObjC.
    from ctypes import CFUNCTYPE, c_bool, c_long, c_void_p

    objc = macos_runtime()
    send = CFUNCTYPE(c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
    native_app = send(objc.objc_getClass(b"NSApplication"), objc.sel_registerName(b"sharedApplication"))
    policy = CFUNCTYPE(c_long, c_void_p, c_void_p)(("objc_msgSend", objc))
    if policy(native_app, objc.sel_registerName(b"activationPolicy")) == 1:
        return
    set_policy = CFUNCTYPE(c_bool, c_void_p, c_void_p, c_long)(("objc_msgSend", objc))
    if not set_policy(native_app, objc.sel_registerName(b"setActivationPolicy:"), 1):
        logger.warning("macOS could not hide the Susato Desktop Companion Dock icon")


if __name__ == "__main__":
    main()
