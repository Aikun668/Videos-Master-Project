"""访谈两位嘉宾的像素肖像（半身 Q 版，与 IP 同一套描边与比例感）。

参考：用户提供的访谈截图。左 邵（白 polo、偏分长刘海、白色有线耳机、面前播客话筒），
右 孙（短发圆脸、笑、黑 T、白色无线耳机、黑色电竞椅）。T 恤不画品牌字样。
"""

from __future__ import annotations

from PIL import Image, ImageDraw

INK = "#18181b"
PAL = {
    "#": INK,
    "K": "#26232b",  # 黑发
    "k": "#4d4856",  # 发丝高光
    "S": "#f2cfae",  # 肤色
    "s": "#dcae8b",  # 肤色阴影
    "R": "#f2a08c",  # 腮红
    "W": "#ffffff",  # 耳机 / 牙
    "P": "#f4f4f1",  # polo 白
    "p": "#d3d3cd",  # polo 阴影
    "T": "#1f1f24",  # 黑 T
    "t": "#3b3b44",  # 黑 T 高光
    "M": "#8a2f35",  # 嘴
    "m": "#e5646a",  # 舌
}

# 邵：厚刘海从右上斜扫向画面左侧，盖住左眉；眼睛细长平静，嘴一字；白色有线耳机线垂到胸前
SHAO = [
    "........##########",
    "......##KKKKKKKKKK##",
    ".....#KKKKKKKKKKKKKK#",
    "....#KKKKKKKKKkKKKKKK#",
    "...#KKKKKKKKKkkKKKKKKK#",
    "...#KKKKKKKKKKKKKKKKKK#",
    "..#KKKKKKKKKKKKKKKKKKKK#",
    "..#KKKKKKKKKKKKKKKKSSKK#",
    "..#KKKKKKKKKKKKKSSSSSKK#",
    "..#KKKKKKKKKKSSSSSSSSSK#",
    "..#KKKKKKKSSSSSSSSSSSSK#",
    "..#KKKKK##SSSSSS###SSSK#",
    "..#KKKSSSSSSSSSSSSSSSSK#",
    ".#WKKS###SSSSSSS###SSKW#",
    ".#WKSSSSSSSSSSSSSSSSSSW#",
    "..#WSSSSSSSSsSSSSSSSSW#",
    "...#WSSSSSSSsSSSSSSSW#",
    "....#WSSSSSS###SSSSW#",
    ".....#WsSSSSSSSSSsW#",
    "......#WssSSSSSssW#",
    "......#W##sssss##W#",
    "....##PWP#sssss#PWP##",
    "...#PPPWPP#sss#PPWPPP#",
    "..#PPPPWPPP#s#PPPWPPPP#",
    ".#PPPPPWPPPPpPPPPWPPPPP#",
    ".#PPPPPPWPPPpPPPWPPPPPP#",
    "#pPPPPPPWPPPPPPPWPPPPPPp#",
    "#pPPPPPPPPPPpPPPPPPPPPPp#",
    "#ppPPPPPPPPPpPPPPPPPPPpp#",
]

# 孙：短发、圆脸更宽，弯眼笑，张嘴露牙；黑 T 上一道抽象白纹
SUN = [
    "........##.#####.##.......",
    ".......#KK#KKkKK#KK#......",
    "......#KKKKkKKKkKKKK#.....",
    ".....#KKKKKKKKKKKKKKK#....",
    "....#KKKKKKKKKKKKKKKKK#...",
    "...#KKKKKKKKKKKKKKKKKKK#..",
    "...#KKKKSKKKKKKKKKSKKKK#..",
    "..#KKSSSSSSSSSSSSSSSSSKK#.",
    "..#KSSSSSSSSSSSSSSSSSSSK#.",
    "..#SSSSSSSSSSSSSSSSSSSSS#.",
    ".#SSSSS##SSSSSSSS##SSSSSS#",
    ".#SSSS#SS#SSSSSS#SS#SSSSS#",
    ".#WSSSSSSSSSSSSSSSSSSSSSW#",
    ".#WsSRRSSSSSSSSSSSSSRRSsW#",
    "..#SSRRSSS#######SSRRSS#.",
    "..#SSSSSSS#WWWWW#SSSSSS#..",
    "...#SSSSSS#MmmmM#SSSSS#...",
    "....#SSSSSS#####SSSSS#....",
    ".....#sSSSSSSSSSSSSSs#....",
    "......##ssSSSSSSSss##.....",
    "........###sssss###.......",
    "....####TTT#sss#TTT####...",
    "...#TTTTTTTT#s#TTTTTTTT#..",
    "..#TTTTTTTTTT#TTTTTTTTTT#.",
    ".#TTTTTTTTTTTTTTTTTTTTTTT#",
    ".#TTTTTWWWtWWtWWWtWWTTTTT#",
    "#tTTTTTTTTTTTTTTTTTTTTTTt#",
    "#tTTTTTTTTTTTTTTTTTTTTTTt#",
    "#ttTTTTTTTTTTTTTTTTTTTTtt#",
]

# 孙说话时的口型（替换第 15、16 行）
SUN_TALK_CLOSED = ["..#SSSSSSSS#####SSSSSSS#..", "...#SSSSSSS#mm#SSSSSSS#..."]


def portrait(rows: list[str]) -> Image.Image:
    w = max(len(r) for r in rows)
    img = Image.new("RGBA", (w, len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PAL:
                img.putpixel((x, y), Image.new("RGB", (1, 1), PAL[ch]).getpixel((0, 0)) + (255,))
    return img


def sun(talk_phase: int = 0) -> Image.Image:
    rows = list(SUN)
    if talk_phase % 2 == 1:
        rows[15], rows[16] = SUN_TALK_CLOSED
    return portrait(rows)


def shao() -> Image.Image:
    return portrait(SHAO)


# ---------------------------------------------------------------- 视频通话面板
PANEL_W, PANEL_H = 60, 40


def panel_shao() -> Image.Image:
    """左面板：深色录音间、窗帘、暖色光斑，邵 + 面前黑色播客话筒。"""
    img = Image.new("RGBA", (PANEL_W, PANEL_H), "#1c1a21")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 6, PANEL_H], fill="#25212b")
    for x in range(1, 6, 3):
        d.line([x, 0, x, PANEL_H], fill="#2e2935")
    d.rectangle([34, 3, 50, 17], fill="#24222a")
    d.rectangle([41, 8, 43, 10], fill="#c9773a")
    d.point([(40, 9), (44, 9), (42, 7), (42, 11)], fill="#7a4a2a")
    p = shao()
    img.alpha_composite(p, (8, PANEL_H - p.height))
    d.line([59, 14, 47, 22], fill="#0e0e11", width=2)  # 悬臂
    d.rectangle([40, 21, 48, 24], fill="#0e0e11")
    d.rectangle([41, 24, 47, 38], fill=INK)
    d.rectangle([42, 25, 46, 34], fill="#3a3a42")
    for y in range(26, 34, 2):
        d.line([42, y, 46, y], fill="#2a2a30")
    d.rectangle([43, 38, 45, PANEL_H], fill="#0e0e11")
    return img


def panel_sun(talk_phase: int = 0) -> Image.Image:
    """右面板：白墙、黑色电竞椅，孙。"""
    img = Image.new("RGBA", (PANEL_W, PANEL_H), "#ecebe7")
    d = ImageDraw.Draw(img)
    d.rectangle([40, 0, PANEL_W, PANEL_H], fill="#e3e1dc")
    d.rounded_rectangle([22, 6, 58, PANEL_H + 4], radius=5, fill="#26262b")
    d.rounded_rectangle([24, 8, 56, PANEL_H + 4], radius=4, fill="#303037")
    p = sun(talk_phase)
    img.alpha_composite(p, (27, PANEL_H - p.height))
    return img


def call_card(t_sun: float | None, t_shao: float | None, speaking: bool, talk_phase: int) -> Image.Image:
    """整张视频通话卡片；t_* 为该面板已出现的秒数（None 表示还没出现）。"""
    card = Image.new("RGBA", (PANEL_W * 2 + 10, PANEL_H + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    for t_in, panel, x in ((t_shao, panel_shao(), 0), (t_sun, panel_sun(talk_phase), PANEL_W + 6)):
        if t_in is None:
            continue
        lift = 3 if t_in < 0.1 else 0  # 弹出时上抬一格再落下
        y = 3 - lift
        d.rectangle([x, y, x + PANEL_W + 1, y + PANEL_H + 1], fill=INK)
        card.alpha_composite(panel, (x + 1, y + 1))
        if t_in < 2 / 30:
            d.rectangle([x + 1, y + 1, x + PANEL_W, y + PANEL_H], fill="#ffffff")
    if speaking and t_sun is not None:
        x = PANEL_W + 6
        d.rectangle([x - 1, 2, x + PANEL_W + 2, PANEL_H + 5], outline="#39b36b", width=2)
    return card


if __name__ == "__main__":
    from pathlib import Path

    out = Path(__file__).resolve().parents[2] / "视频" / "输出" / "风格预览"
    card = call_card(1.0, 1.0, True, 0)
    bg = Image.new("RGBA", (card.width + 16, card.height + 16), "#ffffff")
    bg.alpha_composite(card, (8, 8))
    bg.resize((bg.width * 8, bg.height * 8), Image.NEAREST).save(out / "访谈嘉宾_像素肖像.png")
    print(out / "访谈嘉宾_像素肖像.png")
