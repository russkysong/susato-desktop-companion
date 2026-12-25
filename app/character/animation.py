from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
import json
import logging
import random

logger = logging.getLogger(__name__)
_FALLBACK_WARNED: set[tuple[str, str]] = set()


def _warn_fallback(requested: str, used: str) -> None:
    key = (requested, used)
    if key in _FALLBACK_WARNED:
        return
    _FALLBACK_WARNED.add(key)
    logger.warning("Missing animation %r, falling back to %r", requested, used)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
# One folder per "<character>-<style>" skin; each is self-contained
# (animations.json plus frames/<clip>/[variant/]NNN.png).
SKINS_ROOT = PROJECT_ROOT / "assets" / "skins"
CATALOG_FILENAME = "animations.json"
FRAMES_DIRNAME = "frames"


def skin_dir(skin: str) -> Path:
    return SKINS_ROOT / skin


def skin_catalog_path(skin: str) -> Path:
    return skin_dir(skin) / CATALOG_FILENAME


def available_skins() -> list[str]:
    """Skin folder names under assets/skins/ that have animations.json."""
    if not SKINS_ROOT.is_dir():
        return []
    names = [
        path.name
        for path in sorted(SKINS_ROOT.iterdir())
        if path.is_dir() and (path / CATALOG_FILENAME).is_file()
    ]
    return names


@dataclass(frozen=True)
class Anchor:
    x: float = 0.5
    y: float = 1.0


@dataclass(frozen=True)
class FrameRef:
    path: Path
    source_rect: dict[str, int] | None = None


@dataclass
class AnimationClip:
    name: str
    frames: list[Path] = field(default_factory=list)
    fps: float = 8.0
    loop: bool = True
    anchor: Anchor = field(default_factory=Anchor)
    move_speed: float | None = None
    mirror: bool = False
    frame_refs: list[FrameRef] = field(default_factory=list)
    # Per-frame durations in seconds; when present they override fps.
    durations: list[float] | None = None
    variant: str = "default"
    # Frames before loop_start are a one-time entry (e.g. idle pose -> reading).
    # Looping restarts at loop_start, and switching away plays the entry
    # backwards first, so moods blend through drawn frames instead of cutting.
    loop_start: int = 0
    # One-shot idle "moment" (tea, reading, ...): plays once, then its entry
    # backwards, then returns to the mood's rest variant. Never picked at
    # random; only played by explicit variant.
    once: bool = False
    # A held pose (seiza), used only as the source of a moment; never picked at random.
    rest: bool = False
    # Walk cycles land a foot twice per loop: at loop_start (the entry's own
    # pose) and at half_contact (feet swapped). Leaving mid-stride first runs on
    # to the next landing, then eases out: through the entry backwards from
    # loop_start, or through the frames from exit_half on (standing ->
    # half_contact pose, played backwards) from half_contact. loop_end ends the
    # loop where those trailing exit frames begin; 0 means the last frame.
    loop_end: int = 0
    half_contact: int = 0
    exit_half: int = 0
    # Optional dedicated stop frames from the loop_start landing (standing first,
    # played backwards, so time runs forwards): exit_half's frames end where
    # these begin. Without them the stop plays the entry backwards.
    exit_full: int = 0
    # A long motion with its own drawn way out: the frames from loop_end on play
    # forwards when leaving, never the entry backwards. exit_at lists the loop
    # frames whose pose matches the start of the way out.
    exit_at: tuple[int, ...] = ()
    # Short ways out of a loop that sways: (loop frame, first, end). From that
    # frame the frames first..end-1 bring her back to the standing pose.
    ways_out: tuple[tuple[int, int, int], ...] = ()

    @property
    def settles(self) -> bool:
        return self.exit_half > 0 and self.half_contact > 0

    def frame_duration(self, index: int) -> float:
        if self.durations and index < len(self.durations):
            return max(self.durations[index], 0.001)
        return 1.0 / max(self.fps, 0.001)


class AnimationCatalog:
    def __init__(
        self,
        clips: dict[str, AnimationClip],
        root: Path,
        chroma_key: tuple[int, int, int] | None = (182, 0, 124),
        variants: dict[str, list[AnimationClip]] | None = None,
        pixel_ratio: float = 1.0,
    ) -> None:
        self._clips = clips
        self._variants = variants or {
            name: [clip] for name, clip in clips.items() if clip.frames
        }
        self.root = root
        # None means the frames already carry alpha; nothing is keyed out.
        self.chroma_key = chroma_key
        # Frame pixels per on-screen point: 2 for 384x512 (Retina-sharp) art.
        self.pixel_ratio = max(float(pixel_ratio), 1.0)

    @classmethod
    def load(cls, path: Path, root: Path | None = None) -> AnimationCatalog:
        catalog_root = root if root is not None else path.parent
        if not path.is_file():
            logger.warning("Animation catalog missing: %s", path)
            return cls({}, catalog_root)
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        raw_chroma = data.get("chroma_key", [182, 0, 124])
        chroma_key = None
        if raw_chroma is not None:
            chroma_key = (int(raw_chroma[0]), int(raw_chroma[1]), int(raw_chroma[2]))
        raw_clips = data.get("animations") or {}
        clips: dict[str, AnimationClip] = {}
        variants: dict[str, list[AnimationClip]] = {}
        for name, spec in raw_clips.items():
            if not isinstance(spec, dict):
                continue
            if spec.get("mirror"):
                # Placeholder until mirror sources are wired below.
                clips[name] = _parse_clip(name, spec, catalog_root, variant="default")
                continue
            mood_clips = _parse_mood_clips(name, spec, catalog_root)
            variants[name] = [clip for clip in mood_clips if clip.frames]
            if mood_clips:
                clips[name] = mood_clips[0]
        for name, spec in raw_clips.items():
            if not isinstance(spec, dict):
                continue
            source_name = spec.get("mirror")
            if not source_name:
                continue
            source_pool = variants.get(source_name) or []
            if not source_pool:
                source = clips.get(source_name)
                source_pool = [source] if source is not None else []
            mirrored: list[AnimationClip] = []
            for source in source_pool:
                if source is None or not source.frames:
                    continue
                prefix, prefix_refs, prefix_durations = _parse_prefix(spec, catalog_root, source)
                shift = len(prefix)
                target = AnimationClip(
                    name=name,
                    frames=prefix + list(source.frames),
                    fps=float(spec.get("fps", source.fps)),
                    loop=bool(spec.get("loop", source.loop)),
                    anchor=source.anchor,
                    move_speed=source.move_speed
                    if spec.get("move_speed") is None
                    else float(spec["move_speed"]),
                    mirror=True,
                    frame_refs=prefix_refs + list(source.frame_refs),
                    durations=prefix_durations,
                    variant=source.variant,
                    loop_start=source.loop_start + shift,
                    once=source.once,
                    rest=source.rest,
                    loop_end=source.loop_end + shift if source.loop_end else 0,
                    half_contact=source.half_contact + shift if source.half_contact else 0,
                    exit_half=source.exit_half + shift if source.exit_half else 0,
                    exit_full=source.exit_full + shift if source.exit_full else 0,
                    exit_at=tuple(index + shift for index in source.exit_at),
                    ways_out=tuple((a + shift, b + shift, c + shift) for a, b, c in source.ways_out),
                )
                mirrored.append(target)
            if not mirrored:
                logger.warning("Mirror source %r missing for %r", source_name, name)
                continue
            variants[name] = mirrored
            clips[name] = mirrored[0]
        for name, spec in raw_clips.items():
            if isinstance(spec, dict):
                variants.setdefault(name, []).extend(_borrowed_moments(name, spec, variants))
        return cls(clips, catalog_root, chroma_key, variants, float(data.get("pixel_ratio", 1.0) or 1.0))

    def get(self, name: str) -> AnimationClip | None:
        return self._clips.get(name)

    def variants_for(self, name: str) -> list[AnimationClip]:
        return list(self._variants.get(name) or [])

    def moments_for(self, name: str) -> list[str]:
        """Variant ids of the one-shot moments of mood ``name``."""
        return [clip.variant for clip in self.variants_for(name) if clip.frames and clip.once]

    def rest_variant(self, name: str) -> str | None:
        """Where a moment returns to: ``cream`` if present, else the first looping variant."""
        pool = [clip for clip in self.variants_for(name) if clip.frames and not clip.once and not clip.rest]
        for clip in pool:
            if clip.variant == "cream":
                return clip.variant
        return pool[0].variant if pool else None

    def pick(self, name: str, rng: random.Random | None = None) -> AnimationClip | None:
        """Choose a random playable variant for mood ``name``, with resolve fallbacks.

        One-shot moments and the rest pose are never picked at random.
        """
        pool = [clip for clip in self.variants_for(name) if clip.frames and not clip.once and not clip.rest]
        if pool:
            chooser = rng if rng is not None else random
            return chooser.choice(pool)
        return self.resolve(name)

    def resolve(self, name: str) -> AnimationClip | None:
        pool = [clip for clip in self.variants_for(name) if clip.frames and not clip.once and not clip.rest]
        if pool:
            return pool[0]
        clip = self.get(name)
        if clip is not None and clip.frames:
            return clip
        if name.startswith("run_"):
            walk_name = "walk_" + name[4:]
            walked_pool = [c for c in self.variants_for(walk_name) if c.frames]
            walked = walked_pool[0] if walked_pool else self.get(walk_name)
            if walked is not None and walked.frames:
                if clip is None or not clip.frames:
                    _warn_fallback(name, walked.name)
                return walked
        if name != "idle":
            idle_pool = [c for c in self.variants_for("idle") if c.frames and not c.once and not c.rest]
            if idle_pool:
                _warn_fallback(name, "idle")
                return idle_pool[0]
            idle = self.get("idle")
            if idle is not None and idle.frames:
                _warn_fallback(name, "idle")
                return idle
        return None


def _mood_defaults(spec: dict) -> dict:
    defaults: dict = {}
    if "fps" in spec:
        defaults["fps"] = spec["fps"]
    if "loop" in spec:
        defaults["loop"] = spec["loop"]
    if "anchor" in spec:
        defaults["anchor"] = spec["anchor"]
    if "move_speed" in spec:
        defaults["move_speed"] = spec["move_speed"]
    if "durations_ms" in spec:
        defaults["durations_ms"] = spec["durations_ms"]
    return defaults


def _parse_mood_clips(name: str, spec: dict, root: Path) -> list[AnimationClip]:
    defaults = _mood_defaults(spec)
    raw_variants = spec.get("variants")
    if isinstance(raw_variants, dict) and raw_variants:
        clips: list[AnimationClip] = []
        for variant_id, variant_spec in raw_variants.items():
            if not isinstance(variant_spec, dict):
                continue
            merged = {**defaults, **variant_spec}
            clips.append(_parse_clip(name, merged, root, variant=str(variant_id)))
        return clips
    return [_parse_clip(name, spec, root, variant="default")]


def _borrowed_moments(
    name: str, spec: dict, variants: dict[str, list[AnimationClip]]
) -> list[AnimationClip]:
    """One-shot copies of clips that otherwise loop or belong to another mood."""
    moments: list[AnimationClip] = []
    for entry in spec.get("moments") or []:
        mood, _, variant = str(entry["clip"]).partition("/")
        source = next((c for c in variants.get(mood) or [] if c.variant == variant), None)
        if source is None:
            logger.warning("Moment source %r missing for %r", entry["clip"], name)
            continue
        extra = max(int(entry.get("repeat", 1)), 1) - 1
        start = source.loop_start
        end = source.loop_end if source.exit_at else len(source.frames)
        length = end - start

        def repeated(items: list) -> list:
            return items[:end] + items[start:end] * extra + items[end:]

        moments.append(
            replace(
                source,
                name=name,
                variant=str(entry["variant"]),
                frames=repeated(source.frames),
                frame_refs=repeated(source.frame_refs),
                durations=None if source.durations is None else repeated(source.durations),
                loop_end=source.loop_end + length * extra if source.exit_at else source.loop_end,
                exit_at=tuple(index + length * k for k in range(extra + 1) for index in source.exit_at),
                once=True,
                rest=False,
            )
        )
    return moments


def _parse_clip(name: str, spec: dict, root: Path, *, variant: str = "default") -> AnimationClip:
    fps = float(spec.get("fps", 8))
    loop = bool(spec.get("loop", True))
    anchor_data = spec.get("anchor") or {}
    anchor = Anchor(
        x=float(anchor_data.get("x", 0.5)),
        y=float(anchor_data.get("y", 1.0)),
    )
    move_speed = spec.get("move_speed")
    raw_durations = spec.get("durations_ms")
    durations = None
    if isinstance(raw_durations, list) and raw_durations:
        durations = [float(value) / 1000.0 for value in raw_durations]
    frame_refs: list[FrameRef] = []
    frames: list[Path] = []
    for entry in spec.get("frames") or []:
        if isinstance(entry, str):
            file_path = (root / entry).resolve()
            rect = None
        elif isinstance(entry, dict):
            file_path = (root / str(entry.get("file", ""))).resolve()
            rect = entry.get("source_rect")
        else:
            continue
        ref = FrameRef(path=file_path, source_rect=rect if isinstance(rect, dict) else None)
        frame_refs.append(ref)
        if file_path.is_file():
            frames.append(file_path)
        else:
            logger.warning("Missing frame file for %s/%s: %s", name, variant, file_path)
    loop_start = int(spec.get("loop_start", 0) or 0)
    if not 0 <= loop_start < max(len(frames), 1):
        loop_start = 0
    return AnimationClip(
        name=name,
        frames=frames,
        fps=fps,
        loop=loop,
        anchor=anchor,
        move_speed=None if move_speed is None else float(move_speed),
        mirror=False,
        frame_refs=frame_refs,
        durations=durations,
        variant=variant,
        loop_start=loop_start,
        once=bool(spec.get("once", False)),
        rest=bool(spec.get("rest", False)),
        loop_end=int(spec.get("loop_end", 0) or 0),
        half_contact=int(spec.get("half_contact", 0) or 0),
        exit_half=int(spec.get("exit_half", 0) or 0),
        exit_full=int(spec.get("exit_full", 0) or 0),
        exit_at=tuple(int(index) for index in spec.get("exit_at") or ()),
        ways_out=tuple((int(a), int(b), int(c)) for a, b, c in spec.get("ways_out") or ()),
    )


def _parse_prefix(
    spec: dict, root: Path, source: AnimationClip
) -> tuple[list[Path], list[FrameRef], list[float] | None]:
    """Extra entry frames a mirrored clip plays before its source's own (e.g. a turn).

    They are drawn already mirrored, so they read correctly once the clip is
    shown mirrored. Played backwards on exit like any entry.
    """
    raw = spec.get("prefix")
    if not isinstance(raw, dict):
        return [], [], source.durations
    paths: list[Path] = []
    refs: list[FrameRef] = []
    for entry in raw.get("frames") or []:
        file_path = (root / str(entry.get("file", ""))).resolve()
        if not file_path.is_file():
            logger.warning("Missing prefix frame: %s", file_path)
            continue
        paths.append(file_path)
        refs.append(FrameRef(path=file_path))
    if source.durations is None:
        return paths, refs, None
    extra = [float(v) / 1000.0 for v in (raw.get("durations_ms") or [])][: len(paths)]
    extra += [1.0 / max(source.fps, 0.001)] * (len(paths) - len(extra))
    return paths, refs, extra + list(source.durations)


class AnimationPlayer:
    def __init__(
        self,
        catalog: AnimationCatalog,
        rng: random.Random | None = None,
    ) -> None:
        self.catalog = catalog
        self._rng = rng
        self._mood: str | None = None
        self._clip: AnimationClip | None = None
        self._elapsed = 0.0
        self._index = 0
        self._frozen = False
        # Exit transition: while set, the current clip's entry frames play
        # backwards to frame 0, then the pending play() request runs.
        self._outro = False
        self._outro_reroll = False
        self._pending: tuple[str, bool, str | None, bool] | None = None
        # Walk stop: keep walking to the next foot landing before easing out.
        self._settle = False
        self._outro_floor = 0
        # Leaving a clip that has its own drawn way out (exit_at or ways_out).
        self._leaving = False
        self._way_end = 0  # where the way out being played ends; 0 = not on it yet

    @property
    def in_transition(self) -> bool:
        return self._outro or self._settle or self._leaving

    @property
    def in_moment(self) -> bool:
        """True while a one-shot moment plays (including its exit)."""
        return self._clip is not None and self._clip.once

    @property
    def current_name(self) -> str | None:
        return None if self._clip is None else self._clip.name

    @property
    def current_clip(self) -> AnimationClip | None:
        return self._clip

    @property
    def current_frame_index(self) -> int:
        return self._index

    def play(
        self,
        name: str,
        *,
        freeze: bool = False,
        variant: str | None = None,
        reroll: bool = False,
    ) -> None:
        current = self._clip
        if (
            current is not None
            and current.once
            and name == self._mood
            and (variant is None or variant == current.variant)
        ):
            # A moment finishes on its own; plain idle requests and re-rolls
            # must not cut it short.
            return
        if self._leaving:
            self._pending = (name, freeze, variant, reroll)
            return
        if self._settle:
            if name == self._mood and (variant is None or (current and current.variant == variant)):
                self._settle = False
                self._pending = None
                return
            self._pending = (name, freeze, variant, reroll)
            return
        if self._outro:
            if self._outro_reroll and variant is None and not reroll and name == self._mood:
                # Plain "stay idle" ticks must not cancel a re-roll's exit.
                return
            if name == self._mood and (variant is None or (current and current.variant == variant)):
                # Asked to stay after all: cancel the exit and play forward again.
                self._outro = False
                self._pending = None
                return
            self._pending = (name, freeze, variant, reroll)
            return
        leaving = name != self._mood or (variant is not None and current is not None and current.variant != variant)
        # A re-roll (cream <-> happy) also leaves the current clip: exit
        # through its drawn entry first, then pick again.
        leaving = leaving or (reroll and variant is None and name == self._mood)
        if current is not None and (current.exit_at or current.ways_out) and leaving and not self._frozen:
            self._pending = (name, freeze, variant, reroll)
            self._leaving = True
            return
        if (
            current is not None
            and current.settles
            and leaving
            and not self._frozen
            and self._index >= current.loop_start
            and not reroll
        ):
            self._pending = (name, freeze, variant, reroll)
            self._settle = True
            return
        if (
            current is not None
            and current.loop_start > 0
            and leaving
            and not self._frozen
            and len(current.frames) > 1
        ):
            self._pending = (name, freeze, variant, reroll)
            self._outro = True
            self._outro_reroll = reroll and variant is None and name == self._mood
            self._outro_floor = 0
            if self._index >= current.loop_start:
                self._index = current.loop_start - 1
            self._elapsed = 0.0
            return
        if (
            not reroll
            and name == self._mood
            and self._clip is not None
            and self._frozen == freeze
            and (variant is None or self._clip.variant == variant)
        ):
            if freeze:
                self._index = 0
                self._elapsed = 0.0
            return
        if variant is not None:
            pool = [
                clip
                for clip in self.catalog.variants_for(name)
                if clip.frames and clip.variant == variant
            ]
            clip = pool[0] if pool else self.catalog.pick(name, rng=self._rng)
        else:
            clip = self.catalog.pick(name, rng=self._rng)
        if clip is None:
            return
        # Fallbacks (e.g. spin→idle) still count as playing the resolved mood name
        # for clip identity, but mood key is the requested name so a later real
        # idle transition can re-roll. Exception: keep requested mood when resolved
        # name differs only for missing clips — use resolved name as mood so
        # repeated play("spin") doesn't re-roll every tick.
        self._mood = name if clip.name == name else clip.name
        same_clip = (
            self._clip is clip
            or (
                self._clip is not None
                and self._clip.name == clip.name
                and self._clip.variant == clip.variant
                and self._clip.mirror == clip.mirror
            )
        )
        if not same_clip:
            self._clip = clip
            self._index = 0
            self._elapsed = 0.0
        self._frozen = freeze
        if freeze:
            self._index = 0
            self._elapsed = 0.0

    def update(self, dt: float, speed_multiplier: float = 1.0) -> None:
        clip = self._clip
        if self._frozen or clip is None or len(clip.frames) <= 1:
            return
        self._elapsed += dt * max(speed_multiplier, 0.0)
        if clip.exit_at:
            self._advance_to_way_out(clip)
            return
        if clip.ways_out and self._leaving:
            self._advance_along_way_out(clip)
            return
        if self._outro:
            while self._elapsed >= clip.frame_duration(self._index):
                self._elapsed -= clip.frame_duration(self._index)
                if self._index <= self._outro_floor:
                    self._finish_outro()
                    return
                self._index -= 1
            return
        end = clip.loop_end or len(clip.frames)
        while self._elapsed >= clip.frame_duration(self._index):
            self._elapsed -= clip.frame_duration(self._index)
            nxt = self._index + 1
            if nxt >= end and clip.once:
                self._end_moment()
                return
            if nxt >= end:
                self._index = clip.loop_start if clip.loop else end - 1
            else:
                self._index = nxt
            if self._settle and self._index in (clip.loop_start, clip.half_contact):
                self._begin_settled_outro(clip)
                return

    def _advance_to_way_out(self, clip: AnimationClip) -> None:
        while self._elapsed >= clip.frame_duration(self._index):
            self._elapsed -= clip.frame_duration(self._index)
            nxt = self._index + 1
            if self._leaving and self._index in clip.exit_at:
                nxt = clip.loop_end
            elif nxt == clip.loop_end and not self._leaving and not clip.once:
                nxt = clip.loop_start
            if nxt >= len(clip.frames):
                if self._pending is None:
                    mood = self._mood or clip.name
                    self._pending = (mood, False, self.catalog.rest_variant(mood), False)
                self._finish_outro()
                return
            self._index = nxt

    def _advance_along_way_out(self, clip: AnimationClip) -> None:
        while self._elapsed >= clip.frame_duration(self._index):
            self._elapsed -= clip.frame_duration(self._index)
            nxt = self._index + 1
            if self._way_end:
                if nxt >= self._way_end:
                    self._finish_outro()
                    return
            else:
                way = next((way for way in clip.ways_out if way[0] == self._index), None)
                if way is not None:
                    _, nxt, self._way_end = way
                elif nxt >= clip.loop_end:
                    nxt = clip.loop_start
            self._index = nxt

    def seconds_to_next_frame(self) -> float | None:
        """Time until the picture changes, or None while it is held still."""
        clip = self._clip
        if self._frozen or clip is None or len(clip.frames) <= 1:
            return None
        return max(clip.frame_duration(self._index) - self._elapsed, 0.0)

    def _begin_settled_outro(self, clip: AnimationClip) -> None:
        """A foot has landed: ease out through the exit that starts from this pose."""
        self._settle = False
        self._outro = True
        self._elapsed = 0.0
        if self._index == clip.half_contact:
            self._index = (clip.exit_full or len(clip.frames)) - 1
            self._outro_floor = clip.exit_half
        elif clip.exit_full:
            self._index = len(clip.frames) - 1
            self._outro_floor = clip.exit_full
        else:
            self._index = clip.loop_start - 1
            self._outro_floor = 0

    def _end_moment(self) -> None:
        """A one-shot moment ran through: exit through its entry, back to rest."""
        clip = self._clip
        mood = self._mood or (clip.name if clip else "idle")
        pending = (mood, False, self.catalog.rest_variant(mood), False)
        self._elapsed = 0.0
        if clip is not None and clip.loop_start > 0:
            self._pending = pending
            self._outro = True
            self._index = clip.loop_start - 1
            return
        self._pending = pending
        self._finish_outro()

    def _finish_outro(self) -> None:
        pending = self._pending
        self._outro = False
        self._outro_reroll = False
        self._leaving = False
        self._way_end = 0
        self._pending = None
        self._outro_floor = 0
        self._elapsed = 0.0
        if pending is None:
            return
        name, freeze, variant, reroll = pending
        self._mood = None  # force the switch
        self._clip = None
        self.play(name, freeze=freeze, variant=variant, reroll=reroll)

    def current_frame_path(self) -> Path | None:
        if self._clip is None or not self._clip.frames:
            return None
        return self._clip.frames[self._index]


def _relative_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def append_exported_frame(
    catalog_path: Path,
    animation_name: str,
    frame_path: Path,
    root: Path,
    source_rect: dict[str, int] | None = None,
    fps: float | None = None,
) -> None:
    if catalog_path.is_file():
        with catalog_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    else:
        data = {
            "version": 1,
            "skin": "pixel",
            "chroma_key": [182, 0, 124],
            "animations": {},
        }
    animations = data.setdefault("animations", {})
    clip = animations.get(animation_name)
    if not isinstance(clip, dict):
        clip = {
            "frames": [],
            "fps": 8 if fps is None else fps,
            "loop": True,
            "anchor": {"x": 0.5, "y": 1.0},
        }
        animations[animation_name] = clip
    if fps is not None:
        clip["fps"] = fps
    clip.setdefault("loop", True)
    clip.setdefault("anchor", {"x": 0.5, "y": 1.0})
    # Prefer writing into variants.a when the clip already uses variants.
    target = clip
    variants = clip.get("variants")
    if isinstance(variants, dict):
        target = variants.setdefault(
            "a",
            {"frames": [], "fps": clip.get("fps", 8), "loop": True},
        )
    frames = target.setdefault("frames", [])
    entry: str | dict = _relative_posix(frame_path, root)
    if source_rect is not None:
        entry = {"file": entry, "source_rect": source_rect}
    frames.append(entry)
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
