"""3B 沿用 3A 的桌面和灯。看见的是墙与桌面上的影子。"""

from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import paper_3b as action
import scene_3a as a
from scene_3a import desk, slip, t


START, END, FPS = action.START, 96.00, action.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
PREVIOUS_FRAME = a.FRAMES - 1
WIDE = (88.5, 26.875, 278.5, 133.75)
HAND_VIEW = (128.0, 57.6875, 238.0, 119.5625)
SHOE_VIEW = (111.0, 61.45, 252.0, 140.7625)
CROSS_FADE, CROSS_GONE = 8, 31
HANG_IN, HANG_READY = 34, 57
SNAP_OUT, SNAP_TOUCH, SNAP_BACK = action.X2_END + 3, action.X2_END + 8, action.X2_END + 19
LAMP_AWAY, LAMP_SETTLED = action.at(89.04), action.at(90.27)
SWEEP_IN, SWEEP_OUT = action.at(92.56), action.at(93.65)


def camera(f):
    return t.path(
        f,
        (
            (0, a.camera(PREVIOUS_FRAME)),
            (8, a.camera(PREVIOUS_FRAME)),
            (29, WIDE),
            (69, WIDE),
            (119, HAND_VIEW),
            (action.OUT, HAND_VIEW),
            (LAMP_AWAY + 4, WIDE),
            (LAMP_AWAY + 10, WIDE),
            (action.at(95.35), SHOE_VIEW),
        ),
    )


@lru_cache(maxsize=1)
def opening():
    return a.stage(PREVIOUS_FRAME)


def cross_alpha(f):
    return 1.0 - math.floor(t.eased(f, CROSS_FADE, CROSS_GONE) * 8 + 1e-7) / 8.0


def hang_amount(f):
    return t.eased(f, HANG_IN, HANG_READY)


def shade_alpha(f):
    return t.eased(f, LAMP_SETTLED, action.at(91.82))


def lamp_target(f):
    return t.mix(a.CARD_LIGHT, (136.5, 97.4), t.eased(f, LAMP_AWAY, LAMP_SETTLED))


@lru_cache(maxsize=1)
def habit_props():
    mask = desk.blank()
    desk.ornament(mask)
    desk.alarm(mask, False, 0)
    return mask.getchannel("A")


def desk_props_dim(image, amount, recovery=0.0):
    arr = np.asarray(image).copy()
    color = arr[:, :, :3].astype(np.float32)
    luma = color @ np.array((0.24, 0.62, 0.14), np.float32)
    dim = (0.69 * color + 0.31 * luma[:, :, None]) * np.array((0.64, 0.67, 0.76), np.float32)
    arr[:, :, :3] = (color + (dim - color) * amount).clip(0, 255).astype(np.uint8)
    dimmed = Image.fromarray(arr)
    if recovery:
        dimmed.paste(image, (0, 0), habit_props().point(lambda v: round(v * recovery)))
    return dimmed


@lru_cache(maxsize=38)
def background(
    target, old_shadow, dim, flash, phone_offset=(0.0, 0.0), lower=1.0, warmth=0.0, recovery=0.0
):
    lamp = desk.lamp_pose(target, lower)
    lit = a.lit_room(target, lower, lamp, warmth)
    if old_shadow:
        a.wall_cross(lit, PREVIOUS_FRAME, desk.room()[2], old_shadow)
    grade = None if not dim else lambda props: desk_props_dim(props, dim, recovery)
    a.place_props(
        lit, PREVIOUS_FRAME, target, lower, lamp, grade=grade, phone_offset=phone_offset, warmth=warmth
    )
    if flash:
        layer = Image.new("L", desk.SIZE)
        ImageDraw.Draw(layer).ellipse((*desk.pt(146, 86), *desk.pt(216, 123)), fill=round(34 * flash))
        lit.paste("#aeb8d3", (0, 0, *lit.size), layer.filter(ImageFilter.GaussianBlur(10)))
    return lit


def bezier(points, u):
    a0, a1, a2, a3 = points
    v = 1 - u
    return tuple(
        v**3 * a + 3 * v * v * u * b + 3 * v * u * u * c + u**3 * d for a, b, c, d in zip(a0, a1, a2, a3)
    )


def hanging_spine(f):
    wind = (
        (1.8 + 1.05 * t.eased(f, 128, 168))
        * math.sin((f - HANG_READY) * 0.12)
        * t.eased(f, HANG_IN, HANG_READY + 9)
    )
    middle = (164.35 + wind * 0.64, 75.3)
    return ((140.8, 3.0), (150.2, 24.2), (146.6 + wind * 0.65, 65.0), middle), (
        middle,
        (182.0 + wind, 86.1),
        (179.9 + wind, 95.9),
        (166.9 + wind, 93.2),
    )


def moving_spine(f):
    normal = hanging_spine(min(f, SWEEP_OUT))
    lash = t.eased(f, SNAP_OUT, SNAP_TOUCH) * (1 - t.eased(f, SNAP_TOUCH, SNAP_BACK))
    if lash:
        target = (
            ((140.8, 3.0), (150.0, 29.0), (146.0, 69.1), (171.0, 82.9)),
            ((171.0, 82.9), (190.0, 94.1), (169.5, 105.5), (188.9, 105.1)),
        )
        return tuple(
            tuple(t.mix(p, q, lash) for p, q in zip(seg, next_seg)) for seg, next_seg in zip(normal, target)
        )
    if SWEEP_IN < f < SWEEP_OUT:
        phase = t.progress(f, SWEEP_IN, SWEEP_OUT)
        travel = t.eased(f, SWEEP_IN + 3, SWEEP_OUT - 7)
        reach = min(t.eased(phase, 0.0, 0.24), 1 - t.eased(phase, 0.67, 1.0))
        tip = t.mix((117.0, 97.8), (231.0, 117.7), travel)
        elbow = (144.0 + 58 * travel, 79.0 + 4.5 * travel)
        target = (
            ((140.8, 3.0), (145.0, 36.0), (154.0 + 24.5 * travel, 68.0), elbow),
            (elbow, (tip[0] - 4.5, tip[1] - 8.2), (tip[0] - 9.4, tip[1] + 2.0), tip),
        )
        return tuple(
            tuple(t.mix(p, q, reach) for p, q in zip(seg, next_seg))
            for seg, next_seg in zip(normal, target)
        )
    return normal


@lru_cache(maxsize=12)
def whip_mask(f):
    mask = Image.new("L", desk.SIZE)
    fraction = hang_amount(f)
    if not fraction:
        return mask
    f = min(f, SWEEP_OUT)
    path = moving_spine(f)
    steps = 64
    points = []
    for i in range(int(fraction * steps) + 1):
        u = i / steps
        seg = 0 if u <= 0.66 else 1
        pos = u / 0.66 if seg == 0 else (u - 0.66) / 0.34
        points.append(bezier(path[seg], pos))
    draw = ImageDraw.Draw(mask)
    upper, lower = [], []
    for i, (x, y) in enumerate(points):
        px, py = points[max(0, i - 1)]
        qx, qy = points[min(len(points) - 1, i + 1)]
        dx, dy = qx - px, qy - py
        length = max(0.01, math.hypot(dx, dy))
        radius = 0.38 + 2.45 * (1 - i / steps) ** 1.12
        upper.append((x - radius * dy / length, y + radius * dx / length))
        lower.append((x + radius * dy / length, y - radius * dx / length))
    if len(points) > 1:
        desk.poly(draw, upper + list(reversed(lower)), 157)
    return mask


@lru_cache(maxsize=1)
def shadow_receivers():
    _, tabletop, wall = desk.room()
    return Image.fromarray((wall | tabletop).astype(np.uint8) * 255).resize(slip.SIZE, desk.NEAREST)


def shadow_layer(f):
    ink = whip_mask(min(f, SWEEP_OUT)).resize(slip.SIZE, desk.NEAREST)
    if SNAP_OUT < f < SNAP_BACK:
        # 墙与桌板是连续的受影面，影子经过桌面才到纸。手单独合成在前面。
        ink = ImageChops.multiply(ink, shadow_receivers())
    return ink


def soften(picture, f):
    first = t.eased(f, action.OUT + 3, action.OUT + 15)
    second = t.eased(f, action.at(91.72), action.at(92.10))
    if not first:
        return picture
    mix = 0.41 * first + 0.27 * second
    soft = picture.resize(desk.SIZE, Image.Resampling.BOX).filter(
        ImageFilter.GaussianBlur(0.85 + 1.15 * second)
    )
    return Image.blend(picture, soft.resize(slip.SIZE, desk.NEAREST), mix)


@lru_cache(maxsize=12)
def world(f, *, phone_offset=(0.0, 0.0), shadow_rise=0.0, shadow_alpha=1.0, defocus=True, light=None):
    if f <= CROSS_FADE:
        return opening()
    old_shadow = cross_alpha(f)
    flash = t.eased(f, SNAP_TOUCH - 1, SNAP_TOUCH + 1) * (1 - t.eased(f, SNAP_TOUCH + 1, SNAP_BACK))
    target, lower, warmth, recovery = (lamp_target(f), 1.0, 0.0, 0.0) if light is None else light
    lit = background(
        target, old_shadow, shade_alpha(f), flash, phone_offset, lower, warmth, recovery
    ).copy()
    paper = action.paper_layer(f)
    alpha = paper.getchannel("A")
    if f > action.FLAT and shade_alpha(f):
        paper = Image.blend(paper, Image.new("RGBA", slip.SIZE, "#464d60"), 0.42 * shade_alpha(f))
        paper.putalpha(alpha)
    # 留在桌面上的暗边始终在纸的下方，纸抬起时移动的是纸边和它的投影。
    small = alpha.resize(desk.SIZE, desk.NEAREST)
    contact = Image.new("L", desk.SIZE)
    contact.paste(small, (-1, 2))
    lit.paste("#292e3a", (0, 0, *lit.size), contact.point(lambda a: round(a * 0.56)))
    world = lit.resize(slip.SIZE, desk.NEAREST)
    sleeve, skin = action.hands(f, camera(f)[3])
    turning = action.FLIP < f < action.FLAT
    if turning:
        world.paste(sleeve, (0, 0), sleeve.getchannel("A"))
    world.paste(paper, (0, 0), alpha)
    if shadow_alpha:
        shadow = shadow_layer(f)
        if shadow_rise:
            lifted = Image.new("L", slip.SIZE)
            lifted.paste(shadow, (0, -round(shadow_rise * slip.S)))
            shadow = lifted
        if shadow_alpha != 1.0:
            shadow = shadow.point(lambda v: round(v * shadow_alpha))
        world.paste("#131724", (0, 0, *world.size), shadow)
    pen = action.pen_layer(f) if f >= action.PEN_IN else None
    if pen is not None and f > action.PARK:
        world.paste(pen, (0, 0), pen.getchannel("A"))
    if not turning:
        world.paste(sleeve, (0, 0), sleeve.getchannel("A"))
    world.paste(skin, (0, 0), skin.getchannel("A"))
    if pen is not None and f <= action.PARK:
        world.paste(pen, (0, 0), pen.getchannel("A"))
        action.thumb(world, f)
    return soften(world, f) if defocus else world


def stage(f):
    # 末段物件收住，只留运镜。避免对相同的灯光、道具与模糊重复合成。
    return world(min(f, SWEEP_OUT))
