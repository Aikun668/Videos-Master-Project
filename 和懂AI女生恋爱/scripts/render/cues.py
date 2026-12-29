# -*- coding: utf-8 -*-
"""全片音轨：音效卡点表 + 环境声 + BGM，按全局时间生成一整条，各组成片从里面按帧号切。

这样同一时刻的声音在任何文件里都一样，组与组之间没有淡入淡出的接缝。

音量以旁白峰值为基准（0 dB = 1.0）：
  强卡点  旁白中 −10 dB，停顿里 −6 dB
  弱音效  −17 dB
  环境    −30 dB
  BGM     停顿 −20 dB，旁白时 −26 dB
灰色世界一侧的声音切高频，再降 4 dB。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import group1 as G1
import group2 as G2
import group3 as G3
import group4 as G4
import sfx as X

ROOT = Path(__file__).resolve().parents[2]
SENTENCES = ROOT / "transcripts" / "逐句时间.json"

STRONG_TALK, STRONG_GAP, WEAK = -10.0, -6.0, -17.0
AMB, BGM_GAP, BGM_TALK = -30.0, -20.0, -26.0
GRAY_EXTRA = -4.0
FRAME = 1 / 30
FILM_END = 1960 / 30        # 全片长度（旁白 65.33 秒取整到帧）。音轨总按全片长度生成再截取，
                            # 这样不管从哪一组开始渲染，同一时刻的采样都完全一样。

# 灰色世界演出区间（这段时间环境声换成闷闷的人群声）
GRAY_SPANS = [(G1.SHOTS[3][0], G1.S4_SWITCH[1]), (G2.START, G2.S5_SWITCH + 0.12),
              (G2.SHOTS[1][0], G2.S6_SWITCH + 0.12),
              (G3.SHOTS[2][0], G3.S11_SWITCH + 0.12), (G3.S12_SPLIT[0], G3.END),
              (G4.SHOTS[1][0], G4.SHOTS[1][1])]
NIGHT_SPAN = (G2.SHOTS[2][0], G2.END)           # 卧室夜景：夜间底噪 + 安静版 BGM
BED_SPANS = [(G3.S11_SWITCH, G3.S12_SPLIT[0])]  # 睡前床上（镜头 11 右、镜头 12 开头）：只换夜间底噪，BGM 不变
BGM_LOW_SPAN = G4.SHOTS[1]                     # 镜头 14 全灰：BGM 压到 −30 dB
SOFT_START = G4.SHOTS[2][0]                    # 镜头 15 起换温柔版
BGM_LIFT = G4.SHOTS[3][0]                      # 镜头 16 抬到 −20 dB（旁白时也不再压）
BGM_STOP = G4.SHOTS[4][0]                      # 镜头 17 唱片急停，BGM 不再回来


def db(x: float) -> float:
    return 10 ** (x / 20)


def speech_intervals() -> list[tuple[float, float]]:
    return [(r["start"], r["end"]) for r in json.loads(SENTENCES.read_text(encoding="utf-8"))]


def talking(t: float, spans: list[tuple[float, float]]) -> bool:
    return any(a <= t <= b for a, b in spans)


def gray(x: np.ndarray) -> np.ndarray:
    return X.lowpass(x, 1800) * db(GRAY_EXTRA)


class Cues:
    def __init__(self, spans):
        self.spans, self.items = spans, []

    def strong(self, t: float, x: np.ndarray) -> None:
        self.items.append((t, x * db(STRONG_TALK if talking(t, self.spans) else STRONG_GAP)))

    def weak(self, t: float, x: np.ndarray, extra: float = 0.0) -> None:
        self.items.append((t, x * db(WEAK + extra)))


def group1_cues(c: Cues) -> None:
    # 镜头 1：she 走入（每次落脚）→「恋」爱心
    for t in [*G1.step_times(*G1.S1_WALK), G1.S1_WALK[1]]:
        c.weak(t, X.sfx_step())
    c.strong(G1.S1_HEART[1] - FRAME, X.sfx_pop_heart())
    # 镜头 2：四枚徽章（音高依次升高）→「千」跳到最高 → 落地 → 快走
    for k, t in enumerate(G1.S2_BADGE_PEAK):
        c.weak(t, X.sfx_badge_ding(k))
    c.strong(G1.S2_JUMP[1] - FRAME, X.sfx_boing())
    c.weak(G1.S2_JUMP[2], X.sfx_step())
    for t in G1.step_times(*G1.S2_WALK, 0.135):
        c.weak(t, X.sfx_step())
    # 镜头 3：光柱下落「咻」→「天」触地「嗡」→「搭」击掌
    c.strong(G1.S3_BEAM[0], X.sfx_beam_whoosh())
    c.strong(G1.S3_BEAM[1], X.sfx_beam_hum())
    c.weak(G1.S3_CLAP[1], X.sfx_clap())
    # 镜头 4：右半屏亮 → 点鼠标 →「star」星星撞上计数牌 → 数字滚动
    c.weak(G1.S4_SWITCH[0] + 0.06 - 0.12, X.sfx_wipe())
    c.weak(G1.S4_CLICK, X.sfx_key_tap())
    c.strong(G1.S4_STAR[1] - FRAME, X.sfx_coin())
    c.weak(G1.S4_STAR[1] + 0.02, X.sfx_tick_roll(G1.S4_ROLL_END - G1.S4_STAR[1]), -3)


def group2_cues(c: Cues) -> None:
    # 镜头 5：左亮 →「收」花到手 →「稀」泪水 → 右亮 →「充」卡到手 →「200」翻面 →「抱」→ 三连亲
    c.weak(G2.START, X.sfx_wipe())
    c.weak(G2.S5_ROSE, gray(X.sfx_step()))
    c.weak(G2.S5_TEARS[0], gray(X.sfx_water(G2.S5_TEARS[1] - G2.S5_TEARS[0])))
    c.weak(G2.S5_SWITCH, X.sfx_wipe())
    c.weak(G2.S5_CARD, X.sfx_key_tap())
    c.weak(G2.S5_FLIP[1] - FRAME, X.sfx_coin())
    c.weak(G2.S5_JUMP[1], X.sfx_boing(), -4)
    c.weak(G2.S5_JUMP[2], X.sfx_thump())
    c.weak(G2.S5_KISS[0], X.sfx_kiss(1.0))
    c.weak(G2.S5_KISS[1], X.sfx_kiss(1.12))
    c.strong(G2.S5_KISS[2] - FRAME, X.sfx_kiss(1.26))
    # 镜头 6：左亮 →「你」碎心泡泡 → 右亮 →「生」冒汽 →「直」拽电脑 →「敲」砸键盘 → 四个问号
    c.weak(G2.SHOTS[1][0], X.sfx_wipe())
    c.weak(G2.S6_BUBBLE[1], gray(X.sfx_bubble()))
    c.weak(G2.S6_SWITCH, X.sfx_wipe())
    c.weak(G2.S6_VEIN, X.sfx_steam())
    c.weak(G2.S6_PULL[1], X.sfx_key_tap(), -2)
    c.strong(G2.S6_RAISE[2] - FRAME, X.sfx_key_slam())
    for t in G2.S6_TAPS:
        c.weak(t, X.sfx_key_tap())
    # 镜头 7：「三」挂钟 → 挪腿床响 →「床」脚尖落地 →「怀」泡泡 →「鬼」红叉
    c.weak(G2.S7_CLOCK, X.sfx_clock())
    c.weak(G2.S7_HOP[0] + 0.16, X.sfx_creak())
    c.weak(G2.S7_HOP[1], X.sfx_step(), -4)
    c.weak(G2.S7_GRAB[1], X.sfx_key_tap(), -6)
    c.weak(G2.S7_BUBBLE[1], X.sfx_bubble())
    c.strong(G2.S7_X[1] - FRAME, X.sfx_x_buzz())
    # 镜头 8：「是」梦话泡泡 →「新」NEW
    c.weak(G2.S8_BUBBLE[1], X.sfx_bubble())
    c.weak(G2.S8_NEW[1] - FRAME, X.sfx_new())


def group3_cues(c: Cues) -> None:
    # 镜头 9：「七」灯笼依次亮 →「包」包闪 →「智」盖章
    for k in range(len(G3.Wd.LANTERN_XS)):
        c.weak(G3.S9_LANTERN0 + k * G3.S9_LANTERN_STEP, X.sfx_chime(k), -5)
    c.weak(G3.S9_SPARKLE[0], X.sfx_new(), -4)
    c.strong(G3.S9_STAMP[2] - FRAME, X.sfx_stamp())
    # 镜头 10：包甩出画 →「H100」显卡到位 → 星星眼 →「甩」手机贴脸
    c.weak(G3.S10_TOSS[0], X.sfx_swap(), -6)
    c.weak(G3.S10_RAISE[1], X.sfx_gpu(G3.S10_FAN_END - G3.S10_RAISE[1]))
    c.weak(G3.S10_STAR, X.sfx_new(), -4)
    c.strong(G3.S10_THROW[0], X.sfx_whoosh_slam(G3.S10_THROW[1] - FRAME - G3.S10_THROW[0]))
    # 镜头 11：分屏出现 →「互」换手机（闷）→ 右亮 →「互」换电脑 →「绿」格子波浪
    c.weak(G3.SHOTS[2][0], X.sfx_wipe())
    c.weak(G3.S11_SWAP_L[0], gray(X.sfx_swap()))
    c.weak(G3.S11_SWITCH, X.sfx_wipe())
    c.weak(G3.S11_SWAP_R[0], X.sfx_swap())
    c.strong(G3.S11_WAVE[0], X.sfx_grid())
    # 镜头 12：「娃」婴儿弹出 →「别」分屏 → 翻卡三次（闷）
    c.weak(G3.S12_BABY[1] - FRAME, X.sfx_baby())
    c.weak(G3.S12_SPLIT[0], X.sfx_wipe())
    for t in G3.S12_FLIPS:
        c.weak(t, gray(X.sfx_flip()))


def group4_cues(c: Cues) -> None:
    # 镜头 13：右亮 →「手」搓手 →「Python」逐次落手（小一号）→「岁」长大 →「RAG」机柜亮
    c.weak(G4.START, X.sfx_wipe())          # 放在组首帧（48.733），第三组的音频一个采样都不变
    c.weak(G4.S13_RUB[0], X.sfx_rub(G4.S13_RUB[1] - G4.S13_RUB[0]))
    for t in G4.S13_TAPS:
        c.weak(t, X.sfx_key_tap(), -3)
    c.weak(G4.S13_GROW[2], X.sfx_grow())
    c.strong(G4.S13_LIT - FRAME, X.sfx_server(53.40 - G4.S13_LIT))
    # 镜头 14：「跪」膝盖着地（闷）→「地」红叉（同镜头 7 音色，降成弱）
    c.weak(G4.S14_KNEEL[1], gray(X.sfx_thud()))
    c.weak(G4.S14_X[1] - FRAME, X.sfx_x_buzz())
    # 镜头 15：「终」亮屏 → 每次落手 → 回车（早 1 帧，句尾停顿里）
    c.weak(G4.S15_OPEN[1], X.sfx_new(), -4)
    for t in G4.type_taps():
        c.weak(t, X.sfx_key_tap())
    c.strong(G4.SHOTS[2][1] - FRAME, X.sfx_key_slam())
    # 镜头 16：「湿」泪光 →「颤」颤抖全程
    c.weak(G4.S16_WELL[1], X.sfx_sparkle())
    c.weak(G4.S16_TREMBLE[0], X.sfx_tremble(G4.S16_TREMBLE[1] - G4.S16_TREMBLE[0]))
    # 镜头 17：切镜 + 举掌 + 唱片急停 →「测」戴好眼镜 → 每个对勾 →「bug」
    c.weak(G4.S17_PALM, X.sfx_record_stop())
    c.weak(G4.S17_PALM, X.sfx_palm())
    c.weak(G4.S17_GLASSES[1], X.sfx_click())
    for k, t in enumerate(G4.S17_CHECKS):
        c.weak(t, X.sfx_test_tick(k))
    c.strong(G4.S17_BUG[1] - FRAME, X.sfx_bug())


def _place(out: np.ndarray, t: float, x: np.ndarray) -> None:
    s = int(round(t * X.SR))
    e = min(len(out), s + len(x))
    if e > s:
        out[s:e] += x[:e - s]


def _window(n: int, spans: list[tuple[float, float]], fin: float, fout: float) -> np.ndarray:
    """区间内为 1、区间外为 0 的增益曲线，边缘线性过渡。"""
    t = np.arange(n) / X.SR
    g = np.zeros(n)
    for a, b in spans:
        g = np.maximum(g, np.clip(np.minimum((t - a) / fin + 1, (b - t) / fout + 1), 0, 1))
    return g


def speech_duck(n: int, spans) -> np.ndarray:
    t = np.arange(n) / X.SR
    talk = np.zeros(n)
    for a, b in spans:
        talk[(t >= a) & (t <= b)] = 1.0
    k = int(0.12 * X.SR)
    return np.clip(np.convolve(talk, np.ones(k) / k, mode="same"), 0, 1)


def ambience(n: int, duration: float) -> np.ndarray:
    out = np.zeros(n)
    t = np.arange(n) / X.SR
    room = X.amb_room(duration)[:n] * db(AMB)
    special = _window(n, GRAY_SPANS, 0.08, 0.08)
    nf, nt = NIGHT_SPAN
    night_gate = _window(n, [(nf - 4 * FRAME, nt)], 4 * FRAME, 0.08)   # 屋内底噪在入夜前 4 帧淡出
    bed_gate = _window(n, BED_SPANS, 0.08, 0.08)
    out += room * (1 - np.maximum(np.maximum(special, night_gate), bed_gate))
    for a, b in BED_SPANS:
        _place(out, a, X.amb_night(b - a) * db(AMB + 2))
    for a, b in GRAY_SPANS:
        _place(out, a, gray(X.amb_gray(b - a)) * db(AMB + 6))
    night = X.amb_night(nt - nf + 0.1) * db(AMB + 2)
    _place(out, nf, night)
    snore_end = G2.ZZZ_END + 0.1
    _place(out, nf, X.fade(X.snore(snore_end - nf), 0.05, 0.25) * db(AMB + 4))
    _ = t
    return out


def music(n: int, duration: float, spans) -> np.ndarray:
    normal, quiet = X.bgm(duration)[:n], X.bgm_quiet(duration)[:n]
    q = _window(n, [NIGHT_SPAN], 0.1, 0.1)
    track = normal * (1 - q) + quiet * q
    soft = _window(n, [(SOFT_START, duration)], 0.1, 0.1)
    track = track * (1 - soft) + X.bgm_soft(duration)[:n] * soft
    duck = speech_duck(n, spans)
    gain = db(BGM_GAP) + (db(BGM_TALK) - db(BGM_GAP)) * duck
    low = _window(n, [BGM_LOW_SPAN], 0.1, 0.1)
    gain = gain * (1 - low) + db(-30.0) * low
    lift = _window(n, [(BGM_LIFT, duration)], 0.15, 0.15)
    gain = gain * (1 - lift) + db(BGM_GAP) * lift
    stop = int(round(BGM_STOP * X.SR))
    ramp = int(0.01 * X.SR)
    gain[stop - ramp:stop] *= np.linspace(1, 0, ramp)
    gain[stop:] = 0.0
    fade_in = np.clip(np.arange(n) / (0.2 * X.SR), 0, 1)           # 片头 0.2 秒淡入
    return track * gain * fade_in


def render(duration: float) -> np.ndarray:
    """全片从 0 秒到 duration 的音效 + 环境 + BGM（不含旁白）。"""
    spans = speech_intervals()
    full = max(duration, FILM_END)
    n = int(round(full * X.SR))
    c = Cues(spans)
    group1_cues(c)
    group2_cues(c)
    group3_cues(c)
    group4_cues(c)
    out = np.zeros(n + X.SR)
    for t, x in c.items:
        _place(out, t, x)
    out = out[:n] + ambience(n, full) + music(n, full, spans)
    return (np.tanh(out * 1.1) / 1.1)[:int(round(duration * X.SR))]
