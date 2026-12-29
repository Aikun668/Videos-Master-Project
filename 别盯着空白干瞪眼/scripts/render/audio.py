"""音效：示意合成音色 + 混音。

镜头模块只声明 CUES（Cue 列表），不自己合成。音色 ID 对应分镜"全片音效总表"。
Cue.at 是声音起音时刻（全局秒）——打击类请自己写成"字起点 − 1 帧"。
这些是占位音色，正式版由后续 agent 换成真实素材，所以 ID 和时刻比音色本身重要。
"""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from core import FPS, ROOT

NARRATION = ROOT / "audio" / "别盯着空白干瞪眼.wav"
SR = 48000
ONE_FRAME = 1 / FPS


@dataclass(frozen=True)
class Cue:
    at: float  # 起音时刻（全局秒）
    sfx: str  # 音色 ID，见 SFX
    gain_db: float = -16  # 相对旁白；强 −6~−10，弱 −14~−20
    dur: float | None = None  # 过程类音效（滚动、写字、上升）的时长
    pitch: float = 1.0  # 音高倍数（blip 的音高、bar_rise 的终点等）


def _t(n: int) -> np.ndarray:
    return np.arange(n) / SR


def _env(n: int, attack: float, decay: float) -> np.ndarray:
    x = _t(n)
    return np.minimum(1, x / max(attack, 1e-4)) * np.exp(-x / decay)


def _fade(sig: np.ndarray, frames: int = 3) -> np.ndarray:
    k = min(len(sig) // 2, int(frames * ONE_FRAME * SR))
    if k > 0:
        ramp = np.linspace(0, 1, k)
        sig = sig.copy()
        sig[:k] *= ramp
        sig[-k:] *= ramp[::-1]
    return sig


def _noise(rng: np.random.Generator, n: int, smooth: int = 1) -> np.ndarray:
    x = rng.standard_normal(n)
    return np.convolve(x, np.ones(smooth) / smooth, mode="same") if smooth > 1 else x


def _sweep(f0: float, f1: float, dur: float, curve: str = "exp") -> np.ndarray:
    n = int(dur * SR)
    k = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** k if curve == "exp" else f0 + (f1 - f0) * k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def _square(freq: float, dur: float) -> np.ndarray:
    return np.sign(np.sin(2 * np.pi * freq * _t(int(dur * SR))))


# ---------------------------------------------------------------- 音色
def shutter(rng, dur, pitch):  # 两段式快门"咔-哒"
    n = int(0.12 * SR)
    s = _noise(rng, n) * _env(n, 0.001, 0.008)
    m = int(0.055 * SR)
    s[m:] += _noise(rng, n - m) * _env(n - m, 0.001, 0.01)
    return s * 0.6


def riser(rng, dur, pitch):
    n = int((dur or 0.25) * SR)
    return _noise(rng, n) * np.linspace(0, 1, n) ** 2 * 0.35


def boom(rng, dur, pitch):
    n = int(0.7 * SR)
    f = 110 * np.exp(-_t(n) * 4) + 45
    return 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.18) + 0.25 * _noise(rng, n) * _env(n, 0.001, 0.05)


def _whoosh(rng, dur, f0, f1):
    n = int(dur * SR)
    body = _noise(rng, n, smooth=12) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return (body * 0.7 + 0.15 * _sweep(f0, f1, dur) * np.sin(np.pi * np.linspace(0, 1, n))) * 0.8


def whoosh_in(rng, dur, pitch):
    return _whoosh(rng, dur or 0.24, 300 * pitch, 900 * pitch)


def whoosh_out(rng, dur, pitch):
    return _whoosh(rng, dur or 0.24, 500 * pitch, 160 * pitch)


def whoosh_up(rng, dur, pitch):
    return _whoosh(rng, dur or 0.32, 220 * pitch, 1400 * pitch) * 1.2


def blip(rng, dur, pitch):  # pitch = 频率倍数，基准 880 Hz
    d = dur or 0.06
    n = int(d * SR)
    return _square(880 * pitch, d) * _env(n, 0.002, d / 3) * 0.3


def pop(rng, dur, pitch):
    d = 0.09
    n = int(d * SR)
    return _sweep(380 * pitch, 900 * pitch, d) * _env(n, 0.002, 0.03) * 0.6


def ding(rng, dur, pitch):
    n = int(0.9 * SR)
    x = _t(n)
    return (np.sin(2 * np.pi * 1318 * pitch * x) + 0.5 * np.sin(2 * np.pi * 1976 * pitch * x)) * _env(n, 0.003, 0.3) * 0.35


def halo(rng, dur, pitch):
    d = 0.6
    n = int(d * SR)
    return (_sweep(900, 1800, d) + 0.4 * _sweep(1350, 2700, d)) * _env(n, 0.01, 0.25) * 0.3


def sparkle(rng, dur, pitch):
    n = int(0.5 * SR)
    out = np.zeros(n)
    for i, f in enumerate((2093, 2637, 3136, 3951)):
        i0 = int(i * 0.05 * SR)
        m = n - i0
        out[i0:] += np.sin(2 * np.pi * f * pitch * _t(m)) * _env(m, 0.001, 0.08)
    return out * 0.15


def click(rng, dur, pitch):
    n = int(0.03 * SR)
    return _noise(rng, n) * _env(n, 0.0005, 0.004) * 0.6


def type_(rng, dur, pitch):
    n = int(0.05 * SR)
    return (_noise(rng, n) * 0.5 + _square(1800, 0.05) * 0.2) * _env(n, 0.0005, 0.008)


def land(rng, dur, pitch):
    n = int(0.25 * SR)
    return (np.sin(2 * np.pi * np.cumsum(90 * np.exp(-_t(n) * 8) + 40) / SR) * 0.8 + _noise(rng, n, 6) * 0.3) * _env(n, 0.002, 0.06)


def thud_soft(rng, dur, pitch):
    return land(rng, dur, pitch) * 0.7


def clock_fast(rng, dur, pitch):
    d = dur or 1.0
    out = np.zeros(int(d * SR))
    tick = click(rng, None, 1) * 0.6
    for k in range(int(d / 0.09)):
        i = int(k * 0.09 * SR)
        out[i:i + len(tick)] += tick[: len(out) - i]
    return out


def dust(rng, dur, pitch):
    n = int(0.6 * SR)
    return _noise(rng, n, 30) * _env(n, 0.01, 0.15) * 1.2


def window(rng, dur, pitch):
    return _whoosh(rng, 0.18, 600, 1200) * 0.6


def tumble(rng, dur, pitch):
    out = np.zeros(int(0.7 * SR))
    for k in range(6):
        hit = land(rng, None, 1) * (0.9 - k * 0.12)
        i = int((k * 0.09 + rng.uniform(0, 0.03)) * SR)
        out[i:i + len(hit)] += hit[: len(out) - i]
    return out


def spark(rng, dur, pitch):
    n = int(0.25 * SR)
    crackle = (rng.random(n) > 0.97) * rng.standard_normal(n)
    return (crackle + _noise(rng, n) * 0.1) * _env(n, 0.001, 0.1)


def flip(rng, dur, pitch):
    n = int(0.06 * SR)
    return (_noise(rng, n, 3) * 0.6 + _sweep(900 * pitch, 600 * pitch, 0.06) * 0.3) * _env(n, 0.0005, 0.015)


def tangle(rng, dur, pitch):
    d = 0.5
    n = int(d * SR)
    return _sweep(120, 260, d) * _env(n, 0.005, 0.2) * 0.6


def stamp(rng, dur, pitch):
    n = int(0.12 * SR)
    return (_noise(rng, n, 4) * 0.7 + np.sin(2 * np.pi * 140 * _t(n)) * 0.6) * _env(n, 0.0005, 0.025)


def crt_off(rng, dur, pitch):
    d = 0.8
    n = int(d * SR)
    return (_sweep(1200, 80, d) * 0.4 + _noise(rng, n, 2) * 0.15) * _env(n, 0.002, 0.3)


def expand(rng, dur, pitch):
    d = 0.6
    n = int(d * SR)
    return _sweep(300, 700, d) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.3


def call_join(rng, dur, pitch):
    a = np.sin(2 * np.pi * 660 * _t(int(0.08 * SR)))
    b = np.sin(2 * np.pi * 990 * _t(int(0.12 * SR)))
    s = np.concatenate([a, b])
    return s * _env(len(s), 0.003, 0.1) * 0.35


def robot_roll(rng, dur, pitch):
    d = dur or 1.0
    n = int(d * SR)
    motor = np.sin(2 * np.pi * np.cumsum(np.full(n, 140.0) + 10 * np.sin(2 * np.pi * 3 * _t(n))) / SR)
    return _fade(motor * 0.25 + _noise(rng, n, 20) * 0.35)


def knob(rng, dur, pitch):
    n = int(0.05 * SR)
    return (_noise(rng, n) * 0.6 + _square(2400, 0.05) * 0.3) * _env(n, 0.0003, 0.006)


def pen(rng, dur, pitch):
    d = dur or 0.6
    n = int(d * SR)
    grain = _noise(rng, n, 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * _t(n)) ** 2)
    return _fade(grain * 0.35)


def card_shuffle(rng, dur, pitch):
    d = dur or 0.7
    out = np.zeros(int(d * SR))
    for k in range(10):
        f = flip(rng, None, 1.2)
        i = int((k * d / 10) * SR)
        out[i:i + len(f)] += f[: len(out) - i]
    return out


def boing(rng, dur, pitch):
    d = 0.45
    n = int(d * SR)
    f = 300 + 200 * np.sin(2 * np.pi * 9 * _t(n)) * np.exp(-_t(n) * 5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.18) * 0.6


def ceiling_hit(rng, dur, pitch):
    out = boom(rng, None, 1) * 0.9
    for k in range(5):
        hit = click(rng, None, 1)
        i = int((0.25 + k * 0.07) * SR)
        out[i:i + len(hit)] += hit[: len(out) - i] * 0.5
    return out


def bar_rise(rng, dur, pitch):
    d = dur or 0.7
    n = int(d * SR)
    return _fade(_sweep(300, 300 * 2.5 * pitch, d) * 0.25 + _noise(rng, n, 10) * 0.2)


def measure(rng, dur, pitch):
    d = 0.35
    n = int(d * SR)
    return _fade((_noise(rng, n, 2) * 0.3 + _square(3000, d) * 0.05) * (1 - np.linspace(0, 1, n) * 0.5))


def cloth(rng, dur, pitch):
    d = 0.4
    n = int(d * SR)
    return _fade(_noise(rng, n, 25) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.9)


def deflate(rng, dur, pitch):
    d = 0.6
    n = int(d * SR)
    return (_sweep(400, 120, d) * 0.4 + _noise(rng, n, 15) * 0.4) * np.linspace(1, 0, n)


def strain(rng, dur, pitch):
    d = dur or 0.8
    n = int(d * SR)
    return _fade(np.sin(2 * np.pi * 70 * _t(n)) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * _t(n))) * 0.4)


def puff(rng, dur, pitch):
    n = int(0.3 * SR)
    return _noise(rng, n, 15) * _env(n, 0.01, 0.08) * 0.8


def pin(rng, dur, pitch):
    n = int(0.06 * SR)
    return (_noise(rng, n, 2) * 0.5 + np.sin(2 * np.pi * 1100 * _t(n)) * 0.4) * _env(n, 0.0005, 0.012)


def brush(rng, dur, pitch):
    d = dur or 0.5
    n = int(d * SR)
    return _fade(_noise(rng, n, 6) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5 * 0.9)


SFX: dict[str, Callable] = {
    "sfx_shutter": shutter, "sfx_riser": riser, "sfx_boom": boom,
    "sfx_whoosh_in": whoosh_in, "sfx_whoosh_out": whoosh_out, "sfx_whoosh_up": whoosh_up,
    "sfx_blip": blip, "sfx_pop": pop, "sfx_ding": ding, "sfx_halo": halo, "sfx_sparkle": sparkle,
    "sfx_click": click, "sfx_type": type_, "sfx_land": land, "sfx_clock_fast": clock_fast,
    "sfx_dust": dust, "sfx_window": window, "sfx_tumble": tumble, "sfx_thud_soft": thud_soft,
    "sfx_spark": spark, "sfx_flip": flip, "sfx_tangle": tangle, "sfx_stamp": stamp,
    "sfx_crt_off": crt_off, "sfx_expand": expand, "sfx_call_join": call_join,
    "sfx_robot_roll": robot_roll, "sfx_knob": knob, "sfx_pen": pen, "sfx_card_shuffle": card_shuffle,
    "sfx_boing": boing, "sfx_ceiling_hit": ceiling_hit, "sfx_bar_rise": bar_rise, "sfx_measure": measure,
    "sfx_cloth": cloth, "sfx_deflate": deflate, "sfx_strain": strain, "sfx_puff": puff,
    "sfx_pin": pin, "sfx_brush": brush,
}

# 环境声：(开始, 结束, 类型)。cold = 冷灰空房间，gallery = 暖色画廊
AMBIENCE = [(35.44, 53.21, "cold"), (53.21, 117.32, "gallery"), (117.32, 132.94, "gallery")]


def _ambience(rng, kind: str, n: int) -> np.ndarray:
    if kind == "cold":
        return _noise(rng, n, 40) * 0.02
    base = _noise(rng, n, 60) * 0.018
    return base + np.convolve(_noise(rng, n), np.exp(-np.arange(400) / 80) / 80, mode="same") * 0.006


def read_narration(t0: float, t1: float) -> np.ndarray:
    with wave.open(str(NARRATION), "rb") as wf:
        sr, ch = wf.getframerate(), wf.getnchannels()
        wf.setpos(int(t0 * sr))
        raw = wf.readframes(int((t1 - t0) * sr))
    voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        voice = voice.reshape(-1, 2).mean(axis=1)
    if sr != SR:
        idx = np.linspace(0, len(voice) - 1, int(len(voice) * SR / sr))
        voice = np.interp(idx, np.arange(len(voice)), voice)
    return voice


def mix(t0: float, t1: float, cues: list[Cue], path: Path) -> None:
    """旁白 + 环境声 + 音效，写成单声道 wav。未知音色 ID 直接报错，免得静默丢声。"""
    out = read_narration(t0, t1).astype(np.float64)
    n_total = len(out)
    rng = np.random.default_rng(1)
    for a, b, kind in AMBIENCE:
        i, j = int((max(a, t0) - t0) * SR), int((min(b, t1) - t0) * SR)
        j = min(j, n_total)  # 区间末尾可能比旁白多 1 个样本
        if j > i:
            out[i:j] += _fade(_ambience(rng, kind, j - i), 6)
    for c in cues:
        if c.sfx not in SFX:
            raise KeyError(f"未知音色 {c.sfx}（{c.at:.2f}s），可用：{sorted(SFX)}")
        i = int((c.at - t0) * SR)
        if i >= n_total or c.at < t0 - 2:
            continue
        sig = SFX[c.sfx](rng, c.dur, c.pitch) * 10 ** (c.gain_db / 20)
        if i < 0:
            sig, i = sig[-i:], 0
        j = min(n_total, i + len(sig))
        out[i:j] += sig[: j - i]
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
