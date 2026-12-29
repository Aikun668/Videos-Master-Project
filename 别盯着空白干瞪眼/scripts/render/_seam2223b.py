import sys
sys.path.insert(0, '.')
from PIL import Image
from pathlib import Path

out = Path('..') / '..' / '视频' / '输出' / '渲染' / '帧'
f_last = Image.open(out / 'seam2223_last_s20_22.png').convert('RGB')
f_first = Image.open(out / 'seam2223_first_s23_25.png').convert('RGB')

x0, y0, x1, y1 = 956, 840, 1004, 848
print('--- last (s20_22, t=85.8867) ---')
for y in range(y0, y1):
    row = [f_last.getpixel((x, y)) for x in range(x0, x1, 4)]
    print(y, row)
print('--- first (s23_25, t=85.92) ---')
for y in range(y0, y1):
    row = [f_first.getpixel((x, y)) for x in range(x0, x1, 4)]
    print(y, row)
