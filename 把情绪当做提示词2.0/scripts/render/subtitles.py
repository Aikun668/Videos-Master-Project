# -*- coding: utf-8 -*-
"""字幕：按逐字时间生成单行字幕条（长句在标点处拆成几条），画成 RGBA 图层叠到画面上。

拆行、对齐、图层的写法原样取自《AI调侃》scripts/render/subtitles.py。本片没有逐句时间，
句子从 transcripts/确认正文.txt 按 。？！ 切出来，再用逐字时间对齐。
"""
from __future__ import annotations

import os
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from canvas import OUT_H, OUT_W

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "transcripts" / "确认正文.txt"
WORDS = ROOT / "transcripts" / "逐字时间.json"
FONT = os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
FADE = 0.12
FPS = 30


def text_width(s: str) -> float:
    """按显示宽度计：汉字和全角标点算 1，英文字母、数字、空格算 0.55。"""
    return sum(0.55 if ord(c) < 128 else 1.0 for c in s)


def split_lines(text: str, max_w: float = 20) -> list[str]:
    """一行放不下时在标点处断成两行，选两行宽度最接近的断点，不在英文单词中间断。"""
    clean = text.rstrip("，。；")
    if text_width(clean) <= max_w:
        return [clean]
    best = None
    for m in re.finditer("[，、：；]", clean):
        keep = 1 if m[0] == "：" else 0
        a, b = clean[:m.start() + keep], clean[m.end():].lstrip()
        score = abs(text_width(a) - text_width(b))
        if best is None or score < best[0]:
            best = (score, [a, b])
    if best:
        return best[1]
    half = (len(clean) + 1) // 2
    return [clean[:half], clean[half:]]


def _norm(s: str) -> str:
    """只留字母、数字和汉字，用来把句子文本和逐字时间里的词对齐。"""
    return "".join(c.lower() for c in s if c.isalnum())


def sentences() -> list[dict]:
    """确认正文按 。？！ 切句（标点留在句尾），每句是 {"text": ...}。"""
    text = SCRIPT.read_text(encoding="utf-8")
    pattern = "[^。？！\\n]+[。？！]?"
    return [{"text": m.strip()} for m in re.findall(pattern, text) if m.strip()]


def _char_times(rows: list[dict]) -> list[list[tuple[float, float]]]:
    """每句里每个有效字符（_norm 之后）所在词的 (开始, 结束)。词按顺序逐句消耗，对不上就报错。"""
    words = json.loads(WORDS.read_text(encoding="utf-8"))
    out, k = [], 0
    for r in rows:
        target, got, times = _norm(r["text"]), "", []
        while len(got) < len(target):
            if k >= len(words):
                raise ValueError(f"逐字时间不够对齐这句：{r['text']}")
            w = _norm(words[k]["text"])
            got += w
            times += [(words[k]["start"], words[k]["end"])] * len(w)
            k += 1
        if got != target:
            raise ValueError(f"逐字时间与句子对不上：{r['text']} ≠ {got}")
        out.append(times)
    return out


def _until(rows: list[dict], end: float) -> list[dict]:
    """只取到 end 为止的句子（后面的句子不用对齐，也就不受标题卡 Prompt/提示词 那处出入影响）。"""
    words = json.loads(WORDS.read_text(encoding="utf-8"))
    out, k = [], 0
    for r in rows:
        if k >= len(words) or words[k]["start"] >= end:
            break
        out.append(r)
        k += len(_norm(r["text"])) and _count_words(words, k, _norm(r["text"]))
    return out


def _count_words(words: list[dict], k: int, target: str) -> int:
    got, n = "", 0
    while len(got) < len(target) and k + n < len(words):
        got += _norm(words[k + n]["text"])
        n += 1
    return n


def _pack(pieces: list[str], max_w: float) -> list[list[str]]:
    """把按标点切开的小段拼成若干行：行数最少，其次让最长的一行尽量短。单段超宽时单独成行。"""
    n = len(pieces)
    best: list[tuple[int, float, int] | None] = [(0, 0.0, -1)] + [None] * n
    for i in range(1, n + 1):
        for j in range(i):
            w = text_width("".join(pieces[j:i]).strip())
            if best[j] is None or (w > max_w and i - j > 1):
                continue
            cand = (best[j][0] + 1, max(best[j][1], w), j)
            if best[i] is None or cand[:2] < best[i][:2]:
                best[i] = cand
    lines, i = [], n
    while i > 0:
        j = best[i][2]
        lines.append(pieces[j:i])
        i = j
    return lines[::-1]


def sentence_lines(text: str, times: list[tuple[float, float]], max_w: float = 20) -> list[dict]:
    """一句拆成几条单行字幕：在标点处切段、拼行，每行的时间取它第一个字的开始到最后一个字的结束。"""
    pieces = [p for p in re.split(r"(?<=[，、：；。？！])", text) if p.strip()]
    out, pos = [], 0
    for group in _pack(pieces, max_w):
        raw = "".join(group)
        n = len(_norm(raw))
        line = raw.strip().rstrip("，。；、")
        out.append({"lines": [line], "start": times[pos][0], "end": times[pos + n - 1][1]})
        pos += n
    return out


def subtitle_cues(end: float, cuts: tuple[float, ...] = ()) -> list[dict]:
    """字幕时间只由全片逐字时间决定，与分组无关，所以任意两组在接头处的字幕状态都连续。

    每条字幕只有一行：长句在标点处拆成几条，念到哪一段显示哪一段，下一段出来前上一段先消失。
    cuts 是组与组的接头时刻。换句的交接点离某个接头不到 1 帧时，直接在接头那一帧硬切，
    不让上一句的淡出尾巴留在新场景的第一帧上。"""
    rows = _until(sentences(), end)
    raw = [c for r, times in zip(rows, _char_times(rows)) for c in sentence_lines(r["text"], times)]
    out = []
    for i, c in enumerate(raw):
        if c["start"] >= end:
            break
        nxt = raw[i + 1]["start"] if i + 1 < len(raw) else end
        out.append({**c, "end": min(c["end"] + 0.15, nxt - 0.02, end)})
    # 显示窗口：前后各 FADE 秒淡入淡出；相邻两条挨得近时在中点交接，前一条完全消失后一条才出现
    for c in out:
        c["from"], c["to"] = max(0.0, c["start"] - FADE), c["end"] + FADE
        for cut in cuts:            # 这句已经念完、尾巴拖过了切镜点：在切镜那一帧一起消失
            if c["end"] - 0.15 <= cut < c["to"] and c["start"] < cut:
                c["end"] = c["to"] = cut
    for a, b in zip(out, out[1:]):
        if a["to"] > b["from"] and b["start"] - a["end"] < 2 / FPS:
            # 两句几乎连着念：在新句起音的那一帧硬换，和画面上的卡点同一帧，不落后一帧
            f = math.floor(b["start"] * FPS + 1e-6) / FPS
            a["end"] = a["to"] = min(a["end"], f)
            b["from"] = b["start"] = f
        elif a["to"] > b["from"]:
            m = (a["end"] + b["start"]) / 2
            a["to"], b["from"] = m, m
            cut = next((c for c in cuts if abs(c - m) < 1 / 30), None)
            if cut is not None:
                a["end"] = a["to"] = min(a["end"], cut)
                b["from"] = b["start"] = cut
    return out


def write_srt(cues: list[dict], path: Path, t0: float, t1: float) -> None:
    def ts(t: float) -> str:
        ms = int(round(max(t, 0) * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    blocks = []
    for c in cues:
        a, b = max(c["start"], t0), min(c["end"], t1)
        if b - a >= 0.1:            # 跨组只剩零点几帧的尾巴不写进 srt
            blocks.append(f"{len(blocks) + 1}\n{ts(a - t0)} --> {ts(b - t0)}\n" + "\n".join(c["lines"]) + "\n")
    path.write_text("\n".join(blocks), encoding="utf-8")


class SubtitleLayer:
    """每条字幕预先画成 RGBA 图层（描边 + 阴影），按 0.12 秒淡入淡出叠加。

    只保存字幕所在的那一小块（裁到不透明像素的外框），uint8 存储。整屏 float32 图层每条要 33 MB，
    十几条乘上十几个渲染进程会占满内存。"""

    def __init__(self, cues: list[dict]):
        font = ImageFont.truetype(FONT, 50)
        try:
            font.set_variation_by_name("Medium")
        except Exception:  # noqa: BLE001 —— 可变字体不支持时用默认字重
            pass
        self.cues, self.layers = cues, []
        for c in cues:
            img = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            line_h, last_center = 68, 1000
            y0 = last_center - line_h * (len(c["lines"]) - 1)
            for k, line in enumerate(c["lines"]):
                w = d.textlength(line, font=font)
                x, y = (OUT_W - w) / 2, y0 + k * line_h - 30
                d.text((x + 3, y + 4), line, font=font, fill=(10, 8, 12, 150))
                d.text((x, y), line, font=font, fill=(255, 255, 255, 255),
                       stroke_width=4, stroke_fill=(24, 24, 27, 255))
            arr = np.asarray(img)
            ys, xs = np.nonzero(arr[..., 3])
            y_a, y_b, x_a, x_b = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            self.layers.append((y_a, x_a, np.ascontiguousarray(arr[y_a:y_b, x_a:x_b])))

    def apply(self, frame: np.ndarray, t: float) -> np.ndarray:
        for c, (y0, x0, layer) in zip(self.cues, self.layers):
            if c["from"] <= t < c["to"]:
                fin = 1.0 if c["start"] <= c["from"] else (t - c["from"]) / (c["start"] - c["from"])
                fout = 1.0 if c["to"] <= c["end"] else (c["to"] - t) / max(c["to"] - c["end"], 1e-3)
                a = min(1.0, fin, fout)
                if a <= 0:
                    continue
                h, w = layer.shape[:2]
                frame = frame.copy() if not frame.flags.writeable else frame
                region = frame[y0:y0 + h, x0:x0 + w]
                alpha = layer[..., 3:4].astype(np.float32) / 255.0 * a
                region[:] = (region * (1 - alpha) + layer[..., :3].astype(np.float32) * alpha).astype(np.uint8)
        return frame
