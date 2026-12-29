"""2B 的小纸条。所有点都用 2A 的书桌坐标；原书始终由 2A 原画绘制。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

from PIL import Image, ImageChops, ImageDraw

import preview_2a as art  # noqa: F401 -- 加载镜头 1 的素材路径
import assets as habits
import timeline_2a as t

S = 4
W, H, TEX = 18, 20, 8
SIZE = (320 * S, 180 * S)
ROWS = (2.5, 6.25, 10.0, 13.75, 17.5)
STROKES = ((262, 274), (283, 295), (304, 317), (326, 339))
PULSES = (130, 154, 180)  # 原声三个「不」字，33.92 / 34.72 / 35.60
OPEN, FLAT = 30, 62
FLIP, LANDED = 219, 246
CATCH = (173.0, 108.4)
WORK = (164.8, 109.4)


def xy(point):
    return tuple(round(v * S) for v in point)


def pen_uv(row, progress):
    v = ROWS[row]
    points = ((1.40, v - 0.38), (2.42, v + 0.93), (4.52, v - 1.00))
    if progress < 0.32:
        return t.mix(points[0], points[1], progress / 0.32)
    return t.mix(points[1], points[2], (progress - 0.32) / 0.68)


@dataclass(frozen=True)
class Slip:
    q: tuple[float, float]  # 纸条靠大白的近角
    fold: float
    turn: float

    def point(self, u, v):
        # 纸面两轴沿桌面投影。展开旧纸条时近半页贴桌，翻面时整张纸沿长轴滚过去。
        depth, z = v, 0.0
        if self.fold and v < H / 2:
            span = H / 2 - v
            depth = H / 2 - span * math.cos(self.fold)
            z = span * math.sin(self.fold)
        if self.turn:
            depth = H / 2 + (v - H / 2) * math.cos(self.turn)
            z = v * math.sin(self.turn)
        return (self.q[0] + u - 0.60 * (depth - H), self.q[1] + 0.14 * u + 0.52 * (depth - H) - 0.69 * z)

    def new_point(self, u, v):
        return self.point(u, H - v)

    def tab(self):
        return self.point(-1.65, H - 0.35)


def pose(f):
    q = t.path(
        f,
        (
            (0, (154.0, 103.5)),
            (18, (154.0, 103.5)),
            (34, (162.6, 105.1)),
            (52, CATCH),
            (209, CATCH),
            (221, WORK),
        ),
    )
    return Slip(q, math.pi * (1 - t.eased(f, OPEN, FLAT)), math.pi * t.eased(f, FLIP, LANDED))


def mark_steps(f):
    return tuple(round(24 * t.progress(f, lo, hi)) if f >= lo else -1 for lo, hi in STROKES)


@lru_cache(maxsize=160)
def texture(side, steps, red):
    im = Image.new("RGBA", (W * TEX, H * TEX), "#e9d5a7")
    d = ImageDraw.Draw(im)

    def pix(p):
        return tuple(round(k * TEX) for k in p)

    def line(pts, color, width):
        d.line([pix(p) for p in pts], fill=color, width=max(1, round(width * TEX)), joint="curve")

    d.rectangle((0, 0, im.width - 1, im.height - 1), outline="#8e7358", width=3)
    line([(0.55, 0.50), (17.35, 0.50)], "#fff0ca", 0.28)
    if side == "back":
        line([(1.1, 1.5), (1.1, 18.5)], "#c9af84", 0.38)
        return im
    for i, v in enumerate(ROWS):
        d.rectangle(pix((0.75, v - 1.42, 5.15, v + 1.42)), fill="#f8e8c0", outline="#856e53", width=3)
        if side == "old" and i == 2:
            for a, b in ((-1.0, 1.0), (1.0, -1.0)):
                line([(1.45, v + a), (4.55, v + b)], red, 0.70)
        p = 1.0 if side == "old" and i < 2 else steps[i] / 24 if side == "new" and i < 4 else -1.0
        if p >= 0:
            path = [pen_uv(i, 0)]
            if p > 0.32:
                path.append(pen_uv(i, 0.32))
            path.append(pen_uv(i, p))
            line(path, "#305f39", 0.83)
        glyph = habits.ICONS[habits.icon_of(i)]
        for y, glyph_row in enumerate(glyph):
            for x, k in enumerate(glyph_row):
                if k == "I":
                    u = 6.6 + x * 0.64
                    vv = v - 0.85 + y * 0.59
                    d.rectangle(pix((u, vv, u + 0.54, vv + 0.53)), fill="#896c46")
        line([(11.2, v - 0.25), (15.2 + (i % 2), v - 0.25)], "#ac9374", 0.38)
    return im


def panel(layer, paper, v0, v1, face, reverse, *, folded):
    a = paper.point(0, v0)
    b = paper.point(W, v0)
    c = paper.point(0, v1)
    e = paper.point(W, v1)
    ux, uy = (b[0] - a[0]) / W, (b[1] - a[1]) / W
    vx, vy = (c[0] - a[0]) / (v1 - v0), (c[1] - a[1]) / (v1 - v0)
    det = ux * vy - uy * vx
    if abs(det) < 0.018:
        ImageDraw.Draw(layer).line([xy(a), xy(e)], fill="#ad9170", width=2)
        return
    tex = face if det > 0 else reverse
    tex = tex.crop((0, round(v0 * TEX), W * TEX, round(v1 * TEX)))
    left = math.floor(S * min(p[0] for p in (a, b, c, e))) - 1
    top = math.floor(S * min(p[1] for p in (a, b, c, e))) - 1
    right = math.ceil(S * max(p[0] for p in (a, b, c, e))) + 1
    bottom = math.ceil(S * max(p[1] for p in (a, b, c, e))) + 1
    dx, dy = left / S - a[0], top / S - a[1]
    k = TEX / det
    inv = (
        k * vy / S,
        -k * vx / S,
        k * (dx * vy - dy * vx),
        -k * uy / S,
        k * ux / S,
        k * (dy * ux - dx * uy),
    )
    patch = tex.transform(
        (right - left, bottom - top), Image.Transform.AFFINE, inv, Image.Resampling.NEAREST
    )
    if folded:
        shade = round(27 * abs(math.sin(folded)))
        if shade:
            skin = patch.getchannel("A")
            patch = Image.blend(patch, Image.new("RGBA", patch.size, "#785647"), shade / 100)
            patch.putalpha(skin)
    layer.alpha_composite(patch, (left, top))


EMPTY = (-1,) * 4


def surface(f, paper, red=None):
    im = Image.new("RGBA", SIZE)
    if f < 18:
        return im
    if red is None:
        red = "#da6142" if 91 <= f <= 95 or 99 <= f <= 102 else "#ad4634" if f < 195 else "#986552"
    old = texture("old", EMPTY, red)
    if paper.turn:
        back = texture("new", mark_steps(f), None).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    else:
        back = texture("back", EMPTY, None)
    d = ImageDraw.Draw(im)
    for v0, v1 in ((H / 2, H), (0, H / 2)):
        # 一层窄投影标出纸边，翻面时投影留在桌面。
        flat = Slip(paper.q, 0.0, 0.0)
        source = [flat.point(u, v) for u, v in ((0, v0), (W, v0), (W, v1), (0, v1))]
        if f > 35:
            d.polygon([xy((x - 0.4, y + 0.65)) for x, y in source], fill=(79, 55, 44, 50))
    panel(im, paper, H / 2, H, old, back, folded=paper.turn)
    panel(im, paper, 0, H / 2, old, back, folded=paper.fold or paper.turn)
    tab = [
        paper.point(u, v)
        for u, v in ((-0.15, H - 1.4), (-1.95, H - 0.9), (-1.9, H + 0.05), (-0.05, H - 0.15))
    ]
    d.polygon([xy(pt) for pt in tab], fill="#925d48")
    if FLIP < f < LANDED:
        d.line([xy(paper.point(0, H)), xy(paper.point(W, H))], fill="#ffe9ba", width=2)
    return im


def lay_down(frame, picture, paper, book_mask, head_mask, red=None):
    layer = surface(frame, paper, red)
    alpha = layer.getchannel("A")
    if frame < 80:  # 从原书中抽出，完全离开书封后才可从上方翻回来。
        alpha = ImageChops.subtract(alpha, book_mask)
    alpha = ImageChops.subtract(alpha, head_mask)
    picture.paste(layer, (0, 0), alpha)
    return alpha
