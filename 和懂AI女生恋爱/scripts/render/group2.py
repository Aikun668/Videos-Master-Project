# -*- coding: utf-8 -*-
"""第二组：镜头 5–8（全局 14.90–33.64 秒）的逐帧画面。

衔接：第一组成片是第 0–446 帧（最后一帧 14.867 秒），第二组从第 447 帧（14.900 秒）开始。
时间全部用全局秒，与分镜文档卡点表一致。分屏的相机、竖线、明暗规则与镜头 4 相同。
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

import props as P
import props2 as Q
import sprites as S
import world as Wd
from canvas import (OUT_H, OUT_W, View, blit_rows, ease_in, ease_in_out, ease_out, hex_rgb,
                    lerp, pal_key, pop_scale, prog, tile, vignette)

FPS = 30
START = 447 / FPS
SHOTS = [(START, 21.52), (21.52, 27.04), (27.04, 30.40), (30.40, 33.64)]
END = SHOTS[-1][1]
G = Wd.GROUND
MT = Wd.MATTRESS_TOP

H_PAL, SHE_PAL = S.HERO_PAL, S.SHE_PAL
GB_PAL, GG_PAL = Wd.gray_pal(H_PAL), Wd.gray_pal(SHE_PAL)
NIGHT = hex_rgb("#2b2340")
HN_PAL, SN_PAL = S.tint_pal(H_PAL, NIGHT, 0.28), S.tint_pal(SHE_PAL, NIGHT, 0.28)
LAPTOP_NIGHT = S.tint_pal(P.LAPTOP_PAL, NIGHT, 0.28)

# 分屏相机（与镜头 4 相同）
LEFT_CAM, RIGHT_CAM, SPLIT_Z = (80, 45), (82, 45), 1.25


# ---------------------------------------------------------------- 姿态
@lru_cache(maxsize=1)
def poses() -> dict:
    h, s = S.hero(), S.she_poses()
    lib_turn = S.lib_frames("turn-right")
    return {
        "h_stand_r": h.offer_r[0], "h_offer_r": h.offer_r, "h_front": h.front,
        "h_left": S.lib_still("view-left"), "h_walk_l": S.lib_frames("walk-left", walk=True),
        "h_sit_r": S.lib_frames("sit")[2], "h_crouch_r": h.crouch_r,
        "s_stand_l": s.offer_l[0], "s_offer_l": s.offer_l, "s_front": s.front,
        "s_turn_away": [s.front, S.she(lib_turn[1], "front"), S.she(lib_turn[2], "right")],
        "s_crouch_l": S.she(S.mirror(S.lib_frames("sit")[1]), "left"),
    }


@lru_cache(maxsize=64)
def _palm_col(rows: tuple[str, ...], facing: str) -> tuple[float, float]:
    cand = [(x, y) for y in range(20, 25) for x, c in enumerate(rows[y]) if c == "y"]
    x, y = (max if facing == "right" else min)(cand, key=lambda p: p[0])
    return x + 0.5, y + 0.5


def palm(pose: S.Pose, foot_x: float, facing: str, dy: float = 0.0) -> tuple[float, float]:
    col, row = _palm_col(pose.rows, facing)
    ox, oy = Wd.char_origin(pose, foot_x)
    return ox + col, oy + row + dy


@lru_cache(maxsize=8)
def crossed_arms(p: S.Pose) -> S.Pose:
    """抱臂（朝右侧面帧）：胸前横一道袖子，手在前端。"""
    rows = [list(r) for r in p.rows]
    for x in range(15, 28):
        rows[20][x] = "#"
        rows[22][x] = "#"
        rows[21][x] = "b"
    rows[21][15], rows[21][27] = "#", "#"
    rows[21][25], rows[21][26] = "y", "y"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_arms")


def blit_pose_rows(v: View, rows: tuple[str, ...], pal: dict, x: float, y: float) -> None:
    v.blit(tile(rows, pal_key(pal)), x, y)


# ---------------------------------------------------------------- 分屏
def split_weights(t: float, to_left: float, to_right: float) -> tuple[float, float]:
    """镜头开头 to_left 起 0.12 秒左侧变亮；to_right 起 0.12 秒右侧变亮（与镜头 4 同一公式）。"""
    sw = 1 - ease_out(prog(t, to_left, to_left + 0.12)) + ease_out(prog(t, to_right, to_right + 0.12))
    return 1 - 0.6 * sw, 0.4 + 0.6 * sw


def compose_split(left: np.ndarray, right: np.ndarray, wl: float, wr: float) -> np.ndarray:
    frame = np.concatenate([left.astype(np.float32) * wl, right.astype(np.float32) * wr], axis=1)
    frame[:, OUT_W // 2 - 6:OUT_W // 2 + 6] = 255
    return np.clip(frame * vignette(), 0, 255).astype(np.uint8)


def half_view(bg, cam, shake: float = 0.0) -> View:
    return View(bg, cam[0], cam[1] + shake, SPLIT_Z, OUT_W // 2, OUT_H)


# ---------------------------------------------------------------- 镜头 5 · 14.90–21.52
S5_BOY_X, S5_GIRL_X = 70.0, 94.0       # 左半屏（与右半屏的 hero/she 同一屏幕位置）
S5_HERO_X, S5_SHE_X = 72.0, 96.0
S5_ROSE = 15.52                         # 花到 gray_girl 手里（「收」）
S5_TEARS = (17.04, 17.72)               # 「稀」
S5_SWITCH = 17.72                       # 右半屏亮（「她」17.84）
S5_CARD = 18.40                         # 卡到 she 手里（「充」）
S5_FLIP = (18.52, 18.64)                # 翻到「$200」（「200」18.64）
S5_JUMP = (19.92, 19.98, 20.16)         # 下蹲、起跳、抱上（「抱」）
S5_KISS = (20.80, 20.96, 21.20)         # 亲、三、口
S5_HUG_X = 90.0


def _offer_seq(t: float, t_reach: float, frames: list, back: float = 0.22) -> S.Pose:
    """递手：t_reach 前 0.12 秒俯身，t_reach 伸到位，保持 back 秒后收回。"""
    if t < t_reach - 0.12 or t >= t_reach + back + 0.08:
        return frames[0]
    if t < t_reach or t >= t_reach + back:
        return frames[1]
    return frames[2]


def shot5_left(t: float) -> np.ndarray:
    pz = poses()
    v = half_view(Wd.gray_room(), LEFT_CAM)
    boy = _offer_seq(t, S5_ROSE - 0.10, pz["h_offer_r"])
    girl = _offer_seq(t, S5_ROSE, pz["s_offer_l"], 0.12)
    # 玫瑰：先在男生手上，到「收」那一帧换到女生手上（花茎底端绑在掌心）
    if t < S5_ROSE:
        rx, ry = palm(boy, S5_BOY_X, "right")
        rx += 1.5 if boy is pz["h_offer_r"][2] else 0.0
    else:
        rx, ry = palm(girl, S5_GIRL_X, "left")
        rx -= 1.5 if girl is pz["s_offer_l"][2] else 0.0
    if S5_TEARS[0] - 0.04 <= t < S5_SWITCH + 0.12:
        girl = S.eyes_closed(girl)
    Wd.draw_char(v, boy, GB_PAL, S5_BOY_X)
    Wd.draw_char(v, girl, GG_PAL, S5_GIRL_X)
    Q.draw_rose(v, rx, ry + 1)
    if S5_TEARS[0] <= t < S5_TEARS[1]:
        ox, oy = Wd.char_origin(girl, S5_GIRL_X)
        Q.draw_tears(v, ox + 13.5, oy + 14, t - S5_TEARS[0], hex_rgb("#f2f4ff"), G)
    return v.finish()


def _card_pos(t: float, hero_p, she_p) -> tuple[float, float] | None:
    if t < S5_CARD - 0.28:
        return None
    if t < S5_CARD:
        x, y = palm(hero_p, S5_HERO_X, "right")
        return x + 3, y - 2
    if t < S5_JUMP[0]:
        hx, hy = palm(she_p, S5_SHE_X, "left")
        p = ease_out(prog(t, S5_CARD + 0.08, S5_CARD + 0.24))
        return lerp(hx - 3, S5_SHE_X - 8, p), lerp(hy - 2, G - 6, p)
    return None


def shot5_right(t: float) -> np.ndarray:
    pz = poses()
    v = half_view(Wd.bg_room(), RIGHT_CAM)
    hugging = t >= S5_JUMP[2]
    hero_p = pz["h_front"] if hugging else _offer_seq(t, S5_CARD - 0.06, pz["h_offer_r"], 0.14)
    Wd.draw_char(v, hero_p, H_PAL, S5_HERO_X)
    if hugging:
        _kiss_marks(v, t)
    if t < S5_JUMP[0]:
        she_p = _offer_seq(t, S5_CARD, pz["s_offer_l"], 0.08)
        Wd.draw_char(v, she_p, SHE_PAL, S5_SHE_X)
    elif t < S5_JUMP[1]:
        she_p = pz["s_crouch_l"]
        Wd.draw_char(v, she_p, SHE_PAL, S5_SHE_X)
    elif not hugging:
        p = prog(t, S5_JUMP[1], S5_JUMP[2])
        she_p = pz["s_offer_l"][2]
        Wd.draw_char(v, she_p, SHE_PAL, lerp(S5_SHE_X, S5_HUG_X, ease_in_out(p)),
                     dy=-2 - 7 * math.sin(math.pi * p))
    else:
        she_p = pz["s_offer_l"][2]
        lean = 1.0 if any(k <= t < k + 0.12 for k in S5_KISS) else 0.0
        Wd.draw_char(v, she_p, SHE_PAL, S5_HUG_X - lean, dy=-2, shadow=False)
    pos = _card_pos(t, hero_p, she_p)
    if pos is not None:
        Q.draw_card(v, pos[0], pos[1], ease_in_out(prog(t, *S5_FLIP)))
    _kiss_hearts(v, t)
    return v.finish()


KISS_MARKS = ((75.0, G - 10.0), (77.0, G - 12.5), (74.0, G - 13.5))
KISS_HEARTS = ((58.0, G - 17.0, 0.8), (54.5, G - 24.0, 0.8), (58.5, G - 32.0, 1.15))


def _kiss_marks(v: View, t: float) -> None:
    for k, (x, y) in zip(S5_KISS, KISS_MARKS):
        if t >= k + 0.12:
            v.rect(x, y, 2, 1, P.PINK)


def _kiss_hearts(v: View, t: float) -> None:
    for k, (x, y, sc) in zip(S5_KISS, KISS_HEARTS):
        if t >= k - 0.04:
            P.draw_heart(v, x, y, sc * pop_scale(t, k - 0.04, k, k + 0.12, 1.3))


def shot5(t: float) -> np.ndarray:
    wl, wr = split_weights(t, START, S5_SWITCH)
    return compose_split(shot5_left(t), shot5_right(t), wl, wr)


# ---------------------------------------------------------------- 镜头 6 · 21.52–27.04
S6_TURN = 22.02                     # 女生转身背对（「吵架」）
S6_ARMS = 23.12                     # 抱臂（「抱怨」）
S6_BUBBLE = (23.42, 23.52)          # 碎心泡泡（「你」）
S6_SWITCH = 24.44                   # 右半屏亮（「她」24.56）
S6_VEIN = 24.64                     # 青筋（「生」）
S6_PULL = (25.04, 25.20, 25.44)     # 伸手、抓住（「直」）、拉到面前
S6_RAISE = (26.20, 26.32, 26.40)    # 举拳、到顶、砸下（「敲」）
S6_TAPS = (26.56, 26.72, 26.85, 26.96)
S6_HERO_X, S6_SHE_X = 70.0, 98.0
DESK_TOP, LAP_TOP = G - 3, G - 10
LAP_HERO, LAP_SHE = 64.5, 92.5


def shot6_left(t: float) -> np.ndarray:
    pz = poses()
    v = half_view(Wd.gray_room(), LEFT_CAM)
    Wd.draw_char(v, pz["h_stand_r"], GB_PAL, S5_BOY_X)
    turn = pz["s_turn_away"]
    if t < S6_TURN:
        girl = pz["s_stand_l"]
    elif t < S6_TURN + 0.16:
        girl = turn[0] if t < S6_TURN + 0.08 else turn[1]
    else:
        girl = crossed_arms(turn[2]) if t >= S6_ARMS else turn[2]
    Wd.draw_char(v, girl, GG_PAL, S5_GIRL_X)
    if t >= S6_BUBBLE[0]:
        sc = pop_scale(t, S6_BUBBLE[0], S6_BUBBLE[1], S6_BUBBLE[1] + 0.1, 1.15)
        Q.draw_round_bubble(v, 101, 29, 9, 6.5, sc, fill=(214, 214, 219), outline=(58, 58, 64),
                            tail=(96, 45))
        if sc > 0.8:
                blit_rows(v, Q.BROKEN_HEART, Q.BROKEN_PAL, 101, 29, 1.0, sc, "c")
    return v.finish()


def _she_fists(t: float) -> list[tuple[float, float]] | None:
    """she 双拳的位置（举拳、砸键盘、连敲）。None 表示手不在画面里。"""
    if t < S6_RAISE[0]:
        return None
    if t < S6_RAISE[1]:                     # 双拳举到脑袋两侧
        p = ease_out(prog(t, S6_RAISE[0], S6_RAISE[1]))
        dx, y = lerp(6, 12, p), lerp(G - 14, G - 30, p)
    elif t < S6_RAISE[2]:                   # 砸向键盘
        p = ease_in(prog(t, S6_RAISE[1], S6_RAISE[2]))
        dx, y = lerp(12, 4, p), lerp(G - 30, LAP_TOP + 1, p)
    else:
        down = any(k <= t < k + 0.06 for k in (S6_RAISE[2], *S6_TAPS))
        dx, y = 4, (LAP_TOP + 1 if down else LAP_TOP - 2)
    return [(S6_SHE_X - dx, y), (S6_SHE_X + dx, y)]


def _laptop_x(t: float) -> float:
    return lerp(LAP_HERO, LAP_SHE, ease_out(prog(t, S6_PULL[1], S6_PULL[2])))


def _q_count(t: float) -> int:
    return sum(t >= k for k in S6_TAPS)


def shot6_right(t: float) -> np.ndarray:
    pz = poses()
    shake = 0.0
    if S6_RAISE[2] <= t < S6_RAISE[2] + 0.12:
        shake = 2 * (1 - prog(t, S6_RAISE[2], S6_RAISE[2] + 0.12)) * (1 if int(t * 60) % 2 else -1)
    v = half_view(Wd.bg_room(), RIGHT_CAM, shake)
    she_face = S.angry_brows(pz["s_front"])
    Wd.draw_char(v, pz["h_front"], H_PAL, S6_HERO_X, shadow=False)
    Wd.draw_char(v, she_face, SHE_PAL, S6_SHE_X, dy=-5, shadow=False)
    head_top = G - 23 - 5
    if t >= S6_VEIN:
        Q.draw_vein(v, S6_SHE_X + 6, head_top + 4, pop_scale(t, S6_VEIN - 0.04, S6_VEIN, S6_VEIN + 0.1, 1.4))
        Q.draw_steam(v, S6_SHE_X, head_top, t - S6_VEIN)
    for (fx, fy), sx in zip(_she_fists(t) or [], (S6_SHE_X - 7, S6_SHE_X + 7)):
        Q.draw_arm(v, sx, G - 12, fx, fy, P.PINK)
        Q.draw_fist(v, fx, fy)
    P.draw_desk(v, 50, 114, DESK_TOP, G + 30)
    lx = _laptop_x(t)
    bump = 1 if S6_RAISE[2] <= t < S6_RAISE[2] + 0.06 else 0
    P.draw_laptop(v, lx, LAP_TOP + bump, "back")
    _pull_arm(v, t, lx)
    if t >= S6_TAPS[0]:
        p = prog(t, S6_TAPS[0], S6_TAPS[0] + 0.48)
        Q.draw_sweat(v, S6_HERO_X + 9, G - 24 + 3 * p)
    if t >= S6_RAISE[2] - 0.02:
        sc = pop_scale(t, S6_RAISE[2] - 0.02, S6_RAISE[2] + 0.04, S6_RAISE[2] + 0.12, 1.1)
        cursor = int(t * 4) % 2 == 0
        Q.draw_terminal(v, 63, 13, 38, 13, "?" * _q_count(t), cursor, scale=sc)
    return v.finish()


def _pull_arm(v: View, t: float, lx: float) -> None:
    """she 伸手把 hero 的电脑拽过来：袖子从她身侧伸到电脑右沿。"""
    if not (S6_PULL[0] <= t < S6_PULL[2] + 0.06):
        return
    reach = ease_out(prog(t, S6_PULL[0], S6_PULL[1]))
    hand_x = lerp(S6_SHE_X - 7, lx + 11.5, reach) if t < S6_PULL[1] else lx + 11.5
    y = LAP_TOP + 3
    x0 = min(hand_x, S6_SHE_X - 7)
    v.rect(x0, y - 1.5, S6_SHE_X - 7 - x0 + 1, 3, P.OUTLINE)
    v.rect(x0, y - 0.5, S6_SHE_X - 7 - x0 + 1, 1, P.PINK)
    Q.draw_fist(v, hand_x, y)


def shot6(t: float) -> np.ndarray:
    wl, wr = split_weights(t, SHOTS[1][0], S6_SWITCH)
    return compose_split(shot6_left(t), shot6_right(t), wl, wr)


# ---------------------------------------------------------------- 镜头 7–8 · 卧室
S7_CLOCK = 27.36                       # 指针跳到 3:00（「三」）
S7_SIT = (27.84, 28.16)                # 坐起
S7_HOP = (28.16, 28.48)                # 下床，脚尖落地（「床」）
S7_GRAB = (28.64, 28.80)               # 伸手拿电脑
S7_TURN = (28.86, 28.94)
S7_WALK = (28.94, 30.40)               # 踮脚走到门口
S7_BUBBLE = (29.18, 29.28)             # 鬼混泡泡（「怀」）
S7_X = (29.70, 29.84)                  # 红叉砸下（「鬼」）
S7_SHRINK = (30.00, 30.30)
HERO_STAND_X, DOOR_X = 146.0, 84.0
SIT_X = 117.0
WALK_PERIOD = (S7_WALK[1] - S7_WALK[0]) / ((HERO_STAND_X - DOOR_X) / 32 * 4)
SHE_HEAD_X, HERO_HEAD_X = 135.0, 115.0     # 枕头上两个脑袋的中心 x
S8_ROLL = (31.12, 31.44)                   # 头在枕上晃一下（「迷」）
S8_TALK = (31.52, 33.60)
S8_BUBBLE = (31.90, 32.00)                 # 梦话泡泡（「是」）
S8_NEW = (32.40, 32.48)                    # NEW（「新」）
S8_LOOK = 30.56                            # hero 回头
S8_SWEAT = (33.12, 33.40)
ZZZ_END = 31.52
LAPTOP_SLAB = ("##########", "#ssssssss#", "##########")


HEAD_ROWS = (4, 18)             # 正面帧里头部所在行（第 18 行起是下巴和身体，盖在被子下）
HEAD_CENTER_COL = 20.0
BLANKET_TOP = MT - 5            # 被子上沿 = 下巴


def draw_bed_head(v: View, p: S.Pose, pal: dict, cx: float) -> float:
    """躺在床上露出的脑袋（正面、立着枕在枕头上），下巴压在被子上沿。返回头顶 y。"""
    r0, r1 = HEAD_ROWS
    rows = p.rows[r0:r1]
    top = BLANKET_TOP - (r1 - r0)
    blit_pose_rows(v, rows, pal, cx - HEAD_CENTER_COL, top)
    return top


def draw_blanket(v: View, x0: float, x1: float, top: float, bottom: float, pal_dark: bool = False) -> None:
    out, fill, fold = P.OUTLINE, hex_rgb("#5a63b8"), hex_rgb("#7480d0")
    v.rect(x0 - 1, top - 1, x1 - x0 + 2, bottom - top + 1, out)
    v.rect(x0, top, x1 - x0, bottom - top, fill)
    v.rect(x0, top, x1 - x0, 2, fold)
    for x in range(int(x0) + 6, int(x1) - 3, 9):
        v.rect(x, top + 5, 1, bottom - top - 7, hex_rgb("#4d55a2"))


def she_sleep_pose(t: float) -> S.Pose:
    p = S.eyes_closed(poses()["s_front"])
    if S8_TALK[0] <= t < S8_TALK[1] and int((t - S8_TALK[0]) / 0.12) % 2 == 0:
        p = S.mouth_open_side(p)
    return p


def draw_bed_people(v: View, t: float) -> tuple[float, float]:
    """床上的两人与被子。返回 she 头顶中心（zzz、泡泡用）。"""
    roll = 0.0
    if S8_ROLL[0] <= t < S8_ROLL[1]:
        roll = round(math.sin(2 * math.pi * prog(t, *S8_ROLL)))
    v.rect(103, G - 26, 43, 13, P.OUTLINE)                           # 枕头（在两个脑袋后面）
    v.rect(104, G - 25, 41, 12, hex_rgb("#d8d0ea"))
    v.rect(104, G - 25, 41, 2, hex_rgb("#efe9fa"))
    sh_top = draw_bed_head(v, she_sleep_pose(t), SN_PAL, SHE_HEAD_X + roll)
    if t < S7_SIT[0]:
        draw_bed_head(v, S.eyes_closed(poses()["h_front"]), HN_PAL, HERO_HEAD_X)
    elif t < S7_SIT[1]:                                              # 坐起：身体从被子里钻出来
        _draw_sitting(v, t)
    draw_blanket(v, 101, Wd.HEADBOARD_X, BLANKET_TOP, MT + 1)
    return SHE_HEAD_X, sh_top


def _draw_sitting(v: View, t: float) -> None:
    rise = 1 - ease_out(prog(t, *S7_SIT))
    Wd.draw_char(v, poses()["h_sit_r"], HN_PAL, SIT_X, dy=MT - G + 9 * rise, shadow=False)


def _hero_night(t: float) -> tuple[S.Pose, float, float, bool]:
    """返回 (姿态, 脚 x, 地面 y 偏移, 是否拿着电脑)。"""
    pz = poses()
    if t < S7_SIT[1]:
        return None, SIT_X, 0.0, False
    if t < S7_HOP[1]:
        p = prog(t, *S7_HOP)
        y = lerp(MT - G, 0, ease_in(p)) - 5 * math.sin(math.pi * p)
        return pz["h_crouch_r"], lerp(SIT_X, HERO_STAND_X, ease_in_out(p)), y, False
    if t < S7_TURN[0]:
        frames = pz["h_offer_r"]
        holding = t >= S7_GRAB[1]
        if t < S7_GRAB[0]:
            p = frames[0]
        elif t < S7_GRAB[0] + 0.08 or t >= S7_GRAB[1] + 0.04:
            p = frames[1]
        else:
            p = frames[2]
        return p, HERO_STAND_X, 0.0, holding
    if t < S7_TURN[1]:
        return pz["h_front"], HERO_STAND_X, 0.0, True
    frames = pz["h_walk_l"]
    if t < S7_WALK[1]:
        x = lerp(HERO_STAND_X, DOOR_X, prog(t, *S7_WALK))
        k = int((t - S7_WALK[0]) / WALK_PERIOD) % 4
        return frames[k], x, -1.0 if k in (0, 2) else 0.0, True
    return _hero_door(t), DOOR_X, 0.0, True


def _hero_door(t: float) -> S.Pose:
    """镜头 8：先定在走路的最后一帧，再转身回头看她。"""
    pz = poses()
    last = int((S7_WALK[1] - 1 / FPS - S7_WALK[0]) / WALK_PERIOD) % 4
    if t < S8_LOOK:
        return pz["h_walk_l"][last]
    if t < S8_LOOK + 0.08:
        return pz["h_front"]
    return pz["h_stand_r"]


def draw_hero_night(v: View, t: float) -> None:
    pose, x, gy, holding = _hero_night(t)
    if pose is None:          # 还在床上（由 draw_bed_people 画）
        return
    Wd.draw_char(v, pose, HN_PAL, x, dy=gy, shadow=gy > -1.5)
    if holding:
        squeeze = 1 if t >= S8_SWEAT[0] + 0.1 else 0
        blit_rows(v, LAPTOP_SLAB, {"#": P.OUTLINE, "s": LAPTOP_NIGHT["s"]}, x - 5, G - 8 + gy - squeeze)
    if t >= S8_SWEAT[0]:
        p = prog(t, S8_SWEAT[0] + 0.1, S8_SWEAT[1] + 0.5)
        Q.draw_sweat(v, x + 7, G - 25 + 3 * p)


def draw_nightstand_laptop(v: View, t: float) -> None:
    if t < S7_GRAB[1]:
        blit_rows(v, LAPTOP_SLAB, {"#": P.OUTLINE, "s": LAPTOP_NIGHT["s"]},
                  Wd.NIGHTSTAND_X0 + 2, Wd.NIGHTSTAND_TOP - 3)


def draw_clock(v: View, t: float) -> None:
    minute = 0.0 if t >= S7_CLOCK else 59.0
    hour = 3.0 if t >= S7_CLOCK else 2.98
    Q.draw_wall_clock(v, 57, 20, minute, hour)


def bedroom(t: float, cam: tuple[float, float], z: float) -> np.ndarray:
    v = View(Wd.bg_bedroom_night(), cam[0], cam[1], z)
    draw_clock(v, t)
    draw_nightstand_laptop(v, t)
    head_x, head_top = draw_bed_people(v, t)
    draw_hero_night(v, t)
    if t < ZZZ_END + 0.1:
        Q.draw_zzz(v, head_x + 8, head_top + 1, t, 1.0 - prog(t, ZZZ_END, ZZZ_END + 0.08))
    _bar_bubble(v, t, head_x, head_top)
    _sleep_bubble(v, t, head_x, head_top)
    return np.clip(v.finish().astype(np.float32) * vignette(), 0, 255).astype(np.uint8)


def _bar_bubble(v: View, t: float, head_x: float, head_top: float) -> None:
    if not (S7_BUBBLE[0] <= t < S7_SHRINK[1]):
        return
    sc = pop_scale(t, S7_BUBBLE[0], S7_BUBBLE[1], S7_BUBBLE[1] + 0.1, 1.15)
    if t >= S7_SHRINK[0]:
        sc *= 1 - ease_in(prog(t, *S7_SHRINK))
    cx, cy = 122.0, 25.0
    Q.draw_round_bubble(v, cx, cy, 14, 10, sc, fill=(233, 228, 242), tail=(head_x - 2, head_top + 1))
    Q.draw_bar_dream(v, cx, cy, sc, poses()["h_front"], HN_PAL)
    if t >= S7_X[0]:
        p = ease_in(prog(t, *S7_X))
        Q.draw_red_x(v, cx, lerp(cy - 30, cy, p), 8 * sc)


def _sleep_bubble(v: View, t: float, head_x: float, head_top: float) -> None:
    if t < S8_BUBBLE[0]:
        return
    sc = pop_scale(t, S8_BUBBLE[0], S8_BUBBLE[1], S8_BUBBLE[1] + 0.1, 1.15)
    cx, cy = 113.0, 36.0
    Q.draw_round_bubble(v, cx, cy, 13, 7.5, sc, fill=(233, 228, 242), dashed=True,
                        tail=(head_x - 3, head_top + 1))
    if sc > 0.8:
        Q.draw_chip_question(v, cx, cy)
    if t >= S8_NEW[0]:
        Q.draw_new_tag(v, cx - 1, cy - 7.5, pop_scale(t, S8_NEW[0], S8_NEW[1], S8_NEW[1] + 0.1, 1.25))


def shot7(t: float) -> np.ndarray:
    return bedroom(t, (96, 45), 1.0)


def shot8(t: float) -> np.ndarray:
    return bedroom(t, (114, 50), 1.6)


# ---------------------------------------------------------------- 组装
def render(t: float) -> np.ndarray:
    for (t0, t1), fn in zip(SHOTS, (shot5, shot6, shot7, shot8)):
        if t < t1:
            return fn(t)
    return shot8(t)
