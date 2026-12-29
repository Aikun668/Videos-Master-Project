'''渲染前最终复核：镜头13到结尾之间所有接缝的逐像素差。
用法：在 scripts/render 下 python check_all_seams.py'''
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parents[1] / '视频' / '输出' / '渲染' / '帧'
OUT.mkdir(parents=True, exist_ok=True)

import shots.s13_16 as s13  # noqa: E402
import shots.s17_19 as s17  # noqa: E402
import shots.s20_22 as s20  # noqa: E402
import shots.s23_25 as s23  # noqa: E402
import shots.s26_29 as s26  # noqa: E402
import shots.s30_32 as s30  # noqa: E402
from core import FPS  # noqa: E402

PAIRS = [
    ('13_16', s13, '17_19', s17),
    ('17_19', s17, '20_22', s20),
    ('20_22', s20, '23_25', s23),
    ('23_25', s23, '26_29', s26),
    ('26_29', s26, '30_32', s30),
]

any_bad = False
for name_a, mod_a, name_b, mod_b in PAIRS:
    bound = mod_a.SPAN[1]
    assert bound == mod_b.SPAN[0], (name_a, name_b, bound, mod_b.SPAN[0])
    t_last = bound - 1 / FPS
    t_first = bound
    f_last = mod_a.frame(t_last).convert('RGB')
    f_first = mod_b.frame(t_first).convert('RGB')
    diff = ImageChops.difference(f_last, f_first)
    bbox = diff.getbbox()
    arr = np.array(diff)
    nz = np.any(arr > 0, axis=2)
    count = int(nz.sum())
    tag = f'{name_a}_{name_b}'
    print(f'seam {tag} @ {bound:.2f}s  diff px: {count}  bbox: {bbox}')
    if bbox:
        print('  logic bbox approx:', tuple(v / 4 for v in bbox))
    f_last.save(OUT / f'seam_{tag}_last.png')
    f_first.save(OUT / f'seam_{tag}_first.png')
    w, h = f_last.size
    sheet = Image.new('RGB', (w, h * 2 + 20), 'black')
    sheet.paste(f_last, (0, 0))
    sheet.paste(f_first, (0, h + 20))
    ImageDraw.Draw(sheet).text((4, h + 2), f'last({name_a}) / first({name_b})', fill='yellow')
    if bbox:
        d = ImageDraw.Draw(sheet)
        d.rectangle(bbox, outline='red', width=2)
        d.rectangle([bbox[0], bbox[1] + h + 20, bbox[2], bbox[3] + h + 20], outline='red', width=2)
    sheet.save(OUT / f'seam_{tag}_compare.png')
    if count > 2000:  # 粗略阈值，超过的要人工看一眼
        any_bad = True

print('ALL_BAD' if any_bad else 'ALL_OK')
