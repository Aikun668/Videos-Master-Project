# -*- coding: utf-8 -*-
"""第三组：镜头 9–12（全局 33.667–48.72 秒）的逐帧画面。

衔接：第二组成片是第 447–1009 帧（最后一帧 33.633 秒，仍是镜头 8 的卧室），第三组从第 1010 帧
（33.667 秒）开始。镜头 9 按分镜从 33.64 起，落在两帧之间，所以第 1010 帧就是七夕夜街的第一帧。
第三组到第 1461 帧（48.700 秒）为止，第 1462 帧（48.733 秒）起是镜头 13，归第四组。
时间全部用全局秒，与分镜文档卡点表一致。
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

import group2 as G2
import props as P
import props3 as R
import sprites as S
import world as Wd
from canvas import OUT_H, OUT_W, View, ease_in, ease_in_out, ease_out, lerp, pop_scale, prog, vignette

FPS = 30
START = 1010 / FPS
END_FRAME = 1462
SHOTS = [(START, 36.88), (36.88, 41.36), (41.36, 45.84), (45.84, 48.72)]
END = SHOTS[-1][1]
G = Wd.GROUND
OUT = P.OUTLINE
H_PAL, SHE_PAL = S.HERO_PAL, S.SHE_PAL


def ease_out_back(p: float, k: float = 1.70158) -> float:
    return 1 + (k + 1) * (p - 1) ** 3 + k * (p - 1) ** 2


@lru_cache(maxsize=1)
def pz() -> dict:
    h, s = S.hero(), S.she_poses()
    return {
        "h_offer": h.offer_r, "h_front": h.front, "h_droop": S.droop(h.offer_r[0]),
        "h_turn": [S.lib_still("view-rear-quarter"), S.lib_still("view-back"),
                   S.lib_still("view-back"), S.lib_still("view-right-quarter")],
        "h_gpu": S.armless_front(h.front),
        "s_left": s.left, "s_meh": S.half_lid(S.crossed_arms_left(s.left)),
        "s_star": S.star_eyes(s.left), "s_offer_star": [S.star_eyes(p) for p in s.offer_l],
        "h_sit": S.armless_front(h.front), "s_sit": S.armless_front(s.front),
    }


# ================================================================ 镜头 9 · 33.64–36.88 七夕递包
QX_CAM, QX_Z = (80.0, 45.0), 1.2
HERO_X, SHE_X = 64.0, 96.0
S9_LANTERN0, S9_LANTERN_STEP = 33.68, 0.064   # 「七」起六盏灯笼依次亮，34.00 亮完
S9_OFFER = (34.30, 34.44, 34.56)              # 从背后拿出包、俯身、递到位
S9_SPARKLE = (34.88, 35.04)                   # 包闪（「包」）
S9_MEH = 35.44                                # 抱臂半眯眼（「嫌」）
S9_STAMP = (36.00, 36.18, 36.24, 36.54)       # 降下、蓄力到顶、接触（「智」）、抬走
S9_DROOP = (36.30, 36.80)


def draw_lanterns(v: View, t: float) -> None:
    for k, x in enumerate(Wd.LANTERN_XS):
        t_on = S9_LANTERN0 + k * S9_LANTERN_STEP
        lit = max(1e-3, prog(t, t_on, t_on + 0.12)) if t >= t_on else 0.0
        R.draw_lantern(v, x, Wd.rope_y(x) + 1, lit)


def hero9(t: float) -> S.Pose:
    f = pz()["h_offer"]
    if t < S9_OFFER[0]:
        return f[0]
    if t < S9_OFFER[1]:
        return f[1]
    return f[2] if t < S9_DROOP[0] + 0.06 else pz()["h_droop"]


def _bag_on_palm(pose: S.Pose) -> tuple[float, float]:
    px, py = G2.palm(pose, HERO_X, "right")
    return px + 5.5, py + 1.0


def bag_state(t: float) -> tuple[float, float, bool, float] | None:
    """返回 (包底中心 x, 包底 y, 是否在 hero 身后, 压扁量)。None 表示包不在画面里。"""
    behind = (HERO_X - 7.0, G - 5.0)
    held = _bag_on_palm(pz()["h_offer"][2])
    low = _bag_on_palm(pz()["h_droop"])
    if t < S9_OFFER[0]:
        return behind[0], behind[1], True, 0.0
    if t < S9_OFFER[2]:
        p = ease_out(prog(t, S9_OFFER[0], S9_OFFER[2]))
        return lerp(behind[0], held[0], p), lerp(behind[1], held[1], p), p < 0.25, 0.0
    if t < S9_DROOP[0]:
        squash = 0.18 * (1 - prog(t, S9_STAMP[2], S9_STAMP[2] + 0.08)) if t >= S9_STAMP[2] else 0.0
        return held[0], held[1], False, squash
    if t < SHOTS[1][0]:
        p = ease_in_out(prog(t, *S9_DROOP))
        return lerp(held[0], low[0], p), lerp(held[1], low[1], p), False, 0.0
    if t < S10_TOSS[1]:                                     # 镜头 10 开头：甩到身后画外
        p = prog(t, *S10_TOSS)
        return lerp(low[0], 2.0, ease_in(p)), lerp(low[1], 8.0, p) - 14 * math.sin(math.pi * p), False, 0.0
    return None


def stamp_bottom(t: float, target: float) -> float | None:
    t0, t1, t2, t3 = S9_STAMP
    if t < t0 or t >= t3:
        return None
    hover = target - 13
    if t < t1:
        return lerp(-6.0, hover, ease_out(prog(t, t0, t1)))
    if t < t2:
        return lerp(hover, target, ease_in(prog(t, t1, t2)))
    if t < t2 + 0.06:
        return target
    return lerp(target, -8.0, ease_in(prog(t, t2 + 0.06, t3)))


def _shake(t: float, t0: float, dur: float, amp: float) -> float:
    if not t0 <= t < t0 + dur:
        return 0.0
    return amp * (1 - prog(t, t0, t0 + dur)) * (1 if int(t * 60) % 2 else -1)


def shot9(t: float) -> np.ndarray:
    v = View(Wd.bg_qixi(), QX_CAM[0], QX_CAM[1] + _shake(t, S9_STAMP[2], 0.12, 1.0), QX_Z)
    draw_lanterns(v, t)
    bag = bag_state(t)
    if bag and bag[2]:
        R.draw_handbag(v, bag[0], bag[1])
    Wd.draw_char(v, hero9(t), H_PAL, HERO_X)
    Wd.draw_char(v, pz()["s_meh"] if t >= S9_MEH else pz()["s_left"], SHE_PAL, SHE_X)
    if bag and not bag[2]:
        R.draw_handbag(v, bag[0], bag[1], imprint=t >= S9_STAMP[2], squash=bag[3])
        if S9_SPARKLE[0] <= t < S9_SPARKLE[1]:
            a = math.sin(math.pi * prog(t, *S9_SPARKLE))
            for dx, dy in ((-4, -9), (5, -6), (1, -12)):
                P.draw_sparkle(v, bag[0] + dx, bag[1] + dy, a)
    held = _bag_on_palm(pz()["h_offer"][2])
    sb = stamp_bottom(t, held[1])            # 印面压住整个包面，抬起后才露出印
    if sb is not None:
        R.draw_stamp(v, held[0], sb)
    return np.clip(v.finish().astype(np.float32) * vignette(), 0, 255).astype(np.uint8)


# ================================================================ 镜头 10 · 36.88–41.36 显卡与排号
S10_TOSS = (36.88, 37.12)          # 包甩到身后画外
S10_TURN = (37.04, 37.28)          # 背过身再转回来（「转头」）
S10_PULL = (37.60, 37.92)          # 从身后掏出两张卡
S10_RAISE = (37.92, 38.24)         # 举到头两侧，「H100」38.24 到位发光
S10_FAN_END = 39.00
S10_STAR = 38.40                   # 星星眼
S10_PHONE = (39.04, 39.36)         # 掏出手机
S10_SCREEN = 39.52                 # 屏亮「排号 001」
S10_WIND = 40.24                   # 收手蓄力
S10_THROW = (40.36, 40.56)         # 飞行，40.56 贴脸（「甩」）
S10_RECOIL = (40.56, 41.08)
GPU_SCALE = 0.7


def hero_dx(t: float) -> float:
    """手机砸脸后 hero 后仰 2 像素再回正。"""
    if t < S10_RECOIL[0]:
        return 0.0
    if t < S10_RECOIL[0] + 0.06:
        return -2.0 * prog(t, S10_RECOIL[0], S10_RECOIL[0] + 0.06)
    return -2.0 * (1 - ease_out(prog(t, S10_RECOIL[0] + 0.06, S10_RECOIL[1])))


def hero10(t: float) -> S.Pose:
    if t < S10_TURN[0]:
        return pz()["h_droop"]
    if t < S10_TURN[1]:
        return pz()["h_turn"][min(3, int((t - S10_TURN[0]) / 0.06))]
    return pz()["h_front"] if t < S10_RAISE[0] else pz()["h_gpu"]


def gpu_pos(t: float, sgn: int, hx: float) -> tuple[float, float, bool] | None:
    """一张显卡的中心与是否在身后。sgn = -1 左手，+1 右手。"""
    if t < S10_PULL[0]:
        return None
    if t < S10_PULL[1]:
        p = ease_out(prog(t, *S10_PULL))
        return hx + sgn * lerp(3, 12, p), G - 10.0, True
    e = ease_out_back(prog(t, *S10_RAISE))
    return hx + sgn * lerp(12, 17.5, e), lerp(G - 10.0, G - 19.0, e), False


def draw_gpus(v: View, t: float, hx: float, behind: bool) -> None:
    glow = 1 - prog(t, S10_RAISE[1], S10_RAISE[1] + 0.4) if t >= S10_RAISE[1] else 0.0
    fan = max(0.0, t - S10_RAISE[1]) * 22
    for sgn in (-1, 1):
        g = gpu_pos(t, sgn, hx)
        if g is None or g[2] != behind:
            continue
        hand = (g[0] - sgn * 2.0, g[1] + 7.0 * GPU_SCALE / 0.7)   # 托在显卡下沿，不挡「H100」
        if not behind:
            G2.Q.draw_arm(v, hx + sgn * 5.5, G - 8, hand[0], hand[1], H_PAL["b"])
        R.draw_gpu(v, g[0], g[1], fan, glow, GPU_SCALE)
        if not behind:
            G2.Q.draw_fist(v, hand[0], hand[1])
    if 0 < glow < 1:
        for k, (dx, dy) in enumerate(((-20, -36), (20, -38), (-8, -40), (9, -41))):
            P.draw_sparkle(v, hx + dx, G + dy, glow * (0.6 + 0.4 * (k % 2)), R.GOLD)


def she10(t: float) -> S.Pose:
    z = pz()
    if t < S10_STAR:
        return z["s_meh"]
    if t < S10_PHONE[0]:
        return z["s_star"]
    if t < S10_PHONE[0] + 0.16:
        return z["s_offer_star"][1]
    if t < S10_WIND:
        return z["s_offer_star"][2]
    if t < S10_THROW[0]:
        return z["s_offer_star"][0]
    return z["s_offer_star"][2] if t < S10_THROW[0] + 0.36 else z["s_star"]


def _phone_held(pose: S.Pose, dy: float = 0.0) -> tuple[float, float]:
    px, py = G2.palm(pose, SHE_X, "left", dy)
    return px - 1.0, py - 5.5


def phone_pos(t: float, hx: float) -> tuple[float, float] | None:
    if t < S10_PHONE[0]:
        return None
    face = (hx - 0.5, G - 16.0)
    if t < S10_PHONE[1]:
        p = ease_out(prog(t, *S10_PHONE))
        end = _phone_held(pz()["s_offer_star"][2])
        return lerp(SHE_X - 2, end[0], p), lerp(G - 6, end[1], p)
    if t < S10_THROW[0]:
        return _phone_held(she10(t))
    if t < S10_THROW[1]:
        p = ease_in(prog(t, *S10_THROW))
        x0, y0 = _phone_held(pz()["s_offer_star"][2])
        return lerp(x0, face[0], p), lerp(y0, face[1], p) + 2.5 * math.sin(math.pi * p)
    wob = math.sin(2 * math.pi * (t - S10_RECOIL[0]) / 0.16) * (1 - prog(t, *S10_RECOIL))
    return face[0], face[1] + wob


def shot10(t: float) -> np.ndarray:
    shake = _shake(t, S10_THROW[1], 0.12, 2.0)
    v = View(Wd.bg_qixi(), QX_CAM[0], QX_CAM[1] + shake, QX_Z)
    draw_lanterns(v, t)
    hx = HERO_X + hero_dx(t)
    draw_gpus(v, t, hx, behind=True)
    Wd.draw_char(v, hero10(t), H_PAL, hx)
    draw_gpus(v, t, hx, behind=False)
    hop = -1.0 if S10_STAR <= t < S10_STAR + 0.1 else 0.0
    Wd.draw_char(v, she10(t), SHE_PAL, SHE_X, dy=hop)
    bag = bag_state(t)
    if bag:
        R.draw_handbag(v, bag[0], bag[1], imprint=True)
    ph = phone_pos(t, hx)
    if ph:
        on = t >= S10_SCREEN
        flash = 1 - prog(t, S10_SCREEN, S10_SCREEN + 0.18) if on else 0.0
        R.draw_phone(v, ph[0], ph[1], on, flash)
    return np.clip(v.finish().astype(np.float32) * vignette(), 0, 255).astype(np.uint8)


# ================================================================ 镜头 11 · 41.36–45.84 互查
S11_LOOK = (41.44, 42.10)          # 互相斜眼
S11_SWAP_L = (42.10, 42.24)        # 手机交叉互换（「互」42.24 到手）
S11_SWITCH = 43.56                 # 右半屏亮（「你」43.68）
S11_SWAP_R = (44.10, 44.24)        # 电脑互换（「互」44.24）
S11_GRID_IN = (44.48, 44.66)
S11_WAVE = (45.28, 45.60)          # 格子波浪（「绿」45.28）
S11_NOD = (45.60, 45.84)
BOY_X, GIRL_X = 72.0, 92.0
SOFA_X0, SOFA_X1 = 63.0, 101.0
PHONE_Y = G - 5.5
BED_CAM = (125.0, 45.0)
HERO_BED_X, SHE_BED_X = 115.0, 135.0
SIT_BT = Wd.MATTRESS_TOP - 3       # 坐在床上时被子上沿（胸口）
LAPTOP_BOTTOM = SIT_BT + 2
GRID_CENTER = (125.0, 30.0)


def swap_xy(t: float, span: tuple[float, float], x_from: float, x_to: float, y: float,
            over: bool) -> tuple[float, float]:
    """互换动作：over=True 从上方弧线过去，False 从下方贴着过去。左右两侧共用。"""
    p = ease_in_out(prog(t, *span))
    lift = (5.0 if over else -1.5) * math.sin(math.pi * p)
    return lerp(x_from, x_to, p), y - lift


def _holders(t: float, span: tuple[float, float]) -> bool:
    """互换过了一半就算到了对方手里（手臂改为伸向对方的那一台）。"""
    return t >= (span[0] + span[1]) / 2


def gray_side(t: float) -> np.ndarray:
    v = G2.half_view(Wd.gray_room(), G2.LEFT_CAM)
    R.draw_sofa_back(v, SOFA_X0, SOFA_X1, G)
    z = pz()
    looking = S11_LOOK[0] <= t < S11_LOOK[1]
    boy = S.look(z["h_sit"], "right") if looking else z["h_sit"]
    girl = S.look(z["s_sit"], "left") if looking else z["s_sit"]
    Wd.draw_char(v, boy, G2.GB_PAL, BOY_X, dy=1, shadow=False)
    Wd.draw_char(v, girl, G2.GG_PAL, GIRL_X, dy=1, shadow=False)
    a = swap_xy(t, S11_SWAP_L, BOY_X, GIRL_X, PHONE_Y, True)     # 男生的手机
    b = swap_xy(t, S11_SWAP_L, GIRL_X, BOY_X, PHONE_Y, False)    # 女生的手机
    swapped = _holders(t, S11_SWAP_L)
    scroll = max(0.0, t - S11_SWAP_L[1]) * 5.0
    boy_hold, girl_hold = (b, a) if swapped else (a, b)
    R.draw_sofa_front(v, SOFA_X0, SOFA_X1, G)
    for cx, hold, pal in ((BOY_X, boy_hold, G2.GB_PAL), (GIRL_X, girl_hold, G2.GG_PAL)):
        for sgn in (-1, 1):
            R.draw_thin_arm(v, cx + sgn * 5.0, G - 7, hold[0] + sgn * 3.6, hold[1] + 2.5,
                            pal["b"], pal["#"])
    for ph in (a, b):
        R.draw_chat_phone(v, ph[0], ph[1], scroll)
    return v.finish()


def draw_bed_sitters(v: View, t: float, faces: tuple[str | None, str | None] = (None, None)) -> None:
    """靠床头坐着的 hero 和 she：只画胸口以上，下半身在被子里。"""
    z = pz()
    nod = 1.0 if S11_NOD[0] <= t < S11_NOD[1] and int((t - S11_NOD[0]) / 0.06) % 2 == 0 else 0.0
    for pose, pal, cx, face in ((z["h_sit"], G2.HN_PAL, HERO_BED_X, faces[0]),
                                (z["s_sit"], G2.SN_PAL, SHE_BED_X, faces[1])):
        p = S.look(pose, face) if face else pose
        G2.blit_pose_rows(v, p.rows[4:22], pal, cx - G2.HEAD_CENTER_COL, SIT_BT - 17 + nod)
    G2.draw_blanket(v, 101, Wd.HEADBOARD_X, SIT_BT, Wd.MATTRESS_TOP + 1)


def draw_bed_laptops(v: View, t: float, alpha: float = 1.0) -> None:
    if alpha <= 0.01:
        return
    a = swap_xy(t, S11_SWAP_R, HERO_BED_X, SHE_BED_X, LAPTOP_BOTTOM, True)
    b = swap_xy(t, S11_SWAP_R, SHE_BED_X, HERO_BED_X, LAPTOP_BOTTOM, False)
    swapped = _holders(t, S11_SWAP_R)
    hero_hold, she_hold = (b, a) if swapped else (a, b)
    for ph in (a, b):
        R.draw_small_laptop(v, ph[0], ph[1], G2.LAPTOP_NIGHT, alpha)
    skin = G2.HN_PAL["y"]
    for hold in (hero_hold, she_hold):                                 # 两只手扶在机盖两侧
        for sgn in (-1, 1):
            v.rect(hold[0] + sgn * 5.0 - 1, hold[1] - 3.5, 2, 2, OUT, alpha)
            v.rect(hold[0] + sgn * 5.0 - 0.5, hold[1] - 3.0, 1, 1, skin, alpha)


def grid_state(t: float) -> tuple[float, float]:
    alpha = ease_out(prog(t, *S11_GRID_IN)) if t >= S11_GRID_IN[0] else 0.0
    return alpha, R.GRID_COLS * prog(t, *S11_WAVE)


def bed_side(t: float) -> np.ndarray:
    v = G2.half_view(Wd.bg_bedroom_night(), BED_CAM)
    draw_bed_sitters(v, t)
    draw_bed_laptops(v, t)
    alpha, lit = grid_state(t)
    R.draw_contrib_grid(v, GRID_CENTER[0], GRID_CENTER[1], alpha, lit)
    return v.finish()


def shot11(t: float) -> np.ndarray:
    wl, wr = G2.split_weights(t, SHOTS[2][0] - 0.12, S11_SWITCH)
    return G2.compose_split(gray_side(t), bed_side(t), wl, wr)


# ================================================================ 镜头 12 · 45.84–48.72 有娃 / 别人家小孩
S12_FADE = (45.84, 46.04)          # 格子和电脑淡出
S12_BABY = (46.30, 46.40, 46.50)   # 弹出，「娃」46.40 最大
S12_SPLIT = (46.76, 46.88)         # 竖线从顶部画下（「别」46.88）
S12_FLIPS = (47.92, 48.16, 48.32)  # 「卷」「儿」「英」翻成 A、B、C
FULL_CAM_X = BED_CAM[0] - OUT_W / 2 / (12 * G2.SPLIT_Z) / 2   # 全屏时右半边正好是分屏右半屏的画面
KID_X, KID_SCALE = 76.0, 0.75
CARD_X, CARD_Y = KID_X + 10.0, G - 17.0
BABY_PAL = {"#": OUT, "h": (90, 66, 58), "y": G2.HN_PAL["y"], "r": (240, 140, 150),
            "w": (238, 232, 246), "q": (255, 172, 200)}


def draw_family(v: View, t: float) -> None:
    faces = ("right", "left") if t >= S12_BABY[1] else (None, None)
    draw_bed_sitters(v, t, faces)
    fade = 1 - prog(t, *S12_FADE)
    draw_bed_laptops(v, t, fade)
    alpha, lit = grid_state(t)
    R.draw_contrib_grid(v, GRID_CENTER[0], GRID_CENTER[1], alpha * fade, lit)
    if t >= S12_BABY[0]:
        R.draw_baby(v, BED_CAM[0], SIT_BT + 3, pop_scale(t, *S12_BABY, 1.25), BABY_PAL)


def _card_content(t: float) -> tuple[str, float]:
    content, sx = "apple", 1.0
    for t0, letter in zip(S12_FLIPS, "ABC"):
        if t >= t0 + 0.08:
            content = letter
        elif t >= t0:
            p = prog(t, t0, t0 + 0.08)
            sx = abs(math.cos(math.pi * p))
            content = letter if p >= 0.5 else content
    return content, sx


def kid_side(t: float) -> np.ndarray:
    """别人家小孩：站着，一只手把单词卡举在脸旁边（不挡脸）。"""
    v = G2.half_view(Wd.gray_room(), G2.LEFT_CAM)
    pal = G2.GG_PAL
    kid = S.right_arm_off(pz()["s_sit"])
    Wd.draw_char(v, kid, pal, KID_X, scale=KID_SCALE)
    hand = (KID_X + 8.5, CARD_Y + 4.0)
    R.draw_thin_arm(v, KID_X + 4.0, G - 6.0, hand[0], hand[1], pal["b"], pal["#"])
    content, sx = _card_content(t)
    R.draw_flashcard(v, CARD_X, CARD_Y, content, sx)
    v.rect(hand[0] - 1, hand[1] - 1, 2, 2, pal["#"])
    v.rect(hand[0] - 0.5, hand[1] - 0.5, 1, 1, pal["y"])
    return v.finish()


def full_bedroom(t: float) -> np.ndarray:
    v = View(Wd.bg_bedroom_night(), FULL_CAM_X, BED_CAM[1], G2.SPLIT_Z)
    G2.Q.draw_wall_clock(v, 57, 20, 0.0, 11.0)          # 睡前 11 点（镜头 7 是半夜 3 点）
    draw_family(v, t)
    return v.finish()


def shot12(t: float) -> np.ndarray:
    if t < S12_SPLIT[0]:
        return np.clip(full_bedroom(t).astype(np.float32) * vignette(), 0, 255).astype(np.uint8)
    v = G2.half_view(Wd.bg_bedroom_night(), BED_CAM)
    draw_family(v, t)
    p = ease_out(prog(t, *S12_SPLIT))
    half = OUT_W // 2
    frame = np.concatenate([kid_side(t).astype(np.float32),
                            v.finish().astype(np.float32) * (1 - 0.6 * p)], axis=1)
    tip = OUT_H if p >= 1 else int(round(OUT_H * p))
    if tip < OUT_H:                         # 竖线还没画到底：线尖以下仍是卧室全屏的左半边
        frame[tip:, :half] = full_bedroom(t)[tip:, :half]
    frame[:tip, half - 6:half + 6] = 255
    return np.clip(frame * vignette(), 0, 255).astype(np.uint8)


# ================================================================ 组装
def render(t: float) -> np.ndarray:
    for (_, t1), fn in zip(SHOTS, (shot9, shot10, shot11, shot12)):
        if t < t1:
            return fn(t)
    return shot12(t)
