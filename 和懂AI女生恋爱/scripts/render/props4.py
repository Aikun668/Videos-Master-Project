# -*- coding: utf-8 -*-
"""第四组（镜头 13–17）用到的背景、道具与特效。ID 与分镜文档的素材总表一致。"""
from __future__ import annotations

import os
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import props as P
import props3 as R
import world as Wd
from canvas import Background, View, blit_rows, hex_rgb

OUT = P.OUTLINE
WHITE = P.WHITE
RED = hex_rgb("#f04438")
GREEN, GREEN_M, GREEN_D = hex_rgb("#39d353"), hex_rgb("#26a641"), hex_rgb("#0e4429")
TERM_BG = hex_rgb("#0d1117")
YELLOW = P.YELLOW
PY_BLUE = hex_rgb("#6cb6e8")
G = Wd.GROUND
WARM = (255, 190, 120)


# ================================================================ 背景
@lru_cache(maxsize=1)
def bg_kindergarten() -> Background:
    """幼儿园：蓝天、太阳、白栅栏、一座小平房（门脸上一道彩虹），前面一片草地。"""
    img, fill = Wd._canvas()
    g = int(G)
    top, low = np.array(hex_rgb("#86c9f2"), np.float32), np.array(hex_rgb("#d6f0fc"), np.float32)
    for y in range(Wd.Y0, g):
        p = min(1.0, max(0.0, (y - 9) / (g - 9)))
        fill(Wd.X0, y, Wd.X1, y + 1, top + (low - top) * p)
    for dy in range(-5, 6):                                   # 太阳
        for dx in range(-5, 6):
            if dx * dx + dy * dy <= 25:
                fill(100 + dx, 20 + dy, 101 + dx, 21 + dy, hex_rgb("#ffe078"))
    for cx, cy, w in ((-4, 20, 14), (78, 15, 12)):            # 云
        fill(cx, cy, cx + w, cy + 3, hex_rgb("#ffffff"))
        fill(cx + 3, cy - 2, cx + w - 4, cy, hex_rgb("#ffffff"))
    for x in range(Wd.X0, Wd.X1, 4):                          # 白栅栏
        fill(x, g - 9, x + 2, g, hex_rgb("#f4f1ea"))
        fill(x, g - 10, x + 2, g - 9, hex_rgb("#d8d2c4"))
    fill(Wd.X0, g - 7, Wd.X1, g - 6, hex_rgb("#d8d2c4"))
    _house(fill, g)
    fill(Wd.X0, g, Wd.X1, Wd.Y1, hex_rgb("#7cc96a"))          # 草地
    fill(Wd.X0, g, Wd.X1, g + 1, hex_rgb("#9ad98a"))
    rng = np.random.default_rng(13)
    for _ in range(90):
        x, y = int(rng.integers(Wd.X0, Wd.X1)), int(rng.integers(g + 3, Wd.Y1))
        fill(x, y, x + 1, y + 1, hex_rgb("#68b558"))
    return Background(np.clip(img, 0, 255), Wd.X0, Wd.Y0)


HOUSE_X0, HOUSE_X1, HOUSE_TOP = 4, 72, 34
SIGN_C = (38.0, 30.5)


def _house(fill, g: int) -> None:
    x0, x1, top = HOUSE_X0, HOUSE_X1, HOUSE_TOP
    fill(x0 - 1, top - 1, x1 + 1, g, OUT)
    fill(x0, top, x1, g, hex_rgb("#fff1d6"))
    fill(x0, g - 3, x1, g, hex_rgb("#f0d9b0"))
    for k in range(5):                                        # 屋顶（阶梯）
        fill(x0 - 4 + k, top - 2 - 2 * k, x1 + 4 - k, top - 2 * k, hex_rgb("#e8664a"))
        fill(x0 - 4 + k, top - 2 * k - 1, x1 + 4 - k, top - 2 * k, hex_rgb("#c94f38"))
    fill(x0 - 5, top - 1, x1 + 5, top, OUT)
    for wx in (12, 54):                                       # 两扇窗
        fill(wx - 1, 41, wx + 11, 51, OUT)
        fill(wx, 42, wx + 10, 50, hex_rgb("#a9dcf7"))
        fill(wx + 5, 42, wx + 6, 50, OUT)
    cx, cy = 38, 52                                           # 门 + 门上的彩虹
    bands = ("#f04438", "#f4a33e", "#ffe078", "#39d353", "#6cb6e8", "#9b7ff0")
    for dy in range(-13, 1):
        for dx in range(-13, 14):
            r = math.hypot(dx, dy)
            k = int(13 - r)
            if 0 <= k < len(bands) and r <= 13:
                fill(cx + dx, cy + dy, cx + dx + 1, cy + dy + 1, hex_rgb(bands[k]))
    fill(cx - 5, cy - 6, cx + 5, g, OUT)
    fill(cx - 4, cy - 5, cx + 4, g, hex_rgb("#b9824f"))
    fill(cx + 2, cy + 3, cx + 3, cy + 4, hex_rgb("#ffe078"))


def draw_kg_sign(v: View) -> None:
    """屋顶上的门牌「幼儿园」。"""
    cx, cy = SIGN_C
    v.rect(cx - 9, cy - 3, 18, 6, OUT)
    v.rect(cx - 8, cy - 2, 16, 4, WHITE)
    R.draw_cjk(v, "幼儿园", cx, cy, hex_rgb("#e8664a"), 0.25)


@lru_cache(maxsize=1)
def bg_room_warm() -> Background:
    """镜头 15、17：同一间屋子的夜里版本，整体暖暗，台灯处一团暖光。"""
    b = Wd.bg_room()
    img = b.img * np.array([0.60, 0.50, 0.44], np.float32)
    ys, xs = np.mgrid[Wd.Y0:Wd.Y1, Wd.X0:Wd.X1].astype(np.float32)
    d = np.hypot(xs - LAMP_X, (ys - (DESK_TOP - 10)) * 1.2)
    glow = np.clip(1 - d / 52, 0, 1) ** 2 * 0.55
    img = img + glow[..., None] * np.array(WARM, np.float32)
    return Background(np.clip(img, 0, 255), b.x0, b.y0)


@lru_cache(maxsize=2)
def bg_bokeh(dim: float = 0.0) -> Background:
    """虚化的暖色块（近景背景）。dim>0 时整体再压暗。"""
    img, fill = Wd._canvas()
    top, low = np.array(hex_rgb("#4a2c26"), np.float32), np.array(hex_rgb("#7a4632"), np.float32)
    for y in range(Wd.Y0, Wd.Y1):
        p = min(1.0, max(0.0, (y + 5) / 55))
        fill(Wd.X0, y, Wd.X1, y + 1, top + (low - top) * p)
    ys, xs = np.mgrid[Wd.Y0:Wd.Y1, Wd.X0:Wd.X1].astype(np.float32)
    blobs = ((8, 10, 9, "#ffb26b", 0.35), (70, 8, 11, "#ff8fb1", 0.22), (62, 34, 8, "#ffe078", 0.25),
             (14, 36, 7, "#ff8fb1", 0.18), (40, -2, 10, "#ffd29a", 0.2), (84, 26, 9, "#ffb26b", 0.25))
    for bx, by, r, col, a in blobs:
        m = (np.hypot(xs - bx, ys - by) <= r).astype(np.float32)[..., None] * a
        img = img * (1 - m) + np.array(hex_rgb(col), np.float32) * m
    img *= 1.0 - dim
    return Background(np.clip(img, 0, 255), Wd.X0, Wd.Y0)


# ================================================================ 镜头 13：小书桌、显示器、代码横条
def draw_kid_desk(v: View, x0: float, x1: float, top: float) -> None:
    v.rect(x0 - 1, top - 1, x1 - x0 + 2, G - top + 1, OUT)
    v.rect(x0, top, x1 - x0, 1.5, hex_rgb("#f2c98f"))
    v.rect(x0, top + 1.5, x1 - x0, G - top - 1.5, hex_rgb("#d9a066"))
    v.rect(x0 + 2, top + 3.5, x1 - x0 - 4, 0.6, hex_rgb("#b9824f"))


def draw_mini_keyboard(v: View, cx: float, desk_top: float, pressed: bool) -> None:
    w = 12.0
    y = desk_top - 1.4 + (0.3 if pressed else 0.0)
    v.rect(cx - w / 2 - 0.5, y - 0.5, w + 1, 1.9, OUT)
    v.rect(cx - w / 2, y, w, 0.9, hex_rgb("#c4c4ca"))
    for k in range(6):
        v.rect(cx - w / 2 + 0.6 + 2 * k, y + 0.2, 1.2, 0.4, hex_rgb("#8a8a92"))


# 代码横条：(行, 起点, 长度, 颜色)。每次落手长出一截，逐行向下
CODE_SEGS = ((0, 0.0, 3.0, YELLOW), (0, 3.6, 4.0, PY_BLUE), (0, 8.2, 2.0, YELLOW),
             (1, 2.0, 4.0, PY_BLUE), (1, 6.6, 3.4, YELLOW),
             (2, 2.0, 2.4, YELLOW), (2, 5.0, 2.6, PY_BLUE), (2, 8.2, 2.2, YELLOW),
             (3, 4.0, 5.0, PY_BLUE), (3, 9.6, 1.0, YELLOW),
             (4, 0.0, 6.0, YELLOW))
MON_W, MON_H = 14.0, 10.0


def draw_monitor(v: View, cx: float, desk_top: float, n_segs: int, cursor: bool) -> None:
    """小显示器（屏幕朝镜头）：深色底，黄蓝两色代码横条，长度不超出屏幕。"""
    x0, y0 = cx - MON_W / 2, desk_top - 3 - MON_H
    v.rect(cx - 1.5, desk_top - 3.5, 3, 3.5, OUT)
    v.rect(cx - 0.5, desk_top - 3.5, 1, 3, hex_rgb("#8a8a92"))
    v.rect(cx - 3, desk_top - 1, 6, 1, OUT)
    v.rect(x0 - 1, y0 - 1, MON_W + 2, MON_H + 2, OUT)
    v.rect(x0, y0, MON_W, MON_H, TERM_BG)
    sx, sy = x0 + 1.2, y0 + 1.2
    last = (0, 0.0)
    for line, off, w, col in CODE_SEGS[:n_segs]:
        v.rect(sx + off, sy + 1.6 * line, w, 0.9, col)
        last = (line, off + w)
    if cursor:
        v.rect(sx + last[1] + 0.4, sy + 1.6 * last[0], 0.6, 0.9, WHITE)


# ================================================================ 镜头 13：书、机柜
BOOK_W, BOOK_H = 6.0, 1.4
BOOK_COLORS = (hex_rgb("#f04438"), PY_BLUE, GREEN_M, hex_rgb("#f4a33e"))


def draw_book(v: View, cx: float, bottom: float, color, scale: float = 1.0) -> None:
    w, h = BOOK_W * scale, BOOK_H * scale
    v.rect(cx - w / 2 - 0.4, bottom - h - 0.4, w + 0.8, h + 0.8, OUT)
    v.rect(cx - w / 2, bottom - h, w, h, color)
    v.rect(cx + w / 2 - 1.2 * scale, bottom - h + 0.3 * scale, 1.0 * scale, h - 0.6 * scale, WHITE)


def draw_book_stack(v: View, cx: float, bottom: float, n: int, first: int = 0) -> None:
    """n 本书叠在一起，first 是最底下那本的颜色序号。"""
    for k in range(n):
        draw_book(v, cx + (0.4 if k % 2 else -0.3), bottom - k * (BOOK_H + 0.4), BOOK_COLORS[(first + k) % 4])


RACK_W, RACK_H = 12.0, 18.0
_FONT4 = {**P.FONT, "G": (".##", "#..", "#.#", "#.#", ".##")}


def _text_rows4(s: str) -> tuple[str, ...]:
    rows = [""] * 5
    for i, ch in enumerate(s):
        for k in range(5):
            rows[k] += ("." if i else "") + _FONT4[ch][k]
    return tuple(rows)


def rack_slot_y(bottom: float) -> float:
    return bottom - RACK_H + 9.0


def draw_server_rack(v: View, cx: float, bottom: float, lit: bool, t: float, flash: float = 0.0) -> None:
    """小机柜：顶上一块「RAG」牌，正面四层，每层一道插槽和一排 LED。lit 后 LED 闪烁。"""
    x0, y0 = cx - RACK_W / 2, bottom - RACK_H
    if flash > 0:
        for k, a in ((5, 0.12), (3, 0.2)):
            v.rect(x0 - k, y0 - k, RACK_W + 2 * k, RACK_H + 2 * k, GREEN, a * flash)
    v.rect(x0 - 1, y0 - 1, RACK_W + 2, RACK_H + 2, OUT)
    v.rect(x0, y0, RACK_W, RACK_H, hex_rgb("#39393f"))
    v.rect(x0, y0, RACK_W, 3.5, hex_rgb("#2a2a30"))
    blit_rows(v, _text_rows4("RAG"), {"#": GREEN if lit else hex_rgb("#55555c")},
              cx, y0 + 1.8, 1.0, 0.5, "c")
    for k in range(4):
        sy = y0 + 4.5 + 3.3 * k
        v.rect(x0 + 1, sy, RACK_W - 2, 2.6, hex_rgb("#4a4a52"))
        v.rect(x0 + 1.5, sy + 0.6, 6.5, 0.8, hex_rgb("#18181b"))
        for j in range(3):
            on = lit and ((k * 5 + j * 3 + int(t * 10)) % 7) != 0
            col = (GREEN if j != 2 else PY_BLUE) if on else hex_rgb("#26302a")
            v.rect(x0 + 8.6 + 0.9 * j, sy + 0.8, 0.6, 0.6, col)
    v.rect(x0 + 1, bottom - 1, 2, 1, OUT)
    v.rect(x0 + RACK_W - 3, bottom - 1, 2, 1, OUT)


# ================================================================ 镜头 14：戒指盒（灰色世界）
def draw_ring_box(v: View, cx: float, bottom: float, open_p: float) -> None:
    w, h = 4.0, 2.4
    v.rect(cx - w / 2 - 0.5, bottom - h - 0.5, w + 1, h + 1, (40, 40, 44))
    v.rect(cx - w / 2, bottom - h, w, h, (110, 110, 116))
    lid_h = 1.4
    if open_p < 0.5:
        v.rect(cx - w / 2 - 0.5, bottom - h - lid_h, w + 1, lid_h, (40, 40, 44))
        v.rect(cx - w / 2, bottom - h - lid_h + 0.4, w, lid_h - 0.4, (130, 130, 136))
        return
    v.rect(cx - w / 2 - 0.5, bottom - h - 3.6, w + 1, 1.6, (40, 40, 44))      # 掀起的盖子
    v.rect(cx - w / 2, bottom - h - 3.2, w, 0.8, (130, 130, 136))
    v.rect(cx - 1, bottom - h - 1.6, 2, 2, (40, 40, 44))                         # 戒指
    v.rect(cx - 0.5, bottom - h - 1.1, 1, 1, (210, 210, 216))
    P.draw_sparkle(v, cx + 1.5, bottom - h - 2.5, min(1.0, (open_p - 0.5) * 2), (235, 235, 240))


# ================================================================ 镜头 15、17：书桌、台灯、椅子、笔记本
DESK_X0, DESK_X1, DESK_TOP = 70.0, 141.0, G - 8      # 桌面与坐着的人肩膀同高
LAMP_X = 77.0


def draw_back_desk(v: View) -> None:
    """人物身后的书桌（远处），看得到桌面前沿和桌板。"""
    x0, x1, top = DESK_X0, DESK_X1, DESK_TOP
    v.rect(x0 - 1, top - 1, x1 - x0 + 2, 4, OUT)
    v.rect(x0, top, x1 - x0, 2, hex_rgb("#c79a6a"))
    v.rect(x0 + 1, top + 2, x1 - x0 - 2, G - top - 2, hex_rgb("#6e4a32"))
    for x in (x0 + 1, x1 - 4):
        v.rect(x, top + 2, 3, G - top - 2, hex_rgb("#8a5e3e"))
        v.rect(x - 0.5, top + 2, 0.5, G - top - 2, OUT)


def draw_lamp(v: View) -> None:
    x, top = LAMP_X, DESK_TOP
    v.rect(x - 3, top - 1.5, 6, 1.5, OUT)
    v.rect(x - 0.5, top - 8, 1, 7, OUT)
    v.rect(x - 3.5, top - 12, 7, 4.5, OUT)
    v.rect(x - 2.5, top - 11.5, 5, 3.5, hex_rgb("#ffe078"))
    v.rect(x - 2.5, top - 8.5, 5, 0.6, hex_rgb("#fff6d0"))


def draw_chair_back(v: View, cx: float) -> None:
    """椅背（从背后看），挡住坐着的人的下半身。"""
    v.rect(cx - 7, G - 11, 14, 9, OUT)
    v.rect(cx - 6, G - 10, 12, 7, hex_rgb("#8a5e3e"))
    v.rect(cx - 6, G - 10, 12, 1, hex_rgb("#a8714b"))
    for x in (cx - 6, cx + 4):
        v.rect(x, G - 2, 2, 2, OUT)


def draw_stool_front(v: View, cx: float) -> None:
    """侧身坐时露出的椅座（挡住腿）和椅背。"""
    v.rect(cx - 13, G - 15, 4, 13, OUT)
    v.rect(cx - 12, G - 14, 2, 11, hex_rgb("#8a5e3e"))
    v.rect(cx - 9, G - 4, 18, 2.5, OUT)
    v.rect(cx - 8, G - 3.5, 16, 1.5, hex_rgb("#a8714b"))
    for x in (cx - 8, cx + 6):
        v.rect(x, G - 1.5, 2, 1.5, OUT)


LAP_X = 106.0                       # 笔记本左上角 x（11 宽），一半藏在 hero 头后
LAP_BOTTOM = DESK_TOP + 1.0
SCREEN_C = (LAP_X + 5.5, LAP_BOTTOM - 6.5)


def draw_desk_laptop(v: View, open_p: float, screen_on: bool, t: float, text_lines: int = 0) -> None:
    """桌上的笔记本，屏幕朝镜头。open_p：0 合着，1 打开。亮屏后显示终端的小字。"""
    x, by = LAP_X, LAP_BOTTOM
    v.rect(x, by - 3, 11, 3, OUT)
    v.rect(x + 1, by - 2, 9, 1, hex_rgb("#a6a5ae"))
    h = 6.0 * open_p
    if h < 0.6:
        v.rect(x + 0.5, by - 3.6, 10, 0.8, OUT)
        return
    top = by - 3 - h
    if screen_on:
        v.rect(x - 1.5, top - 1.5, 14, h + 2.5, hex_rgb("#9cd4f5"), 0.16)
    v.rect(x + 1, top, 9, h, OUT)
    inner = h - 1.0
    if inner <= 0.2:
        return
    v.rect(x + 2, top + 1, 7, inner - 0.0, TERM_BG if screen_on else hex_rgb("#1d2748"))
    if not screen_on:
        return
    v.rect(x + 2.5, top + 1.5, 0.6, 0.6, GREEN)
    for k in range(text_lines):
        v.rect(x + 3.4 if k == 0 else x + 2.5, top + 1.5 + 1.2 * k, 3.5 if k == 0 else 5.5, 0.6,
               WHITE if k == 0 else YELLOW)
    if int(t * 4) % 2 == 0:
        k = max(0, text_lines - 1)
        v.rect(x + 2.5 + (6.5 if text_lines else 1.0), top + 1.5 + 1.2 * k, 0.6, 0.6, GREEN)


# ================================================================ 镜头 15 近景：终端里的字
TERM_FONT = os.environ.get("VIDEO_FONT_SERIF", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")
GLYPH_H = 14


@lru_cache(maxsize=256)
def glyph_rows(ch: str) -> tuple[str, ...]:
    """宋体 12px 单字点阵，固定 14 行高（不裁上下，保证同一行的字基线一致）。英文半角 6 列，汉字 12 列。"""
    font = ImageFont.truetype(TERM_FONT, 12)
    w = 6 if ord(ch) < 128 else 12
    img = Image.new("L", (w, GLYPH_H), 0)
    ImageDraw.Draw(img).text((0, 1), ch, font=font, fill=255)
    a = np.asarray(img) > 110
    return tuple("".join("#" if c else "." for c in r) for r in a)


def glyph_w(ch: str) -> int:
    return 6 if ord(ch) < 128 else 12


def layout_words(words: list[str], cap_px: int) -> list[tuple[str, int, int]]:
    """按词换行：一个词放不下就整体挪到下一行。返回每个字的 (字, 行, 行内像素列)。"""
    out, line, col = [], 0, 0
    for k, w in enumerate(words):
        need = sum(glyph_w(c) for c in w) + (6 if col else 0)
        if col and col + need > cap_px:
            line, col = line + 1, 0
        elif col:
            out.append((" ", line, col))
            col += 6
        for c in w:
            out.append((c, line, col))
            col += glyph_w(c)
        _ = k
    return out


def draw_glyph(v: View, ch: str, x: float, y: float, color, px: float) -> None:
    if ch != " ":
        blit_rows(v, glyph_rows(ch), {"#": color}, x, y, 1.0, px)


# ================================================================ 镜头 17：进度条、对勾、bug、眼镜、手掌
CHECK = ("....#", "...#.", "#.#..", ".#...")


def draw_progress(v: View, cx: float, cy: float, p: float, red: bool, n_checks: int,
                  pop: float = 1.0) -> None:
    w, h = 24.0, 3.0
    x0, y0 = cx - w / 2, cy - h / 2
    v.rect(x0 - 1, y0 - 1, w + 2, h + 2, OUT)
    v.rect(x0, y0, w, h, TERM_BG)
    v.rect(x0, y0, w * p, h, RED if red else GREEN_M)
    if p > 0:
        v.rect(x0, y0, w * p, 0.8, hex_rgb("#ff9a8a") if red else GREEN)
    for k in range(n_checks):
        sc = pop if k == n_checks - 1 else 1.0
        bx = x0 + 2 + 4 * k
        v.rect(bx - 0.5, y0 - 6.5, 6, 5, OUT)
        blit_rows(v, CHECK, {"#": RED if red else GREEN}, bx + 2.5, y0 - 4, 1.0, sc, "c")


BUG = (
    ".#...#.",
    "..#.#..",
    ".#####.",
    "#rwr#r#",
    "#rrr#r#",
    "#r#r#r#",
    ".#####.",
    "#.#.#.#",
)
BUG_PAL = {"#": OUT, "r": RED, "w": WHITE}


def draw_bug(v: View, cx: float, bottom: float, scale: float) -> None:
    if scale > 0.05:
        h = len(BUG) * scale
        blit_rows(v, BUG, BUG_PAL, cx, bottom - h / 2, 1.0, scale, "c")


def draw_glasses(v: View, ex0: float, ey0: float, ex1: float, ey1: float) -> None:
    """侧脸眼镜：镜框套住眼框外扩一格，镜片淡蓝，镜腿伸向耳朵（朝左的脸，镜腿往右）。"""
    x0, y0, x1, y1 = ex0 - 1, ey0 - 1, ex1 + 2, ey1 + 2
    v.rect(x0, y0, x1 - x0, y1 - y0, hex_rgb("#9cd4f5"), 0.3)
    v.rect(x0 - 0.5, y0 - 0.5, x1 - x0 + 1, 0.8, OUT)
    v.rect(x0 - 0.5, y1 - 0.3, x1 - x0 + 1, 0.8, OUT)
    v.rect(x0 - 0.5, y0 - 0.5, 0.8, y1 - y0 + 1, OUT)
    v.rect(x1 - 0.3, y0 - 0.5, 0.8, y1 - y0 + 1, OUT)
    v.rect(x1, y0 + 1, 5, 0.7, OUT)
    v.rect(x0 + 0.5, y0 + 0.5, 1, 1, WHITE, 0.8)


def draw_glasses_folded(v: View, cx: float, cy: float) -> None:
    v.rect(cx - 2.5, cy - 1, 5, 2, OUT)
    v.rect(cx - 2, cy - 0.5, 1.6, 1, hex_rgb("#9cd4f5"))
    v.rect(cx + 0.4, cy - 0.5, 1.6, 1, hex_rgb("#9cd4f5"))


PALM = (
    ".#.#..",
    "#y#y#.",
    "#yyy##",
    "#yyyy#",
    "#yyy#.",
    ".###..",
)


def draw_palm(v: View, cx: float, cy: float, scale: float = 1.0) -> None:
    blit_rows(v, PALM, {"#": OUT, "y": hex_rgb("#ffe078")}, cx, cy, 1.0, scale, "c")
