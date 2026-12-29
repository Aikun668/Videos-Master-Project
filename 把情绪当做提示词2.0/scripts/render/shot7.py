# -*- coding: utf-8 -*-
"""镜头 7（45.70–64.60）：薛定谔的需求。看到输出之前不知道要什么，看到之后确定不是这个。

kun 侧身站在左边，右边地上一只纸箱。箱子打开前，每句旁白都有一个事件（问号、乱线、金星、闪烁、抖动）。
"""
from __future__ import annotations

import numpy as np

import beats as B
import void as VD
from beats import F, on, within
from canvas import View

T0, T1 = 45.70, 64.60
GROUND = VD.GROUND
KUN0, KUN1 = 44.0, 50.0             # 「看到」往前走两小步
BOX_X, BOX_W, BOX_H = 82.0, 22.0, 16.0

# ---------------------------------------------------------------- 拍点
BOX_DROP = (46.41, 47.57)           # 一件 … 事：纸箱从上方落下，「事」落地
QMARK = 48.51                       # 很
FACE_FRONT = 49.19                  # 你：转正面
SCRIBBLE_IN = 49.59                 # 自：思考泡（乱线）
SCRIBBLE_STEPS = (50.35, 50.55, 50.63, 50.83)   # 都 / 有 / 想 / 明：乱线变样
SCRIBBLE_SHAKE = 50.95              # 白：泡抖一下
FACE_RIGHT = 51.39                  # 却：转回朝右，泡收起
STAR_EYES = 51.67                   # 期
GOLD_STAR = 52.55                   # 完
STAR_HOP = 52.95                    # 答
BOX_WOBBLE = 54.13                  # 这
FLICKER = (54.85, 55.61)            # 薛 … 需：勾叉来回闪
STAR_GONE = 56.72                   # 看
STEP = (56.72, 57.16)               # 看到：往前走两步
BOX_JIGGLE = (57.32, 57.80)         # 出 / 前：箱子咯噔抖
SCRIBBLE2_IN = 58.24                # 你：思考泡又冒出来
SCRIBBLE2_STEPS = (58.64, 59.20)    # 不 / 想
SCRIBBLE2_Q = 59.48                 # 什：换成问号
LID_OFF = 60.61                     # 到：箱盖飞走
CARD_UP = 60.81                     # 输：卡片升起
SHOCK = 61.49                       # 后：瞪眼
BROW = 62.45                        # 确：压眉
STAMP = 62.61                       # 定：红叉
SHAKE_HEAD = 63.25                  # 不：摇头
CARD_DOWN = 63.61                   # 要：卡片掉回箱里
LID_BACK = 63.77                    # 的：箱盖落回

EVENTS = (T0, *BOX_DROP, QMARK, FACE_FRONT, SCRIBBLE_IN, *SCRIBBLE_STEPS, SCRIBBLE_SHAKE, FACE_RIGHT,
          STAR_EYES, GOLD_STAR, STAR_HOP, BOX_WOBBLE, *FLICKER, STAR_GONE, *STEP, *BOX_JIGGLE,
          SCRIBBLE2_IN, *SCRIBBLE2_STEPS, SCRIBBLE2_Q, LID_OFF, CARD_UP, SHOCK, BROW, STAMP,
          SHAKE_HEAD, CARD_DOWN, LID_BACK)
CAM = (70.0, 46.0, 1.3)
FLICK_STEP = 0.12


def kun_x(t: float) -> float:
    return KUN0 + (KUN1 - KUN0) * B.prog(t, F(STEP[0]), F(STEP[1]) + 0.18)


def _kun(t: float):
    h = B.hero()
    if on(t, STEP[0]) and not on(t, STEP[1] + 0.18):
        return B.IPS.cycle(h.walk_r, t - F(STEP[0]), 0.12)
    front = on(t, FACE_FRONT) and not on(t, FACE_RIGHT)
    if front:
        return h.front
    p = h.right
    if within(t, SHAKE_HEAD, 4) or within(t, SHAKE_HEAD + 8 / B.FPS, 4):
        p = h.turn_r[1]                       # 摇头：在侧面和斜面之间来回两次
    if on(t, STAR_EYES) and not on(t, STAR_GONE):
        return B.IPS.star_eyes(p)
    if on(t, SHOCK) and not on(t, BROW):
        return B.IPF.shocked(p)
    if on(t, BROW):
        return B.IPS.angry_brows(p)
    return p


def _box_motion(t: float) -> tuple[float, float]:
    """(纵向位移, 横向抖动)。落下 → 「这」晃一下 → 「出」「前」咯噔两下。"""
    if not on(t, BOX_DROP[0]):
        return -200.0, 0.0
    p = B.prog(t, F(BOX_DROP[0]), F(BOX_DROP[1]))
    dy = -60 * (1 - p) ** 2
    if within(t, BOX_DROP[1], 3):
        dy = 1.0
    shake = 0.0
    if within(t, BOX_WOBBLE, 6):
        shake = (1.0, -1.0, 1.0, -1.0, 0.5, 0.0)[round((t - F(BOX_WOBBLE)) * B.FPS)]
    for j in BOX_JIGGLE:
        if within(t, j, 3):
            dy = -1.5
    return dy, shake


CARD_RISE, CARD_H = 9.0, 10.0       # 卡片最多露出 9 格，底边始终藏在箱口里


def _lid(t: float) -> tuple[float, float, int]:
    """箱盖：(上移, 右移, 翻转档)。「到」翻着飞出画面上方，「的」从画面上方掉回来盖上。"""
    if not on(t, LID_OFF):
        return 0.0, 0.0, 0
    if on(t, LID_BACK):
        p = B.prog(t, F(LID_BACK), F(LID_BACK) + 5 / B.FPS)
        return -50 * (1 - p) ** 2, 0.0, 0
    p = B.ease_out(B.prog(t, F(LID_OFF), F(LID_OFF) + 0.35))
    return -70 * p, 25 * p, 1


def _card(t: float) -> float:
    """卡片露出箱口的高度：0 = 在箱里。「输」升起，「要」掉回去。"""
    if not on(t, CARD_UP):
        return 0.0
    if on(t, CARD_DOWN):
        return CARD_RISE * (1 - B.prog(t, F(CARD_DOWN), F(CARD_DOWN) + 4 / B.FPS))
    return CARD_RISE * B.ease_out(B.prog(t, F(CARD_UP), F(CARD_UP) + 0.25))


def _face_symbol(t: float):
    """箱面符号：问号；「薛定谔」时在勾和叉之间来回闪。"""
    if not on(t, QMARK):
        return None, None
    if on(t, FLICKER[0]) and not on(t, FLICKER[1]):
        k = int((t - F(FLICKER[0])) / FLICK_STEP)
        return (VD.CHECK, VD.C["green"]) if k % 2 == 0 else (VD.CROSS, VD.C["red"])
    if on(t, LID_OFF) and not on(t, LID_BACK):
        return None, None
    return VD.QMARK, VD.C["ink"]


def _thought(v: View, t: float, hx: float, hy: float) -> None:
    for t_in, t_out, steps, q_at in ((SCRIBBLE_IN, FACE_RIGHT, SCRIBBLE_STEPS, None),
                                    (SCRIBBLE2_IN, LID_OFF, SCRIBBLE2_STEPS, SCRIBBLE2_Q)):
        if not on(t, t_in) or on(t, t_out):
            continue
        s = B.pop(t, t_in)
        shake = 1.0 if within(t, SCRIBBLE_SHAKE, 4) and t_in == SCRIBBLE_IN else 0.0
        bx, by = hx + 12 + shake * (1 if int(t * B.FPS) % 2 else -1), hy - 9
        VD.bubble(v, bx, by, 8, 5.5, (hx + 4, hy - 1), s)
        if s < 0.7:
            continue
        if q_at is not None and on(t, q_at):
            VD.symbol(v, VD.QMARK, VD.C["ink"], bx, by, 0.9)
        else:
            VD.scribble(v, bx, by, seed=7 + B.count(t, steps) + (10 if t_in == SCRIBBLE2_IN else 0))


def render(t: float) -> np.ndarray:
    v = View(VD.bg(), *CAM)
    dy, shake = _box_motion(t)
    if dy > -100:
        VD.shadow(v, BOX_X + BOX_W / 2, GROUND, BOX_W + 2, 0.18 * (1 - min(1.0, -dy / 60)))
    elif on(t, 46.17):                                     # 「还有」：先只看到地上的影子
        VD.shadow(v, BOX_X + BOX_W / 2, GROUND, 6, 0.12)
    card = _card(t)
    if card > 0:                                          # 卡片画在箱子下层：从箱口里升起
        top = GROUND - BOX_H + dy - card + 1
        VD.output_card(v, BOX_X + 3, top, BOX_W - 6, CARD_H)
        if on(t, STAMP) and not on(t, CARD_DOWN):
            s = 1.6 - 0.6 * B.pop(t, STAMP, 3)
            VD.symbol(v, VD.CROSS, VD.C["red"], BOX_X + BOX_W / 2, top + 4.5, s * 1.2)
    if dy > -100:
        lid_dy, lid_dx, rot = _lid(t)
        VD.cardboard_box(v, BOX_X, GROUND, BOX_W, BOX_H, dy, lid_dy, lid_dx, rot, shake)
        sym, col = _face_symbol(t)
        if sym is not None:
            VD.symbol(v, sym, col, BOX_X + BOX_W / 2 + shake, GROUND - BOX_H / 2 + dy + 1,
                      1.0 if sym is not VD.QMARK else B.pop(t, QMARK) * 1.0)
    if on(t, GOLD_STAR) and not on(t, STAR_GONE):         # 金星：完美的答案
        hop = -2.0 if within(t, STAR_HOP, 4) else 0.0
        VD.symbol(v, VD.STAR, VD.C["gold_d"], BOX_X + BOX_W / 2, GROUND - BOX_H - 9 + hop,
                  1.1 * B.pop(t, GOLD_STAR))
    x = kun_x(t)
    p = _kun(t)
    B.draw_stand(v, p, x, GROUND)
    hx, hy = B.head_top(p, x, GROUND)
    _thought(v, t, hx, hy)
    return v.finish()
