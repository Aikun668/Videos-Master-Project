"""镜头 17–19（57.24–70.52）：AI 后训练 → 拿大量高质量示范给模型看 → 看什么水平学出来就什么水平。

2026-12-18 用户要求（全片 1:03–1:06）：
- 示范墙上的星星、圆圈、房子全部撤掉：最上面三幅换成三位人物的原图像素版（马斯克、黄仁勋、库克），
  正下方换成各自的产品（火箭、显卡、iPhone 18 背面）。
- 去掉 bot 伸长手臂拿笔画画：改成 bot 眼睛射出扫描光扫过卡片，画板上同步一行一行打印出临摹。
- 去掉左右分屏（以后都不用）：镜头 19 是一个画面，主角在左边看，bot 在右边学。

入口状态（57.24，接样片 clip_look.py 结尾）：
- 世界图 960×270，暖色画廊；房子墙 gallery.draw_house_wall(img, 0, 0) 在世界 x 0–480。
- 镜头 Key(57.24, 240, 150, 1.28)；hero 世界 x=240、脚底 228、2 倍，nod 收尾（sp.action('nod', t-56.30)）。
- 头顶灯泡沿用样片画法，57.30–57.44 往上收起消失。

镜头 17–18 的世界布局（世界坐标，地面线 214、脚底 228）：
- 人物墙在房子墙右边：3 幅金框人像 50×38，左上角 (492,20) 马斯克、(562,20) 黄仁勋、(632,20) 库克，一开始就挂着。
- 「大量」从手里那叠飞上墙的 3 件产品，金框竖幅 30×44，左上角 (502,64) 火箭、(572,64) 显卡、(642,64) iPhone，
  各自在人像正下方。显卡风扇一直转（素材库 6 帧循环，2 帧换一格）。
- hero 57.32–58.64 从 240 走到 364；62.36–62.86 举着红围巾男生的卡走到 436。
- bot 从 760 滚到 518，「步」58.88 停；62.40–62.80 再滚到 500 接卡。
- bot 的画板 (522,180)，「让」64.14 从地上弹起；64.38–64.98 扫描光扫卡、画板一行行打印。

镜头 19（66.04 起，「给」硬切）：世界 480×270 = s20_22 世界的 x 0–480。
- learn_scene 整套道具在 ox=240：墙上金框卡 (280,54) 44×34（红围巾男生）、水位表、虚线、画板 (384,178)。
- hero x=150（view-right 看着，「平」转正面），bot x=360。
- 镜头先 1.2 倍贴着主角和卡，「看」弱档取景框落在卡上，66.90–67.40 拉开到 1.0 倍全景。
- 「它」起扫描打印，「水」「大致」两根水位表涨到 90%，「平」虚线拉直。

出口状态（70.52，交给 s20_22）：镜头 (240,135,1.0)；learn_scene.draw_props(img, 240) 的默认静止状态；
bot x=360 BotPose(look=1, bright=True, knob=1)；hero x=150 view-front，接地影用 draw_hero 默认色。
"""

from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

import gallery
import learn_scene
import paintings
import sprites as sp
from audio import Cue
from core import (FEET_Y, FPS, FRAME_BG, GOLD, GREY_MID, INK, WHITE, Key, VFStop, camera, draw_hero,
                  draw_viewfinder_track, ease_in_out, ease_out, lerp, progress, shoot)
from props import BOT_S, BotPose, draw_bot

SPAN = (57.24, 70.52)


def snap(t: float) -> float:
    """取最近帧（分镜：表里的时刻在实现时取最近帧）。"""
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T_AI, T_BU, T_JIAO, T_JIAN, T_TIAO = 57.324, 58.884, 59.124, 59.484, 60.244
T_NA, T_DA, T_GAO, T_SHI, T_LOOK18, T_RANG = 61.584, 61.784, 62.144, 62.864, 63.824, 64.144
T_GEI, T_LOOK19, T_SHUI, T_TA, T_DAZHI, T_PING = 66.044, 66.404, 67.044, 67.724, 68.524, 69.444
LOOK_A, LOOK_B = snap(T_LOOK18), snap(T_LOOK19)  # 63.833 / 66.400：取景框落到 1.0 倍的帧
VF_LEAD = 5 / FPS + 1e-4  # 0.16 秒取整 5 帧：起步帧 1.9 倍（弱档 1.4 倍），第 5 帧落定；+1e-4 防浮点误差吞掉起步帧
ONE = 1 / FPS

# ---------------------------------------------------------------- 世界布局（镜头 17–18）
WORLD_W, WORLD_H = 960, 270
SHADOW = "#c2a978"  # 和样片人物接地影同色
HERO_X0, HERO_X1, HERO_X2 = 240, 364, 436
BOT_X_IN, BOT_X1, BOT_X2 = 760, 518, 500
PERSON_W, PERSON_H = 50, 38
PERSONS = ((492, 20, "musk"), (562, 20, "jensen"), (632, 20, "cook"))
PRODUCT_W, PRODUCT_H = 30, 44
PRODUCTS = ((502, 64, "rocket"), (572, 64, "gpu"), (642, 64, "iphone18"))  # 各自在人像正下方
WALL_X0, WALL_X1 = 492, 682  # 「高质量」亮框从左扫到右的范围
# 2026-12-16 用户要求：镜头 18 主角举着的那张是红围巾男生，卡片内画 = paintings.SCARF_W×SCARF_H
HELD_W, HELD_H = paintings.SCARF_W + 6, paintings.SCARF_H + 6
EASEL18 = (522, 180)  # 镜头 18 画板左上角（升起后）

T_WALK0, T_WALK1 = 57.32, 58.64  # hero 跟着走到左 30%
T_ROLL0, T_STOP = 57.40, snap(T_BU)  # bot 滚进来，「步」停
T_POINT0 = snap(T_JIAN) - 8 / FPS  # point 动作第 8 帧伸出手臂，对齐「监」
T_HOLD = snap(T_NA)  # 「拿」举起一叠卡
T_WALK2, T_PRESENT = 62.36, snap(T_SHI)  # 走向 bot，「示范」把卡举到 bot 面前
T_ROLL2_0, T_ROLL2_1 = 62.40, 62.80
FLY_GAP, FLY_DUR = 0.10, 0.24
T_SCAN18_0, T_SCAN18_1 = 64.38, 64.98  # 「照着学」扫描 + 打印
T_CUT19 = snap(T_GEI)  # 「给」硬切到镜头 19
T_SCAN19_0, T_SCAN19_1 = snap(T_TA), 69.08

CAM = camera(
    Key(57.24, 240, 150, 1.28),
    Key(T_WALK0, 240, 150, 1.28),
    Key(57.72, 460, 135, 1.00),  # 「AI」：向右平移 220，房子墙滑出、人物墙入画
    Key(T_WALK2, 460, 135, 1.00),
    Key(LOOK_A - 0.24, 470, 135, 1.00),  # 跟着人物轻轻漂一点
    Key(LOOK_A, 482, 174, 1.40, "out"),  # 「看」：推到卡片和机器人眼睛之间，字起点到位
    Key(snap(T_RANG) + 0.08, 482, 174, 1.40),
    Key(65.96, 490, 152, 1.15),  # 缓慢退回 1.15
)


# ---------------------------------------------------------------- 墙上的画
def gpu_phase(t: float) -> int:
    """显卡风扇帧号：2 帧换一格，6 格一圈。"""
    return int(round(t * FPS)) // 2 % 6


def draw_pic(img: Image.Image, x: int, y: int, w: int, h: int, name: str, ph: int = 0, flash: bool = False) -> None:
    """金框像素画；flash 时金框亮成白色（「高质量」）。"""
    pic = paintings.framed(name, w, h, "gold", ph)
    img.paste(pic, (x, y), pic)
    if flash:
        ImageDraw.Draw(img).rectangle([x + 1, y + 1, x + w - 2, y + h - 2], outline=WHITE, width=2)


def draw_blank(img: Image.Image, x: int, y: int, w: int, h: int) -> None:
    """手里那叠卡下面几张，只露出金框边。"""
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=INK)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=GOLD)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 4], fill=FRAME_BG)


def card_box(x: float, y: float, w: int, h: int) -> tuple[int, int, int, int]:
    return round(x), round(y), round(x) + w - 1, round(y) + h - 1


# ---------------------------------------------------------------- 机器人
def draw_bot_grounded(img: Image.Image, x: float, pose: BotPose) -> None:
    ImageDraw.Draw(img).rectangle([round(x) - 14, FEET_Y, round(x) + 14, FEET_Y + 1], fill=SHADOW)
    draw_bot(img, x, FEET_Y, pose)


# ---------------------------------------------------------------- 人物
GOLD_SKIN = "#ffe078"


def hand_point(spr: sp.Sprite, x: float, feet_y: float = FEET_Y, s: int = 2) -> tuple[int, int]:
    """精灵最右边那只手（y≥18 的肤色格）的世界坐标；卡片挂在这里，跟手走。"""
    cells = [(cx, cy) for cx, cy, col in spr.cells if col == GOLD_SKIN and cy >= 18]
    hx, hy = max(cells) if cells else (spr.anchor, spr.ground - 4)
    return round(x + (hx - spr.anchor) * s), round(feet_y - (spr.ground - hy) * s)


def walk_right(local: float) -> sp.Sprite:
    frames = sp.sequence("walk-right")
    return frames[int(local / frames[0][1]) % len(frames)][0]


def raise_arm(spr: sp.Sprite) -> sp.Sprite:
    """base-point 的手臂是水平的；把伸出去的那截（x≥27、y 20–22）错切成 45° 指向右上方的人物墙。"""
    if max(x for x, _, _ in spr.cells) <= 29:  # 手臂还没伸出（垂手帧不动）
        return spr
    cells = tuple((x, y - (x - 26) if x >= 27 and 20 <= y <= 22 else y, c) for x, y, c in spr.cells)
    return sp.Sprite(cells, spr.ground, spr.anchor)


def hold_pose(t: float) -> sp.Sprite:
    """举卡姿态：base-gesture 抬手段（第 9–46 帧手位不变）来回播放，身上有细小动作但手不动。

    # TODO 正式素材 hero_hold_card
    """
    i = int((t - T_HOLD) * FPS)
    k = 12 + abs((i % 64) - 32)  # 12..44 往返
    return sp.action("gesture", k / FPS, loop=False)


def hero_state(t: float) -> tuple[sp.Sprite, float, str]:
    """返回 (精灵, 世界 x, 手里拿的东西：'' / 'stack' / 'card')。"""
    if t < T_WALK0:
        return sp.action("nod", t - 56.30, loop=False), HERO_X0, ""
    if t < T_WALK1:
        x = lerp(HERO_X0, HERO_X1, progress(t, T_WALK0, T_WALK1))
        return walk_right(t - T_WALK0), x, ""
    if t < T_POINT0:
        return sp.view("view-right"), HERO_X1, ""  # 停下，看着滚进来的 bot
    if t < T_POINT0 + 2.0:
        return raise_arm(sp.action("point", t - T_POINT0, loop=False)), HERO_X1, ""  # 「监」指向人物墙
    if t < T_HOLD:
        return sp.action("idle", t - T_POINT0 - 2.0), HERO_X1, ""
    if t < T_WALK2:
        return hold_pose(t), HERO_X1, "stack"
    if t < T_PRESENT:
        x = lerp(HERO_X1, HERO_X2, progress(t, T_WALK2, T_PRESENT))
        return walk_right(t - T_WALK2), x, "card"
    return hold_pose(t), HERO_X2, "card"


def held_card_xy(hand: tuple[int, int]) -> tuple[int, int]:
    """卡片左下角捏在手里：卡片左边在手右侧 1 像素（避开脸），底边在手的上沿。"""
    return hand[0] + 1, hand[1] - HELD_H


def draw_grip(img: Image.Image, hand: tuple[int, int]) -> None:
    """手指压在卡片下沿上，避免卡片看起来是飘着的。"""
    d = ImageDraw.Draw(img)
    d.rectangle([hand[0] - 1, hand[1] - 3, hand[0] + 2, hand[1]], fill=INK)
    d.rectangle([hand[0], hand[1] - 2, hand[0] + 1, hand[1] - 1], fill=GOLD_SKIN)


def launch_time(i: int) -> float:
    return snap(T_DA) + i * FLY_GAP


def stack_count(t: float) -> int:
    return max(1, len(PRODUCTS) + 1 - sum(1 for i in range(len(PRODUCTS)) if t >= launch_time(i)))


def draw_hero_with_card(img: Image.Image, t: float) -> tuple[int, int] | None:
    """画人物和手里的卡（卡片单独成层叠在手上）。返回手里那张卡的左上角。"""
    spr, x, held = hero_state(t)
    draw_hero(img, spr, x, shadow=SHADOW)
    if not held:
        return None
    hand = hand_point(spr, x)
    cx, cy = held_card_xy(hand)
    layers = min(3, stack_count(t)) if held == "stack" else 1
    for j in range(layers - 1, 0, -1):
        draw_blank(img, cx + j, cy - j, HELD_W, HELD_H)
    top = paintings.framed("scarf_boy", HELD_W, HELD_H, "gold")
    img.paste(top, (cx, cy), top)
    draw_grip(img, hand)
    return cx, cy


# ---------------------------------------------------------------- 镜头 17–18 的世界
def draw_bulb(img: Image.Image, t: float) -> None:
    """样片里「懂」的灯泡（同一画法）；57.30–57.44 往上收起消失。"""
    k = progress(t, 57.30, 57.44)
    if k >= 1:
        return
    d = ImageDraw.Draw(img)
    cx, top = HERO_X0, FEET_Y - 23 * 2 - 30 - round(10 * ease_out(k))
    if k == 0:
        d.ellipse([cx - 16, top - 8, cx + 16, top + 26], fill="#fffbe8")
    d.rectangle([cx - 8, top, cx + 8, top + 16], fill=INK)
    d.rectangle([cx - 6, top + 2, cx + 6, top + 14], fill=GOLD)
    d.rectangle([cx - 3, top + 4, cx - 1, top + 7], fill=WHITE)
    d.rectangle([cx - 4, top + 17, cx + 4, top + 21], fill=GREY_MID)
    d.rectangle([cx - 4, top + 19, cx + 4, top + 19], fill=INK)


@lru_cache(maxsize=1)
def static_world() -> Image.Image:
    img = Image.new("RGB", (WORLD_W, WORLD_H))
    gallery.draw_warm_room(img)
    gallery.draw_house_wall(img, 0, 0)
    for x, y, name in PERSONS:
        draw_pic(img, x, y, PERSON_W, PERSON_H, name)
    return img


def flash_time(x_center: float) -> float:
    """「高质量」：金框从左到右依次亮一下。"""
    return snap(T_GAO) + 0.36 * (x_center - WALL_X0) / (WALL_X1 - WALL_X0)


def is_flashing(t: float, x_center: float) -> bool:
    return 0 <= t - flash_time(x_center) < 3 / FPS


def draw_wall(img: Image.Image, t: float, stack_xy: tuple[int, int]) -> None:
    """人像的亮框 + 3 件产品从叠里飞起、依次挂到各自的人像下面。"""
    for x, y, name in PERSONS:
        if is_flashing(t, x + PERSON_W / 2):
            draw_pic(img, x, y, PERSON_W, PERSON_H, name, flash=True)
    ph = gpu_phase(t)
    for i, (x, y, name) in enumerate(PRODUCTS):
        t0 = launch_time(i)
        if t < t0:
            continue
        k = (t - t0) / FLY_DUR
        if k < 1:  # 飞行中：向上的弧线
            e = ease_out(k)
            fx = lerp(stack_xy[0], x, e)
            fy = lerp(stack_xy[1], y, e) - 26 * math.sin(math.pi * e)
            draw_pic(img, round(fx), round(fy), PRODUCT_W, PRODUCT_H, name, ph)
            continue
        bounce = -1 if t - t0 - FLY_DUR < 2 / FPS else 0
        draw_pic(img, x, y + bounce, PRODUCT_W, PRODUCT_H, name, ph, flash=is_flashing(t, x + PRODUCT_W / 2))


def bot_x18(t: float) -> float:
    if t < T_STOP:
        return lerp(BOT_X_IN, BOT_X1, ease_out(progress(t, T_ROLL0, T_STOP)))
    k = (t - T_STOP) / 0.36
    if k < 1:  # 「步」停下，前后晃 2 像素
        return BOT_X1 - round(2 * math.sin(2 * math.pi * k) * (1 - k))
    return lerp(BOT_X1, BOT_X2, ease_in_out(progress(t, T_ROLL2_0, T_ROLL2_1)))


def bot_pose18(t: float, x: float) -> BotPose:
    """「教」起看着主角（左），扫描时一直盯着卡，扫完转去看画板（右）。"""
    look = 1 if t >= T_SCAN18_1 else (-1 if t >= snap(T_JIAO) else 0)
    tiao = snap(T_TIAO)
    lamp = tiao <= t < tiao + 0.17 or LOOK_A <= t < LOOK_A + 0.13
    return BotPose(look=look, bright=t >= LOOK_A, knob=int(t >= tiao), antenna_on=lamp,
                   roll=(BOT_X_IN - x) / BOT_S)


def draw_learn18(img: Image.Image, t: float, bot_x: float, held: tuple[int, int] | None) -> None:
    """「让它」：画板弹起；「照着学」：扫描光扫过举着的卡，画板同步一行一行打印出来。"""
    t0 = snap(T_RANG)
    if t < t0:
        return
    ex, ey = learn_scene.easel_xy(0, ease_out(progress(t, t0, t0 + 0.16)), base=EASEL18)
    learn_scene.draw_easel(img, ex, ey)
    p = progress(t, T_SCAN18_0, T_SCAN18_1)
    row = learn_scene.draw_copy(img, ex, ey, p)
    if held is not None and T_SCAN18_0 <= t < T_SCAN18_1:
        box = card_box(*held, HELD_W, HELD_H)
        learn_scene.draw_scan(img, learn_scene.eye_xy(bot_x, -1), box, p,
                              (ex + 2, ex + learn_scene.EASEL_W - 3, row))


def world_frame(t: float) -> Image.Image:
    img = static_world().copy()
    stack_xy = held_card_xy(hand_point(hold_pose(T_HOLD), HERO_X1))
    draw_wall(img, t, stack_xy)
    bx = bot_x18(t)
    draw_bot_grounded(img, bx, bot_pose18(t, bx))
    held = draw_hero_with_card(img, t)
    draw_learn18(img, t, bx, held)
    draw_bulb(img, t)
    if held is not None and t >= LOOK_A - VF_LEAD:
        box = card_box(*held, HELD_W, HELD_H)
        draw_viewfinder_track(img, t, [VFStop(LOOK_A, box, VF_LEAD)], t_end=snap(T_RANG))
    return shoot(img, CAM, t)


# ---------------------------------------------------------------- 镜头 19：一个画面（不分屏）
WORLD19_W = 480
OX19 = 240  # learn_scene 道具在世界里的偏移 = s20_22.HALF_OX
HERO19_X, BOT19_X = 150, OX19 + learn_scene.BOT_X  # = s20_22.HERO20_X / BOT_X
CAM19 = camera(
    Key(T_CUT19, 200, 150, 1.20),  # 「给」：贴着主角和墙上的卡
    Key(66.90, 200, 150, 1.20),
    Key(67.40, 240, 135, 1.00),  # 拉开到全景，水位表入画 =「水」之前到位 = s20_22 入口机位
)
CARD19 = learn_scene.card_box(OX19)


@lru_cache(maxsize=1)
def room19() -> Image.Image:
    img = Image.new("RGB", (WORLD19_W, WORLD_H))
    gallery.draw_warm_room(img)
    return img


def link19(t: float) -> tuple[float, float, bool]:
    """(bend, grow, gold)：「大致」长出来，「平」从弯折拉直，金色闪 0.2 秒。"""
    if t < snap(T_DAZHI):
        return 12.0, 0.0, False
    k = ease_out(progress(t, snap(T_PING) - 4 / FPS, snap(T_PING)))
    grow = ease_out(progress(t, snap(T_DAZHI), snap(T_DAZHI) + 0.30))
    return 12 * (1 - k), grow, 0 <= t - snap(T_PING) < 0.20


def frame19(t: float) -> Image.Image:
    img = room19().copy()
    lv = learn_scene.LEVEL
    lin = lv * ease_out(progress(t, snap(T_SHUI), snap(T_SHUI) + 0.32))
    lout = lv * ease_out(progress(t, snap(T_DAZHI), snap(T_DAZHI) + 0.80))
    bend, grow, gold = link19(t)
    p = progress(t, T_SCAN19_0, T_SCAN19_1)
    ex, ey = learn_scene.draw_props(img, OX19, p, lin, lout, bend, grow, gold)
    scanning = T_SCAN19_0 <= t < T_SCAN19_1
    ImageDraw.Draw(img).rectangle([BOT19_X - 14, FEET_Y, BOT19_X + 14, FEET_Y + 1], fill=SHADOW)
    draw_bot(img, BOT19_X, FEET_Y, BotPose(look=1 if t >= T_SCAN19_1 else -1, bright=True, knob=1))
    if scanning:
        src_h = learn_scene.EASEL_H - 4
        row = ey + 2 + p * (src_h - 1)
        learn_scene.draw_scan(img, learn_scene.eye_xy(BOT19_X, -1), CARD19, p,
                              (ex + 2, ex + learn_scene.EASEL_W - 3, row))
    spr = sp.view("view-front") if t >= snap(T_PING) else sp.view("view-right")
    draw_hero(img, spr, HERO19_X)  # 默认接地影，和 s20_22 镜头 20 一致
    draw_viewfinder_track(img, t, [VFStop(LOOK_B, CARD19, VF_LEAD, weak=True)], t_end=snap(T_SHUI) - ONE)
    return shoot(img, CAM19, t)


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    return frame19(t) if t >= T_CUT19 else world_frame(t)


CUES: list[Cue] = [
    Cue(T_AI, "sfx_whoosh_in", -20),  # 「AI」平移
    Cue(T_ROLL0, "sfx_robot_roll", -20, dur=snap(T_BU) - T_ROLL0),
    Cue(T_TIAO - ONE, "sfx_knob", -12),  # 「调」旋钮转一格，镜头 17 重拍
    Cue(T_DA - ONE, "sfx_card_shuffle", -18, dur=0.48),  # 「大量」产品飞上墙
    Cue(T_GAO - ONE, "sfx_sparkle", -16),  # 「高」金框亮起
    Cue(T_ROLL2_0, "sfx_robot_roll", -22, dur=T_ROLL2_1 - T_ROLL2_0),
    Cue(T_LOOK18 - ONE, "sfx_shutter", -10),  # 「看」中档，镜头 18 重拍
    Cue(T_RANG - ONE, "sfx_pop", -20),  # 画板弹起
    Cue(T_SCAN18_0, "sfx_type", -18, dur=T_SCAN18_1 - T_SCAN18_0),  # 扫描打印
    Cue(T_LOOK19 - ONE, "sfx_shutter", -16),  # 「看」弱档
    Cue(T_SCAN19_0, "sfx_type", -18, dur=T_SCAN19_1 - T_SCAN19_0),
    Cue(T_PING - ONE, "sfx_flip", -12),  # 「平」虚线拉直，镜头 19 重拍
]
