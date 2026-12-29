"""镜头 20–22（70.52–85.92）：人其实也是一样 → 看得够多，你才开始分清 → 多看几对情侣。

骨架版：三个镜头先只画背景和主体（墙、画框、bot、hero），镜头走位是草稿。
取景框、贴纸、图钉、情侣画循环、人物动作、音效后面逐段补，每段补完渲染一次。

世界：一面 1920×270 的长墙，从左到右
  x    0– 480  镜头 20：机器人那一段（暖墙）
  x  480– 960  镜头 21 起点：一百套房子墙 gallery.draw_house_wall(ox=480)
  x  960–1440  镜头 21：混挂长墙（占位画框，后面补成房子、示范卡、作品）
  x 1440–1920  镜头 22：情侣画段，局部坐标 = couples.GRID（合伞那幅局部 (222,118)）

入口（70.52，接 s17_19 出口）：竖线分屏 x=239–240，右半屏 bot 中心 x=360、脚底 228，
  BotPose(look=1, bright=True, knob=1)；左半屏对照 bot x=120、bright=False。
出口（85.92，接 s23_25 入口）：s23_25 在 85.92 的墙上只有合伞那一幅情侣画。
  镜头 22 结尾把镜头推到合伞那幅上，另外 5 幅在 85.92 之前移出画面。
  接头坐标以导出的接头帧实测为准。
"""

from __future__ import annotations

import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

import couples
import gallery
import paintings
import sprites as sp
from audio import Cue
from core import (BLUE, DARK_ORANGE, FADED, FADED_LIGHT, FEET_Y, FPS, FRAME_BG, GOLD, GREEN, GREY_LIGHT, INK, ORANGE,
                  OUT_H, PINK, PURPLE, RED, SCALE, SKY, TEAL, WHITE, H, Key, VFStop, camera, draw_hero,
                  draw_viewfinder_track, ease_in, ease_out, gaze_sprite, hero_top, lerp, paste, progress, shoot)
from props import BOT_H, BOT_S, BOT_W, BotPose, draw_bot

SPAN = (70.52, 85.92)
ONE = 1 / FPS


def snap(t: float) -> float:
    """取最近帧。"""
    return round(t * FPS) / FPS


T20, T21, T22 = SPAN[0], 72.44, 80.08
T_SPLIT0, T_SPLIT1 = T20 + 0.08, T20 + 0.28  # 「人」：分屏线收回，左半屏滑出
T_LOOK21, T_LOOK22 = snap(72.68), snap(80.92)
# 结尾「你想要的」：轻推到合伞那幅 →「要」钉图钉 → 另外 5 幅一幅接一幅弹起飞出 → 拉回 s23_25 入口机位
T_PUSH0, T_PUSH1 = snap(84.52), snap(84.84)  # 「你」起推，「要」推到位
T_PIN22 = (snap(84.68), snap(84.80))  # 图钉从头顶飞到合伞那幅，「要」钉上
T_FLY0, FLY_GAP, FLY_DUR = snap(84.88), 0.08, 0.40  # 钉完再飞
T_BACK1 = SPAN[1] - 3 * ONE  # 85.82 落定 = s23_25 入口机位
T_BACK0 = T_BACK1 - 0.36
Z_PUSH = 1.3
FLY_ORDER = ("fight", "laugh", "backs", "cook", "dance")  # 先飞远的上排两角，紧挨合伞的最后走
FLY_DIST = 340  # 世界像素，1.0 和 1.3 倍下都足够出画
HOP = 5  # 起飞前先弹起的高度

# ---------------------------------------------------------------- 世界布局
WORLD_W = 1920
X_HOUSE, X_MIX, X_COUPLE = 480, 960, 1440
SHADOW = "#c2a978"  # 与 s17_19 的 bot 接地影同色
BOT_X = 360
HERO20_X = 150  # 镜头 20 机位 255 时在屏幕 x=135，开场被左半屏挡住，滑出后露出
CAM20_X = 255
CAM21_X0, CAM21_X1 = X_HOUSE + 240, X_HOUSE + 640  # 「看」落在房子墙；「得够多」平移 400
LEAD20, LEAD21 = HERO20_X - CAM20_X, -40  # 甩镜头时人物钉在屏幕上，相对镜头中心从 -105 挪到 -40
HERO21_X0, HERO21_X1 = CAM21_X0 + LEAD21, CAM21_X1 + LEAD21
HERO22_IN = X_COUPLE - 20  # 镜头 22 拉回时从左边画外走进来
HERO22_X0, HERO22_X1 = X_COUPLE + 150, X_COUPLE + 240  # 「什么关系」走到合伞那幅正下方
UMB_X, UMB_Y = couples.GRID["umbrella"]
UMB_CX, UMB_CY = UMB_X + couples.COUPLE_W / 2, UMB_Y + couples.COUPLE_H / 2  # 局部坐标


CAM = camera(
    Key(T20, 240, 135, 1.0),
    Key(T_SPLIT1, 240, 135, 1.0),
    Key(T21 - 0.20, CAM20_X, 135, 1.0),  # 平移，hero 和 bot 并排居中
    Key(T21, CAM20_X, 135, 1.0),
    Key(T_LOOK21, CAM21_X0, 135, 1.0, "out"),  # 「看」：甩回房子墙
    Key(T21 + 0.48, CAM21_X0, 135, 1.0),
    Key(T21 + 0.96, CAM21_X1, 135, 1.0),  # 「得够多」：沿长墙平移 400
    Key(T_LOOK22 - 0.24, CAM21_X1, 135, 1.0),
    Key(T_LOOK22, X_COUPLE + UMB_CX, 116, 1.5, "out"),  # 「看」：一口气甩到情侣画墙并推到 1.5 倍
    Key(T22 + 2.40, X_COUPLE + UMB_CX, 116, 1.5),
    Key(T22 + 2.70, X_COUPLE + 240, 135, 1.0),  # 拉回 1.0；人物等镜头落定才入画，脚不进字幕区
    Key(T_PUSH0, X_COUPLE + 240, 135, 1.0),
    Key(T_PUSH1, X_COUPLE + UMB_CX, 156, Z_PUSH, "out"),  # 「你想要的」：轻推，y=156 让推拉全程脚底 ≤ 230
    Key(T_BACK0, X_COUPLE + UMB_CX, 156, Z_PUSH),
    Key(T_BACK1, X_COUPLE + 240, 135, 1.0),  # 拉回 = s23_25 入口机位
)


# ---------------------------------------------------------------- 背景
# 镜头 22 那段墙照抄 s23_25 世界 A 的下半面墙（模块之间不能 import，只好复制）：
# s23_25 在 85.92 的取景是世界 A 的 y 194–464，所以它的世界 y 减 194 就是这里的 y。
A_OY = 194
PIC_COLORS = (RED, BLUE, GREEN, PINK, TEAL, PURPLE, GOLD, ORANGE)
A_LOWER = (  # = s23_25._LOWER_SCREEN，种子 0..16
    (44, 18, 32, 22), (104, 18, 30, 22), (168, 16, 36, 24), (226, 18, 30, 22), (286, 18, 32, 22),
    (350, 16, 34, 24), (412, 18, 30, 22),
    (30, 58, 34, 26), (92, 60, 32, 22), (152, 56, 36, 28), (300, 58, 36, 26), (364, 60, 32, 22),
    (420, 56, 30, 26),
    (56, 104, 32, 24), (120, 102, 34, 26), (330, 104, 34, 22), (394, 100, 32, 28),
)
A_UPPER = (  # = s23_25._UPPER_WORLD（世界 A 坐标），种子 100..109；只有底边几行露出来
    (60, 180, 30, 20), (130, 182, 32, 18), (206, 182, 30, 20), (256, 180, 32, 22), (330, 182, 30, 18),
    (400, 180, 34, 22), (40, 136, 32, 24), (112, 140, 30, 20), (318, 138, 34, 22), (392, 136, 30, 24),
)
OTHER_COUPLES = tuple(k for k in couples.GRID if k != "umbrella")


def a_painting(w: int, h: int, seed: int) -> Image.Image:
    """= s23_25._painting：同一个种子画出同一幅（两个模块都用 paintings.wall_pic）。"""
    return paintings.wall_pic(w, h, seed)


BG_SWIPE = 300  # 情侣画段的背景小画「划走」的距离（世界像素）


def _hits_grid(x: int, y: int, w: int, h: int) -> bool:
    xs = [gx for gx, _ in couples.GRID.values()]
    ys = [gy for _, gy in couples.GRID.values()]
    return x < max(xs) + couples.COUPLE_W and x + w > min(xs) and y < max(ys) + couples.COUPLE_H and y + h > min(ys)


# 和放大后的情侣画重叠的背景小画：镜头 22 一开始就不在墙上，划回来时才出现
BG_HIDDEN = frozenset(i for i, r in enumerate(A_LOWER) if _hits_grid(*r))


def bg_offset(x: float, y: float, t: float, hidden: bool = False) -> tuple[float, float]:
    """2026-12-16：镜头 22「看」落定后，背景小画往四周划走，让六幅情侣画独占画面；
    「你想要的」另外五幅飞走时再划回来，85.82 之前回到原位（= s23_25 入口）。"""
    out = 1.0 if hidden and t >= T22 else ease_in(progress(t, T_LOOK22, T_LOOK22 + 0.30))
    k = out * (1 - ease_out(progress(t, T_FLY0 + 0.20, T_BACK1 - 0.06)))
    if k <= 0:
        return 0.0, 0.0
    dx, dy = x - UMB_CX, y - UMB_CY
    n = math.hypot(dx, dy) or 1.0
    return dx / n * BG_SWIPE * k, dy / n * BG_SWIPE * k


def draw_couple_wall(img: Image.Image, ox: int) -> None:
    """静态部分：往上延伸那面墙露出的底边 + 合伞那幅。下半面墙的小画会划走，每帧画，见 draw_couple_bg。"""
    for i, (x, y, w, h) in enumerate(A_UPPER):
        paste(img, a_painting(w, h, 100 + i), ox + x, y - A_OY)
    paste(img, couples.couple_pic("umbrella", couples.REST["umbrella"]), ox + UMB_X, UMB_Y)


def draw_couple_bg(img: Image.Image, t: float) -> None:
    for i, (x, y, w, h) in enumerate(A_LOWER):
        dx, dy = bg_offset(x + w / 2, y + h / 2, t, i in BG_HIDDEN)
        paste(img, a_painting(w, h, i), X_COUPLE + x + dx, y + dy)


# ---------------------------------------------------------------- 镜头 21：混挂墙（房子、示范卡、作品混在一起）
MIX_X0, MIX_DX, MIX_YS = X_MIX + 20, 52, (16, 64, 112)  # 9 列 × 3 行
SLOT_W, SLOT_H = 44, 34
GOOD, MEH, SPECIAL = (1, 0), (6, 2), (4, 1)  # 金星 / 灰章 / 红图钉 的落点（列, 行）
# 2026-12-16 用户要求：墙上换成世界名画和有内容的小画，不要色块。三个标记对应三张参考：
# 金星（真好）= 火箭被发射塔夹住；灰章（凑合）= 原来那张潦草示范卡；红图钉（你真正要的）= 打篮球的男生。
# 房子和示范卡留几格，这面墙本来就是房子、示范卡、作品混着挂。
MIX_GRID = (
    ("wave", "rocket", "starry", "house", "cat", "sunflowers", "scream", "house", "sailboat"),
    ("lighthouse", "pearl", "mona", "city", "basketball", "card", "adam", "card", "balloons"),
    ("house", "sakura", "scribble", "lilies", "card", "house", "scribble", "house", "starry"),
)
MIX_STYLE = {"rocket": "gold", "starry": "gold", "sunflowers": "gold", "adam": "gold", "lilies": "gold",
             "mona": "dark", "pearl": "dark", "basketball": "wood"}


def slot_xy(c: int, r: int) -> tuple[int, int]:
    return MIX_X0 + MIX_DX * c, MIX_YS[r]


def mix_kind(c: int, r: int) -> str:
    return MIX_GRID[r][c]


def slot_style(name: str) -> str:
    """画框分档：好作品金色雕花框，其余木框/深色框。"""
    return MIX_STYLE.get(name, "wood")


def draw_card(d: ImageDraw.ImageDraw, x: int, y: int, scribble: bool) -> None:
    """示范卡：金框好卡 / 灰框潦草卡，和 s17_19 的卡同一种画法。"""
    d.rectangle([x, y, x + SLOT_W - 1, y + SLOT_H - 1], fill=INK)
    d.rectangle([x + 1, y + 1, x + SLOT_W - 2, y + SLOT_H - 2], fill=FADED_LIGHT if scribble else GOLD)
    d.rectangle([x + 3, y + 3, x + SLOT_W - 4, y + SLOT_H - 4], fill=FRAME_BG)
    draw_star(d, x + SLOT_W / 2, y + SLOT_H / 2, 10, FADED if scribble else DARK_ORANGE, scribble)


@lru_cache(maxsize=1)
def scribble_tile() -> Image.Image:
    """凑合的那张：细灰框，还挂歪了一点。"""
    img = Image.new("RGBA", (SLOT_W, SLOT_H), (0, 0, 0, 0))
    draw_card(ImageDraw.Draw(img), 0, 0, True)
    return img.rotate(-5, resample=Image.NEAREST, expand=True)


def draw_mix_wall(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    for r in range(len(MIX_YS)):
        for c in range(9):
            x, y = slot_xy(c, r)
            kind = mix_kind(c, r)
            if kind == "house":
                house = gallery.HOUSES[(c, r + 3)]
                paste(img, house, x + (SLOT_W - house.width) // 2, y + (SLOT_H - house.height) // 2)
            elif kind == "card":
                draw_card(d, x, y, False)
            elif kind == "scribble":
                tile = scribble_tile()
                paste(img, tile, x - (tile.width - SLOT_W) // 2, y - (tile.height - SLOT_H) // 2)
            else:
                paste(img, paintings.framed(kind, SLOT_W, SLOT_H, slot_style(kind)), x, y)


def live_phase(name: str, t: float, hero_x: float, cx: float) -> int | None:
    """名画会动：蒙娜丽莎眼珠跟着人物走，星星闪，呐喊张嘴，浪爪翻，灯塔转光，城市窗灯换；
    火箭火苗一直抖，金星贴上那 0.45 秒尾焰猛地变亮；红图钉钉上以后篮球开始拍。None = 静态。"""
    if name == "mona":
        return 1 if hero_x < cx - 12 else (2 if hero_x > cx + 12 else 0)
    if name in ("starry", "wave"):
        return int(t / 0.35) % 2
    if name in ("scream", "lighthouse"):
        return int(t / 0.5) % 2
    if name == "city":
        return int(t / 0.5) % 4
    if name == "rocket":
        t1 = FLY21["star"][1]
        return 1 if t1 <= t < t1 + 0.45 else 2 * (int(t / 0.1) % 2)
    if name == "basketball":
        t1 = FLY21["pin"][1]
        return int((t - t1) / 0.2) % 2 if t >= t1 else 0
    return None


def draw_mix_live(img: Image.Image, t: float, hero_x: float) -> None:
    if not T21 <= t < T_LOOK22:  # 镜头甩走以后混挂墙不在画面里
        return
    for r in range(len(MIX_YS)):
        for c in range(9):
            name = mix_kind(c, r)
            x, y = slot_xy(c, r)
            ph = live_phase(name, t, hero_x, x + SLOT_W / 2)
            if ph is not None:
                paste(img, paintings.framed(name, SLOT_W, SLOT_H, slot_style(name), ph), x, y)


@lru_cache(maxsize=1)
def wall() -> Image.Image:
    img = Image.new("RGB", (WORLD_W, H))
    gallery.draw_warm_room(img)
    gallery.draw_house_wall(img, X_HOUSE, 0)
    draw_half_props(img, HALF_OX, 1)  # 右半屏：bot 学习的现场留在世界里
    draw_mix_wall(img)
    draw_couple_wall(img, X_COUPLE)
    return img


def fly_dir(kind: str) -> tuple[float, float]:
    """从合伞那幅中心指向这幅中心的单位向量：别的关系都往外走。"""
    x, y = couples.GRID[kind]
    dx = x + couples.COUPLE_W / 2 - UMB_CX
    dy = y + couples.COUPLE_H / 2 - UMB_CY
    n = math.hypot(dx, dy)
    return dx / n, dy / n


def fly_offset(kind: str, t: float) -> tuple[float, float] | None:
    """这一幅相对墙上原位的偏移；None = 已经飞出画面。

    前 1/4 先原地弹起 HOP 像素（ease-out），后 3/4 加速（二次）飞出 FLY_DIST。
    """
    t0 = T_FLY0 + FLY_ORDER.index(kind) * FLY_GAP
    k = (t - t0) / FLY_DUR
    if k <= 0:
        return 0.0, 0.0
    if k >= 1:
        return None
    if k < 0.25:
        return 0.0, -HOP * progress(k, 0, 0.25, "out")
    q = (k - 0.25) / 0.75
    ux, uy = fly_dir(kind)
    d = FLY_DIST * q * q
    return ux * d, -HOP + uy * d


def couple_box(kind: str) -> tuple[float, float, float, float]:
    x, y = couples.GRID[kind]
    return (X_COUPLE + x, y, X_COUPLE + x + couples.COUPLE_W, y + couples.COUPLE_H)


# 镜头 22 取景框：「看」砸到吵架那幅，「几」「对」「情」扫到第 2、3、4 幅；拉回时消失
SCAN = 3 / FPS + 1e-4
VF22_KINDS = ("fight", "backs", "laugh", "cook")
VF22 = (VFStop(T_LOOK22, couple_box("fight")),
        VFStop(snap(81.28), couple_box("backs"), SCAN),
        VFStop(snap(81.44), couple_box("laugh"), SCAN),
        VFStop(snap(81.64), couple_box("cook"), SCAN))
VF22_END = snap(T22 + 2.40)
FRAMED = {k: (s.t_land, nxt.t_land - nxt.lead if nxt else VF22_END)
          for k, s, nxt in zip(VF22_KINDS, VF22, VF22[1:] + (None,))}


def couple_phase(kind: str, t: float) -> int:
    """被框住的那一刻先换一帧，框住期间按 STEP 循环，框走后停在当前帧。"""
    rest = couples.REST[kind]
    span = FRAMED.get(kind)
    if span is None or t < span[0]:
        return rest
    tt = min(t, span[1])
    return (rest + 1 + int((tt - span[0]) / couples.STEP + 1e-6)) % couples.PHASES


def draw_other_couples(world: Image.Image, t: float) -> None:
    """另外 5 幅情侣画：「你想要的」时一幅接一幅弹起飞走，墙上只剩合伞那幅。"""
    for kind in OTHER_COUPLES:
        off = fly_offset(kind, t)
        if off is None:
            continue
        x, y = couples.GRID[kind]
        paste(world, couples.couple_pic(kind, couple_phase(kind, t)), X_COUPLE + x + off[0], y + off[1])


# ---------------------------------------------------------------- 镜头 20 入口：s17_19 出口两个半屏的道具
# 照抄 s17_19 半屏在出口那一刻的静止状态（模块之间不能 import）。半屏坐标；右半屏在世界里偏移 HALF_OX。
HALF_OX = 240
H_CARD = (40, 54, 44, 34)  # 输入卡 x, y, w, h
H_BOT_X = 120
H_EASEL = (144, 178)
EASEL_W, EASEL_H = 34, 26
STAR_R = 9
G_IN_X, G_OUT_X, G_W, G_TOP, G_BOT = 8, 222, 8, 30, 150
LEVELS = (0.30, 0.90)  # 左（潦草卡）、右（金框卡）
T_QISHI = snap(70.88)  # 「其」：笔臂收回


def star_points(cx: float, cy: float, r: float, wobbly: bool) -> list[tuple[float, float]]:
    """= s17_19.star_points。"""
    outer = [(cx + r * math.cos(math.radians(-90 + 72 * k)), cy + r * math.sin(math.radians(-90 + 72 * k)))
             for k in range(5)]
    pts = [outer[i] for i in (0, 2, 4, 1, 3, 0)]
    if not wobbly:
        return pts
    jitter = ((1.5, -2.0), (-2.5, 1.5), (2.0, 2.5), (-1.5, -2.5), (3.0, -1.0), (3.0, 3.0))
    return [(x + dx * r / 10, y + dy * r / 10) for (x, y), (dx, dy) in zip(pts, jitter)]


def draw_star(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: str, wobbly: bool) -> tuple[float, float]:
    """画完整的星星，返回笔尖停的位置（一笔画的终点）。"""
    pts = star_points(cx, cy, r, wobbly)
    d.line([(round(x), round(y)) for x, y in pts], fill=color, width=1)
    return pts[-1]


def gauge_y(level: float) -> float:
    return G_BOT - level * (G_BOT - G_TOP)


def draw_gauge(d: ImageDraw.ImageDraw, x0: int, level: float) -> None:
    """= s17_19.draw_gauge。"""
    d.rectangle([x0, G_TOP - 1, x0 + G_W, G_BOT + 1], fill=INK)
    d.rectangle([x0 + 1, G_TOP, x0 + G_W - 1, G_BOT], fill=WHITE)
    d.rectangle([x0 + 1, round(gauge_y(level)), x0 + G_W - 1, G_BOT], fill=BLUE)
    for q in (0.25, 0.5, 0.75):
        y = round(gauge_y(q))
        d.line([x0 + 1, y, x0 + 3, y], fill=INK)


def draw_link(d: ImageDraw.ImageDraw, y_in: float, y_out: float) -> None:
    """拉直后的 3 实 2 空虚线（= s17_19.dashed，折线保留 4 个点，虚实节奏才一致）。"""
    x0, x1 = G_IN_X + G_W + 1, G_OUT_X - 1
    pts = [(x0, y_in), (lerp(x0, x1, 1 / 3), y_in), (lerp(x0, x1, 2 / 3), y_out), (x1, y_out)]
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b)))
        for s in range(n + 1):
            if (acc + s) % 5 < 3:
                d.point((round(lerp(a[0], b[0], s / n)), round(lerp(a[1], b[1], s / n))), fill=INK)
        acc += n


def draw_half_props(img: Image.Image, ox: int, side: int) -> tuple[float, float]:
    """卡片、两根水位表、虚线、画板和画好的星星（不含 bot 和笔臂）。返回笔尖位置（世界坐标）。"""
    d = ImageDraw.Draw(img)
    x, y, w, h = H_CARD
    x += ox
    scribble = side == 0
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=INK)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=FADED_LIGHT if scribble else GOLD)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 4], fill=FRAME_BG)
    iw, ih = w - 6, h - 6
    draw_star(d, x + 3 + iw / 2, y + 3 + ih / 2, min(iw, ih) * 0.36, FADED if scribble else DARK_ORANGE, scribble)
    lv = LEVELS[side]
    draw_gauge(d, ox + G_IN_X, lv)
    draw_gauge(d, ox + G_OUT_X, lv)
    draw_link_at(img, ox, gauge_y(lv))
    ex, ey = H_EASEL
    ex += ox
    for lx in (ex + 4, ex + EASEL_W - 6):
        d.rectangle([lx, ey + EASEL_H - 1, lx + 1, FEET_Y - 1], fill=INK)
    d.rectangle([ex, ey, ex + EASEL_W - 1, ey + EASEL_H - 1], fill=INK)
    d.rectangle([ex + 1, ey + 1, ex + EASEL_W - 2, ey + EASEL_H - 2], fill=WHITE)
    color = FADED if scribble else DARK_ORANGE
    return draw_star(d, ex + EASEL_W / 2 - 1, ey + EASEL_H / 2 - 1, STAR_R, color, scribble)


def draw_link_at(img: Image.Image, ox: int, y: float) -> None:
    """虚线画在半屏局部图上再贴回，省得给 draw_link 传偏移。"""
    if ox == 0:
        draw_link(ImageDraw.Draw(img), y, y)
        return
    part = img.crop((ox, 0, ox + 240, H))
    draw_link(ImageDraw.Draw(part), y, y)
    img.paste(part, (ox, 0))


def bot_shoulder_r(x: float) -> tuple[float, float]:
    ox, oy = round(x - BOT_W * BOT_S / 2), round(FEET_Y - BOT_H * BOT_S)
    return ox + 15 * BOT_S, oy + 15 * BOT_S


def draw_pen_arm(img: Image.Image, bot_x: float, tip: tuple[float, float], reach: float) -> None:
    """= s17_19.draw_pen_arm；reach 从 1 到 0 时笔收回胸前。"""
    sx, sy = bot_shoulder_r(bot_x)
    tip = (lerp(sx + 4, tip[0], reach), lerp(sy - 6, tip[1], reach))
    d = ImageDraw.Draw(img)
    tx, ty = round(tip[0]), round(tip[1])
    top = (tx + 3, ty - 7)
    d.line([(round(sx), round(sy)), top], fill=INK, width=2)
    d.line([(tx, ty), top], fill=RED, width=2)
    d.point((tx, ty), fill=INK)
    d.rectangle([top[0] - 1, top[1] - 1, top[0] + 1, top[1] + 1], fill=GREY_LIGHT, outline=INK)


def pen_reach(t: float) -> float:
    """「其实」：笔臂 0.20 秒收回，之后不再画。"""
    return 1 - ease_out(progress(t, T_QISHI - 0.20, T_QISHI))


@lru_cache(maxsize=1)
def right_tip() -> tuple[float, float]:
    """右半屏画板上星星的笔尖（世界坐标），和 wall() 里画的那颗是同一颗。"""
    ex, ey = H_EASEL
    return star_points(HALF_OX + ex + EASEL_W / 2 - 1, ey + EASEL_H / 2 - 1, STAR_R, False)[-1]


@lru_cache(maxsize=1)
def left_half() -> Image.Image:
    """s17_19 出口的左半屏（潦草卡那一侧），放大好的 960×1080。"""
    img = Image.new("RGB", (240, H))
    gallery.draw_warm_room(img)
    tip = draw_half_props(img, 0, 0)
    ImageDraw.Draw(img).rectangle([H_BOT_X - 14, FEET_Y, H_BOT_X + 14, FEET_Y + 1], fill=SHADOW)
    draw_bot(img, H_BOT_X, FEET_Y, BotPose(look=1, bright=False, knob=1))
    draw_pen_arm(img, H_BOT_X, tip, 1.0)
    return img.resize((240 * SCALE, OUT_H), Image.NEAREST)


def draw_split(out: Image.Image, t: float) -> None:
    """「人」：左半屏连同分屏线一起向左滑出。"""
    k = progress(t, T_SPLIT0, T_SPLIT1, "inout")
    if k >= 1:
        return
    dx = round(k * 240) * SCALE
    out.paste(left_half(), (-dx, 0))
    x = 239 * SCALE - dx
    ImageDraw.Draw(out).rectangle([x, 0, x + 2 * SCALE - 1, OUT_H - 1], fill=INK)


# ---------------------------------------------------------------- 主体
def walk_right(local: float) -> sp.Sprite:
    frames = sp.sequence("walk-right")
    return frames[int(local / frames[0][1]) % len(frames)][0]


# 镜头 20：「其实也是」互相转向（硬切），「样」71.52 同时点到最低点
T_YANG = snap(71.52)
NOD_LOW, NOD_LEN, NOD_DOWN = 9, 16, 7  # base-nod 第 9 帧头最低，压低持续 7 帧；只播前 16 帧（一次点头）
T_NOD0 = T_YANG - NOD_LOW / FPS


def bot_pose(t: float) -> BotPose:
    """右边 bot：「其」起转向人物；点头和人物同帧同幅（各下压 1 格 = 2 像素）。"""
    look = 1 if t < T_QISHI else -1
    nod = 1 if T_YANG <= t < T_YANG + NOD_DOWN / FPS else 0
    return BotPose(look=look, bright=True, knob=1, nod=nod)


def hero20(t: float) -> sp.Sprite:
    if t < T_QISHI:
        return sp.view("view-front")
    if T_NOD0 <= t < T_NOD0 + NOD_LEN / FPS:
        return sp.action("nod", t - T_NOD0 + 0.5 / FPS, loop=False)
    return sp.view("view-right")


# 镜头 21：「看」取景框砸在第一套房子上；「分」「清」三个标记弹到头顶；
# 「真」金星贴好卡，「凑」灰章盖潦草卡，「真正要」红图钉飞向特别的那幅，「要」按下、暖光亮起、人物小跳
VF21 = (VFStop(T_LOOK21, gallery.house_box(*gallery.HOME_CELL, X_HOUSE, 0)),)
VF21_END = snap(T21 + 0.48)
MARKERS = ("star", "meh", "pin")
T_FEN = (snap(74.16), snap(74.32), snap(74.48))  # 依次弹到头顶，落定 = 字起点
POP = 0.12
FLY21 = {"star": (snap(75.88) - 0.12, snap(75.88)),
         "meh": (snap(76.92) - 0.12, snap(76.92)),
         "pin": (snap(78.40), snap(78.72))}
T_HOP0, T_HOP1 = snap(78.72), snap(79.00)
CAM = camera(*CAM.keys, shake=((FLY21["star"][1], ((2, -1), (-2, 1))),))  # 「真」火箭那幅震一下
GAZE_HOLD = 0.30  # 标记落定后视线多停一会儿
STAR_ICON = ("...#...", "..###..", "#######", ".#####.", "..###..", ".##.##.", ".#...#.")


def draw_star_icon(d: ImageDraw.ImageDraw, cx: float, cy: float) -> None:
    """sticker_star：7×7 金星，1 像素墨边。"""
    x0, y0 = round(cx) - 3, round(cy) - 3
    cells = [(x0 + i, y0 + j) for j, row in enumerate(STAR_ICON) for i, ch in enumerate(row) if ch == "#"]
    for x, y in cells:
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=INK)
    for x, y in cells:
        d.point((x, y), fill=GOLD)


def draw_meh_icon(d: ImageDraw.ImageDraw, cx: float, cy: float) -> None:
    """stamp_meh：9×7 灰章，中间一个"~"。"""
    x0, y0 = round(cx) - 4, round(cy) - 3
    d.rectangle([x0, y0, x0 + 8, y0 + 6], fill=INK)
    d.rectangle([x0 + 1, y0 + 1, x0 + 7, y0 + 5], fill=FADED_LIGHT)
    for x, y in ((2, 3), (3, 2), (4, 3), (5, 4), (6, 3)):
        d.point((x0 + x, y0 + y), fill=FADED)


def draw_pin_icon(d: ImageDraw.ImageDraw, cx: float, cy: float) -> None:
    """pin_red：和 s23_25 合伞那幅的图钉逐像素一致（cx 取画框中线，cy 取画框上沿）。"""
    px, py = round(cx) - 2, round(cy) - 2
    d.rectangle([px, py, px + 3, py + 3], fill=INK)
    d.rectangle([px + 1, py + 1, px + 2, py + 2], fill=RED)


DRAW_MARK = {"star": draw_star_icon, "meh": draw_meh_icon, "pin": draw_pin_icon}


def mark_target(name: str) -> tuple[float, float]:
    """金星贴好卡右上角，灰章盖在潦草卡正中，图钉钉在特别那幅上沿中间。"""
    if name == "star":
        x, y = slot_xy(*GOOD)
        return x + SLOT_W - 4, y + 3
    if name == "meh":
        x, y = slot_xy(*MEH)
        return x + SLOT_W / 2, y + SLOT_H / 2
    x, y = slot_xy(*SPECIAL)
    return x + SLOT_W // 2, y


ICON_HALF = 8  # 图标贴片 16×16，图标中心在 (8, 8)


@lru_cache(maxsize=None)
def icon_tile(name: str, s: int) -> Image.Image:
    """标记图标画在透明贴片上再最近邻放大：头顶 2 倍（和人物同一像素粒度），落到墙上 1 倍。"""
    img = Image.new("RGBA", (2 * ICON_HALF, 2 * ICON_HALF), (0, 0, 0, 0))
    DRAW_MARK[name](ImageDraw.Draw(img), ICON_HALF, ICON_HALF)
    return img if s == 1 else img.resize((img.width * s, img.height * s), Image.NEAREST)


def draw_icon(img: Image.Image, name: str, cx: float, cy: float, s: int) -> None:
    paste(img, icon_tile(name, s), round(cx) - ICON_HALF * s, round(cy) - ICON_HALF * s)


def marker_pos(i: int, t: float) -> tuple[float, float, int] | None:
    """第 i 个标记的 (x, y, 倍数)：从头顶弹出 → 停在头顶 → 沿弧线飞到目标（半路缩成 1 倍）→ 留在那里。"""
    t_pop = T_FEN[i]
    if t < t_pop - POP:
        return None
    head = (HERO21_X1 + (i - 1) * 20, hero_top() - 16)
    t0, t1 = FLY21[MARKERS[i]]
    if t < t0:
        k = ease_out(progress(t, t_pop - POP, t_pop))
        return head[0], lerp(hero_top() + 6, head[1], k), 2
    tx, ty = mark_target(MARKERS[i])
    k = ease_out(progress(t, t0, t1))
    return lerp(head[0], tx, k), lerp(head[1], ty, k) - 18 * math.sin(math.pi * k), 2 if k < 0.5 else 1


def draw_markers21(img: Image.Image, t: float) -> None:
    if t < T21:
        return
    for i, name in enumerate(MARKERS):
        pos = marker_pos(i, t)
        if pos is not None:
            draw_icon(img, name, *pos)


def draw_glow(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, t: float, t_on: float) -> None:
    """图钉按下那一刻画框暖光亮起：先 2 像素金边 0.2 秒，再收成 1 像素（= s23_25 的暖光边）。"""
    if t < t_on:
        return
    d.rectangle([x - 1, y - 1, x + w, y + h], outline=GOLD)
    if t < t_on + 0.20:
        d.rectangle([x - 2, y - 2, x + w + 1, y + h + 1], outline=GOLD)


def draw_pin22(img: Image.Image, t: float) -> None:
    """镜头 22「要」：图钉从人物头顶直飞到合伞那幅上沿，钉上后一直留着。"""
    t0, t1 = T_PIN22
    if t < t0:
        return
    tx, ty = X_COUPLE + UMB_X + couples.COUPLE_W // 2, UMB_Y
    k = ease_out(progress(t, t0, t1))
    draw_icon(img, "pin", lerp(HERO22_X1, tx, k), lerp(hero_top() - 16, ty, k), 2 if k < 0.5 else 1)


def hero21(t: float) -> tuple[sp.Sprite, float, float]:
    if t < T_LOOK21:  # 甩镜头：人物回身看墙，钉在屏幕上跟着镜头走
        cx = CAM.at(t)[0]
        k = (cx - CAM20_X) / (CAM21_X0 - CAM20_X)
        return sp.view("view-back"), cx + lerp(LEAD20, LEAD21, k), 0.0
    k = progress(t, T21 + 0.48, T21 + 1.16)
    x = lerp(HERO21_X0, HERO21_X1, k)
    if 0 < k < 1:
        return walk_right(t - T21 - 0.48), x, 0.0
    lift = 3 * math.sin(math.pi * progress(t, T_HOP0, T_HOP1)) if T_HOP0 <= t < T_HOP1 else 0.0
    for name, (t0, t1) in FLY21.items():  # 视线跟着正在飞的标记
        if t0 <= t < t1 + GAZE_HOLD:
            return gaze_sprite(x, mark_target(name)[0]), x, lift
    return sp.view("view-back"), x, lift


T_NI, T_GEST1 = snap(80.16), snap(80.68)  # 「你想」正面手势
T_IN0, T_IN1 = snap(T22 + 2.70), snap(83.30)  # 镜头落定后从左边画外走进来
T_WALK0, T_WALK1 = T22 + 3.72, T22 + 4.60  # 「什么关系」走到合伞那幅下


def hero22(t: float) -> tuple[sp.Sprite, float, float]:
    if t < T_IN0:  # 还在混挂墙前；镜头甩走后它留在画外
        x = HERO21_X1
        if T_NI <= t < T_GEST1:
            return sp.action("gesture", t - T_NI), x, 0.0
        return (gaze_sprite(x, x + 200) if t >= T_GEST1 else sp.view("view-back")), x, 0.0
    if t < T_IN1:
        return walk_right(t - T_IN0), lerp(HERO22_IN, HERO22_X0, progress(t, T_IN0, T_IN1)), 0.0
    k = progress(t, T_WALK0, T_WALK1)
    x = lerp(HERO22_X0, HERO22_X1, k)
    if t < T_WALK0:  # 「你是不是才知道」：想一想
        return sp.action("think", t - T_IN1), x, 0.0
    if k < 1:
        return walk_right(t - T_WALK0), x, 0.0
    return talk_into_exit(t), x, 0.0


def hero(t: float) -> tuple[sp.Sprite, float, float]:
    """(精灵, 世界 x, 离地高度)。"""
    if t < T21:
        return hero20(t), HERO20_X, 0.0
    if t < T22:
        return hero21(t)
    return hero22(t)


def talk_into_exit(t: float) -> sp.Sprite:
    """talk 循环倒着对齐：85.92 那一帧正好是第 0 帧，接 s23_25 从第 0 帧开始的 talk。"""
    n = len(sp._actions()["talk"])  # noqa: SLF001  sprites 没有公开的帧数接口
    i = math.floor((t - SPAN[1]) * FPS + 1e-6) % n
    return sp.action("talk", (i + 0.5) / FPS)


def frame(t: float) -> Image.Image:
    world = wall().copy()
    spr, x, lift = hero(t)
    draw_mix_live(world, t, x)
    draw_couple_bg(world, t)
    ImageDraw.Draw(world).rectangle([BOT_X - 14, FEET_Y, BOT_X + 14, FEET_Y + 1], fill=SHADOW)
    draw_bot(world, BOT_X, FEET_Y, bot_pose(t))
    reach = pen_reach(t)
    if reach > 0:
        draw_pen_arm(world, BOT_X, right_tip(), reach)
    d = ImageDraw.Draw(world)
    draw_glow(d, *slot_xy(*SPECIAL), SLOT_W, SLOT_H, t, FLY21["pin"][1])
    draw_glow(d, X_COUPLE + UMB_X, UMB_Y, couples.COUPLE_W, couples.COUPLE_H, t, T_PIN22[1])
    draw_other_couples(world, t)
    draw_hero(world, spr, x, lift=lift)
    draw_markers21(world, t)
    draw_pin22(world, t)
    draw_viewfinder_track(world, t, VF21, t_end=VF21_END)
    draw_viewfinder_track(world, t, VF22, t_end=VF22_END)
    out = shoot(world, CAM, t)
    draw_split(out, t)
    return out


CUES: list[Cue] = [
    # 镜头 20
    Cue(T_YANG - ONE, "sfx_pop", -20),  # 「样」同步点头：两声叠一下，人物一声、bot 一声（高一点）
    Cue(T_YANG - ONE, "sfx_pop", -22, pitch=1.25),
    # 镜头 21
    Cue(T_LOOK21 - ONE, "sfx_shutter", -12),  # 「看」中档
    Cue(T21 + 0.48, "sfx_whoosh_in", -20, dur=0.48),  # 「得够多」沿长墙平移
    *(Cue(tp - ONE, "sfx_pop", -20, pitch=1 + 0.12 * i) for i, tp in enumerate(T_FEN)),  # 「分」「清」三个标记
    Cue(FLY21["star"][1] - ONE, "sfx_sparkle", -16),  # 「真」金星贴上
    Cue(FLY21["meh"][1] - ONE, "sfx_stamp", -18),  # 「凑」灰章（闷）
    Cue(FLY21["pin"][1] - ONE, "sfx_pin", -10),  # 「要」图钉按下，镜头 21 重拍
    # 镜头 22
    Cue(T_LOOK22 - ONE, "sfx_shutter", -10),  # 「看」取景框落定，镜头 22 重拍
    Cue(T_LOOK22 + 0.04, "sfx_whoosh_out", -22, dur=0.28),  # 背景小画划走
    *(Cue(s.t_land - ONE, "sfx_blip", -20, pitch=1 + 0.12 * i) for i, s in enumerate(VF22[1:])),  # 「几」「对」「情」
    Cue(T_PIN22[1] - ONE, "sfx_pin", -16),  # 「要」钉在合伞那幅上
    *(Cue(T_FLY0 + i * FLY_GAP + 0.25 * FLY_DUR - ONE, "sfx_whoosh_out", -22, dur=0.18, pitch=1 + 0.06 * i)
      for i in range(len(FLY_ORDER))),  # 5 幅离墙各一声短嗖
]
