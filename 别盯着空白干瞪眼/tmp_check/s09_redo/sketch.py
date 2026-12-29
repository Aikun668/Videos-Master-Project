"""镜头 9 重做：4 张关键帧草图（静帧，不接进镜头模块）。在 scripts/render 下运行：
    python ../../tmp_check/s09_redo/sketch.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts" / "render")]

from PIL import Image, ImageDraw  # noqa: E402

import sprites as sp  # noqa: E402
from core import INK, WHITE, Key, camera, draw_hero, shoot  # noqa: E402
from icons_draft import ICONS  # noqa: E402

# ---------------------------------------------------------------- 场景（世界 560×300）
D_W, D_H = 560, 300
NIGHT_WALL, NIGHT_FLOOR, NIGHT_LINE = "#1b2240", "#141a33", "#2b3a66"
DESK, DESK_TOP = "#2b3a66", "#3b4c80"
GLASS, MOON, WALLPAPER = "#0f1530", "#cfe3ff", "#dfeaff"
CHAIR, CHAIR_HI = "#3d4670", "#56619a"  # 偏蓝灰，和深色衣服分开
SLEEVE, SKIN = "#39393f", "#ffe078"

SCREEN = (158, 48, 454, 192)  # 屏幕内框，中心 (306, 120) = 镜头 10 的白点
BEZEL = (150, 40, 462, 200)
TASKBAR = (158, 176, 454, 192)
FLOOR_Y, DESK_Y = 252, 208  # 地面线；桌面（从背后看是一条窄边）
HERO_X, SEAT_Y = 236, 212  # 人物中线；腰线（第 23 行底边落在这里）
KEYS = (HERO_X - 30, DESK_Y - 3, HERO_X + 22, DESK_Y)
MOUSE = (HERO_X + 28, DESK_Y - 3, HERO_X + 34, DESK_Y)
APP_COLORS = {"VS Code": "#1f6fd1", "剪映": "#111111", "豆包": "#4c8dff",
              "Chrome": "#34a853", "WPS": "#e8382f", "Cursor": "#16161a"}


def room() -> Image.Image:
    img = Image.new("RGB", (D_W, D_H), NIGHT_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, FLOOR_Y, D_W, D_H], fill=NIGHT_FLOOR)
    d.line([0, FLOOR_Y, D_W, FLOOR_Y], fill=NIGHT_LINE)
    d.rectangle([24, 50, 104, 130], fill=NIGHT_LINE)  # 窗
    d.rectangle([28, 54, 100, 126], fill=GLASS)
    d.ellipse([55, 81, 73, 99], fill=MOON)
    d.rectangle([66, 54, 67, 126], fill=NIGHT_LINE)
    d.rectangle([110, DESK_Y, 502, DESK_Y + 6], fill=DESK_TOP)  # 桌面
    d.rectangle([110, DESK_Y + 6, 502, DESK_Y + 10], fill=DESK)
    for lx in (116, 492):
        d.rectangle([lx, DESK_Y + 10, lx + 5, FLOOR_Y + 2], fill=DESK)
    d.rectangle([296, 200, 316, DESK_Y - 4], fill=INK)  # 支架
    d.rectangle([272, DESK_Y - 4, 340, DESK_Y], fill=INK)
    d.rectangle(BEZEL, fill=INK)
    d.rectangle(KEYS, fill="#9aa4c4", outline=INK)  # 键盘（浅色键帽，别和胳膊混）
    for kx in range(KEYS[0] + 3, KEYS[2] - 1, 4):
        d.point((kx, KEYS[1] + 1), fill="#dfe6f7")
    d.rectangle(MOUSE, fill="#cfd3e0", outline=INK)  # 鼠标
    return img


# ---------------------------------------------------------------- 屏幕：桌面 + 任务栏 + 窗口
def icon_img(name: str, s: int = 1) -> Image.Image:
    ic = ICONS[name]()
    return ic if s == 1 else ic.resize((16 * s, 16 * s), Image.NEAREST)


def taskbar_slots() -> dict[str, tuple[int, int]]:
    """任务栏图标左上角；从 x=268 起排，避开人头挡住的左半边。"""
    return {name: (268 + 24 * k, TASKBAR[1] - 1) for k, name in enumerate(ICONS)}


def draw_desktop(img: Image.Image, n_icons: int, lift: str | None = None) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle(SCREEN, fill=WALLPAPER)
    d.rectangle(TASKBAR, fill="#c3d2ee")
    for k, (name, (x, y)) in enumerate(taskbar_slots().items()):
        if k >= n_icons:
            break
        up = 3 if name == lift else 0
        ic = icon_img(name)
        img.paste(ic, (x, y - up), ic)


def draw_window(img: Image.Image, name: str, box: tuple[int, int, int, int]) -> None:
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rectangle([x0 + 2, y0 + 2, x1 + 2, y1 + 2], fill="#8ea0c8")  # 投影
    d.rectangle(box, fill=WHITE, outline=INK)
    d.rectangle([x0, y0, x1, y0 + 9], fill=APP_COLORS[name], outline=INK)
    ic = ICONS[name]().resize((8, 8), Image.NEAREST)
    img.paste(ic, (x0 + 1, y0 + 1), ic)
    d.rectangle([x1 - 7, y0 + 3, x1 - 3, y0 + 6], fill="#ff6b6b")  # 关闭钮
    for j in range(4):
        if y0 + 14 + 6 * j < y1 - 3:
            d.rectangle([x0 + 4, y0 + 14 + 6 * j, x1 - 6 - 7 * (j % 3), y0 + 15 + 6 * j], fill="#c9cfdc")


WINDOWS = (  # 越开越多：后面的越来越歪、越来越往外溢
    ("VS Code", (170, 56, 300, 140)),
    ("Chrome", (250, 70, 390, 160)),
    ("Cursor", (330, 54, 448, 132)),
    ("WPS", (196, 96, 316, 170)),
    ("剪映", (300, 92, 430, 170)),
    ("豆包", (360, 100, 470, 168)),  # 右边溢出边框
    ("Chrome", (140, 66, 240, 136)),  # 左边溢出
    ("VS Code", (270, 30, 380, 100)),  # 顶上溢出
    ("WPS", (400, 140, 500, 206)),
)


def draw_windows(img: Image.Image, n: int) -> None:
    for name, box in WINDOWS[:n]:
        draw_window(img, name, box)


def draw_cursor(img: Image.Image, x: int, y: int) -> None:
    d = ImageDraw.Draw(img)
    d.polygon([(x, y), (x, y + 10), (x + 3, y + 7), (x + 7, y + 7)], fill=WHITE, outline=INK)


def draw_spinner(img: Image.Image, cx: int, cy: int) -> None:
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=INK, width=4)
    d.arc([cx - 8, cy - 8, cx + 8, cy + 8], 200, 320, fill="#4c8dff", width=3)


# ---------------------------------------------------------------- 人物：背面坐姿
TONES = ("#1d2242", "#2f3760", "#4a5688")  # 剪影三档：暗（衣服、描边）/ 中（脸颊、袖口）/ 亮（头发）
RIM = "#8fa4d8"  # 头顶内侧一像素的屏幕反光


def _lum(c: str) -> float:
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b


def backlit(cells: tuple) -> tuple:
    """原色保留，只往屏幕冷光偏 15%：人在夜里被屏幕照着，而不是贴在画面上。"""
    glow = (0xcf, 0xe3, 0xff)
    out = []
    for x, y, c in cells:
        r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
        r, g, b = (round(v + (w - v) * 0.15) for v, w in zip((r, g, b), glow))
        out.append((x, y, "#%02x%02x%02x" % (r, g, b)))
    return tuple(out)


def seated_back(slump: int = 0, elbows: tuple[int, int] = (0, 0), mouse: bool = False, limp: bool = False) -> sp.Sprite:
    """后 3/4 背影坐姿（精灵坐标里画，2 倍显示）。

    只留腰线以上（第 23 行及以上）；手肘是贴着身体两侧的一小截袖子：
    打字时 elbows=(左, 右) 的竖直偏移交替 0/1；mouse 时右肘外移、下沉；limp 时两手垂到椅子边。
    """
    s = sp.view("view-rear-quarter")
    cells = [(x, y + (slump if y <= 18 else 0), c) for x, y, c in s.cells if y <= 23]
    sleeve = "#18181b"  # 和衣服同色，手肘是身体的一部分
    for side, x0 in ((-1, 9), (1, 29)):  # 身体最宽处 x 10..29，袖子贴在外侧 1 列
        dy = elbows[0] if side < 0 else elbows[1]
        if limp:
            ys, xs = range(19 + slump, 26 + slump), (x0,)
        elif mouse and side > 0:
            ys, xs = range(20 + dy, 23 + dy), (x0, x0 + 1)
        else:
            ys, xs = range(19 + dy, 22 + dy), (x0,)
        for y in ys:
            for x in xs:
                cells.append((x, y, sleeve))
        if limp:  # 垂下的手
            cells.append((x0, ys[-1] + 1, SKIN))
    return sp.Sprite(backlit(tuple(cells)), 24, s.anchor)


def draw_chair(img: Image.Image) -> None:
    """办公椅：靠背比肩窄、上沿在背中间；坐垫在靠背后面两边露一点；气压杆和五星脚落地。"""
    d = ImageDraw.Draw(img)
    d.rectangle([HERO_X - 17, SEAT_Y + 8, HERO_X + 17, SEAT_Y + 12], fill=CHAIR, outline=INK)  # 坐垫
    d.rounded_rectangle([HERO_X - 12, SEAT_Y - 2, HERO_X + 12, SEAT_Y + 14], 4, fill=CHAIR, outline=INK)  # 靠背：上沿在腰下
    d.rectangle([HERO_X - 8, SEAT_Y + 1, HERO_X + 8, SEAT_Y + 2], fill=CHAIR_HI)
    d.rectangle([HERO_X - 2, SEAT_Y + 15, HERO_X + 2, FLOOR_Y + 8], fill=INK)  # 气压杆
    d.rectangle([HERO_X - 20, FLOOR_Y + 8, HERO_X + 20, FLOOR_Y + 10], fill=INK)  # 五星脚
    for fx in (HERO_X - 20, HERO_X + 18):
        d.rectangle([fx, FLOOR_Y + 11, fx + 2, FLOOR_Y + 12], fill=INK)  # 轮子


def draw_person(img: Image.Image, pose: str = "type", slump: int = 0, phase: int = 0) -> None:
    kw = {"type": dict(elbows=(phase % 2, 1 - phase % 2)), "mouse": dict(mouse=True), "limp": dict(limp=True)}[pose]
    draw_hero(img, seated_back(slump, **kw), HERO_X, SEAT_Y, 2, shadow=None)
    draw_chair(img)


TYPE_HANDS, MOUSE_HANDS, LIMP_HANDS = "type", "mouse", "limp"


# ---------------------------------------------------------------- 4 张关键帧
def frame_a() -> Image.Image:
    """开场近景：背后看他坐着打字，任务栏的图标刚弹出来。"""
    img = room()
    draw_desktop(img, 6, lift="WPS")
    draw_cursor(img, 380, 120)
    draw_person(img, TYPE_HANDS)
    return img, (262, 186, 2.4)


def frame_b() -> Image.Image:
    """犹豫：光标停在 VS Code 和 Cursor 之间，两个图标都被抬起一点。"""
    img = room()
    draw_desktop(img, 6, lift="VS Code")
    x, y = taskbar_slots()["Cursor"]
    ic = icon_img("Cursor")
    img.paste(ic, (x, y - 3), ic)
    draw_cursor(img, 300, 168)
    d = ImageDraw.Draw(img)
    d.text((290, 152), "?", fill=INK)
    draw_person(img, MOUSE_HANDS)
    return img, (290, 170, 2.0)


def frame_c() -> Image.Image:
    """越开越多：窗口一层压一层，还在屏幕里。"""
    img = room()
    draw_desktop(img, 6)
    draw_windows(img, 5)
    draw_cursor(img, 356, 150)
    draw_person(img, MOUSE_HANDS)
    return img, (300, 140, 1.45)


def frame_d() -> Image.Image:
    """顶点：拉开到全景，窗口溢出边框，转圈卡住，人瘫在椅子上。"""
    img = room()
    draw_desktop(img, 6)
    draw_windows(img, 6)
    draw_spinner(img, 306, 120)
    draw_windows_overflow = WINDOWS[6:]
    for name, box in draw_windows_overflow:  # 溢出到边框外的画在边框之后
        draw_window(img, name, box)
    draw_person(img, LIMP_HANDS, slump=2)
    return img, (290, 150, 1.0)


def main() -> None:
    tiles = []
    for fn in (frame_a, frame_b, frame_c, frame_d):
        img, (cx, cy, z) = fn()
        cam = camera(Key(0.0, cx, cy, z), Key(1.0, cx, cy, z))
        tiles.append(shoot(img, cam, 0.5).resize((960, 540), Image.NEAREST))
    sheet = Image.new("RGB", (960 * 2, 540 * 2))
    for k, tile in enumerate(tiles):
        sheet.paste(tile, ((k % 2) * 960, (k // 2) * 540))
    out = HERE / "sketch_keyframes.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
