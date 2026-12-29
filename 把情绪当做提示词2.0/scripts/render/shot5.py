# -*- coding: utf-8 -*-
"""镜头 5（27.30–39.90）：那昨晚到底发生了什么 → 回头看，找到细节 → 落差 → 先责备对方。

前段（27.30–33.44）：kun 正面站在左边，墙上弹出「昨晚」的小画。
后段（33.44 起硬切）：kun 侧身朝右，AI 圆点浮在右边，中间是输出卡和预期虚线框。
"""
from __future__ import annotations

import numpy as np

import beats as B
import void as VD
import widgets as W
from beats import F, on, within
from canvas import View

T0, T1 = 27.30, 39.90
CUT_B = 33.44                                    # 当：硬切到后段
GROUND = VD.GROUND

# ---------------------------------------------------------------- 拍点
FRAME_IN = 28.14                                 # 昨
QMARK_IN = 28.74                                 # 到
LOOK_L, LOOK_R = 29.06, 29.54                    # 发 / 什
TURN = 30.74                                     # 回：转身朝右
PUSH = 31.78                                     # 发：推向小画
RING = (32.02, 32.54)                            # 一 … 节：红圈一笔画完
NODE_BLINK = 33.68                               # AI
CARD_OUT = 34.16                                 # 输
EXPECT = 34.68                                   # 预
GAP = 35.32                                      # 落
EXCL_IN = 36.36                                  # 反
LENS_IN = 37.56                                  # 找
LENS_OUT = 38.32                                 # 而
BLAME = 38.80                                    # 责：压眉，图标出现
POKE = 39.20                                     # 对：戳中

KUN_A = 50.0                                     # 前段 kun 的脚位
FRAME_XY = (92.0, 36.0)                          # 墙上小画中心
KUN_B = 34.0                                     # 后段 kun 的脚位
NODE_XY = (112.0, 42.0)                          # AI 圆点中心
CARD_XY = (66.0, 46.0)                           # 输出卡落点左上角
CAM_B = (74.0, 45.0, 1.2)                        # 后段机位（镜头 6 在此基础上再推近）

EVENTS = (T0, FRAME_IN, QMARK_IN, LOOK_L, LOOK_R, TURN, PUSH, *RING, CUT_B, NODE_BLINK, CARD_OUT,
          EXPECT, GAP, EXCL_IN, LENS_IN, LENS_OUT, BLAME, POKE)


def _cam(t: float):
    """前段：「发现」推近小画；后段固定中景。"""
    if t < F(CUT_B):
        # 推近后画面高 56 格：小画（y 27–45）和 kun 的脚（y 70）都留在画里
        p = B.ease_out(B.prog(t, F(PUSH), F(PUSH) + 0.4))
        return 74 + (78 - 74) * p, 45 + (48 - 45) * p, 1.15 + 0.45 * p
    return CAM_B


def vein_at(p, foot_x: float) -> tuple[float, float]:
    """青筋放在头顶右上角的空处（坐姿镜头里同样放在头顶外侧，不压脸）。"""
    hx, hy = B.head_top(p, foot_x, GROUND)
    return hx + 7.5, hy + 1.0


def finger_at(t: float) -> tuple[float, float]:
    """指向图标：「责」在 kun 胸前出现，「对」飞到 AI 圆点左边，指尖碰到圆点。"""
    x0, y0 = KUN_B + 13, 58.0
    x1, y1 = NODE_XY[0] - 11.5, NODE_XY[1]
    p = B.ease_out(B.prog(t, F(BLAME) + 0.25, F(POKE)))
    return x0 + (x1 - x0) * p, y0 + (y1 - y0) * p


# ---------------------------------------------------------------- 前段：追问 + 回头看
def _kun_a(t: float):
    """kun 是旁白里的「你」，不是说话的人，不对口型。"""
    h = B.hero()
    if on(t, TURN):
        frames = h.turn_r
        k = min(len(frames) - 1, int((t - F(TURN)) / 0.12))
        return frames[k], "right"
    mood = "left" if on(t, LOOK_L) and not on(t, LOOK_R) else "right" if on(t, LOOK_R) else "normal"
    return B.face(h.front, mood), "front"


def _draw_a(v: View, t: float) -> None:
    VD.memory_frame(v, *FRAME_XY, scale=B.pop(t, FRAME_IN))
    if on(t, RING[0]):
        frac = B.prog(t, F(RING[0]), F(RING[1]))
        VD.ring(v, FRAME_XY[0] + 3.5, FRAME_XY[1] - 0.5, 5.5, VD.C["red"], 1.0, frac)
    p, _ = _kun_a(t)
    B.draw_stand(v, p, KUN_A, GROUND)
    if on(t, QMARK_IN) and not on(t, TURN):
        hx, hy = B.head_top(p, KUN_A, GROUND)
        VD.symbol(v, VD.QMARK, VD.C["red"], hx + 6, hy - 4, 0.7 * B.pop(t, QMARK_IN))


# ---------------------------------------------------------------- 后段：落差 → 责备
def gap_state(t: float) -> tuple[float, float, float]:
    """(输出卡出现进度, 预期框出现进度, 落差涂红进度)"""
    card = B.ease_out(B.prog(t, F(CARD_OUT), F(CARD_OUT) + 0.25))
    exp = B.pop(t, EXPECT)
    gap = B.pop(t, GAP)
    return card, exp, gap


def _kun_b(t: float):
    return B.face(B.hero().right, "angry" if on(t, BLAME) else "normal")


def _draw_b(v: View, t: float) -> None:
    poke = within(t, POKE, 4)
    VD.ai_node(v, *NODE_XY, blink=within(t, NODE_BLINK, 3), dx=2.0 if poke else 0.0)
    card, exp, gap = gap_state(t)
    cw, ch = 14.0, 8.0                              # 输出卡
    ex_h = 16.0                                     # 预期框比输出卡高一截
    cx, cy = CARD_XY
    if card > 0:
        sx = NODE_XY[0] - 6 + (cx - (NODE_XY[0] - 6)) * card
        VD.output_card(v, sx, cy + ex_h - ch, cw, ch)
    if exp > 0.05:
        VD.dashed_rect(v, cx - 1, cy - 1 + (1 - exp) * 4, cw + 2, ex_h + 2, VD.C["ink"])
        # 三个小点从框连到 kun 头上：这是 kun 心里的「预期」
        p = _kun_b(t)
        hx, hy = B.head_top(p, KUN_B, GROUND)
        for k in range(3):
            q = (k + 1) / 4
            VD.disc(v, hx + 5 + (cx - 1 - hx - 5) * q, hy + 2 + (cy + 4 - hy - 2) * q, 0.6, VD.C["ink"])
    if gap > 0.05:
        gx, gy, gw, gh = cx, cy, cw, ex_h - ch
        for k in range(int(gw + gh)):               # 红色斜线填充落差
            for j in range(int(gh)):
                if (k - j) % 3 == 0 and 0 <= k - j < gw:
                    v.rect(gx + k - j, gy + j, 0.75, 0.75, VD.C["red"], gap)
        # 尺寸线：红色竖线 + 两头横杠
        lx = cx + cw + 3
        v.rect(lx, gy, 0.75, gh, VD.C["red"])
        v.rect(lx - 1, gy, 2.75, 0.75, VD.C["red"])
        v.rect(lx - 1, gy + gh - 0.75, 2.75, 0.75, VD.C["red"])
    if on(t, LENS_IN) and not on(t, LENS_OUT):      # 虚线放大镜：本该去找原因
        lx, ly = cx + cw / 2, cy + (ex_h - ch) / 2
        VD.ring(v, lx, ly, 4.0 * B.pop(t, LENS_IN), VD.C["grey_d"], 0.75, 0.75)
        v.rect(lx + 3, ly + 3, 3, 0.75, VD.C["grey_d"])
    p = _kun_b(t)
    B.draw_stand(v, p, KUN_B, GROUND)
    hx, hy = B.head_top(p, KUN_B, GROUND)
    if on(t, EXCL_IN) and not on(t, BLAME):
        VD.symbol(v, VD.EXCL, VD.C["red"], hx + 6, hy - 4, 0.8 * B.pop(t, EXCL_IN))
    if on(t, BLAME):
        W.draw_vein(v, *vein_at(p, KUN_B), 1.0)
        VD.finger(v, *finger_at(t), 0.8 * B.pop(t, BLAME))


def render(t: float) -> np.ndarray:
    cx, cy, z = _cam(t)
    v = View(VD.bg(), cx, cy, z)
    (_draw_a if t < F(CUT_B) else _draw_b)(v, t)
    return v.finish()
