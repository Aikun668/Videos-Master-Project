# -*- coding: utf-8 -*-
"""关键帧拼图：按给定时间点渲染若干帧，拼成一张总览图，便于检查构图和动作。"""
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import draw as D  # noqa: E402
import scene as SC  # noqa: E402
import timeline as T  # noqa: E402


def sheet(times, labels, out, cols=4, w=640):
    bg = SC.build_background()
    h = w * 9 // 16
    font = ImageFont.truetype(os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), 20)
    rows = (len(times) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * w, rows * (h + 30)), (30, 26, 32))
    d = ImageDraw.Draw(canvas)
    for i, (t, lab) in enumerate(zip(times, labels)):
        img = D.render(T.state_at(t), bg)
        im = Image.fromarray(cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA))
        x, y = (i % cols) * w, (i // cols) * (h + 30)
        canvas.paste(im, (x, y))
        d.text((x + 8, y + h + 3), f"{t:5.2f}s  {lab}", fill=(235, 230, 225), font=font)
    canvas.save(out)
    return out


if __name__ == "__main__":
    ts = [float(a.split("=")[0]) for a in sys.argv[2:]]
    ls = [a.split("=", 1)[1] if "=" in a else "" for a in sys.argv[2:]]
    print(sheet(ts, ls, sys.argv[1]))
