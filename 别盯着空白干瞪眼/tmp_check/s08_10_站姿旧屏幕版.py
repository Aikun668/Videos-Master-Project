"""镜头 8–10（25.99–35.44）：三条岔路都打了叉 → 深夜反复比较 → 关掉屏幕，只剩一个白点。

镜头 8（25.99–28.89）：远景岔路口，世界图 520×290（镜头要退到 0.96，比 480×270 大一圈）。
  hero 背影站在下方中央，三条路向远处分叉，路尽头三块路牌（页面 / 服务器 / 线团）。
镜头 9（28.89–33.26）：硬切到夜晚桌面，世界图 560×300。显示器在右，hero 侧面站在左边的站立桌前打字，窗和月亮在左上。
镜头 10（33.26–35.44）：显像管关机压成白点，屋里只剩月光，随后全部暗到纯黑；镜头推到 1.40 对准白点。

入口状态（25.99）：镜头 7 还没做，这里是硬切进来的第一帧，见文末汇报。
出口状态（35.44，交给 s11_12）：全黑 #000000，只有一个 2×2 白点；
  世界坐标白点 (305–306, 119–120)，镜头 (306, 120, 1.40)。和 s11_12 的白点 (239–240, 106–107)、
  镜头 (240, 107, 1.40) 只差整数平移 (66, 13)，两边都不贴世界边，所以出画面逐像素一致。

人物素材：stand("type") = view-right 换成打字手臂、stand("slump") = 头沉眼皮压（已验收，tmp_check/s09_redo/stand_side.py，
  TODO 交主窗口收进 sprites）；hero_droop = view-back 头往下沉 2 像素（临时）。
"""

from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

import sprites as sp
from audio import Cue
from core import (BLUE, COLD_FLOOR, COLD_LINE, COLD_WALL, FADED_LIGHT, FPS, GOLD, GREY_MID, INK, ORANGE, RED,
                  WHITE, WOOD_LINE, Key, camera, clamp01, draw_hero, ease_in, ease_in_out, ease_out, lerp, progress, shoot)

SPAN = (25.99, 35.44)
ONE = 1 / FPS


def snap(t: float) -> float:
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T_MEI, T_TIAO, T_LU = 26.07, 26.31, 26.51
T_DOU, T_XIANG, T_SHI, T_CUO = 26.95, 27.19, 27.43, 27.63
T_CUT9 = 28.89
T_NA, T_GE, T_BI, T_BIAN1, T_BIAN2 = 28.966, 30.366, 31.606, 32.046, 32.526
T_ZUI, T_MEI2, T_ZUO = 33.336, 34.096, 34.256

STAMP_T = tuple(snap(x) for x in (T_MEI, T_TIAO, T_LU))  # 红叉落定的帧
LOOK_T = tuple(snap(x) for x in (T_DOU, T_XIANG, T_SHI))
CUO = snap(T_CUO)
POP_T = tuple(snap(T_GE + 0.18 * i) for i in range(6))  # 6 个图标依次弹出，到 31.27
BI0, BI1 = snap(T_BI), snap(T_BI) + 0.20  # 「比」两个图标吸进对比槽
FLIP1, FLIP2, FLIP_DUR = snap(T_BIAN1), snap(T_BIAN2), 0.10  # 翻牌 3 帧
LEAN0, LEAN1 = 33.34, 33.74  # 「最后」往后靠
OFF0 = snap(T_MEI2)  # 34.100 起上下压
OFF_LINE = OFF0 + 2 / FPS  # 压成横线
DONE = snap(T_ZUO)  # 34.267 压成白点；室内光同帧硬切成月光
BLACK0, BLACK1 = 34.40, 35.30  # 月光也暗下去，35.30 起纯黑

# ================================================================ 镜头 8：岔路口
X_W, X_H = 520, 290
X_HERO, X_FEET = 260, 238
X_SKY, X_GROUND, X_ROAD = COLD_WALL, COLD_FLOOR, "#cbc7bd"
X_HORIZON = 112
ROADS = (
    ((236, 252), (262, 252), (128, 128), (112, 128)),
    ((250, 252), (270, 252), (266, 120), (254, 120)),
    ((258, 252), (284, 252), (408, 128), (392, 128)),
)
SIGNS = ((120, 100, "page"), (260, 92, "server"), (400, 100, "tangle"))  # 路牌中心，图标
SIGN_HW, SIGN_HH = 17, 12

CAM8 = camera(Key(SPAN[0], 260, 145, 1.00), Key(T_CUT9, 260, 145, 0.96))  # 缓退，人显得更小


def draw_sign_icon(d: ImageDraw.ImageDraw, cx: int, cy: int, kind: str) -> None:
    if kind == "page":  # 线框页面
        d.rectangle([cx - 8, cy - 6, cx + 8, cy + 6], outline=INK)
        d.line([cx - 8, cy - 3, cx + 8, cy - 3], fill=INK)
        d.rectangle([cx - 6, cy - 1, cx - 1, cy + 4], fill=FADED_LIGHT)
        for y in (cy, cy + 2, cy + 4):
            d.line([cx + 1, y, cx + 6, y], fill=GREY_MID)
    elif kind == "server":  # 机箱 + 一列绿灯
        d.rectangle([cx - 5, cy - 8, cx + 5, cy + 8], fill="#39393f", outline=INK)
        for i in range(3):
            d.rectangle([cx + 1, cy - 5 + i * 4, cx + 2, cy - 4 + i * 4], fill="#39b36b")
    else:  # 线团
        pts = [(cx - 8, cy + 2), (cx + 6, cy - 5), (cx - 4, cy - 6), (cx + 7, cy + 4), (cx - 7, cy - 2),
               (cx + 3, cy + 6), (cx - 2, cy - 7), (cx + 8, cy)]
        d.line(pts, fill=INK, width=1)


@lru_cache(maxsize=1)
def crossroads_world() -> Image.Image:
    img = Image.new("RGB", (X_W, X_H), X_SKY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, X_HORIZON, X_W, X_H], fill=X_GROUND)
    d.line([0, X_HORIZON, X_W, X_HORIZON], fill=COLD_LINE)
    for poly in ROADS:
        d.polygon(poly, fill=X_ROAD, outline=COLD_LINE)
    for (cx, cy, kind), poly in zip(SIGNS, ROADS):
        end_y = poly[2][1]
        d.rectangle([cx - 1, cy + SIGN_HH, cx + 1, end_y], fill=INK)  # 立杆插在路尽头
        d.rectangle([cx - SIGN_HW, cy - SIGN_HH, cx + SIGN_HW, cy + SIGN_HH], fill=INK)
        d.rectangle([cx - SIGN_HW + 2, cy - SIGN_HH + 2, cx + SIGN_HW - 2, cy + SIGN_HH - 2], fill=WHITE)
        draw_sign_icon(d, cx, cy, kind)
    return img


def draw_x(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, color: str) -> None:
    hw, hh = 12 * s, 8 * s
    for sx in (-1, 1):
        d.line([round(cx - hw), round(cy - sx * hh), round(cx + hw), round(cy + sx * hh)], fill=color, width=3)


def draw_stamps(img: Image.Image, t: float) -> None:
    """「每」「条」「路」三个红叉依次砸在路牌上：1.6 倍 → 1.0，4 帧，落定帧 = 字起点；「错」同时闪 2 帧。"""
    d = ImageDraw.Draw(img)
    flash = CUO - 1e-6 <= t < CUO + 2 * ONE - 1e-6
    for (cx, cy, _), land in zip(SIGNS, STAMP_T):
        start = land - 3 * ONE - 1e-4
        if t < start:
            continue
        s = 1.6 - 0.6 * progress(t, start, land, "out")
        draw_x(d, cx, cy, s, GOLD if flash else RED)


def droop_back() -> sp.Sprite:
    """垂头丧气的背影（占位：view-back 的头往下沉 2 像素）。

    # TODO 正式素材 hero_droop
    """
    s = sp.view("view-back")
    head = tuple((x, y + 2, c) for x, y, c in s.cells if y <= 16)
    body = tuple(c for c in s.cells if c[1] > 16)
    return sp.Sprite(head + body, s.ground, s.anchor)


def crossroads_hero(t: float) -> sp.Sprite:
    if t >= CUO - 1e-6:
        return droop_back()
    q = sp.view("view-rear-quarter")
    if t >= LOOK_T[2] - 1e-6:
        return q  # 右路
    if t >= LOOK_T[1] - 1e-6:
        return sp.view("view-back")  # 中路
    if t >= LOOK_T[0] - 1e-6:
        return q.mirrored()  # 左路
    return sp.view("view-back")


def crossroads_frame(t: float) -> Image.Image:
    img = crossroads_world().copy()
    draw_stamps(img, t)
    draw_hero(img, crossroads_hero(t), X_HERO, X_FEET, 2, shadow=COLD_LINE)
    return shoot(img, CAM8, t)


# ================================================================ 镜头 9–10：夜晚桌面
D_W, D_H = 560, 300
NIGHT_WALL, NIGHT_FLOOR, NIGHT_LINE = "#1b2240", "#141a33", "#2b3a66"
DESK, DESK_TOP = "#2b3a66", "#3b4c80"
GLASS, MOON, SCREEN = "#0f1530", "#cfe3ff", "#eef6ff"
SCREEN_OFF = "#0b0e1a"
D_FLOOR = 234
SCREEN_BOX = (182, 60, 429, 179)  # 屏幕内框（含端点），中心 (306, 120)
DOT = (305, 119, 306, 120)  # 关机白点 = s11_12 的白点平移 (66, 13)
D_HERO = 140
DESK_X, DESK_Y = 156, 226  # 站立桌左沿、桌面（对齐站姿的手）

GRID = tuple((236 + 70 * (i % 3), 80 + 34 * (i // 3)) for i in range(6))  # 图标中心
PICK = (0, 4)  # 吸进对比槽的两个：锤子、闪电
SLOTS = ((262, 152), (350, 152))

CAM9 = camera(
    Key(T_CUT9, 260, 155, 1.00),
    Key(33.26, 306, 120, 1.15),  # 缓推向屏幕，终点对准屏幕中心（= 之后的白点）
    Key(DONE, 306, 120, 1.15),
    Key(SPAN[1], 306, 120, 1.40),  # 白点保持在画面正中，推到 1.40
)


@lru_cache(maxsize=1)
def desk_room() -> Image.Image:
    """不含屏幕内容和人物的夜晚桌面。"""
    img = Image.new("RGB", (D_W, D_H), NIGHT_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, D_FLOOR, D_W, D_H], fill=NIGHT_FLOOR)
    d.line([0, D_FLOOR, D_W, D_FLOOR], fill=NIGHT_LINE)
    d.rectangle([24, 50, 104, 130], fill=NIGHT_LINE)  # 窗框
    d.rectangle([28, 54, 100, 126], fill=GLASS)
    d.rectangle([66, 54, 67, 126], fill=NIGHT_LINE)  # 窗棂（月亮画在玻璃上之后会补画）
    d.rectangle([DESK_X, DESK_Y, D_W, DESK_Y + 1], fill=DESK_TOP)  # 站立桌：实心桌柜，没有椅子
    d.rectangle([DESK_X, DESK_Y + 2, D_W, D_FLOOR - 1], fill=DESK, outline=INK)
    d.line([DESK_X + 1, DESK_Y + 2, D_W - 1, DESK_Y + 2], fill="#34467a")
    d.line([DESK_X + 3, DESK_Y + 5, DESK_X + 20, DESK_Y + 5], fill=INK)  # 抽屉缝
    d.rectangle([154, 224, 174, 225], fill="#9aa4c4", outline=INK)  # 键盘（浅色键帽）
    for kx in range(156, 173, 3):
        d.point((kx, 224), fill="#dfe6f7")
    d.rectangle([296, 186, 315, 219], fill=INK)  # 显示器支架（加长落到桌面）
    d.rectangle([272, 220, 339, 225], fill=INK)
    d.rectangle([176, 54, 435, 185], fill=INK)  # 显示器边框
    d.rectangle([178, 56, 433, 183], fill="#39393f")
    return img


def draw_moon(img: Image.Image, t: float) -> None:
    """「那天晚上」：月亮在窗里上升 6 像素。"""
    d = ImageDraw.Draw(img)
    cy = 96 - round(6 * progress(t, 28.97, 29.53, "out"))
    d.ellipse([55, cy - 9, 73, cy + 9], fill=MOON)
    d.rectangle([66, 54, 67, 126], fill=NIGHT_LINE)


# ---------------------------------------------------------------- 屏幕：工具图标与对比槽
@lru_cache(maxsize=None)
def icon(i: int) -> Image.Image:
    """通用工具图标（14×14 画，放大成 28×28）：锤、扳手、齿轮、方块、闪电、书。"""
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if i == 0:  # 锤
        d.rectangle([6, 4, 7, 13], fill=WOOD_LINE)
        d.rectangle([2, 1, 11, 4], fill=GREY_MID, outline=INK)
    elif i == 1:  # 扳手
        d.line([3, 11, 9, 5], fill=GREY_MID, width=3)
        d.ellipse([7, 1, 13, 7], outline=GREY_MID, width=2)
    elif i == 2:  # 齿轮
        for a in range(8):
            x, y = 7 + 5.5 * math.cos(a * math.pi / 4), 7 + 5.5 * math.sin(a * math.pi / 4)
            d.rectangle([round(x) - 1, round(y) - 1, round(x), round(y)], fill=ORANGE)
        d.ellipse([2, 2, 11, 11], fill=ORANGE)
        d.ellipse([5, 5, 8, 8], fill=SCREEN)
    elif i == 3:  # 方块
        d.rectangle([2, 2, 11, 11], fill=BLUE, outline=INK)
        d.rectangle([4, 4, 5, 5], fill=WHITE)
    elif i == 4:  # 闪电
        d.polygon([(8, 0), (2, 8), (6, 8), (4, 13), (11, 5), (7, 5)], fill=GOLD, outline=INK)
    else:  # 书
        d.rectangle([2, 2, 11, 12], fill=RED, outline=INK)
        d.rectangle([4, 3, 10, 4], fill=WHITE)
    return img.resize((28, 28), Image.NEAREST)  # 屏幕上按 2 倍像素显示


def faded(part: Image.Image) -> Image.Image:
    out = Image.new("RGBA", part.size, FADED_LIGHT)
    out.putalpha(part.getchannel("A"))
    return out


def paste_icon(img: Image.Image, part: Image.Image, cx: float, cy: float, sx: float = 1.0) -> None:
    if sx < 1:
        w = max(1, round(part.width * sx))
        part = part.resize((w, part.height), Image.NEAREST)
    img.paste(part, (round(cx - part.width / 2), round(cy - part.height / 2)), part)


def card_positions(t: float) -> tuple[tuple[float, float], tuple[float, float], float]:
    """两张对比卡的中心和横向压扁比例。翻一次 = 压扁翻面 + 左右互换位置。"""
    (lx, ly), (rx, ry) = SLOTS
    a, b, sx = (lx, ly), (rx, ry), 1.0
    for k, f in enumerate((FLIP1, FLIP2)):
        if t < f - 1e-6:
            break
        p = progress(t, f, f + FLIP_DUR)
        sx = abs(math.cos(math.pi * p)) if p < 1 else 1.0
        e = ease_in_out(p)
        if k == 0:
            a, b = (lerp(lx, rx, e), ly), (lerp(rx, lx, e), ry)
        else:
            a, b = (lerp(rx, lx, e), ly), (lerp(lx, rx, e), ry)
    return a, b, sx


def draw_screen_content(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle(SCREEN_BOX, fill=SCREEN)
    if t >= BI0 - 1e-6:  # 对比槽
        for cx, cy in SLOTS:
            d.rectangle([cx - 21, cy - 19, cx + 21, cy + 19], outline=GREY_MID)
    for i, (gx, gy) in enumerate(GRID):
        age = t - POP_T[i]
        if age < -1e-6:
            continue
        if t >= BI0 - 1e-6 and i not in PICK:
            paste_icon(img, faded(icon(i)), gx, gy)  # 没被选中的变灰
            continue
        if i in PICK and t >= BI0 - 1e-6:
            continue  # 由下面的对比卡来画
        paste_icon(img, icon(i), gx, gy - (2 if age < 2 * ONE else 0))
    if t < BI0 - 1e-6:
        return
    k = progress(t, BI0, BI1, "inout")
    cards = card_positions(t)
    for j, i in enumerate(PICK):
        gx, gy = GRID[i]
        cx, cy = cards[j]
        x, y = lerp(gx, cx, k), lerp(gy, cy, k)
        if k >= 1:
            w = max(1, round(38 * cards[2]))
            d.rectangle([round(x - w / 2), round(y - 17), round(x + w / 2), round(y + 17)], fill=WHITE, outline=INK)
        paste_icon(img, icon(i), x, y, cards[2] if k >= 1 else 1.0)


def draw_crt(img: Image.Image, t: float) -> None:
    """「没」起上下压成横线，「做」压成白点；之后屏幕黑，白点留着。"""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = SCREEN_BOX
    d.rectangle(SCREEN_BOX, fill=SCREEN_OFF)
    ky = progress(t, OFF0, OFF_LINE, "in")
    kx = progress(t, OFF_LINE, DONE, "in")
    rect = (round(lerp(x0, DOT[0], kx)), round(lerp(y0, DOT[1], ky)),
            round(lerp(x1, DOT[2], kx)), round(lerp(y1, DOT[3], ky)))
    d.rectangle(rect, fill=WHITE)


# ---------------------------------------------------------------- 人物（侧面站姿打字，已验收）
def _view_grid(view_id: str) -> dict[tuple[int, int], str]:
    rows = sp.ITEMS[view_id]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    x0 = min(x for x, _ in g)
    return {(x - x0, y): ch for (x, y), ch in g.items()}


def _put(g: dict, xs, y: int, ch: str) -> None:
    for x in xs:
        g[(x, y)] = ch


def _arm_type(lift: int) -> dict[tuple[int, int], str]:
    """上臂垂到第 23 行的手肘，前臂第 21 行水平往前，手在 x 19–20；lift=1 手和前臂末端抬 1 像素。"""
    a: dict[tuple[int, int], str] = {}
    for y in (20, 21, 22):
        a[(9, y)] = "#"
        _put(a, (10, 11), y, "b")
    _put(a, range(9, 13), 23, "#")
    _put(a, range(12, 19), 20, "#")
    _put(a, range(12, 19), 21, "b")
    _put(a, range(12, 19), 22, "#")
    _put(a, (19, 20), 20, "#")
    _put(a, (19, 20), 21, "y")
    _put(a, (19, 20), 22, "#")
    a[(21, 21)] = "#"
    if lift:
        a = {(x, y - (lift if x >= 17 else 0)): c for (x, y), c in a.items()}
        _put(a, (17, 18), 22, "#")
    return a


@lru_cache(maxsize=None)
def stand(pose: str = "type", lift: int = 0) -> sp.Sprite:
    """type：view-right 换成打字手臂；slump：头沉 1 行、眼皮压下一半、手臂垂下。脚踩地（ground 27）。"""
    g = _view_grid("view-right")
    if pose == "type":
        for y in range(20, 24):  # 去掉垂着的手臂，用衣服色补平
            for x in (9, 10, 11, 12):
                if (x, y) in g:
                    g[(x, y)] = "b"
        g.update(_arm_type(lift))
    else:
        eyes_top = min(y for (x, y), c in g.items() if c == "w")
        g = {k: ("#" if c == "w" and k[1] == eyes_top else c) for k, c in g.items()}
        g = {(x, y + (1 if y <= 18 else 0)): c for (x, y), c in sorted(g.items(), key=lambda kv: kv[0][1])}
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, 27, 12.0)


def silhouette(s: sp.Sprite) -> sp.Sprite:
    """关屏后的剪影：通体深色，朝月亮（左边）的边缘一圈月光。"""
    filled = {(x, y) for x, y, _ in s.cells}
    return sp.Sprite(tuple((x, y, MOON if (x - 1, y) not in filled else "#0b0f1f") for x, y, _ in s.cells),
                     s.ground, s.anchor)


def desk_hero(t: float) -> tuple[sp.Sprite, float]:
    spr = stand("slump") if t >= LEAN0 - 1e-6 else stand("type")  # 「最后」停手泄气
    x = D_HERO - progress(t, LEAN0, LEAN1, "out")  # 同时往后退 1 像素
    return (silhouette(spr) if t >= DONE - 1e-6 else spr), x


def desk_frame(t: float) -> Image.Image:
    img = desk_room().copy()
    draw_moon(img, t)
    spr, x = desk_hero(t)
    draw_hero(img, spr, round(x), D_FLOOR, 2, shadow=None)
    dusk = 1 - progress(t, 28.97, 29.53, "out")  # 「那天晚上」室内压暗到夜色
    if dusk > 0:
        img = Image.blend(img, Image.new("RGB", img.size, "#5b6ba0"), 0.35 * dusk)
    if t < OFF0 - 1e-6:
        draw_screen_content(img, t)
    else:
        draw_crt(img, t)
    if t >= DONE - 1e-6:  # 屏幕光消失，只剩月光；随后连月光一起暗到纯黑
        img = Image.blend(img, Image.new("RGB", img.size, "#000000"), 0.45 + 0.55 * progress(t, BLACK0, BLACK1))
        ImageDraw.Draw(img).rectangle(DOT, fill=WHITE)
    return shoot(img, CAM9, t)


# ================================================================ 镜头 9 试样（28.89–33.26）：越比越多、越堆越乱
# 33.26 起仍由 desk_frame 画（镜头 10 不变）；这里在 33.23 收回到同一状态。
T10 = 33.26
import random as _random  # noqa: E402

import numpy as np  # noqa: E402

C1 = 1.70158


def ease_back_out(x: float) -> float:
    x = clamp01(x) - 1
    return 1 + (C1 + 1) * x ** 3 + C1 * x ** 2


def ease_back_inout(x: float) -> float:
    """先往反方向收一下，冲过头再弹回。"""
    x, c = clamp01(x), C1 * 1.525
    if x < 0.5:
        return (2 * x) ** 2 * ((c + 1) * 2 * x - c) / 2
    return ((2 * x - 2) ** 2 * ((c + 1) * (2 * x - 2) + c) + 2) / 2


EASE9 = {"bb": ease_back_inout, "bo": ease_back_out, "inout": ease_in_out, "out": ease_out, "hold": lambda x: 0.0}


def track(keys: tuple, t: float) -> float:
    """keys = ((t, v[, ease]), ...)，ease 是到这一键的缓动。"""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            k = EASE9[b[2] if len(b) > 2 else "inout"]((t - a[0]) / (b[0] - a[0]))
            return lerp(a[1], b[1], k)
    return keys[-1][1]


# 对比卡互换：越换越快，偶数次，最后回到原顺序
SWAP9 = tuple(snap(x) for x in (31.926, 32.046, 32.206, 32.326, 32.406, 32.526))
SWAP_DUR = (0.14, 0.12, 0.10, 0.08, 0.07, 0.07)
PEAK = SWAP9[-1]
HOLD0, HOLD1 = PEAK + 0.10, 33.08  # 最高点之后停一拍
SIGH0, DROP0, DROP1 = 32.98, 33.08, 33.22  # 叹气、整堆塌下去

# 人物：凑近（+ 朝屏幕）、头往前探、低头
LEAN9 = ((T_CUT9, 0), (30.30, 0), (30.52, 2, "bb"), (31.29, 3), (31.50, 3), (31.74, 6, "bb"),
         (32.17, 6), (32.30, 1, "bb"), (32.40, 5, "bb"), (32.60, 8, "bb"), (HOLD1, 8, "hold"),
         (DROP1, 0, "bo"))
HEAD_FWD9 = ((31.50, 0), (31.74, 2, "bb"), (32.17, 2), (32.30, 0), (32.60, 2, "bb"), (HOLD1, 2, "hold"),
             (DROP1, 0, "bo"))
DROOP9 = ((31.29, 0), (32.30, 1), (32.60, 2), (HOLD1, 2, "hold"), (SIGH0 + 0.04, 2), (DROP1, 0, "bo"))
SCRATCH0, SCRATCH1 = SWAP9[2], SWAP9[4]  # 「又」挠头

# 工具越堆越多：从屏幕顶砸下来，堆满后溢出边框
PILE_N, PILE_T0 = 60, snap(T_BI) + 0.08
X0S, Y0S, X1S, Y1S = SCREEN_BOX


@lru_cache(maxsize=1)
def pile() -> tuple[tuple[float, int, float, float], ...]:
    """(落地时刻, 图标, x, 落地 y)。间隔越来越短；列满了就往边框外溢。"""
    rng = _random.Random(9)
    cols = 10
    cw = (X1S - X0S) / cols
    height = [0] * cols
    out = []
    for k in range(PILE_N):
        tl = PILE_T0 + (PEAK - PILE_T0) * (k / (PILE_N - 1)) ** 0.5
        c = min(range(cols), key=lambda i: (height[i], rng.random()))
        x = X0S + cw * (c + 0.5) + rng.uniform(-4, 4)
        y = Y1S - 12 - height[c] * 20 + rng.uniform(-2, 2)
        height[c] += 1
        if height[c] > 5:  # 屏幕里放不下了：漏到下边框外的桌面上（左边是小人，不往那边甩；1.85 倍时顶边和右边在画外）
            x, y = rng.uniform(235, 400), Y1S + rng.uniform(8, 22)
        out.append((snap(tl), rng.randrange(6), x, y))
    return tuple(out)


def pile_count(t: float) -> int:
    return sum(1 for tl, *_ in pile() if t >= tl - 1e-6)


def draw_pile(img: Image.Image, t: float) -> None:
    clip = Image.new("RGBA", img.size, (0, 0, 0, 0))  # 屏幕内的部分，塌的时候从屏幕底漏下去
    for tl, i, x, y in pile():
        age = t - tl
        if age < -0.10:
            continue
        if age < 0:  # 下落 3 帧
            yy = lerp(Y0S - 20, y, ease_in(1 + age / 0.10))
        else:
            yy = y + (-3 * math.sin(math.pi * clamp01(age / 0.08)) if age < 0.08 else 0)  # 落地回弹
        if t >= DROP0:
            s = t - DROP0
            yy += 9000 * s * s
        inside = X0S <= x <= X1S and Y0S <= y <= Y1S
        paste_icon(clip if inside else img, icon(i), x, yy)
    box = Image.new("L", img.size, 0)
    ImageDraw.Draw(box).rectangle(SCREEN_BOX, fill=255)
    clip.putalpha(Image.fromarray(np.minimum(np.asarray(clip.getchannel("A")), np.asarray(box))))
    img.paste(clip, (0, 0), clip)


def cards9(t: float) -> tuple[tuple[float, float], tuple[float, float], float]:
    (lx, ly), (rx, ry) = SLOTS
    a, b, sx = (lx, ly), (rx, ry), 1.0
    for k, (f, dur) in enumerate(zip(SWAP9, SWAP_DUR)):
        if t < f - dur - 1e-6:
            break
        p = progress(t, f - dur, f)  # 互换在字起点落定
        sx = abs(math.cos(math.pi * p)) if p < 1 else 1.0
        e = ease_back_inout(p)
        ab = ((lx, ly), (rx, ry)) if k % 2 == 0 else ((rx, ry), (lx, ly))
        a = (lerp(ab[0][0], ab[1][0], e), ly - 6 * math.sin(math.pi * p))
        b = (lerp(ab[1][0], ab[0][0], e), ry + 6 * math.sin(math.pi * p))
    return a, b, sx


def draw_screen9(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle(SCREEN_BOX, fill=SCREEN)
    if t >= BI0 - 1e-6:
        for cx, cy in SLOTS:
            d.rectangle([cx - 21, cy - 19, cx + 21, cy + 19], outline=GREY_MID)
    for i, (gx, gy) in enumerate(GRID):
        age = t - POP_T[i]
        if age < -1e-6 or (i in PICK and t >= BI0 - 1e-6):
            continue
        if t >= BI0 - 1e-6:
            paste_icon(img, faded(icon(i)), gx, gy)
            continue
        s = 1 + 0.4 * (1 - ease_back_out(age / 0.12))  # 弹出：冲大再回到 1
        part = icon(i) if s <= 1.01 else icon(i).resize((round(28 * s),) * 2, Image.NEAREST)
        paste_icon(img, part, gx, gy)
    draw_pile(img, t)
    if t < BI0 - 1e-6:
        return
    k = progress(t, BI0, BI1, "inout")
    cards = cards9(t)
    for j, i in enumerate(PICK):
        gx, gy = GRID[i]
        cx, cy = cards[j]
        x, y = lerp(gx, cx, k), lerp(gy, cy, k)
        if k >= 1:
            w = max(1, round(38 * cards[2]))
            d.rectangle([round(x - w / 2), round(y - 17), round(x + w / 2), round(y + 17)], fill=WHITE, outline=INK)
        paste_icon(img, icon(i), x, y, cards[2] if k >= 1 else 1.0)


def hero9(t: float) -> tuple[sp.Sprite, float, float]:
    left = False
    for k, f in enumerate(SWAP9):  # 跟着每次互换转头，左右交替，最后一次回到右
        if f - 1e-6 <= t < HOLD1 + 1e-6:
            left = k % 2 == 0
    if t >= HOLD0:
        left = False
    if left:
        s = sp.view("view-left")
    else:  # 打字：两拍每 0.1 秒交替，到最高点停手
        s = stand("type", int((t - T_CUT9) / 0.1) % 2 if t < PEAK - 1e-6 else 0)
    fwd, droop = round(track(HEAD_FWD9, t)), round(track(DROOP9, t))
    if fwd or droop:
        s = sp.Sprite(tuple((x + fwd, y + droop, c) if y <= 16 else (x, y, c) for x, y, c in s.cells),
                      s.ground, s.anchor)
    bob = -1 if any(0 <= t - p < 2 * ONE for p in POP_T) else 0  # 每弹一个图标，人跟着一颠
    return s, D_HERO + 0.25 * track(LEAN9, t), D_FLOOR + bob  # 站着只凑近 2 像素，前探靠头


def draw_hero_extras(img: Image.Image, t: float, x: float) -> None:
    d = ImageDraw.Draw(img)
    if SCRATCH0 <= t < SCRATCH1:  # 挠头
        osc = 2 if int((t - SCRATCH0) * 15) % 2 else 0
        hx, hy = round(x) - 10 + osc, 186
        d.line([round(x) - 6, 208, hx, hy + 3], fill=INK, width=4)
        d.line([round(x) - 6, 208, hx, hy + 3], fill="#39393f", width=2)
        d.rectangle([hx - 2, hy - 1, hx + 2, hy + 3], fill=GOLD, outline=INK)
    if 32.30 <= t < DROP0:  # 冒汗，越到后面越多
        for j, t0 in enumerate((32.30, 32.48)):
            if t < t0:
                continue
            fall = 0 if t >= HOLD0 else round(8 * clamp01((t - t0) / 0.3))
            sx, sy = round(x) + 14 + 6 * j, 184 + fall + 4 * j
            d.rectangle([sx, sy, sx + 2, sy + 4], fill="#9cd4f5", outline=INK)
    if SIGH0 <= t < DROP1:  # 叹气
        k = progress(t, SIGH0, DROP1, "out")
        for j in range(3):
            cx, cy, r = round(x) + 18 + 6 * j + 10 * k, 204 - 2 * j, 2 + j - round(k)
            if r > 0:
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#c4c9dc")


SHAKE9 = tuple((f, o) for f, o in zip(SWAP9, (((1, 0), (-1, 0)),) * 3 + (((2, -1), (-2, 1)),) * 2
                                      + (((4, -2), (-4, 2), (3, -1), (-2, 1), (1, 0)),)))
CAM9B = camera(
    Key(T_CUT9, 260, 155, 1.00),
    Key(30.30, 262, 152, 1.04),
    Key(31.60, 215, 165, 1.45),  # 推近小人和屏幕左半
    Key(PEAK, 228, 160, 1.85, "in"),  # 越比越近，小人和对比卡都在画里
    Key(HOLD1, 229, 160, 1.88),  # 停一拍
    Key(DROP1, 306, 120, 1.15, "out"),  # 塌下去的同时退回镜头 10 的构图
    Key(T10, 306, 120, 1.15),
    shake=SHAKE9,
)


def desk9_frame(t: float) -> Image.Image:
    img = desk_room().copy()
    draw_moon(img, t)
    spr, x, y = hero9(t)
    draw_hero(img, spr, round(x), y, 2, shadow=None)
    draw_hero_extras(img, t, x)
    dusk = 1 - progress(t, 28.97, 29.53, "out")
    if dusk > 0:
        img = Image.blend(img, Image.new("RGB", img.size, "#5b6ba0"), 0.35 * dusk)
    draw_screen9(img, t)
    return shoot(img, CAM9B, t)


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    if t < T_CUT9 - 1e-6:
        return crossroads_frame(t)
    return desk9_frame(t) if t < T10 - 1e-6 else desk_frame(t)


CUES: list[Cue] = [
    *(Cue(s - ONE, "sfx_stamp", g) for s, g in zip(STAMP_T, (-20, -18, -16))),  # 「每」「条」「路」逐渐加重
    Cue(CUO - ONE, "sfx_thud_soft", -14),  # 「错」闪亮 + 垂头，镜头 8 重拍
    *(Cue(p - ONE, "sfx_blip", -22, dur=0.05, pitch=f)
      for p, f in zip(POP_T, (1.0, 1.12, 0.94, 1.25, 1.06, 1.19))),  # 图标弹出
    *(Cue(tl - ONE, "sfx_blip", -26, dur=0.03, pitch=0.7 + 0.9 * k / PILE_N)
      for k, (tl, *_) in enumerate(pile())),  # 工具越落越密，音高往上爬
    *(Cue(f - ONE, "sfx_flip", -16 + k) for k, f in enumerate(SWAP9[:-1])),  # 对比卡越换越快、越换越响
    Cue(PEAK - ONE, "sfx_flip", -9),  # 「遍」最高点
    Cue(PEAK - ONE, "sfx_thud_soft", -12),
    Cue(SIGH0, "sfx_puff", -18),  # 叹气（停一拍之后）
    Cue(DROP0 - ONE, "sfx_tumble", -16),  # 整堆塌下去
    Cue(DONE - ONE, "sfx_crt_off", -12),  # 「做」压成白点，镜头 10 重拍
]
