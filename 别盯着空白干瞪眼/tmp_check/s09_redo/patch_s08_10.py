"""把镜头 9/10 的临时侧坐换成已验收的站姿精灵。在项目根目录运行：python tmp_check/s09_redo/patch_s08_10.py"""
import io

p = 'scripts/render/shots/s08_10.py'
s = io.open(p, encoding='utf-8').read()
rep = [
 ('显示器在右，hero 侧坐在左，窗和月亮在左上。', '显示器在右，hero 侧面站在左边的站立桌前打字，窗和月亮在左上。'),
 ('临时素材（TODO 正式素材）：hero_sit_desk = view-right 去掉腿；hero_droop = view-back 头往下沉 2 像素。',
  '人物素材：stand("type") = view-right 换成打字手臂、stand("slump") = 头沉眼皮压（已验收，tmp_check/s09_redo/stand_side.py，\n  TODO 交主窗口收进 sprites）；hero_droop = view-back 头往下沉 2 像素（临时）。'),
 ('SEAT_Y, D_HERO = 220, 140\n', 'D_HERO = 140\nDESK_X, DESK_Y = 156, 226  # 站立桌左沿、桌面（对齐站姿的手）\n'),
 ('''    d.rectangle([106, 176, 110, 222], fill="#39393f")  # 椅背
    d.rectangle([106, 220, 158, 223], fill="#39393f")  # 椅面
    d.rectangle([130, 224, 133, 246], fill="#39393f")
    d.rectangle([116, 246, 148, 248], fill="#39393f")
    d.rectangle([168, 210, 500, 215], fill=DESK)  # 桌面
    d.line([168, 210, 500, 210], fill=DESK_TOP)
    for lx in (174, 490):
        d.rectangle([lx, 216, lx + 4, 248], fill=DESK)
    d.rectangle([178, 206, 214, 209], fill="#39393f")  # 键盘
    d.rectangle([296, 186, 315, 203], fill=INK)  # 显示器支架
    d.rectangle([272, 204, 339, 209], fill=INK)
''',
  '''    d.rectangle([DESK_X, DESK_Y, D_W, DESK_Y + 1], fill=DESK_TOP)  # 站立桌：实心桌柜，没有椅子
    d.rectangle([DESK_X, DESK_Y + 2, D_W, D_FLOOR - 1], fill=DESK, outline=INK)
    d.line([DESK_X + 1, DESK_Y + 2, D_W - 1, DESK_Y + 2], fill="#34467a")
    d.line([DESK_X + 3, DESK_Y + 5, DESK_X + 20, DESK_Y + 5], fill=INK)  # 抽屉缝
    d.rectangle([154, 224, 174, 225], fill="#9aa4c4", outline=INK)  # 键盘（浅色键帽）
    for kx in range(156, 173, 3):
        d.point((kx, 224), fill="#dfe6f7")
    d.rectangle([296, 186, 315, 219], fill=INK)  # 显示器支架（加长落到桌面）
    d.rectangle([272, 220, 339, 225], fill=INK)
'''),
 ('''# ---------------------------------------------------------------- 人物（侧坐，临时素材）
@lru_cache(maxsize=None)
def seated(view_id: str) -> sp.Sprite:
    """侧坐在椅子上（占位：去掉腿，身体底边落在椅面）。

    # TODO 正式素材 hero_sit_desk
    """
    s = sp.view(view_id)
    return sp.Sprite(tuple(c for c in s.cells if c[1] < 24), 24, s.anchor)
''',
  '''# ---------------------------------------------------------------- 人物（侧面站姿打字，已验收）
def _view_grid(view_id: str) -> dict[tuple[int, int], str]:
    rows = sp.ITEMS[view_id]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    x0 = min(x for x, _ in g)
    return {(x - x0, y): ch for (x, y), ch in g.items()}


def _put(g: dict, xs, y: int, ch: str) -> None:
    for x in xs:
        g[(x, y)] = ch


def _arm_type(lift: int) -> dict[tuple[int, int], str]:
    """上臂垂到第 23 行的手肘，前臂第 21 行水平往前，手在 x 19–20；lift=1 手和前臂末端抬 1 像素。"""
    a: dict[tuple[int, int], str] = {}
    for y in (20, 21, 22):
        a[(9, y)] = "#"
        _put(a, (10, 11), y, "b")
    _put(a, range(9, 13), 23, "#")
    _put(a, range(12, 19), 20, "#")
    _put(a, range(12, 19), 21, "b")
    _put(a, range(12, 19), 22, "#")
    _put(a, (19, 20), 20, "#")
    _put(a, (19, 20), 21, "y")
    _put(a, (19, 20), 22, "#")
    a[(21, 21)] = "#"
    if lift:
        a = {(x, y - (lift if x >= 17 else 0)): c for (x, y), c in a.items()}
        _put(a, (17, 18), 22, "#")
    return a


@lru_cache(maxsize=None)
def stand(pose: str = "type", lift: int = 0) -> sp.Sprite:
    """type：view-right 换成打字手臂；slump：头沉 1 行、眼皮压下一半、手臂垂下。脚踩地（ground 27）。"""
    g = _view_grid("view-right")
    if pose == "type":
        for y in range(20, 24):  # 去掉垂着的手臂，用衣服色补平
            for x in (9, 10, 11, 12):
                if (x, y) in g:
                    g[(x, y)] = "b"
        g.update(_arm_type(lift))
    else:
        eyes_top = min(y for (x, y), c in g.items() if c == "w")
        g = {k: ("#" if c == "w" and k[1] == eyes_top else c) for k, c in g.items()}
        g = {(x, y + (1 if y <= 18 else 0)): c for (x, y), c in sorted(g.items(), key=lambda kv: kv[0][1])}
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, 27, 12.0)
'''),
 ('''    if FLIP1 - 1e-6 <= t < FLIP2 - 1e-6:
        spr = seated("view-left")  # 跟着翻牌先看左
    else:
        spr = seated("view-right")  # 平时面向屏幕；第二次翻牌看右
    x = D_HERO - progress(t, LEAN0, LEAN1, "out")  # 「最后」往后靠 1 像素''',
  '''    spr = stand("slump") if t >= LEAN0 - 1e-6 else stand("type")  # 「最后」停手泄气
    x = D_HERO - progress(t, LEAN0, LEAN1, "out")  # 同时往后退 1 像素'''),
 ('    draw_hero(img, spr, round(x), SEAT_Y, 2, shadow=None)\n    dusk', '    draw_hero(img, spr, round(x), D_FLOOR, 2, shadow=None)\n    dusk'),
 ('''    view = "view-right"
    for k, f in enumerate(SWAP9):  # 跟着每次互换转头，左右交替，最后一次回到右
        if f - 1e-6 <= t < HOLD1 + 1e-6:
            view = "view-left" if k % 2 == 0 else "view-right"
    if t >= HOLD0:
        view = "view-right"
    s = seated(view)
''',
  '''    left = False
    for k, f in enumerate(SWAP9):  # 跟着每次互换转头，左右交替，最后一次回到右
        if f - 1e-6 <= t < HOLD1 + 1e-6:
            left = k % 2 == 0
    if t >= HOLD0:
        left = False
    if left:
        s = sp.view("view-left")
    else:  # 打字：两拍每 0.1 秒交替，到最高点停手
        s = stand("type", int((t - T_CUT9) / 0.1) % 2 if t < PEAK - 1e-6 else 0)
'''),
 ('    return s, D_HERO + track(LEAN9, t), SEAT_Y + bob', '    return s, D_HERO + 0.25 * track(LEAN9, t), D_FLOOR + bob  # 站着只凑近 2 像素，前探靠头'),
 ('hx, hy = round(x) - 10 + osc, 178', 'hx, hy = round(x) - 10 + osc, 186'),
 ('176 + fall + 4 * j', '184 + fall + 4 * j'),
 ('10 * k, 196 - 2 * j', '10 * k, 204 - 2 * j'),
]
for o, n in rep:
    assert s.count(o) == 1, o[:70]
    s = s.replace(o, n)
assert s.count('d.line([round(x) - 6, 200, hx, hy + 3]') == 2
s = s.replace('d.line([round(x) - 6, 200, hx, hy + 3]', 'd.line([round(x) - 6, 208, hx, hy + 3]')
assert 'seated(' not in s and 'SEAT_Y' not in s
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched')
