# -*- coding: utf-8 -*-
"""把人物画进世界：脚底对齐地面、影子、头部平移、灰色世界换色。

原样取自《和懂AI女生恋爱》scripts/render/world.py 中与人物有关的部分；
场景背景（卧室、影院、七夕等）是那部片专用的，没有搬过来。
"""
from __future__ import annotations

from . import sprites as S
from .canvas import View, hex_rgb, pal_key, tile

GROUND = 70.0
SHADOW = hex_rgb("#18181b")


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
