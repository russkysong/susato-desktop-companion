"""Purposeful idle walks around a home spot, always fully on-screen."""

from __future__ import annotations

from dataclasses import dataclass, field
import random


# Polite Susato pacing: infrequent, short, slow strolls.
WALK_MIN_PX = 40.0
WALK_MAX_PX = 80.0
WALK_SPEED_PX_S = 18.0
PAUSE_MIN_S = 22.0
PAUSE_MAX_S = 48.0
STEP_DEADZONE_PX = 2.0
# Pure horizontal strolls — no bob while walking or pausing.
VERTICAL_JITTER_PX = 0.0


@dataclass
class ScreenBounds:
    """Allowed range for the companion's feet anchor (center_x, bottom_y)."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def clamp(self, x: float, y: float) -> tuple[float, float]:
        return (
            min(max(x, self.min_x), self.max_x),
            min(max(y, self.min_y), self.max_y),
        )


@dataclass
class IdleWander:
    home_x: float
    home_y: float
    x: float
    y: float
    speed: float = WALK_SPEED_PX_S
    pause_min: float = PAUSE_MIN_S
    pause_max: float = PAUSE_MAX_S
    walk_min: float = WALK_MIN_PX
    walk_max: float = WALK_MAX_PX
    rng: random.Random = field(default_factory=random.Random)
    bounds: ScreenBounds | None = None
    _target_x: float | None = None
    _target_y: float | None = None
    _pause_left: float = 0.0

    def __post_init__(self) -> None:
        if self._pause_left <= 0:
            self._pause_left = self.rng.uniform(self.pause_min * 0.35, self.pause_min)

    @classmethod
    def at(cls, x: float, y: float, rng: random.Random | None = None) -> IdleWander:
        return cls(
            home_x=x,
            home_y=y,
            x=x,
            y=y,
            rng=rng or random.Random(),
        )

    def set_home(self, x: float, y: float, *, snap: bool = True) -> None:
        self.home_x = x
        self.home_y = y
        if snap:
            self.x = x
            self.y = y
        self._target_x = None
        self._target_y = None
        self._pause_left = self._roll_pause()

    def stop(self) -> None:
        """End a stroll here and rest a full pause before the next one."""
        if self._target_x is not None:
            self._target_x = self._target_y = None
            self._pause_left = self._roll_pause()

    def set_bounds(self, bounds: ScreenBounds) -> None:
        self.bounds = bounds
        self.home_x, self.home_y = bounds.clamp(self.home_x, self.home_y)
        self.x, self.y = bounds.clamp(self.x, self.y)
        if self._target_x is not None and self._target_y is not None:
            self._target_x, self._target_y = bounds.clamp(self._target_x, self._target_y)

    def _roll_pause(self) -> float:
        return self.rng.uniform(self.pause_min, self.pause_max)

    def _pick_target(self) -> None:
        # Prefer a clear left/right stroll so walk cycles read well.
        direction = -1.0 if self.rng.random() < 0.5 else 1.0
        dist = self.rng.uniform(self.walk_min, self.walk_max)
        tx = self.home_x + direction * dist
        ty = self.home_y + self.rng.uniform(-VERTICAL_JITTER_PX, VERTICAL_JITTER_PX)
        if self.bounds is not None:
            tx, ty = self.bounds.clamp(tx, ty)
            # If clamp killed the walk, try the other direction.
            if abs(tx - self.x) < self.walk_min * 0.4:
                tx = self.home_x - direction * dist
                tx, ty = self.bounds.clamp(tx, ty)
        self._target_x = tx
        self._target_y = ty

    def update(self, dt: float) -> tuple[tuple[int, int], str | None]:
        """Advance wander. Returns (anchor center_x/bottom_y, walk clip or None)."""
        if self._target_x is None or self._target_y is None:
            self._pause_left -= dt
            if self._pause_left > 0:
                return (int(round(self.x)), int(round(self.y))), None
            self._pick_target()

        assert self._target_x is not None and self._target_y is not None
        dx = self._target_x - self.x
        dy = self._target_y - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist <= STEP_DEADZONE_PX:
            self.x = self._target_x
            self.y = self._target_y
            if self.bounds is not None:
                self.x, self.y = self.bounds.clamp(self.x, self.y)
            self._target_x = None
            self._target_y = None
            self._pause_left = self._roll_pause()
            return (int(round(self.x)), int(round(self.y))), None

        step = min(self.speed * max(dt, 0.0), dist)
        self.x += dx / dist * step
        self.y += dy / dist * step
        if self.bounds is not None:
            clamped = self.bounds.clamp(self.x, self.y)
            if clamped != (self.x, self.y):
                self.x, self.y = clamped
                self._target_x = None
                self._target_y = None
                self._pause_left = self._roll_pause()
                return (int(round(self.x)), int(round(self.y))), None

        # The v3 Susato master faces viewer's RIGHT (bun and ribbon on the
        # viewer's left). walk_right frames share idle's facing; walk_left
        # mirrors them, so she always faces the way she moves.
        walk = "walk_right" if dx > 0 else "walk_left"
        return (int(round(self.x)), int(round(self.y))), walk
