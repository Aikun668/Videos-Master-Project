# -*- coding: utf-8 -*-
"""素材库里的正式素材：kun 坐姿、小克。只读素材库和表情像素。

坐标约定：kun 用 36×32 网格（1 格 = 1 逻辑像素）。坐姿取自
素材库/Character/kun/分镜专用/沉思录/分镜01/ip_sprites.json 的 sit[1]（短腿坐、朝右）。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from canvas import hex_rgb

ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "素材库"
SIT_SRC = LIB / "Character" / "kun" / "分镜专用" / "沉思录" / "分镜01" / "ip_sprites.json"
KE_SRC = LIB / "其他素材" / "摆件道具" / "小克" / "素材信息.json"

KUN_PAL = {
    "#": hex_rgb("#18181b"), "h": hex_rgb("#dedde1"), "s": hex_rgb("#a6a5ae"),
    "y": hex_rgb("#ffe078"), "w": hex_rgb("#ffffff"), "r": hex_rgb("#f04438"),
    "o": hex_rgb("#f4a33e"), "a": hex_rgb("#de813b"), "b": hex_rgb("#39393f"),
    "d": hex_rgb("#9cd4f5"),
}
SEAT_ROW = 25          # 坐姿身体最下面一行（屁股的描边），对齐椅面
HEAD_ROWS = range(5, 20)


@lru_cache(maxsize=1)
def sit_rows() -> tuple[str, ...]:
    rows = json.loads(SIT_SRC.read_text(encoding="utf-8"))["sit"][1]
    return tuple(r.ljust(36, ".")[:36] for r in rows)


def _grid(rows):
    return [list(r) for r in rows]


def _join(g) -> tuple[str, ...]:
    return tuple("".join(r) for r in g)


def _is_head(x: int, y: int) -> bool:
    # 背后篮球在第 18–19 行左侧，不跟着头动
    return y in HEAD_ROWS and (x >= 10 or y <= 17)


@lru_cache(maxsize=64)
def shift_head(rows: tuple[str, ...], dx: int = 0, dy: int = 0) -> tuple[str, ...]:
    """头整块平移（前倾 dx=+1，低头 dy=+1/+2），身体和篮球不动。"""
    if dx == 0 and dy == 0:
        return rows
    src = _grid(rows)
    g = _grid(rows)
    cells = [(x, y, src[y][x]) for y in HEAD_ROWS for x in range(36)
             if _is_head(x, y) and src[y][x] != "."]
    for x, y, _ in cells:
        g[y][x] = "."
    # 头挪开后露出的身体顶部补成描边，避免出现空洞
    if dy > 0:
        for x in range(11, 23):
            if g[20][x] == ".":
                g[20][x] = "#"
    for x, y, c in cells:
        nx, ny = x + dx, y + dy
        if 0 <= nx < 36 and 0 <= ny < 32:
            g[ny][nx] = c
    return _join(g)


def _eye_cells(rows) -> list[tuple[int, int]]:
    return [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "w"]


@lru_cache(maxsize=64)
def face(rows: tuple[str, ...], mood: str) -> tuple[str, ...]:
    """只改眼睛和嘴：normal / angry（压眉）/ yell（压眉+张嘴）/ tired（半眯）/ blink。"""
    if mood == "normal":
        return rows
    g = _grid(rows)
    eye = _eye_cells(rows)
    if not eye:
        return rows
    x0, x1 = min(x for x, _ in eye), max(x for x, _ in eye)
    y0, y1 = min(y for _, y in eye), max(y for _, y in eye)
    if mood in ("angry", "yell"):
        # 眉毛从后往前压低：眼眶上一行后半截 + 眼白右上角一格
        g[y0 - 1][x0] = "#"
        g[y0 - 1][x0 + 1] = "#"
        g[y0][x1 - 1] = "#"
        g[y0][x1] = "#"
        g[y0][x0 + 1] = "#"
    if mood == "yell":
        _open_beak(g)
    if mood == "tired":
        for x in range(x0, x1 + 1):
            g[y0][x] = "y"
            g[y0 + 1][x] = "#"
    if mood in ("blink", "cough"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = "y"
        for x in range(x0, x1 + 1):
            g[y0 + 2][x] = "#"
    if mood == "cough":
        _open_beak(g)
    if mood == "wide":
        # 瞪眼：同 ip_render family.shocked，眼框涂白，只在中心留一个瞳孔
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = "w"
        g[(y0 + y1 + 1) // 2][(x0 + x1 + 1) // 2] = "#"
    return _join(g)


def _open_beak(g) -> None:
    """张嘴：找到橙色嘴（o），下面一行画红色口腔，再下一行画下嘴唇。"""
    cells = [(x, y) for y, r in enumerate(g) for x, c in enumerate(r) if c == "o"]
    if not cells:
        return
    y = max(yy for _, yy in cells)
    xs = sorted(x for x, yy in cells if yy == y)
    for x in xs[:-1]:
        g[y + 1][x] = "r"
    g[y + 1][xs[-1]] = "#"
    g[y + 2][xs[0] - 1] = "#"
    for x in xs:
        g[y + 2][x] = "o"
    g[y + 2][xs[-1] + 1] = "#"
    for x in range(xs[0] - 1, xs[-1] + 1):
        if g[y + 3][x] == ".":
            g[y + 3][x] = "#"


# ---------------------------------------------------------------- 小克
@lru_cache(maxsize=1)
def _ke() -> dict:
    return json.loads(KE_SRC.read_text(encoding="utf-8"))


def ke_pal() -> dict:
    return {k: hex_rgb(v["hex"]) for k, v in _ke()["palette"].items()}


@lru_cache(maxsize=2)
def ke_rows(blink: bool = False) -> tuple[str, ...]:
    rows = tuple(_ke()["rows"])
    if not blink:
        return rows
    g = _grid(rows)
    for y in (5, 6):
        for x, c in enumerate(g[y]):
            if c == "e":
                g[y][x] = "b" if y == 5 else "#"
    return _join(g)
