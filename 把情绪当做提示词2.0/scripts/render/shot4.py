# -*- coding: utf-8 -*-
"""镜头 4（16.89–27.30）：第二天回到电脑前，冷静下来把问题拆开，发现没那么难。

拍点全部取自逐字时间，见 分镜/动态分镜.md 镜头 4 的「旁白拍点」。
"""
from __future__ import annotations

import numpy as np

import actor as K
import beats as B
import chat as CH
import glyphs as G
import shots123 as SH
import study as S
import void as VD
import widgets as W
from actor import Hands, Pose
from beats import F, on, within
from canvas import View, hex_rgb

T0, T1 = SH.END, 27.30

# ---------------------------------------------------------------- 拍点
SLEEP = 17.35                                   # 可：屏幕休眠、闭眼
DAY = 17.63                                     # 第：换白天
WALK_IN, HOP, SIT, SCREEN_ON = 18.31, 18.79, 18.95, 19.15   # 重 / 坐 / 回 / 电
BREATH_IN, BREATH_OUT, CALM = 20.30, 20.58, 20.86           # 人 / 冷 / 静
PUSH_IN = 21.42                                 # 把：推近，消息缩成一块
SPLITS = (21.90, 22.06, 22.14, 22.54)           # 一 / 个 / 个 / 开：拆出一张卡
CRACK = 22.34                                   # 拆：块上裂开
WIDE_EYE = 23.26                                # 发现：瞪眼 8 帧
MEM_IN = 23.54                                  # 昨：回忆泡
MEM_BUMPS = (23.94, 24.26)                      # 死 / 磕：撞两下
MEM_FF = (24.70, 24.82, 24.90, 24.98)           # 几 / 个 / 小 / 时：时钟快进
MEM_BLOCK = 25.10                               # 的：泡里换成问题块
CHECKS = (25.86, 26.02, 26.18, 26.62)           # 好 / 像 / 也 / 难：勾一张卡
MEM_SHRINK = 26.30                              # 没：泡里问题缩成小点
RELIEF = 26.62                                  # 难：松口气，泡收起

EVENTS = (T0, SLEEP, DAY, WALK_IN, HOP, SIT, SCREEN_ON, BREATH_IN, BREATH_OUT, CALM, PUSH_IN, *SPLITS,
          CRACK, WIDE_EYE, MEM_IN, *MEM_BUMPS, *MEM_FF, MEM_BLOCK, *CHECKS, MEM_SHRINK, RELIEF)

MEM_CLOCK = ("21:30", "23:10", "00:40", "01:55", "02:47")
CHAIR_X = 33.0                                  # 椅面中线：站姿 kun 的落脚处
WALK_X0 = -6.0

# 镜头 3 结束时屏幕上的 8 条消息（三条气话 + 快进加的五条），白天保持原样
NIGHT_MSGS = tuple(SH.SHOT3_BASE) + tuple(SH.FF_MSGS)

CARD = hex_rgb("#fbf7ef")
CARD_LINE = hex_rgb("#c7756a")
CARD_DONE = hex_rgb("#5fae6e")
BLOCK = hex_rgb("#f6d5cf")


def _cam(t: float) -> SH.Camera:
    """全景 → 「把」推近到人物加屏幕的中景（0.3 秒 ease-out）。"""
    wide, near = SH.CAM[3], SH.Camera(68.0, 47.0, 1.5)
    p = B.ease_out(B.prog(t, F(PUSH_IN), F(PUSH_IN) + 0.3))
    return SH.Camera(wide.cx + (near.cx - wide.cx) * p, wide.cy + (near.cy - wide.cy) * p,
                     wide.z + (near.z - wide.z) * p)


def is_day(t: float) -> bool:
    return on(t, DAY)


def seated(t: float) -> bool:
    return not is_day(t) or on(t, SIT)


# ---------------------------------------------------------------- 打字：每一次拆卡、打勾都配一次落键
KEYS = tuple(SPLITS) + tuple(CHECKS)


def _hands(t: float) -> Hands:
    # 「难」那一下也要落键：最后一键按完 2 帧后才放下手
    if not is_day(t) or not on(t, SPLITS[0]) or (on(t, RELIEF) and not within(t, RELIEF, 2)):
        return Hands.REST
    if any(within(t, k, 2) for k in KEYS):
        return Hands.KEY_DOWN
    if any(F(k) - 2 / B.FPS - 1e-6 <= t < F(k) for k in KEYS):
        return Hands.KEY_UP
    return Hands.KEY_DOWN if on(t, SPLITS[0]) and not on(t, WIDE_EYE) else Hands.REST


def seated_pose(t: float) -> Pose:
    if not is_day(t):                      # 夜里的收尾：接镜头 3 最后一帧，「可」闭眼
        base = SH.pose3(T0 - 1 / B.FPS)
        mood = "blink" if on(t, SLEEP) else base.mood
        return Pose(mood=mood, dx=0, dy=base.dy, hands=Hands.REST, vein=0.0 if on(t, SLEEP) else base.vein)
    mood = "normal"
    if within(t, BREATH_IN, round((BREATH_OUT - BREATH_IN) * B.FPS) + 8):
        mood = "blink"
    if within(t, WIDE_EYE, 10):
        mood = "wide"
    if on(t, RELIEF):
        mood = "blink"
    return Pose(mood=mood, dx=0, dy=0, hands=_hands(t), vein=0.0)


# ---------------------------------------------------------------- 屏幕
def _night_screen(t: float) -> CH.ScreenState:
    return CH.ScreenState("02:47", list(NIGHT_MSGS), 0.0, (t % 1.0) < 0.5)


def screen_state(t: float) -> CH.ScreenState | None:
    """None = 屏幕休眠（深灰）。"""
    if not is_day(t):
        return None if on(t, SLEEP) else _night_screen(t)
    if not on(t, SCREEN_ON):
        return None
    return CH.ScreenState("09:12", list(NIGHT_MSGS), 0.0, (t % 1.0) < 0.5)


def splits_done(t: float) -> int:
    return B.count(t, SPLITS)


def checks_done(t: float) -> int:
    return B.count(t, CHECKS)


def draw_problem(v: View, t: float) -> None:
    """「把」起：聊天区盖上一整块问题；每拆出一张卡，块就矮一截；「拆」出一道裂纹。"""
    if not on(t, PUSH_IN):
        return
    sx0, sy0, sx1, sy1 = CH.SX0, CH.CHAT_Y0, CH.SX1, CH.CHAT_Y1
    v.rect(sx0, sy0, sx1 - sx0, sy1 - sy0, CH.U["bg"])
    n = splits_done(t)
    # 左边是剩下的问题块，右边一列是拆出来的小卡
    bx0, bw = sx0 + 2, 18.0
    bh = max(0.0, 14.0 * (1 - n / len(SPLITS)))
    if bh > 0.1:
        by0 = sy1 - 1 - bh
        VD.box(v, bx0, by0, bw, bh, BLOCK, CH.U["red"], 0.5)
        for k in range(int(bh // 2)):
            v.rect(bx0 + 2, by0 + 1.5 + k * 2, bw - 4 - (k % 3) * 2, 0.75, CH.U["red_ink"])
        if on(t, CRACK):                               # 裂纹：一条折线
            for i, (x, y) in enumerate(((7, 0), (8, 2), (6.5, 4), (8, 6))):
                if y < bh:
                    v.rect(bx0 + x, by0 + y, 1, 2, CH.U["ink"])
    for i in range(n):
        cy = sy0 + 1 + i * 4
        cx = sx1 - 17
        done = i < checks_done(t)
        VD.box(v, cx, cy, 15, 3.2, CARD, CARD_DONE if done else CARD_LINE, 0.5)
        v.rect(cx + 1.5, cy + 1.2, 8 - (i % 2) * 2, 0.75, CH.U["red_ink"] if not done else CARD_DONE)
        if done:
            VD.symbol(v, VD.CHECK, CARD_DONE, cx + 12.5, cy + 1.6, 0.4)
        if within(t, SPLITS[i], 2):                    # 刚拆出来的一帧：卡片白光一下
            v.rect(cx, cy, 15, 3.2, CH.U["white"], 0.6)


def draw_screen(v: View, t: float) -> None:
    s = screen_state(t)
    if s is None:
        x0, y0, x1, y1 = S.SCREEN
        v.rect(x0, y0, x1 - x0, y1 - y0, hex_rgb("#3a3f4a"))
        return
    CH.draw_screen(v, s, t)
    if is_day(t):
        draw_problem(v, t)


# ---------------------------------------------------------------- 回忆泡
def draw_memory(v: View, t: float, head: tuple[float, float]) -> None:
    if not on(t, MEM_IN) or on(t, RELIEF):
        return
    scale = B.pop(t, MEM_IN)
    bump = 1.0 if any(within(t, b, 2) for b in MEM_BUMPS) else 0.0
    cx, cy = head[0] + 17, head[1] - 10 + bump
    VD.bubble(v, cx, cy, 11 * (1 + 0.08 * bump), 7.5, (head[0] + 3, head[1] - 1), scale)
    if scale < 0.6:
        return
    inner = VD.C["night"]
    VD.box(v, cx - 8, cy - 5, 16, 10, inner, VD.C["out"], 0.5)
    if on(t, MEM_SHRINK):                              # 「没」：问题缩成一个小点
        VD.disc(v, cx, cy, 0.8, CH.U["red"])
        return
    if on(t, MEM_BLOCK):                               # 「的事」：换成那一整块问题
        VD.box(v, cx - 5, cy - 3, 10, 6, BLOCK, CH.U["red"], 0.5)
        for k in range(2):
            v.rect(cx - 3.5, cy - 1.5 + k * 2, 6 - k * 2, 0.75, CH.U["red_ink"])
        return
    k = B.count(t, MEM_FF)
    G.draw_small(v, MEM_CLOCK[k], cx - 3.5, cy - 4, VD.C["grey_l"], 0.4)
    v.rect(cx - 6, cy + 2.5, 12, 1, VD.C["desk"])        # 夜里的桌子
    VD.box(v, cx - 2.5, cy - 1.5, 5, 3.5, VD.C["screen"], VD.C["out"], 0.4)
    v.rect(cx - 1.5, cy - 0.5, 3, 0.6, CH.U["red"])


# ---------------------------------------------------------------- 一帧
def render(t: float) -> np.ndarray:
    cam = _cam(t)
    dark = 0.56 if not is_day(t) else 0.0
    dim = dark * 0.6
    v = View(S.bg(dark) if not is_day(t) else S.bg_daylight(), cam.cx, cam.cy, cam.z)
    if not is_day(t):
        lit, anger = SH.far_windows(T0 - 1 / B.FPS)
        W.draw_far_windows(v, S.FAR_WINDOWS, lit, anger)
    else:
        W.draw_steam(v, S.MUG_X + 1.5, 56.5, t)
    draw_screen(v, t)
    K.draw_ke(v, is_day(t) and within(t, 22.70, 2), dim)
    if seated(t):
        pose = seated_pose(t)
        K.draw_kun(v, pose, dim)
        head = (S.KUN_X + 16, S.KUN_Y + 5 + pose.dy)
        if not is_day(t):                                    # 接镜头 3：头顶的烟继续往上散
            W.draw_smoke(v, head[0], head[1], F(SH.SMOKE_AT), t)
        if is_day(t) and within(t, BREATH_OUT, 10):          # 「冷」：呼出一团白气
            p = B.prog(t, F(BREATH_OUT), F(BREATH_OUT) + 10 / B.FPS)
            VD.disc(v, S.KUN_X + 31 + p * 3, S.KUN_Y + 18 - p, 1.2 + p, hex_rgb("#ffffff"))
        if on(t, RELIEF):
            p = B.prog(t, F(RELIEF), F(RELIEF) + 0.4)
            VD.disc(v, S.KUN_X + 31 + p * 3, S.KUN_Y + 18 - p, 1.0 + p * 1.5, hex_rgb("#ffffff"))
        if within(t, WIDE_EYE, 10):                          # 「发现」：头顶冒一个「!」
            VD.symbol(v, VD.EXCL, VD.C["red"], head[0] + 6, head[1] - 4, 0.7 * B.pop(t, WIDE_EYE, 2))
        draw_memory(v, t, head)
    else:
        _draw_walk_in(v, t)
    return v.finish()


def _draw_walk_in(v: View, t: float) -> None:
    """白天：「重」从左边走进来，「坐」跳上椅子，「回」落座（落座那一帧换成坐姿）。"""
    if not on(t, WALK_IN):
        return
    h = B.hero()
    ground = S.FLOOR_Y
    if not on(t, HOP):
        x = WALK_X0 + (CHAIR_X - WALK_X0) * B.prog(t, F(WALK_IN), F(HOP))
        pose = B.IPS.cycle(h.walk_r, t - F(WALK_IN), 0.18)
        B.draw_stand(v, pose, x, ground)
        return
    p = B.prog(t, F(HOP), F(SIT))
    lift = 6 * 4 * p * (1 - p)
    y = ground + (S.SEAT_Y - ground) * p - lift
    B.draw_stand(v, h.right, CHAIR_X, y)
