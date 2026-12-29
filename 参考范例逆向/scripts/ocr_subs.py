# -*- coding: utf-8 -*-
"""OCR the burned-in subtitle band of each 4 fps frame and merge identical
consecutive lines into timed subtitle segments."""
import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np
from rapidocr_onnxruntime import RapidOCR

ROOT = Path(__file__).resolve().parents[1]
FPS = 4
BAND = (0.86, 0.995)  # subtitle band as share of frame height


def main() -> int:
    ocr = RapidOCR()
    for name in sys.argv[1:]:
        frames = sorted((ROOT / "work" / f"frames_{name}").glob("*.jpg"))
        texts = []
        for f in frames:
            im = Image.open(f)
            w, h = im.size
            crop = im.crop((int(w * 0.1), int(h * BAND[0]), int(w * 0.9), int(h * BAND[1])))
            crop = crop.resize((crop.width * 2, crop.height * 2))
            res, _ = ocr(np.array(crop))
            texts.append("".join(r[1] for r in res) if res else "")
        segs = []
        for i, t in enumerate(texts):
            if segs and segs[-1]["text"] == t:
                segs[-1]["end"] = round((i + 1) / FPS, 2)
            else:
                segs.append({"start": round(i / FPS, 2), "end": round((i + 1) / FPS, 2), "text": t})
        segs = [s for s in segs if s["text"]]
        (ROOT / "work" / f"{name}_subs.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(ROOT / "work" / f"{name}_subs.txt", "w", encoding="utf-8") as fh:
            for s in segs:
                fh.write(f"[{s['start']:7.2f}-{s['end']:7.2f}] {s['text']}\n")
        print(name, len(segs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
