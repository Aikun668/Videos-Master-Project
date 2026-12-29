# -*- coding: utf-8 -*-
"""姿态验收图：所有姿态画在同一条地面线上，便于检查脚、臀、背是否落地。"""
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import sprites as S  # noqa: E402

LABELS = {
    "stand_l": "站立（B版原帧）", "hold_l": "托积木", "toss_l": "抛积木", "tremble_l": "手臂发抖",
    "stunned_l": "僵住", "slump_l": "泄气低头", "hold_r": "拿饼干", "mouth_r": "送到嘴边",
    "guilty_r": "心虚", "knee_l": "屈膝（重做）", "sit_l": "坐实（重做·短腿）", "sit_down_l": "坐地低头",
    "wave_a_l": "摆手 A", "wave_b_l": "摆手 B", "lean_l": "后仰", "lie": "躺平（篮球在背后）",
}
names = list(LABELS)
SC, CW, CH = 7, 46, 44
COLS = 4
font = ImageFont.truetype(os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), 22)
rows_n = (len(names) + COLS - 1) // COLS
img = Image.new("RGB", (COLS * CW * SC, rows_n * (CH * SC + 34)), (246, 245, 242))
d = ImageDraw.Draw(img)
for i, n in enumerate(names):
    p = S.ALL[n]
    cx, cy = (i % COLS) * CW * SC, (i // COLS) * (CH * SC + 34)
    ox, oy = cx + (5 + p.dx) * SC, cy + (CH - 30 + p.dy) * SC
    gy = cy + (CH - 30 + 27) * SC
    d.rectangle([cx + 10, gy, cx + CW * SC - 10, gy + 2], fill=(190, 175, 150))
    for y, r in enumerate(p.rows):
        for x, c in enumerate(r):
            if c != ".":
                X, Y = ox + x * SC, oy + y * SC
                d.rectangle([X, Y, X + SC - 1, Y + SC - 1], fill=S.PALETTE[c])
    d.text((cx + 14, cy + CH * SC + 2), LABELS[n], fill=(40, 40, 40), font=font)
out = Path(__file__).parent / "_check" / "poses.png"
img.save(out)
print(out, img.size)
