# -*- coding: utf-8 -*-
"""Draw the library's seated KUN with fixed pixel poses, not a separate arm rig."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from functools import cache

import assets as A
import widgets as W
from canvas import View, blit_rows
from study import KE_BOTTOM, KE_X, KUN_X, KUN_Y, mix

KE_SCALE = 0.5
ARM_X, ARM_Y = 13, 20
# 参考动作只借用「上臂固定，近手抬一格」。下列两帧是 2.0 坐姿的局部坐标，
# 不改头、篮球和另一侧衣襟；点号表示保留底图。
KEY_DOWN = ('.............', '#bb#########.', '#bbbbbbbbbyy#', '#bb#########.', '#bbb.........')
KEY_UP = ('........####.', '#bb#####bbyy#', '#bbbbbbb####.', '#bb#######...', '#bbb.........')
FIST_BACK = ('....', '....', '####', '#yy#', '####')


class Hands(Enum):
    REST = auto()
    KEY_UP = auto()
    KEY_DOWN = auto()
    TENSE = auto()
    BACK = auto()


@dataclass(frozen=True)
class Pose:
    mood: str = 'normal'
    dx: int = 0
    dy: int = 0
    hands: Hands = Hands.REST
    vein: float = 0.0


@cache
def seated_rows(hands: Hands) -> tuple[str, ...]:
    base = A.sit_rows()
    if hands in (Hands.REST, Hands.TENSE):
        return base
    patch = FIST_BACK if hands is Hands.BACK else KEY_UP if hands is Hands.KEY_UP else KEY_DOWN
    return _with_arm(base, patch)


def _with_arm(base: tuple[str, ...], patch: tuple[str, ...]) -> tuple[str, ...]:
    # 清掉原素材的近手局部，覆盖固定宽度 13 格；只改变手臂区域。
    patched = tuple(
        row[:ARM_X] + ''.join(b if p == '.' else p for b, p in zip(row[ARM_X:ARM_X + len(layer)], layer, strict=True))
        + row[ARM_X + len(layer):]
        for row, layer in zip(base[ARM_Y:ARM_Y + len(patch)], patch, strict=True)
    )
    return base[:ARM_Y] + patched + base[ARM_Y + len(patch):]


def _dim(pal: dict[str, tuple[int, int, int]], dim: float) -> dict[str, tuple[int, int, int]]:
    return {k: mix(c, dim) for k, c in pal.items()} if dim > 0 else pal


def draw_kun(v: View, pose: Pose, dim: float = 0.0) -> None:
    pal = _dim(A.KUN_PAL, dim)
    rows = A.face(A.shift_head(seated_rows(pose.hands), pose.dx, pose.dy), pose.mood)
    blit_rows(v, rows, pal, KUN_X, KUN_Y)
    if pose.vein > 0:
        W.draw_vein(v, KUN_X + 23.5 + pose.dx, KUN_Y + 6.0 + pose.dy, pose.vein, pal['r'])


def draw_ke(v: View, blink: bool, dim: float = 0.0) -> None:
    rows = A.ke_rows(blink)
    h = len(rows) * KE_SCALE
    blit_rows(v, rows, _dim(A.ke_pal(), dim), KE_X, KE_BOTTOM - h, 1.0, KE_SCALE)
