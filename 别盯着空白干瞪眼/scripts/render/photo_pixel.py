"""照片转像素：用户给的原图直接缩成小格子、量化成少量颜色，不手画。

2026-12-17/18 用户要求：
- 人物、产品、红围巾男生、打篮球男生、火箭、黄色卡通都用原图转像素，不再手画（手画的"不像""太胖"）。
- 去掉小红书水印和误画的橙色笔划，保留脸部特征，别扭曲。

源图都拷在 素材库/其他素材/参考照片/（QQ 缓存会被清掉）；网上下的在 web/，授权见 web/credits.json。

裁切只给 (中心 x, 上沿 y, 下沿 y)，都是占整图的比例；宽度按目标尺寸的长宽比自动算，
这样同一张图换不同尺寸也不会压扁拉长。

用法：
  pixelate(name, w, h)      -> RGBA 像素图（lru_cache）
  python photo_pixel.py     -> 导出 photos/*.png 和 6 倍预览 视频/输出/渲染/帧/photo_pixel_preview.png
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageEnhance

HERE = Path(__file__).parent
REF = HERE.parents[2] / '素材库' / '其他素材' / '参考照片'
OUT = HERE / 'photos'

# name: (文件, 中心 x, 上沿 y, 下沿 y)
SRC: dict[str, tuple[str, float, float, float]] = {
    'musk': ('musk.jpg', 0.49, 0.09, 0.54),
    'jensen': ('jensen_huang.jpg', 0.41, 0.06, 0.68),
    'cook': ('tim_cook.jpg', 0.515, 0.09, 0.54),
    'altman': ('web/altman_a.jpg', 0.45, 0.05, 0.67),
    'scarf_boy': ('scarf_boy.jpg', 0.50, 0.04, 0.60),
    'basketball_boy': ('basketball_boy.jpg', 0.50, 0.00, 0.87),  # 下沿避开右下角水印
    'rocket_tower': ('rocket_tower.jpg', 0.385, 0.03, 0.70),
    'rocket_launch': ('rocket_launch.jpg', 0.51, 0.00, 1.00),
    'iphone18': ('web/iphone18_back.jpg', 0.49, 0.07, 0.95),
    'yellow_cartoon': ('yellow_cartoon.jpg', 0.50, 0.01, 0.99),
}
# 火箭的银色箭体阴影别压死：只给一点对比，多几种颜色
SOFT = {'rocket_tower', 'rocket_launch', 'iphone18'}


def _crop_box(W: int, H: int, cx: float, y0: float, y1: float, aspect: float) -> tuple[int, int, int, int]:
    top, bot = y0 * H, y1 * H
    ch = bot - top
    cw = ch * aspect
    if cw > W:  # 宽度不够：以整图宽为准，高度按比例收，围绕原来的中线
        cw = W
        mid = (top + bot) / 2
        ch = cw / aspect
        top = max(0.0, min(H - ch, mid - ch / 2))
        bot = top + ch
    left = max(0.0, min(W - cw, cx * W - cw / 2))
    return round(left), round(top), round(left + cw), round(bot)


@lru_cache(maxsize=None)
def pixelate(name: str, w: int, h: int, colors: int = 24) -> Image.Image:
    fn, cx, y0, y1 = SRC[name]
    im = Image.open(REF / fn).convert('RGB')
    im = im.crop(_crop_box(*im.size, cx, y0, y1, w / h))
    im = ImageEnhance.Color(im).enhance(1.25)
    soft = name in SOFT
    im = ImageEnhance.Contrast(im).enhance(1.05 if soft else 1.15)
    im = im.resize((w * 2, h * 2), Image.LANCZOS).resize((w, h), Image.BOX)
    q = im.quantize(colors=32 if soft else colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return q.convert('RGBA')


# 预览用的候选尺寸（最终尺寸以镜头里的画框为准）
PREVIEW = {
    'musk': (48, 36), 'jensen': (48, 36), 'cook': (48, 36), 'altman': (48, 36),
    'scarf_boy': (48, 36), 'basketball_boy': (89, 45),
    'rocket_launch': (28, 44), 'iphone18': (28, 44), 'yellow_cartoon': (34, 44),
}


def preview() -> Path:
    OUT.mkdir(exist_ok=True)
    scale, pad = 6, 4
    items = [(n, pixelate(n, *PREVIEW[n])) for n in PREVIEW]
    cols = 5
    cw = max(p.width for _, p in items) * scale + pad * 2
    rh = max(p.height for _, p in items) * scale + pad * 2
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rows * rh), '#f8efdb')
    for i, (n, p) in enumerate(items):
        p.save(OUT / f'{n}.png')
        big = p.resize((p.width * scale, p.height * scale), Image.NEAREST)
        sheet.paste(big, ((i % cols) * cw + pad, (i // cols) * rh + pad), big)
    out = HERE.parents[1] / '视频' / '输出' / '渲染' / '帧' / 'photo_pixel_preview.png'
    sheet.save(out)
    return out


if __name__ == '__main__':
    print(preview())
