# -*- coding: utf-8 -*-
"""分镜 1 时间轴：按全局时间 t（秒）算出这一帧的 State。

8 个镜头，切点和关键动作都对齐逐字时间戳（transcripts/alignment_chars_corrected.json），
对应关系写在每个镜头函数的注释里，和《动态分镜》文档的动作时间轴一一对应。

镜头内用「局部时间」lt = t - 镜头起点。
"""
from __future__ import annotations

import math
import random

import assets as A
import draw as D
import scene as SC
import sprites as S

FPS = 30
DURATION = 22.0
CUTS = [0.0, 3.12, 4.40, 7.68, 9.76, 12.96, 16.40, 19.12, 22.0]


# ---------------------------------------------------------------- 缓动
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


def prog(t: float, t0: float, t1: float) -> float:
    return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def ease_in(p: float) -> float:
    return p ** 3


def ease_io(p: float) -> float:
    return p * p * (3 - 2 * p)


def lerp(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


def tween(t, t0, t1, a, b, ease=ease_io) -> float:
    return lerp(a, b, ease(prog(t, t0, t1)))


def settle(t: float, t0: float, amp: float = 1.5, dur: float = 0.25) -> float:
    """积木落下时塔身下沉再回弹（逻辑像素，向下为正）。"""
    if t < t0 or t > t0 + dur:
        return 0.0
    p = (t - t0) / dur
    return amp * math.sin(p * math.pi) * (1 - p)


# ---------------------------------------------------------------- 镜头（中心 x、中心 y、缩放）
FULL = (80.0, 45.0)


def cam_zoom_on(z: float, focus_x: float, focus_y: float) -> tuple[float, float, float]:
    """缩放到 z，同时把画面中心往 focus 方向偏，偏移量随 z 增大（推近时向主体靠拢）。"""
    k = clamp((z - 1.0) / 0.15)
    return lerp(FULL[0], focus_x, k), lerp(FULL[1], focus_y, k), z


# ---------------------------------------------------------------- 塔和积木
def tower(n: int, sway: float = 0.0, sink: float = 0.0, tilt: float = 0.0,
          crack: int = 0) -> list[D.BlockDraw]:
    """塔上 n 块积木。sway = 顶部水平摆幅（逻辑像素），tilt = 整体左倾角度（度）。

    摇晃、倾斜时整座塔绕底边中心一起转，积木不单独错位。
    """
    out = []
    pivot_x, pivot_y = SC.TOWER_X + A.BLOCK_W / 2, SC.GROUND
    h_total = 6.0 * max(n, 1)
    ang = -tilt + math.degrees(math.atan2(sway, h_total))
    r = math.radians(ang)
    for k in range(1, n + 1):
        x, y = SC.tower_slot(k)
        cy = y + 3 + sink * (k / n)
        cx = x + A.BLOCK_W / 2
        dx, dy = cx - pivot_x, cy - pivot_y
        nx = pivot_x + dx * math.cos(r) - dy * math.sin(r)
        ny = pivot_y + dx * math.sin(r) + dy * math.cos(r)
        out.append(D.BlockDraw(k - 1, nx - A.BLOCK_W / 2, ny - 3, ang, crack if k == 4 else 0))
    return out


def crate_out(block_no: int) -> tuple[float, float]:
    """积木从箱口拔出时的位置（横放，左上角）：箱口正上方，靠近人物手。"""
    return SC.CRATE_X + 3, SC.CRATE_TOP - 7


def flight(t, t0, t1, p0, p1, arc: float = 10.0, spin: float = 0.0):
    """积木从 p0 抛到 p1：抛物线（顶点比两端高 arc），落地前有一点减速。"""
    p = prog(t, t0, t1)
    x = lerp(p0[0], p1[0], p)
    y = lerp(p0[1], p1[1], p) - arc * 4 * p * (1 - p)
    return x, y, spin * p


def hero_local_to_world(pose: S.Pose, lx: float, ly: float, foot_x: float = SC.HERO_PX):
    ox, oy = D.hero_origin(pose, foot_x)
    return ox + lx, oy + ly


def lift_path(p: float, start: tuple[float, float]) -> tuple[S.Pose, float, float]:
    """把积木从胸前/箱口举过头顶：先竖直举到喙前上方（不穿过脸），再挪到头顶正上方。

    前半段手在身前上方（THROW_L 的手位），后半段双手在头顶两侧（LIFT_L）。
    """
    front = hero_local_to_world(S.THROW_L, *S.THROW_BLOCK)
    top = hero_local_to_world(S.LIFT_L, *S.LIFT_BLOCK)
    if p < 0.55:
        q = ease_io(p / 0.55)
        return S.THROW_L, lerp(start[0], front[0], q), lerp(start[1], front[1], q)
    q = ease_io((p - 0.55) / 0.45)
    return S.LIFT_L, lerp(front[0], top[0], q), lerp(front[1], top[1], q)


# 一次「取积木 → 举起 → 抛到塔顶」的动作，返回 (pose, held, landed)
def stack_one(lt: float, t0: float, dur: float, block_no: int, slot: int):
    """从箱里取 block_no，抛到塔第 slot 层。返回 (pose, held, landed)。

    节奏（dur 秒）：伸手进箱 0~22%、拔出举过头顶 22~50%、抛出飞行 50~92%、落定。
    手和积木始终在一起：拔出时积木从箱里竖着出来，转成横的举到头顶。
    """
    p_grab, p_lift, p_land = t0 + dur * 0.22, t0 + dur * 0.5, t0 + dur * 0.92
    idx = block_no - 1
    lift_xy = hero_local_to_world(S.LIFT_L, *S.LIFT_BLOCK)
    throw_xy = hero_local_to_world(S.THROW_L, *S.THROW_BLOCK)
    tx, ty = SC.tower_slot(slot)
    if lt < t0:
        return None, None, False
    if lt < p_grab:
        return S.REACHBOX_L, None, False
    if lt < p_lift:
        cx, cy, _ = SC.crate_slot(block_no)
        pose, x, y = lift_path(prog(lt, p_grab, p_lift), (cx, cy))
        return pose, D.BlockDraw(idx, x, y), False
    if lt < p_land:
        x, y, _ = flight(lt, p_lift, p_land, lift_xy, (tx, ty), arc=8.0)
        pose = S.THROW_L if lt < p_lift + 0.12 else S.STAND_L
        return pose, D.BlockDraw(idx, x, y), False
    return S.STAND_L, None, True


# ---------------------------------------------------------------- 镜头 1 · 0–3.12
def shot1(t: float) -> D.State:
    """为什么你越逼自己自律，越容易崩溃？（0.32–2.72）
    「逼自己」1.04 → 监工甩鞭；「崩溃」2.24 → 塔摇晃最大。"""
    lt = t
    st = D.State(cam=cam_zoom_on(tween(lt, 0, 3.12, 1.0, 1.06, lambda p: p), 76, 46))
    st.fade = 1 - prog(lt, 0, 0.32)
    # 开场人物已托着 block_06（样例：hero_stack）。0.40 举过头顶 → 0.80 抛出 → 1.13 落到塔顶
    hold_xy = D.hand_world(D.State(cam=st.cam, hero=S.HOLD_L))
    lift_xy = hero_local_to_world(S.LIFT_L, *S.LIFT_BLOCK)
    throw_xy = hero_local_to_world(S.THROW_L, *S.THROW_BLOCK)
    tx, ty = SC.tower_slot(6)
    pose, held, landed = S.HOLD_L, None, lt >= 1.13
    if lt < 0.40:
        held = D.BlockDraw(5, hold_xy[0] - 6, hold_xy[1] - 6.5)
    elif lt < 0.80:
        pose, x, y = lift_path(prog(lt, 0.40, 0.80), (hold_xy[0] - 6, hold_xy[1] - 6.5))
        held = D.BlockDraw(5, x, y)
    elif lt < 1.13:
        pose = S.THROW_L if lt < 0.95 else S.STAND_L
        x, y, _ = flight(lt, 0.80, 1.13, lift_xy, (tx, ty), arc=8.0)
        held = D.BlockDraw(5, x, y)
    else:
        pose = S.STAND_L
    n = 6 if landed else 5
    sway = 0.0
    if lt >= 1.6:
        sway = math.sin((lt - 1.6) * 2 * math.pi * 1.3) * tween(lt, 1.6, 3.12, 0.3, 1.8, ease_in)
    st.blocks = tower(n, sway, settle(lt, 1.13))
    st.crate = [7, 8, 9, 10, 11, 12]
    st.held = held
    st.hero = pose or S.HOLD_L
    if lt >= 1.6:
        st.hero = S.TREMBLE_L if int(lt * 12) % 2 else S.STAND_L
    # 监工：「逼自己」1.04 举鞭 → 1.20–1.40 甩落抽地 → 1.60 起收回手里
    st.whip = "up"
    if 1.04 <= lt < 1.20:
        st.whip = "raise"
    elif 1.20 <= lt < 1.40:
        st.whip, st.whip_t = "swing", prog(lt, 1.20, 1.40)
        st.whip_trail = prog(lt, 1.20, 1.32)
    elif 1.40 <= lt < 1.70:
        st.whip = "ground"
        st.whip_trail = 1 - prog(lt, 1.40, 1.55)
    return st


# ---------------------------------------------------------------- 镜头 2 · 3.12–4.40
def shot2(t: float) -> D.State:
    """你一定有过这种体验，（3.12–4.32）人物停手，转向镜头。"""
    lt = t - 3.12
    st = D.State(cam=cam_zoom_on(tween(lt, 0, 1.28, 1.06, 1.12, lambda p: p), 82, 47))
    sway = math.sin(lt * 2 * math.pi * 1.3) * 1.8 * (1 - ease_out(prog(lt, 0, 0.3)))
    st.blocks = tower(6, sway)
    st.crate = [7, 8, 9, 10, 11, 12]
    st.hero = S.STAND_L
    if lt < 0.15:
        st.hero = S.TREMBLE_L if int(lt * 12) % 2 else S.STAND_L
    if lt >= 0.3:
        st.hero = S.DIAG_L if lt < 0.55 else S.FRONT_M
    st.boss_alpha = tween(lt, 0.1, 0.8, 1.0, 0.3, lambda p: p)
    return st


# ---------------------------------------------------------------- 镜头 3 · 4.40–7.68
def shot3(t: float) -> D.State:
    """明明下定决心要好好生活，按原则办事。（4.40–7.36）
    积木一块块整齐叠到 10 块：07 闹钟、08 哑铃、09 书本、10 闹钟。"""
    lt = t - 4.40
    z = tween(lt, 0, 0.6, 1.12, 1.0)
    cy = tween(lt, 0.6, 3.28, 45.0, 37.0, lambda p: p)
    cx = tween(lt, 0, 0.6, 82, 80)
    st = D.State(cam=(cx, cy if lt > 0.6 else lerp(47, 45, ease_io(prog(lt, 0, 0.6))), z), boss_alpha=0.3)
    st.hero = S.FRONT_M if lt < 0.1 else S.DIAG_L if lt < 0.2 else S.STAND_L
    n, held, pose = 6, None, None
    remaining = [7, 8, 9, 10, 11, 12]
    sink = 0.0
    for i, (blk, t0) in enumerate([(7, 0.2), (8, 0.9), (9, 1.6), (10, 2.3)]):
        p, h, landed = stack_one(lt, t0, 0.7, blk, 7 + i)
        if lt >= t0 + 0.7 * 0.22:
            remaining = [r for r in remaining if r != blk]
        if landed:
            n = 7 + i
            sink = max(sink, settle(lt, t0 + 0.644))
        elif p is not None:
            pose, held = p, h
    st.blocks = tower(n, 0, sink)
    st.crate = remaining
    st.held = held
    if pose is not None and lt < 3.0:
        st.hero = pose
    return st


# ---------------------------------------------------------------- 镜头 4 · 7.68–9.76
def shot4(t: float) -> D.State:
    """可只要有一次没忍住，破了功，（7.68–9.76）
    「没忍住」8.56–9.12 → 拾起饼干咬一口（咬在 8.88）；「破了功」9.20 → 裂纹出现。"""
    lt = t - 7.68
    st = D.State(cam=cam_zoom_on(tween(lt, 0, 2.08, 1.0, 1.15, lambda p: p), 90, 52), boss_alpha=0.3)
    st.cam = (st.cam[0], st.cam[1] - 0 * 8, st.cam[2])
    crack = 0
    if lt >= 1.52:
        crack = 1 if lt < 1.80 else 2
    tilt = tween(lt, 1.70, 2.08, 0.0, 2.5, ease_out)
    jitter = math.sin(lt * 40) * 0.3 if lt > 1.7 else 0
    st.blocks = tower(10, jitter, 0, tilt, crack)
    st.crate = [11, 12]
    # 人物：转向右（背身过渡）→ 蹲下拾饼干 → 站起送嘴边 → 心虚
    seq = [(0.00, S.STAND_L), (0.08, S.BACK_DIAG_L), (0.16, S.BACK), (0.24, S.BACK_DIAG_R),
           (0.32, S.STAND_R)]
    if lt < 0.45:
        st.hero = [p for t0, p in seq if lt >= t0][-1]
    elif lt < 0.75:
        st.hero = S.COOKIE_REACH_R
    elif lt < 0.95:
        st.hero = S.HOLD_R
        st.cookie = "hand"
    elif lt < 1.45:
        st.hero = S.MOUTH_R
        st.cookie = "bitten_hand" if lt >= 1.20 else "hand"
    else:
        st.hero = S.GUILTY_R
        st.cookie = "bitten_hand"
    if lt >= 0.60 and lt < 0.75:
        st.cookie = "hand"
    if 1.20 <= lt < 1.6:
        p = prog(lt, 1.20, 1.6)
        hx, hy = D.hand_world(st)
        st.crumbs = [(hx + 1 + p * 3 * (i - 1), hy - 2 + p * p * (SC.GROUND - hy + 1), 1 - p) for i in range(3)]
    return st


# ---------------------------------------------------------------- 镜头 5 · 9.76–12.96
RUBBLE_ORDER = list(range(10, 0, -1))  # 从上往下依次落地


def shot5(t: float) -> D.State:
    """或者事情没做成，整个人瞬间就崩溃了。（9.76–12.64）
    「没做成」10.40–10.96 → 补块滑落；「整个人瞬间就崩溃」11.20 起 → 塔从裂纹处断开倒塌。"""
    lt = t - 9.76
    st = D.State(cam=cam_zoom_on(tween(lt, 0, 0.64, 1.15, 1.0, ease_out), 90, 52), boss_alpha=0.3)
    # 人物：放下饼干（转身回到朝左）→ 取 block_11 → 抛向塔顶
    if lt < 0.40:
        st.hero = S.GUILTY_R if lt < 0.12 else S.SQUAT_R
        st.cookie = "bitten_hand" if lt < 0.25 else "bitten_ground"
    else:
        st.cookie = "bitten_ground"
    st.cookie_xy = (SC.COOKIE_POS[0] - 1, SC.COOKIE_POS[1])
    turn = [(0.40, S.BACK_DIAG_R), (0.48, S.BACK), (0.56, S.BACK_DIAG_L), (0.64, S.STAND_L)]
    for t0, p in turn:
        if lt >= t0:
            st.hero = p
    blocks: list[D.BlockDraw] = []
    remaining = [11, 12] if lt < 0.85 else [12]
    # 补块：0.70 取 → 0.85 举起 → 0.95–1.20 抛向塔顶 → 1.20–1.60 落点错开滑落 → 摔到地面
    lift_xy = hero_local_to_world(S.LIFT_L, *S.LIFT_BLOCK)
    throw_xy = hero_local_to_world(S.THROW_L, *S.THROW_BLOCK)
    tilt = 2.5
    top_x, top_y = SC.tower_slot(11)
    top_x -= math.tan(math.radians(tilt)) * 60      # 塔左倾，顶部向左偏
    held = None
    if 0.70 <= lt < 0.85:
        st.hero = S.REACHBOX_L
    elif 0.85 <= lt < 0.95:
        sx, sy, _ = SC.crate_slot(11)
        st.hero, x, y = lift_path(prog(lt, 0.85, 0.95), (sx, sy))
        held = D.BlockDraw(10, x, y)
    elif 0.95 <= lt < 1.20:
        st.hero = S.THROW_L if lt < 1.10 else S.STAND_L
        x, y, _ = flight(lt, 0.95, 1.20, lift_xy, (top_x + 5, top_y), arc=8.0)
        held = D.BlockDraw(10, x, y)
    elif 1.20 <= lt < 1.60:
        p = prog(lt, 1.20, 1.60)
        # 落在塔顶右半边，重心在外 → 向右翻滑下去，掉在人物和塔之间的空地
        x = top_x + 5 + 6 * p
        y = top_y + ease_in(p) * (SC.GROUND - 6 - top_y)
        held = D.BlockDraw(10, x, y, 90 * ease_in(p))
        st.hero = S.STAND_L
    tower_n = 10
    if lt < 1.60:
        blocks += tower(tower_n, math.sin(lt * 30) * 0.4 if lt > 1.2 else 0, 0, tilt, 2)
    else:
        blocks += collapse(lt - 1.60, tilt)
    if lt >= 1.60:
        rx, ry, ra = SC.RUBBLE[11]
        p = prog(lt, 1.60, 1.80)
        blocks.append(D.BlockDraw(10, lerp(top_x + 11, rx, ease_out(p)), ry, lerp(90, 180, p) if p < 1 else 0))
    st.blocks = blocks
    st.crate = remaining
    st.held = held
    # 人物僵住 → 瘫软
    if lt >= 1.60:
        st.hero = S.STUNNED_L if lt < 2.2 else S.SLUMP_L
        st.hero_y = tween(lt, 2.2, 3.2, 0, 0.0)
    # 镜头震动：1.60–1.90
    if 1.60 <= lt < 1.90:
        a = (1 - prog(lt, 1.60, 1.90)) * 1.6
        st.shake = (math.sin(lt * 90) * a, math.cos(lt * 70) * a * 0.5)
    st.dust = dust_cloud(lt - 1.80)
    return st


def collapse(ct: float, tilt: float) -> list[D.BlockDraw]:
    """塔从 block_04 裂纹处断开：上半部分整体向左倒，下部积木依次散开，0.4 秒内全部落地。

    之后每块积木弹跳 1~2 次停在 RUBBLE 落点。积木全部落在人物左侧，不穿过人物。
    """
    out = []
    base = tower(10, 0, 0, tilt, 2)
    for i, b in enumerate(base):
        k = i + 1
        rx, ry, ra = SC.RUBBLE[k]
        delay = 0.0 if k >= 4 else (4 - k) * 0.06
        dur = 0.40 - delay * 0.5
        p = clamp((ct - delay) / dur)
        if k >= 4:   # 上半段：先绕断点一起向左倾倒，再散开
            fall = ease_in(p)
            ang = b.angle - 75 * fall
        else:
            fall = ease_in(p)
            ang = b.angle - 30 * fall
        x = lerp(b.x, rx, fall)
        y = lerp(b.y, ry, fall)
        end_ang = ra
        # 落地后弹跳
        bt = ct - delay - dur
        if bt > 0:
            hop = 2.2 * abs(math.sin(bt * 9)) * math.exp(-bt * 6) if bt < 0.8 else 0
            y = ry - hop
            ang = lerp(ang, end_ang, clamp(bt / 0.25))
            x = rx
        out.append(D.BlockDraw(i, x, y, ang, b.crack))
    return out


def dust_cloud(dt: float) -> list[tuple[float, float, float, float]]:
    if dt < 0 or dt > 1.0:
        return []
    rng = random.Random(7)
    out = []
    p = ease_out(dt / 1.0)
    for _ in range(26):
        x0 = rng.uniform(-6, 64)
        dirx = rng.choice((-1, 1)) * rng.uniform(4, 14)
        size = rng.uniform(1.0, 2.6)
        out.append((x0 + dirx * p, SC.GROUND - 1 - rng.uniform(0, 7) * p, size, 0.8 * (1 - dt)))
    return out


# ---------------------------------------------------------------- 镜头 6 · 12.96–16.40
def scattered() -> list[D.BlockDraw]:
    return [D.BlockDraw(k - 1, x, y, ang) for k, (x, y, ang) in SC.RUBBLE.items()]


def shot6(t: float) -> D.State:
    """接着就是漫长的自我厌恶，我怎么这么没用？（12.96–16.24）
    「自我厌恶」14.16 → 监工升到最大；「我怎么这么没用」15.04 → 鞭子甩到人物身旁地面。"""
    lt = t - 12.96
    st = D.State(cam=(tween(lt, 0, 3.44, 80, 84, lambda p: p), tween(lt, 0, 3.44, 45, 43, lambda p: p),
                      tween(lt, 0, 3.44, 1.0, 0.92, lambda p: p)))
    st.blocks = scattered()
    st.crate = [12]
    st.whip_stop = SC.HERO_PX + 9          # 鞭梢抽在人物右侧地面，不碰到人物
    st.cookie, st.cookie_xy = "bitten_ground", (SC.COOKIE_POS[0] - 1, SC.COOKIE_POS[1])
    st.darken = tween(lt, 0, 2.04, 0, 0.40, lambda p: p)
    st.hero = S.SLUMP_L if lt < 0.2 else S.KNEE_L if lt < 0.4 else S.SIT_DOWN_L
    st.hero_scale = tween(lt, 0.64, 2.0, 1.0, 0.85)
    if lt > 0.64:
        st.hero_y = 0.25 * math.sin(lt * 50) if int(lt * 8) % 3 else 0
    st.boss_alpha = tween(lt, 0.24, 1.64, 0.3, 1.0)
    st.boss_scale = tween(lt, 0.24, 1.64, SC.BOSS_BASE, SC.BOSS_BASE * 1.8)
    st.boss_x = tween(lt, 0.24, 1.64, SC.BOSS_PX, SC.BOSS_PX + 6)
    st.whip = "up"
    if 2.04 <= lt < 2.44:
        st.whip = "raise"
        st.boss_bob = -tween(lt, 2.04, 2.44, 0, 1.5, ease_out)
    elif 2.44 <= lt < 2.84:
        st.whip, st.whip_t = "swing", prog(lt, 2.44, 2.84)
        st.whip_trail = prog(lt, 2.44, 2.70)
        st.boss_bob = -1.5 * (1 - prog(lt, 2.44, 2.84))
    elif lt >= 2.84:
        st.whip = "ground"
        st.whip_trail = max(0, 1 - prog(lt, 2.84, 3.04))
        st.boss_bob = 0.5 * math.sin((lt - 2.84) * 5)
        sp = prog(lt, 2.84, 3.30)
        rng = random.Random(3)
        st.sparks = [(SC.HERO_PX + 12 + rng.uniform(-5, 5) * sp, SC.GROUND - 1 - rng.uniform(1, 5) * (sp - sp * sp) * 4,
                      1 - sp) for _ in range(10)]
        if lt < 3.10:   # 受惊一抖
            st.hero_y = -1.0 * math.sin(prog(lt, 2.84, 3.10) * math.pi)
    return st


# ---------------------------------------------------------------- 镜头 7 · 16.40–19.12
def shot7(t: float) -> D.State:
    """算了，反正已经毁了，干脆摆烂吧。（16.40–18.80）
    「算了」16.40–16.80 → 抬头摆手；「摆烂」18.24 → 躺平完成；监工随后泄气缩回。"""
    lt = t - 16.40
    st = D.State(cam=(tween(lt, 0, 2.72, 84, 86, lambda p: p), tween(lt, 0, 2.72, 43, 42, lambda p: p),
                      tween(lt, 0, 2.72, 0.92, 0.85, lambda p: p)), darken=0.40)
    st.blocks = scattered()
    st.crate = [12]
    st.whip_stop = SC.HERO_PX + 9
    st.cookie, st.cookie_xy = "bitten_ground", (SC.COOKIE_POS[0] - 1, SC.COOKIE_POS[1])
    st.hero_scale = 0.85
    if lt < 0.6:
        st.hero = S.WAVE_A_L if int(lt / 0.15) % 2 == 0 else S.WAVE_B_L
    elif lt < 1.84:
        st.hero = S.SIT_L if lt < 1.1 else S.LEAN_L
    else:
        st.hero = S.LIE
    # 监工：鞭子垂落（0.5–1.0），1.84 躺平之后才缩回淡去（先放弃，监工才泄气）
    st.boss_scale = tween(lt, 1.84, 2.60, SC.BOSS_BASE * 1.8, SC.BOSS_BASE)
    st.boss_x = tween(lt, 1.84, 2.60, SC.BOSS_PX + 6, SC.BOSS_PX)
    st.boss_alpha = tween(lt, 1.84, 2.60, 1.0, 0.3)
    st.whip = "ground" if lt < 0.5 else "limp"
    st.bubble = prog(lt, 2.0, 2.72)
    return st


# ---------------------------------------------------------------- 镜头 8 · 19.12–22.00
def shot8(t: float) -> D.State:
    """我们总以为对自己狠一点才能变好。（19.12–21.60，之后 0.40 秒留白）
    「狠一点」20.24 → 监工重新举鞭在身后；「变好」21.20 → 新塔第一块落地。"""
    lt = t - 19.12
    st = D.State(cam=(tween(lt, 0, 2.9, 86, 80), tween(lt, 0, 2.9, 42, 45), tween(lt, 0, 2.9, 0.85, 1.0)))
    st.darken = tween(lt, 0, 2.9, 0.40, 0.15, lambda p: p)
    st.cookie, st.cookie_xy = "bitten_ground", (SC.COOKIE_POS[0] - 1, SC.COOKIE_POS[1])
    st.bubble = 1 - prog(lt, 0, 0.3)
    st.boss_alpha = tween(lt, 0, 0.7, 0.3, 1.0, ease_out)
    st.whip = "up"
    # 人物：躺 → 坐起 → 站起（0.4–1.4），恢复正常大小
    st.hero_scale = tween(lt, 0.4, 1.4, 0.85, 1.0)
    if lt < 0.4:
        st.hero = S.LIE
    elif lt < 0.65:
        st.hero = S.LEAN_L
    elif lt < 0.95:
        st.hero = S.SIT_L
    elif lt < 1.2:
        st.hero = S.KNEE_L
    else:
        st.hero = S.STAND_L
    blocks = scattered()
    st.crate = [12]
    # 1.4–2.4：从箱里拿出最后一块 block_12（闹钟），转身走到右侧空地放下，作为新塔第一块
    pick, new_x = 12, 104.0
    foot = SC.HERO_PX
    if lt >= 1.4:
        walk_start, walk_end = 1.70, 2.22
        if lt < 1.55:
            st.hero = S.REACHBOX_L
        else:
            st.crate = []
            if lt < walk_start:          # 拿起后转身朝右（经过背面）
                turn = [(1.55, S.BACK_DIAG_L), (1.60, S.BACK), (1.65, S.BACK_DIAG_R)]
                st.hero = [p for t0, p in turn if lt >= t0][-1]
                cx, cy, _ = SC.crate_slot(pick)
                st.held = D.BlockDraw(pick - 1, cx, cy - 3 * prog(lt, 1.55, 1.70))
            else:
                foot = tween(lt, walk_start, walk_end, SC.HERO_PX, new_x - 7, lambda p: p)
                st.hero_x = foot
                if lt < walk_end:
                    st.hero = S.CARRY_R[int((lt - walk_start) / 0.13) % 4]
                elif lt < 2.40:
                    st.hero = S.SQUAT_R
                else:
                    st.hero = S.STAND_R
                if lt < 2.40:
                    hx, hy = D.hand_world(st)
                    st.held = D.BlockDraw(pick - 1, hx - 1, min(hy - 6, SC.GROUND - 6))
                else:
                    blocks.append(D.BlockDraw(pick - 1, new_x, SC.GROUND - 6))
    # 监工始终在人物右后方，随人物移动，鞭子举着（新塔第一块放下时监工就在它身后）
    st.boss_x = SC.BOSS_PX + max(0.0, foot - SC.HERO_PX) * 1.15
    st.blocks = blocks
    return st


SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]


def state_at(t: float) -> D.State:
    for i in range(len(SHOTS)):
        if t < CUTS[i + 1] or i == len(SHOTS) - 1:
            return SHOTS[i](t)
    raise ValueError(t)
