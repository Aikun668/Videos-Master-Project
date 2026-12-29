# -*- coding: utf-8 -*-
"""Build timestamped contact sheets from extracted frames (4 fps) for visual review."""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FPS = 4
COLS, ROWS = 4, 5
TILE_W = 480


def main() -> int:
    name, start_s, end_s = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    frames = sorted((ROOT / "work" / f"frames_{name}").glob("*.jpg"))
    picks = [f for i, f in enumerate(frames) if start_s <= i / FPS < end_s and i % step == 0]
    sample = Image.open(picks[0])
    tile_h = int(sample.height * TILE_W / sample.width)
    font = ImageFont.truetype(os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), 22)
    out_dir = ROOT / "work" / f"sheets_{name}"
    out_dir.mkdir(exist_ok=True)
    per = COLS * ROWS
    for page in range(0, len(picks), per):
        chunk = picks[page:page + per]
        sheet = Image.new("RGB", (COLS * TILE_W, ROWS * tile_h), "black")
        d = ImageDraw.Draw(sheet)
        for k, f in enumerate(chunk):
            idx = frames.index(f)
            im = Image.open(f).resize((TILE_W, tile_h))
            x, y = (k % COLS) * TILE_W, (k // COLS) * tile_h
            sheet.paste(im, (x, y))
            label = f"{idx / FPS:6.2f}s"
            d.rectangle([x, y, x + 92, y + 28], fill="black")
            d.text((x + 4, y + 2), label, fill="yellow", font=font)
        t0 = frames.index(chunk[0]) / FPS
        p = out_dir / f"{name}_{t0:06.2f}.jpg"
        sheet.save(p, quality=82)
        print(p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
