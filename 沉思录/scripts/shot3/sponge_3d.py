"""湿海绵和握住它的短手共用一个投影。靠近镜头时整组等比放大。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random

from PIL import Image, ImageDraw

import medicine_3c as tray
from scene_3a import desk, slip, t


START = 104.72
FPS = tray.FPS


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


REACH, GRASP, LIFT, RAISED = at(109.92), at(110.64), at(110.79), at(111.16)
APPROACH, COVER, WITHDRAW, BACK = at(111.20), at(111.92), at(112.92), at(113.53)
PUT_DOWN, RELEASE, HAND_OUT = at(113.86), at(113.99), at(114.34)
DRIP = at(110.96)
BOWL = tray.center_at(tray.REST_X)
REST = tray.sponge_center(BOWL)
LIFTED = (REST[0] + 0.35, REST[1] - 5.05)
HAND_VIEW = (102.0, 66.125, 198.0, 120.125)
OPTICAL_CENTER = ((HAND_VIEW[0] + HAND_VIEW[2]) / 2, (HAND_VIEW[1] + HAND_VIEW[3]) / 2)
PINCH = (3.08, -0.16)
FOREARM = (4.05, 18.58)


@dataclass(frozen=True)
class Pose:
    center: tuple[float, float]
    scale: float = 1.0
    angle: float = 0.0

    def point(self, relative):
        u, v = relative
        a = math.radians(self.angle)
        dx, dy = (
            (u * math.cos(a) - v * math.sin(a)) * self.scale,
            (u * math.sin(a) + v * math.cos(a)) * self.scale,
        )
        return self.center[0] + dx, self.center[1] + dy


def near_lens(amount):
    return Pose(t.mix(LIFTED, OPTICAL_CENTER, amount), math.exp(math.log(34.0) * amount), -11.0 * amount)


def pose(frame):
    if frame <= LIFT or frame >= PUT_DOWN:
        return Pose(REST)
    if frame < RAISED:
        lifted = t.eased(frame, LIFT, RAISED)
        # 刚离陶沿时先垂直提一点，免得湿海绵横着擦过碗边。
        return Pose(t.mix(REST, LIFTED, lifted))
    if frame < BACK:
        amount = t.eased(frame, APPROACH, COVER) * (1 - t.eased(frame, WITHDRAW, BACK))
        return near_lens(amount)
    return Pose(t.mix(LIFTED, REST, t.eased(frame, BACK, PUT_DOWN)))


def fingertips(frame):
    if frame < GRASP:
        contact = (REST[0] + PINCH[0], REST[1] + PINCH[1])
        return t.path(frame, ((REACH, (153.2, 124.6)), (REACH + 10, (149.15, 115.1)), (GRASP, contact)))
    if frame <= RELEASE:
        return pose(frame).point(PINCH)
    contact = (REST[0] + PINCH[0], REST[1] + PINCH[1])
    return t.path(frame, ((RELEASE, contact), (RELEASE + 4, (149.0, 109.9)), (HAND_OUT, (152.5, 124.6))))


def draw_hand(layer, point):
    low = desk.blank()
    origin = tuple(u + v for u, v in zip(point, FOREARM))
    desk.hand(low, point, origin=origin)
    high = low.resize(slip.SIZE, desk.NEAREST)
    layer.alpha_composite(high)


def pinch_thumb(layer, point):
    x, y = point
    draw = ImageDraw.Draw(layer)

    def dx(points):
        return [slip.xy((x + u, y + v)) for u, v in points]

    draw.polygon(
        dx(
            (
                (-1.45, 0.68),
                (-1.62, -0.03),
                (-0.34, -0.67),
                (0.83, -0.28),
                (1.05, 0.3),
                (0.29, 1.12),
                (-0.72, 1.22),
            )
        ),
        fill="#a5826b",
    )
    draw.polygon(
        dx(
            (
                (-1.41, 0.1),
                (-0.3, -0.42),
                (0.58, -0.22),
                (0.56, 0.28),
                (-0.07, 0.77),
                (-0.75, 0.86),
                (-1.31, 0.52),
            )
        ),
        fill="#e1b998",
    )
    draw.line(dx(((-1.22, 0.07), (-0.24, -0.32), (0.48, -0.18))), fill="#ebcfab", width=2)


@lru_cache(maxsize=1)
def originals():
    """以 2D 最后一帧的压痕和海绵轮廓作为原始贴图。"""
    sponge = tray.sponge_art(BOWL)
    point = tuple(u + v for u, v in zip(REST, PINCH))
    hand = Image.new("RGBA", slip.SIZE)
    draw_hand(hand, point)
    thumb = Image.new("RGBA", slip.SIZE)
    pinch_thumb(thumb, point)
    return hand, sponge, thumb


@lru_cache(maxsize=1)
def pores():
    _, sponge, _ = originals()
    box = sponge.getbbox()
    factor = 7
    base = sponge.crop(box).resize(((box[2] - box[0]) * factor, (box[3] - box[1]) * factor), desk.NEAREST)
    detail = Image.new("RGBA", base.size)
    d = ImageDraw.Draw(detail)
    rng = random.Random(4397)
    # 近处补出细孔和湿亮边。亮点固定在贴图上，不随放大重抽。
    for _ in range(135):
        x = rng.randrange(0, base.width)
        y = rng.randrange(0, base.height)
        rx = rng.choice((2, 3, 4, 5, 7, 9))
        ry = rng.choice((2, 3, 4, 5, 7))
        color = rng.choice(("#766438", "#786739", "#8d7644", "#856f40", "#b09962", "#c2a76d"))
        points = (
            (x - rx, y - ry // 2),
            (x - rx // 2, y - ry),
            (x + rx // 2, y - ry),
            (x + rx, y),
            (x + rx // 2, y + ry),
            (x - rx // 2, y + ry),
            (x - rx, y + ry // 2),
        )
        d.polygon(points, fill=color)
        if rx >= 7:
            d.line(((x - rx // 2, y + ry), (x + rx // 2, y + ry + 1)), fill="#d0b478", width=1)
    for x, y, ln in ((65, 43, 18), (120, 86, 11), (169, 47, 17), (146, 63, 7), (182, 77, 9)):
        d.line(((x, y), (x + ln // 2, y - 2), (x + ln, y - 1)), fill="#dccc8d", width=2)
    alpha = base.getchannel("A")
    base.alpha_composite(detail)
    base.putalpha(alpha)
    return base, box, factor


def blit(world, image, bounds, motion, density=1):
    source = (REST[0] * slip.S - bounds[0], REST[1] * slip.S - bounds[1])
    extent = image.size[0] / density, image.size[1] / density
    corners = [
        motion.point(((x - source[0]) / slip.S, (y - source[1]) / slip.S))
        for x, y in ((0, 0), (extent[0], 0), (extent[0], extent[1]), (0, extent[1]))
    ]
    x, y = zip(*corners)
    left = max(0, math.floor(min(x) * slip.S) - 1)
    top = max(0, math.floor(min(y) * slip.S) - 1)
    right = min(world.width, math.ceil(max(x) * slip.S) + 1)
    bottom = min(world.height, math.ceil(max(y) * slip.S) + 1)
    if left >= right or top >= bottom:
        return
    a = math.radians(motion.angle)
    cs, sn = math.cos(a) * density / motion.scale, math.sin(a) * density / motion.scale
    u, v = left - motion.center[0] * slip.S, top - motion.center[1] * slip.S
    affine = (cs, sn, source[0] * density + cs * u + sn * v, -sn, cs, source[1] * density - sn * u + cs * v)
    patch = image.transform((right - left, bottom - top), Image.Transform.AFFINE, affine, desk.NEAREST)
    world.paste(patch, (left, top), patch.getchannel("A"))


@lru_cache(maxsize=1)
def cropped_originals():
    result = []
    for layer in originals():
        box = layer.getbbox()
        result.append((layer.crop(box), box))
    return result


def held_layer(world, frame):
    if not REACH <= frame < HAND_OUT:
        return
    if not GRASP <= frame <= RELEASE:
        sleeve = Image.new("RGBA", slip.SIZE)
        draw_hand(sleeve, fingertips(frame))
        world.paste(sleeve, (0, 0), sleeve.getchannel("A"))
        return
    motion = pose(frame)
    hand, sponge, thumb = cropped_originals()
    blit(world, *hand, motion)
    blit(world, *sponge, motion)
    if motion.scale > 3.5:
        close, box, density = pores()
        blend = min(1.0, (motion.scale - 3.5) / 5.5)
        if blend < 1:
            close = close.copy()
            close.putalpha(close.getchannel("A").point(lambda v: round(v * blend)))
        blit(world, close, box, motion, density)
    blit(world, *thumb, motion)


def droplet(frame):
    if frame < DRIP:
        return None
    launch = pose(DRIP).point((-0.18, 1.73))
    target_y = BOWL[1] - 0.17
    age = frame - DRIP
    return launch[0], min(target_y, launch[1] + 0.14 * age**2)


SPLASH = next(f for f in range(DRIP + 1, DRIP + 18) if droplet(f)[1] == BOWL[1] - 0.17)


def paint_drop(world, frame):
    if not DRIP <= frame < SPLASH:
        return
    x, y = droplet(frame)
    draw = ImageDraw.Draw(world)
    tray.med.poly(
        draw,
        (
            (x, y - 0.64),
            (x + 0.39, y + 0.02),
            (x + 0.20, y + 0.38),
            (x - 0.24, y + 0.36),
            (x - 0.38, y + 0.02),
        ),
        "#f7e5bd",
    )
