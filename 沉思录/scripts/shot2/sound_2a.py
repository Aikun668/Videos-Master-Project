"""用第一镜的像素振荡器合成纸、火和笔声，在未变速的原旁白下混音。"""
from __future__ import annotations

import math
import subprocess
import wave

import numpy as np
from scipy.signal import butter, sosfilt

import timeline_2a as timing
from build import AUDIO
from sfx import SR, bitcrush, env, noise, square, triangle

SAMPLES_PER_FRAME = SR // timing.FPS
N = timing.FRAMES*SAMPLES_PER_FRAME


def narration():
    start = round(timing.START*SR)
    af = f"aresample={SR},atrim=start_sample={start}:end_sample={start+N},asetpts=PTS-STARTPTS"
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(AUDIO), "-af", af,
                                   "-ac", "1", "-c:a", "pcm_f32le", "-f", "f32le", "-"])
    voice = np.frombuffer(raw, dtype="<f4").copy()
    if len(voice) != N:
        raise ValueError(f"旁白应有 {N} 个采样点，实际为 {len(voice)}")
    return voice


def grain(duration, rate, seed):
    raw = bitcrush(noise(duration, rate, seed), 10)
    band = butter(2, (520, 4150), btype="bandpass", fs=SR, output="sos")
    return sosfilt(band, raw)


def wick():
    dur = .14
    t = np.arange(int(dur*SR))/SR
    steps = np.select((t < .037, t < .083), (515., 680.), default=762.)
    return ((.65*grain(dur, 7500, 20) + .35*triangle(steps, dur)
             + .09*square(steps, dur, .25))*env(len(t), .003, .028))


def rustle():
    dur = .43
    t = np.arange(int(dur*SR))/SR
    envelope = np.interp(t, (0,.027,.075,.13,.19,.26,.33,.43), (0,.94,.46,.25,.7,.91,.45,0))
    return (.72*grain(dur, 6400, 27) + .28*grain(dur, 3400, 28))*envelope


def tap(pitch):
    dur = .085
    n = int(dur*SR)
    return (triangle(pitch, dur)*env(n,.0018,.016)
            + .34*grain(dur, 7800, 32)*env(n,.0015,.009))


def scratch(row):
    first, last = timing.STROKES[row]
    n = (last-first)*SAMPLES_PER_FRAME
    # 两小段墨线的中间恰有一个空像素；笔过空隙时纹理也减弱。
    dur = n/SR
    p = np.arange(n)/n
    width = timing.INK_ROWS[row][2]
    gap = np.abs(p*width-3.0)
    friction = np.interp(gap, (0.,.35,.85), (.12,.30,1.0))
    edge = np.clip(p/.055,0,1)*np.clip((1-p)/.11,0,1)
    texture = .78*grain(dur, 5200+row*180, 40+row) + .22*triangle(330+row*15, dur)
    return texture*edge*friction*(.84+.16*np.sin(2*np.pi*(7+row)*p))


def mix():
    voice = narration()

    def rms(signal):
        return float(np.sqrt(np.mean(np.square(signal, dtype=np.float64))))

    windows = voice.reshape(-1, 1920)
    energy = np.sqrt(np.mean(windows**2, axis=1))
    reference = np.percentile(energy[energy > .012], 65)
    fx = np.zeros((N,2), np.float32)
    events = []

    def add(frame, name, signal, relative_db, pan=0.0):
        signal = np.asarray(signal, dtype=np.float64)
        level = reference*10**(relative_db/20)
        gain = min(level/max(rms(signal),1e-9), .135/max(np.max(np.abs(signal)),1e-9))
        angle = (pan+1)*np.pi/4
        stereo = (signal*gain)[:,None]*np.array([np.cos(angle),np.sin(angle)])*math.sqrt(2)
        i = frame*SAMPLES_PER_FRAME
        fx[i:i+len(signal)] += stereo
        events.append((frame, name, len(signal), rms(stereo)))

    add(timing.IGNITE, "烛芯点燃", wick(), -13.0, .32)
    add(timing.PAPER_TOUCH, "指腹触纸", rustle(), -13.5, .03)
    add(timing.PAPER_FLAT, "纸页落平", tap(205), -17.0, .02)
    add(timing.STROKES[0][0], "笔尖触纸", tap(645), -15.0, .11)
    for row, (first, _) in enumerate(timing.STROKES):
        add(first, f"第{row+1}行笔划", scratch(row), -16.5, .11)

    stereo = voice[:,None] + fx
    master_gain = min(1.0, .93/np.max(np.abs(stereo)))
    return stereo*master_gain, voice, fx, events


def write_mix(path):
    stereo, _, _, _ = mix()
    pcm = np.rint(stereo*32767).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        file.writeframes(pcm.tobytes())
