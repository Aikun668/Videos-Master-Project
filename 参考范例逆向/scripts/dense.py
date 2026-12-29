# -*- coding: utf-8 -*-
"""Dense contact sheets for a time range: frames at a chosen fps, each tile labelled with
its timestamp; tiles where a detected sound-effect onset lands get a red SFX tag.
usage: dense.py NAME START END FPS [COLS ROWS TILE_W [CROP]]
CROP is an ffmpeg crop in source pixels, e.g. 600:0:680:420 (w:h:x:y order is w:h:x:y)."""
import os
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    name, start, end, fps = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    cols = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    rows = int(sys.argv[6]) if len(sys.argv) > 6 else 6
    tile_w = int(sys.argv[7]) if len(sys.argv) > 7 else 384
    crop = sys.argv[8] if len(sys.argv) > 8 else ""
    vf = (f"crop={crop}," if crop else "") + f"fps={fps},scale={tile_w}:-2"
    suffix = "_crop" if crop else ""
    onsets_path = ROOT / "work" / f"{name}_sfx_onsets.json"
    onsets = json.loads(onsets_path.read_text(encoding="utf-8")) if onsets_path.exists() else []
    out_dir = ROOT / "work" / f"dense_{name}"
    out_dir.mkdir(exist_ok=True)
    font = ImageFont.truetype(os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), 18)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start}", "-i", str(ROOT / "source" / f"{name}.mp4"),
                        "-t", f"{end - start}", "-vf", vf, "-q:v", "3",
                        f"{tmp}/%05d.jpg"], check=True)
        frames = sorted(Path(tmp).glob("*.jpg"))
        tile_h = Image.open(frames[0]).height
        per = cols * rows
        for page in range(0, len(frames), per):
            chunk = frames[page:page + per]
            sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), "black")
            d = ImageDraw.Draw(sheet)
            for k, f in enumerate(chunk):
                t = start + (page + k) / fps
                x, y = (k % cols) * tile_w, (k // cols) * tile_h
                sheet.paste(Image.open(f), (x, y))
                d.rectangle([x, y, x + 70, y + 24], fill="black")
                d.text((x + 3, y + 1), f"{t:.2f}", fill="yellow", font=font)
                hits = [o for o in onsets if t <= o["t"] < t + 1 / fps]
                if hits:
                    o = hits[0]
                    tag = f"SFX {o['t']:.2f} {o['peak_db']:.0f}dB"
                    d.rectangle([x + tile_w - 150, y, x + tile_w, y + 24], fill="red")
                    d.text((x + tile_w - 147, y + 1), tag, fill="white", font=font)
            p = out_dir / f"{name}_{start + page / fps:06.2f}_{fps:g}fps{suffix}.jpg"
            sheet.save(p, quality=80)
            print(p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
