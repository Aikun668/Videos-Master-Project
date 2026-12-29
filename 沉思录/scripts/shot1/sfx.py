# -*- coding: utf-8 -*-
"""分镜 1 像素音效：全部用方波、三角波、噪声程序合成（8-bit 游戏机风格），不依赖外部素材。

每个音效对应画面里的一个动作，时间点和 timeline.py 一致（全局秒）。
输出 48kHz 单声道 float32，最后由 build.py 和旁白混音。
"""
from __future__ import annotations

import numpy as np

SR = 48000


# ---------------------------------------------------------------- 基础振荡器
def _t(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR)) / SR


def square(freq, dur: float, duty: float = 0.5) -> np.ndarray:
    """方波。freq 可以是常数或与采样同长的数组（滑音）。"""
    t = _t(dur)
    f = np.broadcast_to(np.asarray(freq, np.float64), t.shape)
    phase = np.cumsum(f) / SR
    return np.where((phase % 1.0) < duty, 1.0, -1.0)


def triangle(freq, dur: float) -> np.ndarray:
    t = _t(dur)
    f = np.broadcast_to(np.asarray(freq, np.float64), t.shape)
    phase = np.cumsum(f) / SR
    return 4 * np.abs((phase % 1.0) - 0.5) - 1


def noise(dur: float, rate: float = 8000, seed: int = 0) -> np.ndarray:
    """采样保持噪声：rate 越低越「颗粒」，像 NES 噪声通道。"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    step = max(1, int(SR / rate))
    vals = rng.uniform(-1, 1, n // step + 2)
    return np.repeat(vals, step)[:n]


def env(n: int, attack: float = 0.004, decay: float = None, hold: float = 0.0) -> np.ndarray:
    """线性起音 + 指数衰减包络。"""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    if decay is None:
        return a
    d = np.where(t < attack + hold, 1.0, np.exp(-(t - attack - hold) / decay))
    return a * d


def bitcrush(x: np.ndarray, levels: int = 16) -> np.ndarray:
    return np.round(x * levels) / levels


def slide(f0: float, f1: float, dur: float, curve: float = 1.0) -> np.ndarray:
    p = np.linspace(0, 1, int(dur * SR)) ** curve
    return f0 * (f1 / f0) ** p


# ---------------------------------------------------------------- 音效
def sfx_lift() -> np.ndarray:
    """举起积木：短促上行方波。"""
    d = 0.12
    x = square(slide(330, 660, d), d, 0.25)
    return 0.35 * x * env(len(x), 0.003, 0.05)


def sfx_toss() -> np.ndarray:
    """抛出：一声「咻」，噪声 + 上滑方波。"""
    d = 0.16
    x = 0.6 * square(slide(500, 1200, d, 0.6), d, 0.125) + 0.4 * noise(d, 6000, 3)
    return 0.22 * x * env(len(x), 0.002, 0.06)


def sfx_place(pitch: float = 1.0) -> np.ndarray:
    """积木落到塔顶：木头「哒」—— 短三角波 + 噪声瞬态。音高随塔高略升，越叠越紧。"""
    d = 0.14
    body = triangle(slide(220 * pitch, 140 * pitch, d), d)
    click = noise(d, 12000, 5) * env(int(d * SR), 0.001, 0.008)
    x = 0.8 * body * env(int(d * SR), 0.001, 0.045) + 0.5 * click
    return 0.5 * x


def sfx_whip() -> np.ndarray:
    """甩鞭：下行噪声「唰」+ 末尾一声尖脆「啪」。"""
    d1, d2 = 0.16, 0.10
    swish = noise(d1, 4000, 7) * env(int(d1 * SR), 0.06, 0.05) * 0.5
    swish *= np.linspace(0.4, 1.0, len(swish))
    crack = (noise(d2, 16000, 8) * 0.8 + square(1800, d2, 0.5) * 0.3) * env(int(d2 * SR), 0.001, 0.02)
    return 0.6 * np.concatenate([swish, crack])


def sfx_wobble(dur: float) -> np.ndarray:
    """塔摇晃：低音方波颤动，幅度渐大（不安感）。"""
    t = _t(dur)
    f = 110 + 12 * np.sin(2 * np.pi * 7 * t)
    x = square(f, dur, 0.25)
    amp = np.linspace(0.05, 0.18, len(x)) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t * 2) ** 2)
    return x * amp


def sfx_tremble(dur: float) -> np.ndarray:
    """手臂发抖：极轻的高频方波抖音。"""
    t = _t(dur)
    x = square(880 + 40 * np.sign(np.sin(2 * np.pi * 12 * t)), dur, 0.125)
    return 0.035 * x * np.linspace(0.3, 1.0, len(x))


def sfx_turn() -> np.ndarray:
    """转向镜头：两声小「嘀嗒」。"""
    a = square(988, 0.05, 0.5) * env(int(0.05 * SR), 0.002, 0.02)
    b = square(1319, 0.07, 0.5) * env(int(0.07 * SR), 0.002, 0.03)
    return 0.16 * np.concatenate([a, np.zeros(int(0.03 * SR)), b])


def sfx_pick() -> np.ndarray:
    """拾起东西：一声短促的「啵」。"""
    d = 0.08
    x = square(slide(600, 900, d), d, 0.5)
    return 0.2 * x * env(len(x), 0.002, 0.03)


def sfx_bite() -> np.ndarray:
    """咬饼干：两段颗粒噪声「咔嚓」。"""
    a = noise(0.05, 9000, 11) * env(int(0.05 * SR), 0.001, 0.015)
    b = noise(0.07, 7000, 12) * env(int(0.07 * SR), 0.001, 0.025)
    return 0.55 * np.concatenate([a, np.zeros(int(0.04 * SR)), b])


def sfx_crack(step: int) -> np.ndarray:
    """积木裂纹：尖细的「咔」，第二条更响、更低。"""
    d = 0.09
    f = 2400 if step == 1 else 1700
    x = noise(d, 14000, 20 + step) * 0.7 + square(slide(f, f * 0.6, d), d, 0.125) * 0.3
    return (0.35 if step == 1 else 0.5) * x * env(len(x), 0.001, 0.025)


def sfx_guilty() -> np.ndarray:
    """心虚：下行两音「呃哦」（三角波，软）。"""
    a = triangle(494, 0.12) * env(int(0.12 * SR), 0.01, 0.08)
    b = triangle(370, 0.2) * env(int(0.2 * SR), 0.01, 0.12)
    return 0.3 * np.concatenate([a, b])


def sfx_slip() -> np.ndarray:
    """补块对不齐滑落：下滑方波「啾——」。"""
    d = 0.40
    x = square(slide(900, 180, d, 0.7), d, 0.25)
    return 0.18 * x * env(len(x), 0.005, 0.25)


def sfx_thud() -> np.ndarray:
    """单块积木落地：低沉的「咚」。"""
    d = 0.18
    x = triangle(slide(120, 55, d), d) * env(int(d * SR), 0.001, 0.07)
    x += 0.4 * noise(d, 3000, 31) * env(int(d * SR), 0.001, 0.02)
    return 0.55 * x


def sfx_collapse() -> np.ndarray:
    """整座塔倒塌：一长串噪声轰响 + 快速下行琶音 + 一堆零碎「咚」。"""
    d = 1.1
    n = int(d * SR)
    rumble = noise(d, 1800, 41) * env(n, 0.01, 0.35) * 0.7
    arp_notes = [880, 740, 587, 494, 392, 330, 262, 196]
    arp = np.concatenate([square(f, 0.045, 0.5) * env(int(0.045 * SR), 0.001, 0.02) for f in arp_notes])
    out = np.zeros(n)
    out += rumble
    out[: len(arp)] += 0.35 * arp
    rng = np.random.default_rng(42)
    for k in range(9):
        start = int((0.08 + k * 0.07 + rng.uniform(0, 0.03)) * SR)
        th = sfx_thud() * (0.9 - k * 0.06)
        end = min(n, start + len(th))
        out[start:end] += th[: end - start]
    return 0.55 * out


def sfx_bounce() -> np.ndarray:
    """积木弹跳：很轻的木头「哒」。"""
    return 0.4 * sfx_place(1.4)


def sfx_doom(dur: float) -> np.ndarray:
    """自我厌恶：低沉下行的长音（两个方波差 6 音分，制造压迫的拍频）。"""
    f = slide(98, 73, dur, 1.0)
    x = square(f, dur, 0.5) * 0.5 + square(f * 1.0035, dur, 0.25) * 0.5
    e = np.minimum(np.linspace(0, 1, len(x)) * 4, 1) * np.linspace(1, 0.6, len(x))
    return 0.09 * x * e


def sfx_grow() -> np.ndarray:
    """监工变大：上行颤音方波。"""
    d = 1.3
    t = _t(d)
    f = slide(110, 220, d) * (1 + 0.03 * np.sign(np.sin(2 * np.pi * 10 * t)))
    x = square(f, d, 0.25)
    return 0.12 * x * np.minimum(np.linspace(0, 1, len(x)) * 3, 1) * np.linspace(1, 0.7, len(x))


def sfx_whip_big() -> np.ndarray:
    """巨大监工抽地：更重的鞭响 + 地面闷响。"""
    w = sfx_whip()
    th = sfx_thud()
    out = np.zeros(len(w) + len(th))
    out[: len(w)] += w * 1.2
    out[int(0.16 * SR): int(0.16 * SR) + len(th)] += th * 1.1
    return out


def sfx_flinch() -> np.ndarray:
    """受惊一抖：高音短促「咿」。"""
    d = 0.1
    x = square(slide(1400, 1900, d), d, 0.125)
    return 0.12 * x * env(len(x), 0.002, 0.04)


def sfx_sit() -> np.ndarray:
    """一屁股坐地：低「噗」。"""
    d = 0.14
    x = noise(d, 2500, 51) * 0.6 + triangle(slide(160, 80, d), d) * 0.6
    return 0.45 * x * env(len(x), 0.002, 0.05)


def sfx_wave() -> np.ndarray:
    """摆手「算了」：两声轻轻的下行方波。"""
    a = square(659, 0.07, 0.25) * env(int(0.07 * SR), 0.002, 0.03)
    b = square(523, 0.09, 0.25) * env(int(0.09 * SR), 0.002, 0.04)
    return 0.12 * np.concatenate([a, np.zeros(int(0.06 * SR)), b])


def sfx_flop() -> np.ndarray:
    """躺倒：下滑「噗通」。"""
    d = 0.3
    x = triangle(slide(300, 70, d, 0.6), d) * env(int(d * SR), 0.004, 0.12)
    x += 0.5 * noise(d, 2000, 61) * env(int(d * SR), 0.001, 0.04)
    return 0.45 * x


def sfx_deflate() -> np.ndarray:
    """监工泄气：慢速下滑的方波「呜——」。"""
    d = 0.75
    x = square(slide(330, 110, d, 0.8), d, 0.5)
    return 0.1 * x * env(len(x), 0.02, 0.4)


def sfx_dots() -> np.ndarray:
    """省略号气泡：三声逐个出现的「嘀」。"""
    out = []
    for f in (784, 784, 784):
        out.append(square(f, 0.04, 0.5) * env(int(0.04 * SR), 0.001, 0.015))
        out.append(np.zeros(int(0.18 * SR)))
    return 0.1 * np.concatenate(out)


def sfx_reform() -> np.ndarray:
    """监工重新凝聚：上行琶音（小调），带点不祥。"""
    notes = [220, 262, 330, 440]
    seq = [square(f, 0.07, 0.25) * env(int(0.07 * SR), 0.002, 0.04) for f in notes]
    return 0.14 * np.concatenate(seq)


def sfx_step() -> np.ndarray:
    """脚步：极短噪声「嗒」。"""
    d = 0.04
    return 0.18 * noise(d, 5000, 71) * env(int(d * SR), 0.001, 0.012)


def sfx_rise() -> np.ndarray:
    """起身：短上行。"""
    d = 0.2
    x = square(slide(262, 392, d), d, 0.25)
    return 0.1 * x * env(len(x), 0.004, 0.1)


# ---------------------------------------------------------------- 时间线
def cue_list() -> list[tuple[float, np.ndarray]]:
    """(全局秒, 音效)。时间点与 timeline.py 中的动作一一对应。"""
    c: list[tuple[float, np.ndarray]] = []
    add = lambda t, x: c.append((t, x))  # noqa: E731
    # 镜头 1 · 0–3.12
    add(0.40, sfx_lift())
    add(0.80, sfx_toss())
    add(1.13, sfx_place(1.0))
    add(1.20, sfx_whip())                # 「逼自己」1.04 举鞭 → 1.20 甩落
    add(1.60, sfx_tremble(1.52))
    add(1.80, sfx_wobble(1.62))
    # 镜头 2 · 3.12–4.40
    add(3.42, sfx_turn())
    # 镜头 3 · 4.40–7.68：四块，每块 0.7s（取 / 举 / 抛 / 落）
    for i, t0 in enumerate((0.2, 0.9, 1.6, 2.3)):
        base = 4.40 + t0
        add(base + 0.7 * 0.22, sfx_pick())
        add(base + 0.7 * 0.50, sfx_toss())
        add(base + 0.7 * 0.92, sfx_place(1.0 + 0.08 * (i + 1)))
    # 镜头 4 · 7.68–9.76
    add(7.68 + 0.08, sfx_turn())
    add(7.68 + 0.50, sfx_pick())         # 拾起饼干
    add(8.88, sfx_bite())                # 咬下（「没忍住」内）
    add(9.20, sfx_crack(1))              # 「破了功」
    add(9.48, sfx_crack(2))
    add(9.13, sfx_guilty())
    # 镜头 5 · 9.76–12.96
    add(9.76 + 0.25, sfx_pick())         # 放下饼干
    add(9.76 + 0.85, sfx_lift())
    add(9.76 + 0.95, sfx_toss())
    add(9.76 + 1.20, sfx_slip())         # 补块对不齐滑落（「没做成」后）
    add(11.36, sfx_collapse())           # 「整个人瞬间就崩溃」
    # 镜头 6 · 12.96–16.40
    add(12.96, sfx_doom(3.3))
    add(12.96 + 0.30, sfx_sit())
    add(12.96 + 0.24, sfx_grow())
    add(12.96 + 2.44, sfx_whip_big())    # 「我怎么这么没用」15.04 起，15.40 抽地
    add(12.96 + 2.86, sfx_flinch())
    # 镜头 7 · 16.40–19.12
    add(16.40, sfx_wave())               # 「算了」
    add(16.40 + 1.10, sfx_sit() * 0.5)
    add(16.40 + 1.70, sfx_flop())        # 「摆烂」18.24 躺平
    add(16.40 + 1.84, sfx_deflate())
    add(16.40 + 2.00, sfx_dots())
    # 镜头 8 · 19.12–22.00
    add(19.12, sfx_reform())             # 监工重新凝聚
    add(19.12 + 0.50, sfx_rise())
    add(19.12 + 1.45, sfx_pick())
    for k in range(4):
        add(19.12 + 1.70 + k * 0.13, sfx_step())
    add(19.12 + 2.40, sfx_place(0.9))   # 新塔第一块（「变好」21.20 之后）
    return c


def render(duration: float) -> np.ndarray:
    out = np.zeros(int(duration * SR) + SR, np.float64)
    for t, x in cue_list():
        s = int(t * SR)
        e = min(len(out), s + len(x))
        out[s:e] += x[: e - s]
    out = out[: int(duration * SR)]
    # 轻微限幅，保持 8-bit 质感
    out = np.tanh(out * 1.2) / 1.2
    return bitcrush(out, 128).astype(np.float32)
