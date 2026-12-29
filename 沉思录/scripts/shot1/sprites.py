# -*- coding: utf-8 -*-
"""IP 人物像素姿态库（分镜 1）。

全部姿态从 B 版已确认帧（ip_sprites.json，36×32 逻辑像素）派生，只做四类改动：
镜像（换朝向）、重画近侧手臂（托、抛、送到嘴边、摆手）、头部整块下移（低头）、
整体旋转（后仰、躺平）。不改动头、脸、篮球、鞋的造型。

坐标约定：Pose.rows 是局部网格；画到世界里时左上角 = (anchor_x + dx, anchor_y)，
其中 anchor 是角色站位，dx 让所有站姿的鞋落在同一列，换姿态、转身时脚不滑动。
局部第 27 行是地面线（鞋底在第 26 行）。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSET_FILE = HERE.parents[2] / "素材库" / "IP" / "kun" / "分镜专用" / "沉思录" / "分镜01" / "ip_sprites.json"
SPRITES = json.loads(ASSET_FILE.read_text(encoding="utf-8"))

W, H = 36, 32
GROUND_ROW = 27
PALETTE = {
    "#": (0x18, 0x18, 0x1B), "h": (0xDE, 0xDD, 0xE1), "s": (0xA6, 0xA5, 0xAE),
    "y": (0xFF, 0xE0, 0x78), "w": (0xFF, 0xFF, 0xFF), "r": (0xF0, 0x44, 0x38),
    "o": (0xF4, 0xA3, 0x3E), "a": (0xDE, 0x81, 0x3B), "b": (0x39, 0x39, 0x3F),
    "d": (0x9C, 0xD4, 0xF5),  # 汗滴（心虚用，新增色）
}
HEAD_COLS = range(0, 26)  # 朝左姿态里头所在列；篮球在 26 列以后，低头时不跟着动


@dataclass(frozen=True)
class Pose:
    rows: tuple[str, ...]
    dx: int = 0
    palm: tuple[int, int] | None = None  # 手掌左上像素（局部），物体绑在掌心上方
    name: str = ""
    dy: int = 0  # 世界原点行偏移（躺平用：让最低像素落在地面线上）

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


# ---------------------------------------------------------------- 网格工具
def norm(rows, width: int = W, height: int = H) -> tuple[str, ...]:
    rows = list(rows) + [""] * (height - len(rows))
    return tuple(r.ljust(width, ".")[:width] for r in rows[:height])


def mirror_rows(rows) -> tuple[str, ...]:
    return tuple(r[::-1] for r in rows)


def edit(rows, cells: dict[tuple[int, int], str]) -> tuple[str, ...]:
    grid = [list(r) for r in rows]
    for (x, y), c in cells.items():
        if 0 <= y < len(grid) and 0 <= x < len(grid[0]):
            grid[y][x] = c
    return tuple("".join(r) for r in grid)


def move_block(rows, top: int, bottom: int, cols, dx: int = 0, dy: int = 1) -> tuple[str, ...]:
    """把 top..bottom 行、cols 列范围内的像素整体平移 (dx, dy)，平移后覆盖原像素。"""
    grid = [list(r) for r in rows]
    block = {(x, y): rows[y][x] for y in range(top, bottom + 1) for x in cols if rows[y][x] != "."}
    for (x, y) in block:
        grid[y][x] = "."
    for (x, y), c in block.items():
        if 0 <= y + dy < len(grid) and 0 <= x + dx < len(grid[0]):
            grid[y + dy][x + dx] = c
    return tuple("".join(r) for r in grid)


def lower_head(rows, top: int, bottom: int, cols=HEAD_COLS, dy: int = 1) -> tuple[str, ...]:
    """低头：头部整块下移 dy 行。"""
    return move_block(rows, top, bottom, cols, 0, dy)


def lowest_row(rows) -> int:
    return max(y for y, r in enumerate(rows) if r.strip("."))


def feet_left(rows) -> int:
    xs = [x for x, c in enumerate(rows[26]) if c != "."]
    return min(xs)


def standing(rows, name: str, palm=None) -> Pose:
    """站姿：鞋左缘对齐到第 14 列（B 版站姿脚位）。"""
    r = norm(rows)
    return Pose(r, 14 - feet_left(r), palm, name)


def mirror(p: Pose, name: str) -> Pose:
    rows = mirror_rows(p.rows)
    palm = (p.width - 2 - p.palm[0], p.palm[1]) if p.palm else None
    return Pose(rows, 14 - feet_left(rows), palm, name)


# ---------------------------------------------------------------- 手臂
def _line(p0, p1):
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]


def paint_arm(rows, shoulder, palm) -> tuple[str, ...]:
    """肩到手：2 像素粗的深灰袖子 + 2×2 黄色手掌 + 外圈描边（与 B 版递手手臂同构）。"""
    px, py = palm
    hand = {(px, py), (px + 1, py), (px, py + 1), (px + 1, py + 1)}
    sleeve = set()
    for x, y in _line(shoulder, (px + 1, py))[:-1]:
        sleeve.update({(x, y), (x, y + 1)})
    sleeve -= hand
    ring = {(x + i, y + j) for x, y in sleeve | hand for i in (-1, 0, 1) for j in (-1, 0, 1)}
    ring -= sleeve | hand
    cells = {}
    for q in ring:  # 描边只画在空白处，不压脸
        x, y = q
        if 0 <= y < len(rows) and 0 <= x < len(rows[0]) and rows[y][x] == ".":
            cells[q] = "#"
    cells.update({q: "b" for q in sleeve})
    cells.update({q: "y" for q in hand})
    return edit(rows, cells)


def arm_length(shoulder, palm) -> float:
    return math.dist(shoulder, (palm[0] + 0.5, palm[1] + 0.5))


# B 版朝左站姿：近侧手臂占第 19~22 列、第 20~23 行（手在第 23 行 20~21 列）。
# 抹成衣服色 = 手臂收回身侧，再按目标手位重画。
NEAR_ARM_L = {(x, y) for x in range(19, 23) for y in range(20, 24)}
SHOULDER_L = (19, 20)
ARM_REACH = 13.5  # B 版递手帧肩到手约 13 像素，新手位不超过它


def _armless_l(rows) -> tuple[str, ...]:
    cells = {q: "b" for q in NEAR_ARM_L}
    cells.update({(x, 23): "b" for x in range(19, 23)})
    return edit(rows, cells)


_ARM_CACHE: dict = {}


def arm_l(base: Pose, palm, name: str, sink: int = 0) -> Pose:
    """在朝左姿态上重画近侧手臂。sink = 基础姿态整体下沉的行数（屈膝为 1）。"""
    key = (base.name, tuple(palm), sink)
    if key in _ARM_CACHE:
        return _ARM_CACHE[key]
    shoulder = (SHOULDER_L[0], SHOULDER_L[1] + sink)
    if arm_length(shoulder, palm) > ARM_REACH:
        raise ValueError(f"{name}: 手位 {palm} 超出手臂长度")
    cells = {(x, y + sink): "b" for (x, y) in NEAR_ARM_L}
    cells.update({(x, 23 + sink): "b" for x in range(19, 23)})
    pose = Pose(paint_arm(edit(base.rows, cells), shoulder, palm), base.dx, tuple(palm), name)
    _ARM_CACHE[key] = pose
    return pose


def arm_r(base_l: Pose, palm_l, name: str, sink: int = 0) -> Pose:
    """朝右版本：先在朝左坐标里画，再镜像。palm_l 用朝左坐标。"""
    key = ("R", base_l.name, tuple(palm_l), sink)
    if key not in _ARM_CACHE:
        _ARM_CACHE[key] = mirror(arm_l(base_l, palm_l, "_", sink), name)
    return _ARM_CACHE[key]


# ---------------------------------------------------------------- B 版原帧
STAND_L = standing(SPRITES["rest"]["left"], "stand_l")
STAND_R = standing(SPRITES["sit"][0], "stand_r")
FRONT = standing(SPRITES["turn"][0], "front")
DIAG_R = standing(SPRITES["turn"][1], "diag_r")
# 转身经过背面（B 版「转到背面」第 3、4 帧）：朝左 ↔ 朝右时人物先背过身再转回来
BACK_DIAG_R = standing(SPRITES["turn"][3], "back_diag_r")
BACK = standing(SPRITES["turn"][4], "back")
BACK_DIAG_L = standing(mirror_rows(norm(SPRITES["turn"][3])), "back_diag_l")
# 朝左 → 正面的转身用 B 版向右转帧的镜像：篮球始终在画面右侧，转身时不跳边
FRONT_M = standing(mirror_rows(norm(SPRITES["turn"][0])), "front_m")
DIAG_L = standing(mirror_rows(norm(SPRITES["turn"][1])), "diag_l")
REACH_L = standing(SPRITES["offer"][2], "reach_l", palm=(9, 22))      # 俯身伸手
REACH_R = mirror(REACH_L, "reach_r")

# 坐地家族（重做）：B 版坐姿把腿向前伸平，这个角色腿只有 2 格高，伸平后显得腿很长。
# 改为「整个人往下坐」：屈膝 = 全身下沉 1 格、鞋压扁；坐实 = 全身下沉 2 格、
# 鞋从身体前缘探出 3 格（小短腿向前），臀部 = 身体底边贴地。
def _sink(rows, dy: int) -> list[list[str]]:
    return [list(r) for r in move_block(rows, 4, 24, range(0, W), 0, dy)]


def _knee() -> tuple[str, ...]:
    g = _sink(STAND_L.rows, 1)
    # 第 25 行是下沉后的身体底边，第 26 行只留鞋底一行 = 膝盖弯下去
    g[26] = list("..............#bbb#..#bbb#..........")
    return tuple("".join(r) for r in g)


def _sit() -> tuple[str, ...]:
    g = _sink(STAND_L.rows, 2)
    for y in range(23, 27):
        for x in range(0, 13):
            g[y][x] = "."
    leg = {(10, 23): "#", (11, 23): "#",
           (9, 24): "#", (10, 24): "b", (11, 24): "#", (12, 24): "#", (13, 24): "#",
           (9, 25): "#", (10, 25): "b", (11, 25): "b", (12, 25): "b", (13, 25): "b",
           **{(x, 26): "#" for x in range(9, 26)}}
    for (x, y), c in leg.items():
        g[y][x] = c
    return tuple("".join(r) for r in g)


KNEE_L = Pose(_knee(), 0, None, "knee_l")
SIT_L = Pose(_sit(), 0, None, "sit_l")
SIT_DOWN_L = Pose(lower_head(SIT_L.rows, 6, 20, cols=range(0, 26)), 0, None, "sit_down_l")

# ---------------------------------------------------------------- 新姿态 · 朝左（搭塔）
HOLD_L = arm_l(STAND_L, (9, 21), "hold_l")      # 托积木：手臂平伸到胸前
TOSS_L = arm_l(STAND_L, (8, 19), "toss_l")      # 下手抛：手臂甩到下巴高度（不遮喙）
_tremble = edit(_armless_l(STAND_L.rows), {
    (19, 19): "#", (20, 19): "#", (21, 19): "#", (22, 19): "#",
    (19, 20): "#", (22, 20): "#", (19, 21): "#", (22, 21): "#",
    (20, 22): "y", (21, 22): "y", (19, 22): "#", (22, 22): "#",
    (19, 23): "#", (20, 23): "#", (21, 23): "#", (22, 23): "#",
})
TREMBLE_L = Pose(_tremble, 0, None, "tremble_l")  # 手臂上提 1 格，与站姿交替 = 发抖

# 僵住：瞳孔缩成 1 格；泄气：头低 1 格
STUNNED_L = Pose(edit(STAND_L.rows, {(13, 14): "w"}), 0, None, "stunned_l")
SLUMP_L = Pose(lower_head(STAND_L.rows, 4, 18), 0, None, "slump_l")

# ---------------------------------------------------------------- 新姿态 · 朝右（饼干）
_HOLD_R = mirror(arm_l(STAND_L, (10, 22), "_"), "hold_r")       # 饼干拿在胸前
HOLD_R = _HOLD_R
MOUTH_R = mirror(arm_l(STAND_L, (8, 17), "_"), "mouth_r")       # 送到喙下
_guilty = lower_head(HOLD_R.rows, 4, 16, cols=range(0, W))
# 低头后眼白在第 13~16 行、瞳孔在第 22 列：瞳孔移到眼底 = 视线往下躲；后脑外侧一滴汗
GUILTY_R = Pose(edit(_guilty, {(22, 14): "w", (22, 16): "#", (22, 15): "#",
                               (4, 8): "d", (3, 9): "d", (4, 9): "d", (3, 10): "d", (4, 10): "d"}),
                HOLD_R.dx, HOLD_R.palm, "guilty_r")

# ---------------------------------------------------------------- 伸手取积木堆
# 积木堆是一列竖叠的积木，紧贴人物喙前。手只能够到身前约 6 格宽的区域，
# 所以从上往下取：高处（第 2~16 行）手臂被大头挡住，只画手掌（像素游戏惯用画法）；
# 胸口高度画整条手臂；地面高度用 B 版俯身伸手。
def grab_hand_l(palm, name: str) -> Pose:
    return Pose(paint_hands(_armless_l(STAND_L.rows), [palm]), 0, tuple(palm), name)


def paint_hands(rows, palms) -> tuple[str, ...]:
    cells = {}
    for px, py in palms:
        for i in range(-1, 3):
            for j in range(-1, 3):
                x, y = px + i, py + j
                if 0 <= y < len(rows) and 0 <= x < len(rows[0]) and rows[y][x] == ".":
                    cells[(x, y)] = "#"
    for px, py in palms:
        for i in (0, 1):
            for j in (0, 1):
                cells[(px + i, py + j)] = "y"
    return edit(rows, cells)


# 积木 11×6。备用积木竖叠 5 层，堆的右缘 = 局部第 8 列（喙尖在第 9 列，不相交）。
# 第 k 层（0 = 最底层）积木顶边在局部第 -3+6(4-k) 行；手掌贴在该层积木右端中部。
# 胸口以下画整条手臂；高过下巴时手臂被大头挡住，只画手掌（像素游戏惯用画法）。
GRAB_L = {
    0: arm_l(STAND_L, (7, 24), "grab0"),
    1: arm_l(STAND_L, (7, 18), "grab1"),
    2: grab_hand_l((7, 12), "grab2"),
    3: grab_hand_l((7, 6), "grab3"),
    4: grab_hand_l((7, 0), "grab4"),
}
# 举过头顶：两只手在头顶两侧托住积木（积木占局部第 14~24 列、第 -3~2 行）
LIFT_L = Pose(paint_hands(_armless_l(STAND_L.rows), [(12, 1), (25, 1)]), 0, (12, 1), "lift_l")
LIFT_BLOCK = (14, -3)          # 举起时积木左上角（局部）
# 抛出：双手向前上方推出，积木离手（积木在局部 (8, -5)）
THROW_L = Pose(paint_hands(_armless_l(STAND_L.rows), [(9, 2), (19, 0)]), 0, (9, 2), "throw_l")
THROW_BLOCK = (8, -5)
COOKIE_REACH_R = arm_r(KNEE_L, (6, 24), "cookie_reach_r", sink=1)   # 蹲下伸手到地上的饼干


# ---------------------------------------------------------------- 屈膝拿取（积木箱、饼干、放下积木）
REACHBOX_L = arm_l(STAND_L, (7, 19), "reachbox_l")      # 站着伸手到积木箱口（箱口比脚高 8 格）
SQUAT_L = arm_l(KNEE_L, (7, 19), "squat_l", sink=1)    # 蹲下伸手到积木箱沿
SQUAT_R = arm_r(KNEE_L, (8, 24), "squat_r", sink=1)    # 蹲下伸手到脚前地面（拾饼干、放积木）


# ---------------------------------------------------------------- 搬着积木走（朝右）
def _carry_walk(i: int) -> Pose:
    """上身 = 拿饼干/托物姿态（朝右），腿 = B 版向右走第 i 拍。"""
    walk = norm(SPRITES["walk"]["right"][i])
    upper = HOLD_R.rows  # 朝右网格 = 标准朝右站姿左移 4 列（dx=4 补回）
    rows = tuple(upper[y] if y < 24 else (walk[y][4:] + "....") for y in range(H))
    return Pose(rows, HOLD_R.dx, HOLD_R.palm, f"carry_r{i}")


CARRY_R = [_carry_walk(i) for i in range(4)]


# ---------------------------------------------------------------- 坐地摆手
# 坐姿 = 站姿下沉 2 格，近侧手臂随之在第 19~22 列、第 22~25 行；抹掉后从肩膀重画抬起的手
_SIT_ARMLESS = edit(SIT_L.rows, {(x, y): "b" for x in range(19, 23) for y in range(22, 26)})
SIT_SHOULDER = (19, 22)
WAVE_A_L = Pose(paint_arm(_SIT_ARMLESS, SIT_SHOULDER, (10, 19)), 0, (10, 19), "wave_a_l")
WAVE_B_L = Pose(paint_arm(_SIT_ARMLESS, SIT_SHOULDER, (11, 22)), 0, (11, 22), "wave_b_l")


# ---------------------------------------------------------------- 后仰、躺平
# 任意角度旋转会把像素打碎，这里只用两种无损操作：
#   后仰 = 坐姿的头和上身整块往后（画面右）挪 2 格、往下 1 格（腿不动）；
#   躺平 = 朝左站姿顺时针转 90°（像素一一对应），脸朝上、头在右、脚在左。
def _lean() -> tuple[str, ...]:
    src = SIT_L.rows
    grid = [list(r) for r in src]
    # 上身：第 6~21 行全宽（含头发右轮廓）；篮球：第 22~25 行、第 26 列以后（球的下半）
    moving = {(x, y): src[y][x] for y in range(6, 22) for x in range(0, W) if src[y][x] != "."}
    moving.update({(x, y): src[y][x] for y in range(22, 26) for x in range(26, W) if src[y][x] != "."})
    for (x, y) in moving:
        grid[y][x] = "."
    for (x, y), c in moving.items():
        grid[y + 1][x + 2] = c
    # 站姿里球有 2 列被身体挡住；上身后仰挪开后要露出来，用完整篮球补到空白处
    ball = SPRITES["ball"]
    for j, line in enumerate(ball):
        for i, c in enumerate(line):
            if c != "." and grid[19 + j][26 + i] == ".":
                grid[19 + j][26 + i] = c
    return tuple("".join(r) for r in grid)


LEAN_L = Pose(_lean(), 0, None, "lean_l")


def _outline(grid: list[list[str]]) -> None:
    """补描边：与有色像素上下左右相邻的空格填黑（修补头部上移后脖子处的缺口）。"""
    h, w = len(grid), len(grid[0])
    fill = []
    for y in range(h):
        for x in range(w):
            if grid[y][x] != ".":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] not in ".#":
                    fill.append((x, y))
                    break
    for x, y in fill:
        grid[y][x] = "#"


def _lie(ball_left: int = 24) -> Pose:
    """朝左站姿顺时针转 90°（像素一一对应）：脸朝上、头在右、脚在左，背朝下。

    头比身体宽，直接旋转后头的下沿比背低 3 格、身体悬空；这里把头整块上移 3 格，
    让头和背的下沿都落在同一行（贴地），脖子处的缺口补上描边。篮球不垫在背下，
    放在后脑勺后面的地上（先画球、再画人），露出半颗，不会让身体悬空。
    整体右移 2 格（dx=2）：躺下时鞋不插进积木箱、篮球不压到饼干。
    """
    src = [list(r) for r in STAND_L.rows]
    for y in range(16, 24):
        for x in range(26, W):
            if src[y][x] in "a#" and not (x == 26 and y in (19, 20, 21, 22, 23)):
                src[y][x] = "."
    for y in range(17, 24):
        src[y][26] = "#" if y != 23 else src[y][26]
    body = [["."] * H for _ in range(W)]  # 宽 32、高 36
    for y in range(H):
        for x in range(W):
            if src[y][x] != ".":
                body[x][H - 1 - y] = src[y][x]
    head_cols = range(13, H)              # 旋转后第 13 列往右是头（站姿第 18 行以上）
    lifted = [["."] * H for _ in range(W)]
    for y in range(W):
        for x in range(H):
            c = body[y][x]
            if c == ".":
                continue
            ny = y - 3 if x in head_cols else y
            lifted[ny][x] = c
    out = [["."] * (H + 8) for _ in range(W)]
    ground = max(y for y, r in enumerate(lifted) if any(c != "." for c in r))
    ball = SPRITES["ball"]
    for j in range(8):                    # 球贴地：底边与身体同一行
        for i in range(8):
            if ball[j][i] != ".":
                out[ground - 7 + j][ball_left + i] = ball[j][i]
    for y in range(W):
        for x in range(H):
            if lifted[y][x] != ".":
                out[y][x] = lifted[y][x]
    _outline(out)
    rows = tuple("".join(r) for r in out)
    return Pose(rows, 2, None, "lie", 26 - lowest_row(rows))


LIE = _lie()


def bbox(rows) -> tuple[int, int, int, int]:
    xs = [x for r in rows for x, c in enumerate(r) if c != "."]
    ys = [y for y, r in enumerate(rows) if r.strip(".")]
    return min(xs), min(ys), max(xs), max(ys)




TURN_L2R = (STAND_L, BACK_DIAG_L, BACK, BACK_DIAG_R, STAND_R)
TURN_R2L = tuple(reversed(TURN_L2R))
TO_FRONT = (STAND_L, DIAG_L, FRONT_M)

ALL = {p.name: p for p in [BACK_DIAG_R, BACK, BACK_DIAG_L,
    STAND_L, STAND_R, FRONT, DIAG_R, FRONT_M, DIAG_L, REACH_L, REACH_R, KNEE_L, SIT_L,
    SIT_DOWN_L, HOLD_L, TOSS_L, TREMBLE_L, STUNNED_L, SLUMP_L, HOLD_R, MOUTH_R, GUILTY_R,
    WAVE_A_L, WAVE_B_L, LEAN_L, LIE, SQUAT_L, SQUAT_R, REACHBOX_L, *CARRY_R, *GRAB_L.values(), COOKIE_REACH_R, LIFT_L, THROW_L,
]}
NEW = ["hold_l", "toss_l", "tremble_l", "stunned_l", "slump_l", "hold_r", "mouth_r", "guilty_r",
       "sit_down_l", "wave_a_l", "wave_b_l", "lean_l", "lie"]
