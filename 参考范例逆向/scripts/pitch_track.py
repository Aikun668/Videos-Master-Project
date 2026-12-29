# -*- coding: utf-8 -*-
"""Track the dominant pitch and loudness of the non-vocal stem inside a time window,
to tell a rising counter sound from a decaying 'ding' or a BGM note.
usage: pitch_track.py NAME START END [STEP_S]"""
import sys
from pathlib import Path

import numpy as np
import librosa

ROOT = Path(__file__).resolve().parents[1]
SR = 22050
N_FFT = 4096
HOP = 256


def main() -> int:
    name, start, end = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    y, _ = librosa.load(str(ROOT / "work" / f"{name}_sfx.wav"), sr=SR, mono=True,
                        offset=start, duration=end - start)
    v, _ = librosa.load(str(ROOT / "work" / f"{name}_vocals.wav"), sr=SR, mono=True,
                        offset=start, duration=end - start)
    S = np.abs(librosa.stft(y, n_fft=N_FFT, hop_length=HOP))
    freqs = librosa.fft_frequencies(sr=SR, n_fft=N_FFT)
    band = (freqs > 150) & (freqs < 6000)
    rms = librosa.amplitude_to_db(librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0], ref=1.0)
    vrms = librosa.amplitude_to_db(librosa.feature.rms(y=v, frame_length=1024, hop_length=HOP)[0], ref=1.0)
    times = start + librosa.frames_to_time(np.arange(S.shape[1]), sr=SR, hop_length=HOP)
    every = max(1, int(step * SR / HOP))
    print(f"{'t':>7} {'sfx_dB':>7} {'voc_dB':>7}  top3 peaks (Hz)")
    for i in range(0, S.shape[1], every):
        col = S[band, i]
        idx = np.argsort(col)[-3:][::-1]
        peaks = " ".join(f"{freqs[band][k]:6.0f}" for k in idx)
        r = rms[min(i, len(rms) - 1)]
        vr = vrms[min(i, len(vrms) - 1)]
        print(f"{times[i]:7.2f} {r:7.1f} {vr:7.1f}  {peaks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
