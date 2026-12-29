# -*- coding: utf-8 -*-
"""儿子 kid 的换色，以及散落在《和懂AI女生恋爱》各组镜头文件里的姿态函数。

全部原样搬运，函数体没有改动。出处：
- kid_pose、KID_PAL、kneel、shocked、mouth_open_front：group4.py
- crossed_arms（朝右侧面抱臂）：group2.py
"""
from __future__ import annotations

from functools import lru_cache

from . import sprites as S
from .canvas import hex_rgb

# 你家娃：棕发、浅蓝上衣，白条、深色鞋
KID_PAL = {**S.HERO_PAL, "h": hex_rgb("#a8805f"), "s": hex_rgb("#7d5a40"), "b": hex_rgb("#6cb6e8"),
           "c": hex_rgb("#ffffff"), "k": hex_rgb("#39393f")}


def kid_pose(p: S.Pose) -> S.Pose:
    """你家娃：hero 的帧，衣服上的条纹换成白色、鞋换成深色（配色见 KID_PAL：棕发、浅蓝上衣）。"""
    body_top = next((i for i, r in enumerate(p.rows) if "b" in r), S.H)
    rows = [r.replace("b", "k") if i >= S.GROUND_ROW - 2 else (r.replace("h", "c") if i >= body_top else r)
            for i, r in enumerate(p.rows)]
    return S.Pose(tuple(rows), p.anchor, "kid_" + p.name)


@lru_cache(maxsize=8)
def crossed_arms(p: S.Pose) -> S.Pose:
    """抱臂（朝右侧面帧）：胸前横一道袖子，手在前端。"""
    rows = [list(r) for r in p.rows]
    for x in range(15, 28):
        rows[20][x] = "#"
        rows[22][x] = "#"
        rows[21][x] = "b"
    rows[21][15], rows[21][27] = "#", "#"
    rows[21][25], rows[21][26] = "y", "y"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_arms")


def kneel(p: S.Pose) -> S.Pose:
    """单膝跪地（朝右）：屈膝帧整体下沉 2 行，前腿立起（膝盖朝前、脚踩地），后膝着地。"""
    blank = "." * S.W
    rows = [list(r) for r in [blank, blank, *p.rows[:25], *p.rows[27:]]]
    for y, seg in ((23, "####"), (24, "bbb#"), (25, "#bb#"), (26, "#bbbb#")):
        for k, c in enumerate(seg):
            rows[y][26 + k] = c
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_kneel")


def shocked(p: S.Pose) -> S.Pose:
    """瞪眼：眼框涂白，只在中心留一个小瞳孔。"""
    rows = [list(r) for r in p.rows]
    for x0, y0, x1, y1 in S._eye_boxes(p.rows):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                rows[y][x] = "w"
        rows[(y0 + y1 + 1) // 2][(x0 + x1 + 1) // 2] = "#"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_shock")


def mouth_open_front(p: S.Pose) -> S.Pose:
    """正面帧张嘴：嘴下面那一行描边改成红色口腔。"""
    rows = [list(r) for r in p.rows]
    for y in range(len(rows) - 1):
        for x, c in enumerate(rows[y]):
            if c == "o" and rows[y + 1][x] == "#":
                rows[y + 1][x] = "r"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_open")
