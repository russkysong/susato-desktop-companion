"""Every frame in the app shows the same Susato: sizes, colours and clean edges.

The standard is the first standing frame (idle/cream). Boxes are 2x pixels.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageFilter

SKIN = Path(os.environ.get("SUSATO_SKIN", Path(__file__).resolve().parents[1] / "assets/skins/susato-chibi"))
SEATED = {"idle/seiza"}
HAND_BY_HAIR = {"idle/bigyawn"}
# She turns away here, so the ribbon and its red tie go out of sight.
TURNED = {"idle/bigyawn"}
WALKING = {"walk_right/cream"}
# A hand, cup or book near the collar leaves small natural gaps.
BUSY_COLLAR = {"idle/tea": 60, "idle/yawn": 60, "idle/giggle": 85, "idle/delighted": 85, "idle/seiza": 35, "idle/cream": 16, "thinking/reading": 150}
# Loose hair and ribbon tails sway in the breeze.
BREEZE = {"thinking/reading", "thinking/chin", "idle/cream", "idle/happy", "idle/tea", "failed/concern"}
# The head tilts or bends, which changes the width measured across it.
TILTED = {"idle/seiza": 10, "idle/yawn": 8, "idle/giggle": 10, "idle/delighted": 5, "idle/surprised": 10}
# The sleeve covers most of the skirt while she kneels; a puff of cloud covers
# the kimono as the book appears.
COVERED = {("idle/seiza", "hakama"): 12, ("thinking/reading", "kimono"): 14}


def clips() -> dict[str, list[str]]:
    data = json.loads((SKIN / "animations.json").read_text(encoding="utf-8"))["animations"]
    return {f"{mood}/{name}": [f["file"] for f in clip["frames"]]
            for mood, group in data.items() for name, clip in group.get("variants", {}).items()}


CLIPS = clips()
STANDARD = CLIPS["idle/cream"][0]


def _band(img: Image.Image, low: int, high: int) -> Image.Image:
    return img.point(lambda v: 255 if low <= v <= high else 0)


def _all(*masks: Image.Image) -> Image.Image:
    out = masks[0]
    for m in masks[1:]:
        out = ImageChops.multiply(out, m)
    return out


def _median(channel: Image.Image, mask: Image.Image) -> int:
    hist = channel.histogram(mask)
    half, seen = sum(hist) / 2, 0
    for value, count in enumerate(hist):
        seen += count
        if seen >= half:
            return value
    return 0


@lru_cache(maxsize=None)
def measure(file: str) -> dict:
    img = Image.open(SKIN / file).convert("RGBA")
    r, g, b, a = img.split()
    solid = _band(a, 128, 255)
    top = solid.getbbox()[1]
    head = Image.new("L", img.size, 0)
    head.paste(255, (0, top, img.width, top + 226))
    bun = Image.new("L", img.size, 0)
    bun.paste(255, (0, top, 200, top + 130))
    shoulders = Image.new("L", img.size, 0)
    shoulders.paste(255, (0, top + 212, img.width, top + 262))
    r_g = ImageChops.subtract(r, g)
    r_b = ImageChops.subtract(r, b)
    parts = {
        "hair": _all(solid, head, _band(r, 0, 75), _band(g, 0, 65), _band(r_g, 0, 22)),
        "skin": _all(solid, head, _band(r, 215, 255), _band(g, 165, 235), _band(r_b, 45, 120)),
        "ribbon": _all(solid, bun, _band(r, 191, 255), _band(g, 181, 255), _band(b, 121, 224),
                       _band(r_g, 0, 21), _band(r_b, 16, 90)),
        "hair tie": _all(solid, head, _band(r, 150, 235), _band(g, 0, 85), _band(b, 0, 80)),
        "kimono": _all(solid, shoulders, _band(r, 200, 255), _band(g, 150, 215), _band(b, 170, 235), _band(r_g, 14, 80),
                       _band(ImageChops.subtract(b, g), 5, 60)),
        "hakama": _all(solid, _band(r, 75, 135), _band(g, 0, 55), _band(b, 25, 80), _band(r_g, 45, 110)),
    }
    closed = solid.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    cracks = ImageChops.subtract(closed, solid).crop((0, top + 200, img.width, top + 270))
    boots = solid.crop((0, 474, img.width, img.height))
    hair = parts["hair"].filter(ImageFilter.MinFilter(5)).getbbox()
    return {
        "size": img.size,
        "height": solid.getbbox()[3] - top,
        "hair": hair[2] - hair[0],
        "area": {n: m.histogram()[255] for n, m in parts.items()},
        "colour": {n: tuple(_median(c, m) for c in (r, g, b)) for n, m in parts.items()},
        "cracks": cracks.histogram()[255],
        "boots": boots.getbbox(),
    }


@pytest.mark.parametrize("clip", CLIPS)
def test_same_size_everywhere(clip):
    want = measure(STANDARD)
    for file in CLIPS[clip]:
        got = measure(file)
        assert got["size"] == want["size"], file
        if clip not in HAND_BY_HAIR:
            assert abs(got["hair"] - want["hair"]) <= TILTED.get(clip, 6 if clip in BREEZE else 3), f"{file}: head width {got['hair']}, standard {want['hair']}"
            assert abs(got["area"]["ribbon"] - want["area"]["ribbon"]) <= (0.24 if clip in TILTED else 0.18 if clip in BREEZE else 0.15) * want["area"]["ribbon"], f"{file}: ribbon size"
        if clip not in TURNED:
            assert abs(got["area"]["hair tie"] - want["area"]["hair tie"]) <= 0.25 * want["area"]["hair tie"], f"{file}: hair tie size"
        if clip not in SEATED:
            assert abs(got["height"] - want["height"]) <= (8 if clip in TILTED else 6), f"{file}: height {got['height']}, standard {want['height']}"


@pytest.mark.parametrize("clip", CLIPS)
def test_same_colours_everywhere(clip):
    want = measure(STANDARD)["colour"]
    for file in CLIPS[clip]:
        for part, colour in measure(file)["colour"].items():
            if clip in TURNED and part in ("ribbon", "hair tie"):
                continue
            off = max(abs(x - y) for x, y in zip(colour, want[part]))
            assert off <= COVERED.get((clip, part), 10), f"{file}: {part} is {colour}, standard {want[part]}"


@pytest.mark.parametrize("clip", CLIPS)
def test_neck_and_shoulder_outline_is_unbroken(clip):
    want = measure(STANDARD)["cracks"]
    for file in CLIPS[clip]:
        got = measure(file)["cracks"]
        assert got <= want + BUSY_COLLAR.get(clip, 12), f"{file}: {got} px of gaps, standard {want}"


@pytest.mark.parametrize("clip", [c for c in CLIPS if c not in SEATED])
def test_nothing_hangs_beside_the_boots(clip):
    left, _, right, _ = measure(STANDARD)["boots"]
    step = 8 if clip in WALKING else 1
    for file in CLIPS[clip]:
        got = measure(file)["boots"]
        assert left - step <= got[0] and got[2] <= right + step, f"{file}: x {got[0]}-{got[2]}, boots {left}-{right}"


@pytest.mark.parametrize("clip", [c for c in CLIPS if c not in SEATED])
def test_boots_are_black(clip):
    for file in CLIPS[clip]:
        img = Image.open(SKIN / file).convert("RGBA").crop((140, 474, 240, 512))
        r, g, b, a = img.split()
        solid = _band(a, 128, 255)
        colour = [_median(c, solid) for c in (r, g, b)]
        assert max(colour) <= 60 and max(colour) - min(colour) <= 12, f"{file}: boots are {colour}"
