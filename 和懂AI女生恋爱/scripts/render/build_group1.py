# -*- coding: utf-8 -*-
"""第一组（镜头 1–4，0.00–14.92 秒）成片：逐帧渲染 → 叠字幕 → 混旁白、音效、BGM → MP4。

用法：python build_group1.py [--preview]   （--preview 渲染 15fps 快速版）
输出：视频/输出/第一组_镜头1-4/v01/第一组_镜头1-4_v01.mp4（及字幕 .srt）
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cues  # noqa: E402
import group1  # noqa: E402
import sfx  # noqa: E402
from canvas import OUT_H, OUT_W  # noqa: E402

ROOT = HERE.parents[1]
AUDIO = ROOT / "audio" / "ai调侃.mp3"
SENTENCES = ROOT / "transcripts" / "逐句时间.json"
VERSION = "v01"
OUT_DIR = ROOT / "视频" / "输出" / "第一组_镜头1-4" / VERSION
TMP = ROOT / "视频" / "过程文件" / "临时渲染"
FPS = 30
END = group1.END
VOICE_GAIN_DB = 3.0
FONT = os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")


# ---------------------------------------------------------------- 字幕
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


def subtitle_cues(end: float) -> list[dict]:
    rows = json.loads(SENTENCES.read_text(encoding="utf-8"))
    out = []
    for i, r in enumerate(rows):
        if r["start"] >= end:
            break
        nxt = rows[i + 1]["start"] if i + 1 < len(rows) else end
        out.append({"lines": split_lines(r["text"]), "start": r["start"],
                    "end": min(r["end"] + 0.15, nxt - 0.02, end)})
    return out


def write_srt(cs: list[dict], path: Path) -> None:
    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    path.write_text("\n".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n" + "\n".join(c["lines"]) + "\n"
                              for i, c in enumerate(cs, 1)), encoding="utf-8")


class SubtitleLayer:
    """每条字幕预先画成 RGBA 图层（描边 + 阴影），按 0.12 秒淡入淡出叠加。"""

    def __init__(self, cs: list[dict]):
        font = ImageFont.truetype(FONT, 50)
        try:
            font.set_variation_by_name("Medium")
        except Exception:  # noqa: BLE001 —— 可变字体不支持时用默认字重
            pass
        self.cues, self.layers = cs, []
        for c in cs:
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
            self.layers.append(np.asarray(img).astype(np.float32))

    def apply(self, frame: np.ndarray, t: float) -> np.ndarray:
        for c, layer in zip(self.cues, self.layers):
            if c["start"] - 0.12 <= t <= c["end"] + 0.12:
                a = min(1.0, (t - (c["start"] - 0.12)) / 0.12, ((c["end"] + 0.12) - t) / 0.12)
                alpha = layer[..., 3:4] / 255.0 * max(0.0, a)
                frame = (frame * (1 - alpha) + layer[..., :3] * alpha).astype(np.uint8)
        return frame


# ---------------------------------------------------------------- 音频
def build_audio(end: float) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    fx_wav = TMP / "第一组_音效.wav"
    pcm = (np.clip(cues.render(end), -1, 1) * 32767).astype(np.int16)
    with wave.open(str(fx_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sfx.SR)
        w.writeframes(pcm.tobytes())
    mix = TMP / "第一组_混音.wav"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-t", f"{end}", "-i", str(AUDIO), "-i", str(fx_wav),
        "-filter_complex",
        f"[0:a]aresample=48000,volume={VOICE_GAIN_DB}dB[v];"
        "[v][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[out]",
        "-map", "[out]", "-ac", "2", "-ar", "48000", str(mix),
    ], check=True)
    return mix


# ---------------------------------------------------------------- 视频
_W: dict = {}


def _init_worker(cs: list[dict]) -> None:
    _W["subs"] = SubtitleLayer(cs)


def _frame(t: float) -> bytes:
    return _W["subs"].apply(group1.render(t), t).tobytes()


def build(preview: bool) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fps = 15 if preview else FPS
    cs = subtitle_cues(END)
    write_srt(cs, OUT_DIR / f"第一组_镜头1-4_{VERSION}.srt")
    mix = build_audio(END)
    out = OUT_DIR / f"第一组_镜头1-4_{VERSION}{'_预览' if preview else ''}.mp4"
    n = int(round(END * fps))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-",
        "-i", str(mix), "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-tune", "animation", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    workers = max(1, (os.cpu_count() or 2) - 2)
    with mp.Pool(workers, initializer=_init_worker, initargs=(cs,)) as pool:
        for i, data in enumerate(pool.imap(_frame, [i / fps for i in range(n)], chunksize=4)):
            proc.stdin.write(data)
            if i % (fps * 3) == 0:
                print(f"  {i / fps:5.1f}s / {END:.2f}s   {time.time() - t0:5.1f}s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg 编码失败")
    print(f"done: {out}  ({time.time() - t0:.1f}s)")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    build(ap.parse_args().preview)
