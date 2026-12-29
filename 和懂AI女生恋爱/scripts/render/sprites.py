# -*- coding: utf-8 -*-
"""IP 人物与新角色 she 的像素姿态。

hero 直接读正式素材库（素材库/IP/通用动作/视角与动作.json）的已确认帧，不改造型。
she 由同一批帧换色得到：头发换成棕色，衣服换成粉色，背后的篮球换成发色（读作垂到肩后的
头发），头顶加一枚粉色发夹。网格、比例和动作与 hero 完全一致。

坐标约定：所有帧补齐到 36 列 × 32 行。第 27 行的上沿是地面线（鞋底在第 26 行）。
Pose.anchor 是双脚中心的列坐标（连续坐标），画到世界里时 anchor 对齐人物站位 x。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from canvas import hex_rgb

ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "素材库" / "Character" / "通用动作" / "视角与动作.json"
# 坐姿（站→屈膝→坐实）改用《沉思录》分镜 1 的短腿版，不再用通用库里的旧 sit
SIT_SRC = ROOT / "素材库" / "Character" / "kun" / "分镜专用" / "沉思录" / "分镜01" / "ip_sprites.json"
W, H = 36, 32
GROUND_ROW = 27
STAND_ANCHOR = 20.0   # 侧面站姿双脚中心（第 14–25 列）

HERO_PAL = {
    "#": hex_rgb("#18181b"), "h": hex_rgb("#dedde1"), "s": hex_rgb("#a6a5ae"),
    "y": hex_rgb("#ffe078"), "w": hex_rgb("#ffffff"), "r": hex_rgb("#f04438"),
    "o": hex_rgb("#f4a33e"), "a": hex_rgb("#de813b"), "b": hex_rgb("#39393f"),
    "d": hex_rgb("#9cd4f5"),
}
# she：h/s 是头发，a 是背后的头发，b 是粉色上衣，k 是深色鞋，c 是衣服上的白条，p 是发夹
SHE_PAL = {
    **HERO_PAL,
    "h": hex_rgb("#7a4e36"), "s": hex_rgb("#5a3826"), "a": hex_rgb("#7a4e36"),
    "b": hex_rgb("#ff8fb1"), "k": hex_rgb("#39393f"), "c": hex_rgb("#ffffff"),
    "p": hex_rgb("#f04438"), "q": hex_rgb("#ffd1e0"),
}


@dataclass(frozen=True)
class Pose:
    rows: tuple[str, ...]
    anchor: float = STAND_ANCHOR
    name: str = ""


def norm(rows) -> tuple[str, ...]:
    rows = list(rows) + [""] * (H - len(rows))
    return tuple(r.ljust(W, ".")[:W] for r in rows[:H])


def _feet_center(rows: tuple[str, ...]) -> float | None:
    """第 26 行是「#bbb#..#bbb#」双脚站姿时，返回双脚中心；否则 None。"""
    r = rows[GROUND_ROW - 1]
    cols = [i for i, c in enumerate(r) if c != "."]
    if not cols or ".." not in r[cols[0]:cols[-1] + 1]:
        return None
    return (cols[0] + cols[-1] + 1) / 2


def pose(rows, name: str = "", anchor: float | None = None) -> Pose:
    rows = norm(rows)
    a = anchor if anchor is not None else _feet_center(rows)
    return Pose(rows, a if a is not None else STAND_ANCHOR, name)


def mirror(p: Pose) -> Pose:
    return Pose(tuple(r[::-1] for r in p.rows), W - p.anchor, p.name + "_m")


@lru_cache(maxsize=1)
def _lib() -> dict:
    data = json.loads(LIB.read_text(encoding="utf-8"))
    return {it["id"]: it for it in data["items"]}


def lib_still(item_id: str) -> Pose:
    return pose(_lib()[item_id]["rows"], item_id)


def lib_frames(item_id: str, walk: bool = False) -> list[Pose]:
    """walk=True 时所有帧共用站姿的脚中心（避免迈步帧算出不同中心导致滑步）。"""
    if item_id == "sit":
        rows_list = json.loads(SIT_SRC.read_text(encoding="utf-8"))["sit"]
        return [pose(r, f"sit[{i}]") for i, r in enumerate(rows_list)]
    frames = _lib()[item_id]["frames"]
    return [pose(f["rows"], f"{item_id}[{i}]", STAND_ANCHOR if walk else None)
            for i, f in enumerate(frames)]


# ---------------------------------------------------------------- she 换色
def _she_rows(rows: tuple[str, ...], clip_frac: float) -> tuple[str, ...]:
    """把 hero 的帧换成 she 的字符：衣服区的 h 换成白条 c，鞋换成 k，加发夹 p。"""
    body_top = next((i for i, r in enumerate(rows) if "b" in r), H)
    out = []
    for i, r in enumerate(rows):
        if i >= GROUND_ROW - 2:          # 第 25、26 行是鞋
            r = r.replace("b", "k")
        elif i >= body_top:
            r = r.replace("h", "c")
        out.append(r)
    hair_rows = [i for i, r in enumerate(out) if "h" in r]
    if hair_rows:
        top = hair_rows[0] + 1
        cols = [i for i, c in enumerate(out[top]) if c == "h"]
        c0 = cols[0] + round((cols[-1] - cols[0] - 2) * clip_frac)
        for dy, patch in ((0, "pq"), (1, "pp")):
            row = list(out[top + dy])
            row[c0:c0 + 2] = patch
            out[top + dy] = "".join(row)
    return tuple(out)


def she(p: Pose, facing: str) -> Pose:
    """facing：脸朝向 'left' / 'right' / 'front'。发夹放在后脑一侧。"""
    frac = {"left": 0.72, "right": 0.28, "front": 0.75}[facing]
    return Pose(_she_rows(p.rows, frac), p.anchor, "she_" + p.name)


# ---------------------------------------------------------------- 常用姿态
class HeroPoses:
    def __init__(self):
        self.turn_r = lib_frames("turn-right")              # 正面 → 右斜面 → 右侧面
        self.front = self.turn_r[0]
        self.right = self.turn_r[2]
        self.walk_r = lib_frames("walk-right", walk=True)
        self.crouch_r = lib_frames("sit")[1]                # 屈膝（朝右）
        self.offer_r = [mirror(p) for p in lib_frames("offer")]   # 递手，镜像成朝右


class ShePoses:
    def __init__(self):
        self.walk_l = [she(p, "left") for p in lib_frames("walk-left", walk=True)]
        self.left = she(lib_still("view-left"), "left")
        self.front = she(lib_frames("turn-right")[0], "front")
        self.turn_l = [she(mirror(p), "left" if i == 2 else "front")
                       for i, p in enumerate(lib_frames("turn-right"))]
        self.offer_l = [she(p, "left") for p in lib_frames("offer")]


@lru_cache(maxsize=1)
def hero() -> HeroPoses:
    return HeroPoses()


@lru_cache(maxsize=1)
def she_poses() -> ShePoses:
    return ShePoses()


def cycle(frames: list, t: float, period: float):
    """按时间循环取帧。period 为单帧时长。"""
    return frames[int(max(t, 0) / period) % len(frames)]


# ---------------------------------------------------------------- 表情修改（只改脸上几格）
def _paint(rows: tuple[str, ...], cells: list[tuple[int, int, str]]) -> tuple[str, ...]:
    out = [list(r) for r in rows]
    for x, y, c in cells:
        out[y][x] = c
    return tuple("".join(r) for r in out)


def eyes_closed(p: Pose, skin: str = "y") -> Pose:
    """闭眼：眼白和瞳孔全部涂成肤色，中间一行画一条眼线。"""
    eye = [(x, y) for y, r in enumerate(p.rows) for x, c in enumerate(r) if c == "w"]
    if not eye:
        return p
    pupils = [(x, y) for y, r in enumerate(p.rows) for x, c in enumerate(r)
              if c == "#" and any(abs(x - ex) <= 1 and abs(y - ey) <= 1 for ex, ey in eye)
              and min(ey for _, ey in eye) <= y <= max(ey for _, ey in eye)
              and min(ex for ex, _ in eye) <= x <= max(ex for ex, _ in eye)]
    cells = [(x, y, skin) for x, y in eye + pupils]
    ys = sorted({y for _, y in eye})
    mid = ys[len(ys) // 2]
    cells += [(x, mid, "#") for x, y in eye if y == mid] + [(x, mid, "#") for x, y in pupils if y == mid]
    return Pose(_paint(p.rows, cells), p.anchor, p.name + "_closed")


def angry_brows(p: Pose) -> Pose:
    """生气：眼睛上方一行加两道斜眉（深色），只用于正面 / 侧面带眼白的帧。"""
    eye = [(x, y) for y, r in enumerate(p.rows) for x, c in enumerate(r) if c == "w"]
    if not eye:
        return p
    top = min(y for _, y in eye) - 1
    xs = sorted({x for x, y in eye if y == top + 1})
    groups, cur = [], [xs[0]]
    for x in xs[1:]:
        if x - cur[-1] > 1:
            groups.append(cur)
            cur = [x]
        else:
            cur.append(x)
    groups.append(cur)
    cells = []
    for g in groups:
        lo, hi = g[0], g[-1]
        cells += [(lo, top, "#"), (lo + 1, top, "#"), (hi, top - 1 if len(groups) > 1 and g is groups[0] else top, "#")]
    return Pose(_paint(p.rows, cells), p.anchor, p.name + "_angry")


def mouth_open_side(p: Pose) -> Pose:
    """侧面帧张嘴：把橙色嘴往下多开一格（朝左帧的嘴在第 16 行左侧）。"""
    rows = list(p.rows)
    cells = []
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == "o" and y + 1 < len(rows) and rows[y + 1][x] == "#":
                cells.append((x, y + 1, "a"))
    return Pose(_paint(p.rows, cells), p.anchor, p.name + "_talk")


def tint_pal(pal: dict, color: tuple[int, int, int], amount: float) -> dict:
    """整套调色板向某个颜色混合（夜景用），描边保持不变。"""
    out = {}
    for k, (r, g, b) in pal.items():
        out[k] = (round(r + (color[0] - r) * amount), round(g + (color[1] - g) * amount),
                  round(b + (color[2] - b) * amount))
    out["#"] = pal["#"]
    return out


def lie(p: Pose, head: str = "right") -> tuple[str, ...]:
    """躺下：整帧旋转 90°。head='right' 时顺时针转（头在右、脚在左），'left' 时逆时针。"""
    rows = p.rows
    h, w = len(rows), len(rows[0])
    if head == "right":
        return tuple("".join(rows[h - 1 - y][r] for y in range(h)) for r in range(w))
    return tuple("".join(rows[y][w - 1 - r] for y in range(h)) for r in range(w))


# ---------------------------------------------------------------- 第三组用到的表情 / 姿态改造
def _eye_boxes(rows: tuple[str, ...]) -> list[tuple[int, int, int, int]]:
    """每只眼睛（眼白 w 连成的一块）的外框 (x0, y0, x1, y1)，含端点。"""
    cells = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "w"}
    boxes, seen = [], set()
    for start in sorted(cells):
        if start in seen:
            continue
        stack, group = [start], []
        while stack:
            x, y = stack.pop()
            if (x, y) in seen or (x, y) not in cells:
                continue
            seen.add((x, y))
            group.append((x, y))
            stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1), (x + 1, y + 1),
                      (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)]
        xs, ys = [p[0] for p in group], [p[1] for p in group]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def look(p: Pose, direction: str) -> Pose:
    """正面帧斜眼：瞳孔（眼框里的 #）挪到眼框左列或右列。"""
    rows = [list(r) for r in p.rows]
    for x0, y0, x1, y1 in _eye_boxes(p.rows):
        col = x0 if direction == "left" else x1
        for y in range(y0, y1 + 1):
            pupil = any(rows[y][x] == "#" for x in range(x0, x1 + 1))
            if pupil:
                for x in range(x0, x1 + 1):
                    rows[y][x] = "#" if x == col else "w"
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_look" + direction[0])


def half_lid(p: Pose, skin: str = "y") -> Pose:
    """半眯眼：眼框最上一行涂成肤色，第二行画成眼皮线。"""
    rows = [list(r) for r in p.rows]
    for x0, y0, x1, _ in _eye_boxes(p.rows):
        for x in range(x0, x1 + 1):
            rows[y0][x] = skin
            rows[y0 + 1][x] = "#"
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_lid")


STAR_EYE = (".o.", "ooo", ".o.", "o.o")


def star_eyes(p: Pose, skin: str = "y") -> Pose:
    """星星眼：每只眼框里画一颗橙色小星。"""
    rows = [list(r) for r in p.rows]
    for x0, y0, x1, y1 in _eye_boxes(p.rows):
        w, h = x1 - x0 + 1, y1 - y0 + 1
        for dy in range(h):
            for dx in range(w):
                pat = STAR_EYE[min(dy, 3)]
                c = pat[min(dx, 2)] if w == 3 else ("o" if dx in (w // 2,) or dy == 1 else ".")
                rows[y0 + dy][x0 + dx] = "o" if c == "o" else skin
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_star")


def armless_front(p: Pose) -> Pose:
    """正面帧去掉两只垂着的手臂（第 20–24 行身体两侧），给另画的举手臂腾地方。"""
    rows = [list(r) for r in p.rows]
    for y in range(20, 25):
        for x in (27, 28, 29):
            rows[y][x] = "."
        rows[y][15] = "#"
        rows[y][26] = "#"
    for y in range(20, 24):                 # 左臂原位让给背后的球 / 头发，补齐轮廓
        rows[y][12], rows[y][13], rows[y][14] = "a", "a", "#"
    rows[24][12], rows[24][13], rows[24][14] = "#", "#", "#"
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_armless")


def droop(p: Pose) -> Pose:
    """垂头丧气：头整体低一格，眼睛半眯。"""
    from world import shift_head  # 延迟导入，避免循环依赖
    q = half_lid(p)
    return Pose(shift_head(q.rows, 1), q.anchor, p.name + "_droop")


def right_arm_off(p: Pose) -> Pose:
    """正面帧只去掉画面右侧那只手臂（给另画的举手臂腾地方）。"""
    rows = [list(r) for r in p.rows]
    for y in range(20, 25):
        for x in (27, 28, 29):
            rows[y][x] = "."
        rows[y][26] = "#"
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_noR")


def crossed_arms_left(p: Pose) -> Pose:
    """朝左侧面帧抱臂：胸前横一道袖子，手在前端，原来垂着的手涂成衣服色。"""
    rows = [list(r) for r in p.rows]
    for x in range(12, 25):
        rows[20][x] = "#"
        rows[22][x] = "#"
        rows[21][x] = "b"
    rows[21][12], rows[21][24] = "#", "#"
    rows[21][13], rows[21][14] = "y", "y"
    rows[23] = list("".join(rows[23]).replace("yy", "bb"))
    return Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_armsL")
