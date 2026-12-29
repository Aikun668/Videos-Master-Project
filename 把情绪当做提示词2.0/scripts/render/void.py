# -*- coding: utf-8 -*-
"""scene_void（概念空间）：平涂浅暖色墙面加一条地面，不放家具。比喻小道具直接画在人物身边。

风格按 2026-12-22 用户确认的《AI调侃》画法：大块平涂、#18181b 描边、柔和低饱和，
不用渐变背景、光晕和整屏闪色。
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

import glyphs as G
from canvas import Background, View, blit_rows, hex_rgb

X0, X1, Y0, Y1 = -40, 200, -30, 120
GROUND = 70.0

C = {k: hex_rgb(v) for k, v in {
    "out": "#18181b", "wall": "#efe7da", "wall_line": "#e6dccb",
    "floor": "#d9c3a2", "floor_hi": "#e6d2b2", "floor_seam": "#c8af8b",
    "white": "#ffffff", "paper": "#fbf7ef", "red": "#f04438", "red_soft": "#f6a49b",
    "grey": "#9aa0a8", "grey_d": "#7b828b", "grey_l": "#d6d9dd", "ink": "#4a4f57",
    "gold": "#ffe078", "gold_d": "#e0b84a", "green": "#5fae6e",
    "box": "#d8a877", "box_d": "#b98a5d", "box_top": "#e7bf92", "tape": "#efd9b4",
    "frame": "#b98a5d", "night": "#2c3a59", "desk": "#d8a877",
    "lamp": "#fff1c4", "screen": "#f4f6f8", "dot_blue": "#7fa6c2",
}.items()}


@lru_cache(maxsize=1)
def bg() -> Background:
    img = np.zeros((Y1 - Y0, X1 - X0, 3), np.float32)

    def fill(x0, y0, x1, y1, col):
        img[max(int(y0) - Y0, 0):max(int(y1) - Y0, 0), max(int(x0) - X0, 0):max(int(x1) - X0, 0)] = col

    g = int(GROUND)
    fill(X0, Y0, X1, g, C["wall"])
    for x in range(X0 + 4, X1, 12):
        fill(x, Y0, x + 1, g - 1, C["wall_line"])
    fill(X0, g, X1, Y1, C["floor"])
    fill(X0, g, X1, g + 1, C["floor_hi"])
    for i, y in enumerate(range(g + 7, Y1, 7)):
        fill(X0, y, X1, y + 1, C["floor_seam"])
        for x in range(X0 + (i % 2) * 13, X1, 26):
            fill(x, y - 6, x + 1, y, C["floor_seam"])
    return Background(np.clip(img, 0, 255), X0, Y0)


# ---------------------------------------------------------------- 基础图形
def box(v: View, x: float, y: float, w: float, h: float, fill, line=None, lw: float = 1.0) -> None:
    v.rect(x, y, w, h, line if line is not None else C["out"])
    v.rect(x + lw, y + lw, w - 2 * lw, h - 2 * lw, fill)


def disc(v: View, cx: float, cy: float, r: float, col) -> None:
    for k in range(-math.ceil(r), math.ceil(r) + 1):
        half = math.sqrt(max(0.0, r * r - (k + 0.5) ** 2))
        if half > 0:
            v.rect(cx - half, cy + k, 2 * half, 1, col)


def ring(v: View, cx: float, cy: float, r: float, col, width: float = 1.0, frac: float = 1.0,
         start: float = -math.pi / 2) -> None:
    """画圆环（逐格），frac 控制画到几成（红圈一笔画出）。"""
    n = max(12, int(2 * math.pi * r * 2))
    for i in range(int(n * frac)):
        a = start + 2 * math.pi * i / n
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        v.rect(round((x - width / 2) * 2) / 2, round((y - width / 2) * 2) / 2, width, width, col)


def dashed_rect(v: View, x: float, y: float, w: float, h: float, col, dash: float = 1.5, gap: float = 1.0) -> None:
    step = dash + gap
    k = 0.0
    while k < w:
        d = min(dash, w - k)
        v.rect(x + k, y, d, 0.75, col)
        v.rect(x + k, y + h - 0.75, d, 0.75, col)
        k += step
    k = 0.0
    while k < h:
        d = min(dash, h - k)
        v.rect(x, y + k, 0.75, d, col)
        v.rect(x + w - 0.75, y + k, 0.75, d, col)
        k += step


# ---------------------------------------------------------------- 符号
QMARK = (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#..")
EXCL = ("#", "#", "#", "#", ".", "#")
CHECK = ("......#", ".....##", "#...##.", "##.##..", ".###...", "..#....")
CROSS = ("#...#", "##.##", ".###.", "##.##", "#...#")
STAR = ("...#...", "...#...", "..###..", "#######", ".#####.", ".##.##.", "#.....#")
FINGER = (                    # 指向右边的手势图标：伸出食指，三根手指蜷着
    "....#########..",
    "...#yyyyyyyyy#.",
    "...#yyyyyyyyyy#",
    "####yyy########",
    "#yy#yyy#.......",
    "#yy#yyyy#......",
    "#yyyyyyyy#.....",
    ".#yyyyyyy#.....",
    "..#######......",
)
FINGER_PAL = {"#": C["out"], "y": hex_rgb("#ffe078")}


def symbol(v: View, rows, col, cx: float, cy: float, scale: float = 1.0) -> None:
    if scale > 0.05:
        blit_rows(v, rows, {"#": col}, cx, cy, 1.0, scale, anchor="c")


def finger(v: View, x: float, y: float, scale: float = 1.0, flip: bool = False) -> None:
    rows = tuple(r[::-1] for r in FINGER) if flip else FINGER
    if scale > 0.05:
        blit_rows(v, rows, FINGER_PAL, x, y, 1.0, scale, anchor="c")


def bubble(v: View, cx: float, cy: float, rw: float, rh: float, tail: tuple[float, float] | None,
           scale: float = 1.0, fill=None) -> None:
    """白色念头泡，带两颗小圆点连到 tail。"""
    if scale <= 0.05:
        return
    fill = fill if fill is not None else C["white"]
    rw, rh = rw * scale, rh * scale
    if tail is not None:
        for p, r in ((0.55, 1.2), (0.82, 0.8)):
            bx, by = cx + (tail[0] - cx) * p, cy + (tail[1] - cy) * p
            v.rect(bx - r - 0.5, by - r - 0.5, 2 * r + 1, 2 * r + 1, C["out"])
            v.rect(bx - r, by - r, 2 * r, 2 * r, fill)
    for k in range(-int(rh) - 1, int(rh) + 2):
        half = (rw + 1) * math.sqrt(max(0.0, 1 - (k / (rh + 1)) ** 2))
        if half > 0:
            v.rect(cx - half, cy + k - 0.5, 2 * half, 1, C["out"])
    for k in range(-int(rh), int(rh) + 1):
        half = rw * math.sqrt(max(0.0, 1 - (k / rh) ** 2))
        if half > 0:
            v.rect(cx - half, cy + k - 0.5, 2 * half, 1, fill)


def scribble(v: View, cx: float, cy: float, seed: int, col=None, size: float = 4.0) -> None:
    """一团乱线（还没想清楚的念头）：几段折线，seed 不同形状不同。"""
    col = col if col is not None else C["ink"]
    rng = np.random.default_rng(seed)
    pts = [(cx + rng.uniform(-size, size), cy + rng.uniform(-size * 0.6, size * 0.6)) for _ in range(7)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            v.rect(round(x * 2) / 2, round(y * 2) / 2, 0.5, 0.5, col)


def ai_node(v: View, cx: float, cy: float, blink: bool = False, dx: float = 0.0) -> None:
    """AI：灰色圆点，中间一只小眼睛。全片外观不变。"""
    cx += dx
    disc(v, cx, cy, 5.5, C["out"])
    disc(v, cx, cy, 4.5, C["grey"])
    disc(v, cx - 1.2, cy - 1.4, 1.6, C["grey_l"])
    if blink:
        v.rect(cx - 1.5, cy, 3, 0.75, C["out"])
    else:
        v.rect(cx - 0.75, cy - 1, 1.5, 2, C["out"])


def output_card(v: View, x: float, y: float, w: float = 12.0, h: float = 7.0, alpha: float = 1.0) -> None:
    """AI 的输出：白卡，三行灰字条。"""
    if alpha <= 0.02:
        return
    v.rect(x, y, w, h, C["out"], alpha)
    v.rect(x + 1, y + 1, w - 2, h - 2, C["paper"], alpha)
    for k, bw in enumerate((w - 4, w - 6, w - 5)):
        if 2 + k * 1.6 < h - 2:
            v.rect(x + 2, y + 2 + k * 1.6, bw, 0.75, C["grey"], alpha)


def memory_frame(v: View, x: float, y: float, scale: float = 1.0) -> None:
    """墙上的小画：昨晚的桌面。夜色背景、一张桌子、一块屏幕上几条红边消息。"""
    if scale <= 0.05:
        return
    w, h = 26 * scale, 18 * scale
    x0, y0 = x - w / 2, y - h / 2
    box(v, x0, y0, w, h, C["night"], C["frame"], 1.5 * scale)
    s = scale
    v.rect(x0 + 3 * s, y0 + 13 * s, 20 * s, 1.2 * s, C["desk"])                # 桌面
    box(v, x0 + 8 * s, y0 + 3.5 * s, 11 * s, 8 * s, C["screen"], C["out"], 0.75 * s)  # 屏幕
    for k, (bw, red) in enumerate(((6, False), (7, True), (5, True))):
        col = C["red"] if red else C["grey"]
        bx = x0 + (9.5 if not red else 17.5 - bw) * s
        v.rect(bx, y0 + (5 + k * 2) * s, bw * s, 1.0 * s, col)
    v.rect(x0 + 21 * s, y0 + 3 * s, 1.2 * s, 1.2 * s, C["lamp"])              # 台灯一点光
    G.draw_small(v, "21:30", x0 + 2.5 * s, y0 + 2.5 * s, C["grey_l"], 0.3 * s)


def cardboard_box(v: View, x: float, ground: float, w: float = 20.0, h: float = 15.0,
                  dy: float = 0.0, lid_dy: float = 0.0, lid_dx: float = 0.0, lid_rot: int = 0,
                  shake: float = 0.0) -> tuple[float, float, float]:
    """纸箱 schrodinger_box：箱身 + 两片箱盖。返回 (箱口左 x, 箱口 y, 箱宽)。
    lid_dy < 0 时箱盖飞起；lid_rot 是箱盖翻转的格数（只做 0/1/2 三档，像素风不转任意角度）。"""
    x += shake
    top = ground - h + dy
    box(v, x, top, w, h, C["box"])
    v.rect(x + 1, top + 1, w - 2, 1, C["box_top"])
    v.rect(x + w / 2 - 1.5, top + 1, 3, h - 2, C["tape"])                     # 胶带
    v.rect(x + 2, top + h - 3, w - 4, 1, C["box_d"])
    lx, ly = x + lid_dx, top - 2 + lid_dy
    if lid_rot == 0:
        box(v, lx - 1, ly, w + 2, 3, C["box_top"])
        v.rect(lx + w / 2 - 1.5, ly + 1, 3, 1, C["tape"])
    else:
        lw, lh = (w + 2) * (0.6 if lid_rot == 1 else 0.3), 3 + (2 if lid_rot == 1 else 5)
        box(v, lx + (w + 2 - lw) / 2 - 1, ly - lh / 2, lw, lh, C["box_top"])
    return x, top, w


def shadow(v: View, cx: float, ground: float, w: float, alpha: float = 0.18) -> None:
    if alpha > 0.01:
        v.rect(cx - w / 2, ground - 0.3, w, 1.0, C["out"], alpha)
