# -*- coding: utf-8 -*-
"""成片：按全局帧号渲染，一次渲染可以同时写出几个文件（某一组 + 连贯版）。

用法：
  python build.py --group 2                 只出第二组
  python build.py --group 2 --continuous    同时出第二组和「镜头 1 到本组末」的连贯版
  python build.py --remux 1                 第一组画面不变，只把音轨换成全片音轨里的同一段
输出：视频/输出/<组名>/<版本>/<组名>_<版本>.mp4 与同名 .srt
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cues  # noqa: E402
import film  # noqa: E402
import sfx  # noqa: E402
import subtitles as SB  # noqa: E402
from canvas import OUT_H, OUT_W  # noqa: E402

ROOT = HERE.parents[1]
AUDIO = ROOT / "audio" / "ai调侃.mp3"
OUT_ROOT = ROOT / "视频" / "输出"
TMP = ROOT / "视频" / "过程文件" / "临时渲染"
FPS = film.FPS
VOICE_GAIN_DB = 3.0


# ---------------------------------------------------------------- 音频
def full_mix(end: float) -> np.ndarray:
    """全片混音（旁白 + 音效 + 环境 + BGM），48kHz 立体声 int16。限幅器连续跑完全片，切段处没有接缝。"""
    TMP.mkdir(parents=True, exist_ok=True)
    fx_wav, mix_wav = TMP / "全片_音效.wav", TMP / "全片_混音.wav"
    pcm = (np.clip(cues.render(end), -1, 1) * 32767).astype(np.int16)
    with wave.open(str(fx_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sfx.SR)
        w.writeframes(pcm.tobytes())
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(AUDIO), "-i", str(fx_wav),
        "-filter_complex",
        f"[0:a]aresample=48000,apad,volume={VOICE_GAIN_DB}dB[v];"
        "[v][1:a]amix=inputs=2:normalize=0:duration=shortest,alimiter=limit=0.95[out]",
        "-map", "[out]", "-ac", "2", "-ar", "48000", "-t", f"{end}", str(mix_wav),
    ], check=True)
    with wave.open(str(mix_wav), "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2)
    return data


def write_slice(mix: np.ndarray, f0: int, f1: int, path: Path) -> Path:
    s0, s1 = round(f0 / FPS * sfx.SR), round(f1 / FPS * sfx.SR)
    seg = mix[s0:s1]
    if len(seg) < s1 - s0:
        seg = np.concatenate([seg, np.zeros((s1 - s0 - len(seg), 2), np.int16)])
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sfx.SR)
        w.writeframes(np.ascontiguousarray(seg).tobytes())
    return path


# ---------------------------------------------------------------- 视频
_W: dict = {}


def _init_worker(sub_cues: list[dict]) -> None:
    _W["subs"] = SB.SubtitleLayer(sub_cues)


def _frame(i: int) -> bytes:
    t = film.frame_time(i)
    return _W["subs"].apply(film.render(t), t).tobytes()


def encoder(out: Path, audio: Path, n_frames: int) -> subprocess.Popen:
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio), "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-tune", "animation", "-c:a", "aac", "-b:a", "192k",
        "-t", f"{n_frames / FPS:.6f}", "-movflags", "+faststart", str(out),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def output_path(name: str, version: str, ext: str = ".mp4") -> Path:
    d = OUT_ROOT / name / version
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{name}_{version}{ext}"


def build(targets: list[tuple[str, int, int]], version: str) -> None:
    end_frame = max(f1 for _, _, f1 in targets)
    end = end_frame / FPS
    sub_cues = SB.subtitle_cues(end, film.CUTS)
    mix = full_mix(end)
    procs = []
    for name, f0, f1 in targets:
        mp4 = output_path(name, version)
        SB.write_srt(sub_cues, mp4.with_suffix(".srt"), f0 / FPS, f1 / FPS)
        wav = write_slice(mix, f0, f1, TMP / f"{name}_{version}.wav")
        procs.append((name, f0, f1, encoder(mp4, wav, f1 - f0), mp4))
    start = min(f0 for _, f0, _ in targets)
    t0 = time.time()
    workers = max(1, (os.cpu_count() or 2) - 2)
    with mp.Pool(workers, initializer=_init_worker, initargs=(sub_cues,)) as pool:
        for k, data in enumerate(pool.imap(_frame, range(start, end_frame), chunksize=4)):
            i = start + k
            for _, f0, f1, proc, _ in procs:
                if f0 <= i < f1:
                    proc.stdin.write(data)
            if k % (FPS * 3) == 0:
                print(f"  帧 {i} ({i / FPS:5.2f}s)   {time.time() - t0:5.1f}s", flush=True)
    for name, _, _, proc, mp4 in procs:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg 编码失败：{name}")
        print(f"done: {mp4}")
    print(f"总耗时 {time.time() - t0:.1f}s")


def remux(group: int, src_version: str, version: str) -> None:
    """画面直接复制，只替换音轨。"""
    f0, f1, name = film.GROUPS[group]
    mix = full_mix(f1 / FPS)
    wav = write_slice(mix, f0, f1, TMP / f"{name}_{version}.wav")
    src = output_path(name, src_version)
    dst = output_path(name, version)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-i", str(wav),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(dst)], check=True)
    SB.write_srt(SB.subtitle_cues(f1 / FPS, film.CUTS), dst.with_suffix(".srt"), f0 / FPS, f1 / FPS)
    print(f"done: {dst}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", type=int, nargs="+")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--version", default="v01")
    ap.add_argument("--remux", type=int)
    ap.add_argument("--src-version", default="v01")
    a = ap.parse_args()
    if a.remux:
        remux(a.remux, a.src_version, a.version)
        return
    targets = [(name, f0, f1) for f0, f1, name in (film.GROUPS[g] for g in a.group)]
    if a.continuous:
        last = max(a.group)
        last_shot = {1: 4, 2: 8, 3: 12, 4: 17}[last]   # 连贯版从第 0 帧出到本组末帧
        targets.append((f"连贯版_镜头1-{last_shot}", 0, film.GROUPS[last][1]))
    build(targets, a.version)


if __name__ == "__main__":
    main()
