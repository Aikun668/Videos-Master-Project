# -*- coding: utf-8 -*-
"""镜头 4 以后共用的小工具：逐字时间、取帧、拍点判断、站姿 kun（调用素材库 ip_render）。"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

FPS = 30
ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "transcripts" / "逐字时间.json").read_text(encoding="utf-8"))
IP_LIB = ROOT.parent / "素材库" / "Character"
if str(IP_LIB) not in sys.path:
    sys.path.insert(0, str(IP_LIB))

from ip_render import family as IPF  # noqa: E402  素材库的标准人物代码
from ip_render import sprites as IPS  # noqa: E402
from ip_render import stage as IPST  # noqa: E402


def F(t: float) -> float:
    """这个时刻所在的那一帧（向下取整），卡点就落在这一帧。"""
    return math.floor(t * FPS + 1e-6) / FPS


def on(t: float, t0: float) -> bool:
    return t + 1e-6 >= F(t0)


def within(t: float, t0: float, frames: int) -> bool:
    """t 落在 t0 起的 frames 帧之内。"""
    return F(t0) - 1e-6 <= t < F(t0) + frames / FPS - 1e-6


def count(t: float, times) -> int:
    return sum(on(t, s) for s in times)


def prog(t: float, t0: float, t1: float) -> float:
    if t1 <= t0:
        return float(t >= t1)
    return min(1.0, max(0.0, (t - t0) / (t1 - t0)))


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def pop(t: float, t0: float, frames: int = 3) -> float:
    """弹出：从 0 长到 1，3 帧到位。没到 t0 返回 0。"""
    if not on(t, t0):
        return 0.0
    return ease_out(min(1.0, (t - F(t0) + 1 / FPS) / (frames / FPS)))


def word_at(start: float) -> dict:
    """按开始时间找逐字时间里的那个字（容差 0.01 秒），找不到就报错，防止时刻写错。"""
    for w in WORDS:
        if abs(w["start"] - start) < 0.011:
            return w
    raise KeyError(f"逐字时间里没有 {start:.2f}s 开始的字")


def talking(t: float, t0: float, t1: float) -> bool:
    """t0–t1 这段旁白里，每个字的前 60% 张嘴。"""
    return any(w["start"] <= t < w["start"] + 0.6 * (w["end"] - w["start"])
               for w in WORDS if t0 <= w["start"] < t1)


# ---------------------------------------------------------------- 站姿 kun（素材库 ip_render）
PAL = IPS.HERO_PAL


@lru_cache(maxsize=1)
def hero():
    return IPS.hero()


def face(p, mood: str):
    """只用 ip_render 索引里的表情函数。"""
    if mood == "angry":
        return IPS.angry_brows(p)
    if mood == "closed":
        return IPS.eyes_closed(p)
    if mood == "lid":
        return IPS.half_lid(p)
    if mood == "star":
        return IPS.star_eyes(p)
    if mood == "shock":
        return IPF.shocked(p)
    if mood == "talk_side":
        return IPS.mouth_open_side(p)
    if mood == "talk_front":
        return IPF.mouth_open_front(p)
    if mood in ("left", "right"):
        return IPS.look(p, mood)
    return p


def draw_stand(v, p, foot_x: float, ground: float, dy: float = 0.0, head_dy: int = 0) -> tuple[float, float]:
    return IPST.draw_char(v, p, PAL, foot_x, dy=dy, ground=ground, head_dy=head_dy)


def head_top(p, foot_x: float, ground: float) -> tuple[float, float]:
    """人物头顶描边的世界坐标（取帧里第一行非空像素的中点），摆头顶符号用。"""
    ox, oy = IPST.char_origin(p, foot_x, ground=ground)
    for y, r in enumerate(p.rows):
        xs = [x for x, c in enumerate(r) if c != "."]
        if xs:
            return ox + (xs[0] + xs[-1] + 1) / 2, oy + y
    return foot_x, ground - 23
