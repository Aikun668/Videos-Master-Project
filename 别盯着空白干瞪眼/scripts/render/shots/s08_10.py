"""镜头 8–10（25.99–35.44）：三条岔路都打了叉 → 深夜在一堆 App 之间来回比 → 关掉屏幕，只剩一个白点。

镜头 8（25.99–28.89）：岔路口，世界图 520×290。
  「每」「条」「路」：镜头 2.4 倍近景，依次停到三块路牌；牌面先是干净的，当场两笔画上红叉（第一笔画完 = 字起点），
  画完路牌晃、扬灰、小震，镜头再甩下一块。牌面图标 = 镜头 5–7 的三条路：B站页面 / 服务器 / 蓝灰线团。
  「都像是」：一口气拉回远景，hero 背影站在三条路中间，头依次转向三条路，一次比一次低。
  「错」：红叉闪金 + 重拍震屏，hero 垂头塌肩，头顶冒出问号思考气泡。
镜头 9（28.89–33.26）：硬切到夜晚桌面，世界图 560×300。hero 侧面站在站立桌前，显示器在右。
  屏幕 = 桌面 + 任务栏。「各种工具」6 个 App 图标依次弹出（VS Code / 剪映 / 豆包 / Chrome / WPS / Claude Code）；
  「比」光标在 VS Code 和 Claude Code 之间来回犹豫，冒问号；「一遍又一遍」窗口一个接一个弹出，越开越快，
  溢出屏幕边框；第二个「遍」到最高点：镜头拉开全景，中间转圈卡住，hero 头顶一团乱线；停一拍叹气，窗口全部缩回任务栏。
镜头 10（33.26–35.44）：桌面停住，显像管关机压成白点，屋里只剩月光，随后全部暗到纯黑；镜头推到 1.40 对准白点。

字幕避让：镜头 9 推近时 hero 头底（世界 y≈214）在逻辑屏幕 y ≤ 232，不压字幕。
出口状态（35.44，交给 s11_12）：全黑 #000000，只有一个 2×2 白点；
  世界坐标白点 (305–306, 119–120)，镜头 (306, 120, 1.40)。和 s11_12 的白点 (239–240, 106–107)、
  镜头 (240, 107, 1.40) 只差整数平移 (66, 13)，两边都不贴世界边，所以出画面逐像素一致。

人物素材：stand("type") = view-right 换成打字手臂、stand("slump") = 头沉眼皮压（已验收，tmp_check/s09_redo/stand_side.py，
  TODO 交主窗口收进 sprites）。App 图标来自 tmp_check/s09_redo/icons_draft.py，Cursor 换成 Claude Code。
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from functools import lru_cache
from typing import Callable

from PIL import Image, ImageDraw

import sprites as sp
from shots import s05_07 as s57  # 只读借用：路牌图标用镜头 5–7 的小电视和配色（记在接头状态.md）
from audio import Cue
from core import (COLD_FLOOR, COLD_LINE, COLD_WALL, FADED_LIGHT, FPS, GOLD, GREY_MID, INK, RED, SHAKE_HIT, WHITE,
                  Key, camera, clamp01, draw_hero, ease_in_out, ease_out, frame_index, lerp, progress, shoot)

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

STAMP_T = tuple(snap(x) for x in (T_MEI, T_TIAO, T_LU))  # 红叉第一笔画完的帧 = 字起点
STROKE = 2 * ONE  # 每一笔 2 帧画完
X_ARRIVE = tuple(x - STROKE for x in STAMP_T)  # 镜头停到这块牌子、牌面还干净的帧
X_DONE = tuple(x + STROKE for x in STAMP_T)  # 第二笔画完
LOOK_T = tuple(snap(x) for x in (T_DOU, T_XIANG, T_SHI))
CUO = snap(T_CUO)
Q0 = CUO + 4 * ONE  # 问号气泡开始冒
POP_T = tuple(snap(T_GE + 0.15 * i) for i in range(7))  # 7 个 App 图标依次弹出，到 31.27
LEAN0, LEAN1 = 33.34, 33.74  # 「最后」往后靠
OFF0 = snap(T_MEI2)  # 34.100 起上下压
OFF_LINE = OFF0 + 2 / FPS  # 压成横线
DONE = snap(T_ZUO)  # 34.267 压成白点；室内光同帧硬切成月光
BLACK0, BLACK1 = 34.40, 35.30  # 月光也暗下去，35.30 起纯黑

QMARK = (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#..")


# ---------------------------------------------------------------- 通用小件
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


EASE9: dict[str, Callable[[float], float]] = {
    "bb": ease_back_inout, "bo": ease_back_out, "inout": ease_in_out, "out": ease_out, "hold": lambda x: 0.0,
}


def track(keys: tuple, t: float) -> float:
    """keys = ((t, v[, ease]), ...)，ease 是到这一键的缓动。"""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            k = EASE9[b[2] if len(b) > 2 else "inout"]((t - a[0]) / (b[0] - a[0]))
            return lerp(a[1], b[1], k)
    return keys[-1][1]


def draw_glyph(d: ImageDraw.ImageDraw, rows: tuple[str, ...], x: int, y: int, px: int, color: str) -> None:
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                d.rectangle([x + i * px, y + j * px, x + i * px + px - 1, y + j * px + px - 1], fill=color)


Inner = Callable[[ImageDraw.ImageDraw, int, int, float], None]


def draw_thought(img: Image.Image, t: float, t0: float, cx: float, cy: float, size: tuple[int, int],
                 dots: tuple[tuple[int, int, int], ...], inner: Inner) -> None:
    """思考气泡：小圆点逐帧冒出，然后气泡从 0.2 倍弹到 1（冲过头再回）。"""
    age = t - t0
    if age < -1e-6:
        return
    d = ImageDraw.Draw(img)
    for j, (x, y, r) in enumerate(dots):
        if age >= j * ONE - 1e-6:
            d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE, outline=INK)
    a2 = age - len(dots) * ONE
    if a2 < -1e-6:
        return
    w, h = size
    part = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(part)
    pd.rounded_rectangle([0, 0, w - 1, h - 1], 6, fill=WHITE, outline=INK)
    inner(pd, w, h, t)
    s = max(0.2, ease_back_out(a2 / 0.15))
    if abs(s - 1) > 0.02:
        part = part.resize((max(1, round(w * s)), max(1, round(h * s))), Image.NEAREST)
    img.paste(part, (round(cx - part.width / 2), round(cy - part.height / 2)), part)


def inner_qmark(pd: ImageDraw.ImageDraw, w: int, h: int, t: float) -> None:
    bob = 1 if int(t * 4) % 2 else 0
    draw_glyph(pd, QMARK, (w - 10) // 2, (h - 14) // 2 + bob, 2, INK)


def inner_tangle(pd: ImageDraw.ImageDraw, w: int, h: int, t: float) -> None:
    """一团乱线，每 2 帧换一次。"""
    rng = random.Random(int(t * 15))
    pts = [(rng.randint(5, w - 6), rng.randint(4, h - 5)) for _ in range(9)]
    pd.line(pts, fill=INK, width=1)


def sunk(s: sp.Sprite, n: int) -> sp.Sprite:
    """头往下沉 n 像素（第 16 行及以上）。"""
    if not n:
        return s
    return sp.Sprite(tuple((x, y + n, c) if y <= 16 else (x, y, c) for x, y, c in s.cells), s.ground, s.anchor)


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
SIGN_HW, SIGN_HH = 20, 14
WOBBLE = (2, -2, 1, -1, 1, 0)  # 红叉砸中后路牌左右晃
STAMP_SHAKE = ((2, -1), (-2, 1), (1, 0))

CAM8 = camera(
    Key(SPAN[0], 120, 104, 2.4),  # 近景：第一块路牌，牌面干净
    Key(X_DONE[0], 120, 104, 2.4),  # 叉画完才走
    Key(X_ARRIVE[1], 260, 98, 2.4, "out"),  # 甩到第二块
    Key(X_DONE[1], 260, 98, 2.4),
    Key(X_ARRIVE[2], 400, 104, 2.4, "out"),  # 甩到第三块
    Key(X_DONE[2] + 2 * ONE, 400, 104, 2.3),
    Key(LOOK_T[0], 260, 150, 1.0, "out"),  # 「都」一口气拉回远景
    Key(T_CUT9, 260, 147, 0.96),  # 缓退，人显得更小
    shake=tuple((s, STAMP_SHAKE) for s in X_DONE) + ((CUO, SHAKE_HIT),),
)


def draw_sign_icon(d: ImageDraw.ImageDraw, cx: int, cy: int, kind: str) -> None:
    """牌面图标 = 镜头 5–7 三条路的样子：B站页面 / 服务器 / 线团。"""
    if kind == "page":  # 镜头 5 的 B站首页：小电视 + 搜索框 + 两排视频封面
        x0, y0 = cx - 14, cy - 10
        d.rectangle([x0, y0, x0 + 28, y0 + 20], fill=WHITE, outline=s57.B_LINE)
        s57.draw_tv(d, x0 + 2, y0 + 1, s57.B_PINK)
        d.rectangle([x0 + 14, y0 + 4, x0 + 26, y0 + 6], fill=s57.B_GREY)
        for r in range(2):
            for c in range(3):
                bg, fg = s57.COVERS[3 * r + c]
                bx, by = x0 + 2 + 9 * c, y0 + 11 + 5 * r
                d.rectangle([bx, by, bx + 7, by + 3], fill=bg)
                d.rectangle([bx + 1, by + 1, bx + 2, by + 2], fill=fg)
    elif kind == "server":  # 镜头 6 的服务器：深色机箱 + 一列绿灯
        x0, y0 = cx - 7, cy - 11
        d.rectangle([x0, y0, x0 + 14, y0 + 22], fill="#2f3240", outline=INK)
        d.rectangle([x0 + 1, y0 + 1, x0 + 13, y0 + 2], fill="#4a4f62")
        for j in range(3):
            d.line([x0 + 2, y0 + 5 + 3 * j, x0 + 8, y0 + 5 + 3 * j], fill="#5b6072")
            d.rectangle([x0 + 10, y0 + 5 + 4 * j, x0 + 11, y0 + 6 + 4 * j], fill=s57.GREEN)
    else:  # 镜头 7 的线团：蓝灰两色线缠在一起
        for i in range(5):
            rx, ry = 12 - (i % 3), 4 + (i % 2)
            yy = cy - 6 + 3 * i
            a0 = 170 + 25 * i
            d.arc([cx - rx, yy - ry, cx + rx, yy + ry], a0, a0 + 300,
                  fill=s57.LINE_BLUE if i % 2 else s57.LINE_GREY)
        # 两道斜穿的线 + 一根甩出来的线头：不再像一圈圈的弹簧，而是乱缠的线团
        d.line([cx - 10, cy - 8, cx + 9, cy + 7], fill=s57.LINE_BLUE)
        d.line([cx + 10, cy - 7, cx - 9, cy + 8], fill=s57.LINE_GREY)
        d.line([cx + 11, cy + 3, cx + 16, cy + 7], fill=s57.LINE_BLUE)


@lru_cache(maxsize=1)
def crossroads_world() -> Image.Image:
    """地面、三条路和路牌立杆；牌面每帧单独画（要晃）。"""
    img = Image.new("RGB", (X_W, X_H), X_SKY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, X_HORIZON, X_W, X_H], fill=X_GROUND)
    d.line([0, X_HORIZON, X_W, X_HORIZON], fill=COLD_LINE)
    for poly in ROADS:
        d.polygon(poly, fill=X_ROAD, outline=COLD_LINE)
    for (cx, cy, _), poly in zip(SIGNS, ROADS):
        d.rectangle([cx - 1, cy + SIGN_HH, cx + 1, poly[2][1]], fill=INK)  # 立杆插在路尽头
    return img


def draw_stroke(d: ImageDraw.ImageDraw, a: tuple[float, float], b: tuple[float, float], p: float,
                color: str) -> None:
    if p <= 0:
        return
    x, y = lerp(a[0], b[0], p), lerp(a[1], b[1], p)
    d.line([round(a[0]), round(a[1]), round(x), round(y)], fill=color, width=3)


def draw_x(d: ImageDraw.ImageDraw, cx: int, cy: int, p1: float, p2: float, color: str) -> None:
    """两笔画叉：先左上→右下，再右上→左下。p1 / p2 = 这一笔画了多少（0–1）。"""
    hw, hh = 15, 10
    draw_stroke(d, (cx - hw, cy - hh), (cx + hw, cy + hh), p1, color)
    draw_stroke(d, (cx + hw, cy - hh), (cx - hw, cy + hh), p2, color)


def draw_signs(img: Image.Image, t: float) -> None:
    """三块路牌：镜头停稳时牌面干净，当场两笔画上红叉；画完牌子晃、四角扬灰；「错」红叉闪金 2 帧。"""
    d = ImageDraw.Draw(img)
    flash = CUO - 1e-6 <= t < CUO + 2 * ONE - 1e-6
    for (cx, cy, kind), land, done in zip(SIGNS, STAMP_T, X_DONE):
        k = frame_index(t, done)
        dx = WOBBLE[k] if 0 <= k < len(WOBBLE) else 0
        dy = 1 if k == 0 else 0  # 画完那一帧往下压 1 像素
        x, y = cx + dx, cy + dy
        d.rectangle([x - SIGN_HW, y - SIGN_HH, x + SIGN_HW, y + SIGN_HH], fill=INK)
        d.rectangle([x - SIGN_HW + 2, y - SIGN_HH + 2, x + SIGN_HW - 2, y + SIGN_HH - 2], fill=WHITE)
        draw_sign_icon(d, x, y, kind)
        age = t - done
        if 0 <= age < 0.30:  # 扬灰：四个角各冒一团，往外飘、变小
            e = ease_out(age / 0.30)
            r = round(3 * (1 - age / 0.30))
            if r > 0:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        px = cx + sx * (SIGN_HW + 2 + 8 * e)
                        py = cy + sy * (SIGN_HH - 2) - 4 * e
                        d.ellipse([px - r, py - r, px + r, py + r], fill=GREY_MID)
        p1 = progress(t, land - STROKE, land, "out")
        p2 = progress(t, land, done, "out")
        draw_x(d, x, y, p1, p2, GOLD if flash else RED)


def crossroads_hero(t: float) -> sp.Sprite:
    """头依次转向左 / 中 / 右三条路，一次比一次低；「错」垂头，再塌一下。"""
    back, q = sp.view("view-back"), sp.view("view-rear-quarter")
    if t >= CUO + 0.25:
        return sunk(back, 3)
    if t >= CUO - 1e-6:
        return sunk(back, 2)
    if t >= LOOK_T[2] - 1e-6:
        return sunk(q, 1)  # 右路
    if t >= LOOK_T[1] - 1e-6:
        return sunk(back, 1)  # 中路
    if t >= LOOK_T[0] - 1e-6:
        return q.mirrored()  # 左路
    return back


def crossroads_frame(t: float) -> Image.Image:
    img = crossroads_world().copy()
    draw_signs(img, t)
    draw_hero(img, crossroads_hero(t), X_HERO, X_FEET, 2, shadow=COLD_LINE)
    draw_thought(img, t, Q0, 288, 156, (26, 22), ((272, 178, 1), (278, 170, 2)), inner_qmark)
    return shoot(img, CAM8, t)


# ================================================================ 镜头 9–10：夜晚桌面
D_W, D_H = 560, 300
NIGHT_WALL, NIGHT_FLOOR, NIGHT_LINE = "#1b2240", "#141a33", "#2b3a66"
DESK, DESK_TOP = "#2b3a66", "#3b4c80"
GLASS, MOON = "#0f1530", "#cfe3ff"
WALLPAPER, TASKBAR_BG = "#dfeaff", "#c3d2ee"
SCREEN_OFF = "#0b0e1a"
D_FLOOR = 234
SCREEN_BOX = (182, 60, 429, 179)  # 屏幕内框（含端点），中心 (306, 120)
TASKBAR = (182, 161, 429, 179)
DOT = (305, 119, 306, 120)  # 关机白点 = s11_12 的白点平移 (66, 13)
D_HERO = 140
DESK_X, DESK_Y = 156, 226  # 站立桌左沿、桌面（对齐站姿的手）

CAM9 = camera(
    Key(33.26, 306, 120, 1.15),  # 镜头 9 收在这里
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


# ---------------------------------------------------------------- App 图标（16×16，1 倍）
def _base(fill: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """圆角方块底（切掉四个角像素）。"""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1, 15, 14], fill=fill)
    d.rectangle([1, 0, 14, 15], fill=fill)
    return img, d


def _vscode() -> Image.Image:
    img, d = _base("#1f6fd1")
    d.polygon([(11, 2), (13, 3), (13, 12), (11, 13)], fill="#7cc8ff")
    d.line([(11, 3), (4, 10)], fill="#ffffff", width=2)
    d.line([(11, 12), (4, 5)], fill="#cfe9ff", width=2)
    d.rectangle([2, 6, 3, 9], fill="#ffffff")
    return img


def _jianying() -> Image.Image:
    img, d = _base("#111111")
    d.polygon([(3, 4), (12, 4), (8, 8)], fill="#ffffff")
    d.polygon([(3, 12), (12, 12), (8, 8)], fill="#ffffff")
    d.rectangle([3, 4, 4, 12], fill="#ffffff")
    d.point((8, 8), fill="#111111")
    return img


def _doubao() -> Image.Image:
    img, d = _base("#4c8dff")
    d.ellipse([3, 4, 12, 13], fill="#ffffff")
    d.rectangle([4, 3, 5, 4], fill="#ffffff")
    d.rectangle([10, 3, 11, 4], fill="#ffffff")
    d.rectangle([5, 7, 6, 9], fill=INK)
    d.rectangle([9, 7, 10, 9], fill=INK)
    d.point((4, 10), fill="#ffb3c1")
    d.point((11, 10), fill="#ffb3c1")
    return img


def _chrome() -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    cols = {"b": (66, 133, 244), "w": (255, 255, 255), "r": (234, 67, 53), "y": (251, 188, 5), "g": (52, 168, 83)}
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = math.hypot(dx, dy)
            if r > 7.6:
                continue
            a = math.degrees(math.atan2(dy, dx)) % 360
            if r <= 2.6:
                c = "b"
            elif r <= 3.8:
                c = "w"
            elif 210 <= a < 330:
                c = "r"
            elif a >= 330 or a < 90:
                c = "y"
            else:
                c = "g"
            px[x, y] = cols[c] + (255,)
    return img


def _wps() -> Image.Image:
    img, d = _base("#e8382f")
    rows = ("11000000011", "11000000011", "11000100011", "01100100110",
            "01101110110", "00111011100", "00110001100", "00110001100")
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "1":
                d.point((2 + i, 4 + j), fill="#ffffff")
    return img


def _claude_code() -> Image.Image:
    """陶土橙底 + 白色八角星芒。"""
    img, d = _base("#d97757")
    d.rectangle([7, 2, 8, 13], fill="#ffffff")  # 竖
    d.rectangle([2, 7, 13, 8], fill="#ffffff")  # 横
    for k in range(4):  # 两条斜线，各 2 像素粗
        for x, y in ((4 + k, 4 + k), (11 - k, 4 + k), (4 + k, 11 - k), (11 - k, 11 - k)):
            d.point((x, y), fill="#ffffff")
    d.rectangle([6, 6, 9, 9], fill="#ffffff")
    d.point((7, 7), fill="#f6c9b6")
    return img


ICON_DIR = Path(__file__).parent / "_icons"  # 截图里抠出来的 16px 图标（tmp_check/icons/build_icons.py 生成）


def _png(name: str) -> Callable[[], Image.Image]:
    return lambda: Image.open(ICON_DIR / f"{name}_16.png").convert("RGBA")


APPS = ("ChatGPT", "豆包", "Chrome", "WPS", "DeepSeek", "WorkBuddy", "Claude Code")
APP_ICON = (_png("chatgpt"), _png("doubao"), _chrome, _png("wps"), _png("deepseek"), _png("workbuddy"), _claude_code)
APP_COLOR = ("#10a37f", "#4c8dff", "#34a853", "#e8382f", "#4d6bfe", "#19c37d", "#d97757")
VSCODE, CLAUDE = 0, 6  # VSCODE 是历史名字，现在指第一个图标 ChatGPT
ICON_Y = 163  # 任务栏图标上沿


@lru_cache(maxsize=None)
def app_icon(k: int, size: int = 16) -> Image.Image:
    ic = APP_ICON[k]()
    return ic if size == 16 else ic.resize((size, size), Image.NEAREST)


def icon_cx(k: int) -> int:
    return 242 + 22 * k  # 7 个图标居中在屏幕中线附近，避开左边的人


def icon_box(k: int) -> tuple[float, float, float, float]:
    return icon_cx(k) - 8, ICON_Y, icon_cx(k) + 7, ICON_Y + 15


# ---------------------------------------------------------------- 镜头 9 时间线
CUR0 = 31.40  # 光标出现
HOVER = ((31.62, VSCODE, "out"), (31.78, CLAUDE, "bb"), (31.90, VSCODE, "bb"), (32.00, CLAUDE, "bb"))  # 「比」来回犹豫
ASK0 = 31.70  # 光标旁冒问号
PEAK = snap(T_BIAN2)  # 第二个「遍」：最高点
HOLD0 = PEAK + 0.10
SIGH0, DROP0, DROP1 = 32.98, 33.08, 33.22  # 叹气、窗口缩回任务栏
HOLD1 = DROP0
T10 = 33.26
SCRATCH0, SCRATCH1 = snap(32.206), snap(32.406)  # 「又」挠头

WINDOWS = (  # (App, 窗口框)。越往后越往外溢；左边界不碰人（x ≥ 186）
    (VSCODE, (192, 68, 300, 138)),
    (CLAUDE, (318, 64, 420, 132)),
    (2, (246, 82, 356, 150)),
    (3, (200, 100, 306, 158)),
    (5, (292, 102, 402, 158)),
    (1, (352, 90, 454, 150)),  # 右边出框
    (2, (236, 40, 336, 98)),  # 顶上出框
    (CLAUDE, (376, 126, 478, 192)),
    (VSCODE, (186, 118, 276, 176)),
    (1, (300, 28, 410, 86)),
    (4, (420, 58, 520, 118)),  # DeepSeek
    (5, (228, 150, 330, 206)),  # 掉到桌面上
)
N_WIN = len(WINDOWS)
WIN_T = tuple(snap(T_BIAN1 + (PEAK - T_BIAN1) * (k / (N_WIN - 1)) ** 0.6) for k in range(N_WIN))  # 越开越快
WIN_OPEN = 0.10  # 从图标弹到窗口 3 帧


def _cursor_keys() -> tuple[tuple[float, float, float, str], ...]:
    keys: list[tuple[float, float, float, str]] = [(CUR0, 330, 118, "out")]
    keys += [(t, icon_cx(k) + 1, 168, e) for t, k, e in HOVER]
    for t, (k, _) in zip(WIN_T, WINDOWS):  # 窗口开到哪个 App，光标就点到哪个图标
        if t > keys[-1][0] + 1e-6:
            keys.append((t, icon_cx(k) + 1, 168, "out"))
    return tuple(keys)


CURSOR_KEYS = _cursor_keys()


def cursor_pos(t: float) -> tuple[float, float]:
    xs = tuple((k[0], k[1], k[3]) for k in CURSOR_KEYS)
    ys = tuple((k[0], k[2], k[3]) for k in CURSOR_KEYS)
    return track(xs, t), track(ys, t)


# ---------------------------------------------------------------- 屏幕：桌面 + 任务栏 + 窗口
def draw_desktop(img: Image.Image, t: float | None) -> None:
    """t=None：6 个图标都在（镜头 10）。否则按 POP_T 弹出，光标停在哪个图标上它就抬起 2 像素。"""
    d = ImageDraw.Draw(img)
    d.rectangle(SCREEN_BOX, fill=WALLPAPER)
    d.rectangle(TASKBAR, fill=TASKBAR_BG)
    d.line([TASKBAR[0], TASKBAR[1], TASKBAR[2], TASKBAR[1]], fill="#a9bce2")
    cur = cursor_pos(t) if t is not None and CUR0 <= t < PEAK else None
    for k in range(len(APPS)):
        cx, cy = icon_cx(k), ICON_Y + 8
        if t is not None:
            age = t - POP_T[k]
            if age < -1e-6:
                continue
            s = ease_back_out(age / 0.15)  # 从 0 冲到 1.1 再落回 1
            if s < 0.98 or s > 1.02:
                size = max(2, round(16 * s))
                part = APP_ICON[k]().resize((size, size), Image.NEAREST)
                img.paste(part, (round(cx - size / 2), round(cy - size / 2)), part)
                continue
        lift = 2 if cur is not None and abs(cur[0] - (cx + 1)) < 5 else 0
        img.paste(app_icon(k), (cx - 8, ICON_Y - lift), app_icon(k))


def draw_window(img: Image.Image, k: int, box: tuple[float, float, float, float]) -> None:
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (round(v) for v in box)
    if x1 - x0 < 24 or y1 - y0 < 16:  # 太小：只画一块 App 色
        d.rectangle([x0, y0, x1, y1], fill=APP_COLOR[k], outline=INK)
        return
    d.rectangle([x0 + 2, y0 + 2, x1 + 2, y1 + 2], fill="#8ea0c8")  # 投影
    d.rectangle([x0, y0, x1, y1], fill=WHITE, outline=INK)
    d.rectangle([x0, y0, x1, y0 + 9], fill=APP_COLOR[k], outline=INK)
    ic = app_icon(k, 8)
    img.paste(ic, (x0 + 1, y0 + 1), ic)
    d.rectangle([x1 - 7, y0 + 3, x1 - 3, y0 + 6], fill="#ff6b6b")  # 关闭钮
    for j in range(5):
        ly = y0 + 14 + 6 * j
        if ly < y1 - 3:
            d.rectangle([x0 + 4, ly, x1 - 6 - 9 * (j % 3), ly + 1], fill="#c9cfdc")


def draw_windows(img: Image.Image, t: float) -> None:
    for j, ((k, box), t0) in enumerate(zip(WINDOWS, WIN_T)):
        if t < t0 - WIN_OPEN - 1e-6:
            continue
        src = icon_box(k)
        if t < DROP0:  # 从图标弹出来：冲大一点再回
            e = ease_back_out(progress(t, t0 - WIN_OPEN, t0))
        else:  # 缩回任务栏，后开的先缩
            st = DROP0 + 0.006 * (N_WIN - 1 - j)
            p = progress(t, st, DROP1 - 0.02, "in")
            if p >= 1:
                continue
            e = 1 - p
        draw_window(img, k, tuple(lerp(a, b, e) for a, b in zip(src, box)))


def draw_cursor(img: Image.Image, x: float, y: float) -> None:
    x, y = round(x), round(y)
    ImageDraw.Draw(img).polygon([(x, y), (x, y + 10), (x + 3, y + 7), (x + 7, y + 7)], fill=WHITE, outline=INK)


def draw_spinner(img: Image.Image, t: float, cx: int = 306, cy: int = 116) -> None:
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=WHITE, outline=INK)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline="#c9cfdc", width=3)
    a = (frame_index(t, PEAK) * 45) % 360
    d.arc([cx - 8, cy - 8, cx + 8, cy + 8], a, a + 110, fill="#4c8dff", width=3)


def draw_screen9(img: Image.Image, t: float) -> None:
    draw_desktop(img, t)
    draw_windows(img, t)
    if CUR0 <= t < PEAK:
        x, y = cursor_pos(t)
        draw_cursor(img, x, y)
        if ASK0 <= t < WIN_T[0]:  # 犹豫：光标旁边冒问号
            draw_glyph(ImageDraw.Draw(img), QMARK, round(x) - 3, ICON_Y - 22, 2, INK)
    if PEAK <= t < DROP0:
        draw_spinner(img, t)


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


# 人物：凑近（+ 朝屏幕）、头往前探、到顶发懵低头
LEAN9 = ((T_CUT9, 0), (30.30, 0), (30.52, 2, "bb"), (31.29, 3), (31.50, 3), (31.74, 6, "bb"),
         (32.04, 6), (32.30, 4, "bb"), (PEAK, 8, "bb"), (HOLD1, 8, "hold"), (DROP1, 0, "bo"))
HEAD_FWD9 = ((31.50, 0), (31.74, 2, "bb"), (PEAK, 2), (HOLD1, 2, "hold"), (DROP1, 0, "bo"))
DROOP9 = ((PEAK, 0), (PEAK + 0.10, 2, "bo"), (HOLD1, 2, "hold"), (DROP1, 0, "bo"))


def hero9(t: float) -> tuple[sp.Sprite, float, float]:
    if t < CUR0:  # 打字：两拍每 0.1 秒交替
        phase = int((t - T_CUT9) / 0.1) % 2
    elif WIN_T[0] - WIN_OPEN <= t < PEAK:  # 窗口狂开：手速翻倍
        phase = int(t * 15) % 2
    else:
        phase = 0
    s = stand("type", phase)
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
    if 32.20 <= t < DROP0:  # 冒汗，越到后面越多
        for j, t0 in enumerate((32.20, 32.40)):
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
    if PEAK + ONE <= t < SIGH0 + 0.04:  # 到顶：头顶一团乱线
        draw_thought(img, t, PEAK + ONE, round(x) + 8, 150, (36, 26),
                     ((round(x) + 10, 176, 1), (round(x) + 6, 169, 2)), inner_tangle)


WIN_SHAKE = ((1, 0), (-1, 0))
CAM9B = camera(
    Key(T_CUT9, 260, 155, 1.00),
    Key(30.30, 262, 152, 1.04),
    Key(CUR0, 296, 146, 1.35),  # 推近任务栏（头底 ≤ 字幕线）
    Key(WIN_T[0], 284, 150, 1.45),
    Key(PEAK, 272, 155, 1.60, "in"),  # 左边留住小人的脸  # 窗口越开越近，右边和顶上的已经出画
    Key(PEAK + 0.20, 290, 150, 1.00, "out"),  # 撑爆：一下拉开全景
    Key(HOLD1, 290, 150, 1.00),
    Key(T10, 306, 120, 1.15),  # 缩回去的同时对准镜头 10 的构图
    shake=tuple((w, WIN_SHAKE) for w in WIN_T[5:-1]) + ((PEAK, SHAKE_HIT),),
)


def desk9_frame(t: float) -> Image.Image:
    img = desk_room().copy()
    draw_moon(img, t)
    spr, x, y = hero9(t)
    draw_hero(img, spr, round(x), y, 2, shadow=None)
    dusk = 1 - progress(t, 28.97, 29.53, "out")
    if dusk > 0:
        img = Image.blend(img, Image.new("RGB", img.size, "#5b6ba0"), 0.35 * dusk)
    draw_screen9(img, t)
    draw_hero_extras(img, t, x)
    return shoot(img, CAM9B, t)


# ---------------------------------------------------------------- 镜头 10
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


def desk_hero(t: float) -> tuple[sp.Sprite, float]:
    spr = stand("slump") if t >= LEAN0 - 1e-6 else stand("type")  # 「最后」停手泄气
    x = D_HERO - progress(t, LEAN0, LEAN1, "out")  # 同时往后退 1 像素
    return (silhouette(spr) if t >= DONE - 1e-6 else spr), x


def desk_frame(t: float) -> Image.Image:
    img = desk_room().copy()
    draw_moon(img, t)
    spr, x = desk_hero(t)
    draw_hero(img, spr, round(x), D_FLOOR, 2, shadow=None)
    if t < OFF0 - 1e-6:
        draw_desktop(img, None)
    else:
        draw_crt(img, t)
    if t >= DONE - 1e-6:  # 屏幕光消失，只剩月光；随后连月光一起暗到纯黑
        img = Image.blend(img, Image.new("RGB", img.size, "#000000"), 0.45 + 0.55 * progress(t, BLACK0, BLACK1))
        ImageDraw.Draw(img).rectangle(DOT, fill=WHITE)
    return shoot(img, CAM9, t)


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    if t < T_CUT9 - 1e-6:
        return crossroads_frame(t)
    return desk9_frame(t) if t < T10 - 1e-6 else desk_frame(t)


CUES: list[Cue] = [
    *(Cue(x + ONE, "sfx_whoosh_in", -24) for x in X_DONE[:2]),  # 叉画完，镜头甩向下一块路牌
    *(Cue(x - STROKE, "sfx_pen", -20) for x in STAMP_T),  # 第一笔
    *(Cue(x, "sfx_pen", -20, pitch=1.1) for x in STAMP_T),  # 第二笔
    *(Cue(x - ONE, "sfx_stamp", g) for x, g in zip(X_DONE, (-22, -20, -18))),  # 画完一按，「每」「条」「路」逐渐加重
    *(Cue(x, "sfx_dust", -26) for x in X_DONE),
    Cue(STAMP_T[2] + 0.12, "sfx_whoosh_out", -22),  # 拉回远景
    Cue(CUO - ONE, "sfx_thud_soft", -14),  # 「错」闪金 + 垂头，镜头 8 重拍
    Cue(Q0 + 2 * ONE, "sfx_pop", -20),  # 问号气泡
    *(Cue(p - ONE, "sfx_blip", -22, dur=0.05, pitch=f)
      for p, f in zip(POP_T, (1.0, 1.12, 0.94, 1.25, 1.06, 1.19))),  # App 图标弹出
    *(Cue(h, "sfx_click", -26) for h, _, _ in HOVER),  # 光标来回犹豫
    *(Cue(w - WIN_OPEN, "sfx_window", -22 + 0.5 * k) for k, w in enumerate(WIN_T)),  # 窗口越开越快、越开越响
    Cue(PEAK - ONE, "sfx_thud_soft", -12),  # 撑爆
    Cue(PEAK + ONE, "sfx_tangle", -20),  # 乱线气泡
    Cue(SIGH0, "sfx_puff", -18),  # 叹气（停一拍之后）
    Cue(DROP0, "sfx_whoosh_out", -18),  # 窗口全部缩回任务栏
    Cue(DONE - ONE, "sfx_crt_off", -12),  # 「做」压成白点，镜头 10 重拍
]
