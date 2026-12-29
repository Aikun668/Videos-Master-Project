# -*- coding: utf-8 -*-
"""画布与绘制原语（底层原语，原样取自《AI调侃》scripts/render/canvas.py）。

世界坐标以「逻辑像素」为单位，和 IP 人物网格同一单位。镜头 z=1 时，1920×1080 画面
看到 160×90 逻辑像素（1 逻辑像素 = 12 屏幕像素）。先在超采样画布上画（每逻辑像素 SS 像素），
最后缩放到输出尺寸，推拉镜头时边缘干净。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

OUT_W, OUT_H = 1920, 1080
PX_PER_UNIT = 12            # z=1 时每逻辑像素的屏幕像素
SS = 24                     # 超采样画布：每逻辑像素 24 像素


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@dataclass(frozen=True)
class Background:
    """逻辑分辨率的世界背景。img[行, 列] 对应世界坐标 (x0 + 列, y0 + 行)。"""
    img: np.ndarray
    x0: int
    y0: int


class View:
    """一帧（或分屏的半帧）的超采样画布。

    cx、cy 是镜头中心的世界坐标，z 是缩放，out_w/out_h 是这块画面的输出像素尺寸。
    darken 只压暗背景，人物和道具不受影响。
    """

    def __init__(self, bg: Background, cx: float, cy: float, z: float,
                 out_w: int = OUT_W, out_h: int = OUT_H, darken: float = 0.0):
        self.out_w, self.out_h = out_w, out_h
        self.vw = out_w / (PX_PER_UNIT * z)
        self.vh = out_h / (PX_PER_UNIT * z)
        self.x0, self.y0 = cx - self.vw / 2, cy - self.vh / 2
        self.W, self.H = round(self.vw * SS), round(self.vh * SS)
        ix0, iy0 = math.floor(self.x0) - bg.x0, math.floor(self.y0) - bg.y0
        if ix0 < 0 or iy0 < 0:
            raise ValueError(f"镜头超出背景范围: x0={self.x0:.1f} y0={self.y0:.1f}")
        fx, fy = self.x0 - math.floor(self.x0), self.y0 - math.floor(self.y0)
        nw, nh = math.ceil(self.vw) + 2, math.ceil(self.vh) + 2
        crop = bg.img[iy0:iy0 + nh, ix0:ix0 + nw]
        if crop.shape[0] < nh or crop.shape[1] < nw:
            raise ValueError("镜头超出背景范围（右侧或下侧）")
        if darken > 0:
            crop = crop * (1.0 - darken)
        big = cv2.resize(np.clip(crop, 0, 255).astype(np.uint8), (nw * SS, nh * SS),
                         interpolation=cv2.INTER_NEAREST)
        ox, oy = round(fx * SS), round(fy * SS)
        self.img = np.ascontiguousarray(big[oy:oy + self.H, ox:ox + self.W])

    def px(self, x: float, y: float) -> tuple[int, int]:
        return round((x - self.x0) * SS), round((y - self.y0) * SS)

    def blit(self, tile: np.ndarray, x: float, y: float, alpha: float = 1.0) -> None:
        """tile 为 RGBA uint8，左上角放在世界坐标 (x, y)。"""
        if alpha <= 0.003:
            return
        px, py = self.px(x, y)
        th, tw = tile.shape[:2]
        x0, y0 = max(px, 0), max(py, 0)
        x1, y1 = min(px + tw, self.W), min(py + th, self.H)
        if x0 >= x1 or y0 >= y1:
            return
        src = tile[y0 - py:y1 - py, x0 - px:x1 - px]
        dst = self.img[y0:y1, x0:x1]
        if alpha >= 0.999 and not np.any((src[..., 3] > 0) & (src[..., 3] < 255)):
            m = src[..., 3] > 0
            dst[m] = src[..., :3][m]
            return
        a = src[..., 3:4].astype(np.float32) * (alpha / 255.0)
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

    def tint(self, color, alpha: float) -> None:
        """整块画面叠一层颜色（压暗、闪白）。"""
        if alpha <= 0.003:
            return
        col = np.array(color, np.float32)
        self.img[:] = (self.img * (1 - alpha) + col * alpha).astype(np.uint8)

    def finish(self) -> np.ndarray:
        return cv2.resize(self.img, (self.out_w, self.out_h), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- 像素图块
def pal_key(pal: dict) -> tuple:
    return tuple(sorted(pal.items()))


def _rgba_small(rows: tuple[str, ...], pal_items: tuple) -> np.ndarray:
    pal = dict(pal_items)
    h, w = len(rows), max(len(r) for r in rows)
    out = np.zeros((h, w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in pal:
                out[y, x, :3] = pal[c]
                out[y, x, 3] = 255
    return out


@lru_cache(maxsize=4096)
def tile(rows: tuple[str, ...], pal_items: tuple, scale: float = 1.0) -> np.ndarray:
    """把字符网格画成 RGBA 图块（超采样尺寸）。scale 是相对逻辑像素的放大倍数。"""
    small = _rgba_small(rows, pal_items)
    h, w = small.shape[:2]
    cell = SS * scale
    c = round(cell)
    if abs(cell - c) < 1e-6:
        return np.repeat(np.repeat(small, c, 0), c, 1)
    return cv2.resize(small, (max(1, round(w * cell)), max(1, round(h * cell))),
                      interpolation=cv2.INTER_NEAREST)


def blit_rows(v: View, rows: tuple[str, ...], pal: dict, x: float, y: float,
              alpha: float = 1.0, scale: float = 1.0, anchor: str = "tl") -> None:
    """画一个字符网格。anchor='c' 时 (x, y) 是图块中心，缩放以中心为准。"""
    t = tile(rows, pal_key(pal), round(scale * 8) / 8)
    if anchor == "c":
        x -= t.shape[1] / SS / 2
        y -= t.shape[0] / SS / 2
    v.blit(t, x, y, alpha)


@lru_cache(maxsize=4)
def vignette(w: int = OUT_W, h: int = OUT_H) -> np.ndarray:
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((xs - w / 2) / (w / 2), (ys - h / 2) / (h / 2))
    return np.clip(1.0 - 0.18 * np.clip(d - 0.6, 0, None) ** 1.6, 0.75, 1.0)[..., None]


# ---------------------------------------------------------------- 缓动
def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def prog(t: float, t0: float, t1: float) -> float:
    return clamp01((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def ease_in(p: float) -> float:
    return p ** 3


def ease_in_out(p: float) -> float:
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def lerp(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


def pop_scale(t: float, t0: float, t_peak: float, t1: float, peak: float = 1.2) -> float:
    """弹出：t0 从 0 起，t_peak 到 peak 倍，t1 回到 1.0。"""
    if t < t0:
        return 0.0
    if t < t_peak:
        return peak * ease_out(prog(t, t0, t_peak))
    return lerp(peak, 1.0, ease_out(prog(t, t_peak, t1)))
