"""桌沿下的小抽屉。碗、蛋壳和未拿起的海绵共用抽屉坐标。"""

from __future__ import annotations

import math
from PIL import Image, ImageChops, ImageDraw

import checklist_2b as slip
import timeline_2a as t

OPEN, STOP, PICK = 224, 247, 258
DIP, HOLD, LIFT = 275, 289, 310
RELEASE = 319
GRAVITY = 0.48  # 场景像素 / 帧²
MOUTH = (151.6, 114.1)
DRY = (164.0, 116.3)
FINAL = (151.6, 106.3)
HALF_H = 2.15
TRAY_TOP = ((140.4, 120.5), (148.2, 110.7), (182.0, 110.7), (174.3, 120.5))
SHELL = (169.9, 116.4)
DROP_START = (FINAL[0] - 0.65, FINAL[1] + HALF_H + 0.72)
IMPACT = RELEASE + math.ceil(math.sqrt(2 * (MOUTH[1] - DROP_START[1]) / GRAVITY))
S = slip.S


def shift(f):
    closed = 1 - t.eased(f, OPEN, STOP)
    return 7.6 * closed, -8.2 * closed


def attached(f, point):
    dx, dy = shift(f)
    return point[0] + dx, point[1] + dy


def handle(f):
    # 两端钉在抽屉面板的小皮环，拉动时被手指提起，松手后靠回面板。
    raised = t.eased(f, OPEN, OPEN + 7) * (1 - t.eased(f, STOP + 1, STOP + 9))
    return attached(f, (159.5, 120.3 - 2.75 * raised))


def sponge(f):
    if f < PICK:
        return attached(f, DRY)
    return t.path(
        f,
        (
            (PICK, DRY),
            (265, (164.0, 109.1)),
            (DIP, (151.6, 108.6)),
            (HOLD, (151.6, 114.6)),
            (293, (151.6, 114.6)),
            (LIFT, FINAL),
        ),
    )


def fingers(f):
    x, y = sponge(f)
    return x + 1.75, y - 1.55


def wet(f):
    # 只有海绵底部真正触液后才开始吸液，提起来后保留已吸进去的蛋清。
    _, y = sponge(min(f, HOLD))
    return max(0.0, min(1.0, (y + HALF_H - MOUTH[1]) / 2.5)) if f >= DIP else 0.0


TOUCH = next(f for f in range(DIP, HOLD + 1) if wet(f) > 0)


def drop(f):
    if not RELEASE <= f <= IMPACT:
        return None
    x, y = DROP_START
    return x, min(MOUTH[1], y + 0.5 * GRAVITY * (f - RELEASE) ** 2)


def xy(*point):
    return tuple(round(v * S) for v in point)


def poly(d, points, color):
    d.polygon([xy(*pt) for pt in points], fill=color)


def line(d, points, color, width=0.5):
    d.line([xy(*p) for p in points], fill=color, width=max(1, round(width * S)), joint="curve")


def ellipse(d, box, color):
    d.ellipse(xy(*box), fill=color)


def trim_to_drawer(im, in_drawer=True):
    if in_drawer:
        alpha = im.getchannel("A")
        # 原桌板的前棱遮住抽屉里尚未拉出的部分。
        ImageDraw.Draw(alpha).rectangle((0, 0, im.width, round(111.8 * S) - 1), fill=0)
        im.putalpha(alpha)
    return im


def bowl(d, center=MOUTH, *, cast_shadow=True):
    """2D 的陶碗和蛋清。碗口中心决定与桌面接触的碗底位置。"""
    x, y = center

    def oval(dx, dy, rx, ry, color):
        ellipse(d, (x + dx - rx, y + dy - ry, x + dx + rx, y + dy + ry), color)

    # 碗足及碗自身的遮光面。液面往碗口内缩一圈。
    if cast_shadow:
        oval(-0.9, 4.8, 7.9, 1.05, "#79573f")
    poly(
        d,
        [
            (x + u, y + v)
            for u, v in (
                (-8.2, -0.25),
                (-7.3, 2.0),
                (-5.6, 4.0),
                (-3.0, 4.9),
                (2.8, 4.9),
                (5.6, 3.7),
                (7.6, 1.4),
                (8.0, -0.25),
            )
        ],
        "#563939",
    )
    poly(
        d,
        [
            (x + u, y + v)
            for u, v in (
                (-7.6, 0.3),
                (-6.8, 2.2),
                (-4.4, 3.9),
                (-1.1, 4.5),
                (2.7, 4.4),
                (5.6, 3.0),
                (7.3, 0.5),
            )
        ],
        "#ab6246",
    )
    line(d, [(x + 2.4, y + 3.9), (x + 4.8, y + 3.2), (x + 6.4, y + 1.9)], "#d68d5d", 0.7)
    line(d, [(x - 2.7, y + 4.6), (x + 2.2, y + 4.6)], "#724536", 0.65)
    oval(0.0, 0.0, 8.25, 2.55, "#684335")
    oval(0.0, -0.15, 7.8, 2.25, "#dfac79")
    oval(0.0, -0.36, 6.85, 1.77, "#987453")
    oval(0.1, -0.18, 6.43, 1.38, "#d2c29a")
    line(d, [(x + 2, y - 0.93), (x + 4.8, y - 0.8), (x + 5.3, y - 0.5)], "#fff1ce", 0.45)


def drawer(f):
    im = Image.new("RGBA", slip.SIZE)
    if f <= OPEN:
        return im
    d = ImageDraw.Draw(im)

    def points(pairs):
        return [attached(f, p) for p in pairs]

    def face(pairs, color):
        poly(d, points(pairs), color)

    def edge(pairs, color, width=0.5):
        line(d, points(pairs), color, width)

    # 前板底边靠抽屉两侧的木轨，后端始终留在桌内。
    face(TRAY_TOP, "#513b35")
    face(((141.5, 120.0), (148.9, 111.2), (180.8, 111.2), (173.7, 120.0)), "#a47753")
    edge(((142.2, 119.8), (148.9, 112.0), (177.5, 112.0)), "#d09a69", 0.55)
    edge(((143.9, 119.1), (172.7, 119.1)), "#845941", 0.45)
    face(((140.4, 120.4), (174.3, 120.4), (174.0, 123.2), (141.0, 123.2)), "#573a36")
    edge(((141.3, 120.6), (173.9, 120.6)), "#bc8358", 0.7)
    edge(((142.0, 122.0), (172.0, 122.0)), "#93634b", 0.6)
    gx, gy = handle(f)
    line(
        d,
        [attached(f, (157.2, 120.9)), (gx - 1.05, gy), (gx + 0.85, gy), attached(f, (161.7, 120.9))],
        "#493736",
        0.8,
    )
    line(d, [(gx - 0.7, gy), (gx + 0.7, gy)], "#b68a59", 0.42)
    bowl(d, attached(f, MOUTH))
    # 一瓣破开的蛋壳搁在木板上，底端落在投影里。
    sx, sy = attached(f, SHELL)
    ellipse(d, (sx - 3.0, sy + 0.6, sx + 2.6, sy + 1.5), "#785d48")
    shell = (
        (-2.9, -1.7),
        (-1.9, -0.95),
        (-1.1, -2.2),
        (-0.2, -1.36),
        (0.8, -2.35),
        (1.55, -1.1),
        (2.75, -1.65),
        (2.4, -0.1),
        (1.25, 1.03),
        (-0.65, 1.16),
        (-2.2, 0.33),
    )
    poly(d, [(sx + u, sy + v) for u, v in shell], "#71594d")
    poly(d, [(sx + u * 0.87, sy + v * 0.82 - 0.10) for u, v in shell], "#f2e2bf")
    line(
        d,
        [(sx - 1.8, sy - 0.8), (sx - 0.9, sy - 1.5), (sx + 0.1, sy - 0.7), (sx + 0.8, sy - 1.65)],
        "#bc9d7f",
        0.45,
    )
    return trim_to_drawer(im)


def sponge_and_liquid(f, *, center=None, pressure=0.0, rim_light=0.0):
    im = Image.new("RGBA", slip.SIZE)
    if f <= OPEN:
        return im
    x, y = sponge(f) if center is None else center
    d = ImageDraw.Draw(im)
    a = wet(f)

    def tint(dry, soaked):
        return tuple(round(v + (z - v) * a) for v, z in zip(dry, soaked))

    squeeze = 1 - 0.12 * t.eased(f, 279, HOLD) * (1 - t.eased(f, 292, 305)) - 0.11 * pressure

    def p(u, v):
        return x + u * (2 - squeeze), y + v * squeeze

    outline = (
        (-3.85, -0.65),
        (-3.3, -1.6),
        (-2.0, -1.65),
        (-1.25, -2.15),
        (0.2, -1.95),
        (1.05, -2.12),
        (2.8, -1.62),
        (3.5, -0.62),
        (3.3, 0.45),
        (2.5, 1.38),
        (1.15, 1.55),
        (0.43, 2.02),
        (-1.7, 2.0),
        (-2.35, 1.35),
        (-3.4, 1.1),
    )
    poly(d, [p(u, v) for u, v in outline], tint((136, 92, 49), (99, 77, 47)))
    poly(d, [p(u * 0.92, v * 0.81 - 0.24) for u, v in outline], tint((229, 182, 103), (169, 145, 75)))
    line(d, [p(-2.7, -1.0), p(-1.5, -1.6), p(-0.5, -1.6)], tint((249, 210, 137), (210, 183, 103)), 0.57)
    for u, v, r in (
        (-2.2, 0.0, 0.5),
        (-0.65, -0.6, 0.55),
        (0.8, 0.48, 0.65),
        (2.0, -0.7, 0.4),
        (-1.4, 0.85, 0.38),
    ):
        cx, cy = p(u, v)
        ellipse(d, (cx - r, cy - r * 0.68, cx + r, cy + r * 0.68), tint((167, 118, 61), (111, 98, 55)))
    if center is None and f >= DIP and y + HALF_H > MOUTH[1]:
        # 浸入的部分沉到半透明液面下，最后才由近侧碗沿遮住。
        alpha = im.getchannel("A")
        immersed = Image.new("L", slip.SIZE)
        ImageDraw.Draw(immersed).rectangle((0, round(MOUTH[1] * S), im.width, im.height), fill=128)
        milk = Image.new("RGBA", slip.SIZE, "#cbbc96")
        im.paste(milk, (0, 0), ImageChops.multiply(alpha, immersed))
        rx, ry = MOUTH
        ImageDraw.Draw(im).arc(
            xy(rx - 8.0, ry - 2.35, rx + 8.0, ry + 2.35), 0, 180, fill="#e7bb86", width=3
        )
        cap = ImageDraw.Draw(im)
        cap.rectangle(xy(x - 4.5, ry + 2.55, x + 4.5, ry + 4.0), fill=(0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if 0 < rim_light < 1:
        width = 1.4 + 4.4 * rim_light
        bx, by = MOUTH
        tone = tuple(round(a + (b - a) * rim_light) for a, b in zip((248, 229, 181), (212, 196, 154)))
        d.arc(xy(bx - width, by - 0.25 * width, bx + width, by + 0.25 * width), 5, 155, fill=tone, width=2)
    for begin, duration in ((STOP, 9), (TOUCH, 13), (299, 9), (IMPACT, 14)):
        age = f - begin
        if 0 <= age < duration:
            phase = (age + 1) / duration
            rx = 1.2 + 4.8 * phase
            cx, cy = attached(f, MOUTH)
            tone = tuple(round(u + (v - u) * phase) for u, v in zip((255, 238, 190), (211, 195, 153)))
            d.arc(xy(cx - rx, cy - 0.27 * rx, cx + rx, cy + 0.27 * rx), 14, 160, fill=tone, width=2)
    if 312 <= f < RELEASE:
        size = 0.30 + 0.47 * t.eased(f, 312, RELEASE)
        bx, by = DROP_START
        ellipse(d, (bx - size, by - size - 0.24, bx + size, by + size), "#f5e6b9")
    falling = drop(f)
    if falling and f < IMPACT:
        bx, by = falling
        poly(
            d,
            [
                (bx, by - 0.72),
                (bx + 0.63, by + 0.15),
                (bx + 0.42, by + 0.52),
                (bx - 0.44, by + 0.52),
                (bx - 0.65, by + 0.12),
            ],
            "#fff0c4",
        )
    return trim_to_drawer(im, f < PICK)
