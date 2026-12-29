"""镜头1-3 专属音效：纯 numpy 合成（无外部采样），复用 score.py 的 noise/taper/filt/instrument 等基础函数。
通用构件 transient/chirp/paper/combine/keyclick/shhh 改编自旧项目 scripts/fx.py 的同名函数（同样的合成手法），
这里只重新设计本次需要的 6 个新音色：
  sfx_keyboard_type   参考 fx.py 的 key/keyclick
  sfx_bubble_pop_calm 参考 fx.py 的 pop
  sfx_bubble_pop_angry 参考 hit 的变体，加了一点软削波做“破音感”
  sfx_slam (3级)       参考 hit/thump/boom，强度递增
  sfx_sigh             参考 air/puff/hiss，尾音下沉（另有一个极短的反向版本，表示憋气）
  amb_room              参考 mix.py atmosphere() 里 kind='室内' 的环境床
"""
from score import *
import json as _json

TWO = 2 * math.pi


def transient(pitch=220, d=.16, noiseAmp=.5, ringtime=.04):
    t = tspan(d)
    y = noise(d, 415, 5600) * np.exp(-t * 150) * noiseAmp
    for j, r in enumerate((1, 1.71, 2.22, 3.3)):
        y += np.sin(TWO * t * pitch * r) * (.4 / (1 + j)) * np.exp(-t * (1 + .8 * j) / ringtime)
    return taper(y, .00058, .014)


def chirp(a, b, d, colour=.1, attack=.004, release=.14):
    t = tspan(d)
    pitch = a * (b / a) ** (t / d)
    phase = np.cumsum(pitch, dtype='d') * TWO / sr
    y = np.sin(phase + .13 * np.sin(phase * 2)) + .19 * np.sin(phase * 2 + .1) + colour * noise(d, 420, 4100)
    return taper(y * np.exp(-t / release), attack, d * .21)


def paper(d=.1, sharpness=1):
    t = tspan(d)
    y = noise(d, 760, 6700) * .66
    a = np.zeros(len(t), dtype='f')
    for j in range(int(d * 135)):
        k = round(rng.uniform(0, d) * sr)
        m = min(len(a) - k, int(rng.integers(120, 900)))
        if m > 0:
            a[k:k + m] += np.hanning(m) * rng.uniform(.21, 1.0)
    return taper((.14 + a) * y * (np.sin(t * np.pi / d).clip(0, 1) ** .63) * sharpness, .005, .018)


def combine(*layers):
    z = np.zeros(max(round(sr * a) + len(x) for a, x, v in layers), dtype='f')
    for a, x, v in layers:
        i = round(sr * a)
        z[i:i + len(x)] += norm(x, v)
    return norm(taper(z, .00085, .009))


def keyclick(p=1, big=False):
    return combine((0, transient(335 * p, .088, 1.1, .018), -.7),
                   (.006, transient(185 * p, .091, .38, .021), -2 if big else -7),
                   (.053, transient(520 * p, .081, 1.22, .012), -4))


# ---- 本次新增的 6 个音色 ----

def sfx_keyboard_type(p=1.0):
    return keyclick(p)


def sfx_bubble_pop_calm():
    return combine((0, chirp(433, 182, .105, .046, .002, .125), -1), (.009, transient(441, .102, .73, .024), -5))


def sfx_bubble_pop_angry():
    d = .13
    x = .8 * chirp(650, 260, d, .12, .002, .065)
    x = x[:round(sr * d)]
    tr = transient(580, .09, 1.4, .014)
    L = max(len(x), len(tr))
    z = np.zeros(L, dtype='f')
    z[:len(x)] += x
    z[:len(tr)] += tr * .9
    z = np.tanh(z * 2.3)  # 轻微软削波，做出“略带破音”的尖锐感
    return taper(norm(z), .0008, .03)


def sfx_slam(level=1):
    pitch = {1: 150, 2: 140, 3: 128}[level]
    namp = {1: .42, 2: .5, 3: .62}[level]
    ring = {1: .055, 2: .062, 3: .07}[level]
    d = {1: .19, 2: .2, 3: .22}[level]
    return combine((0, transient(pitch, d, namp, ring), 0),
                   (.006, chirp(pitch - 20, 45, d * 1.1, .22, .004, .07), -1),
                   (.02, paper(.1), -9 - level))


def sfx_sigh(d=1.0, reverse=False):
    t = tspan(d)
    early = filt(rng.standard_normal(round(sr * d), dtype='f'), 500, 3200)
    late = filt(rng.standard_normal(round(sr * d), dtype='f'), 200, 1400)
    cross = np.clip(t / max(d, 1e-6), 0, 1) ** 1.3
    x = early * (1 - cross) + late * cross
    if reverse:
        env = np.exp(-(d - t) * 2.4) * (1 - np.exp(-t * 60))  # 吸气/憋气：起音快、几乎不衰减到停住
    else:
        env = np.exp(-t * 1.6) * (1 - np.exp(-t * 40))  # 呼气：尾音下沉
    x = norm(x * env)
    return taper(x, .03 if reverse else .05, .3 if reverse else .55)


def amb_room(d):
    t = tspan(d)
    cols = []
    for _ in [0, 1]:
        x = noise(d, 170, 1300) + .37 * noise(d, 600, 2300) + .044 * np.sin(TWO * 98 * t)
        cols.append(taper(x, .5, .5))
    return np.stack(cols, axis=1)


def build():
    fx = blank()
    events = []

    def insert(at, x, vol, pan, name):
        put(fx, at, x, vol, pan)
        events.append(dict(event=name, time=round(at, 4), frame=round(at * 30), peak_db=vol))

    # 镜头1：打字声 0.08-2.00s（轻微随机间隔，颗粒分明）
    tclk = 0.08
    while tclk < 2.00:
        insert(tclk, sfx_keyboard_type(rng.uniform(.85, 1.1)), -31 - rng.random() * 2.5, -.12, '键帽')
        tclk += rng.uniform(.1, .16)
    # 念头气泡
    insert(1.76, sfx_bubble_pop_calm(), -18, .1, 'sfx_bubble_pop_calm')
    # 绷紧到最大：极短“憋气”
    insert(4.20, sfx_sigh(.22, reverse=True), -19, 0, 'sfx_sigh_tense(憋气)')

    # 镜头2：三连甩手
    insert(5.24, sfx_slam(1), -8, -.05, 'sfx_slam_1')
    insert(5.24, sfx_bubble_pop_angry(), -10, .08, 'sfx_bubble_pop_angry_1')
    insert(7.16, sfx_slam(2), -7.5, -.03, 'sfx_slam_2')
    insert(8.12 - 1 / 30, sfx_slam(3), -6, 0, 'sfx_slam_3(提前1帧)')

    # 镜头3：疲惫呼气
    insert(10.12, sfx_sigh(1.1, reverse=False), -20, 0, 'sfx_sigh_slump')

    bed = amb_room(length)
    fx[:, 0] += norm(bed[:, 0], -45)
    fx[:, 1] += norm(bed[:, 1], -45)

    save('镜头1-3_音效环境', filt(fx, 46, 10200))
    (root / '分镜/音效实录_镜头1-3.json').write_text(_json.dumps(sorted(events, key=lambda e: e['time']), ensure_ascii=False, indent=1), encoding='utf8')
    print(len(events), '个音效事件已写入', flush=True)


if __name__ == '__main__':
    build()
