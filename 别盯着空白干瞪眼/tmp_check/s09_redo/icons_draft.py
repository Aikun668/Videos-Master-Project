"""镜头 9 重做草稿：6 个像素 App 图标（16×16 画，屏幕上 2 倍显示）。只出图自查，不接进镜头模块。"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

INK = "#1a1c2c"
OUT = Path(__file__).with_name("icons_sheet.png")


def base(fill: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """圆角方块底（切掉四个角像素）。"""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1, 15, 14], fill=fill)
    d.rectangle([1, 0, 14, 15], fill=fill)
    return img, d


def vscode() -> Image.Image:
    img, d = base("#1f6fd1")
    d.polygon([(11, 2), (13, 3), (13, 12), (11, 13)], fill="#7cc8ff")  # 右侧竖条
    d.line([(11, 3), (4, 10)], fill="#ffffff", width=2)  # 上斜杠
    d.line([(11, 12), (4, 5)], fill="#cfe9ff", width=2)  # 下斜杠（交叉成 ><）
    d.rectangle([2, 6, 3, 9], fill="#ffffff")
    return img


def jianying() -> Image.Image:
    img, d = base("#111111")
    d.polygon([(3, 4), (12, 4), (8, 8)], fill="#ffffff")  # 上三角
    d.polygon([(3, 12), (12, 12), (8, 8)], fill="#ffffff")  # 下三角
    d.rectangle([3, 4, 4, 12], fill="#ffffff")  # 左竖边，合成剪映的夹子形
    d.point((8, 8), fill="#111111")
    return img


def doubao() -> Image.Image:
    img, d = base("#4c8dff")
    d.ellipse([3, 4, 12, 13], fill="#ffffff")  # 圆脸
    d.rectangle([4, 3, 5, 4], fill="#ffffff")  # 两个小发髻（短，别像兔耳）
    d.rectangle([10, 3, 11, 4], fill="#ffffff")
    d.rectangle([5, 7, 6, 9], fill=INK)  # 眼睛
    d.rectangle([9, 7, 10, 9], fill=INK)
    d.point((4, 10), fill="#ffb3c1")  # 腮红
    d.point((11, 10), fill="#ffb3c1")
    return img


def chrome() -> Image.Image:
    """逐像素：外环按角度分红/黄/绿三段，中间白圈 + 蓝心。"""
    import math
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = math.hypot(dx, dy)
            if r > 7.6:
                continue
            a = math.degrees(math.atan2(dy, dx)) % 360  # 0=右，顺时针（y 向下）
            if r <= 2.6:
                c = "#4285f4"
            elif r <= 3.8:
                c = "#ffffff"
            elif 210 <= a < 330:
                c = "#ea4335"
            elif a >= 330 or a < 90:
                c = "#fbbc05"
            else:
                c = "#34a853"
            px[x, y] = Image.new("RGB", (1, 1), c).getpixel((0, 0)) + (255,)
    return img


def wps() -> Image.Image:
    img, d = base("#e8382f")
    W_ROWS = (  # 12 宽的粗 W，从 y=4 起
        "11000000011",
        "11000000011",
        "11000100011",
        "01100100110",
        "01101110110",
        "00111011100",
        "00110001100",
        "00110001100",
    )
    for j, row in enumerate(W_ROWS):
        for i, ch in enumerate(row):
            if ch == "1":
                d.point((2 + i, 4 + j), fill="#ffffff")
    return img


def cursor() -> Image.Image:
    img, d = base("#16161a")
    d.polygon([(8, 2), (13, 5), (8, 8), (3, 5)], fill="#e8e8ee")  # 立方体顶面
    d.polygon([(3, 5), (8, 8), (8, 14), (3, 11)], fill="#8a8a96")  # 左面
    d.polygon([(8, 8), (13, 5), (13, 11), (8, 14)], fill="#4a4a55")  # 右面
    return img


ICONS = {"VS Code": vscode, "剪映": jianying, "豆包": doubao, "Chrome": chrome, "WPS": wps, "Cursor": cursor}


def main() -> None:
    scale, pad = 8, 16
    sheet = Image.new("RGB", (len(ICONS) * (16 * scale + pad) + pad, 16 * scale + 2 * pad), "#eef6ff")
    for k, fn in enumerate(ICONS.values()):
        ic = fn().resize((16 * scale, 16 * scale), Image.NEAREST)
        sheet.paste(ic, (pad + k * (16 * scale + pad), pad), ic)
    sheet.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
