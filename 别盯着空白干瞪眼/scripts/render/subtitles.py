"""字幕：按逐块时间分行，长块在分号、冒号或逗号处拆开；时间取逐字时间。

样式与样片一致：微软雅黑粗体 46px，白字黑描边，底部居中。只在 1920×1080 的成片上画。
"""

from __future__ import annotations

import os
import json
import re
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from core import INK, OUT_H, OUT_W, ROOT

FONT_PATH = os.environ.get("VIDEO_FONT_SANS_BOLD", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
MAX_CHARS = 26  # 超过就拆行
PUNCT = "，。；：？！、…,.;:?!"


@dataclass(frozen=True)
class Line:
    start: float
    end: float
    text: str


def _blocks() -> list[tuple[float, float, str]]:
    md = (ROOT / "transcripts" / "逐块时间.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*\d+\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*[\d.]+\s*\|\s*(.+?)\s*\|\s*$", md, re.M)
    return [(float(a), float(b), txt) for a, b, txt in rows]


def _split(text: str) -> list[str]:
    """长句拆成不超过 MAX_CHARS 的几段，优先在 ；： 处断，其次在 ， 处断。"""
    if len(text) <= MAX_CHARS:
        return [text]
    for marks in ("；：", "，？"):
        parts = re.split(f"(?<=[{marks}])", text)
        parts = [p for p in parts if p]
        if len(parts) > 1:
            out: list[str] = []
            for p in parts:
                if out and len(out[-1]) + len(p) <= MAX_CHARS:
                    out[-1] += p
                else:
                    out.append(p)
            if all(len(p) <= MAX_CHARS for p in out):
                return out
            return [q for p in out for q in _split(p)] if len(out) > 1 else out
    return [text]


@lru_cache(maxsize=1)
def lines() -> tuple[Line, ...]:
    words = json.loads((ROOT / "transcripts" / "逐字时间.json").read_text(encoding="utf-8"))
    wi = 0
    result: list[Line] = []
    for b_start, b_end, text in _blocks():
        segs = _split(text)
        for si, seg in enumerate(segs):
            seg_words = []
            i = 0
            core_txt = "".join(ch for ch in seg if ch not in PUNCT)
            while i < len(core_txt) and wi < len(words):
                tok = words[wi]["text"]
                seg_words.append(words[wi])
                i += len(tok)
                wi += 1
            s = b_start if si == 0 else seg_words[0]["start"] - 0.06
            e = b_end if si == len(segs) - 1 else seg_words[-1]["end"] + 0.12
            result.append(Line(round(s, 3), round(e, 3), seg))
    # 拆出来的上一行不能拖进下一行（117.32 那块曾经重叠 0.18 秒）
    clamped = [Line(a.start, min(a.end, b.start), a.text) for a, b in zip(result, result[1:])]
    return tuple(clamped + result[-1:])


@lru_cache(maxsize=1)
def _font() -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, 46)


def draw(frame: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(frame)
    for ln in lines():
        if ln.start <= t < ln.end:
            tw = d.textlength(ln.text, font=_font())
            d.text(((OUT_W - tw) / 2, OUT_H - 112), ln.text, font=_font(), fill="#ffffff", stroke_width=4, stroke_fill=INK)
            return


if __name__ == "__main__":
    for ln in lines():
        print(f"{ln.start:7.2f} {ln.end:7.2f}  {ln.text}")
