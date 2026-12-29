"""把 _prev 里的旧图和新图两两并排拼成前后对比图。

用法:
    python scripts/compare_sheet.py [镜头前缀 ...]
默认拼本次改过的镜头。旧图在上、新图在下，每对一列。
输出 分镜/代码渲染/png/验收/B7_前后对比.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PNG = Path(__file__).resolve().parent.parent / "分镜" / "代码渲染" / "png"
PREV = PNG / "_prev"
OUT = PNG / "验收"
TW, TH, PAD, LABEL = 360, 640, 20, 44
FONTS = ["C:/Windows/Fonts/msyh.ttc", "/System/Library/Fonts/PingFang.ttc"]
DEFAULT = [
    "S1_01", "S1_02", "S1_04", "S1_05", "S1_06", "S1_07",
    "S1_08", "S1_10", "S1_11", "S1_12", "S1_13", "S1_16b",
]


def load_font(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def first(folder, prefix):
    files = sorted(folder.glob(f"{prefix}*.png"))
    if not files:
        sys.exit(f"没有找到 {folder} 下以 {prefix} 开头的 PNG")
    return files[0]


def main(prefixes):
    pairs = []
    for p in prefixes:
        pairs.append((first(PREV, p), first(PNG, p)))
    W = PAD + len(pairs) * (TW + PAD)
    H = PAD + TH + 8 + TH + LABEL
    sheet = Image.new("RGB", (W, H), "#1b1b1b")
    draw, font = ImageDraw.Draw(sheet), load_font(22)
    small = load_font(16)
    for i, (old, new) in enumerate(pairs):
        x = PAD + i * (TW + PAD)
        sheet.paste(Image.open(old).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, PAD))
        sheet.paste(Image.open(new).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, PAD + TH + 8))
        draw.text((x, 4), "旧", fill="#aaa", font=small)
        draw.text((x, PAD + TH - 2), "新", fill="#aaa", font=small)
        draw.text((x, PAD + TH + 8 + TH + 8), new.stem, fill="#ddd", font=font)
    OUT.mkdir(exist_ok=True)
    out = OUT / "B7_前后对比.png"
    sheet.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
