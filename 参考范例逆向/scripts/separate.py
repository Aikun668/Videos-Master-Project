# -*- coding: utf-8 -*-
"""Split each reference track into vocals / no_vocals with the cached HTDemucs model,
then save the non-vocal stem so sound effects can be located without the narration."""
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    import torch
    import soundfile as sf
    import librosa
    from demucs.pretrained import get_model
    from demucs.apply import apply_model

    model = get_model("htdemucs")
    model.eval()
    for name in sys.argv[1:]:
        wav, sr = librosa.load(str(ROOT / "work" / f"{name}.wav"), sr=model.samplerate, mono=True)
        x = torch.tensor(wav, dtype=torch.float32)[None].repeat(2, 1)[None]
        with torch.no_grad():
            out = apply_model(model, x, device="cpu", split=True, overlap=0.25, progress=False)[0]
        names = model.sources
        vocals = out[names.index("vocals")].mean(0).numpy()
        rest = (out.sum(0) - out[names.index("vocals")]).mean(0).numpy()
        sf.write(str(ROOT / "work" / f"{name}_vocals.wav"), vocals, model.samplerate)
        sf.write(str(ROOT / "work" / f"{name}_sfx.wav"), rest, model.samplerate)
        print(name, "separated", names)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
