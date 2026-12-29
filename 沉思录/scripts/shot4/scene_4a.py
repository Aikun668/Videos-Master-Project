"""4A，街上的大白把绷紧的心慢慢放下来。"""

from functools import lru_cache
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

import street

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shot3"))
import scene_3d as previous  # noqa: E402
from scene_3d import slip, t  # noqa: E402
import scene_3b as desk_shadow  # noqa: E402


START, END, FPS = previous.END, 131.04, previous.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


STREET, PUSH = at(117.20), at(119.12)
POP = at(119.38)
UP = tuple(at(second) for second in (119.76, 120.32, 122.16))
SHADOW_IN, SHADOW_HOLD, SHADOW_OUT, SHADOW_GONE = map(at, (125.04, 125.34, 125.60, 125.92))
NEAR, LIGHT_IN, LIGHT_TOUCH = map(at, (126.24, 126.96, 127.96))
DOWN = tuple(at(second) for second in (128.80, 129.28, 130.00))
CLOSE, CLOSED = map(at, (130.40, 130.76))

WIDE_VIEW = (0, 0, 320, 180)
MID_VIEW = (20, 37.5, 260, 172.5)
NEAR_VIEW = (60, 63, 220, 153)
Y, X = np.ogrid[:street.SIZE[1], :street.SIZE[0]]
TANGLES = (
    ((5, 10), (8, 7), (13, 7), (15, 9), (13, 12), (10, 12), (8, 10), (11, 9), (19, 10)),
    ((6, 12), (8, 5), (13, 4), (17, 8), (18, 11), (14, 13), (10, 8), (16, 5), (20, 7)),
    ((5, 7), (10, 11), (18, 12), (21, 8), (20, 5), (16, 6), (15, 11), (9, 13), (6, 11)),
)


def camera(frame):
    return t.path(
        frame,
        (
            (0, WIDE_VIEW),
            (PUSH, WIDE_VIEW),
            (at(119.74), MID_VIEW),
            (NEAR, MID_VIEW),
            (at(126.83), NEAR_VIEW),
        ),
    )


def breath(frame, start, period):
    return int(math.cos(math.tau * (frame - start) / period) < -0.30)


def shoulders(frame):
    if frame < UP[2]:
        return -breath(frame, PUSH if frame >= PUSH else STREET, 31 if frame >= PUSH else 51)
    if frame < LIGHT_TOUCH:
        flinch = SHADOW_HOLD + 1 <= frame < SHADOW_HOLD + 5
        return 1 - breath(frame, UP[2], 28) + int(flinch)
    return -breath(frame, LIGHT_TOUCH, 112)


@lru_cache(maxsize=1)
def wall_shadow():
    mask = desk_shadow.whip_mask(desk_shadow.HANG_READY)
    return mask.crop(mask.getbbox()).resize((15, 28), Image.Resampling.NEAREST)


def shade_wall(image, frame):
    strength = t.eased(frame, SHADOW_IN, SHADOW_HOLD) * (1 - t.eased(frame, SHADOW_OUT, SHADOW_GONE))
    if strength:
        mask = wall_shadow().point(lambda value: round(value * strength * 0.68))
        image.paste("#1d1824", (118, 78, 133, 106), mask)


def thought_state(frame):
    if frame < POP or frame >= CLOSED:
        return 0.0, -1
    scale = (0.42, 0.72, 1.0)[min(2, (frame - POP) // 3)]
    if frame >= CLOSE:
        scale = (1.0, 0.72, 0.42)[min(2, (frame - CLOSE) // 3)]
    return scale, sum(frame >= marker for marker in UP) - sum(frame >= marker for marker in DOWN)


@lru_cache(maxsize=12)
def thought(scale, count, settled):
    bubble = Image.new("RGBA", (27, 20))
    draw = ImageDraw.Draw(bubble)
    draw.polygon(
        ((3, 0), (22, 0), (25, 3), (25, 14), (22, 16), (10, 16), (4, 19), (5, 16), (3, 16), (0, 13), (0, 3)),
        fill="#292430",
    )
    draw.polygon(
        ((3, 1), (22, 1), (24, 3), (24, 13), (22, 15), (10, 15), (6, 17), (7, 15), (3, 15), (1, 13), (1, 3)),
        fill="#ede4d0",
    )
    for line in TANGLES[:count]:
        draw.line(line, fill="#554454")
    if settled:
        draw.line(((7, 9), (19, 9)), fill="#6b5560")
    return bubble.resize(tuple(round(length * scale) for length in bubble.size), Image.Resampling.NEAREST)


def light_on_hero(image, frame):
    strength = t.eased(frame, LIGHT_IN, LIGHT_IN + 10) * (1 - t.eased(frame, DOWN[-1] + 4, FRAMES - 1))
    if not strength:
        return image
    center_y = round(77 + 44 * t.eased(frame, LIGHT_IN, LIGHT_TOUCH))
    falloff = np.clip(1 - ((X - 145) / 20) ** 2 - ((Y - center_y) / 15) ** 2, 0, 1)
    bands = np.floor(9 * strength * falloff + 0.5) / 9
    glow = bands[:, :, None] * np.array((70, 42, 7))
    return Image.fromarray(np.clip(np.asarray(image) + glow, 0, 255).astype(np.uint8))


def stage(frame):
    background, _, _ = street.read_street()
    image = background.copy()
    shift = shoulders(frame)
    shade_wall(image, frame)
    street.place_character(image, shift)
    image = light_on_hero(image, frame)
    scale, count = thought_state(frame)
    if scale:
        bubble = thought(scale, count, frame >= DOWN[-1])
        image.paste(bubble, (151, 108 + shift - bubble.height), bubble.getchannel("A"))
    return image.resize(slip.SIZE, Image.Resampling.NEAREST)
