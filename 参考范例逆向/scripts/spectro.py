# -*- coding: utf-8 -*-
"""Plot the non-vocal stem (mel spectrogram + loudness) against the vocal loudness
in fixed windows, so sound effects can be read off against narration and frames."""
import sys
from pathlib import Path

import numpy as np
import librosa
import librosa.display
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
HOP = 256


def main() -> int:
    name, win = sys.argv[1], float(sys.argv[2])
    sr = 22050
    sfx, _ = librosa.load(str(ROOT / "work" / f"{name}_sfx.wav"), sr=sr, mono=True)
    voc, _ = librosa.load(str(ROOT / "work" / f"{name}_vocals.wav"), sr=sr, mono=True)
    total = len(sfx) / sr
    out = ROOT / "work" / f"spec_{name}"
    out.mkdir(exist_ok=True)
    S = librosa.amplitude_to_db(librosa.feature.melspectrogram(y=sfx, sr=sr, hop_length=HOP, n_mels=96), ref=np.max)
    r_s = librosa.amplitude_to_db(librosa.feature.rms(y=sfx, hop_length=HOP)[0], ref=1.0)
    r_v = librosa.amplitude_to_db(librosa.feature.rms(y=voc, hop_length=HOP)[0], ref=1.0)
    t = librosa.frames_to_time(np.arange(len(r_s)), sr=sr, hop_length=HOP)
    start = 0.0
    while start < total:
        end = min(start + win, total)
        a, b = int(start * sr / HOP), int(end * sr / HOP)
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(20, 6), sharex=True,
                                       gridspec_kw={"height_ratios": [3, 1.3]})
        librosa.display.specshow(S[:, a:b], sr=sr, hop_length=HOP, x_axis="time", y_axis="mel",
                                 ax=ax1, x_coords=t[a:b], fmax=11025, cmap="magma")
        ax1.set_title(f"{name} non-vocal stem {start:.0f}-{end:.0f}s")
        ax2.plot(t[a:b], r_s[a:b], label="sfx/bgm dB", color="tab:red", lw=1)
        ax2.plot(t[a:b], r_v[a:b], label="voice dB", color="tab:blue", lw=0.8, alpha=0.6)
        ax2.set_ylim(-70, 0)
        ax2.legend(loc="upper right")
        ticks = np.arange(np.ceil(start * 2) / 2, end, 0.5)
        ax2.set_xticks(ticks)
        ax2.set_xticklabels([f"{x:.1f}" if x % 1 == 0 else "" for x in ticks])
        for ax in (ax1, ax2):
            ax.grid(axis="x", alpha=0.35)
        ax2.set_xlim(start, end)
        fig.tight_layout()
        fig.savefig(out / f"{name}_{start:06.1f}.png", dpi=72)
        plt.close(fig)
        start = end
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
