"""镜头 11–12（35.44–42.00）：白点长成画布 → 想明白一件事 → 不是我不行 → 对着一片空白做设计。

入口状态（35.44，接镜头 10 的白点）：全黑，画面正中一个白点（世界 (239–240, 106–107)，镜头 1.40 倍对准它）。
  白点就是画布中心 (240, 107)。镜头 10 还没做，它的结尾要停在这个画面上。
镜头 11：「后」白点先横向拉成线、再纵向撑开成画布，镜头同时退到全景；冷灰房间从黑里亮起。
镜头 12：37.86 硬切到 2.0 倍半身；「空」40.20（字起点 40.184 的最近帧）拉远到 1.0 全景。

出口状态（42.00，交给 s13_16，以 s13_16 现在的代码为准）：
- 镜头 (240, 128, 1.00) 全景；冷灰房间 COLD_WALL / COLD_FLOOR / COLD_LINE，地面线 y=214。
- 画布 (78,14)–(402,200) 白底黑边、右下阴影 #d3d0c7，腿在 x 150、330；光标 x 239–240、y 100–111，
  按 int(t*2)%2 闪烁（和 s13_16 同一个公式，所以 41.50–41.97 灭、42.00 亮）。
- hero x=240、脚底 228、2 倍：turn-back 倒放（去掉末尾 0.55 秒停顿帧）41.22–42.00，
  最后 0.24 秒是 turn-back 第 0 帧 == idle 第 0 帧 == view-front，接 s13_16 的 idle。影子 COLD_LINE。
环境声 amb_room_cold 由 audio.AMBIENCE 统一管（35.44 起），这里不起。
"""

from __future__ import annotations

from PIL import Image, ImageDraw

import sprites as sp
from audio import Cue
from core import (COLD_FLOOR, COLD_LINE, COLD_WALL, FEET_Y, FPS, H, HERO_S, INK, WHITE, W, Key, camera,
                  draw_hero, ease_out, lerp, progress, shoot)

SPAN = (35.44, 42.00)
ONE = 1 / FPS


def snap(t: float) -> float:
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T_HOU, T_XIANG, T_BAI, T_YI, T_SHI = 35.524, 36.164, 36.564, 36.724, 37.004
T_BU, T_KONG = 37.944, 40.184
T_CUT = 37.86  # 镜头 12 硬切
KONG = snap(T_KONG)  # 40.200：拉远到位的帧

# 镜头 11 的局部时刻（分镜，局部 = 全局 − 35.44）
T_LINE0, T_LINE1 = 35.52, 35.72  # 白点横向拉成线
T_OPEN1 = 35.96  # 纵向撑开成画布
T_LIGHT0, T_LIGHT1 = 35.74, 35.96  # 房间亮起（线性）
T_FINGER0, T_FINGER1 = 36.72, 37.00  # 举起食指，「事」停住

# 镜头 12（局部 = 全局 − 37.86）
T_SHAKE = 37.94
T_TURN = 38.80  # turn-back 1.33 秒，40.13 到位
T_TURN_BACK = 41.22  # 倒放 0.78 秒，42.00 回到正面

# ---------------------------------------------------------------- 画布（与 s13_16 一致）
CANVAS = (78, 14, 402, 200)
DOT = (239, 106, 240, 107)  # 画布正中
LEGS_X = (150, 330)
CANVAS_SHADOW = "#d3d0c7"
HERO_X = 240

CAM = camera(
    Key(SPAN[0], 240, 107, 1.40),  # 接镜头 10：白点在画面正中
    Key(T_LINE0, 240, 107, 1.40),
    Key(T_OPEN1, 240, 128, 1.00, "out"),  # 画布撑开的同时退到全景（风格预览 A）
    Key(T_CUT - 1e-4, 240, 128, 1.00),
    Key(T_CUT, 240, 190, 2.00),  # 镜头 12：硬切 2.0 倍半身，身后只露画布下缘
    Key(KONG - 0.26, 240, 190, 2.00),
    Key(KONG, 240, 128, 1.00, "out"),  # 「空」：拉远到位
    Key(SPAN[1], 240, 128, 1.00),
)


# ---------------------------------------------------------------- 画布
def canvas_rect(t: float) -> tuple[int, int, int, int] | None:
    """当前画布（或白点、白线）的像素范围，含端点。"""
    if t >= T_CUT:
        return CANVAS
    kx = progress(t, T_LINE0, T_LINE1, "out")
    ky = progress(t, T_LINE1, T_OPEN1, "out")
    x0, y0, x1, y1 = DOT
    return (round(lerp(x0, CANVAS[0], kx)), round(lerp(y0, CANVAS[1], ky)),
            round(lerp(x1, CANVAS[2], kx)), round(lerp(y1, CANVAS[3], ky)))


def draw_room(img: Image.Image, rect: tuple[int, int, int, int]) -> None:
    """冷灰房间、画布阴影和腿（这一层跟着灯光变暗）。"""
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 214], fill=COLD_WALL)
    d.rectangle([0, 214, W, H], fill=COLD_FLOOR)
    d.line([0, 214, W, 214], fill=COLD_LINE)
    x0, y0, x1, y1 = rect
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill=CANVAS_SHADOW)
    for lx in LEGS_X:
        if y1 + 3 <= 220:
            d.rectangle([lx, y1 + 3, lx + 2, 220], fill=INK)


def draw_canvas(img: Image.Image, t: float, rect: tuple[int, int, int, int], light: float) -> None:
    """白色画布本身（黑里也是亮的），黑边随灯光一起出现，光标 2Hz。"""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = rect
    if light > 0:
        d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle([x0, y0, x1, y1], fill=WHITE)
    if t >= T_OPEN1 and int(t * 2) % 2 == 0:  # 光标：和 s13_16 同一个公式
        d.rectangle([239, 100, 240, 111], fill=INK)


def darken(img: Image.Image, k: float) -> Image.Image:
    """按灯光亮度 k（0 全黑，1 原色）压暗 RGB，保留 alpha。"""
    if k >= 1:
        return img
    bands = img.split()
    rgb = [b.point(lambda v: round(v * k)) for b in bands[:3]]
    return Image.merge(img.mode, (*rgb, *bands[3:]))


# ---------------------------------------------------------------- 人物
def one_finger(k: float) -> sp.Sprite:
    """举起食指（占位：base-point 的水平手臂转成竖直向上）。k=0 垂手，k=1 举到头顶旁。

    # TODO 正式素材 hero_one_finger
    """
    spr = sp.action("point", 8 / FPS * k + (1 if k >= 1 else 0) * 2 / FPS, loop=False)
    if max(x for x, _, _ in spr.cells) <= 29:
        return spr
    cells = tuple(((29 + (y - 20), 20 - (x - 27)) if x >= 27 and 20 <= y <= 22 else (x, y)) + (c,)
                  for x, y, c in spr.cells)
    return sp.Sprite(cells, spr.ground, spr.anchor)


def hero_sprite(t: float) -> sp.Sprite:
    if t < T_CUT:  # 镜头 11
        if t < T_XIANG:
            return sp.action("idle", t - SPAN[0])
        if t < T_BAI:  # 「想」：思考歪头（think 第 10 帧起是第一个姿态）
            return sp.action("think", 10 / FPS + t - T_XIANG, loop=False)
        if t < T_FINGER0:  # 「白」：眼睛睁大（surprise 第 7 帧起睁眼）
            return sp.action("surprise", 7 / FPS + t - T_BAI, loop=False)
        return one_finger(progress(t, T_FINGER0, T_FINGER1, "out"))  # 「一」举食指，「事」停住
    if t < T_SHAKE:  # 镜头 12
        return sp.action("idle", t - T_CUT)
    if t < T_TURN:  # 「不是我不行」：摇头一次
        return sp.action("shake", t - T_SHAKE, loop=False)
    if t < T_TURN_BACK:  # 转成背面，「空」之前到位
        return sp.play_sequence("turn-back", t - T_TURN)
    frames = sp.sequence("turn-back")[:-1][::-1]  # 倒放，去掉末尾 0.55 秒停顿帧
    return _play(frames, t - T_TURN_BACK)


def _play(frames: tuple[tuple[sp.Sprite, float], ...], local: float) -> sp.Sprite:
    acc = 0.0
    for spr, dur in frames:
        acc += dur
        if local < acc:
            return spr
    return frames[-1][0]


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    rect = canvas_rect(t)
    light = 1.0 if t >= T_CUT else progress(t, T_LIGHT0, T_LIGHT1)
    world = Image.new("RGB", (W, H), "#000000")
    if light > 0:
        room = Image.new("RGB", (W, H))
        draw_room(room, rect)
        world = darken(room, light)
    draw_canvas(world, t, rect, light)
    if light > 0:  # 灯亮之前人物不出现在亮处
        hero = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_hero(hero, hero_sprite(t), HERO_X, FEET_Y, HERO_S, shadow=COLD_LINE)
        world.paste(darken(hero, light), (0, 0), hero)
    return shoot(world, CAM, t)


CUES: list[Cue] = [
    Cue(T_HOU - ONE, "sfx_expand", -18),  # 「后」白点展开
    Cue(T_BAI - ONE, "sfx_blip", -20, dur=0.08, pitch=1.5),  # 「白」睁眼（柔和、高音）
    Cue(T_KONG - ONE, "sfx_whoosh_out", -9, dur=0.30),  # 「空」拉远到位，②段重拍
]
