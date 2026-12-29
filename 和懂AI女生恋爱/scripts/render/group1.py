# -*- coding: utf-8 -*-
"""第一组：镜头 1–4（全局 0.00–14.92 秒）的逐帧画面。

时间全部用全局秒，和分镜文档的卡点表一一对应。每个镜头一个函数：
输入全局时间 t，返回 1920×1080 RGB uint8。
"""
from __future__ import annotations

import math

import numpy as np

import props as P
import sprites as S
import world as Wd
from canvas import (OUT_H, OUT_W, View, clamp01, ease_in, ease_in_out, ease_out, hex_rgb,
                    lerp, pop_scale, prog, vignette)

G = Wd.GROUND
SHOTS = [(0.00, 2.00), (2.00, 8.10), (8.10, 10.50), (10.50, 14.92)]
END = SHOTS[-1][1]

H_PAL, SHE_PAL = S.HERO_PAL, S.SHE_PAL
LAPTOP_IN_ARMS = (-5.5, -13.0)    # she 抱电脑：电脑左上角相对脚中心的偏移（朝左时）


def _walk(frames, t: float, t0: float, t1: float, x0: float, x1: float, step: float = 0.18):
    """在 t0..t1 从 x0 走到 x1。返回 (姿态, 脚 x, 是否在走)。"""
    if t <= t0:
        return frames[0], x0, False
    if t >= t1:
        return None, x1, False
    x = lerp(x0, x1, (t - t0) / (t1 - t0))
    return S.cycle(frames, t - t0, step), x, True


def step_times(t0: float, t1: float, step: float = 0.18) -> list[float]:
    """走路时每一步落脚的时刻（帧条第 0、2 帧是迈出，第 1、3 帧是支撑落地）。"""
    out, k = [], 1
    while t0 + k * step < t1 - 0.02:
        out.append(t0 + k * step)
        k += 2
    return out


# ---------------------------------------------------------------- 镜头 1 · 0.00–2.00
S1_HERO_X, S1_SHE_X0, S1_SHE_X1 = 56.0, 170.0, 104.0
S1_WALK = (0.00, 0.80)
S1_HEART = (1.40, 1.52, 1.60)    # 起、最大（「恋」1.52）、回到 1.0


def shot1(t: float) -> np.ndarray:
    v = View(Wd.bg_room(), 80, 45, 1.0)
    h, s = S.hero(), S.she_poses()
    # hero：0.96 起转头（正面 → 右斜面 → 右侧面）
    if t < 0.96:
        hp = h.front
    elif t < 1.04:
        hp = h.turn_r[1]
    else:
        hp = h.right
    Wd.draw_char(v, hp, H_PAL, S1_HERO_X)
    # she：走到 104，停步
    sp, sx, walking = _walk(s.walk_l, t, *S1_WALK, S1_SHE_X0, S1_SHE_X1)
    if not walking:
        sp = s.left
    bob = -1 if walking and int((t - S1_WALK[0]) / 0.18) % 2 == 1 else 0
    Wd.draw_char(v, sp, SHE_PAL, sx, dy=bob)
    lx, ly = sx + LAPTOP_IN_ARMS[0], G + LAPTOP_IN_ARMS[1] + bob
    P.draw_laptop(v, lx, ly, "back")
    # 屏幕闪点：0.40–0.56，0.48 最亮
    a = 1 - abs(t - 0.48) / 0.08 if 0.40 <= t <= 0.56 else 0
    for k, (dx, dy) in enumerate(((1, -3), (6, -5), (10, -2))):
        P.draw_sparkle(v, lx + dx, ly + dy, a * (0.8 + 0.2 * k / 2), hex_rgb("#fff3b0"))
    # 爱心：两人头部之间
    hx, hy = (S1_HERO_X + S1_SHE_X1) / 2, G - 33
    if t >= S1_HEART[0]:
        sc = pop_scale(t, *S1_HEART, 1.2)
        rise = 0 if t < 1.60 else (t - 1.60) * 9
        P.draw_heart(v, hx, hy - rise, 1.6 * sc)
    out = _finish(v)
    if t < 0.20:
        out = (out * (t / 0.20)).astype(np.uint8)
    return out


# ---------------------------------------------------------------- 镜头 2 · 2.00–8.10
S2_SHE_X = 96.0
S2_HERO_X0, S2_HERO_X1 = 34.0, 66.0
S2_BADGE_PEAK = (2.48, 3.52, 4.40, 5.52)      # 大 / GitHub / Agent / Claude
S2_JUMP = (6.76, 6.96, 7.20)                   # 蓄力起、最高（「千」6.96）、落地
S2_WALK = (7.36, 7.90)


def shot2(t: float) -> np.ndarray:
    lt = t - 2.00
    z = lerp(1.0, 1.04, ease_in_out(prog(lt, 0, 6.10)))
    v = View(Wd.bg_room(), 82, 45, z)
    h, s = S.hero(), S.she_poses()
    # she：正面叉腰站（用正面站姿），电脑夹在身侧
    lift = any(pk <= t < pk + 0.15 for pk in S2_BADGE_PEAK)
    Wd.draw_char(v, s.front, SHE_PAL, S2_SHE_X, head_dy=-1 if lift else 0)
    P.draw_laptop(v, S2_SHE_X + 7, G - 11, "back")
    # 徽章：弧形排在 she 头顶上方
    for k, icon in enumerate(P.BADGE_ORDER):
        cx = S2_SHE_X + (k - 1.5) * 15
        cy = G - 44 + (3 if k in (0, 3) else 0)
        pk = S2_BADGE_PEAK[k]
        lit = t >= pk - 0.12
        sc = pop_scale(t, pk - 0.12, pk, pk + 0.10, 1.15) if lit else 1.0
        P.draw_badge(v, icon, cx, cy, lit, max(sc, 0.0) if lit else 1.0)
    # 上一镜的爱心：从上方飘出画外
    if lt < 0.30:
        P.draw_heart(v, (56 + 104) / 2, G - 33 - 3.6 - lt * 40, 1.6)
    # hero：站在左边看 → 蹲 → 跳 → 落地 → 走到 66
    if t < S2_JUMP[0]:
        Wd.draw_char(v, h.right, H_PAL, S2_HERO_X0)
    elif t < S2_JUMP[2]:
        if t < S2_JUMP[0] + 0.12:                  # 下蹲蓄力
            Wd.draw_char(v, h.crouch_r, H_PAL, S2_HERO_X0)
        else:
            p = prog(t, S2_JUMP[0] + 0.12, S2_JUMP[2])
            peak = prog(S2_JUMP[1], S2_JUMP[0] + 0.12, S2_JUMP[2])
            hgt = 8 * (1 - ((p - peak) / max(peak, 1 - peak)) ** 2)
            Wd.draw_char(v, h.right, H_PAL, S2_HERO_X0, dy=-max(hgt, 0), shadow=True)
            if t >= S2_JUMP[1] - 0.05:
                P.draw_bang(v, S2_HERO_X0 + 2, G - 34 - max(hgt, 0),
                            pop_scale(t, S2_JUMP[1] - 0.05, S2_JUMP[1], S2_JUMP[1] + 0.1, 1.3))
    elif t < S2_WALK[0]:
        Wd.draw_char(v, h.crouch_r if t < S2_JUMP[2] + 0.06 else h.right, H_PAL, S2_HERO_X0)
    else:
        hp, hx, walking = _walk(h.walk_r, t, *S2_WALK, S2_HERO_X0, S2_HERO_X1, 0.135)
        Wd.draw_char(v, hp if walking else h.right, H_PAL, hx)
    return _finish(v)


# ---------------------------------------------------------------- 镜头 3 · 8.10–10.50
S3_HERO_X, S3_SHE_X = S2_HERO_X1, S2_SHE_X
S3_BEAM = (9.20, 9.28)        # 开始下落、触地（「天」9.28）
S3_CLAP = (9.80, 10.00)       # 抬手、相碰（「搭」10.00）


def shot3(t: float) -> np.ndarray:
    lt = t - 8.10
    z = lerp(1.04, 1.09, ease_in_out(prog(lt, 0, 2.40)))
    shake = 0.0
    if S3_BEAM[1] <= t < S3_BEAM[1] + 0.12:
        shake = 2 * (1 - prog(t, S3_BEAM[1], S3_BEAM[1] + 0.12)) * (1 if int(t * 60) % 2 else -1)
    darken = 0.4 * ease_in(prog(t, 9.00, S3_BEAM[0])) * (1 - ease_out(prog(t, 10.10, 10.50)))
    v = View(Wd.bg_room(), 82, 45 + shake, z, darken=darken)
    h, s = S.hero(), S.she_poses()
    clap = t >= S3_CLAP[0]
    # 光柱：在两人身后
    mid = (S3_HERO_X + S3_SHE_X) / 2
    if t >= S3_BEAM[0]:
        p = ease_in(prog(t, *S3_BEAM))
        bottom = lerp(-60, G + 1, p)
        fade_out = 1 - prog(t, 10.20, 10.50)
        w = 58
        v.rect(mid - w / 2, -60, w, bottom + 60, hex_rgb("#fff6c8"), 0.55 * fade_out)
        v.rect(mid - w / 2 + 8, -60, w - 16, bottom + 60, hex_rgb("#ffffff"), 0.45 * fade_out)
        if t >= S3_BEAM[1]:
            ring = prog(t, S3_BEAM[1], S3_BEAM[1] + 0.3)
            v.rect(mid - w / 2 - 6 * ring, G - 1, w + 12 * ring, 2, hex_rgb("#fff3b0"), (1 - ring) * 0.9)
            rng = np.random.default_rng(int((t - S3_BEAM[1]) * 30) // 3)
            for k in range(14):
                life = ((t - S3_BEAM[1]) * 0.9 + k / 14) % 1
                sx = mid - w / 2 + 4 + (k * 37 % (w - 8))
                P.draw_sparkle(v, sx, G - 4 - life * 50, (1 - life) * fade_out, hex_rgb("#fffbe0"))
    # 两人：击掌时换成朝内的递手帧（掌心在两人正中）
    if clap:
        k = 2 if t >= S3_CLAP[1] - 0.05 else 1
        lean = ease_out(prog(t, *S3_CLAP))
        Wd.draw_char(v, h.offer_r[k], H_PAL, S3_HERO_X + 2.5 * lean)
        Wd.draw_char(v, s.offer_l[k], SHE_PAL, S3_SHE_X - 2.5 * lean)
        if t >= S3_CLAP[1]:
            pk = pop_scale(t, S3_CLAP[1], S3_CLAP[1] + 0.06, S3_CLAP[1] + 0.2, 1.2)
            for k2 in range(6):
                ang = k2 * math.pi / 3
                r = 3 + 5 * prog(t, S3_CLAP[1], S3_CLAP[1] + 0.25)
                P.draw_sparkle(v, mid + r * math.cos(ang), G - 6 + r * math.sin(ang),
                               (1 - prog(t, S3_CLAP[1], S3_CLAP[1] + 0.35)) * min(pk, 1))
    else:
        Wd.draw_char(v, h.right, H_PAL, S3_HERO_X)
        Wd.draw_char(v, s.left, SHE_PAL, S3_SHE_X)
    return _finish(v)


# ---------------------------------------------------------------- 镜头 4 · 10.50–14.92（分屏）
S4_SWITCH = (12.44, 12.56)     # 右半屏亮起（「你」12.56）
S4_CLICK = 14.20
S4_STAR = (14.32, 14.48)       # 星星起飞、撞到计数牌（「star」14.48）
S4_ROLL_END = 14.84            # 第一组最后一帧 14.867 秒时已停在 99


def _half_left(t: float) -> np.ndarray:
    v = View(Wd.bg_cinema_gray(), 80, 45, 1.25, OUT_W // 2, OUT_H)
    flick = 0.5 + 0.5 * math.sin(t * 9) * math.sin(t * 3.3)
    P.draw_cinema_screen(v, 52, 14, 56, 28, flick)
    gb, gg = Wd.gray_pal(H_PAL), Wd.gray_pal(SHE_PAL)
    back = S.lib_still("view-back")
    # 两人背对镜头坐着看银幕：只露出椅背以上的头和肩
    Wd.draw_char(v, back, gb, 66, shadow=False, dy=2)
    Wd.draw_char(v, S.she(back, "front"), gg, 94, shadow=False, dy=2)
    for cx in (66, 94):
        P.draw_seat(v, cx, G - 8)
    # 爆米花放在两张椅子中间的扶手上，she 那侧每隔一阵抖一下（伸手去拿）
    P.draw_popcorn(v, 76, G - 15 + (-1 if int(t * 2.3) % 3 == 0 else 0))
    v.rect(0, G - 1, 200, 40, hex_rgb("#2e2e33"))
    return v.finish()


def _half_right(t: float, star_count: int, count_pop: float) -> np.ndarray:
    v = View(Wd.bg_room(), 82, 45, 1.25, OUT_W // 2, OUT_H)
    h, s = S.hero(), S.she_poses()
    # 两人坐在桌后、面朝镜头。电脑背面朝镜头，机盖上沿和下巴齐平，脸完整露出，屏幕光映在脸上
    desk_top = G - 3
    lap_top = G - 10
    Wd.draw_char(v, h.front, H_PAL, 70, shadow=False)
    Wd.draw_char(v, s.front, SHE_PAL, 95, shadow=False)
    for fx in (70, 95):
        v.rect(fx - 8, G - 19, 16, 9, P.SCREEN, 0.12)
    P.draw_desk(v, 50, 114, desk_top, G + 30)
    for lx in (64.5, 89.5):
        P.draw_laptop(v, lx, lap_top, "back")
    # 点鼠标：she 手边桌面上亮一下
    if S4_CLICK <= t < S4_CLICK + 0.10:
        P.draw_sparkle(v, 104, desk_top - 1, 1.0)
    cy = 19.5
    P.draw_star_counter(v, 82, cy - 5.5, star_count, count_pop)
    if S4_STAR[0] <= t < S4_STAR[1]:
        p = ease_in(prog(t, *S4_STAR))
        x = lerp(95, 76.5, p)
        y = lerp(lap_top - 1, cy, p) - 8 * math.sin(p * math.pi)
        P.draw_star(v, x, y, 1.2)
    if t >= S4_STAR[1]:
        for k in range(6):
            ang = k * math.pi / 3 + 0.3
            r = 8 + 10 * prog(t, S4_STAR[1], S4_STAR[1] + 0.3)
            P.draw_sparkle(v, 82 + r * math.cos(ang), cy + r * math.sin(ang) * 0.6,
                           1 - prog(t, S4_STAR[1], S4_STAR[1] + 0.35), hex_rgb("#ffe078"))
    return v.finish()


def star_value(t: float) -> tuple[int, float]:
    if t < S4_STAR[1]:
        return 0, 1.0
    if t < S4_STAR[1] + 0.10:
        return 1, pop_scale(t, S4_STAR[1], S4_STAR[1] + 0.04, S4_STAR[1] + 0.10, 1.2)
    return 1 + int(98 * prog(t, S4_STAR[1] + 0.10, S4_ROLL_END)), 1.0


def shot4(t: float) -> np.ndarray:
    lt = t - 10.50
    sw = ease_out(prog(t, *S4_SWITCH))
    left = _half_left(t).astype(np.float32)
    left *= 1 - 0.6 * sw
    n, pop = star_value(t)
    right = _half_right(t, n, pop).astype(np.float32)
    right *= 0.4 + 0.6 * sw
    frame = np.concatenate([left, right], axis=1)
    # 分屏竖线：0–0.10 秒从上往下画出
    reveal = int(OUT_H * prog(lt, 0, 0.10))
    frame[:reveal, OUT_W // 2 - 6:OUT_W // 2 + 6] = 255
    return np.clip(frame * vignette(), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 组装
def _finish(v: View) -> np.ndarray:
    return np.clip(v.finish().astype(np.float32) * vignette(), 0, 255).astype(np.uint8)


def render(t: float) -> np.ndarray:
    for (t0, t1), fn in zip(SHOTS, (shot1, shot2, shot3, shot4)):
        if t < t1:
            return fn(t)
    return shot4(t)
