# -*- coding: utf-8 -*-
"""显示器里的聊天界面：顶栏（ai_node 头像 + 时间）、消息流、输入框。

kun 的消息靠右，AI 的消息靠左，前面是 ai_node 灰点头像。新消息从底部进来，旧消息整体上移，
超出聊天区的部分被裁掉。屏幕内容不受夜色影响（屏幕是夜里唯一的亮光）。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from canvas import SS, View, blit_rows, ease_out, hex_rgb
import glyphs as G
from study import SCREEN

SX0, SY0, SX1, SY1 = SCREEN
TOP_H = 3.0
INPUT_H = 4.0
CHAT_Y0, CHAT_Y1 = SY0 + TOP_H, SY1 - INPUT_H - 0.5
GAP = 1.0
MIN_VISIBLE = 2.0               # 被顶栏裁到只剩一条边的旧消息不画，免得像一道杂线
SLIDE = 0.1                      # 普通消息进来时旧消息上移用 3 帧；愤怒消息不滑，直接砸出来
LW = 0.5                         # 屏幕里的线宽（屏幕比房间精细一档）
ANGRY_DOT = 0.375                # 愤怒气泡汉字点阵大小（每点 0.375 逻辑像素）
ANGRY_LINES = 2                  # 愤怒气泡固定按两行高

U = {k: hex_rgb(v) for k, v in {
    "bg": "#f4f6f8", "top": "#dde3e9", "top_text": "#59626d", "line": "#b3bcc5",
    "me": "#d3e8f7", "me_line": "#7fa6c2", "ai": "#e6e9ec", "ai_line": "#a6aeb7",
    "bar_me": "#7d9bb2", "bar_ai": "#9aa2ab", "node": "#9aa0a8", "node_d": "#7b828b",
    "ink": "#18181b", "red_ink": "#4a4f57", "red": "#f04438", "white": "#ffffff", "cursor": "#3b82c4",
    "bulb": "#ffe078", "bulb_hi": "#ffffff", "bulb_base": "#a6a5ae",
}.items()}

BULB = (".###.", "#yyy#", "#wyy#", "#yyy#", ".#y#.", ".#s#.", ".###.")
BULB_PAL = {"#": U["ink"], "y": U["bulb"], "w": U["bulb_hi"], "s": U["bulb_base"]}


class Clip:
    """把 View 的 rect / blit 裁到一个世界矩形里（聊天区滚动时用）。"""

    def __init__(self, v: View, x0: float, y0: float, x1: float, y1: float):
        self.v, self.x0, self.y0, self.x1, self.y1 = v, x0, y0, x1, y1

    def rect(self, x, y, w, h, color, alpha: float = 1.0) -> None:
        xa, ya = max(x, self.x0), max(y, self.y0)
        xb, yb = min(x + w, self.x1), min(y + h, self.y1)
        if xb > xa and yb > ya:
            self.v.rect(xa, ya, xb - xa, yb - ya, color, alpha)

    def blit(self, tile, x, y, alpha: float = 1.0) -> None:
        th, tw = tile.shape[:2]
        xa, ya = max(x, self.x0), max(y, self.y0)
        xb, yb = min(x + tw / SS, self.x1), min(y + th / SS, self.y1)
        if xb <= xa or yb <= ya:
            return
        c0, r0 = round((xa - x) * SS), round((ya - y) * SS)
        c1, r1 = round((xb - x) * SS), round((yb - y) * SS)
        self.v.blit(tile[r0:r1, c0:c1], x + c0 / SS, y + r0 / SS, alpha)


FLASH = 4 / 30                   # 「这些话」点名时，红边消息整条亮红 4 帧


@dataclass(frozen=True)
class Msg:
    """who: 'me' / 'ai'。kind: 'bars' 文字条 / 'bulb' 灯泡 / 'angry' 愤怒台词 / 'red' 缩略红边。"""
    who: str
    kind: str
    bars: tuple[float, ...] = ()
    lines: tuple[str, ...] = ()
    keys: tuple[str, ...] = ()
    t_in: float = -99.0
    t_out: float = 99.0           # 愤怒气泡被下一条盖掉的时刻
    flash: tuple[float, ...] = ()  # 这些时刻起整条亮红 FLASH 秒


def flashing(m: Msg, t: float) -> bool:
    return any(f - 1e-6 <= t < f + FLASH - 1e-6 for f in m.flash)


@dataclass
class ScreenState:
    clock: str
    msgs: list[Msg] = field(default_factory=list)
    typed: float = 0.0            # 输入框里已经打了多少（逻辑像素长度）
    cursor: bool = True
    ai_typing: bool = False       # 顶栏「AI」后面的三个小点（正在输入），不占聊天区


def size(m: Msg) -> tuple[float, float]:
    if m.kind == "angry":
        step = G.CJK_PX * ANGRY_DOT
        w = max(len(s) for s in m.lines) * step
        n = max(len(m.lines), ANGRY_LINES)
        return w + 4, n * step + (n - 1) * 0.75 + 3
    if m.kind == "bulb":
        return 13.5, 5.5
    if m.kind == "dots":
        return 9, 4.5
    return max(m.bars) + 3, len(m.bars) * 2 + 1.0


def rrect(v, x, y, w, h, fill, line) -> None:
    """一格圆角的气泡底：外圈线色、里面填色。"""
    v.rect(x + LW, y, w - 2 * LW, h, line)
    v.rect(x, y + LW, w, h - 2 * LW, line)
    v.rect(x + LW, y + LW, w - 2 * LW, h - 2 * LW, fill)


def _bars(v, x, y, bars, col) -> None:
    for k, bw in enumerate(bars):
        v.rect(x, y + k * 2, bw, 1, col)


def _angry(v, x, y, w, h, m: Msg, burst: float) -> None:
    """白底红色锯齿边。burst>0 时（砸下来的第一帧）锯齿往外多张开一点。"""
    e = burst
    red, step = U["red"], 1.5
    n = int((w + 2 * e) / step)
    for k in range(n + 1):
        tx = x - e + k * step
        v.rect(tx, y - e - 1, LW * 1.5, 1, red)
        v.rect(tx + 0.75, y + h + e, LW * 1.5, 1, red)
    n = int((h + 2 * e) / step)
    for k in range(n + 1):
        ty = y - e + k * step
        v.rect(x - e - 1, ty, 1, LW * 1.5, red)
        v.rect(x + w + e, ty + 0.75, 1, LW * 1.5, red)
    v.rect(x - e, y - e, w + 2 * e, h + 2 * e, red)
    v.rect(x - e + 0.75, y - e + 0.75, w + 2 * e - 1.5, h + 2 * e - 1.5, U["white"])
    step_c = G.CJK_PX * ANGRY_DOT
    text_h = len(m.lines) * step_c + (len(m.lines) - 1) * 0.75
    ty = y + (h - text_h) / 2                       # 一行的气话在两行高的气泡里上下居中
    for k, line in enumerate(m.lines):
        colors = _key_colors(line, m.keys)
        G.draw_cjk_line(v, line, x + 2, ty + k * (step_c + 0.75), colors, ANGRY_DOT)


def _key_colors(line: str, keys: tuple[str, ...]) -> list:
    cols = [U["ink"]] * len(line)
    for key in keys:
        i = line.find(key)
        if i >= 0:
            for j in range(i, i + len(key)):
                cols[j] = U["red"]
    return cols


def _red_thumb(v, x, y, w, h, bars, lit: bool = False) -> None:
    """镜头 3 的消息流缩略：红边白底，里面是深色文字条。lit 时整条亮红、字条反白。"""
    v.rect(x, y, w, h, U["red"])
    if not lit:
        v.rect(x + LW, y + LW, w - 2 * LW, h - 2 * LW, U["white"])
    _bars(v, x + 1.5, y + 1, bars, U["white"] if lit else U["red_ink"])


def draw_msg(v, m: Msg, x: float, y: float, t: float) -> None:
    w, h = size(m)
    age = t - m.t_in
    if m.who == "ai":
        v.rect(SX0 + 1, y + h - 3, 2.5, 3, U["node_d"])              # ai_node 头像
        v.rect(SX0 + 1.5, y + h - 3.5, 1.5, 4, U["node_d"])
        v.rect(SX0 + 1.5, y + h - 2.5, 1.5, 2, U["node"])
    if m.kind == "angry":
        burst = 1.2 if 0 <= age < 1 / 30 else 0.5 if 0 <= age < 2 / 30 else 0.0
        _angry(v, x, y, w, h, m, burst)
        return
    if m.kind == "red":
        _red_thumb(v, x, y, w, h, m.bars, flashing(m, t))
        return
    fill, line = (U["me"], U["me_line"]) if m.who == "me" else (U["ai"], U["ai_line"])
    rrect(v, x, y, w, h, fill, line)
    if m.kind == "bulb":
        blit_rows(v, BULB, BULB_PAL, x + 1.25, y + 0.5, 1.0, 0.625)
        _bars(v, x + 5.5, y + 1.5, (6.5, 4.5), U["bar_me"])
    else:
        _bars(v, x + 1.5, y + 1.0, m.bars, U["bar_me"] if m.who == "me" else U["bar_ai"])


def _pad(m: Msg) -> float:
    """愤怒气泡的锯齿边画在气泡外面一格，排版时要把这一格算进去。"""
    return 1.0 if m.kind == "angry" else 0.0


def _top_bar(v: View, s: ScreenState, t: float) -> None:
    v.rect(SX0, SY0, SX1 - SX0, TOP_H, U["top"])
    v.rect(SX0, SY0 + TOP_H - LW, SX1 - SX0, LW, U["line"])
    v.rect(SX0 + 1.5, SY0 + 0.75, 1.25, 1.25, U["node"])              # 顶栏的 ai_node
    G.draw_small(v, "AI", SX0 + 3.5, SY0 + 0.5, U["top_text"], 0.375)
    if s.ai_typing:                                                   # AI 正在输入：三个点轮流抬起
        for k in range(3):
            up = 0.25 if int(t / 0.15) % 3 == k else 0.0
            v.rect(SX0 + 6.75 + k * 1.25, SY0 + 1.5 - up, 0.75, 0.75, U["top_text"])
    cw = G.small_width(s.clock) * 0.375
    G.draw_small(v, s.clock, SX1 - 1.5 - cw, SY0 + 0.5, U["top_text"], 0.375)


def _chat(v: View, s: ScreenState, t: float) -> None:
    clip = Clip(v, SX0, CHAT_Y0, SX1, CHAT_Y1)
    live = [m for m in s.msgs if m.t_in <= t < m.t_out]
    bottom = CHAT_Y1 - 0.5
    if live and live[-1].kind == "bars" and t - live[-1].t_in < SLIDE:
        bottom += (1 - ease_out((t - live[-1].t_in) / SLIDE)) * (size(live[-1])[1] + GAP)
    for m in reversed(live):
        w, h = size(m)
        y = bottom - _pad(m) - h
        if y + h - CHAT_Y0 < MIN_VISIBLE:
            break
        x = SX1 - 2.5 - w if m.who == "me" else SX0 + 5
        draw_msg(clip, m, x, y, t)
        bottom = y - _pad(m) - GAP


def _input_box(v: View, s: ScreenState) -> None:
    iy = SY1 - INPUT_H
    rrect(v, SX0 + 1.5, iy, SX1 - SX0 - 3, INPUT_H - 1, U["white"], U["line"])
    typed = min(s.typed, SX1 - SX0 - 9)
    if typed > 0:
        v.rect(SX0 + 3, iy + 1, typed, 1, U["bar_me"])
    if s.cursor:
        v.rect(SX0 + 3.25 + typed, iy + 0.5, LW, 2, U["cursor"])


def draw_screen(v: View, s: ScreenState, t: float) -> None:
    v.rect(SX0, SY0, SX1 - SX0, SY1 - SY0, U["bg"])
    _top_bar(v, s, t)
    _chat(v, s, t)
    _input_box(v, s)
