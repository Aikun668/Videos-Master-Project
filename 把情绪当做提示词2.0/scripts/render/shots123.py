# -*- coding: utf-8 -*-
"""镜头 1–3（0–16.29s）的时间轴：每个时刻的镜头、夜色、kun 姿态、屏幕内容。

时间全部来自 transcripts/逐字时间.json（全局秒）。卡点用 F() 取到该字起音所在的那一帧，
动作关键帧和后面的音效都落在同一帧上。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import actor as K
import chat as CH
import study as S
import widgets as W
from actor import Hands, Pose
from canvas import View, ease_out, prog

FPS = 30
# 镜头 3 原来切到 16.29，「呛」(16.25) 离切点只剩 1 帧。现在切点挪进「呛」后的停顿里。
CUT_2, CUT_3, END = 4.36, 9.20, 16.89
ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "transcripts" / "逐字时间.json").read_text(encoding="utf-8"))


def F(t: float) -> float:
    """这个时刻所在的那一帧（向下取整），卡点就落在这一帧。"""
    return math.floor(t * FPS + 1e-6) / FPS


def on(t: float, t0: float) -> bool:
    return t + 1e-6 >= F(t0)


@dataclass(frozen=True)
class Camera:
    cx: float
    cy: float
    z: float


CAM = {1: Camera(75.5, 47.0, 1.5), 2: Camera(67.5, 46.0, 1.9), 3: Camera(68.0, 45.0, 1.0)}


def shot_of(t: float) -> int:
    return 1 if t < F(CUT_2) else 2 if t < F(CUT_3) else 3


# ---------------------------------------------------------------- 屏幕内容
OLD = (CH.Msg("ai", "bars", (18, 11)), CH.Msg("me", "bars", (14,)),
       CH.Msg("ai", "bars", (20, 15, 8)))
SHOT1 = OLD + (CH.Msg("me", "bulb", t_in=F(1.76)),
               CH.Msg("ai", "bars", (22,), t_in=F(2.48)),
               CH.Msg("ai", "bars", (17,), t_in=F(2.88)))
# 三条气话占同一个位置：新的一条砸下来时把上一条盖掉，不叠在一起
ANGRY = (
    CH.Msg("me", "angry", lines=("你到底有没有", "理解我说的话？"), keys=("到底",),
           t_in=F(5.24), t_out=F(7.16)),
    CH.Msg("me", "angry", lines=("说了多少遍了？",), keys=("多少遍",), t_in=F(7.16), t_out=F(8.12)),
    CH.Msg("me", "angry", lines=("谁让你", "这么做的！"), keys=("谁让你",), t_in=F(8.12)),
)
AI_TYPING = ((F(6.30), F(7.16)), (F(7.70), F(8.12)))   # 两次「AI 正在输入」，都被下一句气话打断
# ---------------------------------------------------------------- 镜头 3 拍点（逐字时间）
# 「这些话」点名刚才三条气话；「很多人」对面窗冒怒气；「聊了一整晚」五个字各快进一格；
# 「问题没解决」灯泡暗着闪一下就灭；「气得够呛」头顶冒烟，「呛」咳一下。
CALL_OUT = (10.12, 10.32, 10.52)                       # 这 / 些 / 话
ANGER_AT = (11.12, 11.40, 11.72)                       # 很 / 人 / 说
ANGER_OFF = 12.60
FF_STEPS = (12.89, 13.13, 13.25, 13.37, 13.53)         # 聊 / 了 / 一 / 整 / 晚
FF_CLOCK = ("21:30", "22:40", "23:50", "01:15", "02:05", "02:47")
BULB_IN, BULB_FLASH, BULB_OUT = 13.97, 14.45, 14.57    # 问 / 解 / 决
BULB_FLASH_FRAMES = 3
VEIN_BACK, SMOKE_AT, COUGH_AT = 15.69, 15.89, 16.25    # 气 / 得 / 呛
COUGH_FRAMES = 6

# 三条气话在镜头 3 里缩成红边消息，留在最下面；快进每一格往上加一条。
SHOT3_BASE = (CH.Msg("me", "red", (20,), flash=(F(CALL_OUT[0]),)),
              CH.Msg("me", "red", (14,), flash=(F(CALL_OUT[1]),)),
              CH.Msg("me", "red", (16,), flash=(F(CALL_OUT[2]),)))
FF_MSGS = (CH.Msg("ai", "bars", (16,)), CH.Msg("me", "red", (22, 14)),
           CH.Msg("me", "red", (18,)), CH.Msg("ai", "bars", (12,)), CH.Msg("me", "red", (24,)))


SEND_KEY = round(F(1.76) * FPS)
TYPING_END = round(F(2.00) * FPS)
KEY_STROKES = (*range(round(F(0.08) * FPS), SEND_KEY - 3, 6), SEND_KEY, TYPING_END - 3)
KEY_HOLD_FRAMES = 2


def typed_len(t: float) -> float:
    """输入框的字条与实际近手落键次数一致，发送时清空。"""
    frame = round(F(t) * FPS)
    if frame < SEND_KEY:
        return 3.0 * sum(hit <= frame for hit in KEY_STROKES)
    return 0.0


def ff_step(t: float) -> int:
    """快进走到第几格：0 = 还没开始（21:30），5 = 走完（02:47）。"""
    return sum(on(t, s) for s in FF_STEPS)


def screen3(t: float, blink_on: bool) -> CH.ScreenState:
    k = ff_step(t)
    msgs = list(SHOT3_BASE) + [CH.Msg(m.who, m.kind, m.bars, t_in=F(FF_STEPS[i]))
                               for i, m in enumerate(FF_MSGS[:k])]
    return CH.ScreenState(FF_CLOCK[k], msgs, 0.0, blink_on)


def screen(t: float) -> CH.ScreenState:
    blink_on = (t % 1.0) < 0.5
    if shot_of(t) == 3:
        return screen3(t, blink_on)
    msgs = list(SHOT1 + ANGRY) if t >= F(CUT_2) else list(SHOT1)
    ai_typing = any(a - 1e-6 <= t < b - 1e-6 for a, b in AI_TYPING)
    return CH.ScreenState("21:30", msgs, typed_len(t), blink_on, ai_typing)


# ---------------------------------------------------------------- kun 姿态
HITS = (5.24, 7.16, 8.12)
VEIN_STEPS = ((4.00, 0.75), (5.24, 1.0), (7.16, 1.25), (8.12, 1.5))


def pop(t: float, t0: float, size: float) -> float:
    """图标出现的第一帧大一档，下一帧回到正常大小（干脆，无回弹）。"""
    return size + 0.25 if t < F(t0) + 1 / FPS - 1e-6 else size


def vein_size(t: float) -> float:
    size = 0.0
    for t0, s in VEIN_STEPS:
        if on(t, t0):
            size = pop(t, t0, s)
    return size


def blink(t: float, *starts: float, frames: int = 2) -> bool:
    return any(F(s) - 1e-6 <= t < F(s) + frames / FPS - 1e-6 for s in starts)


def _typing_pose(t: float) -> Hands:
    frame = round(F(t) * FPS)
    if frame >= TYPING_END:
        return Hands.REST
    if any(hit <= frame < hit + KEY_HOLD_FRAMES for hit in KEY_STROKES):
        return Hands.KEY_DOWN
    return Hands.KEY_UP


def pose1(t: float) -> Pose:
    mood = "angry" if on(t, 3.80) else "blink" if blink(t, 2.60) else "normal"
    hands = Hands.TENSE if on(t, 4.00) else _typing_pose(t)
    return Pose(mood=mood, dx=int(on(t, 3.60)), hands=hands, vein=vein_size(t))


def _talking(t: float) -> bool:
    """镜头 2 的气话按逐字时间张嘴：每个字的前 60% 张开。"""
    return any(w["start"] <= t < w["start"] + 0.6 * (w["end"] - w["start"])
               for w in WORDS if 5.2 <= w["start"] < 9.2)


def pose2(t: float) -> Pose:
    """卡点收拳，不指屏幕；强弱由表情、青筋和气泡承担。"""
    hit_frames = 3 / FPS
    last_hit = F(HITS[-1])
    hands = Hands.BACK if t >= last_hit or any(
        F(h) <= t < F(h) + hit_frames for h in HITS[:-1]
    ) else Hands.TENSE
    mood = "yell" if on(t, HITS[0]) and _talking(t) else "angry"
    return Pose(mood=mood, dx=1, hands=hands, vein=vein_size(t))


def coughing(t: float) -> bool:
    return F(COUGH_AT) - 1e-6 <= t < F(COUGH_AT) + COUGH_FRAMES / FPS - 1e-6


def pose3(t: float) -> Pose:
    """先泄气；快进时一格比一格低头、犯困；「气」青筋回来；「呛」咳一下。"""
    if not on(t, 9.45):
        vein = 1.5
    elif not on(t, VEIN_BACK):
        vein = max(0.0, 1.5 - (t - F(9.45)) * FPS * 0.75)
    else:
        vein = pop(t, VEIN_BACK, 1.0)
    k = ff_step(t)
    mood = "angry" if not on(t, 9.70) else "normal" if not on(t, 10.45) else "tired"
    if k >= 5 or on(t, BULB_IN):
        mood = "tired"
    if on(t, VEIN_BACK):
        mood = "angry"
    if coughing(t):
        mood = "cough"
    elif mood == "tired" and blink(t, 12.40, 15.20, frames=3):
        mood = "blink"
    # 头：泄气低一格；快进第 3 格再低一格；咳嗽那一下往前缩一格
    dy = int(on(t, 10.10)) + int(k >= 3)
    dx = int(not on(t, 9.90)) + int(coughing(t))
    return Pose(mood=mood, dx=dx, dy=dy,
                hands=Hands.BACK if not on(t, 9.45) else Hands.REST, vein=vein)


def far_windows(t: float) -> tuple[tuple[bool, ...], tuple[float, ...]]:
    """对面三扇窗：先亮着冒怒气，快进第 2、3、5 格从左到右依次灭掉，灭了不再亮。"""
    k = ff_step(t)
    lit = (k < 2, k < 3, k < 5)
    anger = tuple(
        (1.25 if t < F(a) + 1 / FPS - 1e-6 else 1.0) if on(t, a) and not on(t, ANGER_OFF) else 0.0
        for a in ANGER_AT
    )
    return lit, anger


def bulb_state(t: float) -> tuple[float, bool]:
    """念头泡：「问」冒出（暗灯泡），「解」亮 3 帧，「决」熄灭收起。返回 (大小, 是否亮)。"""
    if not F(BULB_IN) - 1e-6 <= t < F(BULB_OUT) + 2 / FPS - 1e-6:
        return 0.0, False
    scale = ease_out(min(1.0, (t - F(BULB_IN) + 1 / FPS) / (3 / FPS)))
    if on(t, BULB_OUT):
        scale *= 0.5          # 「决」：灯灭的同时泡缩小，下一帧消失
    lit = F(BULB_FLASH) - 1e-6 <= t < F(BULB_FLASH) + BULB_FLASH_FRAMES / FPS - 1e-6
    return scale, lit


# ---------------------------------------------------------------- 一帧
def dark_of(t: float) -> float:
    return 0.0 if shot_of(t) < 3 else round(0.50 + 0.06 * prog(t, F(CUT_3), END), 2)


def thought_scale(t: float) -> float:
    if not F(0.96) - 1e-6 <= t < F(1.76) - 1e-6:
        return 0.0
    return ease_out(min(1.0, (t - F(0.96) + 1 / FPS) / (3 / FPS)))


def render(t: float) -> np.ndarray:
    k = shot_of(t)
    cam, dark = CAM[k], dark_of(t)
    dim = dark * 0.6
    v = View(S.bg(dark), cam.cx, cam.cy, cam.z)
    if k < 3:
        W.draw_steam(v, S.MUG_X + 1.5, 56.5, t)
    if k == 3:
        lit, anger = far_windows(t)
        W.draw_far_windows(v, S.FAR_WINDOWS, lit, anger)
    CH.draw_screen(v, screen(t), t)
    K.draw_ke(v, blink(t, 2.20, 13.00), dim)
    pose = (pose1, pose2, pose3)[k - 1](t)
    K.draw_kun(v, pose, dim)
    if k == 1:
        W.draw_thought(v, 44.0, S.KUN_Y - 3.5, thought_scale(t), (43.0, S.KUN_Y + 5))
    if k == 3:
        scale, lit = bulb_state(t)
        head_y = S.KUN_Y + pose.dy
        W.draw_thought(v, 44.0, head_y - 3.5, scale, (43.0, head_y + 5), lit=lit)
        if on(t, SMOKE_AT):
            burst = 1.0 if coughing(t) else 0.0
            # 头顶描边在坐姿网格第 5 行、第 12–20 列；烟从头顶中间冒
            W.draw_smoke(v, S.KUN_X + 16 + pose.dx, head_y + 5, F(SMOKE_AT), t, burst)
    return v.finish()
