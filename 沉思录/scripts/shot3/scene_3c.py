"""烛光进入 3B 的书桌，影子退开，陶碗与湿海绵从同一张桌面滑进来。"""

from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageFilter

import medicine_3c as medicine
import scene_3b as b
from scene_3a import desk, slip, t


START, END, FPS = b.END, 104.72, b.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
LAST = b.FRAMES - 1
WIDE = (96.5, 30.0, 279.5, 132.9375)
BOWL_VIEW = (121.0, 99.7, 160.2, 121.75)
GLOW_IN = medicine.at(96.58)
RETREAT, CLEAR = medicine.at(97.13), medicine.at(97.85)
FOCUS, FOCUSED = medicine.at(97.36), medicine.at(97.84)
GLOW_BACK, GLOW_DONE = medicine.at(99.85), medicine.at(100.28)
CLOSE_START, CLOSE_END = medicine.at(102.30), medicine.at(102.69)

Y, X = np.ogrid[: slip.SIZE[1], : slip.SIZE[0]]
X = X.astype(np.float32) / slip.S
Y = Y.astype(np.float32) / slip.S
ENTRY_DISTANCE = np.hypot(X - 80.0, (Y - 87.0) * 1.15)
BOWL_X, BOWL_Y = medicine.center_at(medicine.REST_X)
TABLE_BOUNCE = np.clip(1 - ((X - BOWL_X + 1.5) / 20.5) ** 2 - ((Y - BOWL_Y) / 13.0) ** 2, 0, 1)


def camera(frame):
    wide = b.camera(LAST)
    return t.path(frame, ((0, wide), (3, wide), (17, WIDE), (CLOSE_START, WIDE), (CLOSE_END, BOWL_VIEW)))


def light_front(frame):
    arrival = t.eased(frame, GLOW_IN, GLOW_IN + 18)
    entry = arrival * (1 - t.eased(frame, GLOW_BACK, GLOW_DONE))
    radius = 16.0 + 85.0 * arrival
    if not entry:
        return np.zeros(slip.SIZE[::-1], np.float32)
    field = np.clip((radius - ENTRY_DISTANCE) / 56.0, 0, 1)
    return (np.floor(field * 9) / 9 * entry).astype(np.float32)


def retreat(frame):
    return t.eased(frame, RETREAT, CLEAR)


def defocus(world, frame):
    clear = t.eased(frame, FOCUS, FOCUSED)
    # 从 3B 的二级发虚减到一级。碗面特写时仍留一圈柔边。
    coarse = world.resize(desk.SIZE, Image.Resampling.BOX)
    soft = coarse.filter(ImageFilter.GaussianBlur(2.0 - 1.15 * clear)).resize(slip.SIZE, desk.NEAREST)
    return Image.blend(world, soft, 0.68 - 0.27 * clear)


@lru_cache(maxsize=12)
def settled_world(phone, withdrawal):
    return b.world(
        b.SWEEP_OUT,
        phone_offset=phone,
        shadow_rise=82.0 * withdrawal,
        shadow_alpha=0.0 if withdrawal >= 1 else 1 - 0.48 * withdrawal,
        defocus=False,
    )


def stage(frame):
    if frame <= GLOW_IN:
        return b.stage(LAST)
    world = settled_world(medicine.phone_offset(frame), retreat(frame)).copy()
    local = t.eased(frame, medicine.BOWL_STOP - 8, medicine.BOWL_STOP + 12)
    warm = light_front(frame)
    rgb = np.asarray(world).astype(np.float32)
    rgb += warm[:, :, None] * np.array((77.0, 45.0, 8.0), np.float32)
    rgb += TABLE_BOUNCE[:, :, None] * local * np.array((30.0, 19.0, 3.0), np.float32)
    world = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    wash = 0.43 + 0.44 * (1 - t.eased(frame, GLOW_BACK, GLOW_DONE))
    medicine.props(frame, world, wash)
    return defocus(world, frame)
