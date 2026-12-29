from pathlib import Path
import numpy as np
from PIL import Image
SRC = '../../视频/输出/风格预览/'
FILES = {'chatgpt': 'cb6322b9b071879396c3518184adb48a.png', 'wps': '59c46721c498539dc495cd1ed8d56799.png',
         'doubao': '05990744132235b1c8ef90b4cebbb464.png', 'deepseek': '1ee82fb8a9faafa3564b9a5b5d96ef3b.png',
         'workbuddy': '0db00c347d19737e9b963ef28ad75adf.png'}


def span(m, thr, axis):
    c = m.sum(axis=axis)
    idx = np.where(c >= thr)[0]
    return idx[0], idx[-1]


def tile_box(a, name):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    if name == 'workbuddy':
        m = (g > r + 40) & (g > 120)
        thr = 12
    else:
        m = (np.minimum(np.minimum(r, g), b) > 215)
        thr = 25
    x0, x1 = span(m, thr, 0)
    y0, y1 = span(m, thr, 1)
    return x0, y0, x1, y1


def remove_arrow(c):
    h, w, _ = c.shape
    r, g, b = [c[..., i].astype(int) for i in range(3)]
    blue = (b > 190) & (r < 70) & (g > 90) & (g < 170)
    blue[: h // 2] = False
    blue[:, w // 2:] = False
    ys, xs = np.where(blue)
    if len(xs) < 6:
        return c, None
    x0, x1 = max(xs.min() - 5, 0), xs.max() + 5
    y0, y1 = max(ys.min() - 5, 0), min(ys.max() + 5, h - 1)
    import cv2
    mask = np.zeros((h, w), np.uint8)
    mask[y0:y1 + 1, x0:x1 + 1] = 255
    out = cv2.inpaint(np.ascontiguousarray(c[..., ::-1]), mask, 6, cv2.INPAINT_TELEA)[..., ::-1].copy()
    return out, (x0, y0, x1, y1)


def to16(a, alpha=None):
    h, w = a.shape[:2]
    s = max(h, w)
    img = Image.fromarray(a).convert('RGBA')
    if alpha is not None:
        img.putalpha(Image.fromarray(alpha))
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.paste(img, ((s - w) // 2, (s - h) // 2))
    big = sq.resize((64, 64), Image.LANCZOS)  # 先放大到 64 像素，当作截图
    big.save(f'tmp_check/icons/_big64_{len(list(Path('tmp_check/icons').glob('_big64_*')))}.png')
    return big.resize((16, 16), Image.BOX)  # 再整体缩小进 16 像素的格子（64→16 刚好 4 倍，无错位）


def round_corners(im):
    """圆角蒙版（半径约 3 像素），按 0.5 阈值保持像素风硬边。"""
    from PIL import ImageDraw
    big = Image.new('L', (128, 128), 0)
    ImageDraw.Draw(big).rounded_rectangle([0, 0, 127, 127], 24, fill=255)
    m = big.resize((16, 16), Image.BOX).point(lambda v: 255 if v >= 128 else 0)
    px, mp = im.load(), m.load()
    for y in range(16):
        for x in range(16):
            if mp[x, y] == 0:
                px[x, y] = (0, 0, 0, 0)
    return im


def chatgpt_tile(a):
    """源截图 54x49 不是正方形，logo 偏下约 5 像素，粉底是截图带进来的背景。
    只抠黑色花结（按亮度算透明度保留抗锯齿），居中放到白色方块上，四周等距留白。"""
    lum = a.astype(float).mean(2)
    bg = np.median(np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]]))
    alpha = np.clip((bg - lum) / bg, 0, 1)
    alpha[alpha < 0.08] = 0
    ys, xs = np.where(alpha > 0.3)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    al = alpha[y0:y1 + 1, x0:x1 + 1]
    h, w = al.shape
    S = round(max(h, w) / 0.68)
    tile = np.ones((S, S))
    oy, ox = (S - h) // 2, (S - w) // 2
    tile[oy:oy + h, ox:ox + w] = 1 - al
    v = (tile * 255).round().astype(np.uint8)
    print('chatgpt logo bbox', (x0, y0, x1, y1), 'tile', S, 'offset', (ox, oy))
    return np.stack([v, v, v], 2)


out = {}
for name, f in FILES.items():
    a = np.array(Image.open(SRC + f).convert('RGB'))
    if name == 'chatgpt':
        crop = chatgpt_tile(a)
        im = round_corners(to16(crop))
    elif name == 'wps':
        r, g, b = [a[..., i].astype(int) for i in range(3)]
        key = (r > 170) & (g < 170) & (b < 120)
        key[88:] = False
        x0, x1 = span(key, 3, 0)
        y0, y1 = span(key, 3, 1)
        crop = a[y0:y1 + 1, x0:x1 + 1]
        im = to16(crop, (key[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8))
        print(name, (x0, y0, x1, y1))
    else:
        x0, y0, x1, y1 = tile_box(a, name)
        y1 = y0 + (x1 - x0)  # 方块是正方形，下面是文字
        c = a[y0 + 1:y1, x0 + 1:x1]  # 向内收 1 像素，去掉边缘杂色
        c, box = remove_arrow(c)
        print(name, 'tile', (x0, y0, x1, y1), 'size', c.shape[:2], 'arrow', box)
        crop = c
        im = round_corners(to16(c))
    im.save(f'tmp_check/icons/{name}_16.png')
    out[name] = (crop, im)
sheet = Image.new('RGB', (len(out) * 300, 220), (60, 60, 70))
for i, (n, (crop, im)) in enumerate(out.items()):
    cv = Image.fromarray(crop).convert('RGB')
    cv.thumbnail((128, 128))
    sheet.paste(cv, (i * 300 + 8, 8))
    big = im.resize((128, 128), Image.NEAREST)
    sheet.paste(big, (i * 300 + 150, 8), big)
    sheet.paste(im, (i * 300 + 8, 160), im)
sheet.save('tmp_check/icons/sheet.png')
print('ok')
