# -*- coding: utf-8 -*-
"""镜头 6（39.90–45.70）：责备是最省力的解释。不需要思考，只需要一个对象。

接镜头 5 后段：同一组人物和 AI 圆点，落差和卡片撤掉，机位再推近一点。
"""
from __future__ import annotations

import numpy as np

import beats as B
import shot5 as S5
import void as VD
import widgets as W
from beats import F, on, within
from canvas import View, hex_rgb

T0, T1 = S5.T1, 45.70
GROUND = VD.GROUND
KUN = S5.KUN_B
NODE = S5.NODE_XY

# ---------------------------------------------------------------- 拍点
REPOKE = 40.38          # 责：图标收回再戳
ARMS = 41.30            # 省：抱臂
TAG = 41.78             # 解：「太笨」小牌拍上
LID = 42.95             # 它：半眯眼
THINK_IN = 43.35        # 需：思考泡
THINK_POP = 43.71       # 考：思考泡破掉
TARGET = 44.59          # 一：靶环
FINAL_POKE = 44.79      # 对：再戳一次

EVENTS = (T0, REPOKE, ARMS, TAG, LID, THINK_IN, THINK_POP, TARGET, FINAL_POKE)
TAG_RED = hex_rgb("#f04438")
CAM = (S5.CAM_B[0], S5.CAM_B[1] - 2, S5.CAM_B[2] * 1.15)   # 推近一点，kun 的背后篮球不出画


def _poke_offset(t: float) -> float:
    """图标戳一下的前后位移：戳的那一帧往里顶 2 格，前 4 帧先往回收 3 格。"""
    for hit in (REPOKE, FINAL_POKE):
        if F(hit) - 4 / B.FPS - 1e-6 <= t < F(hit):
            return -3.0
        if within(t, hit, 2):
            return 1.5
    return 0.0


def node_hit(t: float) -> bool:
    return within(t, REPOKE, 3) or within(t, FINAL_POKE, 3)


def _kun(t: float):
    p = B.hero().right
    if on(t, ARMS):
        p = B.IPF.crossed_arms(p)
    if on(t, LID):
        p = B.IPS.half_lid(p)
    return B.IPS.angry_brows(p)


def render(t: float) -> np.ndarray:
    v = View(VD.bg(), *CAM)
    hit = node_hit(t)
    VD.ai_node(v, *NODE, dx=2.0 if hit else 0.0)
    if on(t, TARGET):                                    # 靶环：两圈红环套在 AI 外面
        s = B.pop(t, TARGET)
        VD.ring(v, NODE[0] + (2.0 if hit else 0.0), NODE[1], 8.0 * s, VD.C["red"], 1.0)
        VD.ring(v, NODE[0] + (2.0 if hit else 0.0), NODE[1], 11.0 * s, VD.C["red"], 1.0)
    if on(t, TAG):                                       # 「太笨」小牌：拍在 AI 头顶
        s = B.pop(t, TAG, 2)
        tw, th = 15.0 * s, 7.0 * s
        tx, ty = NODE[0] - tw / 2, NODE[1] - 15 - th / 2 + (1 - s) * -4
        VD.box(v, tx, ty, tw, th, VD.C["paper"], TAG_RED, 0.75)
        if s > 0.9:
            import glyphs as G
            G.draw_cjk_line(v, "太笨", tx + 1.5, ty + 1.2, [TAG_RED, TAG_RED], 0.375)
        v.rect(NODE[0] - 0.5, ty + th, 1, 3, VD.C["out"])  # 小牌的绳子挂到 AI 头上
    fx, fy = S5.finger_at(T0)
    VD.finger(v, fx + _poke_offset(t), fy, 0.8)
    p = _kun(t)
    B.draw_stand(v, p, KUN, GROUND)
    W.draw_vein(v, *S5.vein_at(p, KUN), 1.0)
    hx, hy = B.head_top(p, KUN, GROUND)
    if on(t, THINK_IN) and not on(t, THINK_POP):         # 思考泡：三个点，然后啪地破掉
        s = B.pop(t, THINK_IN)
        bx, by = hx + 10, hy - 7
        VD.bubble(v, bx, by, 6, 4, (hx + 3, hy - 1), s)
        for k in range(3):
            VD.disc(v, bx - 2.5 + k * 2.5, by, 0.7 * s, VD.C["ink"])
    if within(t, THINK_POP, 4):                          # 破掉的碎片
        bx, by = hx + 10, hy - 7
        q = B.prog(t, F(THINK_POP), F(THINK_POP) + 4 / B.FPS)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1.4), (0, 1.4)):
            v.rect(bx + dx * (3 + 4 * q), by + dy * (2 + 3 * q), 1, 1, VD.C["ink"])
    return v.finish()
