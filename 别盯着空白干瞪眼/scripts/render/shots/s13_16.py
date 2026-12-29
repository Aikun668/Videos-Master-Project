"""镜头 13–16（42.00–57.24）：空白 → 访谈 → 买房 → 看个一百套 → 自然就懂了。一镜到底。

移植自已验收的样片 scripts/preview/clip_look.py，动作和卡点以样片为准；字幕由 render.py 统一画。
和样片的差别：
- 房子墙用 gallery.HOUSES（同一套种子），取景框用 core.VFStop / draw_viewfinder_track。
- 「看」的落定帧取字起点的最近帧（52.29 → 52.300；55.00 本来就在帧上）。
- 取景框在 VF_END 收起（样片一直留到结尾，但 s17_19 的入口画面里没有取景框）。
- 音效 ID 按分镜镜头 13–16 的卡点表；环境声由 audio.AMBIENCE 统一管（53.21 起 gallery），这里不起。

出口状态（57.24，交给 s17_19）：世界 480×270 暖色画廊，房子墙 gallery 原位；
镜头 Key(57.24, 240, 150, 1.28)；hero x=240、脚底 228、2 倍，sp.action('nod', t-56.30)；
头顶灯泡带白色光晕；没有计数器、没有取景框。
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

import gallery
import guests
import sprites as sp
from audio import Cue
from core import (COLD_FLOOR, COLD_LINE, COLD_WALL, FEET_Y, FPS, GOLD, GREY_MID, H, HERO_S, INK, ORANGE,
                  SHAKE_HIT, WHITE, WOOD, WOOD_LINE, WARM_WALL, W, Key, VFStop, camera, clamp01,
                  draw_digits, draw_hero, draw_viewfinder_track, ease_in_out, ease_out, gaze_sprite, lerp,
                  shoot, white_flash)

SPAN = (42.00, 57.24)
ONE = 1 / FPS


def snap(t: float) -> float:
    return round(t * FPS) / FPS


def hex_rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T0 = SPAN[0]
T_JUE, T_NA = 44.08, 45.64  # 动作用样片原值（字起点 44.084 / 45.644）
T_SUN, T_SHAO, T_TALK, T_LIAO, T_RU, T_MAI = 47.684, 48.444, 49.164, 49.644, 50.61, 51.17
T_LOOK1, T_LOOK2, T_TAO, T_LOOK3, T_DONG = 52.29, 53.21, 53.97, 55.00, 56.20
L1, L3 = snap(T_LOOK1), snap(T_LOOK3)  # 52.300 / 55.000：取景框和镜头到位的帧
VF_LEAD = 5 / FPS + 1e-4  # 起步帧 1.9 倍，第 5 帧落定（同 s17_19）
VF_END = snap(T_DONG) - 1e-6  # 已定：取景框在「懂」56.20 和计数器同一帧硬切收起
SHADOW = "#c2a978"  # 暖色画廊里的人物接地影（s17_19 同色）

# ---------------------------------------------------------------- 墙面与房子
HOME_CELL = gallery.HOME_CELL
HOUSES = gallery.HOUSES
HOME_XY = gallery.cell_xy(*HOME_CELL)
HOME_C = gallery.house_center(*HOME_CELL)
DARTS = ((53.50, (2, 1)), (53.70, (8, 2)), (53.90, (1, 6)), (54.10, (7, 7)), (54.35, (3, 3)), (54.60, (9, 5)))
LAST_CELL = (6, 3)
_MAXD = max(math.hypot(c - HOME_CELL[0], r - HOME_CELL[1]) for c, r in HOUSES)
POP_T = {  # 从第一套向外炸开，0.3 秒铺满（与样片同式）
    k: T_LOOK2 - ONE + 0.30 * (math.hypot(k[0] - HOME_CELL[0], k[1] - HOME_CELL[1]) / _MAXD) ** 0.9
    for k in HOUSES
}
POP_T[HOME_CELL] = T_MAI

VF_STOPS = (
    VFStop(L1, gallery.house_box(*HOME_CELL), VF_LEAD),
    *(VFStop(tt, gallery.house_box(*cell), 3 / FPS) for tt, cell in DARTS),  # 扫视用样片原时刻，不取整
    VFStop(L3, gallery.house_box(*LAST_CELL), VF_LEAD),
)

# ---------------------------------------------------------------- 镜头
# 样片按 int((t-53.21)*30) 取震屏下标（向零取整），53.200 和 53.233 两帧都是第 0 组；
# core 用 floor，这里把样片的实际逐帧偏移写全，从 53.200 那帧起。
SHAKE16 = (SHAKE_HIT[0], *SHAKE_HIT)
CAM = camera(
    Key(42.00, 240, 128, 1.00),
    Key(46.90, 240, 126, 1.08),
    Key(47.60, 240, 124, 1.08),
    Key(48.30, 240, 90, 1.70, "out"),  # 访谈：推近通话卡片，人物出画
    Key(T_RU, 244, 88, 1.76),
    Key(51.10, 242, 133, 1.00),  # 房子飞出：拉回全景
    Key(L1 - 0.24, 244, 130, 1.04),
    Key(L1, HOME_C[0], HOME_C[1], 2.40, "out"),  # 看：推到那一套
    Key(T_LOOK2 - ONE, HOME_C[0], HOME_C[1], 2.60),
    Key(T_LOOK2 + 0.20, 240, 135, 1.00, "expo"),  # 看个一百套：猛拉开
    Key(L3 - 0.24, 240, 133, 1.04),
    Key(L3, 268, 100, 1.30, "out"),  # 看够了：推到最后那一套
    Key(T_DONG - 0.05, 262, 106, 1.32),
    Key(T_DONG + 0.35, 240, 150, 1.25, "out"),  # 懂：回到人物
    Key(SPAN[1], 240, 150, 1.28),
    shake=[(T_LOOK2 - ONE, SHAKE16)],
)


# ---------------------------------------------------------------- 房间与画布
def draw_room(img: Image.Image, t: float) -> None:
    warm = ease_out((t - T_LOOK2) / 0.6)  # 冷灰空白 → 暖色画廊
    if warm >= 1:
        gallery.draw_warm_room(img)
        return
    wall = tuple(round(lerp(a, b, warm)) for a, b in zip(hex_rgb(COLD_WALL), hex_rgb(WARM_WALL)))
    floor = tuple(round(lerp(a, b, warm)) for a, b in zip(hex_rgb(COLD_FLOOR), hex_rgb(WOOD)))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 214], fill=wall)
    d.rectangle([0, 214, W, H], fill=floor)
    d.line([0, 214, W, 214], fill=COLD_LINE if warm < 0.5 else WOOD_LINE)


def draw_canvas(d: ImageDraw.ImageDraw, t: float) -> None:
    """空白画布：53.21 之前在，一拉开就化成整面墙。"""
    if t >= T_LOOK2:
        return
    x0, y0, x1, y1 = 78, 14, 402, 200
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill="#d3d0c7")
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle([x0, y0, x1, y1], fill=WHITE)
    for lx in (150, 330):
        d.rectangle([lx, y1 + 3, lx + 2, 220], fill=INK)
    if t < 47.68 and int(t * 2) % 2 == 0:  # 光标闪烁
        d.rectangle([239, 100, 240, 111], fill=INK)


# ---------------------------------------------------------------- 访谈与第一套房子
CARD_POS, CARD_S = (110, 40), 2
BUBBLE = (300, 10)


def draw_interview(img: Image.Image, t: float) -> None:
    if not 47.68 <= t < 50.61 + 0.25:
        return
    card = guests.call_card(
        t - 47.68, (t - 48.44) if t >= 48.44 else None,
        speaking=t >= 49.16, talk_phase=int((t - 49.16) / 0.12) if 49.16 <= t < 49.95 else 0,
    )
    card = card.resize((card.width * CARD_S, card.height * CARD_S), Image.NEAREST)
    drop = round(30 * ease_in_out((t - 50.61) / 0.25)) if t > 50.61 else 0
    if t > 50.61:  # 收起：下沉并淡出
        fade = 1 - clamp01((t - 50.61) / 0.25)
        card.putalpha(card.getchannel("A").point(lambda v: round(v * fade)))
    img.paste(card, (CARD_POS[0], CARD_POS[1] + drop), card)
    if 49.16 <= t < 50.61:
        d = ImageDraw.Draw(img)
        bx, by = BUBBLE
        d.rectangle([bx, by, bx + 35, by + 23], fill=INK)
        d.rectangle([bx + 1, by + 1, bx + 34, by + 22], fill=WHITE)
        d.polygon([(bx + 8, by + 23), (bx + 15, by + 23), (bx + 9, by + 29)], fill=INK)
        if t < 49.64:
            for i in range(3):
                if t >= 49.16 + 0.08 + i * 0.1:
                    d.rectangle([bx + 10 + i * 6, by + 11, bx + 11 + i * 6, by + 12], fill=INK)


def house_flight(t: float) -> tuple[float, float] | None:
    """「聊」起房子在气泡里；50.75 起沿弧线飞向画布中央，「买」落定成为第一套。"""
    if t < 49.64 or t >= POP_T[HOME_CELL]:
        return None
    bx, by = BUBBLE[0] + 3, BUBBLE[1] + 4
    if t < 50.75:
        return float(bx), float(by)
    hx, hy = HOME_XY
    k = ease_in_out((t - 50.75) / (POP_T[HOME_CELL] - 50.75))
    return lerp(bx, hx, k), lerp(by, hy, k) - 18 * math.sin(math.pi * k)


def draw_houses(img: Image.Image, t: float) -> None:
    fl = house_flight(t)
    home = HOUSES[HOME_CELL]
    if fl is not None:
        pop = 1 if t - 49.64 < 3 / FPS else 0
        img.paste(home, (round(fl[0]), round(fl[1]) - pop), home)
    d = ImageDraw.Draw(img)
    for cell, house in HOUSES.items():
        age = t - POP_T[cell]
        if age < 0:
            continue
        x, y = gallery.cell_xy(*cell)
        if age < 2 / FPS:  # 头两帧白闪
            d.rectangle([x - 1, y - 1, x + 30, y + 16], fill=WHITE)
            continue
        img.paste(house, (x, y - (2 if age < 4 / FPS else 0)), house)


# ---------------------------------------------------------------- 计数器（屏幕空间）
def draw_counter(frame: Image.Image, t: float) -> None:
    """左上角 001 → 100，「套」到 100，金白交替闪 0.6 秒；「懂」收起。"""
    if not T_LOOK2 <= t < T_DONG:
        return
    n = max(1, min(100, round(100 * clamp01((t - T_LOOK2) / (T_TAO - T_LOOK2)))))
    flash = n == 100 and t < T_TAO + 0.6 and int(t * 8) % 2 == 1
    tile = Image.new("RGB", (36, 11), INK)
    draw_digits(tile, f"{n:03d}/100", 3, 3, WHITE if flash else GOLD)
    pop = 1 + 0.3 * (1 - ease_out((t - T_TAO) / 0.15)) if t >= T_TAO else 1
    sc = round(6 * pop)
    frame.paste(tile.resize((36 * sc, 11 * sc), Image.NEAREST), (48, 40))


# ---------------------------------------------------------------- 人物
HERO_X = 240


def hero_sprite(t: float, vf_box) -> tuple[sp.Sprite, float]:
    """按稿子挑姿态，返回 (精灵, 脚底竖直偏移：正 = 往镜头方向下移，负 = 离地)。"""
    if t < 42.70:
        return sp.action("idle", t - T0), 0
    if t < 43.05:  # 没有任何参照：左看
        return sp.view("view-left"), 0
    if t < 43.50:  # 右看
        return sp.view("view-right"), 0
    if t < 43.80:
        return sp.action("idle", t - T0), 0
    if t < T_NA:  # 每个决定都没有依据：思考
        return sp.action("think", t - 43.80), 0
    if t < 46.24:  # 哪一步：往前迈
        return sp.action("walk", t - T_NA), 3 * ease_out((t - T_NA) / 0.6)
    if t < 46.44:  # 不敢：缩回来
        return sp.view("view-front"), 3 * (1 - ease_out((t - 46.24) / 0.2))
    if t < 47.60:  # 迈：摇头
        return sp.action("shake", t - 46.44, loop=False), 0
    if t < T_LOOK2:  # 访谈：转身面向画布
        return sp.play_sequence("turn-back", t - 47.60), 0
    if t < T_LOOK3:  # 看个一百套：吓一跳，头跟着取景框左右扫
        hop = -5 * math.sin(math.pi * clamp01((t - T_LOOK2) / 0.28))
        if t < 53.45 or vf_box is None:
            return sp.view("view-back"), hop
        return gaze_sprite(HERO_X, (vf_box[0] + vf_box[2]) / 2, dead_zone=0), hop
    if t < T_DONG:
        return sp.view("view-back"), 0
    if t < T_DONG + 0.10:  # 懂：转回正面
        return sp.view("view-right-quarter"), -2
    return sp.action("nod", t - (T_DONG + 0.10), loop=False), 0


def draw_question(d: ImageDraw.ImageDraw, t: float) -> None:
    """「决」头顶冒问号，「哪」收起。"""
    if not T_JUE <= t < T_NA:
        return
    pop = -3 if t < T_JUE + 3 / FPS else 0
    x, y = HERO_X + 22, FEET_Y - 27 * HERO_S - 10 + pop
    for dx, dy in ((0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)):
        d.rectangle([x + dx * 2, y + dy * 2, x + dx * 2 + 1, y + dy * 2 + 1], fill=INK)


def draw_bulb(d: ImageDraw.ImageDraw, t: float) -> None:
    """「懂」：头顶亮起灯泡，先白色光晕，再放射橙点 0.6 秒。"""
    if t < T_DONG:
        return
    k = ease_out((t - T_DONG) / 0.15)
    cx, top = HERO_X, FEET_Y - 23 * HERO_S - 30 + round(6 * (1 - k))
    d.ellipse([cx - 16, top - 8, cx + 16, top + 26], fill="#fffbe8")
    d.rectangle([cx - 8, top, cx + 8, top + 16], fill=INK)
    d.rectangle([cx - 6, top + 2, cx + 6, top + 14], fill=GOLD)
    d.rectangle([cx - 3, top + 4, cx - 1, top + 7], fill=WHITE)
    d.rectangle([cx - 4, top + 17, cx + 4, top + 21], fill=GREY_MID)
    d.rectangle([cx - 4, top + 19, cx + 4, top + 19], fill=INK)
    if t < T_DONG + 0.6:
        r = 20 + round(8 * ease_out((t - T_DONG) / 0.6))
        for dx, dy in ((0, -1), (0.7, -0.7), (-0.7, -0.7), (1, 0), (-1, 0)):
            ex, ey = round(cx + dx * r), round(top + 8 + dy * r)
            d.rectangle([ex - 1, ey - 1, ex + 1, ey + 1], fill=ORANGE)


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    world = Image.new("RGB", (W, H))
    draw_room(world, t)
    draw_canvas(ImageDraw.Draw(world), t)
    draw_interview(world, t)
    draw_houses(world, t)
    box = draw_viewfinder_track(world, t, VF_STOPS, t_end=VF_END, gold_at=L3)
    spr, dy = hero_sprite(t, box)
    draw_hero(world, spr, HERO_X, FEET_Y, HERO_S, lift=-dy, shadow=COLD_LINE if t < T_LOOK2 else SHADOW)
    d = ImageDraw.Draw(world)
    draw_question(d, t)
    draw_bulb(d, t)
    out = shoot(world, CAM, t)
    draw_counter(out, t)
    if T_LOOK2 <= t < T_LOOK2 + ONE:  # 重拍白闪一帧
        out = white_flash(out, 0.6)
    return out


CUES: list[Cue] = [
    Cue(T_JUE - ONE, "sfx_pop", -18),  # 「决」问号弹出
    Cue(T_NA - ONE, "sfx_land", -20),  # 「哪」迈步落脚（轻）
    Cue(T_SUN - ONE, "sfx_call_join", -16),  # 「孙」右面板
    Cue(T_SHAO - ONE, "sfx_call_join", -16),  # 「邵」左面板
    Cue(T_LIAO - ONE, "sfx_pop", -18),  # 「聊」气泡里冒出房子
    Cue(T_MAI - ONE, "sfx_blip", -14),  # 「买」第一套落定（880 Hz）
    Cue(L1 - ONE, "sfx_shutter", -9),  # 「看」中档
    Cue(T_LOOK2 - 0.25, "sfx_riser", -16, dur=0.25),  # 起势
    Cue(T_LOOK2 - ONE, "sfx_boom", -6),  # 「看个一百套」全片唯一一次 boom
    Cue(T_LOOK2 - ONE, "sfx_shutter", -8),
    *(Cue(snap(tt) - ONE, "sfx_blip", -20, dur=0.04, pitch=(988 + 60 * i) / 880) for i, (tt, _) in enumerate(DARTS)),
    Cue(T_TAO - ONE, "sfx_blip", -14, dur=0.1, pitch=1.5),  # 「套」计数到 100（1320 Hz）
    Cue(L3 - ONE, "sfx_shutter", -10),  # 「看够了」
    Cue(T_DONG - ONE, "sfx_ding", -10),  # 「懂」
]
