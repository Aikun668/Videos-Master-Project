"""镜头 17–19（57.24–70.52）：AI 后训练 → 拿大量高质量示范给模型看 → 看什么水平学出来就什么水平。

入口状态（57.24，接样片 clip_look.py 结尾）：
- 世界图 960×270，暖色画廊；房子墙 gallery.draw_house_wall(img, 0, 0) 在世界 x 0–480。
- 镜头 Key(57.24, 240, 150, 1.28)；hero 世界 x=240、脚底 228、2 倍，nod 收尾（sp.action('nod', t-56.30)）。
- 头顶灯泡沿用样片画法，57.30–57.44 往上收起消失。

镜头 17–18 的世界布局（世界坐标，地面线 214、脚底 228）：
- 示范卡墙在房子墙右边：3 张大金框卡 40×30，左上角 (490,22) 星、(560,22) 圆、(630,22) 房子。
- 「大量」飞上墙的 8 张小卡 20×16，左上角 (484+27i, 58)，i=0..7。
- hero 57.32–58.64 从 240 走到 364（屏幕 30%）；62.36–62.86 举着卡走到 436。
- bot 从 760 滚到 518（屏幕 62%），「步」58.88 停；62.40–62.80 再滚到 500 接卡。
- bot 的小画板 board (522,180)–(555,205)，「让」64.14 从地上弹起。

出口状态（70.52，交给 s20_22；全部是屏幕逻辑坐标 480×270，镜头 1.0，无缩放）：
- 竖线分屏：x=239–240 两列 INK，满高。左右两半都是暖墙 #f8efdb + 木地板 #d9c49a，地面线 y=214。
- 右半屏（镜头 18 的那个 bot）：中心 x=360、脚底 228、2 倍，
  BotPose(look=1, bright=True, knob=1, antenna_on=False, nod=0, roll=0)。
  · 输入卡 demo_card_gold：(280,54)–(323,87)（44×34，金框，里面一颗橙色五角星）。
  · 画板 board：(384,178)–(417,203)，腿到 y=228；板上画好的星星中心 (400,190) 半径 9，DARK_ORANGE。
  · bot 的笔：手臂从 bot 右肩 (372,214) 伸到笔头，笔尖停在星星最后一笔的终点。
  · 输入水位表：外框 x 248–256、内胆 y 30–150，填到 90%（水面 y=42）。
  · 输出水位表：外框 x 462–470，同样填到 90%（水面 y=42）。
  · level_link：从 x 257 到 x 461、y=42 的水平虚线（INK，3 实 2 空）。
- 左半屏（对照 bot）：中心 x=120、脚底 228、2 倍，BotPose(look=1, bright=False, knob=1)。
  · 输入卡 demo_card_scribble：(40,54)–(83,87)，灰框，里面一颗歪扭的灰色星星。
  · 画板 board：(144,178)–(177,203)；板上歪扭的灰星星中心约 (160,190)。
  · 输入/输出水位表外框 x 8–16 / 222–230，都填到 30%（水面 y=114）；虚线 y=114，从 x 17 到 x 221。
- 取景框在 67.03 已经收起，出口画面里没有取景框。
"""

from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

import gallery
import sprites as sp
from audio import Cue
from core import (DARK_ORANGE, FADED, FADED_LIGHT, FEET_Y, FPS, FRAME_BG, GOLD, GREY_LIGHT, GREY_MID, INK,
                  OUT_H, OUT_W, RED, WHITE, Key, VFStop, camera, draw_hero, draw_viewfinder_track,
                  ease_in_out, ease_out, lerp, progress, shoot)
from props import BOT_H, BOT_S, BOT_W, BotPose, draw_bot

SPAN = (57.24, 70.52)


def snap(t: float) -> float:
    """取最近帧（分镜：表里的时刻在实现时取最近帧）。"""
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T_AI, T_BU, T_JIAO, T_JIAN, T_TIAO = 57.324, 58.884, 59.124, 59.484, 60.244
T_NA, T_DA, T_GAO, T_SHI, T_LOOK18, T_RANG = 61.584, 61.784, 62.144, 62.864, 63.824, 64.144
T_GEI, T_LOOK19, T_SHUI, T_TA, T_DAZHI, T_PING = 66.044, 66.404, 67.044, 67.724, 68.524, 69.444
LOOK_A, LOOK_B = snap(T_LOOK18), snap(T_LOOK19)  # 63.833 / 66.400：取景框落到 1.0 倍的帧
VF_LEAD = 5 / FPS + 1e-4  # 0.16 秒取整 5 帧：起步帧 1.9 倍（弱档 1.4 倍），第 5 帧落定；+1e-4 防浮点误差吞掉起步帧
ONE = 1 / FPS

# ---------------------------------------------------------------- 世界布局（镜头 17–18）
WORLD_W, WORLD_H = 960, 270
SHADOW = "#c2a978"  # 和样片人物接地影同色
HERO_X0, HERO_X1, HERO_X2 = 240, 364, 436
BOT_X_IN, BOT_X1, BOT_X2 = 760, 518, 500
BIG_W, BIG_H = 40, 30
BIG_CARDS = ((490, 22, "star"), (560, 22, "circle"), (630, 22, "house"))
CARD_W, CARD_H = 20, 16
ROW_MOTIFS = ("star", "circle", "house", "star", "house", "circle", "star", "house")
ROW_CARDS = tuple((484 + 27 * i, 58, m) for i, m in enumerate(ROW_MOTIFS))
EASEL_W, EASEL_H = 34, 26
EASEL18 = (522, 180)  # 镜头 18 画板左上角
STAR_R = 9

T_WALK0, T_WALK1 = 57.32, 58.64  # hero 跟着走到左 30%
T_ROLL0, T_STOP = 57.40, snap(T_BU)  # bot 滚进来，「步」停
T_POINT0 = snap(T_JIAN) - 8 / FPS  # point 动作第 8 帧伸出手臂，对齐「监」
T_HOLD = snap(T_NA)  # 「拿」举起一叠卡
T_WALK2, T_PRESENT = 62.36, snap(T_SHI)  # 走向 bot，「示范」把卡举到 bot 面前
T_ROLL2_0, T_ROLL2_1 = 62.40, 62.80
FLY_GAP, FLY_DUR = 0.05, 0.24
T_DRAW18_0, T_DRAW18_1 = 64.38, 64.98  # 「照着学」画星星
T_DRAW19_0, T_DRAW19_1 = snap(T_TA), 69.08
T_SPLIT0, T_SPLIT1 = snap(T_GEI), snap(T_GEI) + 0.20

CAM = camera(
    Key(57.24, 240, 150, 1.28),
    Key(T_WALK0, 240, 150, 1.28),
    Key(57.72, 460, 135, 1.00),  # 「AI」：向右平移 220，房子墙滑出、示范墙入画
    Key(T_WALK2, 460, 135, 1.00),
    Key(LOOK_A - 0.24, 470, 135, 1.00),  # 跟着人物轻轻漂一点
    Key(LOOK_A, 482, 174, 1.40, "out"),  # 「看」：推到卡片和机器人眼睛之间，字起点到位
    Key(snap(T_RANG) + 0.08, 482, 174, 1.40),
    Key(65.96, 490, 152, 1.15),  # 缓慢退回 1.15
)


# ---------------------------------------------------------------- 星星与卡片
def star_points(cx: float, cy: float, r: float, wobbly: bool = False) -> list[tuple[float, float]]:
    """五角星一笔画的 6 个顶点（0→2→4→1→3→0）。wobbly 是潦草版：顶点歪、收不了口。"""
    outer = [(cx + r * math.cos(math.radians(-90 + 72 * k)), cy + r * math.sin(math.radians(-90 + 72 * k)))
             for k in range(5)]
    pts = [outer[i] for i in (0, 2, 4, 1, 3, 0)]
    if not wobbly:
        return pts
    jitter = ((1.5, -2.0), (-2.5, 1.5), (2.0, 2.5), (-1.5, -2.5), (3.0, -1.0), (3.0, 3.0))
    return [(x + dx * r / 10, y + dy * r / 10) for (x, y), (dx, dy) in zip(pts, jitter)]


def partial_path(pts: list[tuple[float, float]], p: float) -> list[tuple[float, float]]:
    """按长度截取折线的前 p 部分（笔尖走过的地方才有线）。"""
    segs = list(zip(pts, pts[1:]))
    lens = [math.dist(a, b) for a, b in segs]
    left = max(0.0, min(1.0, p)) * sum(lens)
    out = [pts[0]]
    for (a, b), n in zip(segs, lens):
        if left >= n:
            out.append(b)
            left -= n
            continue
        k = left / n if n else 0
        out.append((lerp(a[0], b[0], k), lerp(a[1], b[1], k)))
        break
    return out


def draw_star(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: str,
              p: float = 1.0, wobbly: bool = False) -> tuple[float, float]:
    """画星星（可以只画一部分），返回笔尖位置。卡片上和画板上用的是同一个函数，形状一致。"""
    path = partial_path(star_points(cx, cy, r, wobbly), p)
    if len(path) > 1:
        d.line([(round(x), round(y)) for x, y in path], fill=color, width=1)
    return path[-1]


def draw_motif(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, motif: str, faded: bool) -> None:
    cx, cy, r = x + w / 2, y + h / 2, min(w, h) * 0.36
    if motif == "star":
        draw_star(d, cx, cy, r, FADED if faded else DARK_ORANGE, wobbly=faded)
    elif motif == "circle":
        d.ellipse([round(cx - r), round(cy - r), round(cx + r), round(cy + r)], outline="#3b6fd8")
    else:  # 小房子
        bw = round(r * 1.2)
        top = round(cy - r * 0.2)
        d.rectangle([round(cx - bw / 2), top, round(cx + bw / 2), round(cy + r)], fill=RED)
        d.polygon([(round(cx - bw / 2 - 2), top), (round(cx), round(cy - r)), (round(cx + bw / 2 + 2), top)], fill=INK)


def draw_card(img: Image.Image, x: int, y: int, w: int, h: int, motif: str,
              scribble: bool = False, flash: bool = False) -> None:
    """demo_card_gold（金框）/ demo_card_scribble（灰框潦草卡）。flash 时金框亮成白色。"""
    d = ImageDraw.Draw(img)
    frame = WHITE if flash else (FADED_LIGHT if scribble else GOLD)
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=INK)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=frame)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 4], fill=FRAME_BG)
    draw_motif(d, x + 3, y + 3, w - 6, h - 6, motif, scribble)


def card_box(x: float, y: float, w: int = CARD_W, h: int = CARD_H) -> tuple[float, float, float, float]:
    return (x, y, x + w - 1, y + h - 1)


# ---------------------------------------------------------------- 画板、笔、机器人
def draw_easel(img: Image.Image, x0: int, y0: int, rise: float = 1.0) -> None:
    """bot_easel：小画板 + 两条腿。rise<1 时从地上弹起（板子偏低、腿短）。"""
    d = ImageDraw.Draw(img)
    dy = round(18 * (1 - rise))
    by0, by1 = y0 + dy, y0 + EASEL_H - 1 + dy
    for lx in (x0 + 4, x0 + EASEL_W - 6):
        d.rectangle([lx, by1, lx + 1, FEET_Y - 1], fill=INK)
    d.rectangle([x0, by0, x0 + EASEL_W - 1, by1], fill=INK)
    d.rectangle([x0 + 1, by0 + 1, x0 + EASEL_W - 2, by1 - 1], fill=WHITE)


def easel_star_center(x0: int, y0: int) -> tuple[float, float]:
    return x0 + EASEL_W / 2 - 1, y0 + EASEL_H / 2 - 1


def draw_pen_arm(img: Image.Image, shoulder: tuple[float, float], tip: tuple[float, float]) -> None:
    """bot_pen：伸缩手臂从右肩连到笔杆，笔尖在 tip。"""
    d = ImageDraw.Draw(img)
    tx, ty = round(tip[0]), round(tip[1])
    top = (tx + 3, ty - 7)
    d.line([(round(shoulder[0]), round(shoulder[1])), top], fill=INK, width=2)
    d.line([(tx, ty), top], fill=RED, width=2)
    d.point((tx, ty), fill=INK)
    d.rectangle([top[0] - 1, top[1] - 1, top[0] + 1, top[1] + 1], fill=GREY_LIGHT, outline=INK)


def bot_shoulder_r(x: float, feet_y: float = FEET_Y) -> tuple[float, float]:
    ox, oy = round(x - BOT_W * BOT_S / 2), round(feet_y - BOT_H * BOT_S)
    return ox + 15 * BOT_S, oy + 15 * BOT_S


def draw_bot_grounded(img: Image.Image, x: float, pose: BotPose) -> None:
    ImageDraw.Draw(img).rectangle([round(x) - 14, FEET_Y, round(x) + 14, FEET_Y + 1], fill=SHADOW)
    draw_bot(img, x, FEET_Y, pose)


# ---------------------------------------------------------------- 人物
GOLD_SKIN = "#ffe078"


def hand_point(spr: sp.Sprite, x: float, feet_y: float = FEET_Y, s: int = 2) -> tuple[int, int]:
    """精灵最右边那只手（y≥18 的肤色格）的世界坐标；卡片挂在这里，跟手走。"""
    cells = [(cx, cy) for cx, cy, col in spr.cells if col == GOLD_SKIN and cy >= 18]
    hx, hy = max(cells) if cells else (spr.anchor, spr.ground - 4)
    return round(x + (hx - spr.anchor) * s), round(feet_y - (spr.ground - hy) * s)


def walk_right(local: float) -> sp.Sprite:
    frames = sp.sequence("walk-right")
    return frames[int(local / frames[0][1]) % len(frames)][0]


def raise_arm(spr: sp.Sprite) -> sp.Sprite:
    """base-point 的手臂是水平的；把伸出去的那截（x≥27、y 20–22）错切成 45° 指向右上方的示范墙。"""
    if max(x for x, _, _ in spr.cells) <= 29:  # 手臂还没伸出（垂手帧不动）
        return spr
    cells = tuple((x, y - (x - 26) if x >= 27 and 20 <= y <= 22 else y, c) for x, y, c in spr.cells)
    return sp.Sprite(cells, spr.ground, spr.anchor)


def hold_pose(t: float) -> sp.Sprite:
    """举卡姿态：base-gesture 抬手段（第 9–46 帧手位不变）来回播放，身上有细小动作但手不动。

    # TODO 正式素材 hero_hold_card
    """
    i = int((t - T_HOLD) * FPS)
    k = 12 + abs((i % 64) - 32)  # 12..44 往返
    return sp.action("gesture", k / FPS, loop=False)


def hero_state(t: float) -> tuple[sp.Sprite, float, str]:
    """返回 (精灵, 世界 x, 手里拿的东西：'' / 'stack' / 'card')。"""
    if t < T_WALK0:
        return sp.action("nod", t - 56.30, loop=False), HERO_X0, ""
    if t < T_WALK1:
        x = lerp(HERO_X0, HERO_X1, progress(t, T_WALK0, T_WALK1))
        return walk_right(t - T_WALK0), x, ""
    if t < T_POINT0:
        return sp.view("view-right"), HERO_X1, ""  # 停下，看着滚进来的 bot
    if t < T_POINT0 + 2.0:
        return raise_arm(sp.action("point", t - T_POINT0, loop=False)), HERO_X1, ""  # 「监」指向示范墙
    if t < T_HOLD:
        return sp.action("idle", t - T_POINT0 - 2.0), HERO_X1, ""
    if t < T_WALK2:
        return hold_pose(t), HERO_X1, "stack"
    if t < T_PRESENT:
        x = lerp(HERO_X1, HERO_X2, progress(t, T_WALK2, T_PRESENT))
        return walk_right(t - T_WALK2), x, "card"
    return hold_pose(t), HERO_X2, "card"


def held_card_xy(hand: tuple[int, int]) -> tuple[int, int]:
    """卡片左下角捏在手里：卡片左边在手右侧 1 像素（避开脸），底边在手的上沿。"""
    return hand[0] + 1, hand[1] - CARD_H


def draw_grip(img: Image.Image, hand: tuple[int, int]) -> None:
    """手指压在卡片下沿上，避免卡片看起来是飘着的。"""
    d = ImageDraw.Draw(img)
    d.rectangle([hand[0] - 1, hand[1] - 3, hand[0] + 2, hand[1]], fill=INK)
    d.rectangle([hand[0], hand[1] - 2, hand[0] + 1, hand[1] - 1], fill=GOLD_SKIN)


def launch_time(i: int) -> float:
    return snap(T_DA) + i * FLY_GAP


def stack_count(t: float) -> int:
    return max(1, 9 - sum(1 for i in range(len(ROW_CARDS)) if t >= launch_time(i)))


def draw_hero_with_card(img: Image.Image, t: float) -> tuple[int, int] | None:
    """画人物和手里的卡（卡片单独成层叠在手上）。返回手里那张卡的左上角。"""
    spr, x, held = hero_state(t)
    draw_hero(img, spr, x, shadow=SHADOW)
    if not held:
        return None
    hand = hand_point(spr, x)
    cx, cy = held_card_xy(hand)
    layers = min(3, stack_count(t)) if held == "stack" else 1
    for j in range(layers - 1, -1, -1):
        draw_card(img, cx + j, cy - j, CARD_W, CARD_H, "star")
    draw_grip(img, hand)
    return cx, cy


# ---------------------------------------------------------------- 镜头 17–18 的世界
def draw_bulb(img: Image.Image, t: float) -> None:
    """样片里「懂」的灯泡（同一画法）；57.30–57.44 往上收起消失。"""
    k = progress(t, 57.30, 57.44)
    if k >= 1:
        return
    d = ImageDraw.Draw(img)
    cx, top = HERO_X0, FEET_Y - 23 * 2 - 30 - round(10 * ease_out(k))
    if k == 0:
        d.ellipse([cx - 16, top - 8, cx + 16, top + 26], fill="#fffbe8")
    d.rectangle([cx - 8, top, cx + 8, top + 16], fill=INK)
    d.rectangle([cx - 6, top + 2, cx + 6, top + 14], fill=GOLD)
    d.rectangle([cx - 3, top + 4, cx - 1, top + 7], fill=WHITE)
    d.rectangle([cx - 4, top + 17, cx + 4, top + 21], fill=GREY_MID)
    d.rectangle([cx - 4, top + 19, cx + 4, top + 19], fill=INK)


@lru_cache(maxsize=1)
def static_world() -> Image.Image:
    img = Image.new("RGB", (WORLD_W, WORLD_H))
    gallery.draw_warm_room(img)
    gallery.draw_house_wall(img, 0, 0)
    for x, y, m in BIG_CARDS:
        draw_card(img, x, y, BIG_W, BIG_H, m)
    return img


def flash_time(x_center: float) -> float:
    """「高质量」：金框从左到右依次亮一下。"""
    return snap(T_GAO) + 0.36 * (x_center - 484) / 211


def is_flashing(t: float, x_center: float) -> bool:
    return 0 <= t - flash_time(x_center) < 3 / FPS


def draw_wall_cards(img: Image.Image, t: float, stack_xy: tuple[int, int]) -> None:
    """三张大卡的亮框 + 8 张从叠里飞起、依次钉上墙的小卡。"""
    for x, y, m in BIG_CARDS:
        if is_flashing(t, x + BIG_W / 2):
            draw_card(img, x, y, BIG_W, BIG_H, m, flash=True)
    for i, (x, y, m) in enumerate(ROW_CARDS):
        t0 = launch_time(i)
        if t < t0:
            continue
        k = (t - t0) / FLY_DUR
        if k < 1:  # 飞行中：向上的弧线
            e = ease_out(k)
            fx = lerp(stack_xy[0], x, e)
            fy = lerp(stack_xy[1], y, e) - 26 * math.sin(math.pi * e)
            draw_card(img, round(fx), round(fy), CARD_W, CARD_H, m)
            continue
        bounce = -1 if t - t0 - FLY_DUR < 2 / FPS else 0
        draw_card(img, x, y + bounce, CARD_W, CARD_H, m, flash=is_flashing(t, x + CARD_W / 2))


def bot_x18(t: float) -> float:
    if t < T_STOP:
        return lerp(BOT_X_IN, BOT_X1, ease_out(progress(t, T_ROLL0, T_STOP)))
    k = (t - T_STOP) / 0.36
    if k < 1:  # 「步」停下，前后晃 2 像素
        return BOT_X1 - round(2 * math.sin(2 * math.pi * k) * (1 - k))
    return lerp(BOT_X1, BOT_X2, ease_in_out(progress(t, T_ROLL2_0, T_ROLL2_1)))


def bot_pose18(t: float, x: float) -> BotPose:
    look = 1 if t >= snap(T_RANG) else (-1 if t >= snap(T_JIAO) else 0)
    tiao = snap(T_TIAO)
    lamp = tiao <= t < tiao + 0.17 or LOOK_A <= t < LOOK_A + 0.13
    return BotPose(look=look, bright=t >= LOOK_A, knob=int(t >= tiao), antenna_on=lamp,
                   roll=(BOT_X_IN - x) / BOT_S)


def draw_bot_drawing18(img: Image.Image, t: float, x: float) -> None:
    """「让它」：画板弹起、bot 提笔；「照着学」：星星一笔一笔画出来。"""
    t0 = snap(T_RANG)
    if t < t0:
        return
    ex, ey = EASEL18
    draw_easel(img, ex, ey, ease_out(progress(t, t0, t0 + 0.16)))
    if t < t0 + 0.16:
        return
    scx, scy = easel_star_center(ex, ey)
    p = progress(t, T_DRAW18_0, T_DRAW18_1)
    tip = draw_star(ImageDraw.Draw(img), scx, scy, STAR_R, DARK_ORANGE, p)
    shoulder = bot_shoulder_r(x)
    reach = ease_out(progress(t, t0 + 0.08, T_DRAW18_0))
    pen = (lerp(shoulder[0] + 4, tip[0], reach), lerp(shoulder[1] - 6, tip[1], reach))
    draw_pen_arm(img, shoulder, pen)


def world_frame(t: float) -> Image.Image:
    img = static_world().copy()
    stack_xy = held_card_xy(hand_point(hold_pose(T_HOLD), HERO_X1))
    draw_wall_cards(img, t, stack_xy)
    bx = bot_x18(t)
    draw_bot_grounded(img, bx, bot_pose18(t, bx))
    held = draw_hero_with_card(img, t)
    draw_bot_drawing18(img, t, bx)
    draw_bulb(img, t)
    if held is not None and t >= LOOK_A - VF_LEAD:
        box = card_box(*held)
        draw_viewfinder_track(img, t, [VFStop(LOOK_A, box, VF_LEAD)], t_end=snap(T_RANG))
    return shoot(img, CAM, t)


# ---------------------------------------------------------------- 镜头 19：分屏
HALF_W = 240
H_CARD = (40, 54, 44, 34)  # 输入卡 x, y, w, h（半屏坐标）
H_BOT_X = 120
H_EASEL = (144, 178)
G_IN_X, G_OUT_X, G_W, G_TOP, G_BOT = 8, 222, 8, 30, 150
LEVELS = (0.30, 0.90)  # 左（潦草卡）、右（金框卡）
GAUGE_FILL = "#3b6fd8"
HALF_CAM = camera(  # 弱档"看"的小推近：绕输入卡中心放大，字起点到位
    Key(LOOK_B - VF_LEAD, 0, 0, 1.00),
    Key(LOOK_B, 0, 0, 1.06, "out"),
    Key(66.90, 0, 0, 1.06),
    Key(67.40, 0, 0, 1.00),
)


def gauge_y(level: float) -> float:
    return G_BOT - level * (G_BOT - G_TOP)


def draw_gauge(d: ImageDraw.ImageDraw, x0: int, level: float) -> None:
    """level_gauge：竖条水位表，左侧 4 根刻度。"""
    d.rectangle([x0, G_TOP - 1, x0 + G_W, G_BOT + 1], fill=INK)
    d.rectangle([x0 + 1, G_TOP, x0 + G_W - 1, G_BOT], fill=WHITE)
    if level > 0:
        d.rectangle([x0 + 1, round(gauge_y(level)), x0 + G_W - 1, G_BOT], fill=GAUGE_FILL)
    for q in (0.25, 0.5, 0.75):
        y = round(gauge_y(q))
        d.line([x0 + 1, y, x0 + 3, y], fill=INK)


def dashed(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], color: str) -> None:
    """沿折线画 3 实 2 空的虚线。"""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b)))
        for s in range(n + 1):
            if (acc + s) % 5 < 3:
                d.point((round(lerp(a[0], b[0], s / n)), round(lerp(a[1], b[1], s / n))), fill=color)
        acc += n


def draw_link(d: ImageDraw.ImageDraw, t: float, y_in: float, y_out: float) -> None:
    """level_link：输入到输出的虚线，「大致」长出来，「平」从弯折拉直成水平线。"""
    if t < snap(T_DAZHI):
        return
    k = ease_out(progress(t, snap(T_PING) - 4 / FPS, snap(T_PING)))
    bend = 12 * (1 - k)
    x0, x1 = G_IN_X + G_W + 1, G_OUT_X - 1
    pts = [(x0, y_in), (lerp(x0, x1, 1 / 3), y_in + bend), (lerp(x0, x1, 2 / 3), y_out - bend), (x1, y_out)]
    grow = ease_out(progress(t, snap(T_DAZHI), snap(T_DAZHI) + 0.30))
    gold = 0 <= t - snap(T_PING) < 0.20
    dashed(d, partial_path(pts, grow), DARK_ORANGE if gold else INK)


def half_levels(t: float, side: int) -> tuple[float, float]:
    lv = LEVELS[side]
    lin = lv * ease_out(progress(t, snap(T_SHUI), snap(T_SHUI) + 0.32))
    lout = lv * ease_out(progress(t, snap(T_DAZHI), snap(T_DAZHI) + 0.80))
    return lin, lout


def half_image(t: float, side: int) -> Image.Image:
    """一个半屏的逻辑画面（240×270）。side 0 = 左（潦草卡），1 = 右（金框卡）。两边动作完全同步。"""
    img = Image.new("RGB", (HALF_W, WORLD_H))
    gallery.draw_warm_room(img)
    d = ImageDraw.Draw(img)
    cx, cy, cw, ch = H_CARD
    draw_card(img, cx, cy, cw, ch, "star", scribble=side == 0)
    lin, lout = half_levels(t, side)
    draw_gauge(d, G_IN_X, lin)
    draw_gauge(d, G_OUT_X, lout)
    draw_link(d, t, gauge_y(lin), gauge_y(lout))
    ex, ey = H_EASEL
    draw_easel(img, ex, ey)
    drawing = t >= T_DRAW19_0
    draw_bot_grounded(img, H_BOT_X, BotPose(look=1 if drawing else -1, bright=side == 1, knob=1))
    scx, scy = easel_star_center(ex, ey)
    color = DARK_ORANGE if side == 1 else FADED
    tip = draw_star(d, scx, scy, STAR_R, color, progress(t, T_DRAW19_0, T_DRAW19_1), wobbly=side == 0)
    shoulder = bot_shoulder_r(H_BOT_X)
    reach = ease_out(progress(t, T_DRAW19_0 - 0.20, T_DRAW19_0))  # 「它」之前笔收在胸前，落笔前才伸过去
    draw_pen_arm(img, shoulder, (lerp(shoulder[0] + 4, tip[0], reach), lerp(shoulder[1] - 6, tip[1], reach)))
    draw_viewfinder_track(img, t, [VFStop(LOOK_B, (cx, cy, cx + cw - 1, cy + ch - 1), VF_LEAD, weak=True)],
                          t_end=snap(T_SHUI) - ONE)
    return img


def zoom_half(img: Image.Image, t: float) -> Image.Image:
    """以半屏中线、脚底为不动点放大：推近时脚不进字幕区，两根水位表不出画；再最近邻放大到 960×1080。"""
    z = HALF_CAM.at(t)[2]
    fx, fy = HALF_W / 2, FEET_Y
    x0, y0 = fx - fx / z, fy - fy / z
    return img.resize((OUT_W // 2, OUT_H), Image.NEAREST, box=(x0, y0, x0 + HALF_W / z, y0 + WORLD_H / z))


def split_frame(t: float) -> Image.Image:
    out = Image.new("RGB", (OUT_W, OUT_H))
    out.paste(zoom_half(half_image(t, 0), t), (0, 0))
    out.paste(zoom_half(half_image(t, 1), t), (OUT_W // 2, 0))
    k = ease_out(progress(t, T_SPLIT0, T_SPLIT1))
    if k < 1:  # 「给」：左右场景从中线向两边擦出，压在镜头 18 的最后画面上
        base = world_frame(t)
        w = round(k * OUT_W / 2)
        if w > 0:
            base.paste(out.crop((OUT_W // 2 - w, 0, OUT_W // 2 + w, OUT_H)), (OUT_W // 2 - w, 0))
        out = base
    h = round(k * OUT_H / 2)
    ImageDraw.Draw(out).rectangle([239 * 4, OUT_H // 2 - h, 241 * 4 - 1, OUT_H // 2 + h], fill=INK)
    return out


# ---------------------------------------------------------------- 入口
def frame(t: float) -> Image.Image:
    return split_frame(t) if t >= T_SPLIT0 else world_frame(t)


CUES: list[Cue] = [
    Cue(T_AI, "sfx_whoosh_in", -20),  # 「AI」平移
    Cue(T_ROLL0, "sfx_robot_roll", -20, dur=snap(T_BU) - T_ROLL0),
    Cue(T_TIAO - ONE, "sfx_knob", -12),  # 「调」旋钮转一格，镜头 17 重拍
    Cue(T_DA - ONE, "sfx_card_shuffle", -18, dur=0.72),  # 「大量」卡片飞散
    Cue(T_GAO - ONE, "sfx_sparkle", -16),  # 「高」金框亮起
    Cue(T_ROLL2_0, "sfx_robot_roll", -22, dur=T_ROLL2_1 - T_ROLL2_0),
    Cue(T_LOOK18 - ONE, "sfx_shutter", -10),  # 「看」中档，镜头 18 重拍
    Cue(T_RANG - ONE, "sfx_pop", -20),  # 画板弹起
    Cue(T_DRAW18_0, "sfx_pen", -18, dur=T_DRAW18_1 - T_DRAW18_0),
    Cue(T_LOOK19 - ONE, "sfx_shutter", -16),  # 「看」弱档
    Cue(T_DRAW19_0, "sfx_pen", -18, dur=T_DRAW19_1 - T_DRAW19_0),
    Cue(T_PING - ONE, "sfx_flip", -12),  # 「平」虚线拉直，镜头 19 重拍
]
