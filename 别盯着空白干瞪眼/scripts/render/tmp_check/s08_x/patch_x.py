"""镜头 8：红叉改成停稳后两笔画上；路牌图标换成镜头 5–7 的样子。然后出检查图。在 scripts/render 下运行。"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, '.')
p = Path('shots/s08_10.py')
shutil.copy(p, 'tmp_check/s08_10_画叉前.py')
s = p.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


rep('import sprites as sp', 'import sprites as sp\nfrom shots import s05_07 as s57  # 只读借用：路牌图标用镜头 5–7 的小电视和配色（记在接头状态.md）')
rep('  「每」「条」「路」：镜头 2.4 倍近景，依次甩到三块路牌，红叉砸下 → 路牌晃、扬灰、画面小震。',
    '  「每」「条」「路」：镜头 2.4 倍近景，依次停到三块路牌；牌面先是干净的，当场两笔画上红叉（第一笔画完 = 字起点），\n'
    '  画完路牌晃、扬灰、小震，镜头再甩下一块。牌面图标 = 镜头 5–7 的三条路：B站页面 / 服务器 / 蓝灰线团。')
rep('STAMP_T = tuple(snap(x) for x in (T_MEI, T_TIAO, T_LU))  # 红叉落定的帧',
    'STAMP_T = tuple(snap(x) for x in (T_MEI, T_TIAO, T_LU))  # 红叉第一笔画完的帧 = 字起点\n'
    'STROKE = 2 * ONE  # 每一笔 2 帧画完\n'
    'X_ARRIVE = tuple(x - STROKE for x in STAMP_T)  # 镜头停到这块牌子、牌面还干净的帧\n'
    'X_DONE = tuple(x + STROKE for x in STAMP_T)  # 第二笔画完')
rep('SIGN_HW, SIGN_HH = 17, 12', 'SIGN_HW, SIGN_HH = 20, 14')
rep('''    Key(SPAN[0], 120, 104, 2.4),  # 近景：第一块路牌
    Key(STAMP_T[0] + 2 * ONE, 120, 104, 2.4),
    Key(STAMP_T[1], 260, 98, 2.4, "out"),  # 甩到第二块
    Key(STAMP_T[1] + 2 * ONE, 260, 98, 2.4),
    Key(STAMP_T[2], 400, 104, 2.4, "out"),  # 甩到第三块
    Key(STAMP_T[2] + 4 * ONE, 400, 104, 2.3),
''', '''    Key(SPAN[0], 120, 104, 2.4),  # 近景：第一块路牌，牌面干净
    Key(X_DONE[0], 120, 104, 2.4),  # 叉画完才走
    Key(X_ARRIVE[1], 260, 98, 2.4, "out"),  # 甩到第二块
    Key(X_DONE[1], 260, 98, 2.4),
    Key(X_ARRIVE[2], 400, 104, 2.4, "out"),  # 甩到第三块
    Key(X_DONE[2] + 2 * ONE, 400, 104, 2.3),
''')
rep('    shake=tuple((s, STAMP_SHAKE) for s in STAMP_T) + ((CUO, SHAKE_HIT),),',
    '    shake=tuple((s, STAMP_SHAKE) for s in X_DONE) + ((CUO, SHAKE_HIT),),')

ICON = '''def draw_sign_icon(d: ImageDraw.ImageDraw, cx: int, cy: int, kind: str) -> None:
    """牌面图标 = 镜头 5–7 三条路的样子：B站页面 / 服务器 / 线团。"""
    if kind == "page":  # 镜头 5 的 B站首页：小电视 + 搜索框 + 两排视频封面
        x0, y0 = cx - 14, cy - 10
        d.rectangle([x0, y0, x0 + 28, y0 + 20], fill=WHITE, outline=s57.B_LINE)
        s57.draw_tv(d, x0 + 2, y0 + 1, s57.B_PINK)
        d.rectangle([x0 + 14, y0 + 4, x0 + 26, y0 + 6], fill=s57.B_GREY)
        for r in range(2):
            for c in range(3):
                bg, fg = s57.COVERS[3 * r + c]
                bx, by = x0 + 2 + 9 * c, y0 + 11 + 5 * r
                d.rectangle([bx, by, bx + 7, by + 3], fill=bg)
                d.rectangle([bx + 1, by + 1, bx + 2, by + 2], fill=fg)
    elif kind == "server":  # 镜头 6 的服务器：深色机箱 + 一列绿灯
        x0, y0 = cx - 7, cy - 11
        d.rectangle([x0, y0, x0 + 14, y0 + 22], fill="#2f3240", outline=INK)
        d.rectangle([x0 + 1, y0 + 1, x0 + 13, y0 + 2], fill="#4a4f62")
        for j in range(3):
            d.line([x0 + 2, y0 + 5 + 3 * j, x0 + 8, y0 + 5 + 3 * j], fill="#5b6072")
            d.rectangle([x0 + 10, y0 + 5 + 4 * j, x0 + 11, y0 + 6 + 4 * j], fill=s57.GREEN)
    else:  # 镜头 7 的线团：蓝灰两色线缠在一起
        for i in range(5):
            rx, ry = 12 - (i % 3), 4 + (i % 2)
            yy = cy - 6 + 3 * i
            a0 = 170 + 25 * i
            d.arc([cx - rx, yy - ry, cx + rx, yy + ry], a0, a0 + 300,
                  fill=s57.LINE_BLUE if i % 2 else s57.LINE_GREY)


'''
a = s.index('def draw_sign_icon(')
b = s.index('@lru_cache(maxsize=1)\ndef crossroads_world')
s = s[:a] + ICON + s[b:]

SIGNS_FN = '''def draw_stroke(d: ImageDraw.ImageDraw, a: tuple[float, float], b: tuple[float, float], p: float,
                color: str) -> None:
    if p <= 0:
        return
    x, y = lerp(a[0], b[0], p), lerp(a[1], b[1], p)
    d.line([round(a[0]), round(a[1]), round(x), round(y)], fill=color, width=3)


def draw_x(d: ImageDraw.ImageDraw, cx: int, cy: int, p1: float, p2: float, color: str) -> None:
    """两笔画叉：先左上→右下，再右上→左下。p1 / p2 = 这一笔画了多少（0–1）。"""
    hw, hh = 15, 10
    draw_stroke(d, (cx - hw, cy - hh), (cx + hw, cy + hh), p1, color)
    draw_stroke(d, (cx + hw, cy - hh), (cx - hw, cy + hh), p2, color)


def draw_signs(img: Image.Image, t: float) -> None:
    """三块路牌：镜头停稳时牌面干净，当场两笔画上红叉；画完牌子晃、四角扬灰；「错」红叉闪金 2 帧。"""
    d = ImageDraw.Draw(img)
    flash = CUO - 1e-6 <= t < CUO + 2 * ONE - 1e-6
    for (cx, cy, kind), land, done in zip(SIGNS, STAMP_T, X_DONE):
        k = frame_index(t, done)
        dx = WOBBLE[k] if 0 <= k < len(WOBBLE) else 0
        dy = 1 if k == 0 else 0  # 画完那一帧往下压 1 像素
        x, y = cx + dx, cy + dy
        d.rectangle([x - SIGN_HW, y - SIGN_HH, x + SIGN_HW, y + SIGN_HH], fill=INK)
        d.rectangle([x - SIGN_HW + 2, y - SIGN_HH + 2, x + SIGN_HW - 2, y + SIGN_HH - 2], fill=WHITE)
        draw_sign_icon(d, x, y, kind)
        age = t - done
        if 0 <= age < 0.30:  # 扬灰：四个角各冒一团，往外飘、变小
            e = ease_out(age / 0.30)
            r = round(3 * (1 - age / 0.30))
            if r > 0:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        px = cx + sx * (SIGN_HW + 2 + 8 * e)
                        py = cy + sy * (SIGN_HH - 2) - 4 * e
                        d.ellipse([px - r, py - r, px + r, py + r], fill=GREY_MID)
        p1 = progress(t, land - STROKE, land, "out")
        p2 = progress(t, land, done, "out")
        draw_x(d, x, y, p1, p2, GOLD if flash else RED)


'''
a = s.index('def draw_x(')
b = s.index('def crossroads_hero(')
s = s[:a] + SIGNS_FN + s[b:]

rep('''    *(Cue(s - 4 * ONE, "sfx_whoosh_in", -24) for s in STAMP_T[1:]),  # 镜头甩向下一块路牌
    *(Cue(s - ONE, "sfx_stamp", g) for s, g in zip(STAMP_T, (-20, -18, -16))),  # 「每」「条」「路」逐渐加重
    *(Cue(s, "sfx_dust", -26) for s in STAMP_T),
''', '''    *(Cue(x + ONE, "sfx_whoosh_in", -24) for x in X_DONE[:2]),  # 叉画完，镜头甩向下一块路牌
    *(Cue(x - STROKE, "sfx_pen", -20) for x in STAMP_T),  # 第一笔
    *(Cue(x, "sfx_pen", -20, pitch=1.1) for x in STAMP_T),  # 第二笔
    *(Cue(x - ONE, "sfx_stamp", g) for x, g in zip(X_DONE, (-22, -20, -18))),  # 画完一按，「每」「条」「路」逐渐加重
    *(Cue(x, "sfx_dust", -26) for x in X_DONE),
''')
p.write_text(s, encoding='utf-8')
print('patched')

# ---------------------------------------------------------------- 检查图
from PIL import Image, ImageDraw  # noqa: E402
import audio  # noqa: E402
from shots import s08_10 as m  # noqa: E402

print('未知音色:', sorted({c.sfx for c in m.CUES if c.sfx not in audio.SFX}))
print('ARRIVE', [round(x * 30) for x in m.X_ARRIVE], 'LAND', [round(x * 30) for x in m.STAMP_T],
      'DONE', [round(x * 30) for x in m.X_DONE])
TS = [f / 30 for f in range(780, 801)] + [27.20, 27.70, 28.50]
W, H, cols = 480, 270, 6
sheet = Image.new('RGB', (cols * W, 4 * (H + 14)), 'black')
sd = ImageDraw.Draw(sheet)
for i, t in enumerate(TS):
    x, y = (i % cols) * W, (i // cols) * (H + 14)
    sheet.paste(m.frame(t).resize((W, H), Image.NEAREST), (x, y + 14))
    sd.text((x + 4, y + 1), f'{t:.3f} f{round(t * 30)}', fill='yellow')
sheet.save('tmp_check/s08_x/x_sheet.png')
w = m.crossroads_world().copy()
m.draw_signs(w, 26.2)
w.crop((90, 74, 430, 126)).resize((340 * 5, 52 * 5), Image.NEAREST).save('tmp_check/s08_x/icons_zoom.png')
print('ok')
