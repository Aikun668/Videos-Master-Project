import sys, runpy
sys.path.insert(0, '.')
from pathlib import Path
from PIL import Image, ImageChops
import importlib
from core import FPS

s20_22 = importlib.import_module('shots.s20_22')
s23_25 = importlib.import_module('shots.s23_25')

t_last = s20_22.SPAN[1] - 1 / FPS
t_first = s23_25.SPAN[0]
print('t_last', t_last, 't_first', t_first)

f_last = s20_22.frame(t_last)
f_first = s23_25.frame(t_first)
print('sizes', f_last.size, f_first.size)

out = Path('..') / '..' / '视频' / '输出' / '渲染' / '帧'
out.mkdir(parents=True, exist_ok=True)
f_last.save(out / 'seam2223_last_s20_22.png')
f_first.save(out / 'seam2223_first_s23_25.png')

diff = ImageChops.difference(f_last.convert('RGB'), f_first.convert('RGB'))
bbox = diff.getbbox()
print('diff bbox', bbox)
import numpy as np
arr = np.array(diff)
nz = (arr.sum(axis=2) > 0)
print('diff px count', nz.sum())
ys, xs = nz.nonzero()
if len(xs):
    print('x range', xs.min(), xs.max(), 'y range', ys.min(), ys.max())

# 裁剪差异区域并放大便于查看
if bbox:
    x0, y0, x1, y1 = bbox
    pad = 10
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(f_last.width, x1 + pad), min(f_last.height, y1 + pad)
    crop_last = f_last.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST)
    crop_first = f_first.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST)
    crop_last.save(out / 'seam2223_crop_last.png')
    crop_first.save(out / 'seam2223_crop_first.png')
    # 并排图
    sbs = Image.new('RGB', (crop_last.width * 2 + 10, crop_last.height), 'white')
    sbs.paste(crop_last, (0, 0))
    sbs.paste(crop_first, (crop_last.width + 10, 0))
    sbs.save(out / 'seam2223_sidebyside.png')
    print('saved crops', (x0, y0, x1, y1))
