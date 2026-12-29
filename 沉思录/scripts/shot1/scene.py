# -*- coding: utf-8 -*-
"""分镜 1 场景：世界坐标、背景、画布与绘制原语。

世界坐标以「逻辑像素」为单位（与 IP 人物网格同一单位）。镜头 100% 时画面看到
x 0..160、y 0..90 的范围，1 逻辑像素 = 12 屏幕像素（1080p）。
渲染时先在 2 倍超采样画布上绘制（U = 24 像素 / 逻辑像素），最后按镜头缩放到 1920×1080，
这样推拉镜头时像素边缘干净、不抖。
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np

U = 24                       # 超采样画布：每逻辑像素 24 像素
VIEW_W, VIEW_H = 160, 90     # 镜头 100% 时的可视范围（逻辑像素）
OUT_W, OUT_H = 1920, 1080
WX0, WX1, WY0, WY1 = -40, 200, -50, 110   # 世界背景范围（拉远到 85% 也不露边）
GROUND = 72                  # 地面线：人物局部第 27 行落在这里

# ---------------------------------------------------------------- 布局（逻辑像素）
HERO_PX = 81.5               # 人物站位：局部第 19.5 列对齐这里（脚中心）
TOWER_X = 40                 # 塔的左缘，塔中心约在画面 28%
BOSS_PX = 122.0              # 影子监工脚中心，约画面 76%
BOSS_BASE = 1.5              # 监工基础体型 = 人物的 1.5 倍
COOKIE_POS = (94, 68)        # 饼干左上角，约画面 60%（在人物背后的篮球右侧，不被遮挡）


def tower_slot(k: int) -> tuple[int, int]:
    """塔上第 k 块（1 起）的左上角。"""
    return TOWER_X, GROUND - 6 * k


# 积木箱：放在人物喙前的脚边（x 57..70），箱高 9 格。箱里横叠着备用积木 block_07 … block_12，
# 只有最上面一块从箱口露出 3 行；人物站着伸手就够得到。取用顺序 07 → 12（最上面先取）。
CRATE_X, CRATE_TOP = 57, 63
CRATE_PEEK = (CRATE_X + 1, CRATE_TOP - 3)     # 露出的那块积木左上角


def crate_slot(block_no: int) -> tuple[float, float, float]:
    """箱口露出的积木位置 (x, y, angle)。不管取到第几块，露出的位置都一样。"""
    return CRATE_PEEK[0], CRATE_PEEK[1], 0.0


# 倒塌后每块积木的最终落点 (左上 x, 左上 y, 角度)：两层，全部在积木箱左侧（x ≤ 55），不穿过人物。
RUBBLE = {
    11: (44, 66, 0), 1: (33, 66, 0), 2: (22, 66, 180), 3: (11, 66, 0), 4: (0, 66, 180),
    5: (-11, 66, 0), 6: (27, 60, 0), 7: (16, 60, 180), 8: (5, 60, 0), 9: (38, 60, 0),
    10: (-6, 60, 180),
}


# ---------------------------------------------------------------- 背景配色（暖灰紫，低饱和）
C = {
    "wall": (0x74, 0x66, 0x6B), "wall_stripe": (0x79, 0x6B, 0x70),
    "rail_hi": (0x8E, 0x7E, 0x82), "rail_lo": (0x4E, 0x42, 0x48),
    "panel": (0x63, 0x55, 0x5B), "panel_hi": (0x6E, 0x60, 0x66), "panel_lo": (0x56, 0x49, 0x4F),
    "base": (0x46, 0x3A, 0x40), "base_hi": (0x5A, 0x4C, 0x52),
    "floor_edge": (0x8C, 0x77, 0x6E), "floor": (0x7A, 0x66, 0x5F), "floor_seam": (0x68, 0x55, 0x50),
    "frame": (0x4A, 0x3C, 0x42), "frame_hi": (0x5E, 0x4E, 0x54), "sill": (0x8E, 0x7E, 0x82),
}
SKY = [(0x5A, 0x55, 0x84), (0x74, 0x64, 0x90), (0x98, 0x74, 0x92), (0xBE, 0x86, 0x8C), (0xD8, 0x9C, 0x86)]


def build_background() -> np.ndarray:
    """世界背景，逻辑分辨率 float32 RGB（行 = y - WY0，列 = x - WX0）。"""
    h, w = WY1 - WY0, WX1 - WX0
    img = np.zeros((h, w, 3), np.float32)

    def fill(x0, y0, x1, y1, col):
        img[max(y0 - WY0, 0):max(y1 - WY0, 0), max(x0 - WX0, 0):max(x1 - WX0, 0)] = col

    fill(WX0, WY0, WX1, 50, C["wall"])
    for x in range(WX0, WX1, 12):                      # 竖条壁纸
        fill(x, WY0, x + 2, 50, C["wall_stripe"])
    fill(WX0, 50, WX1, 51, C["rail_hi"])
    fill(WX0, 51, WX1, 52, C["rail_lo"])
    fill(WX0, 52, WX1, 68, C["panel"])
    for x in range(WX0 + 2, WX1, 26):                 # 护墙板格
        fill(x, 54, x + 22, 55, C["panel_hi"])
        fill(x, 54, x + 1, 66, C["panel_hi"])
        fill(x, 65, x + 22, 66, C["panel_lo"])
        fill(x + 21, 54, x + 22, 66, C["panel_lo"])
    fill(WX0, 68, WX1, 69, C["base_hi"])
    fill(WX0, 69, WX1, 72, C["base"])
    fill(WX0, 72, WX1, WY1, C["floor"])
    fill(WX0, 72, WX1, 74, C["floor_edge"])
    for i, y in enumerate(range(79, WY1, 7)):          # 地板缝
        fill(WX0, y, WX1, y + 1, C["floor_seam"])
        for x in range(WX0 + (i % 2) * 13, WX1, 26):
            fill(x, y - 6 if y > 79 else 74, x + 1, y, C["floor_seam"])

    # 左上方一扇窗：黄昏天色分 5 段
    wx0, wy0, wx1, wy1 = 4, 6, 30, 40
    fill(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2, C["frame"])
    for i, col in enumerate(SKY):
        seg = (wy1 - wy0) / len(SKY)
        fill(wx0, wy0 + round(i * seg), wx1, wy0 + round((i + 1) * seg), col)
    fill(wx0, (wy0 + wy1) // 2 - 1, wx1, (wy0 + wy1) // 2 + 1, C["frame"])
    fill((wx0 + wx1) // 2 - 1, wy0, (wx0 + wx1) // 2 + 1, wy1, C["frame"])
    fill(wx0 - 3, wy1 + 2, wx1 + 3, wy1 + 4, C["sill"])
    fill(wx0 - 2, wy0 - 2, wx1 + 2, wy0 - 1, C["frame_hi"])

    # 窗光：地面和护墙板上一块分档提亮的斜光斑
    ys, xs = np.mgrid[WY0:WY1, WX0:WX1]
    light = np.zeros((h, w), np.float32)
    patch = (ys >= 52) & (xs - (ys - 52) * 0.9 > 6) & (xs - (ys - 52) * 0.9 < 34)
    light[patch] = 0.06
    # 整体光照：从左上窗口方向衰减，分 4 档（像素风不用平滑渐变）
    d = np.hypot((xs - 18) / 1.6, ys - 20)
    band = np.select([d < 50, d < 95, d < 140], [1.03, 1.0, 0.97], 0.94)
    img *= (band + light)[..., None]
    return np.clip(img, 0, 255)


# ---------------------------------------------------------------- 画布
class View:
    """一帧的超采样画布。x0、y0 为可视范围左上角的世界坐标，z 为镜头缩放。"""

    def __init__(self, bg: np.ndarray, cx: float, cy: float, z: float, darken: float = 0.0):
        self.vw, self.vh = VIEW_W / z, VIEW_H / z
        self.x0, self.y0 = cx - self.vw / 2, cy - self.vh / 2
        self.W, self.H = round(self.vw * U), round(self.vh * U)
        ix0, iy0 = math.floor(self.x0) - WX0, math.floor(self.y0) - WY0
        fx, fy = self.x0 - math.floor(self.x0), self.y0 - math.floor(self.y0)
        nw, nh = math.ceil(self.vw) + 2, math.ceil(self.vh) + 2
        crop = bg[iy0:iy0 + nh, ix0:ix0 + nw]
        if darken > 0:
            crop = crop * (1.0 - darken)
        big = cv2.resize(crop.astype(np.uint8), (nw * U, nh * U), interpolation=cv2.INTER_NEAREST)
        ox, oy = round(fx * U), round(fy * U)
        self.img = np.ascontiguousarray(big[oy:oy + self.H, ox:ox + self.W])

    def px(self, x: float, y: float) -> tuple[int, int]:
        return round((x - self.x0) * U), round((y - self.y0) * U)

    def blit(self, tile: np.ndarray, x: float, y: float, alpha: float = 1.0) -> None:
        """tile 为 RGBA uint8，左上角放在世界坐标 (x, y)。"""
        if alpha <= 0.003:
            return
        px, py = self.px(x, y)
        th, tw = tile.shape[:2]
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + tw, self.W), min(py + th, self.H)
        if x0 >= x1 or y0 >= y1:
            return
        src = tile[y0 - py:y1 - py, x0 - px:x1 - px]
        dst = self.img[y0:y1, x0:x1]
        a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
        if alpha >= 0.999 and not np.any((src[..., 3] > 0) & (src[..., 3] < 255)):
            m = src[..., 3] > 0
            dst[m] = src[..., :3][m]
            return
        dst[:] = (dst * (1 - a) + src[..., :3] * a).astype(np.uint8)

    def rect(self, x: float, y: float, w: float, h: float, color, alpha: float = 1.0) -> None:
        if alpha <= 0.003:
            return
        px0, py0 = self.px(x, y)
        px1, py1 = self.px(x + w, y + h)
        x0, y0, x1, y1 = max(px0, 0), max(py0, 0), min(px1, self.W), min(py1, self.H)
        if x0 >= x1 or y0 >= y1:
            return
        dst = self.img[y0:y1, x0:x1]
        col = np.array(color, np.float32)
        if alpha >= 0.999:
            dst[:] = col
        else:
            dst[:] = (dst * (1 - alpha) + col * alpha).astype(np.uint8)

    def finish(self) -> np.ndarray:
        return cv2.resize(self.img, (OUT_W, OUT_H), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- 像素图块
def _rgba_small(rows: tuple[str, ...], pal_items: tuple) -> np.ndarray:
    pal = dict(pal_items)
    h, w = len(rows), len(rows[0])
    out = np.zeros((h, w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != "." and c in pal:
                out[y, x, :3] = pal[c]
                out[y, x, 3] = 255
    return out


@lru_cache(maxsize=4096)
def tile(rows: tuple[str, ...], pal_items: tuple, cell: float) -> np.ndarray:
    """把字符网格画成 RGBA 图块，每格 cell 像素（可为小数，最近邻）。"""
    small = _rgba_small(rows, pal_items)
    h, w = small.shape[:2]
    c = round(cell)
    if abs(cell - c) < 1e-6:
        return np.repeat(np.repeat(small, c, 0), c, 1)
    return cv2.resize(small, (max(1, round(w * cell)), max(1, round(h * cell))),
                      interpolation=cv2.INTER_NEAREST)


@lru_cache(maxsize=2048)
def rotated_tile(rows: tuple[str, ...], pal_items: tuple, deg10: int) -> tuple[np.ndarray, float, float]:
    """旋转图块（角度以 0.1° 为单位缓存）。返回 (图块, 中心相对图块左上的偏移 x, y)。"""
    base = tile(rows, pal_items, U)
    h, w = base.shape[:2]
    deg = deg10 / 10.0
    m = cv2.getRotationMatrix2D((w / 2, h / 2), -deg, 1.0)
    cos, sin = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(h * sin + w * cos) + 2, int(h * cos + w * sin) + 2
    m[0, 2] += nw / 2 - w / 2
    m[1, 2] += nh / 2 - h / 2
    out = cv2.warpAffine(base, m, (nw, nh), flags=cv2.INTER_NEAREST,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out, nw / 2, nh / 2


def pal_key(pal: dict) -> tuple:
    return tuple(sorted(pal.items()))


def vignette() -> np.ndarray:
    ys, xs = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    d = np.hypot((xs - OUT_W / 2) / (OUT_W / 2), (ys - OUT_H / 2) / (OUT_H / 2))
    return np.clip(1.0 - 0.22 * np.clip(d - 0.55, 0, None) ** 1.6, 0.7, 1.0)[..., None]
