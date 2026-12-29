# -*- coding: utf-8 -*-
"""场景背景与人物绘制。

全屏镜头的世界：地面线 GROUND=70（z=1 时在画面 78%），人物高约 23 逻辑像素。
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

import sprites as S
from canvas import Background, View, hex_rgb, pal_key, tile

GROUND = 70.0
X0, X1, Y0, Y1 = -80, 260, -60, 130

SHADOW = hex_rgb("#18181b")


def _canvas() -> tuple[np.ndarray, callable]:
    img = np.zeros((Y1 - Y0, X1 - X0, 3), np.float32)

    def fill(x0, y0, x1, y1, col):
        img[max(int(y0) - Y0, 0):max(int(y1) - Y0, 0), max(int(x0) - X0, 0):max(int(x1) - X0, 0)] = col
    return img, fill


# ---------------------------------------------------------------- bg_room（白天）
@lru_cache(maxsize=1)
def bg_room() -> Background:
    img, fill = _canvas()
    g = int(GROUND)
    wall, stripe = hex_rgb("#f3e9dc"), hex_rgb("#efe2d2")
    fill(X0, Y0, X1, g - 6, wall)
    for x in range(X0, X1, 10):
        fill(x, Y0, x + 1, g - 6, stripe)
    fill(X0, g - 6, X1, g - 5, hex_rgb("#c9a27a"))          # 踢脚线
    fill(X0, g - 5, X1, g, hex_rgb("#e3c39c"))
    floor, seam = hex_rgb("#d9ae7e"), hex_rgb("#c69a6b")
    fill(X0, g, X1, Y1, floor)
    fill(X0, g, X1, g + 1, hex_rgb("#e8c49a"))
    for i, y in enumerate(range(g + 6, Y1, 6)):
        fill(X0, y, X1, y + 1, seam)
        for x in range(X0 + (i % 2) * 11, X1, 22):
            fill(x, y - 5, x + 1, y, seam)
    # 窗：左上，蓝天白云
    wx0, wy0, wx1, wy1 = 6, 14, 34, 44
    fill(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2, hex_rgb("#b98a5e"))
    fill(wx0, wy0, wx1, wy1, hex_rgb("#a9dcf7"))
    fill(wx0, wy0 + 18, wx1, wy1, hex_rgb("#bfe6fa"))
    fill(wx0 + 4, wy0 + 6, wx0 + 13, wy0 + 9, hex_rgb("#ffffff"))
    fill(wx0 + 6, wy0 + 4, wx0 + 11, wy0 + 6, hex_rgb("#ffffff"))
    fill((wx0 + wx1) // 2 - 1, wy0, (wx0 + wx1) // 2 + 1, wy1, hex_rgb("#b98a5e"))
    fill(wx0, (wy0 + wy1) // 2 - 1, wx1, (wy0 + wy1) // 2 + 1, hex_rgb("#b98a5e"))
    fill(wx0 - 3, wy1 + 2, wx1 + 3, wy1 + 4, hex_rgb("#d4a877"))
    # 右上：一幅心形小画
    fx0, fy0 = 142, 16
    fill(fx0 - 1, fy0 - 1, fx0 + 17, fy0 + 14, hex_rgb("#b98a5e"))
    fill(fx0, fy0, fx0 + 16, fy0 + 13, hex_rgb("#fff6ec"))
    heart = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
    for r, line in enumerate(heart):
        for c, ch in enumerate(line):
            if ch == "#":
                fill(fx0 + 4 + c, fy0 + 3 + r, fx0 + 5 + c, fy0 + 4 + r, hex_rgb("#ff8fb1"))
    # 左下角盆栽
    px = -6
    fill(px, g - 10, px + 10, g, hex_rgb("#c8643b"))
    fill(px - 1, g - 11, px + 11, g - 9, hex_rgb("#a84f2c"))
    for dx, h in ((1, 9), (4, 14), (7, 11)):
        fill(px + dx, g - 11 - h, px + dx + 3, g - 11, hex_rgb("#4caf50"))
    return Background(np.clip(img, 0, 255), X0, Y0)


# ---------------------------------------------------------------- 灰色世界：影院
@lru_cache(maxsize=1)
def bg_cinema_gray() -> Background:
    img, fill = _canvas()
    fill(X0, Y0, X1, Y1, hex_rgb("#3a3a40"))
    for x in range(X0, X1, 16):
        fill(x, Y0, x + 2, int(GROUND) - 10, hex_rgb("#35353a"))
    fill(X0, int(GROUND) - 4, X1, Y1, hex_rgb("#2e2e33"))
    return Background(img, X0, Y0)


# ---------------------------------------------------------------- 人物
def gray_pal(pal: dict) -> dict:
    """灰色世界换色：亮度压到窄区间，去饱和。"""
    out = {}
    for k, (r, g, b) in pal.items():
        lum = 0.3 * r + 0.59 * g + 0.11 * b
        v = 70 + lum * 0.55
        out[k] = (int(v), int(v), int(v + 3))
    out["#"] = (40, 40, 44)
    return out


def draw_shadow(v: View, foot_x: float, scale: float = 1.0, alpha: float = 0.18,
                ground: float = GROUND) -> None:
    v.rect(foot_x - 7 * scale, ground - 0.3 * scale, 14 * scale, 1.0 * scale, SHADOW, alpha)


def char_origin(pose: S.Pose, foot_x: float, scale: float = 1.0,
                ground: float = GROUND) -> tuple[float, float]:
    return foot_x - pose.anchor * scale, ground - S.GROUND_ROW * scale


def draw_char(v: View, pose: S.Pose, pal: dict, foot_x: float, dy: float = 0.0,
              scale: float = 1.0, alpha: float = 1.0, shadow: bool = True,
              ground: float = GROUND, head_dy: int = 0) -> tuple[float, float]:
    """画人物，返回网格左上角世界坐标。head_dy<0 时头部（身体以上各行）整块上移。"""
    if shadow:
        draw_shadow(v, foot_x, scale, 0.18 * alpha, ground)
    rows = pose.rows if head_dy == 0 else shift_head(pose.rows, head_dy)
    ox, oy = char_origin(pose, foot_x, scale, ground)
    v.blit(tile(rows, pal_key(pal), round(scale * 8) / 8), ox, oy + dy, alpha)
    return ox, oy + dy


@lru_cache(maxsize=256)
def shift_head(rows: tuple[str, ...], dy: int) -> tuple[str, ...]:
    """把身体（第一行出现衣服色的行）以上的部分整体平移 dy 行。"""
    body = next((i for i, r in enumerate(rows) if "b" in r or "c" in r), len(rows))
    head = list(rows[:body])
    blank = "." * len(rows[0])
    if dy < 0:
        head = head[-dy:] + [blank] * (-dy)
        # 上移后头和身体之间空出的行用原来的脖子行补上
        head[-1] = rows[body - 1] if body >= 1 else blank
    else:
        head = [blank] * dy + head[:len(head) - dy]
    return tuple(head) + tuple(rows[body:])


# ---------------------------------------------------------------- 灰色世界：同一间屋子去色
@lru_cache(maxsize=1)
def gray_room() -> Background:
    b = bg_room()
    lum = b.img @ np.array([0.3, 0.59, 0.11], np.float32)
    v = 38 + lum * 0.33          # 比灰色人物暗一档，人物轮廓能跳出来
    return Background(np.stack([v, v, v + 3], axis=-1), b.x0, b.y0)


# ---------------------------------------------------------------- bg_bedroom_night
MATTRESS_TOP = GROUND - 9          # 床面
BED_X0, BED_X1 = 98, 152           # 床体左右（含床头板）
HEADBOARD_X = 146
DOOR_X0, DOOR_X1 = 75, 93          # 门洞，中心 84
NIGHTSTAND_X0, NIGHTSTAND_X1, NIGHTSTAND_TOP = 154, 168, GROUND - 6


@lru_cache(maxsize=1)
def bg_bedroom_night() -> Background:
    img, fill = _canvas()
    g = int(GROUND)
    fill(X0, Y0, X1, g - 5, hex_rgb("#3a3156"))
    for x in range(X0, X1, 10):
        fill(x, Y0, x + 1, g - 5, hex_rgb("#352c4f"))
    fill(X0, g - 5, X1, g - 4, hex_rgb("#2a2340"))
    fill(X0, g - 4, X1, g, hex_rgb("#463b64"))
    fill(X0, g, X1, Y1, hex_rgb("#45364f"))
    fill(X0, g, X1, g + 1, hex_rgb("#54446a"))
    for i, y in enumerate(range(g + 6, Y1, 6)):
        fill(X0, y, X1, y + 1, hex_rgb("#3a2d45"))
        for x in range(X0 + (i % 2) * 11, X1, 22):
            fill(x, y - 5, x + 1, y, hex_rgb("#3a2d45"))
    _window_moon(fill)
    # 门洞：深色走廊
    fill(DOOR_X0 - 2, g - 36, DOOR_X1 + 2, g, hex_rgb("#2a2340"))
    fill(DOOR_X0, g - 34, DOOR_X1, g, hex_rgb("#15111f"))
    fill(DOOR_X0 - 2, g - 36, DOOR_X1 + 2, g - 35, hex_rgb("#4a3f6a"))
    _bed(fill)
    # 床头柜（矮柜）
    x0, x1, top = NIGHTSTAND_X0, NIGHTSTAND_X1, int(NIGHTSTAND_TOP)
    fill(x0 - 1, top - 1, x1 + 1, g, hex_rgb("#18181b"))
    fill(x0, top, x1, g, hex_rgb("#6a4a5a"))
    fill(x0, top, x1, top + 1, hex_rgb("#866070"))
    fill(x0 + 2, top + 3, x1 - 2, top + 4, hex_rgb("#4f3644"))
    # 月光：地面一块斜光斑
    ys, xs = np.mgrid[Y0:Y1, X0:X1]
    patch = (ys >= g) & (xs - (ys - g) * 1.2 > 30) & (xs - (ys - g) * 1.2 < 52)
    img[patch] *= 1.18
    return Background(np.clip(img, 0, 255), X0, Y0)


def _window_moon(fill) -> None:
    wx0, wy0, wx1, wy1 = 26, 14, 48, 38
    fill(wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2, hex_rgb("#2a2340"))
    fill(wx0, wy0, wx1, wy1, hex_rgb("#1d2748"))
    for sx, sy in ((29, 30), (44, 33), (33, 18), (46, 17)):
        fill(sx, sy, sx + 1, sy + 1, hex_rgb("#e9e4f2"))
    for dy in range(-4, 5):                          # 月牙：亮圆减去偏移的暗圆
        for dx in range(-4, 5):
            if dx * dx + dy * dy <= 16 and (dx - 2) ** 2 + (dy + 1) ** 2 > 10:
                fill(40 + dx, 22 + dy, 41 + dx, 23 + dy, hex_rgb("#f5e9b8"))
    fill((wx0 + wx1) // 2 - 1, wy0, (wx0 + wx1) // 2, wy1, hex_rgb("#2a2340"))
    fill(wx0, (wy0 + wy1) // 2, wx1, (wy0 + wy1) // 2 + 1, hex_rgb("#2a2340"))
    fill(wx0 - 3, wy1 + 2, wx1 + 3, wy1 + 4, hex_rgb("#4a3f6a"))


def _bed(fill) -> None:
    g, mt = int(GROUND), int(MATTRESS_TOP)
    out = hex_rgb("#18181b")
    fill(HEADBOARD_X - 1, g - 25, BED_X1 + 1, g, out)                 # 床头板
    fill(HEADBOARD_X, g - 24, BED_X1, g, hex_rgb("#7a5878"))
    fill(HEADBOARD_X + 1, g - 22, BED_X1 - 1, g - 21, hex_rgb("#94709a"))
    fill(BED_X0 - 1, g - 15, BED_X0 + 3, g, out)                      # 床尾板
    fill(BED_X0, g - 14, BED_X0 + 2, g, hex_rgb("#7a5878"))
    fill(BED_X0 + 2, mt - 1, HEADBOARD_X, g - 2, out)                 # 床垫
    fill(BED_X0 + 2, mt, HEADBOARD_X, mt + 2, hex_rgb("#d8d0ea"))
    fill(BED_X0 + 2, mt + 2, HEADBOARD_X, g - 2, hex_rgb("#a99cc4"))
    fill(BED_X0 + 3, g - 2, BED_X0 + 5, g, out)                       # 床腿
    fill(HEADBOARD_X - 4, g - 2, HEADBOARD_X - 2, g, out)
    fill(112, mt - 5, HEADBOARD_X, mt, out)                           # 长枕头（两人共用）
    fill(113, mt - 4, HEADBOARD_X - 1, mt, hex_rgb("#e9e4f2"))
    fill(129, mt - 4, 130, mt, hex_rgb("#c9c2dc"))


# ---------------------------------------------------------------- bg_qixi（七夕夜街）
ROPE_Y0, ROPE_SAG = 6.0, 6.0          # 灯笼挂绳：两端高、中间下垂
LANTERN_XS = (20.0, 44.0, 68.0, 92.0, 116.0, 140.0)


def rope_y(x: float) -> float:
    return ROPE_Y0 + ROPE_SAG * (1 - ((x - 80) / 95) ** 2)


@lru_cache(maxsize=1)
def bg_qixi() -> Background:
    img, fill = _canvas()
    g = int(GROUND)
    top, horizon = np.array(hex_rgb("#17142e"), np.float32), np.array(hex_rgb("#3b2f5e"), np.float32)
    for y in range(Y0, g):
        p = min(1.0, max(0.0, (y - Y0) / (g - 10 - Y0)))
        fill(X0, y, X1, y + 1, top + (horizon - top) * p)
    for sx, sy in ((8, 18), (30, 6), (57, 22), (104, 4), (118, 20), (152, 30), (88, 26), (176, 12)):
        fill(sx, sy, sx + 1, sy + 1, hex_rgb("#e9e4f2"))
    for dy in range(-5, 6):                              # 月牙
        for dx in range(-5, 6):
            if dx * dx + dy * dy <= 25 and (dx + 2) ** 2 + (dy - 1) ** 2 > 14:
                fill(128 + dx, 32 + dy, 129 + dx, 33 + dy, hex_rgb("#f5e9b8"))
    # 远处楼群剪影 + 零星暖窗
    blocks = [(-80, 36), (-50, 44), (-20, 30), (6, 40), (26, 34), (48, 42), (70, 32), (92, 44),
              (112, 36), (136, 42), (156, 30), (180, 40), (204, 34), (228, 44)]
    rng = np.random.default_rng(7)
    for i, (bx, by) in enumerate(blocks):
        bx1 = blocks[i + 1][0] if i + 1 < len(blocks) else X1
        fill(bx, by, bx1, g - 6, hex_rgb("#26203f"))
        fill(bx, by, bx1, by + 1, hex_rgb("#332a52"))
        for wy in range(by + 4, g - 9, 5):
            for wx in range(bx + 3, bx1 - 3, 5):
                if rng.random() < 0.28:
                    fill(wx, wy, wx + 2, wy + 2, hex_rgb("#8a6a4c"))
    # 矮墙、人行道
    fill(X0, g - 6, X1, g - 5, hex_rgb("#18181b"))
    fill(X0, g - 5, X1, g, hex_rgb("#4a3f63"))
    for x in range(X0, X1, 12):
        fill(x, g - 5, x + 1, g, hex_rgb("#3e3456"))
    fill(X0, g, X1, Y1, hex_rgb("#5a4d73"))
    fill(X0, g, X1, g + 1, hex_rgb("#6e6088"))
    for i, y in enumerate(range(g + 7, Y1, 7)):
        fill(X0, y, X1, y + 1, hex_rgb("#4c4064"))
        for x in range(X0 + (i % 2) * 8, X1, 16):
            fill(x, y - 6, x + 1, y, hex_rgb("#4c4064"))
    # 挂绳
    for x in range(X0, X1):
        fill(x, round(rope_y(x)), x + 1, round(rope_y(x)) + 1, hex_rgb("#18181b"))
    return Background(np.clip(img, 0, 255), X0, Y0)
