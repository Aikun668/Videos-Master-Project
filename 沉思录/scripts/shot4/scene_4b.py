"""继承 4A 的街景和坐姿，窗格接住旁白，窗光铺到脚边。"""

from functools import lru_cache
import math

import numpy as np
from PIL import Image

import scene_4a as a
from scene_4a import slip, t
import street


START, END, FPS = a.END, 142.40, a.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
LAST = a.FRAMES - 1


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


WIDE, PAN_DONE, WARM_IN, WARM_READY = map(at, (131.84, 133.44, 133.60, 134.09))
WINDOW_PUSH, WINDOW_LOCK = map(at, (134.48, 135.03))
PANE_ON = tuple(map(at, (137.44, 137.92, 138.56, 139.04)))
PANE_RISE = (0.30, 0.69, 1.0)
PULL_BACK, PATH_IN, PATH_NEAR, PATH_REACH = map(at, (139.76, 140.35, 141.42, 141.76))

COTTAGE_VIEW = (80, 26.5, 320, 161.5)
WINDOW_VIEW = (160, 33, 320, 123)
PANES = (
    np.s_[72:78, 243:249],
    np.s_[72:78, 251:257],
    np.s_[79:86, 243:249],
    np.s_[79:86, 251:257],
)
Y, X = np.ogrid[:street.SIZE[1], :street.SIZE[0]]


def camera(frame):
    incoming = a.camera(LAST)
    return t.path(
        frame,
        (
            (0, incoming),
            (2, incoming),
            (WIDE, a.WIDE_VIEW),
            (WIDE + 2, a.WIDE_VIEW),
            (PAN_DONE, COTTAGE_VIEW),
            (WINDOW_PUSH, COTTAGE_VIEW),
            (WINDOW_LOCK, WINDOW_VIEW),
            (PULL_BACK, WINDOW_VIEW),
            (PATH_IN, a.WIDE_VIEW),
        ),
    )


def pane_levels(frame):
    return tuple(0.0 if frame < start else PANE_RISE[min(2, (frame - start) // 2)] for start in PANE_ON)


def window_level(frame, panes):
    return 0.36 * t.eased(frame, WARM_IN, WARM_READY) + 0.64 * sum(panes) / len(panes)


@lru_cache(maxsize=1)
def window_layers():
    resting, _, _ = street.read_street()
    (ambient, lit), _, _ = street.capture_street([(1.0, False), (1.0, True)])
    base = np.asarray(resting, dtype=np.float32)
    halo = np.asarray(ambient, dtype=np.float32) - base
    return base, halo, np.asarray(lit, dtype=np.float32)


@lru_cache(maxsize=28)
def lit_street(level, panes):
    if not level:
        return street.read_street()[0]
    base, halo, glass = window_layers()
    image = base + level * halo
    for box, amount in zip(PANES, panes, strict=True):
        image[box] += amount * (glass[box] - image[box])
    return Image.fromarray(np.rint(image).astype(np.uint8))


@lru_cache(maxsize=1)
def spill_shape():
    distance = np.clip((249 - X) / 109, 0, 1)
    center = 110 + 21 * distance
    width = 3.5 + 7.0 * distance
    feather = np.clip(1 - ((Y - center) / width) ** 2, 0, 1)
    root = np.clip((254 - X) / 14, 0, 1)
    return root * feather * (1 - 0.37 * distance)


def path_glow(frame):
    if frame <= PATH_IN:
        return None
    (front,) = t.path(frame, ((PATH_IN, (223,)), (PATH_NEAR, (158,)), (PATH_REACH, (140,))))
    advance = np.clip((X - front) / 9, 0, 1)
    fade_in = t.eased(frame, PATH_IN, PATH_IN + 11)
    steps = np.floor(8 * fade_in * advance * spill_shape() + 0.5) / 8
    return steps[:, :, None] * np.array((79.0, 45.0, 17.0), np.float32)


def stage(frame):
    panes = pane_levels(frame)
    image = lit_street(window_level(frame, panes), panes).copy()
    glow = path_glow(frame)
    if glow is not None:
        image = Image.fromarray(np.rint(np.clip(np.asarray(image) + glow, 0, 255)).astype(np.uint8))
    street.place_character(image, a.shoulders(LAST + frame), foot_glow=glow)
    return image.resize(slip.SIZE, Image.Resampling.NEAREST)
