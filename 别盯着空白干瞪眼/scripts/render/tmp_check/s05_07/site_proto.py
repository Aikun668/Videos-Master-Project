"""镜头 5 页面换皮样稿：B站风 / 淘宝风。只替换 block()，不改 shots/s05_07.py。"""
import sys
sys.path.insert(0, '.')
from PIL import Image, ImageDraw
from shots import s05_07 as m
from core import WHITE, INK, draw_digits

QM, glyph = m.QM, m.glyph
SIZES = {'btn': m.BTN, 'body': m.BODY, 'title': m.TITLE}

# ---------------- B站风：粉色小电视、搜索框、视频封面网格、分区标签
B_PINK, B_BLUE, B_GREY, B_TXT, B_LINE = '#fb7299', '#00aeec', '#f1f2f3', '#9499a0', '#e3e5e7'
COVERS = (('#7ec8f0', '#ffd36b'), ('#ffb3c7', '#8c6bd9'), ('#9be0b4', '#3b6fd8'),
          ('#ffcf9e', '#f04438'), ('#c9b8ff', '#2bb3a3'), ('#a8e6ff', '#fb7299'))


def tv(d, x, y, c):
    d.line([x + 2, y, x + 4, y + 2], fill=c)
    d.line([x + 7, y, x + 5, y + 2], fill=c)
    d.rounded_rectangle([x, y + 2, x + 9, y + 8], 2, outline=c)
    d.point([(x + 3, y + 5), (x + 6, y + 5)], fill=c)


def pills(d, h, qmarks, colors, hot, idle_line):
    for i, (col, on) in enumerate(zip(colors, hot)):
        x0 = 3 + 26 * i
        d.rounded_rectangle([x0, 3, x0 + 21, h - 4], 3, fill=col)
        if i < qmarks:
            glyph(d, QM, x0 + 9, 4, 1, WHITE if on else INK)
        else:
            d.line([x0 + 6, 7, x0 + 15, 7], fill=WHITE if on else idle_line)


def bili(kind, qmarks=0):
    w, h = SIZES[kind]
    part = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(part)
    d.rectangle([0, 0, w - 1, h - 1], fill=WHITE, outline=B_LINE)
    if kind == 'title':
        tv(d, 3, 1, B_PINK)
        d.rounded_rectangle([20, 2, 56, 7], 2, fill=B_GREY)
        d.ellipse([51, 3, 54, 6], outline=B_TXT)
        d.ellipse([60, 2, 65, 7], fill=B_BLUE)
        d.rounded_rectangle([68, 2, 77, 7], 2, fill=B_PINK)
    elif kind == 'body':
        for r in range(2):
            for c in range(3):
                x0, y0 = 2 + 26 * c, 2 + 18 * r
                bg, fg = COVERS[3 * r + c]
                d.rectangle([x0, y0, x0 + 23, y0 + 11], fill=bg)
                d.ellipse([x0 + 4, y0 + 3, x0 + 10, y0 + 9], fill=fg)
                d.polygon([(x0 + 12, y0 + 11), (x0 + 17, y0 + 5), (x0 + 22, y0 + 11)], fill=fg)
                d.rectangle([x0 + 18, y0 + 9, x0 + 23, y0 + 11], fill='#4a4d55')
                d.line([x0, y0 + 14, x0 + 20, y0 + 14], fill='#61666d')
                d.line([x0, y0 + 16, x0 + 11, y0 + 16], fill='#c9ccd0')
    else:
        pills(d, h, qmarks, (B_PINK, B_GREY, B_GREY), (True, False, False), B_TXT)
    return part


# ---------------- 淘宝风：橙色顶栏 + 搜索框、商品网格 + 橙色价格、加购 / 购买按钮
T_OR, T_OR2 = '#ff5000', '#ff9000'
YEN = ('#.#', '.#.', '###', '.#.', '.#.')
PRICES = ('39', '99', '59', '19', '88', '29')


def product(d, k, x0, y0):
    if k == 0:
        d.rectangle([x0 + 7, y0 + 4, x0 + 16, y0 + 9], fill='#f04438')
        d.arc([x0 + 9, y0 + 1, x0 + 14, y0 + 7], 180, 360, fill='#f04438')
    elif k == 1:
        d.polygon([(x0 + 7, y0 + 2), (x0 + 10, y0 + 2), (x0 + 12, y0 + 3), (x0 + 14, y0 + 2), (x0 + 17, y0 + 2),
                   (x0 + 19, y0 + 5), (x0 + 16, y0 + 6), (x0 + 16, y0 + 9), (x0 + 8, y0 + 9), (x0 + 8, y0 + 6),
                   (x0 + 5, y0 + 5)], fill='#3b6fd8')
    elif k == 2:
        d.rectangle([x0 + 11, y0 + 1, x0 + 13, y0 + 3], fill='#2bb3a3')
        d.rounded_rectangle([x0 + 9, y0 + 3, x0 + 15, y0 + 9], 1, fill='#39b36b')
    elif k == 3:
        d.rounded_rectangle([x0 + 9, y0 + 1, x0 + 15, y0 + 9], 1, fill='#18181b')
        d.rectangle([x0 + 10, y0 + 2, x0 + 14, y0 + 7], fill='#9cd4f5')
    elif k == 4:
        d.polygon([(x0 + 5, y0 + 6), (x0 + 11, y0 + 5), (x0 + 14, y0 + 7), (x0 + 19, y0 + 8), (x0 + 19, y0 + 9),
                   (x0 + 5, y0 + 9)], fill='#ffb000')
    else:
        d.rectangle([x0 + 9, y0 + 3, x0 + 14, y0 + 9], fill='#8c6bd9')
        d.arc([x0 + 12, y0 + 4, x0 + 17, y0 + 8], 270, 90, fill='#8c6bd9')


def taobao(kind, qmarks=0):
    w, h = SIZES[kind]
    part = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(part)
    if kind == 'title':
        d.rectangle([0, 0, w - 1, h - 1], fill=T_OR)
        d.rounded_rectangle([2, 2, 9, 7], 2, fill=WHITE)
        d.rectangle([4, 4, 7, 5], fill=T_OR)
        d.rounded_rectangle([13, 2, 77, 7], 2, fill=WHITE)
        d.rounded_rectangle([66, 3, 76, 6], 1, fill=T_OR)
    elif kind == 'body':
        d.rectangle([0, 0, w - 1, h - 1], fill=WHITE, outline='#eeeeee')
        for r in range(2):
            for c in range(3):
                k = 3 * r + c
                x0, y0 = 2 + 26 * c, 2 + 17 * r
                d.rectangle([x0, y0, x0 + 23, y0 + 10], fill='#f5f5f5')
                product(d, k, x0, y0)
                glyph(d, YEN, x0, y0 + 13, 1, T_OR)
                draw_digits(part, PRICES[k], x0 + 4, y0 + 13, T_OR)
                d.line([x0 + 14, y0 + 15, x0 + 22, y0 + 15], fill='#c9c9c9')
    else:
        d.rectangle([0, 0, w - 1, h - 1], fill=WHITE, outline='#eeeeee')
        pills(d, h, qmarks, ('#f2f2f2', T_OR2, T_OR), (False, True, True), '#a6a5ae')
    return part


TS = [15.84, 16.70, 17.90, 18.30]
ROWS = [('bili', bili), ('taobao', taobao)]
W, H = 480, 270
sheet = Image.new('RGB', (len(TS) * W, len(ROWS) * (H + 14)), 'black')
sd = ImageDraw.Draw(sheet)
for j, (name, fn) in enumerate(ROWS):
    m.block = fn
    for i, t in enumerate(TS):
        x, y = i * W, j * (H + 14)
        sheet.paste(m.frame(t).resize((W, H), Image.NEAREST), (x, y + 14))
        sd.text((x + 4, y + 1), f'{name} {t:.2f}', fill='yellow')
    m.frame(16.70).save(f'tmp_check/s05_07/site_{name}_16.70.png')
sheet.save('tmp_check/s05_07/site_proto.png')
print('ok')
