"""把若干 PNG 拼成一张横排总览图，用于验收。

用法:
    python scripts/contact_sheet.py 输出名 文件名前缀1 [前缀2 ...]
例:
    python scripts/contact_sheet.py B1_验收 S1_09 S1_01
会在 分镜/代码渲染/png/ 下找以这些前缀开头的 PNG（按给定前缀顺序），
输出 分镜/代码渲染/png/验收/输出名.png，每张缩到 360x640，下方标注文件名。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PNG = Path(__file__).resolve().parent.parent / "分镜" / "代码渲染" / "png"
OUT = PNG / "验收"
TW, TH, PAD, LABEL = 360, 640, 20, 44
FONTS = ["C:/Windows/Fonts/msyh.ttc", "/System/Library/Fonts/PingFang.ttc"]


def load_font(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main(name, prefixes):
    files = []
    for p in prefixes:
        files += sorted(f for f in PNG.glob(f"{p}*.png") if f not in files)
    if not files:
        sys.exit(f"没有找到匹配 {prefixes} 的 PNG")
    sheet = Image.new("RGB", (PAD + len(files) * (TW + PAD), PAD + TH + LABEL), "#1b1b1b")
    draw, font = ImageDraw.Draw(sheet), load_font(22)
    for i, f in enumerate(files):
        x = PAD + i * (TW + PAD)
        sheet.paste(Image.open(f).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, PAD))
        draw.text((x, PAD + TH + 10), f.stem, fill="#ddd", font=font)
    OUT.mkdir(exist_ok=True)
    out = OUT / f"{name}.png"
    sheet.save(out)
    print("saved", out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
