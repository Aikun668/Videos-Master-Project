"""3D 承接 3C 的桌面。台灯转暖、敷镜头、重新看清和照亮小克分拍发生。"""

from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageFilter

import scene_3c as c
import sponge_3d as grip
from scene_3a import desk, slip, t


START, END, FPS = c.END, 116.96, c.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
LAST = c.FRAMES - 1
WIDE = c.WIDE
PUSH, PUSH_DONE = grip.at(109.28), grip.at(109.88)
LAMP_BACK, LAMP_CENTER = grip.at(107.18), grip.at(108.06)
WARM_IN, WARM_READY = grip.at(107.68), grip.at(109.22)
RECOVER_START, SOFT_AGAIN = grip.at(114.01), grip.at(114.49)
SHARPEN, SHARP = grip.at(115.05), grip.at(115.49)
ORNAMENT_START, ORNAMENT_LIT = SHARP + 1, grip.at(116.26)
OLD_TARGET = c.b.lamp_target(c.b.SWEEP_OUT)
HEAL_TARGET = (175.5, 104.1)
ORNAMENT_TARGET = (223.5, 118.2)
PHONE = c.medicine.phone_offset(c.medicine.PHONE_STOP)


def camera(frame):
    close = c.camera(LAST)
    return t.path(
        frame,
        (
            (0, close),
            (3, close),
            (16, WIDE),
            (PUSH, WIDE),
            (PUSH_DONE, grip.HAND_VIEW),
            (grip.PUT_DOWN, grip.HAND_VIEW),
            (SOFT_AGAIN, WIDE),
        ),
    )


def light_state(frame):
    return_to_center = t.eased(frame, LAMP_BACK, LAMP_CENTER)
    light_ornament = t.eased(frame, ORNAMENT_START, ORNAMENT_LIT)
    target = t.mix(t.mix(OLD_TARGET, HEAL_TARGET, return_to_center), ORNAMENT_TARGET, light_ornament)
    warmth = t.eased(frame, WARM_IN, WARM_READY)
    lower = 1 - 0.88 * return_to_center
    # 恢复摆件与闹钟的颜色取自已经扫到摆件的光，不在灯转向之前先把物件点亮。
    dx = (desk.ORNAMENT[0] - target[0]) / (47.5 - 11.0 * lower)
    dy = (desk.ORNAMENT[1] - target[1]) / (18.0 - 3.0 * lower)
    ornament_gain = t.eased(max(0.0, 1 - dx * dx - dy * dy), 0.09, 0.94) if frame > ORNAMENT_START else 0.0
    return target, lower, warmth, ornament_gain


def blur_level(frame):
    increase = t.eased(frame, PUSH + 2, PUSH_DONE + 3)
    first = t.eased(frame, RECOVER_START, SOFT_AGAIN)
    second = t.eased(frame, SHARPEN, SHARP)
    return max(0.0, 1.0 + increase - first - second)


def focus(image, frame):
    level = blur_level(frame)
    if not level:
        return image
    rate = level if level <= 1.0 else 1.0
    amount = (0.41 + 0.27 * max(0.0, level - 1.0)) * rate
    coarse = image.resize(desk.SIZE, Image.Resampling.BOX)
    soft = coarse.filter(ImageFilter.GaussianBlur(0.85 + 1.15 * max(0.0, level - 1.0)))
    return Image.blend(image, soft.resize(slip.SIZE, desk.NEAREST), amount)


@lru_cache(maxsize=15)
def lit_table(light):
    world = c.b.world(c.b.SWEEP_OUT, phone_offset=PHONE, shadow_alpha=0.0, defocus=False, light=light)
    warmth = light[2]
    # 原来的碗边反光被更宽、渐暖的台灯光接住。
    bounce = c.TABLE_BOUNCE[:, :, None] * np.array((30.0, 19.0, 3.0), np.float32) * (1 - 0.71 * warmth)
    return Image.fromarray(np.clip(np.asarray(world).astype(np.float32) + bounce, 0, 255).astype(np.uint8))


@lru_cache(maxsize=5)
def stage(frame):
    if frame < LAMP_BACK:
        return c.stage(LAST)
    light = light_state(frame)
    composition = lit_table(light).copy()
    splash = (
        (frame - grip.SPLASH, grip.droplet(grip.SPLASH))
        if grip.SPLASH <= frame < grip.SPLASH + 17
        else None
    )
    c.medicine.props(
        LAST,
        composition,
        0.43 + 0.26 * light[2],
        on_rim=frame < grip.GRASP or frame > grip.RELEASE,
        extra_wave=splash,
    )
    grip.paint_drop(composition, frame)
    # 近处的湿纹不再使用背景的失焦强度。海绵离开后，书桌仍保持模糊直到下一拍。
    if grip.pose(frame).scale > 2.75:
        composition = focus(composition, frame)
        grip.held_layer(composition, frame)
        return composition
    grip.held_layer(composition, frame)
    return focus(composition, frame)
