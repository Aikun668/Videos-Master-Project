# -*- coding: utf-8 -*-
"""Locate sound-effect onsets in the non-vocal stem and describe each one
(loudness, duration, brightness) so they can be matched to on-screen events."""
import json
import sys
from pathlib import Path

import numpy as np
import librosa

ROOT = Path(__file__).resolve().parents[1]
HOP = 256


def describe(y, sr, s, e):
    seg = y[int(s * sr):int(e * sr)]
    if len(seg) < 512:
        return {}
    spec = np.abs(librosa.stft(seg, n_fft=1024, hop_length=HOP))
    cent = float(np.median(librosa.feature.spectral_centroid(S=spec, sr=sr)))
    flat = float(np.median(librosa.feature.spectral_flatness(S=spec)))
    f0 = librosa.yin(seg, fmin=150, fmax=3000, sr=sr, frame_length=1024)
    pitch = float(np.median(f0))
    return {"centroid_hz": round(cent), "flatness": round(flat, 3), "pitch_hz": round(pitch)}


def main() -> int:
    for name in sys.argv[1:]:
        y, sr = librosa.load(str(ROOT / "work" / f"{name}_sfx.wav"), sr=22050, mono=True)
        rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0]
        db = librosa.amplitude_to_db(rms, ref=np.max)
        times = librosa.frames_to_time(np.arange(len(db)), sr=sr, hop_length=HOP)
        bed = np.percentile(db, 30)
        onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
        onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=HOP,
                                            backtrack=True, delta=0.25, wait=4)
        events = []
        for i, f in enumerate(onsets):
            t = float(times[f])
            nxt = float(times[onsets[i + 1]]) if i + 1 < len(onsets) else times[-1]
            win = slice(f, min(len(db), f + int(0.6 * sr / HOP)))
            peak = float(db[win].max())
            if peak - bed < 8:
                continue
            above = np.where(db[win] > peak - 12)[0]
            dur = float((above[-1] + 1) * HOP / sr) if len(above) else 0.05
            dur = min(dur, nxt - t)
            ev = {"t": round(t, 2), "peak_db": round(peak, 1), "over_bed": round(peak - bed, 1),
                  "dur": round(dur, 2)}
            ev.update(describe(y, sr, t, t + max(dur, 0.08)))
            events.append(ev)
        (ROOT / "work" / f"{name}_sfx_onsets.json").write_text(json.dumps(events, indent=1), encoding="utf-8")
        print(f"== {name}: bed {bed:.1f} dB, {len(events)} events")
        for ev in events:
            print(ev)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
