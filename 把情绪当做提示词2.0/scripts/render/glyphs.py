# -*- coding: utf-8 -*-
"""像素字：3×5 小字（时间、字母）和 12px 宋体点阵汉字（气泡台词）。"""
from __future__ import annotations

import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from canvas import View, blit_rows

CJK_FONT = os.environ.get("VIDEO_FONT_SERIF", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")
CJK_PX = 12

SMALL = {
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("###", "..#", "###", "#..", "###"), "3": ("###", "..#", "###", "..#", "###"),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "###", "..#", "###"),
    "6": ("###", "#..", "###", "#.#", "###"), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": ("###", "#.#", "###", "#.#", "###"), "9": ("###", "#.#", "###", "..#", "###"),
    ":": (".", "#", ".", "#", "."), "A": (".#.", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), " ": ("..", "..", "..", "..", ".."),
}


def small_rows(s: str) -> tuple[str, ...]:
    rows = [""] * 5
    for i, ch in enumerate(s):
        g = SMALL[ch]
        for k in range(5):
            rows[k] += ("." if i else "") + g[k]
    return tuple(rows)


def small_width(s: str) -> int:
    return len(small_rows(s)[0])


def draw_small(v: View, s: str, x: float, y: float, color, scale: float = 1.0) -> None:
    blit_rows(v, small_rows(s), {"#": color}, x, y, 1.0, scale)


@lru_cache(maxsize=256)
def cjk_char(ch: str) -> tuple[str, ...]:
    """单个汉字的 12×12 点阵（'#' 为笔画），宽高固定，便于逐字上色。

    宋体 12px 的笔画落在第 1–12 行，所以上移一行再取 12 行，不然最底下一横会被裁掉（让 变成 计）。"""
    font = ImageFont.truetype(CJK_FONT, CJK_PX)
    img = Image.new("L", (CJK_PX, CJK_PX + 2), 0)
    ImageDraw.Draw(img).text((0, -1), ch, font=font, fill=255)
    a = np.asarray(img)[:CJK_PX] > 110
    return tuple("".join("#" if c else "." for c in r) for r in a)


def draw_cjk_line(v: View, text: str, x: float, y: float, colors: list, dot: float) -> float:
    """从 (x, y) 左上角起画一行汉字，colors 是每个字的颜色。返回行宽（逻辑像素）。"""
    dot = round(dot * 8) / 8          # blit_rows 按 1/8 量化缩放，步长要跟着量化
    step = CJK_PX * dot
    for i, ch in enumerate(text):
        blit_rows(v, cjk_char(ch), {"#": colors[i]}, x + i * step, y, 1.0, dot)
    return step * len(text)
