# -*- coding: utf-8 -*-
"""Per-frame motion energy and hard-cut detection at native frame rate.
Output: list of (time, changed-pixel ratio, mean abs diff) and detected cuts."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CUT_DIFF = 40.0      # mean abs diff that marks a hard cut / full-frame change
PIX_THRESH = 18      # per-pixel change threshold


def main() -> int:
    for name in sys.argv[1:]:
        cap = cv2.VideoCapture(str(ROOT / "source" / f"{name}.mp4"))
        fps = cap.get(cv2.CAP_PROP_FPS)
        prev = None
        rows = []
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            g = cv2.cvtColor(cv2.resize(frame, (320, 144)), cv2.COLOR_BGR2GRAY).astype(np.int16)
            # ignore the subtitle band (bottom 18%) so text changes do not count as motion
            body = g[: int(144 * 0.82)]
            if prev is not None:
                d = np.abs(body - prev)
                rows.append({"t": round(i / fps, 3), "ratio": round(float((d > PIX_THRESH).mean()), 4),
                             "mad": round(float(d.mean()), 2)})
            prev = body
            i += 1
        cuts = [r["t"] for r in rows if r["mad"] > CUT_DIFF]
        (ROOT / "work" / f"{name}_motion.json").write_text(json.dumps({"fps": fps, "rows": rows, "cuts": cuts}), encoding="utf-8")
        # summarise: per 0.5 s window, share of frames with visible motion
        win = 0.5
        n = int(rows[-1]["t"] / win) + 1
        summary = []
        for k in range(n):
            sel = [r for r in rows if k * win <= r["t"] < (k + 1) * win]
            moving = sum(1 for r in sel if r["ratio"] > 0.002)
            summary.append(f"{k * win:6.1f}:{moving:2d}/{len(sel)}")
        print(f"== {name} fps={fps:.3f} frames={i} cuts={cuts}")
        still = [s for s in summary if s.split(':')[1].startswith(' 0')]
        print("still windows (no visible motion):", len(still), "of", n)
        print(" ".join(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
