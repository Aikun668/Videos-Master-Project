"""原声连续截取，纸笔、木轨、蘸取和滴落与 2C 画面共用触发帧。"""

from __future__ import annotations

import numpy as np
import scene_2c as scene
from scene_2c import med
import sound_2b as base
from sound_2b import SR, shared

SAMPLES = round((scene.END - scene.START) * SR)


def scratch():
    duration = (scene.WRITTEN - scene.WRITE) / scene.FPS
    signal = shared.grain(duration, 5100, 201)
    centers = np.arange(scene.WRITE, scene.WRITTEN + 1)
    q = np.array([scene.line_progress(f) for f in centers])
    pressure = np.asarray([scene.writing_contact(p) for p in q]) * np.sqrt(
        abs(np.gradient(q)) / max(np.gradient(q))
    )
    return signal * np.interp(np.arange(len(signal)) / SR * scene.FPS + scene.WRITE, centers, pressure)


def slide():
    dur = (med.STOP - med.OPEN) / scene.FPS
    dry = shared.grain(dur, 3000, 204)
    phase = np.arange(len(dry)) / len(dry)
    return (0.7 * dry + 0.22 * shared.triangle(117 + 25 * np.sin(phase * np.pi), dur)) * np.sin(
        phase * np.pi
    ) ** 1.3


def drop_sound():
    duration = 0.13
    tm = np.arange(round(duration * SR)) / SR
    pitch = 470 + 760 * (1 - np.exp(-tm / 0.022))
    return (
        0.74 * shared.triangle(pitch, duration) + 0.26 * shared.grain(duration, 6200, 207)
    ) * shared.env(len(tm), 0.002, 0.027)


def mix():
    events = [
        (scene.WRITE, scratch(), -20.5, -0.06),
        (scene.PARK, shared.tap(520), -19.5, -0.08),
        (med.OPEN, slide(), -21.0, -0.15),
        (med.STOP, shared.tap(179), -20.0, -0.16),
        (med.TOUCH, shared.tap(232), -23.0, -0.16),
        (299, shared.tap(359), -26.0, -0.16),
        (med.IMPACT, drop_sound(), -16.0, -0.16),
    ]
    return base.mix_events(base.narration(scene.START, SAMPLES), events)


def write_mix(path):
    base.write_pcm(path, mix()[0])
