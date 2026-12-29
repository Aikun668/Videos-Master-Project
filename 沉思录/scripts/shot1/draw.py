# -*- coding: utf-8 -*-
"""分镜 1 绘制层：把「这一帧的状态」画到 View 上。

状态（State）由 timeline.py 按时间算出，这里只负责画：
背景 → 压暗层 → 饼干 → 积木（塔、堆、手里、散落）→ 监工 → 人物 → 尘土 → 气泡。
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

import assets as A
import scene as SC
import sprites as S

HERO_PAL = SC.pal_key(S.PALETTE)
BOSS_PAL = SC.pal_key(A.BOSS_PAL)
BLOCK_PAL = SC.pal_key(A.BLOCK_PAL)
CRATE_PAL = SC.pal_key(A.CRATE_PAL)
COOKIE_PAL = SC.pal_key(A.COOKIE_PAL)
BUBBLE_PAL = SC.pal_key(A.BUBBLE_PAL)


@dataclass
class BlockDraw:
    index: int                 # 0 起（block_01 → 0）
    x: float                   # 左上角（未旋转时）
    y: float
    angle: float = 0.0         # 绕中心旋转角度（度，顺时针为正）
    crack: int = 0
    alpha: float = 1.0


@dataclass
class State:
    cam: tuple[float, float, float]            # 镜头中心 x、y 与缩放
    darken: float = 0.0                        # 压暗层不透明度（盖在墙和地面上）
    fade: float = 0.0                          # 全画面黑场（片头淡入）
    hero: S.Pose = S.STAND_L
    hero_x: float = SC.HERO_PX                 # 人物脚中心
    hero_y: float = 0.0                        # 额外竖直位移（逻辑像素，抖动、受惊）
    hero_scale: float = 1.0                    # 缩放（以脚底中心为锚点）
    boss_alpha: float = 1.0
    boss_scale: float = SC.BOSS_BASE
    boss_x: float = SC.BOSS_PX
    boss_bob: float = 0.0
    whip: str = "up"                           # up / swing / down / ground / limp
    whip_t: float = 0.0                        # 甩鞭进度 0..1
    blocks: list[BlockDraw] = field(default_factory=list)   # 塔和散落积木（先画）
    held: BlockDraw | None = None              # 手里或空中的积木（后画，压在人物前）
    cookie: str = "ground"                     # ground / hand / bitten_hand / bitten_ground / none
    cookie_xy: tuple[float, float] = SC.COOKIE_POS
    crumbs: list[tuple[float, float, float]] = field(default_factory=list)
    dust: list[tuple[float, float, float, float]] = field(default_factory=list)  # x, y, 尺寸, alpha
    sparks: list[tuple[float, float, float]] = field(default_factory=list)       # 鞭落地溅起的像素
    bubble: float = 0.0                        # 省略号气泡 0..1（显示进度）
    shake: tuple[float, float] = (0.0, 0.0)    # 镜头震动（逻辑像素）
    whip_trail: float = 0.0                    # 甩鞭弧线可见度
    whip_stop: float = SC.HERO_PX + 9          # 鞭梢落地时最左只到这里（不碰到人物）
    crate: list[int] = field(default_factory=list)  # 箱里还剩的积木编号


# ---------------------------------------------------------------- 人物、监工
def hero_origin(pose: S.Pose, foot_x: float, scale: float = 1.0) -> tuple[float, float]:
    """人物网格左上角的世界坐标。脚中心（局部第 19.5 列、第 27 行）落在 (foot_x, GROUND)。"""
    return foot_x - (19.5 - pose.dx) * scale, SC.GROUND - (27 - pose.dy) * scale


def draw_figure(v: SC.View, pose: S.Pose, pal: tuple, foot_x: float, scale: float,
                alpha: float = 1.0, dy: float = 0.0) -> None:
    ox, oy = hero_origin(pose, foot_x, scale)
    t = SC.tile(pose.rows, pal, SC.U * scale)
    v.blit(t, ox, oy + dy, alpha)


BOSS_HOLD = S.arm_l(S.STAND_L, (11, 21), "boss_hold")      # 平时：手在身前，鞭子垂在地上
BOSS_RAISED = S.grab_hand_l((19, 0), "boss_raised")       # 举鞭：手举过头顶（手臂被大头挡住）
BOSS_STRIKE = S.arm_l(S.STAND_L, (8, 20), "boss_strike")  # 甩落：手臂向前下方
BOSS_LIMP = S.arm_l(S.STAND_L, (15, 23), "boss_limp")     # 泄气：鞭子垂在身侧


def boss_pose(state: State) -> S.Pose:
    if state.whip == "up":
        return BOSS_HOLD
    if state.whip == "raise" or (state.whip == "swing" and state.whip_t < 0.35):
        return BOSS_RAISED
    if state.whip in ("swing", "ground"):
        return BOSS_STRIKE
    return BOSS_LIMP


def _chain(start, angles, seg, stop: float = -1e9) -> list[tuple[float, float]]:
    pts, (x, y) = [start], start
    for a in angles:
        r = np.radians(a)
        x, y = max(x + seg * np.cos(r), stop), min(y + seg * np.sin(r), SC.GROUND - 0.6)
        pts.append((x, y))
    return pts


def _whip_points(state: State, hand: tuple[float, float], scale: float) -> list[tuple[float, float]]:
    """鞭子：手里伸出的 9 节折线。角度 0° = 画面右，90° = 向下，-90° = 向上。

    鞭长按监工基础体型算（放大时鞭子同比变长），但落地时不越过 whip_stop。
    """
    n, seg = 9, 1.9 * scale
    stop = state.whip_stop
    back = [-80 + 12 * i for i in range(n)]       # 举过头顶时鞭身向上扬、梢垂向身后
    if state.whip == "up":                        # 手在身前，鞭子从手垂下、梢拖在地上
        return _chain(hand, [100, 95, 90, 100, 150, 175, 180, 180, 180], seg * 0.7, stop)
    if state.whip == "raise":
        return _chain(hand, back, seg)
    if state.whip == "swing":                     # 从头顶甩到身前地面，鞭梢比手慢半拍
        t = min(1.0, state.whip_t)
        front = [150, 155, 165, 175, 180, 180, 180, 180, 180]
        lag = [np.clip(t * 1.6 - i * 0.07, 0, 1) for i in range(n)]
        return _chain(hand, [b + (f - b) * l for b, f, l in zip(back, front, lag)], seg, stop)
    if state.whip == "ground":                    # 抽在地上：鞭梢平摊在人物身旁
        return _chain(hand, [125, 140, 160, 175, 180, 180, 180, 182, 178], seg, stop)
    return _chain(hand, [95, 92, 90, 88, 90, 92, 95, 100, 120], seg * 0.8, stop)   # 垂着


def draw_whip(v: SC.View, state: State, pose: S.Pose, scale: float, alpha: float) -> None:
    ox, oy = hero_origin(pose, state.boss_x, scale)
    oy += state.boss_bob
    px, py = pose.palm
    hand = (ox + (px + 1.0) * scale, oy + (py + 1.0) * scale)
    pts = _whip_points(state, hand, scale)
    w = max(0.9, 0.5 * scale)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(2, int(np.hypot(x1 - x0, y1 - y0) / 0.4))
        for k in range(steps):
            x = x0 + (x1 - x0) * k / steps
            y = y0 + (y1 - y0) * k / steps
            v.rect(np.floor(x * 2) / 2 - w / 2, np.floor(y * 2) / 2 - w / 2, w, w, A.WHIP_LASH, alpha)
    v.rect(hand[0] - 0.5 * scale, hand[1] - 1.2 * scale, 1.0 * scale, 2.0 * scale, A.WHIP_HANDLE, alpha)
    if state.whip_trail > 0:                    # 甩鞭弧线：一道淡白色的短弧（从身后扫到身前）
        r = 1.9 * scale * 9 * 0.75
        for k in range(18):
            a = np.radians(-95 - k * 8)     # 从头顶经身前扫到前下方（朝左的监工，前方 = 画面左）
            x, y = hand[0] + r * np.cos(a), hand[1] + r * np.sin(a)
            if y < SC.GROUND - 1:            # 弧线不画到地面以下
                v.rect(x - 0.5, y - 0.5, 1.0, 1.0, A.WHIP_TRAIL, state.whip_trail * (0.15 + 0.85 * k / 17))


def draw_boss(v: SC.View, state: State) -> None:
    if state.boss_alpha <= 0.01:
        return
    pose = boss_pose(state)
    s = state.boss_scale
    a = state.boss_alpha
    # 脚下阴影
    v.rect(state.boss_x - 8 * s / 1.5, SC.GROUND - 0.4, 16 * s / 1.5, 1.2, A.SHADOW, 0.25 * a)
    draw_figure(v, pose, BOSS_PAL, state.boss_x, s, a, state.boss_bob)
    draw_whip(v, state, pose, s, a)


def draw_hero(v: SC.View, state: State) -> None:
    p, s = state.hero, state.hero_scale
    v.rect(state.hero_x - 7 * s, SC.GROUND - 0.3, 14 * s, 1.0, A.SHADOW, 0.22)
    draw_figure(v, p, HERO_PAL, state.hero_x, s, 1.0, state.hero_y)


def hand_world(state: State) -> tuple[float, float]:
    """人物当前手掌中心的世界坐标（物体绑在这里）。"""
    p, s = state.hero, state.hero_scale
    ox, oy = hero_origin(p, state.hero_x, s)
    px, py = p.palm
    return ox + (px + 1) * s, oy + (py + 1) * s + state.hero_y


# ---------------------------------------------------------------- 积木、道具
def draw_block(v: SC.View, b: BlockDraw) -> None:
    rows = A.block_rows(A.icon_of(b.index), b.crack)
    if abs(b.angle) < 0.05:
        v.blit(SC.tile(rows, BLOCK_PAL, SC.U), b.x, b.y, b.alpha)
        return
    deg10 = int(round(b.angle * 10)) % 3600
    t, cx, cy = SC.rotated_tile(rows, BLOCK_PAL, deg10)
    v.blit(t, b.x + A.BLOCK_W / 2 - cx / SC.U, b.y + A.BLOCK_H / 2 - cy / SC.U, b.alpha)


def draw_cookie(v: SC.View, state: State) -> None:
    if state.cookie == "none":
        return
    rows = A.COOKIE_BITTEN if "bitten" in state.cookie else A.COOKIE
    x, y = state.cookie_xy
    if state.cookie.endswith("hand"):
        hx, hy = hand_world(state)
        x, y = hx - 2.5, hy - 3.2
    v.blit(SC.tile(rows, COOKIE_PAL, SC.U), x, y)
    for cx, cy, a in state.crumbs:
        v.rect(cx, cy, 0.6, 0.6, A.CRUMB, a)


def draw_crate(v: SC.View, state: State) -> None:
    """积木箱：后沿 → 露出的最上面一块积木 → 前板（盖住积木下半）。"""
    x, y = SC.CRATE_X, SC.CRATE_TOP
    v.blit(SC.tile(A.CRATE_BACK, CRATE_PAL, SC.U), x, y)
    if state.crate:
        top = min(state.crate)
        bx, by, _ = SC.crate_slot(top)
        draw_block(v, BlockDraw(top - 1, bx, by + 1))
    v.blit(SC.tile(A.CRATE_FRONT, CRATE_PAL, SC.U), x, y + 1)


def draw_bubble(v: SC.View, state: State, anchor: tuple[float, float]) -> None:
    if state.bubble <= 0:
        return
    dots = min(3, int(state.bubble * 4))
    v.blit(SC.tile(A.bubble_rows(dots), BUBBLE_PAL, SC.U), anchor[0], anchor[1], min(1.0, state.bubble * 3))


# ---------------------------------------------------------------- 一帧
def render(state: State, bg: np.ndarray) -> np.ndarray:
    cx, cy, z = state.cam
    v = SC.View(bg, cx + state.shake[0], cy + state.shake[1], z, state.darken)
    draw_cookie_ground = state.cookie in ("ground", "bitten_ground")
    if draw_cookie_ground:
        draw_cookie(v, state)
    for b in state.blocks:
        draw_block(v, b)
    for x, y, a in state.sparks:
        v.rect(x, y, 0.8, 0.8, A.DUST, a)
    draw_crate(v, state)
    draw_boss(v, state)
    draw_hero(v, state)
    if state.held is not None:
        draw_block(v, state.held)
    if not draw_cookie_ground:
        draw_cookie(v, state)
    for x, y, size, a in state.dust:
        v.rect(x - size / 2, y - size / 2, size, size, A.DUST, a)
    if state.bubble > 0:
        draw_bubble(v, state, (state.hero_x - 4, SC.GROUND - 34))
    out = v.finish().astype(np.float32)
    out *= VIGNETTE
    if state.fade > 0:
        out *= 1.0 - state.fade
    return np.clip(out, 0, 255).astype(np.uint8)


VIGNETTE = SC.vignette()
