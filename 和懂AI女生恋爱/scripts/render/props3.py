# -*- coding: utf-8 -*-
"""第三组（镜头 9–12）用到的道具与特效。ID 与分镜文档的素材总表一致。"""
from __future__ import annotations

import os
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import props as P
from canvas import View, blit_rows, hex_rgb

OUT = P.OUTLINE
RED = hex_rgb("#f04438")
GOLD = hex_rgb("#ffe078")
WHITE = P.WHITE
CJK_FONT = os.environ.get("VIDEO_FONT_SERIF", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")
CJK_PX = 12


# ---------------------------------------------------------------- 像素汉字（宋体 12px 点阵）
@lru_cache(maxsize=32)
def cjk_rows(text: str) -> tuple[str, ...]:
    """把汉字画成 12px 点阵字符网格（'#' 为笔画）。"""
    font = ImageFont.truetype(CJK_FONT, CJK_PX)
    w = CJK_PX * len(text)
    img = Image.new("L", (w, CJK_PX + 2), 0)
    ImageDraw.Draw(img).text((0, 0), text, font=font, fill=255)
    a = np.asarray(img) > 110
    ys = np.where(a.any(axis=1))[0]
    a = a[ys[0]:ys[-1] + 1]
    return tuple("".join("#" if c else "." for c in r) for r in a)


def draw_cjk(v: View, text: str, cx: float, cy: float, color, scale: float) -> None:
    """scale 是每个点阵像素占几个逻辑像素（1/3 或 1/4，比人物网格细，保证字能读）。"""
    blit_rows(v, cjk_rows(text), {"#": color}, cx, cy, 1.0, scale, "c")


# ---------------------------------------------------------------- 灯笼 / bg_qixi
def draw_lantern(v: View, cx: float, top: float, lit: float) -> None:
    """红灯笼：挂绳 + 金色上下盖 + 圆身 + 流苏。lit 0..1（点亮瞬间有光晕放大）。"""
    body_on, body_off = hex_rgb("#f04438"), hex_rgb("#5a2230")
    cap_on, cap_off = GOLD, hex_rgb("#6b5a2a")
    on = lit > 0
    if on:
        r = 6.5 + 2.5 * max(0.0, 1 - lit)
        for k, a in ((r, 0.10), (r * 0.7, 0.14)):
            v.rect(cx - k, top + 4.5 - k, 2 * k, 2 * k, hex_rgb("#ff9a5a"), a)
    body, cap = (body_on, cap_on) if on else (body_off, cap_off)
    v.rect(cx - 0.5, top - 1, 1, 1.5, OUT)
    v.rect(cx - 2.5, top + 0.5, 5, 1.5, OUT)
    v.rect(cx - 2, top + 0.5, 4, 1, cap)
    v.rect(cx - 4, top + 2, 8, 6, OUT)
    v.rect(cx - 3, top + 1.5, 6, 7, OUT)
    v.rect(cx - 3, top + 2.5, 6, 5, body)
    v.rect(cx - 2, top + 2, 4, 6, body)
    if on:
        v.rect(cx - 2, top + 3, 1, 3, hex_rgb("#ff8a66"))
        v.rect(cx + 0.5, top + 2.5, 0.5, 5, hex_rgb("#c8322a"))
    v.rect(cx - 2.5, top + 8, 5, 1.5, OUT)
    v.rect(cx - 2, top + 8, 4, 1, cap)
    v.rect(cx - 0.5, top + 9.5, 1, 3, cap)


# ---------------------------------------------------------------- handbag
BAG_W, BAG_H, HANDLE_H = 11.0, 8.0, 3.0


def draw_handbag(v: View, cx: float, bottom: float, imprint: bool = False, squash: float = 0.0) -> None:
    """名牌包：深棕包身、浅棕翻盖、金扣、提手。(cx, bottom) 是包底中心。"""
    h = BAG_H * (1 - squash)
    w = BAG_W * (1 + squash * 0.5)
    x0, y0 = cx - w / 2, bottom - h
    body, flap, dot = hex_rgb("#8a5a3c"), hex_rgb("#a8714b"), hex_rgb("#c79a6a")
    # 提手
    v.rect(cx - 3.5, y0 - HANDLE_H, 7, 1, OUT)
    v.rect(cx - 3.5, y0 - HANDLE_H, 1, HANDLE_H, OUT)
    v.rect(cx + 2.5, y0 - HANDLE_H, 1, HANDLE_H, OUT)
    # 包身
    v.rect(x0 - 1, y0 - 1, w + 2, h + 2, OUT)
    v.rect(x0, y0, w, h, body)
    v.rect(x0, y0, w, 3, flap)
    v.rect(x0, y0 + 3, w, 0.6, OUT)
    for k in range(int(w // 3)):
        v.rect(x0 + 1.5 + 3 * k, y0 + 5 + (k % 2) * 2, 0.8, 0.8, dot)
    v.rect(cx - 1, y0 + 2.4, 2, 1.4, GOLD)
    if imprint:
        draw_imprint(v, cx, y0 + 3 + (h - 3) / 2)


def draw_imprint(v: View, cx: float, cy: float) -> None:
    """包上留下的红色「智商税」印：红框 + 红字。"""
    w, h = 10.6, 4.2
    v.rect(cx - w / 2, cy - h / 2, w, h, RED)
    v.rect(cx - w / 2 + 0.5, cy - h / 2 + 0.5, w - 1, h - 1, hex_rgb("#f7e6d6"))
    draw_cjk(v, "智商税", cx, cy, RED, 0.25)


def draw_stamp(v: View, cx: float, bottom: float) -> None:
    """大印章：木柄 + 木座，座身贴一条白纸写「智商税」，底面一层红印泥。(cx, bottom) 是印面中心。"""
    wood, wood_d = hex_rgb("#a8714b"), hex_rgb("#7a4a2c")
    w, base_h = 12.0, 6.0
    x0, y0 = cx - w / 2, bottom - base_h
    v.rect(cx - 2, y0 - 6, 4, 6.5, OUT)                         # 柄
    v.rect(cx - 1, y0 - 5, 2, 5.5, wood)
    v.rect(cx - 4, y0 - 9, 8, 4, OUT)                           # 柄头
    v.rect(cx - 3, y0 - 8, 6, 2, wood)
    v.rect(x0 - 1, y0 - 1, w + 2, base_h + 2, OUT)              # 座
    v.rect(x0, y0, w, base_h, wood_d)
    v.rect(x0, y0, w, 1, wood)
    v.rect(x0, bottom - 1, w, 1, RED)                           # 印泥
    v.rect(cx - 5.2, y0 + 1.2, 10.4, 3.4, hex_rgb("#f7f2e8"))   # 纸条
    draw_cjk(v, "智商税", cx, y0 + 2.9, RED, 0.25)


# ---------------------------------------------------------------- gpu_card
def draw_gpu(v: View, cx: float, cy: float, fan: float, glow: float = 0.0, scale: float = 1.0) -> None:
    """通用长条显卡：深色机身、顶上一条绿边、两个风扇、下方白字「H100」。fan 是风扇转角（弧度）。
    版面按 20×14 设计，整体乘 scale。"""
    s = scale
    w, h = 20 * s, 14 * s
    x0, y0 = cx - w / 2, cy - h / 2
    if glow > 0:
        for k, a in ((5, 0.12), (3, 0.18)):
            v.rect(x0 - k, y0 - k, w + 2 * k, h + 2 * k, GOLD, a * glow)
    v.rect(x0 - 1, y0 - 1, w + 2, h + 2, OUT)
    v.rect(x0, y0, w, h, hex_rgb("#39393f"))
    v.rect(x0, y0, w, 1 * s, hex_rgb("#26a641"))
    for fx in (cx - 5 * s, cx + 5 * s):
        _fan(v, fx, y0 + 5.2 * s, 3.2 * s, fan)
    blit_rows(v, P.text_rows("H100"), {"#": WHITE}, cx, y0 + 11.2 * s, 1.0, s, "c")


def _fan(v: View, cx: float, cy: float, r: float, ang: float) -> None:
    for yy in range(-int(r) - 1, int(r) + 2):
        half = math.sqrt(max(0.0, (r + 0.6) ** 2 - yy * yy))
        if half > 0:
            v.rect(cx - half, cy + yy - 0.5, 2 * half, 1, hex_rgb("#a6a5ae"))
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        for d in (0.8, 1.6, 2.4):
            v.rect(cx + d * math.cos(a) - 0.6, cy + d * math.sin(a) - 0.6, 1.2, 1.2, OUT)
    v.rect(cx - 0.6, cy - 0.6, 1.2, 1.2, hex_rgb("#26a641"))


# ---------------------------------------------------------------- phone / ticket_screen
PHONE_W, PHONE_H = 9.0, 13.0


def draw_phone(v: View, cx: float, cy: float, screen_on: bool, flash: float = 0.0) -> None:
    """she 的手机（粉色壳）：屏幕亮起后显示爱心、「排号」、「001」。flash 是亮屏瞬间的白光。"""
    x0, y0 = cx - PHONE_W / 2, cy - PHONE_H / 2
    if flash > 0:
        v.rect(x0 - 3, y0 - 3, PHONE_W + 6, PHONE_H + 6, WHITE, 0.35 * flash)
    v.rect(x0 - 1, y0 - 1, PHONE_W + 2, PHONE_H + 2, OUT)
    v.rect(x0, y0, PHONE_W, PHONE_H, hex_rgb("#ff8fb1"))
    sx0, sy0, sw, sh = x0 + 1, y0 + 1.5, PHONE_W - 2, PHONE_H - 3.5
    v.rect(sx0, sy0, sw, sh, hex_rgb("#fff6fa") if screen_on else hex_rgb("#1d2748"))
    v.rect(cx - 1, y0 + PHONE_H - 1.3, 2, 0.8, OUT)
    if not screen_on:
        v.rect(sx0 + 1, sy0 + 1, 1.5, 3, WHITE, 0.25)
        return
    P.draw_heart(v, cx, sy0 + 1.9, 0.5)
    draw_cjk(v, "排号", cx, sy0 + 4.7, OUT, 0.22)
    blit_rows(v, P.text_rows("001"), {"#": RED}, cx, sy0 + 7.6, 1.0, 0.5, "c")


# ---------------------------------------------------------------- chat_phone（灰色世界）
CHAT_W, CHAT_H = 7.0, 10.0


def draw_chat_phone(v: View, cx: float, cy: float, scroll: float) -> None:
    """灰色手机，屏上聊天气泡（左深右浅）随 scroll（逻辑像素）向上滚。"""
    x0, y0 = cx - CHAT_W / 2, cy - CHAT_H / 2
    v.rect(x0 - 1, y0 - 1, CHAT_W + 2, CHAT_H + 2, (40, 40, 44))
    v.rect(x0, y0, CHAT_W, CHAT_H, (96, 96, 102))
    sx0, sy0, sw, sh = x0 + 0.5, y0 + 1, CHAT_W - 1, CHAT_H - 2
    v.rect(sx0, sy0, sw, sh, (196, 196, 202))
    pitch = 2.0
    first = int(scroll // pitch)
    off = scroll - first * pitch
    for k in range(9):                       # 从屏幕底部往上排，第 idx 条气泡
        idx = first + k
        yy = sy0 + sh - 1.5 - k * pitch + off
        if yy < sy0 + 0.2 or yy + 1 > sy0 + sh:
            continue
        right = idx % 2 == 1
        bw = 3.5 if idx % 3 else 2.5
        bx = sx0 + sw - bw - 0.5 if right else sx0 + 0.5
        v.rect(bx, yy, bw, 1, (150, 150, 156) if right else (120, 120, 126))


# ---------------------------------------------------------------- contrib_grid
GRID_COLS, GRID_ROWS, CELL = 20, 7, 2.0
GREENS = (hex_rgb("#0e4429"), hex_rgb("#26a641"), hex_rgb("#39d353"))


@lru_cache(maxsize=1)
def _grid_levels() -> np.ndarray:
    rng = np.random.default_rng(2026)
    return rng.choice([1, 1, 2, 2, 2], size=(GRID_ROWS, GRID_COLS))


def draw_contrib_grid(v: View, cx: float, cy: float, alpha: float, lit_cols: float) -> None:
    """7 × 20 小格。lit_cols 是已点亮的列数（可为小数，最新一列有放大闪一下）。"""
    if alpha <= 0.01:
        return
    w, h = GRID_COLS * CELL + 2, GRID_ROWS * CELL + 2
    x0, y0 = cx - w / 2, cy - h / 2
    v.rect(x0 - 1, y0 - 1, w + 2, h + 2, OUT, alpha)
    v.rect(x0, y0, w, h, hex_rgb("#0d1117"), alpha)
    lv = _grid_levels()
    for c in range(GRID_COLS):
        on = c < lit_cols
        fresh = on and lit_cols - c < 1.5
        for r in range(GRID_ROWS):
            col = GREENS[lv[r, c]] if on else GREENS[0]
            s = 1.5 + (0.4 if fresh else 0.0)
            px, py = x0 + 1.25 + c * CELL, y0 + 1.25 + r * CELL
            v.rect(px - (s - 1.5) / 2, py - (s - 1.5) / 2, s, s, col, alpha)


# ---------------------------------------------------------------- 小号笔记本（机盖朝镜头）
LAPTOP_SMALL = (
    "#########",
    "#sssssss#",
    "#sssqsss#",
    "#sssssss#",
    "#########",
)


def draw_small_laptop(v: View, cx: float, bottom: float, pal: dict, alpha: float = 1.0) -> None:
    blit_rows(v, LAPTOP_SMALL, pal, cx - 4.5, bottom - 5, alpha)


# ---------------------------------------------------------------- 沙发（灰色世界）
SOFA_D, SOFA_L, SOFA_O = (74, 74, 80), (92, 92, 98), (40, 40, 44)


def draw_sofa_back(v: View, x0: float, x1: float, ground: float) -> None:
    v.rect(x0 - 1, ground - 17, x1 - x0 + 2, 12, SOFA_O)
    v.rect(x0, ground - 16, x1 - x0, 10, SOFA_D)
    v.rect(x0, ground - 16, x1 - x0, 1.5, SOFA_L)


def draw_sofa_front(v: View, x0: float, x1: float, ground: float) -> None:
    v.rect(x0 - 3, ground - 6, x1 - x0 + 6, 6, SOFA_O)
    v.rect(x0 - 2, ground - 5, x1 - x0 + 4, 4, SOFA_L)
    v.rect(x0 - 2, ground - 5, x1 - x0 + 4, 1, (110, 110, 116))
    for x in (x0 - 3, x1 - 1):                                  # 扶手
        v.rect(x, ground - 11, 4, 11, SOFA_O)
        v.rect(x + 1, ground - 10, 2, 9, SOFA_D)
    v.rect(x0 + 1, ground - 1, 2, 1, SOFA_O)
    v.rect(x1 - 3, ground - 1, 2, 1, SOFA_O)


# ---------------------------------------------------------------- baby
BABY = (
    "..######..",
    ".#hhhhhh#.",
    "#yyyyyyyy#",
    "#y#yyyy#y#",
    "#yyyrryyy#",
    "#wwwwwwww#",
    "#wqwwwwqw#",
    "#wwwqqwww#",
    ".########.",
)


def draw_baby(v: View, cx: float, bottom: float, scale: float, pal: dict) -> None:
    """襁褓婴儿：以包被底边中心为原点缩放，弹出时不离开床面。"""
    if scale <= 0.05:
        return
    h = len(BABY) * scale
    blit_rows(v, BABY, pal, cx, bottom - h / 2, 1.0, scale, "c")


# ---------------------------------------------------------------- flashcards（灰色世界）
APPLE = ("..#..", ".###.", "#####", "#####", ".###.")


def draw_flashcard(v: View, cx: float, cy: float, content: str, sx: float) -> None:
    """单词卡：浅灰卡面、深灰字。sx 是翻页时的横向压扁比例。"""
    w, h = 11.0 * max(sx, 0.06), 9.0
    v.rect(cx - w / 2 - 1, cy - h / 2 - 1, w + 2, h + 2, (40, 40, 44))
    v.rect(cx - w / 2, cy - h / 2, w, h, (206, 206, 212))
    if sx < 0.7:
        return
    if content == "apple":
        blit_rows(v, APPLE, {"#": (96, 96, 102)}, cx, cy + 0.5, 1.0, 1.0, "c")
    else:
        blit_rows(v, P.text_rows(content), {"#": (60, 60, 66)}, cx, cy + 0.5, 1.0, 1.25, "c")


def draw_thin_arm(v: View, x0: float, y0: float, x1: float, y1: float, sleeve, outline=OUT) -> None:
    """小孩的细手臂：描边 2 格、袖子 0.9 格。"""
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.4))
    for w, col in ((2.0, outline), (0.9, sleeve)):
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            v.rect(x - w / 2, y - w / 2, w, w, col)
