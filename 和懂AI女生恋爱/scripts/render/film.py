# -*- coding: utf-8 -*-
"""全片时间线：按全局帧号把各组拼成一条连续的片子。

每组成片按帧号切：第一组 0–446 帧，第二组 447–1009 帧，第三组 1010–1461 帧，第四组从 1462 帧开始。
同一帧号无论出现在哪个文件里，画面都由这里同一个函数算出，前后组首尾天然接上。
"""
from __future__ import annotations

import numpy as np

import group1
import group2
import group3
import group4

FPS = 30
GROUPS = {          # 组号: (首帧, 末帧 + 1, 名称)
    1: (0, 447, "第一组_镜头1-4"),
    2: (447, 1010, "第二组_镜头5-8"),
    3: (1010, group3.END_FRAME, "第三组_镜头9-12"),
    4: (group3.END_FRAME, group4.END_FRAME, "第四组_镜头13-17"),
}
CUTS = tuple(f0 / FPS for f0, _, _ in GROUPS.values() if f0 > 0)   # 组与组的接头时刻（字幕在这里硬切）
SEGMENTS = [(0.0, group1.render), (group2.START, group2.render), (group3.START, group3.render),
            (group4.START, group4.render)]


def render(t: float) -> np.ndarray:
    fn = SEGMENTS[0][1]
    for start, f in SEGMENTS:
        if t >= start - 1e-9:
            fn = f
    return fn(t)


def frame_time(i: int) -> float:
    return i / FPS
