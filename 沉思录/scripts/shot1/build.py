# -*- coding: utf-8 -*-
"""分镜 1 成片：逐帧渲染 0–22.00 秒 → 叠字幕 → 混旁白与像素音效 → MP4。

用法：python -I scripts/shot1/build.py [--preview]   （--preview 只渲染 15fps 快速预览）
输出：视频/输出/分镜1_样片.mp4、视频/输出/分镜1_字幕.srt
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
import draw as D  # noqa: E402
import scene as SC  # noqa: E402
import sfx  # noqa: E402
import timeline as T  # noqa: E402

ROOT = HERE.parent.parent
AUDIO = ROOT / "audio" / "沉思录1.0.mp3"
ALIGN = ROOT / "transcripts" / "alignment_chars_corrected.json"
TEXT = ROOT / "transcripts" / "沉思录1.0_句首时间.txt"
OUT_DIR = ROOT / "视频" / "输出"
TMP = HERE / "_build"
END = T.DURATION              # 22.00：第 9 句「但两千年前…」从 22.00 开始，这里截止
VOICE_GAIN_DB = 3.0            # 单声道转立体声会降 3dB，补回原录音响度
SFX_GAIN_DB = -9.0            # 音效压在旁白下面，不抢人声
FONT = os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")


# ---------------------------------------------------------------- 字幕
def load_sentences(end: float) -> list[dict]:
    """句子文本取自句首时间稿，起止时间取自逐字对齐（首字起、末字止）。"""
    chars = [c for c in json.loads(ALIGN.read_text(encoding="utf-8")) if re.match(r"\w", c["text"])]
    out, i = [], 0
    for line in TEXT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\[(\d+):(\d+\.\d+)\]\s*(.*)", line.strip())
        if not m:
            continue
        text = m[3]
        k = len(re.findall(r"\w", text))
        seg = chars[i:i + k]
        i += k
        if seg[0]["start_time"] >= end:
            break
        out.append({"text": text, "start": seg[0]["start_time"], "end": seg[-1]["end_time"]})
    return out


def split_lines(text: str, max_len: int = 16) -> list[str]:
    """超过一行时在逗号处断开；行尾的 ，。不显示，？保留。"""
    clean = text.rstrip("，。")
    if len(clean) <= max_len:
        return [clean]
    best = None
    for m in re.finditer("，", clean):
        a, b = clean[:m.start()], clean[m.end():]
        score = abs(len(a) - len(b))
        if len(a) <= max_len and len(b) <= max_len and (best is None or score < best[0]):
            best = (score, [a, b])
    if best:
        return best[1]
    half = (len(clean) + 1) // 2
    return [clean[:half], clean[half:]]


def subtitle_cues(end: float) -> list[dict]:
    cues = []
    sents = load_sentences(end)
    for j, s in enumerate(sents):
        nxt = sents[j + 1]["start"] if j + 1 < len(sents) else end
        cues.append({"lines": split_lines(s["text"]), "start": s["start"],
                     "end": min(s["end"] + 0.15, nxt - 0.02)})
    return cues


def write_srt(cues: list[dict], path: Path) -> None:
    def ts(t: float) -> str:
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    blocks = [f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n" + "\n".join(c["lines"]) + "\n"
              for i, c in enumerate(cues, 1)]
    path.write_text("\n".join(blocks), encoding="utf-8")


class SubtitleLayer:
    """把每条字幕预先画成 RGBA 图层（描边 + 阴影，无底框），渲染时按淡入淡出叠加。"""

    def __init__(self, cues: list[dict]):
        font = ImageFont.truetype(FONT, 50)
        try:
            font.set_variation_by_name("Medium")
        except Exception:  # noqa: BLE001 —— 可变字体不支持时退回默认字重
            pass
        self.cues = cues
        self.layers = []
        for c in cues:
            img = Image.new("RGBA", (SC.OUT_W, SC.OUT_H), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            line_h = 68
            last_center = 985
            y0 = last_center - line_h * (len(c["lines"]) - 1)
            for k, line in enumerate(c["lines"]):
                w = d.textlength(line, font=font)
                x, y = (SC.OUT_W - w) / 2, y0 + k * line_h - 30
                d.text((x + 3, y + 4), line, font=font, fill=(10, 8, 12, 150))
                d.text((x, y), line, font=font, fill=(242, 238, 230, 255),
                       stroke_width=3, stroke_fill=(24, 20, 28, 255))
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
    TMP.mkdir(exist_ok=True)
    sfx_wav = TMP / "sfx.wav"
    data = sfx.render(end)
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(sfx_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sfx.SR)
        w.writeframes(pcm.tobytes())
    mix = TMP / "mix.wav"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-t", f"{end}", "-i", str(AUDIO), "-i", str(sfx_wav),
        "-filter_complex",
        f"[0:a]aresample=48000,volume={VOICE_GAIN_DB}dB[v];"
        f"[1:a]volume={SFX_GAIN_DB}dB[s];"
        "[v][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[out]",
        "-map", "[out]", "-ac", "2", "-ar", "48000", str(mix),
    ], check=True)
    return mix


# ---------------------------------------------------------------- 视频
_W: dict = {}


def _init_worker(cues: list[dict]) -> None:
    _W["bg"] = SC.build_background()
    _W["subs"] = SubtitleLayer(cues)


def _frame(t: float) -> bytes:
    frame = D.render(T.state_at(t), _W["bg"])
    return _W["subs"].apply(frame, t).tobytes()


def build(preview: bool) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fps = 15 if preview else T.FPS
    cues = subtitle_cues(END)
    write_srt(cues, OUT_DIR / "分镜1_字幕.srt")
    mix = build_audio(END)
    out = OUT_DIR / ("分镜1_样片_预览.mp4" if preview else "分镜1_样片.mp4")
    n = int(round(END * fps))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SC.OUT_W}x{SC.OUT_H}", "-r", str(fps), "-i", "-",
        "-i", str(mix),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-tune", "animation", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    workers = max(1, (os.cpu_count() or 2) - 1)
    with mp.Pool(workers, initializer=_init_worker, initargs=(cues,)) as pool:
        for i, data in enumerate(pool.imap(_frame, [i / fps for i in range(n)], chunksize=4)):
            proc.stdin.write(data)
            if i % (fps * 2) == 0:
                print(f"  {i / fps:5.1f}s / {END:.1f}s   {time.time() - t0:5.1f}s elapsed", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg 编码失败")
    print(f"done: {out}  ({time.time() - t0:.1f}s)")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    build(ap.parse_args().preview)
