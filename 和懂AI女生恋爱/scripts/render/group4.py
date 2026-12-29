# -*- coding: utf-8 -*-
"""第四组：镜头 13–17（全局 48.733–65.333 秒）的逐帧画面。

衔接：第三组成片到第 1461 帧（48.700 秒）为止，最后一帧是镜头 12 的分屏：左边灰色小孩举着「C」卡，
右边是压暗 60% 的卧室一家三口。第四组从第 1462 帧（48.733 秒）开始。镜头 13 按分镜从 48.72 起：
右半屏沿用镜头 12 竖线「从上往下画」的做法，由上往下换成 kid3 的房间，同时按镜头 4 以来的同一公式变亮，
左半屏原样保留、压暗。竖线左滑时，全屏画面的右半边与分屏右半屏逐像素相同（同第三组 FULL_CAM_X 的做法），
人物不跳。第四组到第 1959 帧（65.300 秒）为止，即全片最后一帧。时间全部用全局秒。
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np

import group2 as G2
import group3 as G3
import props as P
import props2 as Q
import props4 as F
import sprites as S
import world as Wd
from canvas import (OUT_H, OUT_W, View, ease_in, ease_in_out, ease_out, hex_rgb, lerp, pal_key,
                    pop_scale, prog, tile, vignette)

FPS = 30
START = 1462 / FPS
END_FRAME = 1960
END = END_FRAME / FPS
SHOTS = [(START, 53.48), (53.48, 55.36), (55.36, 60.08), (60.08, 62.28), (62.28, END)]
G = Wd.GROUND
OUT = P.OUTLINE
H_PAL, SHE_PAL = S.HERO_PAL, S.SHE_PAL
SKIN = hex_rgb("#ffe078")
WARM_SHADE = (110, 60, 40)
HW_PAL, SW_PAL = S.tint_pal(H_PAL, WARM_SHADE, 0.18), S.tint_pal(SHE_PAL, WARM_SHADE, 0.18)
KID_PAL = {**H_PAL, "h": hex_rgb("#a8805f"), "s": hex_rgb("#7d5a40"), "b": hex_rgb("#6cb6e8"),
           "c": hex_rgb("#ffffff"), "k": hex_rgb("#39393f")}


def finish(img: np.ndarray) -> np.ndarray:
    return np.clip(img.astype(np.float32) * vignette(), 0, 255).astype(np.uint8)


def kid_pose(p: S.Pose) -> S.Pose:
    """你家娃：hero 的帧，衣服上的条纹换成白色、鞋换成深色（配色见 KID_PAL：棕发、浅蓝上衣）。"""
    body_top = next((i for i, r in enumerate(p.rows) if "b" in r), S.H)
    rows = [r.replace("b", "k") if i >= S.GROUND_ROW - 2 else (r.replace("h", "c") if i >= body_top else r)
            for i, r in enumerate(p.rows)]
    return S.Pose(tuple(rows), p.anchor, "kid_" + p.name)


def kneel(p: S.Pose) -> S.Pose:
    """单膝跪地（朝右）：屈膝帧整体下沉 2 行，前腿立起（膝盖朝前、脚踩地），后膝着地。"""
    blank = "." * S.W
    rows = [list(r) for r in [blank, blank, *p.rows[:25], *p.rows[27:]]]
    for y, seg in ((23, "####"), (24, "bbb#"), (25, "#bb#"), (26, "#bbbb#")):
        for k, c in enumerate(seg):
            rows[y][26 + k] = c
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_kneel")


def shocked(p: S.Pose) -> S.Pose:
    """瞪眼：眼框涂白，只在中心留一个小瞳孔。"""
    rows = [list(r) for r in p.rows]
    for x0, y0, x1, y1 in S._eye_boxes(p.rows):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                rows[y][x] = "w"
        rows[(y0 + y1 + 1) // 2][(x0 + x1 + 1) // 2] = "#"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_shock")


def mouth_open_front(p: S.Pose) -> S.Pose:
    """正面帧张嘴：嘴下面那一行描边改成红色口腔。"""
    rows = [list(r) for r in p.rows]
    for y in range(len(rows) - 1):
        for x, c in enumerate(rows[y]):
            if c == "o" and rows[y + 1][x] == "#":
                rows[y + 1][x] = "r"
    return S.Pose(tuple("".join(r) for r in rows), p.anchor, p.name + "_open")


@lru_cache(maxsize=1)
def pz() -> dict:
    h, s = S.hero(), S.she_poses()
    sit = S.lib_frames("sit")[2]
    return {
        "kid_desk": kid_pose(S.armless_front(h.front)), "kid_front": kid_pose(h.front),
        "kid_left": kid_pose(S.lib_still("view-left")),
        "kid_walk_l": [kid_pose(p) for p in S.lib_frames("walk-left", walk=True)],
        "h_walk_r": S.lib_frames("walk-right", walk=True), "h_offer_r": h.offer_r, "h_crouch": h.crouch_r,
        "s_stand_l": s.offer_l[0], "s_offer_l": s.offer_l, "s_left": s.left, "s_front": s.front,
        "h_rear": S.lib_still("view-rear-quarter"), "h_kneel": kneel(h.crouch_r),
        "h_sit": sit, "h_sit_talk": S.mouth_open_side(sit), "h_sit_shock": S.mouth_open_side(shocked(sit)),
        "s_front_open": mouth_open_front(s.front),
    }


# ================================================================ 镜头 13 · 48.72–53.48 你家娃
S13_WIPE = (48.72, 48.82)              # 右半屏由上往下换成 kid3 的房间，同时变亮（「你」48.80）
S13_RUB = (49.60, 49.92)               # 搓手两次（「手」49.60）
S13_TAPS = tuple(round(49.92 + 0.08 * k, 2) for k in range(len(F.CODE_SEGS)))   # 「Python」起每次落手
S13_SLIDE = (50.80, 51.04)             # 竖线向左滑出，右侧扩成全屏
S13_GROW = (50.92, 50.98, 51.04)       # 拉长、冲过头、落成 kid5（「岁」51.04）
S13_BG = (51.04, 51.36)                # 幼儿园从右滑入
S13_PICK = (51.44, 51.62)              # 地上的书跳进怀里
S13_WALK = (51.76, 52.16)              # 抱书走到机柜旁
S13_INSERT = (52.18, 52.26, 52.30)     # 第一本书塞进插槽
S13_LIT = 52.40                        # 机柜亮（「RAG」52.40）
S13_SUCK = ((52.80, 52.98), (52.98, 53.16))   # 剩下两本被吸进去
KID3_SCALE, KID5_SCALE = 0.75, 0.875   # kid3 与镜头 12 的灰色小孩同高（左右对照）
KID_X, KID_STOP = 78.0, 70.0           # 右半屏站位与灰色小孩（76，左相机 80）同一屏幕位置
DESK_TOP13, MON_X = G - 3.5, 93.0
FULL_CAM = (G2.RIGHT_CAM[0] - OUT_W / 2 / (12 * G2.SPLIT_Z) / 2, G2.RIGHT_CAM[1])
UNIT_PX = 12 * G2.SPLIT_Z               # 全屏 z=1.25 时 1 逻辑像素 = 15 屏幕像素
RACK_X, BOOKS_X = 56.0, 88.0
N_BOOKS = 3


def kid_scale(t: float) -> float:
    if t < S13_GROW[0]:
        return KID3_SCALE
    if t < S13_GROW[1]:
        return 0.875
    return 1.0 if t < S13_GROW[2] else KID5_SCALE


def _taps_done(t: float) -> int:
    return sum(t >= k for k in S13_TAPS)


def kid_hands(t: float) -> tuple[list[tuple[float, float]], bool]:
    """kid 两只手的位置，以及键盘这一帧是否被按下。"""
    dt = DESK_TOP13
    if S13_RUB[0] <= t < S13_RUB[1]:
        ph = math.sin(2 * math.pi * (t - S13_RUB[0]) / 0.16)
        return [(KID_X - 1.0 + 0.7 * ph, dt - 2.6), (KID_X + 1.0 - 0.7 * ph, dt - 2.6)], False
    if S13_TAPS[0] <= t < S13_TAPS[-1] + 0.2:
        down = next((i for i, k in enumerate(S13_TAPS) if k <= t < k + 0.05), None)
        ys = [dt - 2.2, dt - 2.2]
        if down is not None:
            ys[down % 2] = dt - 1.2
        return [(KID_X - 2.6, ys[0]), (KID_X + 2.6, ys[1])], down is not None
    return [(KID_X - 2.6, dt - 1.2), (KID_X + 2.6, dt - 1.2)], False


def draw_kid_at_desk(v: View, t: float) -> None:
    """镜头 13 房间：kid 站在小书桌后（桌子挡住下半身），手放在小键盘上，右边一台小显示器。"""
    s = kid_scale(t)
    pose = pz()["kid_desk"]
    ox, oy = Wd.draw_char(v, pose, KID_PAL, KID_X, scale=s, shadow=False)
    F.draw_kid_desk(v, 64, 102, DESK_TOP13)
    hands, pressed = kid_hands(t)
    F.draw_mini_keyboard(v, KID_X, DESK_TOP13, pressed)
    n = _taps_done(t)
    cursor = int(t * 4) % 2 == 0 or (n and t < S13_TAPS[min(n, len(S13_TAPS)) - 1] + 0.3)
    F.draw_monitor(v, MON_X, DESK_TOP13, n, bool(cursor))
    for col, (hx, hy) in zip((15.0, 27.0), hands):
        G3.R.draw_thin_arm(v, ox + col * s, oy + 20.5 * s, hx, hy, KID_PAL["b"])
        v.rect(hx - 0.9, hy - 0.9, 1.8, 1.8, OUT)
        v.rect(hx - 0.45, hy - 0.45, 0.9, 0.9, SKIN)


def room13_half(t: float) -> np.ndarray:
    v = G2.half_view(Wd.bg_room(), G2.RIGHT_CAM)
    draw_kid_at_desk(v, t)
    return v.finish()


def room13_full(t: float) -> np.ndarray:
    v = View(Wd.bg_room(), FULL_CAM[0], FULL_CAM[1], G2.SPLIT_Z)
    draw_kid_at_desk(v, t)
    return v.finish()


def old_bedroom(t: float) -> np.ndarray:
    """镜头 12 的右半屏（一家三口），换场时竖线尖以下还露着它。"""
    v = G2.half_view(Wd.bg_bedroom_night(), G3.BED_CAM)
    G3.draw_family(v, t)
    return v.finish()


def _book_slot(k: int) -> tuple[float, float]:
    """第 k 层插槽口（书塞进去的位置，书底中心）。"""
    y0 = G - F.RACK_H
    return RACK_X - F.RACK_W / 2 + 4.75, y0 + 4.5 + 3.3 * k + 1.6


def kg_kid(t: float) -> tuple[S.Pose, float]:
    z = pz()
    if t < S13_WALK[0]:
        return z["kid_front"], KID_X
    if t < S13_WALK[1]:
        k = int((t - S13_WALK[0]) / 0.1) % 4
        return z["kid_walk_l"][k], lerp(KID_X, KID_STOP, prog(t, *S13_WALK))
    return z["kid_left"], KID_STOP


def _arms_stack(x: float, t: float) -> tuple[float, float]:
    """怀里那摞书的底边中心：正面时在胸前，朝左走时在身体左前方。"""
    return (x - 3.5, G - 2.2) if t >= S13_WALK[0] else (x, G - 2.0)


def draw_kg_books(v: View, t: float, kid_x: float) -> None:
    if t < S13_PICK[0]:
        F.draw_book_stack(v, BOOKS_X, G, N_BOOKS)
        return
    sx, sy = _arms_stack(kid_x, t)
    if t < S13_PICK[1]:                                        # 从地上弧线跳进怀里
        p = ease_out(prog(t, *S13_PICK))
        F.draw_book_stack(v, lerp(BOOKS_X, sx, p), lerp(G, sy, p) - 6 * math.sin(math.pi * p), N_BOOKS)
        return
    left = N_BOOKS - (t >= S13_INSERT[0]) - sum(t >= a for a, _ in S13_SUCK)
    F.draw_book_stack(v, sx, sy, left)
    top_y = lambda n: sy - n * (F.BOOK_H + 0.4)              # noqa: E731
    flights = [(S13_INSERT[0], S13_INSERT[2], 1, N_BOOKS - 1)]
    flights += [(a, b, 2 + i, N_BOOKS - 2 - i) for i, (a, b) in enumerate(S13_SUCK)]
    for a, b, slot, idx in flights:
        if not a <= t < b:
            continue
        p = prog(t, a, b)
        tx, ty = _book_slot(slot)
        e = ease_in(p) if slot >= 2 else ease_out(min(1.0, p * 1.5))
        sc = 1.0 if p < 0.7 else 1 - (p - 0.7) / 0.3 * 0.8    # 最后一段缩进插槽
        F.draw_book(v, lerp(sx, tx, e), lerp(top_y(idx), ty, e), F.BOOK_COLORS[idx % 4], sc)


def draw_kg(v: View, t: float, kid_dx: float = 0.0) -> None:
    F.draw_kg_sign(v)
    lit = t >= S13_LIT
    flash = 1 - prog(t, S13_LIT, S13_LIT + 0.4) if lit else 0.0
    F.draw_server_rack(v, RACK_X, G, lit, t, flash)
    pose, x = kg_kid(t)
    Wd.draw_char(v, pose, KID_PAL, x + kid_dx, scale=kid_scale(t))
    draw_kg_books(v, t, x + kid_dx)
    if lit and t < S13_LIT + 0.5:
        a = math.sin(math.pi * prog(t, S13_LIT, S13_LIT + 0.5))
        for dx, dy in ((-9, -20), (8, -21), (-10, -8), (9, -11)):
            P.draw_sparkle(v, RACK_X + dx, G + dy, a, F.GREEN)


def kg_full(t: float, kid_dx: float = 0.0) -> np.ndarray:
    v = View(F.bg_kindergarten(), FULL_CAM[0], FULL_CAM[1], G2.SPLIT_Z)
    draw_kg(v, t, kid_dx)
    return v.finish()


def shot13(t: float) -> np.ndarray:
    half = OUT_W // 2
    if t < S13_SLIDE[0]:
        wl, wr = G2.split_weights(t, G3.S12_SPLIT[0], S13_WIPE[0])
        left = G3.kid_side(t).astype(np.float32) * wl
        right = room13_half(t).astype(np.float32) * wr
        tip = OUT_H if t >= S13_WIPE[1] else int(round(OUT_H * ease_out(prog(t, *S13_WIPE))))
        if tip < OUT_H:                    # 竖线尖以下仍是镜头 12 压暗的卧室
            right[tip:] = old_bedroom(t)[tip:].astype(np.float32) * 0.4
        frame = np.concatenate([left, right], axis=1)
        frame[:, half - 6:half + 6] = 255
        return finish(frame)
    if t < S13_BG[0]:                      # 竖线带着左半屏一起滑出
        d = int(round(lerp(half, -12, ease_in_out(prog(t, *S13_SLIDE)))))
        frame = room13_full(t).astype(np.float32)
        if d > 0:
            frame[:, :d] = G3.kid_side(t)[:, half - d:].astype(np.float32) * 0.4
        frame[:, max(0, d - 6):max(0, d + 6)] = 255
        return finish(frame)
    if t < S13_BG[1]:                      # 幼儿园从右滑入，kid 留在原地
        off = int(round(OUT_W * (1 - ease_out(prog(t, *S13_BG)))))
        frame = room13_full(t)
        kg = kg_full(t, -off / UNIT_PX)
        frame[:, off:] = kg[:, :OUT_W - off]
        return finish(frame)
    return finish(kg_full(t))


# ================================================================ 镜头 14 · 53.48–55.36 灰色下跪
S14_WALK = (53.48, 54.40)
S14_LEAN = (54.60, 54.74)
S14_KNEEL = (54.74, 54.88)             # 膝盖着地 54.88（「跪」）
S14_BOX = (54.88, 54.96)
S14_X = (54.90, 55.04)                 # 红叉砸下 55.04（「地」）
BOY_X0, BOY_X1, GIRL_X = 48.0, 72.0, 96.0
X_C = (84.0, G - 13.0)


def boy14(t: float) -> tuple[S.Pose, float, float]:
    z = pz()
    if t < S14_WALK[1]:
        k = int((t - S14_WALK[0]) / 0.115) % 4
        return z["h_walk_r"][k], lerp(BOY_X0, BOY_X1, prog(t, *S14_WALK)), 0.0
    if t < S14_LEAN[0]:
        return z["h_offer_r"][0], BOY_X1, 0.0
    if t < S14_KNEEL[0]:
        return z["h_offer_r"][1], BOY_X1, 0.0
    if t < S14_KNEEL[1]:
        return z["h_crouch"], BOY_X1, lerp(-0.5, 0.5, ease_in(prog(t, *S14_KNEEL)))
    return z["h_kneel"], BOY_X1, 0.0


def shot14(t: float) -> np.ndarray:
    shake = G3._shake(t, S14_KNEEL[1], 0.08, 0.6) + G3._shake(t, S14_X[1], 0.12, 1.5)
    v = View(Wd.gray_room(), 80, 45 + shake, 1.0)
    Wd.draw_char(v, pz()["s_stand_l"], G2.GG_PAL, GIRL_X)
    pose, x, dy = boy14(t)
    Wd.draw_char(v, pose, G2.GB_PAL, x, dy=dy)
    if t >= S14_LEAN[0]:
        bx, by = x + 9.5, G - 6.0 + dy
        F.draw_ring_box(v, bx, by, prog(t, *S14_BOX))
        v.rect(bx - 3.2, by - 2.0, 1.8, 1.8, (40, 40, 44))
        v.rect(bx - 2.8, by - 1.6, 1.0, 1.0, G2.GB_PAL["y"])
    if t >= S14_X[0]:
        Q.draw_red_x(v, X_C[0], lerp(X_C[1] - 30, X_C[1], ease_in(prog(t, *S14_X))), 8)
    return finish(v.finish())


# ================================================================ 镜头 15 · 55.36–60.08 终端求婚
S15_COLOR = (55.36, 55.44)             # 从灰色切回彩色
S15_OPEN = (55.76, 56.08)              # 掀开屏幕，56.08 亮屏（「终」）
S15_PUSH = (56.08, 56.48)              # 推近到屏幕
S15_CU = (56.38, 56.48)                # 近景画面叠入
S15_HANDS_IN = (56.48, 56.62)
MID_CAM, MID_Z, PUSH_Z = (106.0, 50.0), 1.5, 8.0
HERO15_X, SHE15_X = 96.0, 133.0
CU_CAM, CU_Z = (40.0, 22.5), 2.0
TERM = (9.0, 1.5, 71.0, 31.5)          # 近景终端窗口（x0, y0, x1, y1），宽占画面 78%
GLYPH_PX = 0.375                       # 点阵字每像素 = 0.375 逻辑像素（近景下 9 屏幕像素）
LINE_Y0, LINE_H, TEXT_X = 7.0, 6.0, 11.0
WORDS = (">", "git", "commit", "-m", '"余生只维护你这一个仓库"')
CHUNKS = {"git": (57.36, 57.36, 57.433), "commit": (57.52, 57.52, 57.60, 57.60, 57.68, 57.68),
          "-m": (57.853, 57.92)}
MSG_TIMES = (58.40, 58.56, 58.72, 58.88, 59.04, 59.20, 59.28, 59.36, 59.52, 59.60, 59.84)
QUOTE_TIMES = (MSG_TIMES[0] - 1 / FPS, MSG_TIMES[-1] + 1 / FPS)
S15_ENTER_MOVE = (QUOTE_TIMES[1], 59.95)
S15_LIFT = (59.88, 60.00)              # 食指抬高
S15_SLAM = (59.99, 60.06)              # 砸回车，第 1802 帧（60.067）接触 = 本镜最后一帧
ENTER_KEY = (62.0, 34.6, 69.0, 37.6)
TEXT_COL = {"prompt": F.GREEN, "cmd": P.WHITE, "msg": F.YELLOW}


@lru_cache(maxsize=1)
def term_glyphs() -> tuple[tuple[str, float, float, float, tuple], ...]:
    """终端里每个字：(字, x, y, 出现时刻, 颜色)。位置按最终整行排好，打字时只是逐个显现，不会跳行。"""
    cap = int((TERM[2] - TERM[0] - 2 * (TEXT_X - TERM[0])) / GLYPH_PX)
    lay = F.layout_words(list(WORDS), cap)
    times: list[float] = [-1.0]
    for w in WORDS[1:4]:
        times += list(CHUNKS[w])
    times += [QUOTE_TIMES[0], *MSG_TIMES, QUOTE_TIMES[1]]
    chars = [c for c in lay if c[0] != " "]
    if len(chars) != len(times):
        raise ValueError(f"终端字数 {len(chars)} 与出现时刻 {len(times)} 对不上")
    out, it = [], iter(times)
    pending = []
    for ch, line, col in lay:
        if ch == " ":
            pending.append((line, col))
            continue
        ta = next(it)
        kind = "prompt" if ch == ">" else ("msg" if line > 0 or ord(ch) > 127 or ch == '"' else "cmd")
        for pl, pc in pending:                                 # 空格跟着下一个字一起出现
            out.append((" ", TEXT_X + pc * GLYPH_PX, LINE_Y0 + pl * LINE_H, ta, TEXT_COL[kind]))
        pending = []
        out.append((ch, TEXT_X + col * GLYPH_PX, LINE_Y0 + line * LINE_H, ta, TEXT_COL[kind]))
    return tuple(out)


def type_taps() -> tuple[float, ...]:
    """每一次落手的时刻（音效、手部动作共用）。"""
    return tuple(sorted({g[3] for g in term_glyphs() if g[3] > 0}))


def laptop_open(t: float) -> float:
    return ease_out(prog(t, *S15_OPEN))


def hero15_hand(t: float) -> tuple[float, float]:
    lid_top = F.LAP_BOTTOM - 3 - 6.0 * laptop_open(t)
    if t < S15_OPEN[0]:
        return F.LAP_X + 2.5, F.LAP_BOTTOM - 4.0
    if t < S15_OPEN[1] + 0.06:
        return F.LAP_X + 2.5, lid_top
    p = ease_out(prog(t, S15_OPEN[1] + 0.06, S15_OPEN[1] + 0.2))
    return F.LAP_X + 2.5, lerp(lid_top, F.LAP_BOTTOM - 2.5, p)


def draw_desk_scene(v: View) -> None:
    F.draw_back_desk(v)
    F.draw_lamp(v)


def mid15(t: float, cam: tuple[float, float], z: float) -> np.ndarray:
    v = View(F.bg_room_warm(), cam[0], cam[1], z)
    draw_desk_scene(v)
    on = t >= S15_OPEN[1]
    F.draw_desk_laptop(v, laptop_open(t), on, t, 0)
    if on and t < S15_OPEN[1] + 0.2:
        v.rect(F.LAP_X - 3, F.LAP_BOTTOM - 13, 17, 13, P.WHITE, 0.3 * (1 - prog(t, S15_OPEN[1], S15_OPEN[1] + 0.2)))
    Wd.draw_char(v, pz()["h_rear"], HW_PAL, HERO15_X, dy=3, shadow=False)
    F.draw_chair_back(v, HERO15_X)
    hx, hy = hero15_hand(t)
    Q.draw_arm(v, HERO15_X + 7.0, G - 4.0, hx, hy, HW_PAL["b"])
    Q.draw_fist(v, hx, hy)
    Wd.draw_char(v, pz()["s_stand_l"], SW_PAL, SHE15_X)
    return v.finish()


def _last_visible(t: float) -> tuple[float, float, float]:
    """最后一个已出现的字的右沿 x、所在行 y，以及它出现的时刻。"""
    vis = [g for g in term_glyphs() if g[3] <= t]
    ch, x, y, ta, _ = vis[-1]
    return x + F.glyph_w(ch) * GLYPH_PX, y, ta


def draw_terminal_cu(v: View, t: float) -> None:
    x0, y0, x1, y1 = TERM
    v.rect(x0 - 2.5, y0 - 4, x1 - x0 + 5, y1 - y0 + 6.5, OUT)                 # 屏幕边框（机盖）
    v.rect(x0 - 1.5, y0 - 3, x1 - x0 + 3, y1 - y0 + 4.5, hex_rgb("#a6a5ae"))
    v.rect(x0, y0, x1 - x0, y1 - y0, F.TERM_BG)
    v.rect(x0, y0, x1 - x0, 3, hex_rgb("#30363d"))
    for k, col in enumerate(("#f04438", "#f4a33e", "#26a641")):
        v.rect(x0 + 1.5 + 2.5 * k, y0 + 1, 1, 1, hex_rgb(col))
    for ch, gx, gy, ta, col in term_glyphs():
        if ta <= t:
            F.draw_glyph(v, ch, gx, gy, col, GLYPH_PX)
    cx, cy, ta = _last_visible(t)
    if t - ta < 0.3 or int(t * 4) % 2 == 0:
        v.rect(cx + 0.4, cy + 0.6, 2.0, 4.6, F.GREEN)


def draw_deck(v: View, pressed: bool) -> None:
    """机身键盘区：灰色机身，三排按键，右侧一个大回车键。"""
    v.rect(2, 33.5, 76, 13, OUT)
    v.rect(3, 34.2, 74, 12, hex_rgb("#c4c4ca"))
    v.rect(3, 34.2, 74, 0.8, hex_rgb("#e4e4e8"))
    for r, y in enumerate((35.2, 38.0, 40.8)):
        for k in range(14 - (r == 0) * 2):
            x = 6 + r * 1.2 + 3.9 * k
            if x + 3 > ENTER_KEY[0] - 0.5 and y < ENTER_KEY[3]:
                continue
            v.rect(x, y, 3.2, 2.2, hex_rgb("#8a8a92"))
            v.rect(x, y, 3.2, 0.6, hex_rgb("#a6a5ae"))
    ex0, ey0, ex1, ey1 = ENTER_KEY
    dy = 0.4 if pressed else 0.0
    v.rect(ex0 - 0.5, ey0 - 0.5 + dy, ex1 - ex0 + 1, ey1 - ey0 + 1, OUT)
    v.rect(ex0, ey0 + dy, ex1 - ex0, ey1 - ey0, hex_rgb("#f4a33e") if pressed else hex_rgb("#a6a5ae"))


def cu_hands(t: float) -> tuple[list[tuple[float, float]], bool, bool]:
    """返回两只手（左、右）的掌心位置、右手是否伸出食指、回车是否按下。"""
    rise = ease_out(prog(t, *S15_HANDS_IN))
    base_y = lerp(50.0, 36.6, rise)
    taps = type_taps()
    ys = [base_y, base_y]
    if t < S15_ENTER_MOVE[0]:
        i = next((k for k, tk in enumerate(taps) if tk <= t < tk + 0.05), None)
        if i is not None:
            ys[i % 2] = base_y + 0.8
        return [(26.0, ys[0]), (50.0, ys[1])], False, False
    rx = lerp(50.0, 65.5, ease_in_out(prog(t, *S15_ENTER_MOVE)))
    contact_y = ENTER_KEY[1] - 1.6                         # 食指压在回车键上时掌心的 y
    if t < S15_SLAM[0]:
        ry = lerp(base_y, base_y - 6.0, ease_out(prog(t, *S15_LIFT)))
        return [(26.0, base_y), (rx, ry)], t >= S15_LIFT[0], False
    p = prog(t, *S15_SLAM)
    ry = lerp(base_y - 6.0, contact_y, ease_in(p))
    return [(26.0, base_y), (rx, ry)], True, p >= 1.0


def draw_cu_hand(v: View, x: float, y: float, finger: bool, thumb: int) -> None:
    """近景里的手：深色袖子从画面下沿伸上来，手掌是带拇指的圆角块。thumb=+1 拇指在右，-1 在左。"""
    sleeve = HW_PAL["b"]
    v.rect(x - 4.2, y + 2.0, 8.4, 50 - y, OUT)
    v.rect(x - 3.4, y + 2.6, 6.8, 50 - y, sleeve)
    v.rect(x - 3.6, y - 2.6, 7.2, 5.4, OUT)
    v.rect(x - 4.2, y - 1.8, 8.4, 3.8, OUT)
    v.rect(x - 3.0, y - 2.0, 6.0, 4.2, SKIN)
    v.rect(x - 3.6, y - 1.2, 7.2, 2.6, SKIN)
    v.rect(x - 2.0, y - 2.0, 4.0, 0.6, hex_rgb("#fff0b0"))
    tx = x + thumb * 4.4
    v.rect(tx - 1.2, y - 0.6, 2.4, 2.4, OUT)
    v.rect(tx - 0.6, y - 0.1, 1.2, 1.4, SKIN)
    if finger:                                             # 食指朝下伸出
        v.rect(x - 1.1, y + 2.0, 2.2, 3.4, OUT)
        v.rect(x - 0.5, y + 2.0, 1.0, 2.8, SKIN)


def closeup15(t: float) -> np.ndarray:
    v = View(F.bg_bokeh(0.45), CU_CAM[0], CU_CAM[1], CU_Z)
    draw_terminal_cu(v, t)
    hands, finger, pressed = cu_hands(t)
    draw_deck(v, pressed)
    v.rect(TERM[0], 33.5, TERM[2] - TERM[0], 3, hex_rgb("#9cd4f5"), 0.12)     # 屏幕光映在键盘上
    draw_cu_hand(v, *hands[0], False, 1)
    draw_cu_hand(v, *hands[1], finger, -1)
    if pressed:                                            # 接触帧：回车键四周几道冲击短线
        ex0, ey0, ex1, ey1 = ENTER_KEY
        for x, y, w, h in ((ex0 - 4.5, ey0 + 0.5, 2.5, 0.7), (ex1 + 2.0, ey0 + 0.5, 2.5, 0.7),
                           (ex0 - 3.5, ey0 - 2.5, 0.7, 1.8), (ex1 + 2.8, ey0 - 2.5, 0.7, 1.8)):
            v.rect(x, y, w, h, P.WHITE)
    return v.finish()


def _desaturate(frame: np.ndarray, color: float) -> np.ndarray:
    if color >= 1:
        return frame
    f = frame.astype(np.float32)
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    return f * color + lum[..., None] * (1 - color)


def shot15(t: float) -> np.ndarray:
    if t < S15_PUSH[0]:
        return finish(_desaturate(mid15(t, MID_CAM, MID_Z), prog(t, *S15_COLOR)))
    if t >= S15_CU[1]:
        return finish(closeup15(t))
    e = ease_in_out(prog(t, *S15_PUSH))
    z = MID_Z * (PUSH_Z / MID_Z) ** e
    cam = (lerp(MID_CAM[0], F.SCREEN_C[0], e), lerp(MID_CAM[1], F.SCREEN_C[1], e))
    frame = mid15(t, cam, z).astype(np.float32)
    if t >= S15_CU[0]:                                     # 近景从屏幕位置放大叠入
        p = prog(t, *S15_CU)
        s = lerp(0.85, 1.0, ease_out(p))
        cu = cv2.resize(closeup15(t), (round(OUT_W * s), round(OUT_H * s)), interpolation=cv2.INTER_AREA)
        y0, x0 = (OUT_H - cu.shape[0]) // 2, (OUT_W - cu.shape[1]) // 2
        region = frame[y0:y0 + cu.shape[0], x0:x0 + cu.shape[1]]
        region[:] = region * (1 - p) + cu.astype(np.float32) * p
    return finish(frame)


# ================================================================ 镜头 16 · 60.08–62.28 含泪
S16_WELL = (60.40, 60.64)              # 泪水渐满，60.64 出现高光（「湿」）
S16_TREMBLE = (61.20, 61.92)           # 「颤」
S16_MOUTH = 61.52
SHE16_SCALE, SHE16_ORIGIN = 2.0, (0.0, -2.0)
SHE16_PAL = S.tint_pal(SHE_PAL, (255, 200, 150), 0.06)
TEAR = hex_rgb("#9cd4f5")


def _eye_world(box: tuple[int, int, int, int], dx: float) -> tuple[float, float, float, float]:
    s, (ox, oy) = SHE16_SCALE, SHE16_ORIGIN
    x0, y0, x1, y1 = box
    return ox + dx + x0 * s, oy + y0 * s, ox + dx + (x1 + 1) * s, oy + (y1 + 1) * s


def draw_tears(v: View, t: float, rows: tuple[str, ...], dx: float) -> None:
    """泪水停在眼眶里：眼框下半部分涨起一层浅蓝，上沿一道亮线；满了以后瞳孔上出现白色高光。"""
    f = ease_in(prog(t, *S16_WELL))
    if f <= 0:
        return
    for k, box in enumerate(S._eye_boxes(rows)):
        x0, y0, x1, y1 = _eye_world(box, dx)
        level = y1 - f * 0.45 * (y1 - y0)
        v.rect(x0 - 0.5, level, x1 - x0 + 1.0, y1 - level + 0.5, TEAR, 0.55)
        v.rect(x0 - 0.5, level, x1 - x0 + 1.0, 0.5, P.WHITE, 0.7)
        if t >= S16_WELL[1]:
            v.rect(x1 - 2.0, y0 + 1.6, 1.2, 1.2, P.WHITE)
            v.rect(x0 + 0.6, level + 0.8, 0.7, 0.7, P.WHITE, 0.9)
            a = 1 - prog(t, S16_WELL[1], S16_WELL[1] + 0.35)
            if a > 0:
                P.draw_sparkle(v, x1 + 1.5 if k else x0 - 1.5, y0 - 1.0, a)


def shot16(t: float) -> np.ndarray:
    v = View(F.bg_bokeh(), CU_CAM[0], CU_CAM[1], CU_Z)
    dx = 0.0
    if S16_TREMBLE[0] <= t < S16_TREMBLE[1]:
        dx = 0.5 if int((t - S16_TREMBLE[0]) * 15) % 2 == 0 else -0.5
    pose = pz()["s_front_open"] if t >= S16_MOUTH else pz()["s_front"]
    ox, oy = SHE16_ORIGIN
    v.blit(tile(pose.rows, pal_key(SHE16_PAL), SHE16_SCALE), ox + dx, oy)
    draw_tears(v, t, pose.rows, dx)
    return finish(v.finish())


# ================================================================ 镜头 17 · 62.28–65.33 先别急着 merge
S17_PALM = 62.28                       # 一帧弹到「停」（「先」62.32）
S17_PALM_DOWN = (63.28, 63.44)
S17_GLASSES = (63.44, 63.68)           # 拿眼镜戴上，63.68 戴好（「测」）
S17_BAR = (63.68, 64.56)
S17_CHECKS = (63.84, 64.00, 64.16, 64.32, 64.48)
S17_RED = 64.60
S17_BUG = (64.64, 64.72, 64.82)        # 「bug」64.72 到最大
S17_SHOCK = 64.72
S17_SWEAT = (64.90, END)
S17_FREEZE = 65.00
HERO17_X, HERO17_DY = 96.0, -5.0
BAR_C = (118.0, G - 29.5)


def she17(t: float) -> tuple[S.Pose, tuple[float, float] | None]:
    """返回 she 的姿态，以及（拿眼镜途中）手和眼镜的位置。"""
    z = pz()
    if t < S17_PALM_DOWN[0]:
        return z["s_offer_l"][2], None
    if t < S17_PALM_DOWN[1]:
        return z["s_offer_l"][1], None
    if t < S17_GLASSES[1]:
        p = ease_out(prog(t, *S17_GLASSES))
        ex, ey = _she_eye17()
        return z["s_left"], (lerp(SHE15_X - 4.0, ex, p), lerp(G - 6.0, ey, p))
    return z["s_left"], None


def _she_eye17() -> tuple[float, float]:
    x0, y0, x1, y1 = S._eye_boxes(pz()["s_left"].rows)[0]
    ox, oy = Wd.char_origin(pz()["s_left"], SHE15_X)
    return ox + (x0 + x1 + 1) / 2, oy + (y0 + y1 + 1) / 2


def hero17(t: float) -> tuple[S.Pose, float]:
    z = pz()
    if t < S17_SHOCK:
        return z["h_sit_talk"], 0.0
    hop = -1.0 if t < S17_SHOCK + 0.1 else 0.0
    return z["h_sit_shock"], hop


def draw_stool(v: View, cx: float) -> None:
    v.rect(cx - 8, G - 6, 16, 2, OUT)
    v.rect(cx - 7, G - 5.6, 14, 1.0, hex_rgb("#a8714b"))
    for x in (cx - 7, cx + 5):
        v.rect(x, G - 4, 2, 4, OUT)


def shot17(t_real: float) -> np.ndarray:
    t = min(t_real, S17_FREEZE)
    v = View(F.bg_room_warm(), MID_CAM[0], MID_CAM[1], MID_Z)
    draw_desk_scene(v)
    F.draw_desk_laptop(v, 1.0, True, t, 2)
    draw_stool(v, HERO17_X)
    hp, hop = hero17(t)
    ox, oy = Wd.draw_char(v, hp, HW_PAL, HERO17_X, dy=HERO17_DY + hop, shadow=False)
    sp, carry = she17(t)
    Wd.draw_char(v, sp, SW_PAL, SHE15_X)
    if t < S17_PALM_DOWN[0]:
        px, py = G2.palm(sp, SHE15_X, "left")
        F.draw_palm(v, px - 1.0, py - 2.5)
    if carry:
        Q.draw_fist(v, carry[0] + 1.5, carry[1] + 2.0)
        F.draw_glasses_folded(v, *carry)
    elif t >= S17_GLASSES[1]:
        x0, y0, x1, y1 = S._eye_boxes(sp.rows)[0]
        sox, soy = Wd.char_origin(sp, SHE15_X)
        F.draw_glasses(v, sox + x0, soy + y0, sox + x1, soy + y1)
    if t >= S17_BAR[0]:
        n = sum(t >= c for c in S17_CHECKS)
        pop = pop_scale(t, S17_CHECKS[n - 1], S17_CHECKS[n - 1] + 0.04, S17_CHECKS[n - 1] + 0.1, 1.4) if n else 1.0
        F.draw_progress(v, BAR_C[0], BAR_C[1], prog(t, *S17_BAR), t >= S17_RED, n, pop)
        if S17_RED <= t < S17_RED + 0.06:
            v.rect(BAR_C[0] - 13, BAR_C[1] - 2.5, 26, 5, P.WHITE, 0.6)
    head_top = oy + 7
    if t >= S17_BUG[0]:
        F.draw_bug(v, ox + 18.5, head_top + 0.5, pop_scale(t, *S17_BUG, 1.3))
    if t_real >= S17_SWEAT[0]:
        p = prog(t_real, *S17_SWEAT)
        Q.draw_sweat(v, ox + 28.5, head_top + 4 + 3 * p)
    return finish(v.finish())


# ================================================================ 组装
def render(t: float) -> np.ndarray:
    for (_, t1), fn in zip(SHOTS, (shot13, shot14, shot15, shot16, shot17)):
        if t < t1:
            return fn(t)
    return shot17(t)
