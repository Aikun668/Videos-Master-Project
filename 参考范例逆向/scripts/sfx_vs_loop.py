# -*- coding: utf-8 -*-
"""Separate one-off sound effects from a looping BGM in the non-vocal stem.
For each time t, compare the stem at t with the stem one loop period earlier/later;
energy that does not repeat is a one-off (likely a sound effect).
Also prints high-band (2.5-8 kHz) energy, where coin / ding sounds live.
usage: sfx_vs_loop.py NAME START END PERIOD_S"""
import sys
from pathlib import Path

import numpy as np
import librosa

ROOT = Path(__file__).resolve().parents[1]
SR = 22050
HOP = 441  # 20 ms


def band_db(S, freqs, lo, hi):
    sel = (freqs >= lo) & (freqs < hi)
    return librosa.power_to_db(S[sel].sum(0) + 1e-10, ref=1.0)


def main() -> int:
    name, start, end, period = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    y, _ = librosa.load(str(ROOT / "work" / f"{name}_sfx.wav"), sr=SR, mono=True)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP)) ** 2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    full = band_db(S, freqs, 100, 10000)
    high = band_db(S, freqs, 2500, 8000)
    logmel = librosa.power_to_db(librosa.feature.melspectrogram(S=S, sr=SR, n_mels=64))
    lag = int(round(period * SR / HOP))
    n = S.shape[1]
    print(f"{'t':>6} {'full':>6} {'high':>6} {'repeat_sim':>10}  note")
    for i in range(int(start * SR / HOP), min(n, int(end * SR / HOP)), 2):
        sims = []
        for j in (i - lag, i + lag):
            if 0 <= j < n:
                a, b = logmel[:, i], logmel[:, j]
                sims.append(float(np.corrcoef(a, b)[0, 1]))
        sim = max(sims) if sims else float("nan")
        note = ""
        if high[i] > np.percentile(high, 90):
            note += " HIGH"
        if sim < 0.6 and full[i] > np.percentile(full, 60):
            note += " ONE-OFF"
        print(f"{i * HOP / SR:6.2f} {full[i]:6.1f} {high[i]:6.1f} {sim:10.2f} {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
