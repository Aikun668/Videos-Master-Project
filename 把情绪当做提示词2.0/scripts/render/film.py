# -*- coding: utf-8 -*-
"""镜头 1–7 串成一条时间线：按全局时间找到所在镜头，交给对应模块画这一帧。"""
from __future__ import annotations

import numpy as np

import shot4
import shot5
import shot6
import shot7
import shots123 as SH

# (镜头号, 开始秒, 结束秒, 渲染函数)。每个镜头只负责自己那一段。
SHOTS = (
    (1, 0.0, SH.CUT_2, SH.render),
    (2, SH.CUT_2, SH.CUT_3, SH.render),
    (3, SH.CUT_3, SH.END, SH.render),
    (4, shot4.T0, shot4.T1, shot4.render),
    (5, shot5.T0, shot5.T1, shot5.render),
    (6, shot6.T0, shot6.T1, shot6.render),
    (7, shot7.T0, shot7.T1, shot7.render),
)
CUTS = tuple(s[1] for s in SHOTS[1:])
END = SHOTS[-1][2]
F = SH.F


def shot_at(t: float) -> int:
    for n, t0, t1, _ in SHOTS:
        if F(t0) - 1e-6 <= t < F(t1) - 1e-6:
            return n
    return SHOTS[-1][0]


def render(t: float) -> np.ndarray:
    n = shot_at(t)
    return SHOTS[n - 1][3](t)
