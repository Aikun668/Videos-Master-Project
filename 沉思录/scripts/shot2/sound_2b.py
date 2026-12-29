"""截取 29.60–42.32 秒原旁白，用镜头 1 的振荡器和 2A 的纸笔音色配动作。"""

from __future__ import annotations

import subprocess
import wave

import numpy as np

import scene_2b as scene
from scene_2b import slip
import sound_2a as shared


SR = shared.SR
SAMPLES = round((scene.END - scene.START) * SR)


def narration(start_time=scene.START, samples=SAMPLES):
    start = round(start_time * SR)
    trim = f"aresample={SR},atrim=start_sample={start}:end_sample={start + samples},asetpts=PTS-STARTPTS"
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(shared.AUDIO),
            "-af",
            trim,
            "-ac",
            "1",
            "-c:a",
            "pcm_f32le",
            "-f",
            "f32le",
            "-",
        ]
    )
    voice = np.frombuffer(raw, dtype="<f4")
    if voice.size != samples:
        raise ValueError(f"旁白采样数异常 {voice.size} / {samples}")
    return voice


def ember(index):
    duration = 0.16
    n = round(duration * SR)
    sweep = np.linspace(555 + 45 * index, 760 + 45 * index, n)
    return (
        shared.triangle(sweep, duration) + 0.42 * shared.grain(duration, 5400, 120 + index)
    ) * shared.env(n, 0.008, 0.033)


def check_stroke(index):
    first, last = slip.STROKES[index]
    duration = (last - first) / scene.FPS
    texture = shared.grain(duration, 5400 + 170 * index, 126 + index)
    phase = np.arange(len(texture)) / len(texture)
    # 勾先落笔、稍停，再提腕斜着划出长笔。
    envelope = np.interp(
        phase, (0.0, 0.07, 0.24, 0.32, 0.40, 0.77, 0.97, 1.0), (0.0, 0.81, 0.74, 0.25, 0.78, 1.0, 0.20, 0.0)
    )
    return texture * envelope


def mix_events(voice, events):
    windows = voice[: voice.size // 1920 * 1920].reshape(-1, 1920)
    energy = np.sqrt(np.mean(windows**2, axis=1))
    reference = np.percentile(energy[energy > 0.012], 65)
    fx = np.zeros((len(voice), 2), np.float32)

    def add(frame, sound, relative_db, pan):
        rms = max(1e-9, np.sqrt(np.mean(sound**2)))
        gain = min(reference * 10 ** (relative_db / 20) / rms, 0.105 / max(1e-9, np.max(abs(sound))))
        direction = (pan + 1) * np.pi / 4
        stereo = (sound * gain)[:, None] * np.array((np.cos(direction), np.sin(direction))) * np.sqrt(2)
        start = round(frame * SR / scene.FPS)
        fx[start : start + len(sound)] += stereo

    for event in events:
        add(*event)
    combined = voice[:, None] + fx
    if np.max(abs(combined)) >= 0.98:
        raise ValueError("混音超过预留峰值，请降低拟音音量")
    return combined, voice, fx


def mix():
    events = [
        (18, shared.rustle(), -20.0, 0.07),
        (slip.OPEN + 7, shared.rustle()[::-1], -17.5, 0.12),
        (slip.FLAT, shared.tap(212), -22.0, 0.12),
    ]
    events.extend((scene.puff_hit(i), ember(i), -22.0, 0.35 - 0.08 * i) for i in range(3))
    events.extend(((slip.FLIP, shared.rustle(), -16.0, 0.09), (slip.LANDED, shared.tap(235), -18.0, 0.08)))
    events.extend((start, check_stroke(i), -17.5, 0.08) for i, (start, _) in enumerate(slip.STROKES))
    return mix_events(narration(), events)


def write_pcm(path, stereo):
    with wave.open(str(path), "wb") as target:
        target.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        target.writeframes(np.rint(stereo * 32767).astype("<i2").tobytes())


def write_mix(path):
    write_pcm(path, mix()[0])
