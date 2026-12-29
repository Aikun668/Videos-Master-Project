"""从 2C 的湿海绵、敞开的抽屉和四勾清单开始。坐标沿用同一座书房。"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import scene_2c as c
from scene_2c import art, b, book, hands, med, slip, t

START, END, FPS = c.END, 63.92, c.FPS
FRAMES = math.ceil((END - START) * FPS)
LAST = c.FRAMES - 1
TOUCH, SETTLE, RELEASE, CLEAR = 19, 22, 25, 40
ASK1, ASK2, CLOSE = 70, 128, 197  # 全片 56.00、57.92、60.24 秒后的首个显示帧
FLIP, LAND = 239, 255
RIM_X = 154.35
# 后侧陶沿的投影。海绵底面的两侧搭在圆唇内外，受压后中心随厚度略降。
RIM_Y = med.MOUTH[1] - 2.55 * math.sqrt(1 - ((RIM_X - med.MOUTH[0]) / 8.25) ** 2)
BASE_THICKNESS = 2.02
WIDE = (79.0, 38.5, 263.0, 142.0)
DETAIL = (151.5, 88.8125, 205.5, 119.1875)


def camera(f):
    return t.path(f, ((0, c.camera(LAST)), (5, c.camera(LAST)), (31, WIDE), (207, WIDE), (274, DETAIL)))


def actor(f):
    base = c.person(LAST)
    shift = t.path(
        f,
        ((0, base.origin), (6, base.origin), (19, (114.6, 59.0)), (26, (114.6, 59.0)), (43, (113.0, 55.2))),
    )
    hx, hy, angle = t.path(
        f,
        (
            (0, (*base.head_shift, base.head_angle)),
            (5, (*base.head_shift, base.head_angle)),
            (20, (0.65, -0.9, -3.0)),
            (27, (0.65, -0.9, -3.0)),
            (45, (0.3, -2.1, -1.0)),
        ),
    )
    return replace(base, origin=shift, head_shift=(hx, hy), head_angle=angle)


def pressure(f):
    return t.eased(f, TOUCH, SETTLE)


def sponge(f):
    x, y = t.path(
        f,
        ((0, med.FINAL), (5, med.FINAL), (13, (153.65, 107.45)), (TOUCH, (RIM_X, RIM_Y - BASE_THICKNESS))),
    )
    return x, y + BASE_THICKNESS * 0.11 * pressure(f)


def wrist(f):
    if f <= RELEASE:
        x, y = sponge(f)
        return x + 1.75, y - 1.55
    # 先从海绵右上方松开，再收回衣襟。回程留在陶沿上方。
    return t.path(f, ((RELEASE, wrist(RELEASE)), (30, (158.15, 105.35)), (CLEAR, (151.8, 99.0))))


def far(f):
    return t.mix(c.far_target(LAST), (146.0, 99.0), t.eased(f, 27, 43))


def card(f):
    return slip.Slip(c.SHEET.q, 0.0, math.pi * (1 - t.eased(f, FLIP, LAND)))


def red(f):
    q = t.eased(f, LAND, 271)
    return tuple(round(a + (z - a) * q) for a, z in zip((152, 101, 82), (173, 70, 52)))


@lru_cache(maxsize=1)
def stationary_props():
    feather = Image.new("RGBA", (320, 180))
    grip, tip, end = c.pen(LAST)
    art.quill(ImageDraw.Draw(feather), book.px(tip), book.px(grip), book.px(end))
    return med.drawer(LAST), feather.resize(slip.SIZE, b.NEAREST)


def bubble(picture, f, start, center, warm):
    size = t.eased(f, start - 1, start + 7) * (1 - t.eased(f, CLOSE, CLOSE + 8))
    if not size:
        return
    x, y = center
    y += 0.35 * math.sin((f - start) * 0.13) * t.eased(f, start + 8, start + 22)
    fg, edge, inner = ("#ffe2ae", "#584638", "#826143") if warm else ("#e3dce0", "#423c49", "#645b69")
    d = ImageDraw.Draw(picture)

    def points(values):
        return [slip.xy((x + u * size, y + v * size)) for u, v in values]

    outline = (
        (-5, -7),
        (4, -7),
        (4, -6),
        (6, -6),
        (6, -4),
        (7, -4),
        (7, 4),
        (5, 4),
        (5, 6),
        (6.9, 8.2),
        (2, 6),
        (0, 6),
        (-4, 6),
        (-4, 5),
        (-6, 5),
        (-7, 3),
        (-7, -4),
        (-5, -4),
    )
    d.polygon(points(outline), fill=edge)
    d.polygon(points([(u * 0.87, v * 0.86) for u, v in outline]), fill=inner)
    for row, pattern in enumerate(("01110", "11011", "00011", "00110", "00100", "00000", "00100")):
        for col, char in enumerate(pattern):
            if char == "1":
                u = (col - 2.55) * 1.17
                v = (row - 3.9) * 1.17
                d.polygon(points(((u, v), (u + 1.18, v), (u + 1.18, v + 1.18), (u, v + 1.18))), fill=fg)
    if warm and size > 0.7:
        # 引线止于陶碗左沿，问号和手、脸留出距离。
        path = [slip.xy(p) for p in ((x + 6.3 * size, y + 6 * size), (135.8, 114.4), (142.3, 114.4))]
        d.line(path, fill="#5d473c", width=4)
        d.line(path, fill="#e2ba86", width=2)


def cool_grade(picture, f):
    amount = t.eased(f, LAND, 299)
    if not amount:
        return picture
    rgb = np.asarray(picture).astype(np.float32)
    light = rgb @ np.array((0.25, 0.58, 0.17), np.float32)
    cool = (0.32 * rgb + 0.68 * light[:, :, None]) * np.array((0.71, 0.83, 0.98), np.float32)
    yy, xx = np.ogrid[: picture.height, : picture.width]
    focus = np.clip(1 - (((xx / slip.S - 178.5) / 26.0) ** 2 + ((yy / slip.S - 104.8) / 13.0) ** 2), 0, 1)
    cool *= (0.75 + 0.25 * focus)[:, :, None]
    # 只在纸上逐个保留叉的墨点。暖木头、碗和人物随整个画面转冷。
    xx, yy = card(f).point(3.0, slip.ROWS[2])
    region = np.s_[
        round((yy - 2.4) * slip.S) : round((yy + 2.4) * slip.S),
        round((xx - 3.0) * slip.S) : round((xx + 3.0) * slip.S),
    ]
    original = rgb[region]
    marks = (original[:, :, 0] - original[:, :, 1] > 65) & (original[:, :, 1] < 118)
    cool[region][marks] = np.array((231, 109, 93), np.float32)
    return Image.fromarray(np.clip(rgb * (1 - amount) + cool * amount, 0, 255).astype(np.uint8))


def stage(f):
    a = actor(f)
    clock = LAST + f
    flame_height, lean = c.previous.flame(b.LAST + c.LAST + clock)
    gust = (
        math.sin(2 * math.pi * t.progress(f, 231, 251)) * t.eased(f, 231, 236) * (1 - t.eased(f, 244, 251))
    )
    shadow = c.window_shadow(LAST) * (1 + 0.12 * math.sin(math.pi * t.progress(f, ASK1, ASK1 + 14)))
    world, paper, face, sheet_alpha = c.desk(
        a, shadow, (flame_height, lean + round(2.8 * gust)), LAST, card(f), red(f)
    )
    rear, _ = c.arm_layer(a, far(f), False, ImageChops.lighter(b.PAPER[1], paper))
    world.paste(rear, (0, 0), rear)
    tray, quill = stationary_props()
    world.paste(tray, (0, 0), tray)
    occluder = face
    if FLIP < f < LAND:
        occluder = ImageChops.lighter(face, sheet_alpha.point(lambda a: 255 if a > 128 else 0))
    world.paste(quill, (0, 0), ImageChops.subtract(quill.getchannel("A"), occluder))
    hand, palm = c.arm_layer(a, wrist(f), True, paper)
    world.paste(hand, (0, 0), hand)
    if f >= TOUCH:
        # 后沿的接触阴影朝碗内延伸，远侧压住的唇线由海绵遮住。
        d = ImageDraw.Draw(world)
        amount = 0.35 + 0.65 * pressure(f)
        med.ellipse(d, (RIM_X - 2.8 * amount, RIM_Y - 0.15, RIM_X + 2.1 * amount, RIM_Y + 0.48), "#aa8864")
    prop = med.sponge_and_liquid(
        LAST, center=sponge(f), pressure=pressure(f), rim_light=t.progress(f, ASK2, ASK2 + 12)
    )
    world.paste(prop, (0, 0), prop)
    if f <= RELEASE:
        x, y = palm
        ImageDraw.Draw(world).rectangle(
            ((x - 2) * slip.S, (y - 2) * slip.S, (x + 2) * slip.S - 1, (y + 2) * slip.S - 1),
            fill=hands.ip.PALETTE["y"],
        )
    lit = b.illuminate(world, c.LAST + clock, c.glow(LAST) * (1 - t.eased(f, LAND, 298)))
    bubble(lit, f, ASK1, (109.5, 71.0), False)
    bubble(lit, f, ASK2, (125.5, 108.0), True)
    return cool_grade(lit, f)
