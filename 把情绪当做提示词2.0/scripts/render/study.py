# -*- coding: utf-8 -*-
"""scene_desk：2.0 自己的书房布景（灰蓝墙、护墙板、深木地板、窗、木桌、显示器、台灯、书架）。

世界坐标以逻辑像素为单位，kun 网格 1 格 = 1 逻辑像素。静态部分烘焙成一张背景图，
夜里整张图往夜色混合，只有台灯照到的一块保留暖色。屏幕内容每帧另画（见 chat.py）。
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from canvas import Background, hex_rgb

X0, X1, Y0, Y1 = -40, 180, -20, 110
FLOOR_Y = 82
WAINSCOT_Y = 70
# 抬高椅面，不加长手臂，也不把键盘画成竖在桌边的挡板。
SEAT_Y = 66
KUN_X, KUN_Y = 24, SEAT_Y - 26  # 坐姿第 25 行的下沿对齐椅面
DESK_X0, DESK_X1, DESK_Y = 47, 124, 65      # 桌面上沿
MON = (54, 31, 100, 61)         # 显示器外框（含描边）x0, y0, x1, y1
SCREEN = (57, 34, 97, 58)       # 屏幕可画区域
KEYBOARD = (47, DESK_Y - 2, 61, DESK_Y)  # 键帽 + 底座，平放在桌面上
WINDOW = (-8, 16, 19, 47)       # 窗框 x0, y0, x1, y1（镜头 1、2 不入画，镜头 3 全景才看到）
BUILDING = (7, 34, 17)          # 窗外对面楼 x0, 楼顶 y, x1：放在右半扇窗，避开左边窗台盆栽
FAR_WINDOWS = ((8, 37), (11, 37), (14, 37))   # 对面楼三扇小窗左上角，每扇 2×2
MUG_X = 104
LAMP_X = 117                    # 台灯中线
KE_X, KE_BOTTOM = 84, 31        # 小克左下角（蹲在显示器顶上）

C = {k: hex_rgb(v) for k, v in {
    "out": "#18181b",
    "wall": "#cdd5dc", "wall_dot": "#c3ccd4",
    "rail_hi": "#e6ebef", "rail": "#aab6c1", "panel": "#b8c3cd", "panel_line": "#a9b5c0",
    "base": "#8d9aa6",
    "floor": "#a27b5a", "floor_hi": "#b48c69", "seam": "#8e6a4c",
    "frame": "#e8ecef", "frame_d": "#b9c3cc", "sky": "#2c3a59", "sky_lo": "#34446a",
    "moon": "#f2e6b6", "star": "#dfe6f2",
    "building": "#1e2640", "building_top": "#283252",
    "desk_top": "#d8a877", "desk_edge": "#b98a5d", "desk_d": "#946946",
    "chair": "#5d6675", "chair_d": "#464d59", "chair_hi": "#76808f",
    "bezel": "#30333a", "bezel_side": "#202227", "stand": "#4a4e57",
    "key": "#dde1e6", "key_base": "#8b929b",
    "mug": "#eee9de", "mug_d": "#cfc8b9", "mug_band": "#6f9a94",
    "lamp": "#6f9a94", "lamp_d": "#557c77", "lamp_in": "#fff1c4",
    "shelf": "#b98a5d", "book1": "#c7756a", "book2": "#7d93b2", "book3": "#d9b56b",
    "pot": "#c98b62", "leaf": "#7fa77a", "leaf_d": "#5f8a5d",
}.items()}
NIGHT = np.array(hex_rgb("#1a2136"), np.float32)


class Paint:
    """在逻辑分辨率的背景图上画矩形。坐标是世界坐标，区间左闭右开。"""

    def __init__(self):
        self.img = np.zeros((Y1 - Y0, X1 - X0, 3), np.float32)

    def fill(self, x0, y0, x1, y1, col) -> None:
        xa, xb = max(int(x0) - X0, 0), max(int(x1) - X0, 0)
        ya, yb = max(int(y0) - Y0, 0), max(int(y1) - Y0, 0)
        self.img[ya:yb, xa:xb] = col

    def box(self, x0, y0, x1, y1, col) -> None:
        """带 1 格描边的实心块。"""
        self.fill(x0, y0, x1, y1, C["out"])
        self.fill(x0 + 1, y0 + 1, x1 - 1, y1 - 1, col)

    def dot(self, x, y, col) -> None:
        self.fill(x, y, x + 1, y + 1, col)


def _room(p: Paint) -> None:
    p.fill(X0, Y0, X1, WAINSCOT_Y, C["wall"])
    for x in range(X0 + 3, X1, 6):                                      # 竖条纹墙纸
        p.fill(x, Y0, x + 1, WAINSCOT_Y - 1, C["wall_dot"])
    p.fill(X0, WAINSCOT_Y - 1, X1, WAINSCOT_Y, C["rail_hi"])         # 护墙板压条
    p.fill(X0, WAINSCOT_Y, X1, WAINSCOT_Y + 2, C["rail"])
    p.fill(X0, WAINSCOT_Y + 2, X1, FLOOR_Y - 3, C["panel"])
    for x in range(X0 + 2, X1, 9):
        p.fill(x, WAINSCOT_Y + 3, x + 1, FLOOR_Y - 4, C["panel_line"])
    p.fill(X0, FLOOR_Y - 3, X1, FLOOR_Y, C["base"])                  # 踢脚线
    p.fill(X0, FLOOR_Y, X1, Y1, C["floor"])
    p.fill(X0, FLOOR_Y, X1, FLOOR_Y + 1, C["floor_hi"])
    for i, y in enumerate(range(FLOOR_Y + 6, Y1, 6)):
        p.fill(X0, y, X1, y + 1, C["seam"])
        for x in range(X0 + (i % 2) * 9, X1, 18):
            p.fill(x, y - 5, x + 1, y, C["seam"])


def _window(p: Paint) -> None:
    x0, y0, x1, y1 = WINDOW
    p.box(x0, y0, x1, y1, C["frame"])
    p.fill(x0 + 2, y0 + 2, x1 - 2, y1 - 2, C["sky"])
    p.fill(x0 + 2, y0 + 20, x1 - 2, y1 - 2, C["sky_lo"])
    for sx, sy in ((5, 21), (9, 33), (15, 19)):
        p.dot(x0 + sx, sy, C["star"])
    # 对面楼：一块深色楼体，窗格的亮灭由每帧另画（见 draw_far_windows）
    p.fill(BUILDING[0], BUILDING[1], BUILDING[2], y1 - 2, C["building"])
    p.fill(BUILDING[0], BUILDING[1], BUILDING[2], BUILDING[1] + 1, C["building_top"])
    mx, my = x0 + 20, 25
    for dy in range(-3, 4):                                            # 月牙
        for dx in range(-3, 4):
            if dx * dx + dy * dy <= 9 and (dx - 2) ** 2 + (dy + 1) ** 2 > 6:
                p.dot(mx + dx, my + dy, C["moon"])
    mid = (x0 + x1) // 2
    p.fill(mid, y0 + 1, mid + 1, y1 - 1, C["frame_d"])                 # 窗棂
    p.fill(x0 + 1, 31, x1 - 1, 32, C["frame_d"])
    p.box(x0 - 2, y1 - 1, x1 + 2, y1 + 2, C["frame"])                  # 窗台
    p.box(x0 + 3, 40, x0 + 9, 46, C["pot"])                            # 窗台小盆栽
    for lx, ly, lh in ((4, 36, 4), (6, 34, 6), (8, 37, 3)):
        p.fill(x0 + lx, ly, x0 + lx + 1, ly + lh, C["leaf_d"])
        p.fill(x0 + lx - 1, ly, x0 + lx, ly + 2, C["leaf"])


def _shelf(p: Paint) -> None:
    """右墙小搁板，只在镜头 3 全景里入画。"""
    x = 131
    p.box(x, 40, x + 16, 43, C["shelf"])
    p.fill(x + 2, 43, x + 4, 47, C["out"])
    p.fill(x + 12, 43, x + 14, 47, C["out"])
    for bx, bh, col in ((1, 11, "book1"), (4, 9, "book2"), (7, 12, "book3")):
        p.box(x + bx, 40 - bh, x + bx + 3, 41, C[col])
    p.box(x + 10, 35, x + 15, 41, C["pot"])
    for lx, ly, lh in ((11, 31, 4), (13, 30, 5)):
        p.fill(x + lx, ly, x + lx + 1, ly + lh, C["leaf_d"])
        p.fill(x + lx + 1, ly, x + lx + 2, ly + 2, C["leaf"])


def _chair(p: Paint) -> None:
    p.box(23, SEAT_Y - 20, 31, SEAT_Y - 1, C["chair"])                  # 靠背
    p.fill(24, SEAT_Y - 19, 30, SEAT_Y - 18, C["chair_hi"])
    p.fill(29, SEAT_Y - 18, 30, SEAT_Y - 2, C["chair_d"])
    p.box(29, SEAT_Y - 4, 33, SEAT_Y + 1, C["chair_d"])                 # 靠背连杆
    p.box(28, SEAT_Y, 49, SEAT_Y + 4, C["chair"])                      # 椅面
    p.fill(29, SEAT_Y + 1, 48, SEAT_Y + 2, C["chair_hi"])
    p.box(36, SEAT_Y + 4, 41, FLOOR_Y - 3, C["chair_d"])               # 气杆
    p.box(29, FLOOR_Y - 4, 49, FLOOR_Y - 1, C["chair_d"])              # 五星脚
    for wx in (29, 45):
        p.box(wx, FLOOR_Y - 2, wx + 4, FLOOR_Y + 1, C["out"])


def _desk(p: Paint) -> None:
    p.fill(DESK_X0 - 1, DESK_Y - 1, DESK_X1 + 1, DESK_Y + 4, C["out"])
    p.fill(DESK_X0, DESK_Y, DESK_X1, DESK_Y + 1, C["desk_top"])
    p.fill(DESK_X0, DESK_Y + 1, DESK_X1, DESK_Y + 3, C["desk_edge"])
    for lx in (49, DESK_X1 - 5):
        p.box(lx, DESK_Y + 3, lx + 4, FLOOR_Y + 1, C["desk_d"])
    p.box(94, DESK_Y + 3, 117, FLOOR_Y - 2, C["desk_edge"])            # 抽屉柜
    p.fill(95, DESK_Y + 9, 116, DESK_Y + 10, C["out"])
    for hy in (DESK_Y + 6, DESK_Y + 12):
        p.fill(103, hy, 108, hy + 1, C["out"])


def _monitor(p: Paint) -> None:
    x0, y0, x1, y1 = MON
    p.box(x1 - 2, y0 + 2, x1 + 2, y1 - 2, C["bezel_side"])            # 侧面：屏幕微微转向 kun
    p.box(x0, y0, x1, y1, C["bezel"])
    p.box(73, y1 - 1, 80, DESK_Y, C["stand"])                          # 支架
    p.box(68, DESK_Y - 2, 85, DESK_Y + 1, C["stand"])
    p.fill(75, y1 - 2, 78, y1 - 1, C["frame_d"])                       # 下边框小灯


def _keyboard(p: Paint) -> None:
    x0, y0, x1, y1 = KEYBOARD
    p.fill(x0 - 1, y0 - 1, x1 + 1, y1 + 1, C["out"])
    p.fill(x0, y1 - 1, x1, y1, C["key_base"])
    for x in range(x0, x1, 2):
        p.fill(x, y0, x + 1, y1 - 1, C["key"])


def _mug(p: Paint) -> None:
    x = MUG_X
    p.box(x + 5, 59, x + 8, 63, C["mug"])                              # 把手
    p.fill(x + 6, 60, x + 7, 62, C["out"])
    p.box(x, 58, x + 6, DESK_Y, C["mug"])
    p.fill(x + 1, 61, x + 5, 62, C["mug_band"])
    p.fill(x + 1, DESK_Y - 2, x + 5, DESK_Y - 1, C["mug_d"])


def _lamp(p: Paint) -> None:
    cx = LAMP_X
    p.box(cx - 5, DESK_Y - 3, cx + 5, DESK_Y + 1, C["lamp_d"])         # 底座
    p.box(cx - 1, 49, cx + 2, DESK_Y - 2, C["lamp_d"])                 # 灯杆
    for k, y in enumerate(range(44, 50)):                              # 灯罩（梯形）
        half = 2 + k
        p.fill(cx - half - 1, y, cx + half + 2, y + 1, C["out"])
        if 0 < k < 5:
            p.fill(cx - half, y, cx + half + 1, y + 1, C["lamp"])
    p.fill(cx - 5, 49, cx + 6, 50, C["lamp_in"])                       # 灯罩口


def _window_day(p: Paint) -> None:
    """第二天的窗：浅蓝天、两朵云、对面楼不亮灯，窗框和盆栽与夜里一致。"""
    x0, y0, x1, y1 = WINDOW
    p.box(x0, y0, x1, y1, C["frame"])
    p.fill(x0 + 2, y0 + 2, x1 - 2, y1 - 2, hex_rgb("#a9d6f0"))
    p.fill(x0 + 2, y0 + 20, x1 - 2, y1 - 2, hex_rgb("#c3e3f5"))
    for cx, cy, w in ((x0 + 5, 21, 7), (x0 + 15, 26, 6)):
        p.fill(cx, cy, cx + w, cy + 2, hex_rgb("#ffffff"))
        p.fill(cx + 1, cy - 1, cx + w - 2, cy, hex_rgb("#ffffff"))
    p.fill(BUILDING[0], BUILDING[1], BUILDING[2], y1 - 2, hex_rgb("#b9c3cc"))
    p.fill(BUILDING[0], BUILDING[1], BUILDING[2], BUILDING[1] + 1, hex_rgb("#cdd5dc"))
    for wx, wy in FAR_WINDOWS:
        p.fill(wx, wy, wx + 2, wy + 2, hex_rgb("#8d9aa6"))
    mid = (x0 + x1) // 2
    p.fill(mid, y0 + 1, mid + 1, y1 - 1, C["frame_d"])
    p.fill(x0 + 1, 31, x1 - 1, 32, C["frame_d"])
    p.box(x0 - 2, y1 - 1, x1 + 2, y1 + 2, C["frame"])
    p.box(x0 + 3, 40, x0 + 9, 46, C["pot"])
    for lx, ly, lh in ((4, 36, 4), (6, 34, 6), (8, 37, 3)):
        p.fill(x0 + lx, ly, x0 + lx + 1, ly + lh, C["leaf_d"])
        p.fill(x0 + lx - 1, ly, x0 + lx, ly + 2, C["leaf"])


@lru_cache(maxsize=2)
def _day(daylight: bool = False) -> np.ndarray:
    p = Paint()
    _room(p)
    (_window_day if daylight else _window)(p)
    _shelf(p)
    _chair(p)
    _desk(p)
    _monitor(p)
    _keyboard(p)
    _mug(p)
    _lamp(p)
    return p.img


@lru_cache(maxsize=1)
def bg_daylight() -> Background:
    """第二天白天的房间：窗外换成蓝天，其余和夜里同一套布景。"""
    return Background(np.clip(_day(True), 0, 255), X0, Y0)


def _lamp_pool() -> np.ndarray:
    """台灯照到的地方：灯罩口那一行，加上灯下桌面的一条亮带。墙上不画光锥。"""
    ys, xs = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    mouth = (ys >= 49) & (ys < 50) & (np.abs(xs - (LAMP_X + 0.5)) <= 5.5)
    strip = (ys >= DESK_Y) & (ys < DESK_Y + 1) & (xs >= LAMP_X - 11.5) & (xs < DESK_X1)   # 只在桌面上，不伸出桌沿
    return mouth | strip


@lru_cache(maxsize=32)
def bg(dark: float = 0.0) -> Background:
    """dark=0 是开着顶灯的晚上；dark>0 时往夜色混合，台灯光区少压一些。"""
    img = _day().copy()
    if dark > 0:
        lit = _lamp_pool()
        night = img * (1 - dark) + NIGHT * dark
        warm = img * (1 - dark * 0.35) + np.array(hex_rgb("#ffe2a8"), np.float32) * (dark * 0.12)
        img = np.where(lit[..., None], warm, night)
    return Background(np.clip(img, 0, 255), X0, Y0)


def mix(col, dark: float):
    """单个颜色按同样的夜色混合（给每帧另画的道具和人物用）。"""
    if dark <= 0:
        return col
    return tuple(round(c * (1 - dark) + n * dark) for c, n in zip(col, NIGHT))
