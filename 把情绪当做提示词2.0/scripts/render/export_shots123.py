"""Export shots 1–7 with subtitles and a local mix; no intermediate frame sequence."""
from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import film
import shot4 as S4
import shot5 as S5
import shot6 as S6
import shot7 as S7
import shots123 as SH
from canvas import OUT_H, OUT_W
from subtitles import SubtitleLayer, subtitle_cues

SR = 48_000
FRAME_COUNT = math.ceil(film.END * SH.FPS)
SAMPLES_PER_FRAME = SR // SH.FPS
TOTAL_SAMPLES = FRAME_COUNT * SAMPLES_PER_FRAME
NARRATION = SH.ROOT / 'audio' / '别把情绪当成提示词.wav'
DEST = SH.ROOT / '视频' / '输出' / '别把情绪当成提示词2.0_镜头1-7_预览_v4.mp4'
CHUNK = 30


def seconds_grid(duration: float) -> np.ndarray:
    return np.arange(round(duration * SR)) / SR


def transient(t: np.ndarray, attack: float, decay: float) -> np.ndarray:
    tail = (t[-1] - t) / 0.005
    return np.minimum(1, t / attack) * np.exp(-t / decay) * np.minimum(1, tail)


def write_mix(path: Path) -> None:
    decoded = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-nostdin', '-i', str(NARRATION), '-t', str(film.END),
        '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-',
    ])
    voice = np.frombuffer(decoded, dtype='<f4')
    if len(voice) != round(film.END * SR):
        raise RuntimeError('旁白短于片段或解码采样数不符')
    mix = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    mix[:len(voice)] = 0.89 * voice
    rng = np.random.default_rng(321)

    def smooth_noise(n: int, width: int) -> np.ndarray:
        return np.convolve(rng.standard_normal(n), np.ones(width) / width, mode='same')

    def add(frame: int, signal: np.ndarray, level: float) -> None:
        offset = frame * SAMPLES_PER_FRAME
        mix[offset:offset + len(signal)] += signal * (level / np.max(np.abs(signal)))

    def at(seconds: float) -> int:
        return round(SH.F(seconds) * SH.FPS)

    def pop(hz: float) -> np.ndarray:
        t = seconds_grid(0.10)
        phase = 2 * np.pi * hz * (t + 4 * t**2)
        return (np.sin(phase) + 0.15 * np.sin(2 * phase)) * transient(t, 0.003, 0.025)

    def breath(duration: float) -> np.ndarray:
        t = seconds_grid(duration)
        return smooth_noise(len(t), 20) * np.sin(np.pi * t / duration)**1.6

    for frame in SH.KEY_STROKES:
        t = seconds_grid(0.045)
        signal = (smooth_noise(len(t), 5) + 0.4 * np.sin(2 * np.pi * 960 * t))
        add(frame, signal * transient(t, 0.001, 0.009), rng.uniform(0.038, 0.052))
    add(at(0.96), pop(620), 0.046)
    add(SH.SEND_KEY, pop(520), 0.074)
    for msg in SH.SHOT1[-2:]:
        add(at(msg.t_in), pop(392), 0.055)
    add(at(4.00), breath(0.22), 0.033)
    for index, hit in enumerate(SH.HITS):
        t = seconds_grid(0.16)
        low = np.sin(2 * np.pi * (68 * t + 1.8 * (1 - np.exp(-t * 35))))
        edge = smooth_noise(len(t), 4) * np.exp(-t / 0.011)
        slam = (0.82 * low + 0.65 * edge) * transient(t, 0.0015, 0.034)
        add(at(hit) - (1 if index == 2 else 0), slam, (0.22, 0.25, 0.32)[index])
        add(at(hit), pop(288 - index * 24), 0.10 + 0.02 * index)
    add(at(10.12), breath(0.48), 0.052)

    # 镜头 3 拍点：点名三条气话、快进滴答、灯泡熄灭、被自己的烟呛到。
    def tick(hz: float, duration: float = 0.035) -> np.ndarray:
        t = seconds_grid(duration)
        return (np.sin(2 * np.pi * hz * t) + 0.3 * smooth_noise(len(t), 3)) * transient(t, 0.0008, 0.008)

    for i, s in enumerate(SH.CALL_OUT):
        add(at(s), tick(1180 - 120 * i), 0.030 - 0.006 * i)
    for i, s in enumerate(SH.ANGER_AT):
        add(at(s), pop(760 + 40 * i), 0.026)
    for s in SH.FF_STEPS:
        add(at(s), tick(1650), 0.034)
    add(at(SH.BULB_IN), pop(470), 0.032)
    add(at(SH.BULB_FLASH), tick(1400, 0.05), 0.030)
    add(at(SH.BULB_OUT), tick(240, 0.07), 0.050)
    add(at(SH.SMOKE_AT), breath(0.36), 0.022)
    t = seconds_grid(0.30)
    rasp = smooth_noise(len(t), 3) * (0.55 + 0.45 * np.sin(2 * np.pi * 22 * t))
    burst = np.where(t < 0.12, 1.0, 0.0) + np.where((t > 0.16) & (t < 0.26), 0.55, 0.0)
    cough = rasp * burst * transient(t, 0.002, 0.18)
    add(at(SH.COUGH_AT) + 1, cough, 0.10)

    def key() -> np.ndarray:
        t = seconds_grid(0.045)
        return (smooth_noise(len(t), 5) + 0.4 * np.sin(2 * np.pi * 960 * t)) * transient(t, 0.001, 0.009)

    def thump(hz: float = 70) -> np.ndarray:
        t = seconds_grid(0.18)
        low = np.sin(2 * np.pi * hz * t * (1 + 0.6 * np.exp(-t * 30)))
        return (low + 0.4 * smooth_noise(len(t), 6) * np.exp(-t / 0.02)) * transient(t, 0.002, 0.05)

    def step() -> np.ndarray:
        t = seconds_grid(0.06)
        return smooth_noise(len(t), 12) * transient(t, 0.002, 0.015)

    def stamp() -> np.ndarray:
        t = seconds_grid(0.12)
        return (smooth_noise(len(t), 4) * 0.7 + np.sin(2 * np.pi * 140 * t) * 0.6) * transient(t, 0.0005, 0.025)

    def chime(hz: float) -> np.ndarray:
        t = seconds_grid(0.45)
        return (np.sin(2 * np.pi * hz * t) + 0.5 * np.sin(2 * np.pi * hz * 1.5 * t)) * transient(t, 0.003, 0.14)

    def whoosh(duration: float = 0.22) -> np.ndarray:
        t = seconds_grid(duration)
        return smooth_noise(len(t), 14) * np.sin(np.pi * t / duration) ** 1.5

    # ---- 镜头 4：第二天、落座、拆问题、回忆、勾掉
    add(at(S4.SLEEP), tick(320, 0.08), 0.035)
    add(at(S4.DAY), whoosh(0.28), 0.05)
    n_steps = int((S4.HOP - S4.WALK_IN) / 0.18) + 1
    for k in range(n_steps):
        add(at(S4.WALK_IN) + round(k * 0.18 * SH.FPS), step(), 0.03)
    add(at(S4.SIT), thump(80), 0.08)
    add(at(S4.SCREEN_ON), pop(700), 0.035)
    add(at(S4.BREATH_OUT), breath(0.40), 0.045)
    add(at(S4.PUSH_IN), whoosh(0.20), 0.03)
    for i, s in enumerate(S4.SPLITS):
        add(at(s), key(), 0.045)
        add(at(s), tick(900 + 110 * i), 0.030)
    add(at(S4.CRACK), tick(260, 0.08), 0.04)
    add(at(S4.WIDE_EYE), pop(900), 0.04)
    add(at(S4.MEM_IN), pop(520), 0.04)
    for s in S4.MEM_BUMPS:
        add(at(s), thump(110), 0.05)
    for s in S4.MEM_FF:
        add(at(s), tick(1650), 0.030)
    for i, s in enumerate(S4.CHECKS):
        add(at(s), key(), 0.045)
        add(at(s), pop(620 + 60 * i), 0.035 if i < 3 else 0.06)
    add(at(S4.RELIEF) + 2, breath(0.55), 0.05)

    # ---- 镜头 5：追问、回头看、落差、责备
    add(at(S5.FRAME_IN), pop(560), 0.04)
    add(at(S5.QMARK_IN), pop(820), 0.03)
    add(at(S5.PUSH), whoosh(0.30), 0.03)
    add(at(S5.RING[1]), tick(1250, 0.06), 0.06)
    add(at(S5.CARD_OUT), whoosh(0.20), 0.03)
    add(at(S5.EXPECT), pop(480), 0.035)
    add(at(S5.GAP), tick(300, 0.09), 0.06)
    add(at(S5.EXCL_IN), pop(980), 0.035)
    add(at(S5.LENS_IN), chime(1320), 0.025)
    add(at(S5.POKE) - 1, slam_sound := thump(62), 0.20)

    # ---- 镜头 6：再戳、抱臂、贴牌、思考泡破、靶心
    add(at(S6.REPOKE) - 1, thump(66), 0.14)
    add(at(S6.ARMS), step(), 0.035)
    add(at(S6.TAG), stamp(), 0.10)
    add(at(S6.THINK_IN), pop(560), 0.03)
    add(at(S6.THINK_POP), pop(1100), 0.05)
    add(at(S6.TARGET), tick(700, 0.06), 0.035)
    add(at(S6.FINAL_POKE) - 1, slam_sound, 0.20)

    # ---- 镜头 7：纸箱落地、问号、乱线、金星、勾叉闪、开箱、红叉、盖回
    add(at(S7.BOX_DROP[1]), thump(76), 0.10)
    add(at(S7.QMARK), pop(640), 0.035)
    add(at(S7.SCRIBBLE_IN), pop(520), 0.03)
    add(at(S7.GOLD_STAR), chime(1560), 0.04)
    add(at(S7.BOX_WOBBLE), tick(420, 0.08), 0.035)
    n_flick = int((S7.FLICKER[1] - S7.FLICKER[0]) / S7.FLICK_STEP)
    for k in range(n_flick):
        add(at(S7.FLICKER[0]) + round(k * S7.FLICK_STEP * SH.FPS), tick(1500 if k % 2 == 0 else 1100), 0.02)
    for k in range(2):
        add(at(S7.STEP[0]) + round(k * 0.12 * SH.FPS), step(), 0.03)
    for s in S7.BOX_JIGGLE:
        add(at(s), thump(120), 0.05)
    add(at(S7.SCRIBBLE2_IN), pop(520), 0.03)
    add(at(S7.LID_OFF), whoosh(0.26), 0.07)
    add(at(S7.LID_OFF), pop(420), 0.05)
    add(at(S7.SHOCK), pop(900), 0.04)
    add(at(S7.STAMP) - 1, stamp(), 0.14)
    add(at(S7.CARD_DOWN), whoosh(0.15), 0.03)
    add(at(S7.LID_BACK) + 4, thump(68), 0.12)

    # Continuous room tone and a subdued tonal bed: night between the shot-3 cut and the
    # shot-4 daylight switch, warm again afterwards; quieter in the concept room.
    t = np.arange(TOTAL_SAMPLES) / SR
    dark = (np.clip((t - SH.F(SH.CUT_3) + 0.20) / 0.45, 0, 1)
            * (1 - np.clip((t - SH.F(S4.DAY)) / 0.30, 0, 1)))
    day_pad = np.sin(2 * np.pi * 146.83 * t) + 0.45 * np.sin(2 * np.pi * 220 * t)
    night_pad = np.sin(2 * np.pi * 98 * t) + 0.25 * np.sin(2 * np.pi * 146.83 * t)
    concept = np.clip((t - SH.F(S5.T0)) / 0.05, 0, 1)
    room = 0.018 * smooth_noise(len(t), 64) * (1 - 0.4 * concept)
    score = (0.011 * (1 - dark) * day_pad + 0.008 * dark * night_pad) * (1 - 0.3 * concept)
    fade = np.clip(np.minimum(t / 0.09, (t[-1] - t) / 0.24), 0, 1)
    mix += (room + score) * fade
    peak = float(np.max(np.abs(mix)))
    if peak > 0.891:
        mix *= 0.891 / peak
    stereo = np.repeat(np.round(mix[:, None] * 32767).astype('<i2'), 2, axis=1)
    with wave.open(str(path), 'wb') as out:
        out.setparams((2, 2, SR, 0, 'NONE', 'not compressed'))
        out.writeframes(stereo.tobytes())


def encode(path: Path, mix: Path) -> None:
    cmd = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
        '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', f'{OUT_W}x{OUT_H}',
        '-framerate', str(SH.FPS), '-i', 'pipe:0', '-i', str(mix),
        '-map', '0:v:0', '-map', '1:a:0',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
        '-c:v', 'libx264', '-preset', 'fast', '-tune', 'animation', '-crf', '14',
        '-color_range', 'tv', '-colorspace', 'bt709', '-color_trc', 'bt709',
        '-color_primaries', 'bt709', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', str(path),
    ]
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    chunks = [range(a, min(a + CHUNK, FRAME_COUNT)) for a in range(0, FRAME_COUNT, CHUNK)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        if proc.stdin is None:
            raise RuntimeError('无法打开 FFmpeg 视频输入')
        with proc.stdin as pipe, ProcessPoolExecutor(workers, initializer=_init_worker) as pool:
            done = 0
            for block in pool.map(_render_chunk, chunks):   # map 按提交顺序返回，帧序不会乱
                pipe.write(block)
                done += CHUNK
                if done % 300 == 0:
                    print(f'{min(done, FRAME_COUNT)}/{FRAME_COUNT} 帧', flush=True)
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, cmd)


_SUBS: SubtitleLayer | None = None


def _init_worker() -> None:
    global _SUBS
    _SUBS = SubtitleLayer(subtitle_cues(film.END, tuple(SH.F(c) for c in film.CUTS)))


def frame_at(t: float, subs: SubtitleLayer) -> np.ndarray:
    t = SH.F(t)
    return subs.apply(film.render(t), t)


def _render_chunk(frames: range) -> bytes:
    assert _SUBS is not None
    return b''.join(frame_at(n / SH.FPS, _SUBS).tobytes() for n in frames)


def verify(path: Path) -> None:
    report = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path),
    ]))
    video, audio = report['streams']
    frames = int(video['nb_frames'])
    seconds = frames / SH.FPS
    if (
        (video['codec_name'], video['width'], video['height'], video['nb_frames'], video['avg_frame_rate'])
        != ('h264', OUT_W, OUT_H, str(FRAME_COUNT), f'{SH.FPS}/1')
        or (audio['codec_name'], audio['sample_rate'], audio['channels']) != ('aac', str(SR), 2)
        or abs(float(audio['duration']) - seconds) > 1 / SH.FPS
    ):
        raise RuntimeError(f'成片视频或音轨规格不符：{report}')
    subprocess.run([
        'ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-i', str(path),
        '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-',
    ], check=True)
    print(f'校验通过：{OUT_W}×{OUT_H}，{frames} 帧，{seconds:.3f}s，{SR}Hz 双声道', flush=True)


def main() -> None:
    if DEST.exists():
        raise FileExistsError(f'为保留已有成片，不覆盖：{DEST}')
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='shots123-', dir=DEST.parent) as temp:
        work = Path(temp)
        movie, mix = work / 'preview.mp4', work / 'mix.wav'
        write_mix(mix)
        encode(movie, mix)
        verify(movie)
        movie.rename(DEST)
    print(DEST, flush=True)


if __name__ == '__main__':
    main()
