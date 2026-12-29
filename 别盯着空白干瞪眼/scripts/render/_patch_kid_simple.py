from pathlib import Path

p = Path('shots/s23_25.py')
s = p.read_text(encoding='utf-8')

old = '''# 2026-12-18 用户：「别人塞不给你」不要机器人插 U 盘。改成旁边突然冒出素材库的 Kid（你家娃）：
# 「判」噗一下冒出来，手里捏着金色 U 盘 →「别人」走两步 →「塞」跳到主角头边，把 U 盘往头顶按 →
# 「不」插不进：头顶弹 ✗、冒火花，Kid 连人带 U 盘被弹开，噗一下一起消失。
KID_DIR = sp.ASSET_JSON.parents[1] / "kid"
KID_S = HERO_S
KID_W, KID_H = 24 * KID_S, 23 * KID_S
KID_SKIN = "#ffe078"
KID_ARM = ((36, 32), (42, 38))  # 镜像成朝右以后的图内坐标：肩 → 手（短手，不伸长）
KID_USB = (47, 39)  # U 盘中心（图内坐标），手捏在 U 盘左边
KID_GROUND_Y = A_FEET - KID_H  # 站在地上时图的上沿
KID_X0, KID_X1 = 136, 168  # 「判」冒出来的位置 →「别人」走到这里（图左上角 x）
USB_PUSH = (227, A_FEET - HEAD_TOP_OFF + 2)  # 从头的左上侧往里插：插头尖碰到头发，Kid 不挡合伞那幅画
KID_PUSH = (USB_PUSH[0] - KID_USB[0], USB_PUSH[1] - KID_USB[1])
KID_NEAR = (KID_PUSH[0] - 14, KID_PUSH[1] - 10)
KID_KNOCK = (-34, -16)  # 被弹开的位移
T_WALK0, T_HOP = T_PAN + 0.24, 86.96  # 走两步、起跳
T_VANISH = T_BU - BOUNCE_LEAD + 0.24  # 弹开后噗一下消失
PUFF_DUR = 0.24


@lru_cache(maxsize=None)
def _kid(name: str) -> Image.Image:
    """Kid 素材（原图朝左，镜像成朝右），2 倍最近邻放大。"""
    im = Image.open(KID_DIR / f"{name}_24x23.png").convert("RGBA")
    return ImageOps.mirror(im).resize((KID_W, KID_H), Image.NEAREST)


def _kid_state(t: float) -> tuple[str, float, float] | None:
    """Kid 的 (帧名, 图左上角 x, 图左上角 y)；None = 不在画面里。"""
    t_off = T_BU - BOUNCE_LEAD
    if t < T_PAN or t >= T_VANISH:
        return None
    if t < T_WALK0:  # 刚冒出来，轻轻一弹
        return "left", KID_X0, KID_GROUND_Y - (4 if t < T_PAN + 2 / FPS else 0)
    if t < T_HOP - 0.04:
        k = progress(t, T_WALK0, T_HOP - 0.04)
        return f"walk_left_{int((t - T_WALK0) / 0.1) % 4}", lerp(KID_X0, KID_X1, k), KID_GROUND_Y
    if t < T_HOP:
        return "left", KID_X1, KID_GROUND_Y
    if t < T_HAND_TOUCH:  # 跳起来
        k = ease_out(progress(t, T_HOP, T_HAND_TOUCH))
        return "left", lerp(KID_X1, KID_NEAR[0], k), lerp(KID_GROUND_Y, KID_NEAR[1], k)
    if t < T_SAI:
        k = ease_in(progress(t, T_HAND_TOUCH, T_SAI))
        return "left", lerp(KID_NEAR[0], KID_PUSH[0], k), lerp(KID_NEAR[1], KID_PUSH[1], k)
    if t < t_off:  # 硬往里按：一顶一顶
        j = round((t - T_SAI) * FPS) % 2
        return "left", KID_PUSH[0] + j, KID_PUSH[1] + j
    k = ease_out(progress(t, t_off, T_VANISH))  # 被弹开
    return "left", KID_PUSH[0] + KID_KNOCK[0] * k, KID_PUSH[1] + KID_KNOCK[1] * k


def _lens_free(t: float) -> tuple[float, float, float] | None:
    """被塞的那只金色 U 盘：(cx, cy, 旋转角)。一直捏在 Kid 手里，被弹开时晃一下，跟 Kid 一起消失。"""
    st = _kid_state(t)
    if st is None:
        return None
    _, x0, y0 = st
    t_off = T_BU - BOUNCE_LEAD
    ang = 30.0 * math.sin(2 * math.pi * progress(t, t_off, T_VANISH)) if t >= t_off else 0.0
    return x0 + KID_USB[0], y0 + KID_USB[1], ang


def _puff(d: ImageDraw.ImageDraw, cx: float, cy: float, t: float, t0: float) -> None:
    """噗：一圈白烟团往外散、变小。"""
    k = (t - t0) / PUFF_DUR
    if not 0 <= k < 1:
        return
    if k < 0.4:
        s = round(14 * (1 - k / 0.4))
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=WHITE)
    r = 6 + 18 * ease_out(k)
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        x, y = cx + r * math.cos(a), cy + 0.8 * r * math.sin(a)
        s = round(7 * (1 - k)) + 2
        d.ellipse([x - s, y - s, x + s, y + s], fill=WHITE, outline=FADED_LIGHT)


def _draw_kid(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    st = _kid_state(t)
    if st is not None:
        name, x0, y0 = st
        x0, y0 = round(x0), round(y0)
        if y0 >= KID_GROUND_Y - 1:
            d.rectangle([x0 + 10, A_FEET, x0 + 36, A_FEET + 1], fill="#c2a978")  # 接地影
        paste(img, _kid(name), x0, y0)
        (sx, sy), (hx, hy) = KID_ARM
        for w, c in ((4, INK), (2, KID_SKIN)):
            d.line([(x0 + sx, y0 + sy), (x0 + hx, y0 + hy)], fill=c, width=w)
        d.rectangle([x0 + hx - 2, y0 + hy - 2, x0 + hx + 1, y0 + hy + 1], fill=KID_SKIN, outline=INK)
    _puff(d, KID_X0 + 18, KID_GROUND_Y + 24, t, T_PAN)
    _puff(d, KID_PUSH[0] + KID_KNOCK[0] + 18, KID_PUSH[1] + KID_KNOCK[1] + 24, t, T_VANISH)'''

new = '''# 2026-12-20 用户：之前 Kid 走两步、跳起来、被弹飞出老远，太夸张了。改成最简单的版本：
# Kid 噗一下出现在主角旁边，全程不挪位置，只有手和 U 盘往主角头上探一下 →「塞」碰到头 →
# 「不」插不进：头顶弹 ✗、冒火花，U 盘连手往回缩一点点（不飞走），Kid 和 U 盘一起噗一下消失。
KID_DIR = sp.ASSET_JSON.parents[1] / "kid"
KID_S = HERO_S
KID_W, KID_H = 24 * KID_S, 23 * KID_S
KID_SKIN = "#ffe078"
KID_GROUND_Y = A_FEET - KID_H  # Kid 全程站在这里，不挪位置
KID_X = 188  # 图左上角 x：紧挨着主角左边，不挡合伞那幅画
KID_ARM_REST = (36, 32)  # 手贴在身前（图内坐标）
USB_PUSH = (227, A_FEET - HEAD_TOP_OFF + 2)  # 头的左上侧：插头尖碰到头发
KID_USB = (47, 39)  # U 盘相对手的偏移（图内坐标系），手捏在 U 盘左边
ARM_TOUCH = (USB_PUSH[0] - KID_X - (KID_USB[0] - KID_ARM_REST[0] - 6),
             USB_PUSH[1] - KID_GROUND_Y - (KID_USB[1] - KID_ARM_REST[1] - 6))
KID_RECOIL = (-6, -8)  # 弹开：手和 U 盘往回缩一点点，不飞走
T_VANISH = T_BU - BOUNCE_LEAD + 0.24  # 弹开后噗一下消失
PUFF_DUR = 0.24


@lru_cache(maxsize=1)
def _kid() -> Image.Image:
    """Kid 素材（原图朝左，镜像成朝右，面朝主角），2 倍最近邻放大。"""
    im = Image.open(KID_DIR / "left_24x23.png").convert("RGBA")
    return ImageOps.mirror(im).resize((KID_W, KID_H), Image.NEAREST)


def _kid_hand(t: float) -> tuple[float, float] | None:
    """手（和 U 盘）相对 Kid 图左上角的偏移；None = Kid 不在画面里。"""
    if t < T_PAN or t >= T_VANISH:
        return None
    t_off = T_BU - BOUNCE_LEAD
    if t < T_HAND_TOUCH:  # 手贴在身前，没动
        return KID_ARM_REST
    if t < T_SAI:  # 往头上探
        k = ease_out(progress(t, T_HAND_TOUCH, T_SAI))
        return lerp(KID_ARM_REST[0], ARM_TOUCH[0], k), lerp(KID_ARM_REST[1], ARM_TOUCH[1], k)
    if t < t_off:  # 硬往里按：一顶一顶
        j = round((t - T_SAI) * FPS) % 2
        return ARM_TOUCH[0], ARM_TOUCH[1] + j
    k = ease_out(progress(t, t_off, T_VANISH))  # 弹开：缩回一点点，不飞走
    return ARM_TOUCH[0] + KID_RECOIL[0] * k, ARM_TOUCH[1] + KID_RECOIL[1] * k


def _lens_free(t: float) -> tuple[float, float, float] | None:
    """被塞的那只金色 U 盘：(cx, cy, 旋转角)。一直捏在 Kid 手里，被弹开时晃一下。"""
    hand = _kid_hand(t)
    if hand is None:
        return None
    t_off = T_BU - BOUNCE_LEAD
    ang = 20.0 * math.sin(2 * math.pi * progress(t, t_off, T_VANISH)) if t >= t_off else 0.0
    cx = KID_X + hand[0] + (KID_USB[0] - KID_ARM_REST[0])
    cy = KID_GROUND_Y + hand[1] + (KID_USB[1] - KID_ARM_REST[1])
    return cx, cy, ang


def _puff(d: ImageDraw.ImageDraw, cx: float, cy: float, t: float, t0: float) -> None:
    """噗：一圈白烟团往外散、变小。"""
    k = (t - t0) / PUFF_DUR
    if not 0 <= k < 1:
        return
    if k < 0.4:
        s = round(14 * (1 - k / 0.4))
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=WHITE)
    r = 6 + 18 * ease_out(k)
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        x, y = cx + r * math.cos(a), cy + 0.8 * r * math.sin(a)
        s = round(7 * (1 - k)) + 2
        d.ellipse([x - s, y - s, x + s, y + s], fill=WHITE, outline=FADED_LIGHT)


def _draw_kid(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    hand = _kid_hand(t)
    x0, y0 = KID_X, KID_GROUND_Y
    if hand is not None:
        d.rectangle([x0 + 10, A_FEET, x0 + 36, A_FEET + 1], fill="#c2a978")  # 接地影：Kid 站着不挪位置
        paste(img, _kid(), x0, y0)
        hx, hy = x0 + hand[0], y0 + hand[1]
        sx, sy = x0 + KID_ARM_REST[0] - 2, y0 + KID_ARM_REST[1] + 4  # 肩：身前固定一点
        for w, c in ((4, INK), (2, KID_SKIN)):
            d.line([(sx, sy), (round(hx), round(hy))], fill=c, width=w)
        d.rectangle([round(hx) - 2, round(hy) - 2, round(hx) + 1, round(hy) + 1], fill=KID_SKIN, outline=INK)
    cx, cy = x0 + 18, y0 + 24
    _puff(d, cx, cy, t, T_PAN)
    _puff(d, cx, cy, t, T_VANISH)'''

assert s.count(old) == 1, "anchor not found or not unique"
s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('PATCH_OK')
