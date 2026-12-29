"""看线团新样子：t=26.40 第三块牌还干净。在 scripts/render 下运行。"""
import sys

sys.path.insert(0, '.')
from PIL import Image  # noqa: E402
from shots import s08_10 as m  # noqa: E402

w = m.crossroads_world().copy()
m.draw_signs(w, 26.40)
w.crop((90, 74, 430, 126)).resize((340 * 5, 52 * 5), Image.NEAREST).save('tmp_check/s08_x/icons_zoom2.png')
print('ok')
