# -*- coding: utf-8 -*-
"""第二组（镜头 5–8）用到的道具与特效。ID 与分镜文档的素材总表一致。"""
from __future__ import annotations

import math

import props as P
from canvas import View, blit_rows, hex_rgb, pal_key, tile

OUT = P.OUTLINE
RED = hex_rgb("#f04438")
SKIN = hex_rgb("#ffe078")
SWEAT = hex_rgb("#9cd4f5")
GREEN = hex_rgb("#39d353")
TERM_BG = hex_rgb("#0d1117")
NIGHT = hex_rgb("#2b2340")


def text_width(s: str) -> int:
    return sum(len(P.FONT[c][0]) + 1 for c in s) - 1


def draw_label(v: View, s: str, cx: float, cy: float, color, scale: float = 1.0) -> None:
    blit_rows(v, P.text_rows(s), {"#": color}, cx, cy, 1.0, scale, "c")


# ---------------------------------------------------------------- rose（灰色世界）
ROSE = (
    ".#####.",
    "#lwlll#",
    "#llddl#",
    "#ldlll#",
    ".#####.",
    "..##.#.",
    "...#g#.",
    "..#g##.",
    "...#g#.",
    "...#g#.",
    "....#..",
)
ROSE_PAL = {"#": hex_rgb("#202024"), "l": hex_rgb("#e8e8ec"), "w": hex_rgb("#ffffff"),
            "d": hex_rgb("#a4a4ab"), "g": hex_rgb("#8a8a92")}


def draw_rose(v: View, x: float, y: float) -> None:
    """(x, y) 是花茎底端（握在手里的位置）。灰色世界里用最亮的灰加黑描边，让花跳出来。"""
    blit_rows(v, ROSE, ROSE_PAL, x - 4.5, y - 10.5)


# ---------------------------------------------------------------- fx_tears：两道卡通泪水瀑布
def draw_tears(v: View, ex: float, ey: float, t: float, color, ground: float) -> None:
    """从眼睛 (ex, ey) 向两侧抛出两道抛物线水流，落到地面为止。"""
    for side in (-1, 1):
        for k in range(16):
            ph = ((t * 2.2) + k / 16) % 1.0
            x = ex + side * (3 + 14 * ph)
            y = ey - 3 * math.sin(ph * math.pi * 0.6) + 26 * ph * ph
            if y < ground - 0.5:
                v.rect(x - 0.8, y - 0.8, 1.6, 1.6, color, 0.95)


# ---------------------------------------------------------------- card_200
def draw_card(v: View, cx: float, cy: float, flip: float) -> None:
    """flip 0..1：0 是正面「PRO」，1 是背面「$200」，中间横向压扁翻面。"""
    w, h = 12.0, 8.0
    sx = abs(math.cos(flip * math.pi))
    back = flip >= 0.5
    ww = max(0.6, w * sx)
    face = hex_rgb("#26a641") if back else hex_rgb("#6c3bd6")
    v.rect(cx - ww / 2 - 1, cy - h / 2 - 1, ww + 2, h + 2, OUT)
    v.rect(cx - ww / 2, cy - h / 2, ww, h, face)
    v.rect(cx - ww / 2, cy - h / 2, ww, 1, hex_rgb("#ffffff"), 0.35)
    if sx > 0.75:
        if back:
            draw_label(v, "$200", cx, cy + 0.5, hex_rgb("#ffffff"))
        else:
            draw_label(v, "PRO", cx, cy + 0.5, P.YELLOW)


# ---------------------------------------------------------------- 气泡
def draw_round_bubble(v: View, cx: float, cy: float, rw: float, rh: float, scale: float,
                      fill=(250, 250, 250), outline=OUT, dashed: bool = False,
                      tail: tuple[float, float] | None = None) -> None:
    """像素椭圆气泡。tail 是尾巴三个小圆点指向的点。"""
    if scale <= 0.05:
        return
    rw, rh = rw * scale, rh * scale
    if tail is not None:
        tx, ty = tail
        for k, r in enumerate((1.6, 1.1, 0.7)):
            p = 0.45 + 0.2 * k
            bx, by = cx + (tx - cx) * p, cy + (ty - cy) * p
            v.rect(bx - r - 0.5, by - r - 0.5, 2 * r + 1, 2 * r + 1, outline)
            v.rect(bx - r, by - r, 2 * r, 2 * r, fill)
    rows = int(math.ceil(rh))
    for yy in range(-rows, rows + 1):
        half = rw * math.sqrt(max(0.0, 1 - (yy / rh) ** 2))
        if half <= 0:
            continue
        v.rect(cx - half - 1, cy + yy - 0.5, 2 * half + 2, 1, outline)
    for yy in range(-rows + 1, rows):
        half = rw * math.sqrt(max(0.0, 1 - (yy / (rh - 1)) ** 2)) - 1 if rh > 1 else 0
        if half <= 0:
            continue
        v.rect(cx - half, cy + yy - 0.5, 2 * half, 1, fill)
    if dashed:   # 梦话泡泡：外圈每隔两格挖掉一格，读作虚线
        n = int(2 * math.pi * rw / 2)
        for k in range(0, n, 2):
            a = 2 * math.pi * k / n
            v.rect(cx + (rw + 0.5) * math.cos(a) - 0.6, cy + (rh + 0.0) * math.sin(a) - 0.6, 1.2, 1.2, fill)


BROKEN_HEART = (
    ".##.##.",
    "#ll#ll#",
    "#ll#ll#",
    ".#l#l#.",
    "..##l#.",
    "...#...",
)
BROKEN_PAL = {"#": hex_rgb("#3a3a40"), "l": hex_rgb("#a4a4ab")}

BAR_HERO_SCALE = 0.42


def draw_bar_dream(v: View, cx: float, cy: float, scale: float, hero_pose, hero_pal) -> None:
    """鬼混泡泡里的内容：霓虹 BAR 招牌下站着一个小 hero。"""
    if scale <= 0.3:
        return
    s = scale
    v.rect(cx - 9 * s, cy - 8 * s, 18 * s, 7 * s, hex_rgb("#2b2340"))
    draw_label(v, "BAR", cx, cy - 4.5 * s, hex_rgb("#ff8fb1"), s)
    sc = BAR_HERO_SCALE * s
    t = tile(hero_pose.rows, pal_key(hero_pal), round(sc * 8) / 8)
    v.blit(t, cx - hero_pose.anchor * sc, cy + 9 * s - 27 * sc)


# ---------------------------------------------------------------- fx_red_x
def draw_red_x(v: View, cx: float, cy: float, size: float, alpha: float = 1.0) -> None:
    if size <= 0.3:
        return
    n = int(round(size))
    for k in range(-n, n + 1):
        for d in (-1, 0, 1):
            v.rect(cx + k - 1.5, cy + k + d - 1.5, 3, 3, OUT, alpha)
            v.rect(cx + k - 1.5, cy - k + d - 1.5, 3, 3, OUT, alpha)
    for k in range(-n + 1, n):
        v.rect(cx + k - 1, cy + k - 1, 2, 2, RED, alpha)
        v.rect(cx + k - 1, cy - k - 1, 2, 2, RED, alpha)


# ---------------------------------------------------------------- fx_vein / fx_steam / fx_sweat
VEIN = ("rr.rr", "r...r", ".....", "r...r", "rr.rr")


def draw_vein(v: View, cx: float, cy: float, scale: float = 1.0) -> None:
    if scale > 0.05:
        blit_rows(v, VEIN, {"r": RED}, cx, cy, 1.0, scale, "c")


def draw_steam(v: View, cx: float, top: float, t: float) -> None:
    """头顶冒白汽：两团带灰边的小方块一边上升一边变淡，循环 0.6 秒（浅色墙上也看得清）。"""
    for k, dx in enumerate((-4, 4)):
        ph = (t / 0.6 + k * 0.5) % 1.0
        y = top - 2 - 8 * ph
        size = 2.5 + 2 * ph
        a = 0.95 * (1 - ph)
        for w, h, col in ((size + 1.2, size - 0.4, (150, 150, 162)), (size - 0.4, size + 1.2, (150, 150, 162)),
                          (size, size - 1.6, (255, 255, 255)), (size - 1.6, size, (255, 255, 255))):
            v.rect(cx + dx - w / 2, y - h / 2, w, h, col, a)


SWEAT_DROP = (".#.", "#d#", "#d#", ".#.")


def draw_sweat(v: View, x: float, y: float) -> None:
    blit_rows(v, SWEAT_DROP, {"#": OUT, "d": SWEAT}, x, y)


FIST = (".##.", "#yy#", "#yy#", ".##.")


def draw_fist(v: View, cx: float, cy: float) -> None:
    blit_rows(v, FIST, {"#": OUT, "y": SKIN}, cx, cy, 1.0, 1.0, "c")


def draw_arm(v: View, x0: float, y0: float, x1: float, y1: float, sleeve) -> None:
    """卡通软管手臂：从肩 (x0, y0) 到拳 (x1, y1)，描边 3 格、袖子 1.6 格。"""
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.5))
    for k in range(n + 1):
        x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
        v.rect(x - 1.5, y - 1.5, 3, 3, OUT)
    for k in range(n + 1):
        x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
        v.rect(x - 0.8, y - 0.8, 1.6, 1.6, sleeve)


# ---------------------------------------------------------------- terminal 弹窗
def draw_terminal(v: View, x: float, y: float, w: float, h: float, text: str, cursor: bool,
                  tail: tuple[float, float] | None = None, scale: float = 1.0) -> None:
    """终端窗口：标题栏三个圆点，正文绿色提示符和文字。scale 用于弹出动画。"""
    if scale <= 0.05:
        return
    cx, cy = x + w / 2, y + h / 2
    w, h = w * scale, h * scale
    x, y = cx - w / 2, cy - h / 2
    if tail is not None and scale > 0.9:
        tx, ty = tail
        for k in range(int(ty - (y + h))):
            yy = y + h + k
            xx = cx + (tx - cx) * k / max(1, ty - (y + h))
            v.rect(xx - 1, yy, 2, 1, OUT)
    v.rect(x - 1, y - 1, w + 2, h + 2, OUT)
    v.rect(x, y, w, h, TERM_BG)
    v.rect(x, y, w, 3, hex_rgb("#30363d"))
    for k, col in enumerate(("#f04438", "#f4a33e", "#26a641")):
        v.rect(x + 1.5 + 2.5 * k, y + 1, 1, 1, hex_rgb(col))
    if scale < 0.95:
        return
    s = "> " + text + ("_" if cursor else "")
    blit_rows(v, P.text_rows(s), {"#": GREEN}, x + 3, y + 5)


# ---------------------------------------------------------------- 卧室：床、床头柜、门、挂钟
def draw_wall_clock(v: View, cx: float, cy: float, minute: float, hour: float) -> None:
    r = 5.5
    for yy in range(-6, 7):
        half = math.sqrt(max(0.0, 36 - yy * yy))
        v.rect(cx - half, cy + yy - 0.5, 2 * half, 1, OUT)
    for yy in range(-5, 6):
        half = math.sqrt(max(0.0, 25 - yy * yy))
        v.rect(cx - half, cy + yy - 0.5, 2 * half, 1, hex_rgb("#e9e4f2"))
    for k in range(12):
        a = k * math.pi / 6
        v.rect(cx + 4.2 * math.sin(a) - 0.4, cy - 4.2 * math.cos(a) - 0.4, 0.8, 0.8, hex_rgb("#8a84a0"))
    for ang, length, col in ((minute / 60 * 2 * math.pi, 4.0, OUT), (hour / 12 * 2 * math.pi, 2.6, RED)):
        for k in range(int(length * 2) + 1):
            d = k / 2
            v.rect(cx + d * math.sin(ang) - 0.5, cy - d * math.cos(ang) - 0.5, 1, 1, col)
    v.rect(cx - 0.5, cy - 0.5, 1, 1, OUT)
    _ = r


def draw_zzz(v: View, x: float, y: float, t: float, alpha: float = 1.0) -> None:
    z = ("####", "..#.", ".#..", "####")
    for k in range(3):
        ph = (t / 1.4 + k / 3) % 1.0
        a = alpha * (1 - ph) * min(1.0, ph * 6)
        blit_rows(v, z, {"#": hex_rgb("#e9e4f2")}, x + 3 * k + 5 * ph, y - 9 * ph - 2 * k, a,
                  0.7 + 0.4 * ph)


def draw_new_tag(v: View, cx: float, cy: float, scale: float) -> None:
    if scale <= 0.05:
        return
    w, h = 15 * scale, 7 * scale
    v.rect(cx - w / 2 - 1, cy - h / 2 - 1, w + 2, h + 2, OUT)
    v.rect(cx - w / 2, cy - h / 2, w, h, RED)
    if scale > 0.8:
        draw_label(v, "NEW", cx, cy + 0.5, hex_rgb("#ffffff"), scale)


def draw_chip_question(v: View, cx: float, cy: float) -> None:
    """梦话泡泡内容：一枚芯片徽章加一个问号。"""
    P.draw_badge(v, "llm", cx - 4, cy, True, 0.9)
    draw_label(v, "?", cx + 6, cy, OUT, 1.4)
