# -*- coding: utf-8 -*-
"""屏幕外的小部件：青筋、念头泡（灯泡）、杯子热气。都是平涂加 #18181b 描边。"""
from __future__ import annotations

import math

from canvas import View, blit_rows, hex_rgb
from chat import BULB, BULB_PAL

OUT = hex_rgb("#18181b")
WHITE = hex_rgb("#ffffff")
RED = hex_rgb("#f04438")
STEAM = hex_rgb("#f3f5f7")

VEIN = (
    "..r.r..",
    "..r.r..",
    "rr...rr",
    ".......",
    "rr...rr",
    "..r.r..",
    "..r.r..",
)

def draw_vein(v: View, cx: float, cy: float, scale: float, color=RED) -> None:
    if scale > 0.05:
        blit_rows(v, VEIN, {"r": color}, cx, cy, 1.0, scale, anchor="c")


FAR_LIT = hex_rgb("#f2d48a")      # 对面楼亮着的窗
FAR_DARK = hex_rgb("#151b2e")     # 灭掉的窗
SMOKE = hex_rgb("#c9ced6")        # 头顶冒的烟，冷灰，夜里不刺眼

# 对面窗口冒的小怒气符号：一个「#」形的红色十字纹，比 kun 的青筋小
ANGER = (
    ".r.r.",
    "rrrrr",
    ".r.r.",
    "rrrrr",
    ".r.r.",
)


def draw_far_windows(v: View, windows, lit: tuple[bool, ...], anger: tuple[float, ...]) -> None:
    """对面楼的三扇窗：亮着画暖黄，灭了画深蓝；anger[i] > 0 时在窗上方冒怒气符号。"""
    for (x, y), on, a in zip(windows, lit, anger):
        v.rect(x, y, 2, 2, FAR_LIT if on else FAR_DARK)
        if a > 0.05:
            blit_rows(v, ANGER, {"r": RED}, x + 1, y - 2.5, 1.0, 0.5 * a, anchor="c")


def draw_smoke(v: View, cx: float, top: float, t0: float, t: float, burst: float = 0.0) -> None:
    """头顶冒烟：两缕方块烟往上升。burst > 0 时（被呛到）烟团向两边喷散。"""
    age = t - t0
    if age < 0:
        return
    for k, side in enumerate((-1.0, 1.0)):
        for j in range(3):
            p = min(1.0, max(0.0, age * 2.2 - j * 0.35))
            if p <= 0:
                continue
            spread = burst * (1.5 + j)
            x = cx + side * (0.8 + spread) + (0.4 if (j + k) % 2 else -0.4)
            y = top - 1 - p * 4 - j * 1.2 + burst * j * 0.5
            size = 1.5 + 0.5 * (j == 0) + 0.5 * burst
            v.rect(round(x * 2) / 2, round(y * 2) / 2, size, size, SMOKE, 0.85 * (1 - 0.35 * j) * (1 - 0.5 * burst))


def _ellipse(v, cx, cy, rw, rh, color) -> None:
    for k in range(-int(rh), int(rh) + 1):
        half = rw * math.sqrt(max(0.0, 1 - (k / rh) ** 2))
        if half > 0:
            v.rect(cx - half, cy + k - 0.5, 2 * half, 1, color)


BULB_DIM = {**BULB_PAL, "y": hex_rgb("#8c8a7e"), "w": hex_rgb("#b4b2a8")}   # 灭着的灯泡


def draw_thought(v: View, cx: float, cy: float, scale: float, tail: tuple[float, float],
                 fill=WHITE, lit: bool = True) -> None:
    """白色念头泡，里面一只灯泡；两颗小圆点从泡底连到 tail（kun 的头顶）。lit=False 时灯泡是灭的。"""
    if scale <= 0.05:
        return
    rw, rh = 6.5 * scale, 5.5 * scale
    for p, r in ((0.55, 1.3), (0.8, 0.9)):
        bx, by = cx + (tail[0] - cx) * p, cy + (tail[1] - cy) * p
        v.rect(bx - r - 0.5, by - r - 0.5, 2 * r + 1, 2 * r + 1, OUT)
        v.rect(bx - r, by - r, 2 * r, 2 * r, fill)
    _ellipse(v, cx, cy, rw + 1, rh + 1, OUT)
    _ellipse(v, cx, cy, rw, rh, fill)
    blit_rows(v, BULB, BULB_PAL if lit else BULB_DIM, cx, cy, 1.0, scale, anchor="c")


def draw_steam(v: View, x: float, top: float, t: float, color=STEAM) -> None:
    """两缕热气：一格一格往上冒，左右轻轻摆，越高越淡。"""
    for k, phase in enumerate((0.0, 0.55)):
        for j in range(3):
            p = ((t * 0.9 + phase + j / 3) % 1.0)
            y = top - p * 7
            dx = math.sin((p + k) * math.pi * 2) * 0.8
            v.rect(round((x + k * 2.5 + dx) * 2) / 2, round(y * 2) / 2, 1, 1, color, 0.75 * (1 - p))
