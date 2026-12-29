"""多个镜头共用的道具。

目前只有 bot（镜头 17–20 都会出现，分给了不同的 agent，外观必须完全一致）。
镜头专用的道具请写在各自的 shots/sNN_MM.py 里，不要加到这里。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PIL import Image, ImageDraw

from core import BLUE, GREY_LIGHT, GREY_MID, INK, RED, SKY, WHITE

BOT_W, BOT_H = 18, 22  # 1 倍网格尺寸；默认画 2 倍，约为 hero 身高的 0.8
BOT_S = 2
DARK_SCREEN = "#2a4fa8"
LAMP_OFF = "#b8322a"
Rect = Callable[[int, int, int, int, str], None]


@dataclass(frozen=True)
class BotPose:
    look: int = 0  # 眼睛朝向：-1 左，0 正，1 右（屏幕上眼睛平移 1 格）
    bright: bool = False  # 屏幕变亮（看到好示范时）
    knob: int = 0  # 胸口旋钮档位，每加 1 转一格（4 档循环）
    antenna_on: bool = False  # 天线红灯亮
    nod: int = 0  # 点头：头往下压的格数，0–2
    roll: float = 0.0  # 轮子累计滚过的距离（1 倍格），决定轮毂位置；滚动时传位移


@dataclass(frozen=True)
class BotAnchors:
    """画完之后的关键点（世界坐标），方便挂笔、挂视线、放取景框。"""

    face: tuple[float, float]  # 屏幕脸中心
    shoulder_l: tuple[float, float]  # 左右手臂根部
    shoulder_r: tuple[float, float]
    top: float  # 天线顶
    box: tuple[float, float, float, float]  # 整体外接框


def _wheels(r: Rect, roll: float) -> None:
    phase = int(roll // 2) % 2
    for wx in (3, 11):
        r(wx, 19, wx + 3, 21, INK)
        r(wx + 1 + phase, 20, wx + 1 + phase, 20, GREY_MID)


def _body(r: Rect, knob: int) -> None:
    r(3, 13, 14, 19, INK)
    r(4, 14, 13, 18, GREY_LIGHT)
    r(7, 15, 9, 17, GREY_MID)
    ix, iy = ((8, 15), (9, 16), (8, 17), (7, 16))[knob % 4]
    r(ix, iy, ix, iy, INK)


def _head(r: Rect, p: BotPose) -> None:
    dy = max(0, min(2, p.nod))
    r(8, 1 + dy, 8, 3 + dy, INK)
    r(7, 0 + dy, 9, 1 + dy, RED if p.antenna_on else LAMP_OFF)
    r(2, 4 + dy, 15, 12 + dy, INK)
    r(3, 5 + dy, 14, 11 + dy, GREY_LIGHT)
    r(4, 6 + dy, 13, 10 + dy, BLUE if p.bright else DARK_SCREEN)
    eye = WHITE if p.bright else SKY
    ex = max(-1, min(1, p.look))
    r(6 + ex, 7 + dy, 7 + ex, 8 + dy, eye)
    r(10 + ex, 7 + dy, 11 + ex, 8 + dy, eye)


def draw_bot(img: Image.Image, x: float, feet_y: float, pose: BotPose = BotPose(), scale: int = BOT_S) -> BotAnchors:
    """方块小机器人。x 是水平中心，feet_y 是轮子底边所在的地面 y。"""
    ox, oy = round(x - BOT_W * scale / 2), round(feet_y - BOT_H * scale)
    d = ImageDraw.Draw(img)

    def r(x0: int, y0: int, x1: int, y1: int, fill: str) -> None:  # 1 倍网格坐标，含端点
        d.rectangle([ox + x0 * scale, oy + y0 * scale, ox + (x1 + 1) * scale - 1, oy + (y1 + 1) * scale - 1], fill=fill)

    _wheels(r, pose.roll)
    _body(r, pose.knob)
    _head(r, pose)
    dy = max(0, min(2, pose.nod))
    return BotAnchors(
        face=(ox + 9 * scale, oy + (8 + dy) * scale),
        shoulder_l=(ox + 3 * scale, oy + 15 * scale),
        shoulder_r=(ox + 15 * scale, oy + 15 * scale),
        top=oy,
        box=(ox, oy, ox + BOT_W * scale, oy + BOT_H * scale),
    )
