'''镜头 20–22 → 23–25 接缝检查（85.92 秒前后）。用法：在 scripts/render 下 python check_seam22_23.py'''
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parents[1] / '视频' / '输出' / '渲染' / '帧'
OUT.mkdir(parents=True, exist_ok=True)

import shots.s20_22 as m20  # noqa: E402
import shots.s23_25 as m23  # noqa: E402
from core import FPS  # noqa: E402

BOUND = m20.SPAN[1]
assert BOUND == m23.SPAN[0], (BOUND, m23.SPAN[0])
t_last = BOUND - 1 / FPS
t_first = BOUND
print('t_last', t_last, 't_first', t_first)

f_last = m20.frame(t_last).convert('RGB')
f_first = m23.frame(t_first).convert('RGB')
f_last.save(OUT / 'seam22_23_last.png')
f_first.save(OUT / 'seam22_23_first.png')

diff = ImageChops.difference(f_last, f_first)
bbox = diff.getbbox()
import numpy as np
arr = np.array(diff)
nz = np.any(arr > 0, axis=2)
count = int(nz.sum())
print('diff px:', count, 'bbox:', bbox)

if bbox:
    x0, y0, x1, y1 = bbox
    # 逻辑坐标（除以 4 倍放大）
    print('logic bbox approx:', x0 / 4, y0 / 4, x1 / 4, y1 / 4)

w, h = f_last.size
sheet = Image.new('RGB', (w, h * 2 + 20), 'black')
sheet.paste(f_last, (0, 0))
sheet.paste(f_first, (0, h + 20))
ImageDraw.Draw(sheet).text((4, h + 2), 'last(20_22) / first(23_25)', fill='yellow')
if bbox:
    d = ImageDraw.Draw(sheet)
    d.rectangle(bbox, outline='red', width=2)
    d.rectangle([bbox[0], bbox[1] + h + 20, bbox[2], bbox[3] + h + 20], outline='red', width=2)
sheet.save(OUT / 'seam22_23_compare.png')

if bbox:
    crop_last = f_last.crop(bbox)
    crop_first = f_first.crop(bbox)
    cw, ch = crop_last.size
    crop_sheet = Image.new('RGB', (cw * 2 + 10, ch), 'black')
    crop_sheet.paste(crop_last, (0, 0))
    crop_sheet.paste(crop_first, (cw + 10, 0))
    crop_sheet = crop_sheet.resize((crop_sheet.width * 4, crop_sheet.height * 4), Image.NEAREST)
    crop_sheet.save(OUT / 'seam22_23_diffcrop.png')

print('CHECK_OK')
