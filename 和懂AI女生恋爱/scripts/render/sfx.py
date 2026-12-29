# -*- coding: utf-8 -*-
"""8-bit 音效与 BGM：全部用方波、三角波、噪声程序合成，不依赖外部素材。

音效 ID 与分镜文档「全片音效总表」一致。每个函数返回峰值约 1.0 的单声道 float64，
音量由 cues.py 里的层级决定。
"""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


# ---------------------------------------------------------------- 振荡器
def _n(dur: float) -> int:
    return max(1, int(dur * SR))


def _phase(freq, dur: float) -> np.ndarray:
    f = np.broadcast_to(np.asarray(freq, np.float64), (_n(dur),))
    return np.cumsum(f) / SR


def square(freq, dur: float, duty: float = 0.5) -> np.ndarray:
    return np.where((_phase(freq, dur) % 1.0) < duty, 1.0, -1.0)


def triangle(freq, dur: float) -> np.ndarray:
    return 4 * np.abs((_phase(freq, dur) % 1.0) - 0.5) - 1


def noise(dur: float, rate: float = 8000, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n, step = _n(dur), max(1, int(SR / rate))
    return np.repeat(rng.uniform(-1, 1, n // step + 2), step)[:n]


def env(n: int, attack: float = 0.003, decay: float | None = None, hold: float = 0.0) -> np.ndarray:
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    if decay is None:
        return a
    return a * np.where(t < attack + hold, 1.0, np.exp(-(t - attack - hold) / decay))


def fade(x: np.ndarray, fin: float = 0.01, fout: float = 0.01) -> np.ndarray:
    n = len(x)
    g = np.ones(n)
    a, b = min(n, _n(fin)), min(n, _n(fout))
    g[:a] *= np.linspace(0, 1, a)
    g[n - b:] *= np.linspace(1, 0, b)
    return x * g


def slide(f0: float, f1: float, dur: float, curve: float = 1.0) -> np.ndarray:
    p = np.linspace(0, 1, _n(dur)) ** curve
    return f0 * (f1 / f0) ** p


def lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    return sosfilt(butter(4, cutoff, "low", fs=SR, output="sos"), x)


def highpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    return sosfilt(butter(2, cutoff, "high", fs=SR, output="sos"), x)


def norm(x: np.ndarray) -> np.ndarray:
    p = np.max(np.abs(x))
    return x / p if p > 0 else x


def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


# ---------------------------------------------------------------- 音效
def sfx_step() -> np.ndarray:
    """8-bit 短脚步「嗒」。"""
    d = 0.045
    x = noise(d, 4500, 7) * env(_n(d), 0.001, 0.012) + 0.5 * triangle(140, d) * env(_n(d), 0.001, 0.015)
    return norm(x)


def sfx_pop_heart() -> np.ndarray:
    """上扬「啵」：方波快速上滑 + 一个高音尾巴。"""
    d1, d2 = 0.07, 0.12
    a = square(slide(420, 1100, d1, 0.6), d1, 0.25) * env(_n(d1), 0.002, 0.05)
    b = square(midi(88), d2, 0.25) * env(_n(d2), 0.002, 0.05)
    return norm(np.concatenate([a, 0.6 * b]))


def sfx_badge_ding(k: int) -> np.ndarray:
    """「叮」，k=0..3 依次升高（C 大调琶音 C6 E6 G6 C7）。"""
    f = midi((84, 88, 91, 96)[k])
    d = 0.22
    x = square(f, d, 0.125) * env(_n(d), 0.001, 0.07) + 0.35 * square(f * 2, d, 0.5) * env(_n(d), 0.001, 0.03)
    return norm(x)


def sfx_boing() -> np.ndarray:
    """弹簧「嘣」：低频方波带颤音上滑。"""
    d = 0.32
    t = np.arange(_n(d)) / SR
    f = slide(110, 520, d, 0.5) * (1 + 0.12 * np.sin(2 * np.pi * 28 * t))
    return norm(square(f, d, 0.5) * env(_n(d), 0.003, 0.12))


def sfx_beam_whoosh() -> np.ndarray:
    """光柱下落「咻」：0.08 秒噪声下扫。"""
    d = 0.08
    x = noise(d, 9000, 11) * np.linspace(0.3, 1, _n(d)) + 0.5 * square(slide(1600, 400, d), d, 0.125)
    return norm(x * env(_n(d), 0.002))


def sfx_beam_hum() -> np.ndarray:
    """光柱触地「嗡」：低音方波 + 和声，带一个击打瞬态，慢慢消散。"""
    d = 1.0
    hum = (square(midi(48), d, 0.5) + 0.6 * square(midi(55), d, 0.5) + 0.4 * triangle(midi(72), d))
    hit = noise(0.06, 3000, 5) * env(_n(0.06), 0.001, 0.02)
    x = hum * env(_n(d), 0.004, 0.35)
    x[:len(hit)] += 1.2 * hit
    return norm(lowpass(x, 3500))


def sfx_clap() -> np.ndarray:
    """清脆击掌：两层很短的噪声。"""
    d = 0.09
    x = highpass(noise(d, 16000, 21), 900) * env(_n(d), 0.0005, 0.018)
    return norm(x)


def sfx_wipe() -> np.ndarray:
    """分屏切换「唰」：短促上扫。"""
    d = 0.14
    x = highpass(noise(d, 12000, 31), 1500) * np.sin(np.linspace(0, np.pi, _n(d))) ** 2
    return norm(x + 0.3 * square(slide(500, 1400, d), d, 0.125) * env(_n(d), 0.01, 0.05))


def sfx_key_tap() -> np.ndarray:
    """单击（鼠标 / 键盘）。"""
    d = 0.03
    return norm(highpass(noise(d, 14000, 41), 2000) * env(_n(d), 0.0005, 0.006))


def sfx_coin() -> np.ndarray:
    """8-bit 金币：B5 → E6。"""
    a = square(midi(83), 0.06, 0.5) * env(_n(0.06), 0.001)
    b = square(midi(88), 0.28, 0.5) * env(_n(0.28), 0.001, 0.1)
    return norm(np.concatenate([a, b]))


def sfx_tick_roll(dur: float) -> np.ndarray:
    """计数滚动：极快连续小「嗒」，音高缓慢上升。"""
    out = np.zeros(_n(dur))
    k, t = 0, 0.0
    while t < dur - 0.02:
        f = midi(80 + 10 * t / dur)
        tick = square(f, 0.012, 0.5) * env(_n(0.012), 0.0005, 0.004)
        s = int(t * SR)
        out[s:s + len(tick)] += tick[:len(out) - s]
        t += 0.028
        k += 1
    return fade(norm(out), 0.06, 0.06)


# ---------------------------------------------------------------- 环境与 BGM
AMB_ROOM_REF = 1010 / 30     # 归一化参考长度：第一、二组成片的混音就是按这段的峰值归一的


def amb_room(dur: float) -> np.ndarray:
    """白天室内极轻底噪：很低的粉红噪声。

    固定按前 AMB_ROOM_REF 秒的峰值归一（同一随机种子、因果滤波，前面的采样与长度无关），
    这样全片音轨加长时，已经交付的前几组音量一个采样都不变。只在开头淡入，结尾由调用方截断。"""
    rng = np.random.default_rng(3)
    n = max(_n(dur), _n(AMB_ROOM_REF))
    x = lowpass(rng.normal(0, 1, n), 600)
    x = x / np.max(np.abs(x[:_n(AMB_ROOM_REF)]))
    return fade(x, 0.3, 0.0)[:_n(dur)]


def amb_gray(dur: float) -> np.ndarray:
    """影院闷闷的人群混响：低通噪声 + 缓慢起伏。"""
    rng = np.random.default_rng(5)
    t = np.arange(_n(dur)) / SR
    x = lowpass(rng.normal(0, 1, _n(dur)), 380) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.6 * t))
    return fade(norm(x), 0.08, 0.12)


BPM = 112
_LEAD = [  # (MIDI, 拍数)，0 = 休止。8 小节，C – Am – F – G 两遍
    (76, 1), (79, 1), (84, 1), (79, 1), (81, 1), (79, 1), (76, 1), (72, 1),
    (77, 1), (81, 1), (84, 1), (81, 1), (79, 1), (77, 1), (76, 1), (74, 1),
    (76, 1), (79, 1), (84, 1), (86, 1), (84, 1), (81, 1), (79, 2),
    (77, 1), (76, 1), (74, 1), (77, 1), (76, 2), (0, 2),
]
_BASS = [48, 45, 41, 43, 48, 45, 41, 43]   # 每小节根音


def bgm(dur: float) -> np.ndarray:
    """轻快的 8-bit 恋爱小调：方波主旋律 + 三角波贝斯，循环到 dur。"""
    beat = 60.0 / BPM
    bar = 4 * beat
    loop_len = 8 * bar
    loop = np.zeros(_n(loop_len) + SR)
    t = 0.0
    for n, beats in _LEAD:
        d = beats * beat
        if n:
            x = square(midi(n), d * 0.9, 0.25) * env(_n(d * 0.9), 0.004, 0.18)
            s = int(t * SR)
            loop[s:s + len(x)] += 0.5 * x
        t += d
    for i, root in enumerate(_BASS):
        for k in (0, 2):
            d = beat * 1.6
            x = triangle(midi(root), d) * env(_n(d), 0.004, 0.25)
            s = int((i * bar + k * beat) * SR)
            loop[s:s + len(x)] += 0.6 * x
        for k in (1, 3):   # 反拍一个轻轻的和弦音
            d = beat * 0.3
            x = square(midi(root + 19), d, 0.125) * env(_n(d), 0.002, 0.05)
            s = int((i * bar + k * beat) * SR)
            loop[s:s + len(x)] += 0.18 * x
    loop = loop[:_n(loop_len)]
    reps = int(np.ceil(dur / loop_len))
    return norm(np.tile(loop, reps)[:_n(dur)])


# ---------------------------------------------------------------- 第二组音效
def sfx_water(dur: float) -> np.ndarray:
    """卡通哗哗水声：带颗粒的噪声，快速起伏，首尾 3 帧淡入淡出。"""
    t = np.arange(_n(dur)) / SR
    x = lowpass(noise(dur, 9000, 51), 3000) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * t)))
    x += 0.25 * square(midi(76) * (1 + 0.05 * np.sin(2 * np.pi * 11 * t)), dur, 0.125)
    return fade(norm(x), 0.1, 0.1)


def sfx_thump() -> np.ndarray:
    """拥抱撞上：闷「咚」。"""
    d = 0.16
    x = triangle(slide(150, 70, d), d) * env(_n(d), 0.002, 0.06)
    x[:_n(0.02)] += 0.5 * noise(0.02, 3000, 61) * env(_n(0.02), 0.001, 0.008)
    return norm(lowpass(x, 1200))


def sfx_kiss(pitch: float = 1.0) -> np.ndarray:
    """「啵」：方波快速上滑，很短。"""
    d = 0.07
    x = square(slide(600 * pitch, 1500 * pitch, d, 0.5), d, 0.25) * env(_n(d), 0.001, 0.025)
    return norm(x)


def sfx_bubble() -> np.ndarray:
    """泡泡弹出：软「噗」。"""
    d = 0.12
    x = triangle(slide(300, 900, d, 0.4), d) * env(_n(d), 0.003, 0.05)
    return norm(lowpass(x, 3000))


def sfx_key_slam() -> np.ndarray:
    """一把键同时砸下的重「哐」：多层噪声瞬态 + 低频冲击。"""
    d = 0.28
    hit = highpass(noise(d, 16000, 71), 600) * env(_n(d), 0.0005, 0.035)
    rattle = sum(highpass(noise(0.03, 14000, 72 + k), 1500) for k in range(3))
    body = triangle(slide(120, 55, d), d) * env(_n(d), 0.002, 0.09)
    x = hit + 1.2 * body
    for k in range(3):
        s = _n(0.012 * (k + 1))
        x[s:s + len(rattle)] += 0.4 * rattle[:len(x) - s] * env(len(rattle), 0.0005, 0.008)[:len(x) - s]
    return norm(x)


def sfx_steam() -> np.ndarray:
    """水壶式短「嘶」。"""
    d = 0.35
    x = highpass(noise(d, 18000, 81), 3500) * env(_n(d), 0.02, 0.12)
    return norm(x)


def sfx_clock() -> np.ndarray:
    """挂钟一声「咔」。"""
    d = 0.05
    x = square(1800, d, 0.5) * env(_n(d), 0.0005, 0.006) + 0.6 * highpass(noise(d, 16000, 91), 2500) * env(_n(d), 0.0005, 0.004)
    return norm(x)


def sfx_creak() -> np.ndarray:
    """床板「吱」：带颤动的方波慢慢滑音。"""
    d = 0.32
    t = np.arange(_n(d)) / SR
    f = slide(260, 340, d) * (1 + 0.04 * np.sign(np.sin(2 * np.pi * 34 * t)))
    x = square(f, d, 0.18) * np.sin(np.linspace(0, np.pi, _n(d))) ** 1.5
    return norm(lowpass(x, 2500))


def sfx_x_buzz() -> np.ndarray:
    """8-bit 错误音「嗡噗」：两声下行低音方波。"""
    a = square(midi(50), 0.11, 0.5) * env(_n(0.11), 0.002, 0.05)
    b = square(midi(45), 0.2, 0.5) * env(_n(0.2), 0.002, 0.08)
    return norm(np.concatenate([a, np.zeros(_n(0.03)), b]))


def sfx_new() -> np.ndarray:
    """亮闪「叮铃」：两个高音快速交替。"""
    out = []
    for k, n in enumerate((91, 96, 91, 96)):
        d = 0.05 if k < 3 else 0.2
        out.append(square(midi(n), d, 0.125) * env(_n(d), 0.001, 0.03 if k < 3 else 0.08))
    return norm(np.concatenate(out))


def snore(dur: float) -> np.ndarray:
    """轻鼾：约 2.2 秒一个呼吸周期，吸气低嗡、呼气气声。"""
    t = np.arange(_n(dur)) / SR
    ph = (t / 2.2) % 1.0
    inhale = np.clip(np.sin(np.pi * ph / 0.45), 0, None) * (ph < 0.45)
    exhale = np.clip(np.sin(np.pi * (ph - 0.5) / 0.4), 0, None) * (ph >= 0.5) * (ph < 0.9)
    buzz = lowpass(square(70 + 8 * np.sin(2 * np.pi * 0.3 * t), dur, 0.3), 500)
    air = lowpass(noise(dur, 6000, 101), 1200)
    return fade(norm(buzz * inhale + 0.6 * air * exhale), 0.2, 0.2)


def amb_night(dur: float) -> np.ndarray:
    """夜里空调低嗡 + 极远虫鸣。"""
    rng = np.random.default_rng(111)
    t = np.arange(_n(dur)) / SR
    hum = lowpass(rng.normal(0, 1, _n(dur)), 220) + 0.15 * np.sin(2 * np.pi * 100 * t)
    chirp_gate = (np.sin(2 * np.pi * 0.7 * t) > 0.6) * (np.sin(2 * np.pi * 23 * t) > 0)
    cricket = 0.05 * np.sin(2 * np.pi * 4300 * t) * chirp_gate
    return fade(norm(hum) + cricket, 0.08, 0.08)


def bgm_quiet(dur: float) -> np.ndarray:
    """深夜安静版：同一循环节拍，只留三角波旋律低八度和稀疏贝斯。"""
    beat = 60.0 / BPM
    bar = 4 * beat
    loop_len = 8 * bar
    loop = np.zeros(_n(loop_len) + SR)
    t = 0.0
    for n, beats in _LEAD:
        d = beats * beat
        if n:
            x = triangle(midi(n - 12), d * 0.95) * env(_n(d * 0.95), 0.03, 0.35)
            s = int(t * SR)
            loop[s:s + len(x)] += 0.5 * x
        t += d
    for i, root in enumerate(_BASS):
        d = bar * 0.9
        x = triangle(midi(root - 12), d) * env(_n(d), 0.05, 0.8)
        s = int(i * bar * SR)
        loop[s:s + len(x)] += 0.5 * x
    loop = loop[:_n(loop_len)]
    reps = int(np.ceil(dur / loop_len))
    return norm(np.tile(loop, reps)[:_n(dur)])


# ---------------------------------------------------------------- 第三组音效
def sfx_chime(k: int) -> np.ndarray:
    """风铃（灯笼点亮）：三角波高音加一点泛音，六盏灯音高依次升高（五声音阶）。"""
    n = (84, 86, 88, 91, 93, 96)[k % 6]
    d = 0.5
    x = triangle(midi(n), d) * env(_n(d), 0.002, 0.16)
    x += 0.3 * square(midi(n + 12), d, 0.125) * env(_n(d), 0.001, 0.05)
    return norm(x)


def sfx_stamp() -> np.ndarray:
    """重印章「啪」：短促宽频噪声 + 木头低频闷响。"""
    d = 0.22
    hit = noise(d, 16000, 121) * env(_n(d), 0.0005, 0.02)
    body = triangle(slide(170, 80, d), d) * env(_n(d), 0.001, 0.06)
    return norm(lowpass(hit, 6000) + 1.3 * body)


def sfx_gpu(fan_dur: float) -> np.ndarray:
    """显卡亮相「叮~」接风扇起转：亮叮 + 慢慢升高的气流噪声，fan_dur 秒后淡出。"""
    ding = square(midi(88), 0.35, 0.25) * env(_n(0.35), 0.001, 0.12)
    ding[:_n(0.06)] += 0.6 * square(midi(95), 0.06, 0.25)[:_n(0.06)]
    t = np.arange(_n(fan_dur)) / SR
    whirr = lowpass(noise(fan_dur, 12000, 131), 1600) * (0.25 + 0.15 * np.sin(2 * np.pi * 38 * t))
    whirr = fade(whirr * np.clip(t / 0.25, 0, 1), 0.02, 0.25)
    out = np.zeros(max(len(ding), len(whirr)))
    out[:len(ding)] += ding
    out[:len(whirr)] += 0.8 * whirr
    return norm(out)


def sfx_whoosh_slam(fly: float) -> np.ndarray:
    """「呼」接「啪」：fly 秒的上扫气流，结尾一记拍脸。返回的音频从起飞开始。"""
    whoosh = highpass(noise(fly, 12000, 141), 700) * np.linspace(0.2, 1.0, _n(fly)) ** 2
    d = 0.18
    slap = highpass(noise(d, 16000, 142), 1200) * env(_n(d), 0.0005, 0.025)
    slap += 0.7 * triangle(slide(260, 120, d), d) * env(_n(d), 0.001, 0.04)
    return norm(np.concatenate([0.6 * whoosh, slap]))


def sfx_swap() -> np.ndarray:
    """互换「嗖」：短促的带通气流，音高从低扫到高。"""
    d = 0.16
    x = highpass(noise(d, 10000, 151), 1200) * np.sin(np.linspace(0, np.pi, _n(d))) ** 2
    x += 0.25 * square(slide(700, 1100, d), d, 0.125) * np.sin(np.linspace(0, np.pi, _n(d)))
    return norm(lowpass(x, 7000))


def sfx_grid() -> np.ndarray:
    """格子波浪点亮：0.32 秒上行琶音（C 大调两个八度），每个音很短。"""
    notes = (72, 76, 79, 84, 88, 91, 96, 100)
    step = 0.04
    out = np.zeros(_n(step * len(notes) + 0.3))
    for k, n in enumerate(notes):
        x = square(midi(n), 0.12, 0.25) * env(_n(0.12), 0.001, 0.04)
        s = _n(step * k)
        out[s:s + len(x)] += x[:len(out) - s]
    return norm(out)


def sfx_baby() -> np.ndarray:
    """婴儿出现：小号的「啵」，比亲亲音高一点、更圆。"""
    d = 0.09
    x = triangle(slide(700, 1700, d, 0.5), d) * env(_n(d), 0.001, 0.03)
    return norm(x)


def sfx_flip() -> np.ndarray:
    """纸卡翻页：两下很短的纸面摩擦。"""
    d = 0.07
    a = highpass(noise(d, 14000, 161), 2500) * env(_n(d), 0.003, 0.015)
    b = highpass(noise(d, 14000, 162), 3000) * env(_n(d), 0.002, 0.01)
    out = np.zeros(_n(0.12))
    out[:len(a)] += a
    out[_n(0.04):_n(0.04) + len(b)] += 0.7 * b[:len(out) - _n(0.04)]
    return norm(out)


# ---------------------------------------------------------------- 第四组音效
def sfx_rub(dur: float) -> np.ndarray:
    """搓手「沙沙」：高频噪声按每秒 12.5 次的节奏起伏。"""
    t = np.arange(_n(dur)) / SR
    x = highpass(noise(dur, 14000, 171), 2200) * np.abs(np.sin(2 * np.pi * 6.25 * t)) ** 1.5
    return fade(norm(x), 0.02, 0.06)


def sfx_grow() -> np.ndarray:
    """娃长大：短上滑音。"""
    d = 0.18
    return norm(square(slide(330, 990, d, 0.7), d, 0.25) * env(_n(d), 0.003, 0.08))


def sfx_server(hum_dur: float) -> np.ndarray:
    """机柜亮起：一声「嘀」接低频机柜嗡声，hum_dur 秒后淡出。"""
    beep = square(midi(93), 0.09, 0.25) * env(_n(0.09), 0.001, 0.04)
    t = np.arange(_n(hum_dur)) / SR
    hum = 0.5 * np.sin(2 * np.pi * 60 * t) + 0.3 * np.sin(2 * np.pi * 120 * t)
    hum = hum + 0.4 * lowpass(noise(hum_dur, 8000, 181), 400)
    hum = fade(hum * np.clip(t / 0.08, 0, 1), 0.0, 0.3)
    out = np.zeros(max(len(beep), len(hum)))
    out[:len(hum)] += 0.6 * hum
    out[:len(beep)] += beep
    return norm(out)


def sfx_thud() -> np.ndarray:
    """膝盖着地闷声。"""
    d = 0.16
    body = triangle(slide(120, 55, d), d) * env(_n(d), 0.001, 0.05)
    return norm(body + 0.3 * lowpass(noise(d, 8000, 191), 500) * env(_n(d), 0.001, 0.02))


def sfx_sparkle() -> np.ndarray:
    """泪光：三声很轻的高音「叮」依次升高。"""
    out = np.zeros(_n(0.3))
    for k, n in enumerate((96, 100, 103)):
        x = triangle(midi(n), 0.12) * env(_n(0.12), 0.001, 0.04)
        s = _n(0.05 * k)
        out[s:s + len(x)] += x[:len(out) - s]
    return norm(out)


def sfx_tremble(dur: float) -> np.ndarray:
    """颤抖：一个持续的轻颤音（12 Hz 颤音），首尾各 3 帧淡入淡出。"""
    t = np.arange(_n(dur)) / SR
    x = triangle(midi(79) * (1 + 0.012 * np.sin(2 * np.pi * 12 * t)), dur)
    x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 12 * t))
    return fade(norm(x), 0.1, 0.1)


def sfx_record_stop() -> np.ndarray:
    """唱片急停「嘶——」：音高快速下坠的方波加摩擦噪声。"""
    d = 0.42
    x = square(slide(520, 45, d, 0.6), d, 0.5) * np.linspace(1, 0.2, _n(d))
    x = x + 0.5 * highpass(noise(d, 12000, 201), 1500) * np.linspace(1, 0, _n(d))
    return fade(norm(lowpass(x, 5000)), 0.003, 0.08)


def sfx_palm() -> np.ndarray:
    """手掌「啪」地举起：短而轻的拍击。"""
    d = 0.1
    x = highpass(noise(d, 16000, 211), 900) * env(_n(d), 0.0005, 0.015)
    return norm(x + 0.4 * triangle(slide(300, 180, d), d) * env(_n(d), 0.001, 0.02))


def sfx_click() -> np.ndarray:
    """戴眼镜的小「咔」。"""
    d = 0.04
    x = highpass(noise(d, 16000, 221), 2500) * env(_n(d), 0.0003, 0.006)
    return norm(x + 0.5 * square(midi(98), d, 0.5) * env(_n(d), 0.0003, 0.008))


def sfx_test_tick(k: int) -> np.ndarray:
    """测试通过的小「嘀」，每过一个音高升一点。"""
    d = 0.06
    return norm(square(midi(91 + 2 * k), d, 0.25) * env(_n(d), 0.001, 0.025))


def sfx_bug() -> np.ndarray:
    """bug 冒出来的尖细「叽」：带颤音的上滑高音。"""
    d = 0.16
    t = np.arange(_n(d)) / SR
    f = slide(1700, 2500, d, 0.5) * (1 + 0.04 * np.sin(2 * np.pi * 30 * t))
    return norm(square(f, d, 0.25) * env(_n(d), 0.001, 0.07))


def bgm_soft(dur: float) -> np.ndarray:
    """温柔版：同一旋律与节拍，三角波原调旋律（慢起音）加长音贝斯。"""
    beat = 60.0 / BPM
    bar = 4 * beat
    loop_len = 8 * bar
    loop = np.zeros(_n(loop_len) + SR)
    t = 0.0
    for n, beats in _LEAD:
        d = beats * beat
        if n:
            x = triangle(midi(n), d * 0.95) * env(_n(d * 0.95), 0.02, 0.3)
            s = int(t * SR)
            loop[s:s + len(x)] += 0.5 * x
        t += d
    for i, root in enumerate(_BASS):
        d = bar * 0.95
        x = triangle(midi(root), d) * env(_n(d), 0.04, 0.7)
        x = x + 0.35 * triangle(midi(root + 7), d) * env(_n(d), 0.06, 0.7)
        s = int(i * bar * SR)
        loop[s:s + len(x)] += 0.45 * x
    loop = loop[:_n(loop_len)]
    reps = int(np.ceil(dur / loop_len))
    return norm(np.tile(loop, reps)[:_n(dur)])
