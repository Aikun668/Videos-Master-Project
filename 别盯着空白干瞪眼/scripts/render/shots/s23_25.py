"""镜头 23–25（85.92–96.70）：判断力塞不给你 → 而且要看最好的 → 天花板有多高，标杆就在哪。

世界 A（镜头 23–24，同一面墙一镜到底）：480×472 的高墙。OY=194 以下是标准房间
（地面 y=OY+214=408，人物脚底 y=OY+228=422），往上延伸的墙最高处挂 best_work。
世界 B（镜头 25，房间剖面，构图照风格预览 C）：房间坐标 480×270，四周各补 M=8 像素边，
用来让震屏不被取景边界吃掉。下文"房间坐标"= 世界 B 坐标 − M。

所有关键时刻都取最近帧（snap），保证"字起点那一帧"就是落定帧。

入口状态（85.92，接 s20_22 镜头 22）：
- 镜头 A：中心 (240, 329)，zoom 1.0 → 屏幕显示世界 y 194–464，即标准房间。
- 人物：屏幕 x=240、脚底 228、2 倍、正面（base-talk）。头顶上方是合伞情侣画
  （屏幕 (216,114) 48×36，带红图钉和暖光金边；2026-12-16 跟情侣画一起放大）。墙上是一排排混合小画框。

出口状态（96.70，交给镜头 26）：
- 镜头 B：中心为房间坐标 (240, 135)，zoom 1.0，整间房全景，静止。
- 人物：房间坐标 x=250、脚底 228、2 倍、背面仰头（hero_look_up 近似：view-back 头部上移 1 像素）。
- 新天花板梁：墨线 y=22（梁体 y 14–21），x 40–440；旧天花板碎板悬在 y≈154–187（人物两侧）。
- 标杆 bar：上沿 y=76（红白段 76–79，深红下沿 80），x 58–437。
- 旧标杆虚线 old_line：y=146，x 58–440，每 8 像素一段。
- best_work：外框 (193,25)–(287,75)，内画 89×45；四颗闪光十字轮流亮。
- own_work：(302,188)–(330,213)，靠在人物右边的墙脚。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import audio
import couples
import paintings
import sprites as sp
from core import (
    BLUE, CLOTH, DARK_ORANGE, FADED, FADED_LIGHT, FEET_Y, FLOOR_Y, FPS, FRAME_BG, GOLD, GREEN, GREY_MID,
    HERO_S, INK, ORANGE, PINK, PURPLE, RED, SHAKE_HIT, SKY, TEAL, WARM_WALL, WHITE, WOOD, WOOD_LINE, H, W,
    Box, Key, VFStop, camera, clamp01, draw_hero, draw_viewfinder, draw_viewfinder_track, ease_in, ease_out,
    gaze_sprite, lerp, paste, progress, shoot, white_flash,
)

SPAN = (85.92, 96.70)


def snap(t: float) -> float:
    """取最近帧。"""
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 关键时刻（逐字时间.json）
T_PAN = snap(86.32)  # 判
T_HAND_IN = 87.12  # 别人塞：手伸进来
T_HAND_TOUCH = 87.22  # 手碰到 lens_gold，开始往头上推
T_SAI = snap(87.56)  # 塞：碰到头
T_BU = snap(87.76)  # 不：弹开
T_HAND_OUT = 88.12  # 手缩回画外
T_ZHI = snap(88.48)  # 只能：转背面
T_LOOK_A = snap(88.72)  # 看（中档）
T_PARTICLE = 88.80  # 彩色粒子流向人物
T_VF_FLY = 88.88  # 红框开始缩小飞向头顶
T_LAI = snap(89.04)  # 来：变成金色 lens_gold
T_ER = 90.20  # 而且要：镜头下沉蓄力
T_WHIP = 90.52  # 甩镜头起步
T_LOOK_B = snap(90.76)  # 看（强档）：上摇落定
T_SPARK = 91.00  # 最好的：闪光十字轮流亮
T_GOOD = snap(91.16)  # 好
T_CUT = 92.22  # 硬切镜头 25
T_LOOKUP = 92.48  # 抬头
T_JIAN = snap(92.54)  # 见（中档）
T_CRACK0, T_CRACK1 = 93.06, 93.42  # 天花板：裂纹
T_RISE = 93.62  # 有多高：新梁上冲
T_HIGH = snap(93.94)  # 高：撞顶
T_DEBRIS_END = 94.42
T_OLDLINE = 94.34  # 旧标杆虚线画出
T_BAR_IN = 94.40
T_BAR0 = 94.50
T_GAN = snap(95.22)  # 杆：标杆落位
T_NOD = 95.46  # 就在哪：点头

# 字被 snap 到最近帧后，SLAM=0.16 的起步会落在前一帧之后；多给半帧，保证字前 5 帧能看到偏大的取景框
VF_LEAD = 5.5 / FPS
BOUNCE_LEAD = 2 / FPS  # 「不」：提前 2 帧弹开，字起点那一帧 lens_gold 已经在半路

# ---------------------------------------------------------------- 世界 A 几何
WA_H = 472
OY = 194
A_FLOOR = OY + FLOOR_Y  # 408
A_FEET = OY + FEET_Y  # 422
HERO_X = 240
HEAD_TOP_OFF = (27 - 4) * HERO_S  # 精灵第 4 行是头顶，脚底在第 27 行
HEAD_ROWS = 16  # 背面精灵第 4–16 行是头
CAM_BASE_Y = OY + 135  # 329：镜头 23 的中景
BW_W, BW_H = 95, 51  # best_work 外框尺寸
BW_A = (193, 125)  # 世界 A 里 best_work 外框左上角（墙上最高、最大）
BW_B = (193, 25)  # 世界 B（房间坐标）里 best_work 外框左上角，同一幅画
SPARK_OFFS = ((-9, 7), (101, 13), (97, 43), (-5, 45))  # 闪光十字相对外框左上角（同风格预览 C）

PIC_COLORS = (RED, BLUE, GREEN, PINK, TEAL, PURPLE, GOLD, ORANGE)


@dataclass(frozen=True)
class Pic:
    """墙上的一幅小画（世界 A 坐标）。"""

    x: int
    y: int
    w: int
    h: int
    seed: int

    @property
    def box(self) -> Box:
        return (self.x, self.y, self.x + self.w, self.y + self.h)

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2


_LOWER_SCREEN = (  # 镜头 23 画面里的位置（屏幕坐标，y 再加 OY）
    (44, 18, 32, 22), (104, 18, 30, 22), (168, 16, 36, 24), (226, 18, 30, 22), (286, 18, 32, 22),
    (350, 16, 34, 24), (412, 18, 30, 22),
    (30, 58, 34, 26), (92, 60, 32, 22), (152, 56, 36, 28), (300, 58, 36, 26), (364, 60, 32, 22),
    (420, 56, 30, 26),
    (56, 104, 32, 24), (120, 102, 34, 26), (330, 104, 34, 22), (394, 100, 32, 28),
)
_UPPER_WORLD = (  # 往上延伸的墙，顶都低于 best_work 的顶（125）
    (60, 180, 30, 20), (130, 182, 32, 18), (206, 182, 30, 20), (256, 180, 32, 22), (330, 182, 30, 18),
    (400, 180, 34, 22), (40, 136, 32, 24), (112, 140, 30, 20), (318, 138, 34, 22), (392, 136, 30, 24),
)
LOWER = tuple(Pic(x, y + OY, w, h, i) for i, (x, y, w, h) in enumerate(_LOWER_SCREEN))
UPPER = tuple(Pic(x, y, w, h, 100 + i) for i, (x, y, w, h) in enumerate(_UPPER_WORLD))
UMBRELLA = Pic(couples.GRID["umbrella"][0], OY + couples.GRID["umbrella"][1], couples.COUPLE_W, couples.COUPLE_H, -1)  # 合伞那幅（镜头 22 钉了红图钉）
VF_TARGET_A = LOWER[10]  # 「看」88.72 砸中的那幅（人物右上方）
PARTICLE_SRC = tuple(LOWER[i] for i in (4, 5, 9, 10, 11, 15))

LENS_FLOAT = (186.0, OY + 92.0)  # 「判」lens_gold 浮现的位置（画面中上方，偏左，避开合伞那幅）
LENS_PUSH = (240.0, A_FEET - HEAD_TOP_OFF - 7.0)  # 「塞」碰到头时 lens_gold 的中心

# ---------------------------------------------------------------- 镜头 A
CAM_A = camera(
    Key(SPAN[0], 240, CAM_BASE_Y, 1.0),
    Key(T_LOOK_A - VF_LEAD, 240, CAM_BASE_Y, 1.0),  # 与取景框同时起步
    Key(T_LOOK_A, 256, 340, 1.12, "out"),  # 看：轻推向墙，脚底仍在 y≈227
    Key(89.40, 256, 340, 1.12),
    Key(90.10, 240, CAM_BASE_Y, 1.0),
    Key(T_ER, 240, CAM_BASE_Y, 1.0),
    Key(T_WHIP, 240, CAM_BASE_Y + 4, 1.0, "in"),  # 下沉 4 像素蓄力
    Key(T_LOOK_B, 240, BW_A[1] + BW_H / 2, 1.0, "out"),  # 甩镜头上摇 ~183 像素，只走竖直
    Key(T_CUT, 240, BW_A[1] + BW_H / 2, 1.08),
)
VF_A = (VFStop(T_LOOK_A, VF_TARGET_A.box, lead=VF_LEAD),)
BW_BOX_A: Box = (BW_A[0], BW_A[1], BW_A[0] + BW_W - 1, BW_A[1] + BW_H - 1)
VF_B = (VFStop(T_LOOK_B, BW_BOX_A, lead=VF_LEAD),)


# ---------------------------------------------------------------- 通用小绘制
def _cross(d: ImageDraw.ImageDraw, x: int, y: int, lit: bool) -> None:
    """闪光十字：亮时金色长臂 + 白心，暗时一个小橙点。"""
    if lit:
        d.rectangle([x, y - 3, x, y + 3], fill=GOLD)
        d.rectangle([x - 3, y, x + 3, y], fill=GOLD)
        d.rectangle([x, y, x, y], fill=WHITE)
    else:
        d.rectangle([x, y - 1, x, y + 1], fill=ORANGE)
        d.rectangle([x - 1, y, x + 1, y], fill=ORANGE)


def _draw_sparkles(d: ImageDraw.ImageDraw, ox: int, oy: int, t: float, t0: float, burst_at: float | None) -> None:
    """best_work 四周的闪光十字，每 0.15 秒换一颗亮（硬切）；burst_at 起 0.1 秒四颗齐亮。"""
    if t < t0:
        return
    k = int((t - t0) / 0.15) % 4
    burst = burst_at is not None and burst_at <= t < burst_at + 0.1
    for i, (sx, sy) in enumerate(SPARK_OFFS):
        _cross(d, ox + sx, oy + sy, burst or i == k)


def _burst(d: ImageDraw.ImageDraw, cx: float, cy: float, t: float, t0: float, dur: float = 0.25) -> None:
    """一圈往外散的小白点（浮现、变金色时用）。"""
    if not t0 <= t < t0 + dur:
        return
    r = lerp(8, 16, ease_out((t - t0) / dur))
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1), (0, -1.4), (1.4, 0), (-1.4, 0)):
        x, y = round(cx + dx * r * 0.75), round(cy + dy * r * 0.75)
        d.rectangle([x, y, x + 1, y + 1], fill=WHITE)


@lru_cache(maxsize=None)
def _back(dy: int) -> sp.Sprite:
    """背面精灵，头部整体上/下移 dy 像素。dy=-1 近似仰头。"""
    # TODO 正式素材 hero_look_up（素材库还没有，现用 view-back 头部上移 1 像素近似）
    spr = sp.view("view-back")
    if dy == 0:
        return spr
    body = tuple(c for c in spr.cells if c[1] > HEAD_ROWS)
    fill = tuple(c for c in spr.cells if c[1] == HEAD_ROWS) if dy < 0 else ()
    head = tuple((x, y + dy, col) for x, y, col in spr.cells if y <= HEAD_ROWS)
    return sp.Sprite(body + fill + head, spr.ground, spr.anchor)


# ---------------------------------------------------------------- 道具：画框、best_work、lens_gold、grey_hand
def _painting(w: int, h: int, seed: int) -> tuple[Image.Image, str]:
    """墙上的一幅小画（名画或有内容的小画，和 s20_22 同一个种子同一幅），返回 (图, 主色)。"""
    return paintings.wall_pic(w, h, seed), paintings.main_color(seed)


def _umbrella_pic() -> Image.Image:
    """合撑一把伞的情侣画，= couples 里镜头 22 那幅。"""
    return couples.couple_pic("umbrella", couples.REST["umbrella"])


@lru_cache(maxsize=1)
def _best_work() -> Image.Image:
    """最好的作品：金框大画。2026-12-16 用户要求换成打篮球男生那张照片的像素重绘（和镜头 21 红图钉那幅同一张）。"""
    img = Image.new("RGBA", (BW_W, BW_H), DARK_ORANGE)
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, 92, 48], fill=GOLD)
    for x in range(3, BW_W - 3, 3):
        d.point((x, 1), fill=GOLD)
        d.point((x, BW_H - 2), fill=GOLD)
    pic = paintings.fit("basketball", BW_W - 6, BW_H - 6)  # 2026-12-18：原图照片转像素，不再用手画版
    img.paste(pic, (3, 3), pic)
    return img


@lru_cache(maxsize=1)
def _usb() -> Image.Image:
    """金色「判断力」U 盘：金壳、中间一个小镜片标志、底下银色插头（插口朝下）。"""
    core_img = Image.new("RGBA", (11, 17), (0, 0, 0, 0))
    d = ImageDraw.Draw(core_img)
    d.rectangle([1, 1, 9, 11], fill=GOLD)
    d.rectangle([8, 2, 9, 11], fill=DARK_ORANGE)
    d.line([(2, 2), (2, 9)], fill="#fff2b0")
    d.ellipse([3, 4, 7, 8], outline=DARK_ORANGE)
    d.point((5, 6), fill=WHITE)
    d.rectangle([3, 12, 7, 15], fill="#c7c9cc")
    d.rectangle([4, 13, 4, 14], fill=INK)
    d.rectangle([6, 13, 6, 14], fill=INK)
    alpha = core_img.getchannel("A").filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", core_img.size, INK)
    out.putalpha(alpha)
    out.alpha_composite(core_img)
    return out


@lru_cache(maxsize=1)
def _lens() -> Image.Image:
    """lens_gold：金色取景框徽章（四个 L 角 + 中间小镜片），墨色描边，18×14。"""
    core_img = Image.new("RGBA", (18, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(core_img)
    for r in ((1, 1, 5, 2), (1, 1, 2, 4), (12, 1, 16, 2), (15, 1, 16, 4),
              (1, 11, 5, 12), (1, 9, 2, 12), (12, 11, 16, 12), (15, 9, 16, 12)):
        d.rectangle(r, fill=GOLD)
    d.ellipse([6, 4, 11, 9], fill=GOLD, outline=DARK_ORANGE)
    d.point((7, 5), fill=WHITE)
    alpha = core_img.getchannel("A").filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", core_img.size, INK)
    out.putalpha(alpha)
    out.alpha_composite(core_img)
    return out


def _paste_center(img: Image.Image, part: Image.Image, cx: float, cy: float) -> None:
    paste(img, part, cx - part.width / 2, cy - part.height / 2)


def _draw_hand(img: Image.Image, tip_x: float, tip_y: float) -> None:
    """grey_hand：灰色大手从左边伸进来，指尖在 (tip_x, tip_y)。通用，无身份特征。"""
    d = ImageDraw.Draw(img)
    x, y = round(tip_x), round(tip_y)
    sleeve = (x - 500, y - 5, x - 17, y + 5)
    palm = (x - 18, y - 8, x - 6, y + 7)
    fingers = ((x - 6, y - 8, x - 1, y - 6), (x - 6, y - 4, x, y - 2), (x - 6, y, x, y + 2), (x - 6, y + 4, x - 2, y + 6))
    thumb = (x - 14, y - 12, x - 11, y - 8)
    parts = (sleeve, palm, thumb) + fingers
    for x0, y0, x1, y1 in parts:
        d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=INK)
    d.rectangle(sleeve, fill=FADED)
    d.line([sleeve[0], y - 4, x - 18, y - 4], fill=GREY_MID)
    for part in (palm, thumb) + fingers:
        d.rectangle(part, fill=GREY_MID)
    d.line([x - 17, y - 7, x - 8, y - 7], fill=FADED_LIGHT)


# ---------------------------------------------------------------- 世界 A：静态墙
def _spotlight(d: ImageDraw.ImageDraw) -> None:
    """best_work 上方的小射灯和光锥，提示"最好的"。"""
    x0, y0 = BW_A
    d.polygon([(226, 20), (254, 20), (x0 + BW_W + 8, y0 + BW_H), (x0 - 8, y0 + BW_H)], fill=FRAME_BG)
    d.rectangle([228, 12, 252, 19], fill=INK)
    d.rectangle([230, 14, 250, 17], fill=CLOTH)
    d.rectangle([239, 0, 241, 11], fill=INK)


@lru_cache(maxsize=1)
def _wall_a() -> Image.Image:
    img = Image.new("RGB", (W, WA_H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, A_FLOOR, W, WA_H], fill=WOOD)
    d.line([0, A_FLOOR, W, A_FLOOR], fill=WOOD_LINE)
    _spotlight(d)
    for p in LOWER + UPPER:
        paste(img, _painting(p.w, p.h, p.seed)[0], p.x, p.y)
    u = UMBRELLA
    d.rectangle([u.x - 1, u.y - 1, u.x + u.w, u.y + u.h], outline=GOLD)  # 暖光
    paste(img, _umbrella_pic(), u.x, u.y)
    px = u.x + u.w // 2 - 2
    d.rectangle([px, u.y - 2, px + 3, u.y + 1], fill=INK)  # pin_red
    d.rectangle([px + 1, u.y - 1, px + 2, u.y], fill=RED)
    paste(img, _best_work(), *BW_A)
    return img


# ---------------------------------------------------------------- 镜头 23：lens_gold / 手 / 取景框 / 粒子
# 2026-12-20 用户：之前 Kid 走两步、跳起来、被弹飞出老远，太夸张了。改成最简单的版本：
# Kid 噗一下出现在主角旁边，全程不挪位置，只有手和 U 盘往主角头上探一下 →「塞」碰到头 →
# 「不」插不进：头顶弹 ✗、冒火花，U 盘连手往回缩一点点（不飞走），Kid 和 U 盘一起噗一下消失。
KID_DIR = sp.ASSET_JSON.parents[1] / "kid"
KID_S = HERO_S
KID_W, KID_H = 24 * KID_S, 23 * KID_S
KID_SKIN = "#ffe078"
KID_GROUND_Y = A_FEET - KID_H  # Kid 全程站在这里，不挪位置
KID_X = 188  # 图左上角 x：紧挨着主角左边，不挡合伞那幅画
KID_ARM_REST = (36, 32)  # 手贴在身前（图内坐标）
USB_PUSH = (227, A_FEET - HEAD_TOP_OFF + 2)  # 头的左上侧：插头尖碰到头发
KID_USB = (47, 39)  # U 盘相对手的偏移（图内坐标系），手捏在 U 盘左边
ARM_TOUCH = (USB_PUSH[0] - KID_X - (KID_USB[0] - KID_ARM_REST[0] - 6),
             USB_PUSH[1] - KID_GROUND_Y - (KID_USB[1] - KID_ARM_REST[1] - 6))
KID_RECOIL = (-6, -8)  # 弹开：手和 U 盘往回缩一点点，不飞走
T_VANISH = T_BU - BOUNCE_LEAD + 0.24  # 弹开后噗一下消失
PUFF_DUR = 0.24


@lru_cache(maxsize=1)
def _kid() -> Image.Image:
    """Kid 素材（原图朝左，镜像成朝右，面朝主角），2 倍最近邻放大。"""
    im = Image.open(KID_DIR / "left_24x23.png").convert("RGBA")
    return ImageOps.mirror(im).resize((KID_W, KID_H), Image.NEAREST)


def _kid_hand(t: float) -> tuple[float, float] | None:
    """手（和 U 盘）相对 Kid 图左上角的偏移；None = Kid 不在画面里。"""
    if t < T_PAN or t >= T_VANISH:
        return None
    t_off = T_BU - BOUNCE_LEAD
    if t < T_HAND_TOUCH:  # 手贴在身前，没动
        return KID_ARM_REST
    if t < T_SAI:  # 往头上探
        k = ease_out(progress(t, T_HAND_TOUCH, T_SAI))
        return lerp(KID_ARM_REST[0], ARM_TOUCH[0], k), lerp(KID_ARM_REST[1], ARM_TOUCH[1], k)
    if t < t_off:  # 硬往里按：一顶一顶
        j = round((t - T_SAI) * FPS) % 2
        return ARM_TOUCH[0], ARM_TOUCH[1] + j
    k = ease_out(progress(t, t_off, T_VANISH))  # 弹开：缩回一点点，不飞走
    return ARM_TOUCH[0] + KID_RECOIL[0] * k, ARM_TOUCH[1] + KID_RECOIL[1] * k


def _lens_free(t: float) -> tuple[float, float, float] | None:
    """被塞的那只金色 U 盘：(cx, cy, 旋转角)。一直捏在 Kid 手里，被弹开时晃一下。"""
    hand = _kid_hand(t)
    if hand is None:
        return None
    t_off = T_BU - BOUNCE_LEAD
    ang = 20.0 * math.sin(2 * math.pi * progress(t, t_off, T_VANISH)) if t >= t_off else 0.0
    cx = KID_X + hand[0] + (KID_USB[0] - KID_ARM_REST[0])
    cy = KID_GROUND_Y + hand[1] + (KID_USB[1] - KID_ARM_REST[1])
    return cx, cy, ang


def _puff(d: ImageDraw.ImageDraw, cx: float, cy: float, t: float, t0: float) -> None:
    """噗：一圈白烟团往外散、变小。"""
    k = (t - t0) / PUFF_DUR
    if not 0 <= k < 1:
        return
    if k < 0.4:
        s = round(14 * (1 - k / 0.4))
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=WHITE)
    r = 6 + 18 * ease_out(k)
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        x, y = cx + r * math.cos(a), cy + 0.8 * r * math.sin(a)
        s = round(7 * (1 - k)) + 2
        d.ellipse([x - s, y - s, x + s, y + s], fill=WHITE, outline=FADED_LIGHT)


def _draw_kid(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    hand = _kid_hand(t)
    x0, y0 = KID_X, KID_GROUND_Y
    if hand is not None:
        d.rectangle([x0 + 10, A_FEET, x0 + 36, A_FEET + 1], fill="#c2a978")  # 接地影：Kid 站着不挪位置
        paste(img, _kid(), x0, y0)
        hx, hy = x0 + hand[0], y0 + hand[1]
        sx, sy = x0 + KID_ARM_REST[0] - 2, y0 + KID_ARM_REST[1] + 4  # 肩：身前固定一点
        for w, c in ((4, INK), (2, KID_SKIN)):
            d.line([(sx, sy), (round(hx), round(hy))], fill=c, width=w)
        d.rectangle([round(hx) - 2, round(hy) - 2, round(hx) + 1, round(hy) + 1], fill=KID_SKIN, outline=INK)
    cx, cy = x0 + 18, y0 + 24
    _puff(d, cx, cy, t, T_PAN)
    _puff(d, cx, cy, t, T_VANISH)


def _draw_reject(img: Image.Image, t: float) -> None:
    """「不」：头顶弹出红 ✗ 气泡，两颗火花。"""
    if not T_BU <= t < T_ZHI + 0.10:
        return
    d = ImageDraw.Draw(img)
    top = A_FEET - HEAD_TOP_OFF
    pop = 1 - ease_out(progress(t, T_BU, T_BU + 0.10))
    bx, by = HERO_X + 16, round(top - 24 + 4 * pop)
    d.polygon([(bx + 2, by + 12), (bx + 5, by + 12), (bx, by + 16)], fill=WHITE, outline=INK)
    d.rounded_rectangle([bx - 1, by, bx + 15, by + 13], radius=3, fill=WHITE, outline=INK)
    for i in range(7):
        d.rectangle([bx + 4 + i, by + 3 + i, bx + 5 + i, by + 4 + i], fill=RED)
        d.rectangle([bx + 10 - i, by + 3 + i, bx + 11 - i, by + 4 + i], fill=RED)
    if t < T_BU + 0.30:
        on = int((t - T_BU) * FPS) % 2
        for sx, sy in ((HERO_X - 10, top - 4), (HERO_X + 8, top - 8)):
            r = 3 if on else 2
            d.line([(sx - r, sy), (sx + r, sy)], fill=GOLD)
            d.line([(sx, sy - r), (sx, sy + r)], fill=GOLD)
            d.point((sx, sy), fill=WHITE)


def _lens_head_box(hdy: int, lift: float) -> tuple[float, float]:
    """头顶 lens_gold 的中心（随头部偏移和跳起移动）。"""
    return float(HERO_X), A_FEET - HEAD_TOP_OFF + hdy * HERO_S - 9 - lift


def _vf_fly_box(t: float) -> tuple[Box, int, int]:
    """红框缩小飞向头顶：返回 (框, pad, 角臂长)。"""
    k = ease_out((t - T_VF_FLY) / (T_LAI - T_VF_FLY))
    hx, hy = _lens_head_box(0, 0)
    dst = (hx - 8, hy - 6, hx + 8, hy + 6)
    box = tuple(lerp(a, b, k) for a, b in zip(VF_TARGET_A.box, dst))
    return box, round(lerp(3, 0, k)), round(lerp(6, 4, k))  # type: ignore[return-value]


def _vf_center_x_a(t: float) -> float:
    if t < T_VF_FLY:
        return (VF_TARGET_A.box[0] + VF_TARGET_A.box[2]) / 2
    box = _vf_fly_box(t)[0]
    return (box[0] + box[2]) / 2


def _draw_particles(d: ImageDraw.ImageDraw, t: float) -> None:
    """彩色小点只从画框流向人物头部（ease-in），89.04 前全部到达。"""
    hx, hy = HERO_X, A_FEET - HEAD_TOP_OFF + 10
    for i, p in enumerate(PARTICLE_SRC):
        col = _painting(p.w, p.h, p.seed)[1]
        sx, sy = p.center
        for j in range(3):
            start = T_PARTICLE + j * 0.035 + (i % 3) * 0.01
            k = (t - start) / 0.14
            if 0 <= k < 1:
                e = ease_in(k)
                x, y = round(lerp(sx, hx, e)), round(lerp(sy, hy, e))
                d.rectangle([x, y, x + 1, y + 1], fill=col)


def _hero_a(t: float) -> tuple[sp.Sprite, int, float]:
    """镜头 23–24 的人物：(精灵, 头部偏移, 跳起高度)。"""
    if t < T_PAN:
        return sp.action("talk", t - SPAN[0]), 0, 0
    if t < T_HAND_IN:  # 这种判断力
        return sp.action("gesture", t - T_PAN), 0, 0
    if t < 87.40:  # 看向伸进来的手
        return sp.view("view-left-quarter"), 0, 0
    if t < T_BU:  # 被硬塞
        return sp.action("surprise", t - 87.40, loop=False), 0, 0
    if t < T_BU + 0.16:  # 不：眨眼
        return sp.action("blink", 0.8 + (t - T_BU), loop=False), 0, 0
    if t < T_ZHI:  # 给你：摇头
        return sp.action("shake", t - T_BU - 0.16, loop=False), 0, 0
    if t < T_LOOK_A - VF_LEAD:  # 只能：硬切背面
        return _back(0), 0, 0
    if t < T_LAI:  # 视线跟着取景框
        return gaze_sprite(HERO_X, _vf_center_x_a(t)), 0, 0
    if t < T_ER:  # 头顶的 lens_gold 落定，小小一跳
        return _back(0), 0, 2.0 if t < T_LAI + 2 / FPS else 0
    if t < T_WHIP:  # 而且要：低头蓄力
        return _back(1), 1, 0
    return _back(-1), -1, 0  # 看最好的：仰头


def _draw_lens_layer(img: Image.Image, t: float, hdy: int, lift: float) -> None:
    d = ImageDraw.Draw(img)
    st = _lens_free(t)
    if st is not None:
        cx, cy, ang = st
        part = _usb() if ang == 0 else _usb().rotate(ang, resample=Image.NEAREST, expand=True)
        _paste_center(img, part, cx, cy)
        _burst(d, cx, cy, t, T_PAN)
    if t >= T_LAI:
        cx, cy = _lens_head_box(hdy, lift)
        bob = -1 if int((t - T_LAI) / 0.4) % 2 else 0
        _paste_center(img, _lens(), cx, cy + bob)
        _burst(d, cx, cy, t, T_LAI)
    elif t >= T_VF_FLY:
        box, pad, arm = _vf_fly_box(t)
        draw_viewfinder(img, box, 1.0, RED, pad, arm)


def _frame_a(t: float) -> Image.Image:
    world = _wall_a().copy()
    d = ImageDraw.Draw(world)
    _draw_sparkles(d, BW_A[0], BW_A[1], t, T_SPARK, T_GOOD)
    if T_GOOD <= t < T_GOOD + 2 / FPS:  # 好：金框闪白
        d.rectangle([BW_A[0], BW_A[1], BW_A[0] + BW_W - 1, BW_A[1] + BW_H - 1], outline=WHITE, width=2)
    spr, hdy, lift = _hero_a(t)
    draw_hero(world, spr, HERO_X, A_FEET, lift=lift)
    _draw_kid(world, t)
    draw_viewfinder_track(world, t, VF_A, t_end=T_VF_FLY)
    _draw_lens_layer(world, t, hdy, lift)
    _draw_reject(world, t)
    draw_viewfinder_track(world, t, VF_B, gold_at=T_GOOD)
    _draw_particles(d, t)
    out = shoot(world, CAM_A, t)
    if T_LOOK_B <= t < T_LOOK_B + 1 / FPS:  # 强档：轻白闪一帧
        out = white_flash(out, 0.3)
    return out


# ---------------------------------------------------------------- 世界 B：天花板房间（房间坐标）
M = 8
SIDE = "#e9dcc0"
OLD_LINE_COL = "#8f8a7e"
BAR_DARK = "#b8322a"
OLD_Y = 150  # 旧天花板下沿
OLD_LINE_Y = 146  # 旧标杆虚线
BEAM_Y0, BEAM_Y1 = 142, 22  # 新梁墨线：起始高度 → 撞顶高度
BAR_Y1 = BW_B[1] + BW_H  # 76：标杆停在 best_work 正下方
B_HERO_X = 250
RULER_TICKS = tuple(range(FLOOR_Y - 4, BEAM_Y1 + 2, -8))
# 碎板：(x0, x1, 向外平移, 下落, 倾斜)。中间两块往外滑，四块都落在人物两侧，下落一段后悬停
PIECES = ((40, 138, 0, 34, -1), (140, 246, -18, 10, -1), (254, 348, 18, 10, 1), (350, 440, 0, 34, 1))
DEBRIS = ((70, 218, 0.00), (104, 223, 0.06), (150, 216, 0.03), (196, 224, 0.09),
          (304, 220, 0.02), (334, 224, 0.08), (384, 217, 0.05), (420, 222, 0.10))
VF_C = (VFStop(T_JIAN, (190 + M, 143 + M, 310 + M, 151 + M), lead=VF_LEAD),)
CAM_B = camera(
    Key(T_CUT, 245 + M, 166 + M, 1.3),  # 切入：1.3 倍，房间下半部
    Key(T_JIAN - VF_LEAD, 245 + M, 166 + M, 1.3),  # 与取景框同时起步
    Key(T_JIAN, 245 + M, 158 + M, 1.3, "out"),  # 见：微微抬向天花板（脚底仍在屏幕 y≈226）
    Key(T_RISE, 245 + M, 158 + M, 1.3),
    Key(T_HIGH, 240 + M, 135 + M, 1.0, "out"),  # 有多高：同步拉远到全景
    Key(SPAN[1], 240 + M, 135 + M, 1.0),
    shake=((T_HIGH, SHAKE_HIT[:3]),),  # 高：震屏 3 帧
)


def _vgrad(d: ImageDraw.ImageDraw, box: tuple[int, int, int, int], top: str, bot: str, steps: int = 8) -> None:
    """分段色带渐变（像素风，同风格预览 C）。"""
    x0, y0, x1, y1 = box
    a = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(bot[i:i + 2], 16) for i in (1, 3, 5))
    h = y1 - y0 + 1
    for s in range(steps):
        k = s / (steps - 1)
        col = tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))
        d.rectangle([x0, y0 + h * s // steps, x1, y0 + h * (s + 1) // steps - 1], fill=col)


OWN_W, OWN_H = 29, 26


@lru_cache(maxsize=2)
def own_pic(grey: bool = False) -> Image.Image:
    """kun 自己的作品 29×26：墨框 + 米色纸，纸中间竖着一个黄色卡通小人（圣诞帽、红围巾），原图转像素。

    2026-12-18 用户要求把原来的小房子换成这张。s26_29 镜头 27–29 讲台上那张是同一幅（只读借用本函数）；
    grey 只把颜色压灰，不换形状。
    """
    img = Image.new("RGB", (OWN_W, OWN_H), INK)
    ImageDraw.Draw(img).rectangle([2, 2, OWN_W - 3, OWN_H - 3], fill="#fffaf0")
    pic = paintings.fit("yellow_cartoon", 17, 20)
    img.paste(pic, ((OWN_W - pic.width) // 2, 3), pic)
    if grey:
        g = ImageOps.grayscale(img).convert("RGB")
        img = Image.blend(g, Image.new("RGB", img.size, FADED_LIGHT), 0.45)
    return img


def _draw_own_work(img: Image.Image) -> None:
    """自己的小作品，靠在墙脚。"""
    img.paste(own_pic(), (302, FLOOR_Y - OWN_H))


@lru_cache(maxsize=1)
def _room_b_static() -> Image.Image:
    img = Image.new("RGB", (W, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    _vgrad(d, (40, BEAM_Y1, 440, FLOOR_Y - 1), "#ffe9b8", WARM_WALL)
    d.rectangle([0, 0, 39, FLOOR_Y], fill=SIDE)
    d.rectangle([441, 0, W, FLOOR_Y], fill=SIDE)
    d.rectangle([0, FLOOR_Y, W, H], fill=WOOD)
    d.line([0, FLOOR_Y, W, FLOOR_Y], fill=WOOD_LINE)
    d.rectangle([48, BEAM_Y1 + 2, 55, FLOOR_Y - 1], fill=FRAME_BG)  # 身高尺
    d.rectangle([47, BEAM_Y1 + 2, 47, FLOOR_Y - 1], fill=INK)
    d.rectangle([56, BEAM_Y1 + 2, 56, FLOOR_Y - 1], fill=INK)
    for y in RULER_TICKS:
        d.rectangle([48, y, 52 if (FLOOR_Y - y) % 32 else 55, y], fill=INK)
    paste(img, _best_work(), *BW_B)
    _draw_own_work(img)
    return img


def _beam_y(t: float) -> float:
    return lerp(BEAM_Y0, BEAM_Y1, progress(t, T_RISE, T_HIGH, "out"))


def _bar_y(t: float) -> float | None:
    if t < T_BAR_IN:
        return None
    return lerp(OLD_LINE_Y, BAR_Y1, progress(t, T_BAR0, T_GAN, "out"))


def _draw_ceiling(d: ImageDraw.ImageDraw, t: float) -> None:
    """新梁（以及梁上方的"屋外"实体）+ 旧天花板：完整 → 裂纹 → 碎成 4 块下落悬停。"""
    by = round(_beam_y(t))
    d.rectangle([40, 0, 440, by - 9], fill=SIDE)
    d.rectangle([40, by - 8, 440, by - 1], fill=CLOTH)
    d.rectangle([40, by, 440, by + 1], fill=INK)
    if t < T_RISE:
        d.rectangle([40, OLD_Y - 6, 440, OLD_Y - 1], fill=GREY_MID)
        d.line([40, OLD_Y, 440, OLD_Y], fill=FADED)
        reach = 200 * progress(t, T_CRACK0, T_CRACK1)
        for x in range(round(B_HERO_X - reach), round(B_HERO_X + reach) + 1):
            if 40 <= x <= 440:
                d.point((x, OLD_Y - 4 + (0, 1, 2, 1)[(abs(x - B_HERO_X) // 2) % 4]), fill=INK)
        return
    k = progress(t, T_RISE, T_DEBRIS_END, "in")
    for x0, x1, dx, drop, tilt in PIECES:
        ox, y = round(dx * k), OLD_Y - 6 + round(drop * k)
        sl = round(3 * k)
        yl, yr = (sl, 0) if tilt < 0 else (0, sl)
        d.polygon([(x0 + ox, y + yl), (x1 + ox, y + yr), (x1 + ox, y + 5 + yr), (x0 + ox, y + 5 + yl)], fill=GREY_MID)
        d.line([(x0 + ox, y + 6 + yl), (x1 + ox, y + 6 + yr)], fill=FADED)


def _draw_debris(d: ImageDraw.ImageDraw, t: float) -> None:
    """碎屑：从旧天花板落到人物两侧的地上，落地后留着。"""
    for x, land_y, delay in DEBRIS:
        t0 = T_RISE + delay
        if t < t0:
            continue
        y = round(lerp(OLD_Y, land_y, progress(t, t0, t0 + 0.45, "in")))
        d.rectangle([x, y, x + 2, y + 1], fill=GREY_MID)
        d.line([x, y + 1, x + 2, y + 1], fill=FADED)


def _draw_bar(d: ImageDraw.ImageDraw, t: float) -> None:
    """旧标杆虚线 + 红白标杆 + 身高尺随标杆逐格点亮。"""
    if t >= T_OLDLINE:
        dashes = list(range(58, 440, 8))
        n = round(len(dashes) * progress(t, T_OLDLINE, T_OLDLINE + 0.16))
        for x in dashes[:n]:
            d.rectangle([x, OLD_LINE_Y, x + 3, OLD_LINE_Y], fill=OLD_LINE_COL)
    by = _bar_y(t)
    if by is None:
        return
    y = round(by)
    for ty in RULER_TICKS:
        if y <= ty <= OLD_LINE_Y:
            d.rectangle([48, ty, 55, ty], fill=RED)
    landed = T_GAN <= t < T_GAN + 0.1
    for i, x in enumerate(range(58, 438, 10)):
        col = RED if i % 2 == 0 else (GOLD if landed else WHITE)
        d.rectangle([x, y, x + 9, y + 3], fill=col)
    d.rectangle([58, y + 4, 437, y + 4], fill=BAR_DARK)


def _hero_b(t: float) -> tuple[sp.Sprite, float]:
    """镜头 25 的人物：背面 → 「见」抬头 → 「高」被震得一跳 → 「就在哪」点一下头。"""
    lift = 3 * math.sin(math.pi * clamp01((t - T_HIGH) / 0.25)) if t >= T_HIGH else 0.0
    if t < T_LOOKUP:
        return _back(0), lift
    if T_NOD <= t < T_NOD + 0.28:
        step = (t - T_NOD) / 0.28
        return _back(0 if step < 0.25 or step >= 0.75 else 1), lift
    return _back(-1), lift


def _frame_b(t: float) -> Image.Image:
    room = _room_b_static().copy()
    d = ImageDraw.Draw(room)
    _draw_sparkles(d, BW_B[0], BW_B[1], t, T_HIGH, None)
    _draw_ceiling(d, t)
    _draw_debris(d, t)
    _draw_bar(d, t)
    spr, lift = _hero_b(t)
    draw_hero(room, spr, B_HERO_X, FEET_Y, lift=lift)
    world = Image.fromarray(np.pad(np.asarray(room), ((M, M), (M, M), (0, 0)), mode="edge"))  # 边缘像素延展，给震屏留余量
    draw_viewfinder_track(world, t, VF_C, t_end=T_RISE)
    return shoot(world, CAM_B, t)


# ---------------------------------------------------------------- 模块接口
def frame(t: float) -> Image.Image:
    return _frame_a(t) if t < T_CUT - 1e-6 else _frame_b(t)


def _hit(word_t: float) -> float:
    """打击类音效：字起点 − 1 帧。"""
    return round(word_t - 1 / FPS, 3)


CUES: list[audio.Cue] = [
    audio.Cue(T_PAN - 2 / FPS, "sfx_pop", -16),  # 判：Kid 噗一下冒出来
    audio.Cue(T_HOP, "sfx_whoosh_up", -24, dur=0.20),  # Kid 起跳
    audio.Cue(T_VANISH - 1 / FPS, "sfx_pop", -18),  # Kid 和 U 盘噗一下消失
    audio.Cue(_hit(86.32), "sfx_sparkle", -18),  # 判：lens_gold 浮现
    audio.Cue(_hit(87.76), "sfx_boing", -12),  # 不：弹开（轻笑点）
    audio.Cue(_hit(88.72), "sfx_shutter", -12),  # 看（中）
    audio.Cue(_hit(89.04), "sfx_ding", -14),  # 来：变金色（与 56.20「懂」同音色，轻）
    audio.Cue(T_WHIP - 0.02, "sfx_whoosh_up", -10, dur=0.28),  # 甩镜头全程，尾巴落在「看」
    audio.Cue(_hit(90.76), "sfx_shutter", -8),  # 看（强）：④段开场
    audio.Cue(_hit(91.16), "sfx_sparkle", -18),  # 好
    audio.Cue(_hit(92.54), "sfx_shutter", -12),  # 见（中）
    audio.Cue(_hit(93.94), "sfx_ceiling_hit", -8),  # 高：撞顶
    audio.Cue(T_BAR0, "sfx_bar_rise", -18, dur=T_GAN - T_BAR0),  # 标杆上升
    audio.Cue(_hit(95.22), "sfx_flip", -16),  # 杆：落位
]
