'''镜头 30–32 检查：渲染 + 片尾单帧 + 总览图。用法：在 scripts/render 下 python check_s30_32.py'''
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parents[1] / '视频' / '输出' / '渲染' / '帧'
TS = [117.80, 119.10, 120.30, 121.50, 123.40, 126.90, 128.90, 129.85, 130.90, 131.40, 131.75, 131.95,
      132.15, 132.38, 132.60, 132.92]
TAIL = [133.30, 133.80]

subprocess.run([sys.executable, 'render.py', '--shots', 's30_32', '--stills', ','.join(f'{t:.2f}' for t in TS)],
               cwd=HERE, check=True)
import shots.s30_32 as m  # noqa: E402

for t in TAIL:
    m.frame(t).save(OUT / f's30_32_{t:.2f}.png')
sheet = Image.new('RGB', (960, 1080), 'black')
for i, t in enumerate(TS + TAIL):
    x, y = (i % 3) * 320, (i // 3) * 180
    sheet.paste(Image.open(OUT / f's30_32_{t:.2f}.png').resize((320, 180)), (x, y))
    ImageDraw.Draw(sheet).text((x + 4, y + 4), f'{t:.2f}', fill='yellow')
sheet.save(OUT / 's30_32_sheet2.png')
print('sheet ok')
